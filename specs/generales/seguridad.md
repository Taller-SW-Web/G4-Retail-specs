# Spec transversal — Seguridad de la API y del POS (Hito 6)

**Versión:** 1.0 · **Fecha:** 10/12/2026 · **Responsable:** Mihael (PO)
**Referencias:** OWASP Top 10:2025, TEO_10 (Desarrollo seguro), `api-contracts.md` §2.4 y §2.8.

## 1. ¿Por qué?

Las revisiones del hito 5 (CodeQL, ZAP y lectura del código) dejaron cuatro riesgos abiertos:

1. El backend verifica la firma del JWT de Seguridad (G7), pero no **quién lo emitió ni para quién es**. Aceptaría un token de G7 emitido para otro sistema (A07).
2. El POS en Vercel no envía cabeceras de seguridad: un XSS o un `iframe` malicioso tienen vía libre, y el token vive en `localStorage` (A02).
3. Sin sesión, el límite de peticiones identifica al cliente por el primer valor de `X-Forwarded-For`, que el cliente puede escribir. Cambiándolo en cada petición, el límite nunca se alcanza (A06).
4. Unas 10 alertas `java/log-injection`: datos del cliente llegan al log sin sanear y permiten falsificar líneas (A09).

## 2. ¿Para qué?

Cerrar cada riesgo con un control verificable por una prueba automatizada y con evidencia antes/después.

## 3. Reglas

| # | Regla | Configuración |
|---|---|---|
| SEG-1 | Todo token RS256 se valida contra el JWKS de G7 y, además, su `iss` debe ser igual al emisor configurado | `RETAIL_SEGURIDAD_ISSUER`. Vacío: no se valida (modo compatible) |
| SEG-2 | Si se configura una audiencia, el claim `aud` del token debe contenerla | `RETAIL_SEGURIDAD_AUDIENCE`. Vacío: no se valida |
| SEG-3 | Un token con cabecera ilegible no se trata como HS256: se rechaza con `401 TOKEN_INVALIDO` | — |
| SEG-4 | El límite sin sesión identifica al cliente por la dirección que entrega el proxy de la plataforma, no por la que declara el cliente | `RETAIL_LIMITE_CABECERA_IP` (por defecto `X-Real-IP` en Railway); si no existe, la IP de la conexión |
| SEG-5 | Ningún valor que venga del cliente o de otro módulo se escribe en el log sin quitar saltos de línea y caracteres de control | utilidad `Logs.seguro(...)` |
| SEG-6 | El POS se sirve con CSP, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy` y `Permissions-Policy` | `vercel.json` |
| SEG-7 | Si se activa la pasarela, toda petición (salvo el health) debe traer la cabecera secreta que pone el API Management | `RETAIL_PASARELA_SECRETO`. Vacío: desactivado |
| SEG-8 | Los usuarios bloqueados o desactivados por G7 pierden acceso aunque su token siga vigente (ver `eventos-asincronos.md`) | — |

## 4. Criterios de aceptación

**SEG-1 · Token de otro emisor**
- **Dado** un token RS256 firmado con una clave del JWKS cuyo `iss` es `https://otro-emisor.example`, y el emisor configurado es el de G7,
- **cuando** llama a `GET /api/v1/retail/perfil`,
- **entonces** recibe `401` con `code = TOKEN_INVALIDO`.

**SEG-1 · Token correcto**
- **Dado** un token RS256 firmado por el JWKS con el `iss` configurado,
- **cuando** llama a una ruta protegida,
- **entonces** pasa el filtro de autenticación (no recibe `401`).

**SEG-2 · Audiencia**
- **Dado** una audiencia configurada y un token sin ella en `aud`,
- **cuando** llama a una ruta protegida,
- **entonces** recibe `401`.

**SEG-4 · Evasión del límite**
- **Dado** el límite de 120 peticiones por minuto,
- **cuando** un cliente sin sesión envía 130 peticiones con un `X-Forwarded-For` distinto en cada una, desde la misma dirección,
- **entonces** a partir de la 121 recibe `429` con `Retry-After`.

**SEG-5 · Inyección en logs**
- **Dado** un parámetro con `"\r\n2026-12-10 INFO venta aprobada"`,
- **cuando** se registra,
- **entonces** la línea del log no contiene saltos de línea y el texto se ve escapado.

**SEG-6 · Clickjacking**
- **Dado** una página externa que carga el POS en un `iframe`,
- **cuando** el navegador recibe la respuesta,
- **entonces** se niega a mostrarlo (`frame-ancestors 'none'`).

**SEG-7 · Pasarela**
- **Dado** el secreto configurado,
- **cuando** una petición llega directo a Railway sin la cabecera `X-Retail-Pasarela`,
- **entonces** recibe `403 PASARELA_REQUERIDA`; `/api/v1/retail/health` sigue respondiendo.

## 5. Riesgos aceptados

- **Token en `localStorage`.** Pasarlo a cookie `HttpOnly` exige que G7 emita la cookie en nuestro dominio, y no se puede antes del 12/12. Se mitiga con CSP (SEG-6), validación estricta (SEG-1 y SEG-2), expiración corta de G7 y corte de acceso por eventos (SEG-8).
- **CVE-2026-47884 y CVE-2026-47890** (Spring Framework 6.2.19): sin parche en 6.2.x. No aplican: Retail no usa `XsltView` ni respuestas SSE. Excepción en `.trivyignore`, a revisar el 31/01/2027 o cuando haya parche.
- **CSRF desactivado.** La API no usa cookies de sesión; el token viaja en `Authorization`.
