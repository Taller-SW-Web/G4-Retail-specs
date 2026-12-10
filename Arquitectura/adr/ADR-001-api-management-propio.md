# ADR-001: API Management propio en Azure, delante del backend de Retail

- **Estado:** aceptado (Hito 6, 10/12/2026)
- **Contexto de negocio:** criterio "API Management (publicar, asegurar, limitar, monitorear)" del Hito 6.

## Contexto
Hasta el Hito 5 el POS llamaba directo a Railway. El backend ya limitaba peticiones con un filtro
propio (`LimitePeticionesFilter`), pero no había publicación ni claves por consumidor, y la evaluación
del Hito 5 dio 0 en este criterio. Además, G6 retiró su API Management el 29/11 y G7 mantiene el suyo:
no podíamos depender de un APIM ajeno.

## Decisión
Un **Azure API Management Consumption** propio (`infra/api-management/`):
- **Publicar:** API `retail` importada del OpenAPI del backend, en los productos `retail-pos` (el POS)
  y `retail-modulos` (G5, G6 y G7).
- **Asegurar:** clave de suscripción obligatoria. El JWT de G7 se sigue validando en el backend.
  El APIM agrega `X-Retail-Pasarela` con un secreto y el backend rechaza lo que no pase por él (403).
- **Limitar:** 300 peticiones por minuto por suscripción (429 con `Retry-After`). El filtro del backend
  queda como segunda línea.
- **Monitorear:** analítica del APIM por suscripción y métricas del backend en Grafana Cloud.

## Alternativas descartadas
- **Usar el APIM de G7:** dependeríamos de su disponibilidad y de sus cambios en plena demo.
- **Solo el filtro del backend:** no publica ni identifica consumidores.
- **Kong o NGINX en Railway:** otro servicio que mantener y pagar; Consumption no tiene costo fijo.

## Consecuencias
- (+) Cumple los cuatro pilares con evidencia en el portal.
- (+) Volver atrás es cambiar dos variables (`VITE_API_URL` y `RETAIL_PASARELA_SECRETO`).
- (−) Consumption tiene arranque en frío: la primera petición después de un rato tarda más.
- (−) Un salto más en la latencia; se mide con k6 a través del APIM.
