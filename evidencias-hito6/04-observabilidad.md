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

## Pendiente (Mihael)
- [x] Cuenta de Grafana Cloud y variables `OTEL_*` en Railway.
- [ ] Capturas: dashboard con datos reales, una traza que cruce a G5 o G6 y la lista de alertas.
- [ ] Opcional: chequeo sintético a `/actuator/health` (Testing & synthetics).
