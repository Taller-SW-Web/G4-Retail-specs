# ADR-003: observabilidad con Micrometer, OpenTelemetry y Grafana Cloud

- **Estado:** aceptado (Hito 6, 10/12/2026)
- **Spec:** `specs/generales/observabilidad.md`.

## Contexto
Hasta el Hito 5 solo había logs en Railway con `X-Correlation-Id` y un health propio. No había métricas,
trazas, dashboards ni alertas, y la evaluación pide los tres pilares con evidencia.

## Decisión
- **Health:** Spring Boot Actuator, solo `/actuator/health`, público, sin detalles y con revisión de la BD.
- **Métricas de negocio:** Micrometer (`retail.ventas`, `retail.ventas.monto`, `retail.outbox.*`,
  `retail.eventos.recibidos`, `retail.seguridad.rechazos`).
- **Métricas técnicas, trazas y logs:** agente Java de OpenTelemetry, que exporta por OTLP a Grafana Cloud.
  Solo se activa si existe `OTEL_EXPORTER_OTLP_ENDPOINT`.
- **Dashboard y alertas** versionados en `infra/observabilidad/` (18 paneles y 4 reglas).

## Alternativas descartadas
- **Prometheus y Grafana en Railway:** dos servicios más con su memoria y su costo.
- **Azure Monitor:** atado a Azure, cuando el backend corre en Railway.
- **Solo los logs de Railway:** no dan métricas ni alertas.

## Consecuencias
- (+) Plan gratuito suficiente y trazas que cruzan las llamadas a G5, G6 y G7.
- (+) Sin la variable no cambia nada: el despliegue no se rompe.
- (−) El agente suma unos 140 MB de memoria y algo de arranque (medido en Docker: 349 → 487 MiB).
