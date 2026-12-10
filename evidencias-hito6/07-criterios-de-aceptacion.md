# Criterios de aceptación F01–F12

Revisión del 10/12/2026. Una casilla de las specs se marca solo si hay una prueba automatizada que la
demuestra (backend: `@DisplayName` de JUnit; frontend: `it(...)` de Vitest y `e2e/venta.cjs`).

- **Marcados:** 118 de 142.
- **Sin marcar:** 24. No significa que no funcionen; significa que ninguna prueba los demuestra todavía.

## Sin prueba que los demuestre

| Spec | Criterio | Qué falta |
| --- | --- | --- |
| F01 | Spinner y bloqueo de doble clic en el login | Prueba de `LoginPage` con envío pendiente |
| F01 | Todas las peticiones llevan `Authorization: Bearer` | Prueba de `http.ts` con token en sesión |
| F01 | Token vencido vuelve al login **con aviso** | La redirección está probada; el aviso no |
| F02 | `EmptyState` en búsqueda sin coincidencias | El backend devuelve página vacía (probado); falta la pantalla |
| F02 | Talla en un solo clic; modal navegable con teclado | Prueba de accesibilidad del modal |
| F03 | DNI registrado en < 500 ms con autocompletado | Falta medir el tiempo; F3 depende de G7 |
| F03 | `Enter` busca; desvincular cliente con un clic | Pruebas de `CustomerSection` |
| F04 | Cobro deshabilitado con 0 ítems | Verificado a mano en producción el 10/12; falta la prueba |
| F05 | Stock de la tienda baja en las unidades vendidas | El stock es de G6; Retail no lo descuenta |
| F05 | Serie B001 y correlativo único | Verificado en producción (`B001-00000014`); falta la prueba |
| F05 | Ticket de regalo **sin importes** | Probado que se emite; falta probar que no trae importes |
| F05 | "Nueva venta" deja la terminal en blanco | Prueba de la pantalla de comprobante |
| F07 | Los pedidos con despacho nunca aparecen en la bandeja | El filtro lo hace G5; falta una prueba del adaptador |
| F08 | Sin turno abierto el POS exige la apertura | Verificado a mano; falta la prueba |
| F09 | Boleta recuperada tras reiniciar el backend | Prueba con Testcontainers y reinicio del contexto |
| F09 | Rechazo de una venta no confirmada | Solo está probada la boleta inexistente |
| F09 | La inspección guarda empaque **y vendedor** | Probado el empaque; falta el vendedor |
| F09 | El arqueo suma solo la diferencia cobrada | Prueba del Reporte Z con un cambio de mayor valor |
| F09 | Movimientos de inventario del cambio | Prueba del puerto de inventario |
| F10 | Al volver la red se sincroniza sin intervención | Probada la sincronización; falta probar que se dispara sola |
| F10 | Reintento sin duplicar por UUID | Prueba de idempotencia en el envío de contingencia |
| F12 | CA-RF34-02: el acta reporta el ajuste a G6 | Ya no aplica: el ajuste de discrepancia está prohibido para Retail (G4-P0-05, tarea B6). Conviene tachar el criterio |
