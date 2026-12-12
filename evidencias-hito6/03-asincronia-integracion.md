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

## Prueba en producción con un broker propio (11/12, 08:10 UTC)
G5 y G7 no publican todavía en un broker, así que Retail levantó su propio RabbitMQ 4.4 en Railway
(mismo proyecto, red privada `rabbitmq.railway.internal`). El backend lo usa con
`RETAIL_EVENTOS_VENTAS_URL` y `RETAIL_EVENTOS_SEGURIDAD_URL`, que son referencias de Railway a la URL
privada del broker (la clave no se copia a ningún lado). Los exchanges `ventas.eventos` y
`seguridad.usuarios` (topic, durables) se crearon en el panel; las colas, las DLQ y los bindings los
declara el backend al arrancar.

| Paso | Resultado |
|---|---|
| Arranque (backend 0.2.6) | `Eventos de ventas: escuchando retail.eventos-pedido.q (exchange ventas.eventos, binding pedido.*)` y lo mismo para `retail.usuarios` |
| `pedido.anulado` publicado desde el panel, `idEvento` a68b6c04-f637-4b78-b3c4-295a3a288717 | 08:10:22 `Evento de Ventas procesado: pedido.anulado pedido=PED-2026-DEMO-RMQ1` |
| El mismo evento otra vez | 08:10:49 `Evento de Ventas duplicado: pedido.anulado a68b6c04-…`: no se procesa dos veces |

Un primer envío a las 08:09 salió «published, but not routed»: llegó mientras el backend reiniciaba y
aún no había creado el binding. Es lo esperado; con G5 la cola existirá antes de que publiquen.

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
- [x] En F12, una incidencia que G6 rechaza queda `RECHAZADA_INVENTARIO` y el POS la muestra «Rechazada por Inventario» con el motivo (spec F12 §4, CA-RF33-05; backend 0.2.6).
- [x] Broker en producción: RabbitMQ propio en Railway; evento procesado y duplicado descartado (arriba). G5 y G7 aún no publican en un broker.
- [ ] Demo en vivo: G7 bloquea la cuenta de prueba → el POS responde 403.
