# API Management

Decisión: `Arquitectura/adr/ADR-001-api-management-propio.md`. Infraestructura: `G4-Retail-backend/infra/api-management/`.

| Pilar | Cómo se cumple | Evidencia |
| --- | --- | --- |
| Publicar | API `retail` importada del OpenAPI (`/v3/api-docs`); productos `retail-pos` y `retail-modulos` | Captura del portal: APIs y Products |
| Asegurar | Clave de suscripción (401 sin ella) + JWT de G7 + secreto de pasarela (`403 PASARELA_REQUERIDA` al saltarse el APIM) | `probar-apim.py` casos 1 a 4; `PasarelaFilterTest` |
| Limitar | `rate-limit` de 300 por minuto por suscripción → 429 con `Retry-After` | `probar-apim.py --limite` |
| Monitorear | Analytics del APIM por suscripción y el dashboard de Grafana | Captura de Analytics después de la demo |

En el POS, `VITE_APIM_KEY` envía la clave solo al backend de Retail (prueba `http.apim.test.ts`).

## Resultado en Azure (10/12/2026)

- Servicio `g4-retail-apim` (Consumption) en `centralus`, gateway `https://g4-retail-apim.azure-api.net`.
  Azure for Students solo permite `chilecentral`, `canadacentral`, `westus`, `mexicocentral` y `centralus`;
  el primer intento en `eastus2` fue rechazado por la política `RequestDisallowedByAzure`.
- `probar-apim.py` desde Cloud Shell (`capturas/apim-401-200-401.png`):
  1. sin clave de suscripción → **401**;
  2. con clave, `/health` → **200**;
  3. con clave y sin JWT → **401** (lo rechaza el backend).
- `probar-apim.py --limite` (`capturas/apim-limite-429.png`): primera **429** en la petición 272, con
  `Retry-After: 12`. Llega antes de la 301 porque las peticiones de la prueba anterior cuentan en la misma ventana de 60 s.
- CORS: desde `https://g4-retail-frontend-gamma.vercel.app` el navegador lee las respuestas del APIM
  (preflight aceptado por la política `<cors>`).

## Pendiente (Mihael)
- [x] Crear el recurso con `desplegar.sh` en Cloud Shell.
- [x] Salida de `probar-apim.py` con y sin `--limite`.
- [x] Poner `VITE_API_URL` y `VITE_APIM_KEY` en Vercel y redesplegar (la clave no se copia al chat).
- [x] Con el POS funcionando por el APIM, `RETAIL_PASARELA_SECRETO` en Railway.
- [x] Capturas del portal: API, suscripciones y métricas por código de respuesta.

## Producción (10/12/2026)
- El POS de Vercel usa `VITE_API_URL=https://g4-retail-apim.azure-api.net`: la venta `PED-2026-00155`
  (boleta `B001-00000016`) pasó por el APIM (`POST /ventas` 201).
- Con `RETAIL_PASARELA_SECRETO` en Railway, el backend directo responde 403 `PASARELA_REQUERIDA`; el health
  sigue en 200 para el monitoreo de Railway.
- La primera llamada tras un rato sin tráfico tarda ~12 s (arranque en frío del plan Consumption).
- Con la pasarela ya cerrada, otra venta por el APIM el 10/12 a las 20:40: `PED-2026-00156` (boleta
  `B001-00000017`) y un cambio de prenda (`CAMB-2026-000002`). Todo el tráfico del POS va por el APIM.

![API publicada](capturas/azure-apim-apis.png)
![Suscripciones por consumidor (claves ocultas)](capturas/apim-suscripciones.png)
![Peticiones por código de respuesta: 200, 429 de la prueba de límite, 401 y 404](capturas/azure-apim-metricas.png)
