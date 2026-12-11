# Asincronía e integración con otros módulos

Spec: `specs/generales/eventos-asincronos.md`. Contrato v0.6.0 §2.9 (outbox) y §2.10 (RabbitMQ).
Decisión: `Arquitectura/adr/ADR-002-eventos-rabbitmq-entrantes.md`. Secuencia: `Arquitectura/Secuencia-Eventos-Asincronos.svg`.

## Mecanismos
| Dirección | Mecanismo | Con | Garantía |
| --- | --- | --- | --- |
| Saliente | Outbox transaccional + job con reintentos | G6 (incidencias F12) | Si la venta se revierte, el evento no existe; reintentos con espera creciente |
| Entrante | RabbitMQ `ventas.eventos` → `retail.eventos-pedido.q` | G5 | Al menos una vez, sin duplicados (id del evento), ACK tras confirmar, DLQ |
| Entrante | RabbitMQ `seguridad.usuarios` → `retail.usuarios` | G7 | Igual; además respeta `hasta` y el orden de los eventos |

## Pruebas automatizadas (RabbitMQ y PostgreSQL reales, Testcontainers)
`EventosRabbitIntegrationTest`:
- `pedido.anulado` publicado dos veces → un solo registro y aparece en `GET /control/pedidos-anulados`.
- Un mensaje que no es JSON → va a la DLQ y la cola sigue procesando el siguiente.
- `usuario.bloqueado` → `403 USUARIO_BLOQUEADO`; `usuario.desbloqueado` → vuelve el acceso.
- El health sigue en UP con los consumidores activos.

`ProcesadoresEventosTest`: duplicado, otro canal, mensaje inválido, bloqueo indefinido, bloqueo vencido,
evento desordenado, cambio de roles, baja y reactivación.

## Prueba manual con un broker
`G4-Retail-backend/scripts/eventos/publicar-prueba.py` publica eventos de G5 o G7 en cualquier RabbitMQ.
Se probó contra RabbitMQ 3.13 en Docker: el evento se enruta a la cola de Retail (`enrutado=True`).

## Integraciones síncronas vigentes
- G5: pedidos, pickup, historial, búsqueda por documento y cambios (con `Idempotency-Key`).
- G6: catálogo, precios, stock, promociones e incidencias, por su APIM (`apim-g6-productos-chile`), que volvió a responder; el gateway directo queda de respaldo.
- G7: login con MFA, JWKS y token de servicio `client_credentials`.

## Pruebas en producción con los otros módulos (10/12/2026, POS en Vercel con la cuenta VEN-002)

| Flujo | Con | Resultado |
| --- | --- | --- |
| F2–F5 venta en efectivo con promoción automática de G6 | G5, G6 | `PED-2026-00152`, boleta `B001-00000014`, total S/ 67.92 |
| F5 venta con tarjeta y ticket de regalo | G5, G6 | `PED-2026-00153`, boleta `B001-00000015` (correlativo siguiente); el ticket de cambio no muestra importes |
| F7 retiro en tienda | G5 | Un DNI distinto al del titular queda bloqueado. Con el DNI del titular: `PED-2026-PICKUP01` entregado, constancia `CONST-PED-2026-PICKUP01`; quedan 2 en la bandeja |
| F11 torre de control | G5, G6 | 82 alertas de stock, 3 pickups del día y la campaña «Activate con Inka Army» vigente |
| F12 incidencia con stock | G6 | `PUM-703441-04-BLA-L` pasó de `PENDIENTE_REPORTE` a `EN_CUARENTENA` en segundos |
| F12 incidencia sin stock | G6 | G6 responde 409 `STOCK_INSUFICIENTE`; el outbox la deja `FALLIDO` sin reintentar (rechazo definitivo) |
| F5 venta por el APIM con la pasarela cerrada (20:40) | G5, G6 | `PED-2026-00156`, boleta `B001-00000017`, S/ 67.92. Railway directo responde 403 `PASARELA_REQUERIDA`. El primer envío a G5 venció a los 3,5 s (Render lento); el reintento con la misma `Idempotency-Key` creó un solo pedido |
| F9 cambio de mayor valor (20:45) | G5, G6 | `CAMB-2026-000002`: devuelve `ADI-ENT22-AZU-M` (crédito S/ 67.92), se lleva 2 × `ADI-HT5027-NEG-S` (S/ 120), cobra S/ 52.08 en efectivo, boleta `B001-00000018`. G5 acepta el pedido `CREDITO_CAMBIO` con 201 y devuelve `PED-2026-00157`. `correlationId` `f48ded4d-7782-48c3-bd99-e16ee93c197a` |
| F8 cierre de caja con arqueo ciego (23:07) | — | Turno de `POS-01`: esperado S/ 1,689.02, declarado S/ 1,689.00. Faltante de S/ 0.02 por redondeo (no hay monedas menores a S/ 0.10); la sesión queda `OBSERVADA` para el supervisor. Captura: `capturas/f8-reporte-z-2026-12-10.jpg` |
| Token de servicio por el APIM de G7 (23:09) | G7 | Versión 0.2.3: `POST /seguridad/v1/auth/token` en `g7-seguridad-apim.azure-api.net` responde 200 con la clave de suscripción |
| F3 cliente con Seguridad real (11/12, 00:48) | G7 | Producción pasa de `memoria` a `RETAIL_CLIENTES_MODO=g7`. Al buscar el DNI ficticio `70990011`, `POST /api/v1/usuarios/busqueda-documento` de G7 en Render responde 500 sin cuerpo de error, y el POS muestra 503 `SEGURIDAD_NO_DISPONIBLE`. Sin el 404 no se abre el alta. `correlationId` `1a5a2cec-afbf-459d-95ab-eb44528e1747`. Reportado a G7 en su issue #37 |

Hallazgos que se corrigieron el mismo día (frontend 0.4.2 y 0.4.3): al cargar el POS se pedía abrir caja
durante la consulta del turno, y el cierre de caja decía que no había turno al recargar la página.

## Pendiente
- [x] F8 cierre de caja en producción (arriba). F9 también está probado.
- [x] `CAMB-2026-000001` (anterior al arreglo de G5): G5 lo rechaza con 400 `FECHA_VENTA_FUERA_DE_RANGO` porque su `fechaVenta` tiene más de 72 h. Desde la versión 0.2.2 queda `RECHAZADO` y no se reintenta (10/12, 22:21).
- [ ] En F12, una incidencia que G6 rechaza sigue mostrándose «Pendiente de Inventario» en el POS. Queda como siguiente paso (`RECHAZADA_INVENTARIO`, spec F12 §4), fuera del Hito 6.
- [ ] G5 y G7: credenciales de sus brokers (`assets/COORDINACION-G5.md` y `-G7.md`).
- [ ] Captura del log `Eventos de ventas: escuchando ...` en Railway y de un evento real procesado.
- [ ] Demo en vivo: G7 bloquea la cuenta de prueba → el POS responde 403.
