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
- G6: catálogo, precios, stock, promociones e incidencias, por su gateway directo desde el 29/11.
- G7: login con MFA, JWKS y token de servicio `client_credentials`.

## Pendiente
- [ ] G5 y G7: credenciales de sus brokers (`assets/COORDINACION-G5.md` y `-G7.md`).
- [ ] Captura del log `Eventos de ventas: escuchando ...` en Railway y de un evento real procesado.
- [ ] Demo en vivo: G7 bloquea la cuenta de prueba → el POS responde 403.
