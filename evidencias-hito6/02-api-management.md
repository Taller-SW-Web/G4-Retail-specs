# API Management

Decisión: `Arquitectura/adr/ADR-001-api-management-propio.md`. Infraestructura: `G4-Retail-backend/infra/api-management/`.

| Pilar | Cómo se cumple | Evidencia |
| --- | --- | --- |
| Publicar | API `retail` importada del OpenAPI (`/v3/api-docs`); productos `retail-pos` y `retail-modulos` | Captura del portal: APIs y Products |
| Asegurar | Clave de suscripción (401 sin ella) + JWT de G7 + secreto de pasarela (`403 PASARELA_REQUERIDA` al saltarse el APIM) | `probar-apim.py` casos 1 a 4; `PasarelaFilterTest` |
| Limitar | `rate-limit` de 300 por minuto por suscripción → 429 con `Retry-After` | `probar-apim.py --limite` |
| Monitorear | Analytics del APIM por suscripción y el dashboard de Grafana | Captura de Analytics después de la demo |

En el POS, `VITE_APIM_KEY` envía la clave solo al backend de Retail (prueba `http.apim.test.ts`).

## Pendiente (Mihael)
- [ ] Crear el recurso con `desplegar.sh` en Cloud Shell.
- [ ] Salida de `probar-apim.py` con y sin `--limite`.
- [ ] Capturas del portal: API, productos, suscripciones, política y Analytics.
