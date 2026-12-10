# Evidencias del Hito 6

Un documento por criterio de la rúbrica. Cada uno indica qué está probado en código (con la prueba
automatizada que lo respalda) y qué falta capturar en producción. Las capturas de producción las
completa Mihael siguiendo `assets/PENDIENTES-MIHAEL-MANANA.md` (uso interno).

| Criterio | Documento | Estado |
| --- | --- | --- |
| Seguridad OWASP: antes y después | [01-seguridad-owasp.md](01-seguridad-owasp.md) | Código y pruebas listos; faltan capturas de ZAP y del token real |
| API Management | [02-api-management.md](02-api-management.md) | Infraestructura como código lista; falta crear el recurso en Azure |
| Asincronía e integración | [03-asincronia-integracion.md](03-asincronia-integracion.md) | Probado con RabbitMQ real en contenedor; falta el broker de G5 y G7 |
| Observabilidad | [04-observabilidad.md](04-observabilidad.md) | Health, métricas y agente probados; falta la cuenta de Grafana Cloud |
| Rendimiento | [05-rendimiento.md](05-rendimiento.md) | Carga y estrés ejecutados en local con PostgreSQL |
| UI/UX | [06-ux.md](06-ux.md) | Hallazgos de la heurística S11 corregidos y probados |
| Arquitectura | `../Arquitectura/` | Diagramas del Hito 6 y tres ADR |
