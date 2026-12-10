# ADR-002: consumir eventos de G5 y G7 por RabbitMQ en sus propios brokers

- **Estado:** aceptado (Hito 6, 10/12/2026)
- **Specs:** `specs/generales/eventos-asincronos.md`, contrato v0.6.0 §2.10.

## Contexto
La integración entre módulos era solo síncrona (REST), salvo el outbox de incidencias hacia G6.
Dos hechos de otros módulos importan a Retail y no deberían depender de que Retail pregunte:
- G5 anula un pedido del canal RETAIL (pago rechazado, stock agotado): la tienda debe enterarse.
- G7 bloquea o da de baja a un vendedor: su token sigue vigente hasta una hora y debe dejar de servir ya.
G5 publica en `ventas.eventos` y G7 en `seguridad.usuarios`, cada uno en su propio CloudAMQP.

## Decisión
- Retail **se suscribe** con una cola propia en cada broker (`retail.eventos-pedido.q` y `retail.usuarios`),
  cada una con su **DLQ**. Una conexión por broker, apagada si su URL está vacía.
- **Al menos una vez + idempotencia:** el id del evento es la clave primaria de `RET_EVENTO_RECIBIDO`,
  y el ACK se envía después de confirmar la transacción.
- **3 reintentos** con espera creciente; los mensajes ilegibles van directo a la DLQ.
- G7: el estado se guarda en `RET_ACCESO_USUARIO`, se respeta `hasta` y se descartan los eventos más viejos
  que el último aplicado.

## Alternativas descartadas
- **Webhooks HTTP:** el productor tendría que reintentar y conocer nuestra URL; sin cola, se pierden eventos.
- **Consultar periódicamente a G5/G7:** latencia alta y carga innecesaria sobre sus APIs.
- **Un broker propio y que ellos publiquen ahí:** les exige cambiar su código a días de la entrega.

## Consecuencias
- (+) Bajo acoplamiento temporal: si Retail cae, los eventos esperan en la cola.
- (+) Se prueba con brokers reales (Testcontainers) y el script `publicar-prueba.py`.
- (−) Dependemos de que G5 y G7 nos den credenciales y permisos sobre sus brokers.
- (−) Dos tablas nuevas; la migración se ejecuta en Supabase antes de activar las URLs.
