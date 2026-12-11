# Rendimiento (copia de G4-Retail-backend/performance/INFORME-H6.md)

**Entorno:** backend `g4-retail-backend` (imagen del Hito 6) en Docker con **1 CPU y 1 GB**, como en
Railway, perfil `local,mock` (G5, G6 y G7 simulados) y **PostgreSQL 16** en otro contenedor. k6 corre en
la misma máquina, en Docker. Rutas: perfil, catálogo, escaneo por código de barras y cálculo del carrito.
Resultados crudos en `resultados/`.

| Prueba | Carga | Peticiones | rps | p50 | p95 | p99 | Errores | Umbral |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Carga (`carga.js`) | 20 → 100 usuarios, 4 min | 55 684 | 231 | 2 ms | 62 ms | — | 0 % | p95 < 500 ms ✅ |
| Estrés (`estres.js`) | 10 → 600 peticiones/s | 72 291 | 219 | 1 ms | 7 ms | 54 ms | 0 % | p95 < 500 ms ✅ |
| Estrés (`MAX_RPS=2000`) | 167 → 2000 peticiones/s | 184 133 | 558 | 646 ms | 2 465 ms | 2 895 ms | 0 % | p95 < 500 ms ❌ |

## Punto de quiebre
- Hasta **600 peticiones/s** la latencia no se mueve (p95 de 7 ms).
- Por encima, el contenedor llega al **100 % de CPU**: el servidor procesa como máximo unas
  **560 peticiones/s** de media y el resto espera en cola. El p95 sube a 2,5 s, pero **no hay errores**:
  la degradación es por latencia, no por fallas.
- **Cuello de botella:** la CPU del contenedor (1 vCPU). La memoria se mantuvo en ~480 MB de 1 GB y
  PostgreSQL bajo 30 % de CPU.

## Lectura para el negocio
Supuesto: una caja que escanea sin parar genera unas 2 peticiones por segundo. Con eso, 600 peticiones
por segundo equivalen a unas **300 cajas a la vez** antes de notar lentitud.

## Mejoras posibles
1. Subir a 2 vCPU en Railway: la CPU es el único recurso saturado.
2. Cachear el catálogo de G6 unos segundos (hoy cada escaneo consulta el catálogo).
3. En la nube, el límite real lo ponen G5 y G6 (latencias de 200 a 800 ms) y el APIM (300 por minuto
   por suscripción): repetir `carga.js` con `MODO=nube` para medirlo (ver abajo).

## Corrida en la nube (pendiente, la lanza Mihael)
Va por el APIM, porque Railway directo responde 403 `PASARELA_REQUERIDA` desde el 10/12. Solo catálogo y
escaneo (`RUTAS=catalogo,escaneo`): `carritos/calcular` llama a las promociones de G6 en cada petición, y
G6 pidió que la prueba no los golpee. Con 2 usuarios (~4 peticiones/s) queda por debajo del límite de
300 por minuto del APIM y mide la latencia real.

```bash
docker run --rm -v "$PWD/performance/k6:/scripts:ro" -v "$PWD/performance/resultados:/resultados" \
  -e MODO=nube -e BASE_URL=https://g4-retail-apim.azure-api.net -e TOKEN="$TOKEN" -e APIM_KEY="$APIM_KEY" \
  -e RUTAS=catalogo,escaneo \
  grafana/k6:latest run --quiet --vus 2 --duration 3m /scripts/carga.js
```

La primera llamada tarda ~12 s (APIM en frío): conviene abrir el POS un minuto antes.

## Limitaciones
- G5, G6 y G7 están simulados: se mide la capacidad propia de Retail, no la de la cadena completa.
- k6 y el backend comparten la máquina; en un servidor aparte los números serían algo mejores.
