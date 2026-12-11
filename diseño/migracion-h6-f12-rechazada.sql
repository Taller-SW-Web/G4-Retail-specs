-- H6 (11/12/2026): F12, incidencia rechazada por Inventory (G6). Spec F12 §4 y CA-RF33-05; contrato §5.12.
-- Si G6 rechaza el reporte de forma definitiva, la incidencia pasa a RECHAZADA_INVENTARIO y guarda el
-- motivo en ultimo_error_reporte. Sigue en la cuarentena activa (bloquea la venta) y no entra en un acta.
-- Se puede correr más de una vez.

-- 1. Nuevo estado permitido.
ALTER TABLE RET_INCIDENCIA_INVENTARIO DROP CONSTRAINT IF EXISTS chk_incidencia_estado;
ALTER TABLE RET_INCIDENCIA_INVENTARIO
    ADD CONSTRAINT chk_incidencia_estado
    CHECK (estado_cuarentena IN ('EN_CUARENTENA', 'DERIVADO_ALMACEN', 'BAJA_DEFINITIVA', 'PENDIENTE_REPORTE',
                                 'RECHAZADA_INVENTARIO'));

-- 2. El índice del bloqueo por SKU incluye el estado nuevo (sigue en la cuarentena activa).
DROP INDEX IF EXISTS idx_incidencia_sku_activa;
CREATE INDEX idx_incidencia_sku_activa
    ON RET_INCIDENCIA_INVENTARIO (tienda_id, variante_sku_id)
    WHERE estado_cuarentena IN ('EN_CUARENTENA', 'PENDIENTE_REPORTE', 'RECHAZADA_INVENTARIO');

-- 3. Las incidencias que G6 ya rechazó antes de esta versión (evento FALLIDO con un 4xx) pasan al estado nuevo.
UPDATE RET_INCIDENCIA_INVENTARIO i
   SET estado_cuarentena    = 'RECHAZADA_INVENTARIO',
       ultimo_error_reporte = LEFT(o.ultimo_error, 500)
  FROM RET_OUTBOX_EVENTO o
 WHERE o.tipo_evento = 'INCIDENCIA_INVENTARIO_REPORTADA'
   AND o.agregado_id = i.id_incidencia::text
   AND o.estado = 'FALLIDO'
   AND o.ultimo_error LIKE 'HTTP 4%'
   AND i.estado_cuarentena = 'PENDIENTE_REPORTE';

-- Comprobación
SELECT id_incidencia, variante_sku_id, estado_cuarentena, ultimo_error_reporte
  FROM RET_INCIDENCIA_INVENTARIO
 WHERE estado_cuarentena = 'RECHAZADA_INVENTARIO';
