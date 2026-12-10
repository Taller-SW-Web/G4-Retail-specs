# Seguridad: casos OWASP Top 10:2025, antes y después

Spec: `specs/generales/seguridad.md` (SEG-1 a SEG-8). Cada caso tiene una prueba automatizada que
falla con el código anterior y pasa con el nuevo.

| # | OWASP 2025 | Antes | Después | Prueba |
| --- | --- | --- | --- | --- |
| 1 | **A07** Fallas de autenticación | Se aceptaba cualquier JWT firmado con el JWKS de G7, sin revisar el emisor. Una cabecera ilegible se trataba como HS256 en un `catch` silencioso. | Se exige `iss` y, si se configura, `aud` (SEG-1, SEG-2). La cabecera ilegible da `401 TOKEN_INVALIDO` (SEG-3). | `SeguridadConfigTest`: emisor ajeno, sin `iss`, `aud` ajena y cabecera ilegible → 401; emisor correcto → 200 |
| 2 | **A01** Control de acceso / **A06** Diseño inseguro | El límite de peticiones sin sesión tomaba el primer valor de `X-Forwarded-For`: con un valor distinto en cada petición nunca se llegaba al 429. | Se usa la IP que entrega el proxy de Railway (`X-Real-IP`) o la de la conexión (SEG-4). | `LimitePeticionesFilterTest`: 130 peticiones con XFF distintos → 429 desde la 121 |
| 3 | **A09** Fallas de registro (inyección en logs) | Valores del cliente y de G5/G6 iban al log tal cual. CodeQL marcaba 12 alertas `java/log-injection`. | `Logs.seguro(...)` escapa saltos de línea y caracteres de control y corta a 500 caracteres (SEG-5). Se aplicó en las 8 clases señaladas. | `LogsTest`: un valor con `\r\n` no crea una línea nueva en el log |
| 4 | **A02** Configuración insegura | El POS en Vercel no enviaba cabeceras de seguridad (ZAP: falta CSP, anti-clickjacking y HSTS). | `vercel.json` agrega CSP sin scripts inline, `X-Frame-Options: DENY`, HSTS, `nosniff`, `Referrer-Policy` y `Permissions-Policy` (SEG-6). | `cabecerasVercel.test.ts` (frontend). `vite preview` sirve las mismas cabeceras |
| 5 | **A01** Control de acceso | Un vendedor bloqueado en G7 seguía operando hasta que vencía su token (hasta una hora). | El evento `usuario.bloqueado` de G7 corta el acceso con `403 USUARIO_BLOQUEADO` (SEG-8). | `EventosRabbitIntegrationTest`: bloqueo → 403, desbloqueo → 200 |
| 6 | **A02** Configuración insegura | El backend en Railway era accesible directamente, sin pasar por ningún control. | Con la pasarela activa, lo que no pase por el APIM recibe `403 PASARELA_REQUERIDA` (SEG-7). | `PasarelaFilterTest` |

## Dependencias (A03, cadena de suministro)
Trivy marcaba CVE-2026-47884 y CVE-2026-47890 en Spring 6.2.19. Ninguna aplica a Retail y no hay
parche en la rama 6.2.x. Quedan como excepción documentada en `.trivyignore`, con su justificación
y una fecha de revisión (31/01/2027). Migrar a Spring Boot 4 a días de la exposición era más riesgoso.

## Riesgos aceptados
Ver `specs/generales/seguridad.md` §5: token en `localStorage` (mitigado por la CSP), CSRF no aplica
(no hay cookies de sesión) y las CVE anteriores.

## Capturas pendientes (producción)
- [ ] ZAP baseline contra Vercel: antes (informe del Hito 5) y después (tras desplegar `vercel.json`).
- [ ] securityheaders.com del POS: antes F, después A.
- [ ] Respuesta 401 de un token con emisor ajeno contra Railway (después de definir `RETAIL_SEGURIDAD_ISSUER`).
- [ ] Panel de CodeQL con las alertas de log injection cerradas.
