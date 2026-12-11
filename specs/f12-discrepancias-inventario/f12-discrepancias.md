# Spec — F12: Gestión de Discrepancias y Prendas no Ubicadas (v1.0)

### Responsables: Angie (DBA), Guillermo (QA) & Maylle (Arquitectura)
### Requerimientos Funcionales Incluidos: RF-32, RF-33, RF-34
### Prioridad: Could have (Secundario / Opcional para Hito 3)

---

## 1. Visión General del Módulo

Durante la rutina operativa en el mostrador o depósito de tienda física ocurren incidencias con los productos: una prenda en exhibición o probador se mancha con maquillaje, un cliente daña una costura al medirse una talla ajustada, o el sistema indica stock disponible pero físicamente la caja no aparece en el almacén (extravío o faltante). 

La funcionalidad **F12** permite al personal de tienda reportar de forma ágil incidencias sobre prendas específicas, ponerlas de inmediato en cuarentena preventiva bloqueando su venta en el mostrador (POS), emitir actas oficiales de discrepancia/merma con código correlativo e informar formalmente al módulo de *Productos y Ofertas* para el decremento contable del stock.

---

## 2. Requerimientos Funcionales Detallados

---

### <a id="rf-32"></a>RF-32: Reporte de Prenda Dañada o No Ubicada en Mostrador

#### ¿Por qué? (Problema)
Si el vendedor detecta una prenda rota, manchada o extraviada y no tiene forma de registrar la novedad al instante, el sistema sigue mostrando esa unidad como vendible, ocasionando que otros vendedores la prometan o que un cliente la agregue a su carrito para luego sufrir una cancelación forzada en caja.

#### ¿Para qué? (Objetivo)
Permitir al personal de tienda reportar ágilmente una incidencia física sobre un artículo específico mediante escaneo de su código de barras o búsqueda por SKU, seleccionando la tipología de falla (*"Prenda manchada en probador"*, *"Costura o tela dañada"*, *"Falla de confección"*, *"Artículo extraviado / no ubicado físicamente"*), adjuntando descripción y generando el registro formal de la discrepancia.

#### Alcance
* **Incluido:** Modal de captura rápida de incidencia en catálogo; búsqueda o pistoleo del SKU de la prenda; selector de tipo de falla con opciones predeterminadas de tienda deportiva (`MANCHADO_PROBADOR`, `COSTURA_ROTA`, `EXTRAVIO_NO_UBICADO`, `DEFECTO_FABRICA`); campo de observaciones; adjunto opcional de URL de foto/evidencia; persistencia en la tabla `RET_INCIDENCIA_INVENTARIO`.
* **Excluido:** Retiro físico del producto hacia la trastienda (acción manual del personal) y peritaje contable de seguros.

#### Comportamiento Técnico y de Flujo
1. Expone `POST /api/v1/retail/inventario/incidencias`:
   * Verifica token Bearer del vendedor con turno activo.
   * Valida campos obligatorios: `varianteSkuId`, `tipoFalla`, `detalleObservacion` (mínimo 5 caracteres).
   * Asocia la tienda del vendedor (`tienda_id`) y marca temporal de auditoría.
2. Inserta el registro en `RET_INCIDENCIA_INVENTARIO` con `estado_cuarentena = 'EN_CUARENTENA'`.
3. Dispara la orden de bloqueo preventivo en mostrador (RF-33).
4. Retorna `201 Created` con el ID de la incidencia y la confirmación de puesta en cuarentena.

#### Criterios de Aceptación (RF-32)
- [x] **CA-RF32-01:** Escanear el código de barras de una prenda rota en el modal carga automáticamente su nombre, SKU y talla/color.
- [x] **CA-RF32-02:** Seleccionar el motivo "Costura dañada" y confirmar guarda la incidencia en estado `EN_CUARENTENA`.
- [x] **CA-RF32-03:** El sistema asocia automáticamente el vendedor autenticado que reportó el incidente para control de calidad y auditoría.
- [x] **CA-RF32-04:** Enviar el formulario sin seleccionar tipo de falla muestra validación de campo requerido.

---

### <a id="rf-33"></a>RF-33: Puesta en Cuarentena y Bloqueo Temporal en POS

#### ¿Por qué? (Problema)
Cuando una prenda sufre una avería o se pierde en mostrador, si el bloqueo no se refleja de inmediato en los terminales de la tienda, otro vendedor que esté atendiendo a otro cliente al mismo tiempo podría agregar esa misma unidad al carrito e intentar cobrarla, causando frustración y mala experiencia de compra.

#### ¿Para qué? (Objetivo)
Asegurar que inmediatamente tras el registro de una incidencia (RF-32), la unidad afectada pase a estado **En Cuarentena / Bloqueada para Venta en Mostrador**: descontándose de forma provisional del stock disponible en tienda visible en el POS, impidiendo su selección en el catálogo y bloqueando su adición a nuevos carritos de venta.

#### Alcance
* **Incluido:** Reducción inmediata en 1 unidad del `stockDisponible` local en memoria/caché de la tienda; etiquetado visual del SKU como *"Artículo en Cuarentena"* en la matriz de variantes; rechazo automático en el carrito POS si se intenta forzar la adición por código de barras; bandeja interna *"Artículos en Cuarentena de la Tienda"* accesible por el jefe de tienda o cajero principal (`GET /api/v1/retail/inventario/cuarentena`).
* **Excluido:** Bloqueo en canales web o chatbot (se gestiona al sincronizar la baja con Productos en RF-34).

#### Comportamiento Técnico y de Flujo
1. Al confirmarse la incidencia (RF-32):
   * Actualiza el contador local de stock vendible para esa tienda y SKU: `stock_disponible = stock_disponible - 1`.
   * Mantiene el registro en estado `EN_CUARENTENA`.
2. Expone `GET /api/v1/retail/inventario/cuarentena`:
   * Retorna la lista de todas las prendas actualmente retenidas en la tienda física que no han sido devueltas al almacén central ni dadas de baja definitiva.
3. En el POS:
   * Si el stock disponible de la talla cae a 0, la talla se deshabilita visualmente (`🚫 No disponible (En revisión física)`).
   * Si se escanea el código de barras de un ítem en cuarentena, emite sonido de error y modal de advertencia impidiendo la adición al carrito.
   * Respaldo en el backend: `POST /api/v1/retail/carritos/calcular` rechaza el SKU con `422 SKU_EN_CUARENTENA` aunque la SPA no lo haya bloqueado (contrato §5.4).
4. **Rechazo de Inventory (siguiente paso, fuera del Hito 6).** Se propuso el 10/12 y no se implementa en este hito: no hubo tiempo de construirlo y probarlo con G6 antes de la exposición. Mientras tanto, el rechazo queda visible para el equipo en el outbox (`FALLIDO`) y en Grafana. Si Inventory (G6) rechaza el reporte de forma definitiva (el evento del outbox queda `FALLIDO`, por ejemplo `409 STOCK_INSUFICIENTE`), la incidencia pasa a `RECHAZADA_INVENTARIO` y guarda en `ultimo_error_reporte` el código que devolvió G6. Hoy se queda en `PENDIENTE_REPORTE` y el POS la sigue mostrando «Pendiente de Inventario», como si todavía fuera a llegar.
   * Sigue en la cuarentena activa: la prenda está dañada o no se ubica, así que no se vuelve a vender en mostrador.
   * La bandeja la muestra como «Rechazada por Inventario», en tono de error, con el motivo de G6.
   * No entra en un acta de merma (`409 INCIDENCIA_NO_EN_CUARENTENA`): Inventory no la tiene registrada. Se regulariza a mano con G6.

#### Criterios de Aceptación (RF-33)
- [x] **CA-RF33-01:** Reportar una prenda con stock de 1 unidad inactiva la talla para la venta en el catálogo de inmediato.
- [x] **CA-RF33-02:** Intentar escanear el código de barras de la prenda en cuarentena bloquea la adición al carrito con alerta explícita: *"PRODUCTO BLOQUEADO POR CUARENTENA"*.
- [x] **CA-RF33-03:** La bandeja de cuarentena lista la prenda con su número de incidencia, SKU y motivo de retención.

---

### <a id="rf-34"></a>RF-34: Acta de Discrepancia y Notificación a Inventarios

#### ¿Por qué? (Problema)
Las prendas retenidas en cuarentena no pueden permanecer indefinidamente en el limbo físico ni en la base de datos de la tienda: deben derivarse formalmente al Almacén Central (reparación, lavado o devolución al fabricante) o declararse como merma definitiva. Si este proceso no genera un documento digital (Acta de Discrepancia) y no notifica al microservicio de *Productos y Ofertas*, el inventario contable y el físico jamás cuadrarán.

#### ¿Para qué? (Objetivo)
Permitir al jefe de tienda consolidar las prendas en cuarentena al cierre de turno o semana, emitir un **Acta Digital de Discrepancia / Merma de Tienda** con código correlativo e imprimirla desde el POS para adjuntarla al bulto físico. Las incidencias quedan en `DERIVADO_ALMACEN` con el número de acta, e Inventory regulariza el stock al recibir el bulto (el ajuste directo de stock está prohibido, G4-P0-05).

#### Alcance
* **Incluido:** Selección de artículos en cuarentena para inclusión en el acta; opciones de destino (*"Devolución a Almacén Central por Garantía"*, *"Baja por Deterioro / Merma Irrecuperable"*, *"Ajuste por Faltante / Pérdida"*); generación de acta con correlativo oficial (ej. `ACTA-MERMA-2026-0012`); formato imprimible con casillas de firma del jefe de tienda. El acta documenta la salida pero no cierra el caso: Inventory resuelve cada incidencia (§5.12 del contrato).
* **Excluido:** Deducciones contables del balance corporativo o liquidaciones de seguros (módulo de Finanzas).

#### Comportamiento Técnico y de Flujo
1. Expone `POST /api/v1/retail/inventario/actas-merma`:
   * Verifica permisos de supervisor o jefe de tienda.
   * Recibe la lista de incidencias en cuarentena a liquidar.
   * Genera el correlativo oficial del acta (`ACTA-MERMA-YYYY-XXXX`, por año y único en el módulo).
   * No llama a *Productos y Ofertas*: las incidencias ya se reportaron a Inventory al crearlas (RF-32) y el ajuste de discrepancia está prohibido para Retail (G4-P0-05).
   * Solo admite incidencias en `EN_CUARENTENA` (ya aceptadas por Inventory); si alguna está en `PENDIENTE_REPORTE`, ya liquidada o es de otra tienda, responde `409 INCIDENCIA_NO_EN_CUARENTENA` y no emite el acta.
   * Actualiza cada incidencia según `tipoDestino` (`DEVOLUCION_CENTRAL` → `DERIVADO_ALMACEN`; `BAJA_DEFINITIVA` y `AJUSTE_PERDIDA` → `BAJA_DEFINITIVA`) y guarda el número de acta en cada una (contrato §5.12).
2. Retorna `201 Created` con los datos del acta para imprimirla desde el POS.

#### Criterios de Aceptación (RF-34)
- [x] **CA-RF34-01:** Selección de prendas en cuarentena y emisión del acta cambia su estado según el destino (`DEVOLUCION_CENTRAL` → `DERIVADO_ALMACEN`; `BAJA_DEFINITIVA` y `AJUSTE_PERDIDA` → `BAJA_DEFINITIVA`), retirándolas de la bandeja activa de cuarentena.
- [ ] **CA-RF33-05 (siguiente paso, fuera del Hito 6):** Si G6 rechaza el reporte de forma definitiva, la incidencia queda `RECHAZADA_INVENTARIO` con el motivo de G6, la bandeja la muestra «Rechazada por Inventario» y la prenda sigue bloqueada para la venta.
- [x] **CA-RF34-05:** Incluir una incidencia en `PENDIENTE_REPORTE` (aún no aceptada por Inventory) responde `409 INCIDENCIA_NO_EN_CUARENTENA` y no emite el acta.
- [ ] **CA-RF34-02:** El sistema invoca exitosamente la API de Productos y Ofertas reportando el ajuste de inventario.
- [x] **CA-RF34-03:** El acta generada cuenta con número correlativo inmutable, marca de tiempo y desglose detallado apto para impresión.
- [x] **CA-RF34-04:** Intentar generar un acta sin seleccionar ninguna prenda muestra validación de lista vacía.

---

## 3. Modelo de Datos y Entidades Involucradas

> Actualizado en S14 (Hito 5) según el contrato §5.12. El DDL vigente está en `diseño/schema-s14-f12.sql` y el diccionario completo en `diseño/modelo-datos.md` (Tablas 6 y 6b). Los IDs de otros módulos son referencias lógicas, sin FK física.

* **`RET_INCIDENCIA_INVENTARIO`** (proyección local de la incidencia reportada a Inventory):
  * `id_incidencia` (PK, UUID)
  * `tienda_id` (TEXT, `store_code`)
  * `variante_sku_id` (TEXT, SKU opaco de Productos) y `nombre_producto`
  * `codigo_barras` (VARCHAR)
  * `vendedor_reporta_id` (UUID, Seguridad)
  * `tipo_falla` (`MANCHADO_PROBADOR`, `COSTURA_ROTA`, `EXTRAVIO_NO_UBICADO`, `DEFECTO_FABRICA`)
  * `detalle_observacion` (TEXT, mínimo 5 caracteres)
  * `evidencia_foto_url` (VARCHAR, opcional)
  * `estado_cuarentena` (`EN_CUARENTENA`, `PENDIENTE_REPORTE`, `DERIVADO_ALMACEN`, `BAJA_DEFINITIVA` y, como siguiente paso fuera del Hito 6, `RECHAZADA_INVENTARIO`). La cuarentena activa es `EN_CUARENTENA` o `PENDIENTE_REPORTE` (y `RECHAZADA_INVENTARIO`)
  * `idempotency_key` (único), `incidencia_inventory_id` (ID en Inventory), `intentos_reporte` y `ultimo_error_reporte` (reenvío desde el outbox)
  * `acta_id` (FK a `RET_ACTA_DISCREPANCIA`, al liquidarse)
  * `fecha_reporte`, `updated_at` (TIMESTAMPTZ)

* **`RET_ACTA_DISCREPANCIA`**:
  * `id_acta` (PK, UUID)
  * `numero_acta` (VARCHAR, único, `ACTA-MERMA-AAAA-NNNN`, ej. `ACTA-MERMA-2026-0012`; lo arma la API con `ret_acta_merma_seq`)
  * `tienda_id` (TEXT)
  * `supervisor_id` (UUID, supervisor que emite)
  * `tipo_destino` (`DEVOLUCION_CENTRAL`, `BAJA_DEFINITIVA`, `AJUSTE_PERDIDA`)
  * `total_prendas` (INT, mayor que 0)
  * `observaciones` (TEXT)
  * `fecha_emision` (TIMESTAMPTZ)
  * Sin `estado_notificacion_productos`: el reporte a Inventory viaja por incidencia y se eliminó `/ajuste-discrepancia` (G4-P0-05).

---

## 4. Endpoints Asociados

| Método | Ruta | Requerimiento | Descripción |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/retail/inventario/incidencias` | RF-32 | Registra reporte de prenda rota, manchada o no ubicada |
| `GET` | `/api/v1/retail/inventario/cuarentena` | RF-33 | Consulta artículos actualmente en cuarentena en la tienda |
| `POST` | `/api/v1/retail/inventario/actas-merma` | RF-34 | Genera el acta formal de merma (sin llamar a Productos y Ofertas) |
