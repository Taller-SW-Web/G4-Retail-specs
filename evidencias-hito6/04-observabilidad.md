# Observabilidad

Spec: `specs/generales/observabilidad.md`. Decisión: `Arquitectura/adr/ADR-003-observabilidad-grafana-cloud.md`.
Guía y artefactos: `G4-Retail-backend/infra/observabilidad/`.

| Pilar | Qué hay | Probado |
| --- | --- | --- |
| Health | `/actuator/health` público, sin detalles, revisa la BD; `/actuator/env` y `/actuator/metrics` no se exponen | `HealthActuatorIntegrationTest` |
| Métricas de negocio | `retail.ventas` (resultado, método), `retail.ventas.monto`, `retail.outbox.pendientes/fallidos/antiguedad`, `retail.eventos.recibidos`, `retail.seguridad.rechazos` | `MetricasRetailTest`, `MetricasOutboxTest` |
| Métricas técnicas, trazas y logs | Agente de OpenTelemetry v2.34.0 en el `Dockerfile`; se activa solo con `OTEL_EXPORTER_OTLP_ENDPOINT` | Docker: sin agente 349 MiB; con agente arranca y responde 200 (487 MiB) |
| Correlación | `X-Correlation-Id` en logs y en las llamadas a G5, G6 y G7 (desde el Hito 5, `TrazabilidadFilter`) | Las trazas de OpenTelemetry lo complementan |
| Dashboard | `dashboard-retail.json`: 3 secciones y 15 gráficos (negocio, API y JVM, integraciones) | Importable en Grafana |
| Alertas | `alertas-retail.yaml`: errores 5xx > 5 %, p95 > 2 s, incidencias que no llegan a G6, más de 30 rechazos de seguridad en 5 min | Importable en Grafana |

## Resultado en producción (10/12/2026)

- Stack de Grafana Cloud en US East; token OTLP de solo escritura (`g4-retail-backend-railway`).
- Railway: `OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_EXPORTER_OTLP_HEADERS`, `OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf`,
  `OTEL_SERVICE_NAME=g4-retail-backend`, `OTEL_RESOURCE_ATTRIBUTES=deployment.environment=produccion` y
  `OTEL_INSTRUMENTATION_MICROMETER_ENABLED=true`. `JAVA_TOOL_OPTIONS` sube el metaspace a 256 MB por el agente.
- **Hallazgo:** el agente 2.x trae apagado el puente de Micrometer. Sin
  `OTEL_INSTRUMENTATION_MICROMETER_ENABLED=true` llegaban las métricas HTTP y JVM, pero no las `retail_*`.
- Llegan a Prometheus: `http_server_request_duration_seconds` por ruta, `http_client_request_duration_seconds`
  hacia `g5-api-gateway.onrender.com`, `apim-g6-productos-chile.azure-api.net` y `g7-auth-service.onrender.com`,
  JVM, pool de BD y `retail_outbox_*`. Las series `retail_ventas*` y `retail_seguridad_rechazos*` aparecen con
  el primer evento.
- Dashboard importado: `/d/retail-g4-pos`. Carpeta de alertas `Retail G4` con las 4 reglas del YAML
  (umbral como expresión de Grafana) y el contact point de correo `retail-g4-correo`.

### Dashboard con datos de producción (10/12/2026, 19:30)

![Dashboard Retail G4](capturas/grafana-dashboard.png)

Se ve la venta con tarjeta (`registrada · TARJETA_POS`), el outbox hacia G6 con un evento fallido (abajo),
la latencia por ruta, el heap de la JVM, el pool de la BD y la latencia hacia G5, G6 y G7.

### Un fallo real rastreado con los logs

Al reportar en F12 una prenda sin stock (`NIK-PARK3-W-BV6860-NEG-XS`), G6 respondió 409
`STOCK_INSUFICIENTE`. En Grafana (Loki, `service_name="g4-retail-backend"`) aparecen las tres líneas:
el registro en `PENDIENTE_REPORTE`, el evento del outbox y el rechazo `FALLIDO tras 1 intentos`, con el
`correlationId` de G6 (`0840f521-…`) para pedirles su lado. El panel «Outbox hacia G6» marca el fallido y la
regla `RetailIncidenciasSinLlegarAG6` lo vigila. La misma prueba con una prenda con stock
(`PUM-703441-04-BLA-L`) pasó a `EN_CUARENTENA` en segundos.

### Errores periódicos hacia G5 (10/12, 20:40)

El panel «Errores hacia otros módulos» marcaba ~0,2 errores por minuto. En las últimas 3 h fueron 23 respuestas
`400` de `g5-api-gateway.onrender.com`, todas del job que reintenta cada 5 minutos el pedido del cambio
`CAMB-2026-000001` (trazas `CambioPedidosPendientesJob.reintentar`). Ese pedido se armó hace más de 72 h y G5
rechaza una `fechaVenta` tan antigua (`FECHA_VENTA_FUERA_DE_RANGO`). El problema es nuestro: un rechazo
definitivo no debería reintentarse. Desde el 10/12 los logs traen el `correlationId` como etiqueta en Loki.

**Corregido en la versión 0.2.2 (10/12, 22:16).** Ahora el cambio que Ventas rechaza en el reintento queda
`RECHAZADO` y ya no se reenvía; el log lee el campo `codigo` de G5. El último reintento, a las 22:21, registró
`FECHA_VENTA_FUERA_DE_RANGO`, lo que confirma la causa. Desde el ciclo de las 22:26 no hay más 400 hacia G5.

## Pendiente (Mihael)
- [x] Cuenta de Grafana Cloud y variables `OTEL_*` en Railway.
- [x] Dashboard con datos reales (arriba).
- [x] Lista de alertas (abajo). La regla `RetailIncidenciasSinLlegarAG6` tenía un error de PromQL al pasarla a
  Grafana (`max(a, b)` no es válido); se corrigió el 10/12 y ahora se dispara por la incidencia que G6 rechazó.
- [x] Captura de una traza que cruce a G5 o G6 (Explore → Tempo): `capturas/g5-cambio-201-traza.jpg`, el `POST /api/v1/pedidos` a G5 con 201.

![Reglas de alerta](capturas/grafana-alertas.png)
- [ ] Opcional: chequeo sintético a `/actuator/health` (Testing & synthetics).
