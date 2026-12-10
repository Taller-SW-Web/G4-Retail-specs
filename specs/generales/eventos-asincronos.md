# Spec transversal — Eventos asíncronos con RabbitMQ (Hito 6)

**Versión:** 1.0 · **Fecha:** 10/12/2026 · **Responsable:** Mihael (PO)
**Referencias:** catálogo de eventos de G7 (`Modulo-de-Seguridad/specs/catalogo-eventos.md`), `EventoPedidoPayload` de G5 (`servicio-ventas`), `api-contracts.md` §2.9 (outbox hacia G6).

## 1. ¿Por qué?

Hasta el hito 5 la única asincronía de Retail era el outbox hacia G6: una tabla y un job que reintenta por HTTP, sin intermediario de mensajes. Los lineamientos piden integración asíncrona entre módulos. G5 y G7 ya publican eventos en RabbitMQ. Retail no se entera cuando:
- G5 anula un pedido creado en el POS;
- G7 bloquea o da de baja a un vendedor, que sigue entrando al POS hasta que vence su token.

## 2. ¿Para qué?

Consumir los eventos de G5 y G7 con entrega al menos una vez, sin duplicar efectos ni bloquear la cola con un mensaje malo, y sin que la caída del broker detenga el POS.

## 3. Colas

| | Ventas (G5) | Seguridad (G7) |
|---|---|---|
| Exchange (topic, durable, del productor) | `ventas.eventos` | `seguridad.usuarios` |
| Routing keys | `pedido.*` (`pagado`, `anulado`, `entregado`) | `usuario.*` (se usan `bloqueado`, `desbloqueado`, `desactivado`, `reactivado`, `roles_cambiados`; el resto se ignora) |
| Cola de Retail (durable) | `retail.eventos-pedido.q` | `retail.usuarios` |
| DLQ | `retail.eventos-pedido.dlq` | `retail.usuarios.dlq` |
| Id del evento | `idEvento` | `eventoId` |
| Variable | `RETAIL_EVENTOS_VENTAS_URL` | `RETAIL_EVENTOS_SEGURIDAD_URL` |

Cada consumidor se conecta a su propio broker (G5 y G7 pueden usar instancias distintas). Si su variable está vacía, ese consumidor no arranca.

## 4. Procesamiento

1. Se lee el mensaje. Si no es JSON válido o le falta el id, el tipo o la fecha, se rechaza **sin reencolar** y RabbitMQ lo mueve a la DLQ.
2. En una sola transacción:
   - se inserta `(origen, evento_id)` en `ret_evento_recibido`;
   - si ya existía, es un **duplicado**: no se aplica nada;
   - si no, se aplica el efecto.
3. El ACK se envía **después** de confirmar la transacción.
4. Si falla un error temporal (base de datos), se reintenta hasta 3 veces con espera; luego va a la DLQ.
5. Los campos desconocidos se ignoran.

## 5. Efectos

### 5.1. Ventas (G5)

- Solo se procesan los eventos con `datos.canal = "RETAIL"`; los demás se registran como `descartado`.
- `pedido.pagado` y `pedido.entregado`: quedan registrados en `ret_evento_recibido` con el `pedidoId`, como confirmación de que Ventas tiene el pedido.
- `pedido.anulado`: además aparece en la torre de control (F11) como **alerta "Pedido anulado por Ventas"**, con el `pedidoId` y el `motivo`.

### 5.2. Seguridad (G7)

Se mantiene `ret_acceso_usuario` (un registro por `usuario_id`): `bloqueado_hasta`, `desactivado`, `tokens_validos_desde` y `ultimo_evento_en`.

| Evento | Efecto |
|---|---|
| `usuario.bloqueado` | `bloqueado_hasta = datos.hasta`, o "indefinido" si es `null` |
| `usuario.desbloqueado` | `bloqueado_hasta = null` |
| `usuario.desactivado` | `desactivado = true` |
| `usuario.reactivado` | `desactivado = false` (no crea personal) |
| `usuario.roles_cambiados` | `tokens_validos_desde = fecha`: los tokens emitidos antes dejan de servir |

**Orden:** si `fecha` es anterior a `ultimo_evento_en` de ese usuario, el evento se registra y se descarta.

**Control en cada petición autenticada:** después de validar el JWT, si el `sub` tiene un bloqueo vigente (`bloqueado_hasta` en el futuro o indefinido), está desactivado, o el `iat` del token es anterior a `tokens_validos_desde`, la respuesta es `403 USUARIO_BLOQUEADO`. Un bloqueo con `hasta` vencido ya no aplica, aunque nunca llegue `usuario.desbloqueado`.

## 6. Criterios de aceptación

**Evento de Ventas procesado una vez**
- **Dado** un `pedido.anulado` de canal RETAIL con `idEvento` E1,
- **cuando** llega dos veces a `retail.eventos-pedido.q`,
- **entonces** existe un solo registro E1, la torre de control muestra una sola alerta y la métrica suma `procesado` 1 y `duplicado` 1.

**Mensaje inválido**
- **Dado** un mensaje que no es JSON,
- **cuando** llega a la cola,
- **entonces** termina en `retail.eventos-pedido.dlq` y los siguientes mensajes se siguen procesando.

**Vendedor bloqueado**
- **Dado** un vendedor con token vigente,
- **cuando** llega `usuario.bloqueado` con `hasta = null` para su `sub`,
- **entonces** su siguiente petición al POS recibe `403 USUARIO_BLOQUEADO`.

**Bloqueo vencido**
- **Dado** un `usuario.bloqueado` con `hasta` en el pasado,
- **cuando** el vendedor hace una petición,
- **entonces** no recibe `403` por bloqueo.

**Evento desordenado**
- **Dado** que ya se procesó un `usuario.desbloqueado` con fecha T2,
- **cuando** llega un `usuario.bloqueado` con fecha T1 < T2,
- **entonces** se descarta y el vendedor sigue con acceso.

**Broker caído**
- **Dado** que el broker no responde,
- **cuando** se registra una venta,
- **entonces** la venta se registra y `/actuator/health` sigue en `UP`.
