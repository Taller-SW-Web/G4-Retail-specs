# Spec transversal — Observabilidad y alertas (Hito 6)

**Versión:** 1.0 · **Fecha:** 10/12/2026 · **Responsable:** Mihael (PO)
**Referencias:** TEO_12 (Monitoreo, observabilidad y buenas prácticas). **Herramienta decidida:** Grafana Cloud (métricas, logs y trazas) mediante OpenTelemetry.

## 1. ¿Por qué?

Entre el 29/11 y el 08/12 G6 retiró la URL que usaba Retail y nadie del equipo se enteró: el POS pudo pasar días sin catálogo. Hoy el backend solo tiene un health que siempre dice `UP` y logs de texto en Railway. No hay métricas, trazas ni alertas.

## 2. ¿Para qué?

Detectar en menos de 5 minutos que el POS no puede vender, saber si la causa es nuestra o de G5, G6 o G7, y medir el negocio (ventas, outbox, eventos recibidos).

## 3. Señales

### 3.1. Health

- `GET /actuator/health`: público; responde `UP` o `DOWN` sin detalles. Revisa la base de datos.
- `GET /api/v1/retail/health`: se mantiene para el heartbeat del POS (F10).
- Los brokers de eventos **no** cuentan para el health: si RabbitMQ falla, el POS sigue vendiendo.

### 3.2. Métricas (Micrometer, exportadas por OpenTelemetry)

| Métrica | Tipo | Etiquetas | Significado |
|---|---|---|---|
| `retail.ventas` | contador | `resultado` (`registrada`, `rechazada`), `metodo` | Ventas que intenta el POS |
| `retail.ventas.monto` | resumen (PEN) | — | Importe de las ventas registradas |
| `retail.outbox.pendientes` | gauge | — | Eventos del outbox en `PENDIENTE` |
| `retail.outbox.fallidos` | gauge | — | Eventos del outbox en `FALLIDO` |
| `retail.outbox.antiguedad` | gauge (s) | — | Edad del `PENDIENTE` más antiguo (0 si no hay) |
| `retail.eventos.recibidos` | contador | `origen` (`ventas`, `seguridad`), `resultado` (`procesado`, `duplicado`, `descartado`, `error`) | Mensajes de RabbitMQ consumidos |
| `retail.seguridad.rechazos` | contador | `motivo` (`token_invalido`, `acceso_denegado`, `limite`, `pasarela`, `usuario_bloqueado`) | 401, 403 y 429 |

Las métricas HTTP, de JVM, del pool de conexiones y de los clientes salientes hacia G5, G6 y G7 las aporta el agente de OpenTelemetry.

**Regla de cardinalidad:** ninguna etiqueta lleva SKU, documento, usuario, pedido ni URL con identificadores.

### 3.3. Logs y trazas

- Cada línea lleva el `correlationId` (MDC) y la traza de OpenTelemetry. El `X-Correlation-Id` ya se propaga a G5, G6 y G7.
- No se registran tokens, contraseñas ni documentos completos (`seguridad.md`, SEG-5).

## 4. Objetivos (SLO)

| SLI | Objetivo |
|---|---|
| Disponibilidad del health (monitoreo sintético cada minuto) | ≥ 99 % |
| p95 de las rutas propias (caja, contingencia, control) | < 500 ms |
| p95 de las rutas que llaman a otro módulo (catálogo, venta, pedidos) | < 2 s |
| Respuestas 5xx | < 1 % |

## 5. Alertas (Grafana Alerting → correo del grupo)

| Alerta | Condición | Severidad | Acción |
|---|---|---|---|
| POS caído | El monitoreo sintético falla 2 veces seguidas | Crítica | Railway → logs → rollback |
| Tasa de errores | 5xx > 5 % durante 5 min | Crítica | Revisar trazas: ¿qué dependencia falla? |
| POS lento | p95 > 2 s durante 5 min | Media | Comparar latencia de G5 y G6 con la propia |
| Incidencias sin llegar a G6 | `retail.outbox.antiguedad` > 300 s o `retail.outbox.fallidos` > 0 | Alta | Avisar a G6; el job reintenta |
| Abuso o ataque | > 30 rechazos de seguridad en 5 min | Media | Revisar origen en los logs |

Cada alerta incluye en el mensaje qué revisar, el enlace al dashboard y la severidad.

## 6. Criterios de aceptación

**Venta medida**
- **Dado** el backend con las métricas activas,
- **cuando** se registra una venta,
- **entonces** `retail.ventas{resultado="registrada"}` sube en 1 y `retail.ventas.monto` acumula su total.

**Outbox atascado**
- **Dado** un evento del outbox en `PENDIENTE` creado hace 10 minutos,
- **cuando** se lee la métrica,
- **entonces** `retail.outbox.antiguedad` es ≥ 600 y `retail.outbox.pendientes` ≥ 1.

**Health**
- **Dado** que la base de datos no responde,
- **cuando** se llama a `/actuator/health`,
- **entonces** responde `503` con `{"status":"DOWN"}` y sin detalles internos.

**Exportación opcional**
- **Dado** que `OTEL_EXPORTER_OTLP_ENDPOINT` no está definido,
- **cuando** arranca el contenedor,
- **entonces** arranca sin el agente de OpenTelemetry y con el mismo comportamiento de siempre.
