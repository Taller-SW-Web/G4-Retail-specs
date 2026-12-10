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

## Pendiente (Mihael)
- [ ] Cuenta de Grafana Cloud y variables `OTEL_*` en Railway.
- [ ] Capturas: dashboard con datos reales, una traza que cruce a G5 o G6 y la lista de alertas.
