-- H6 (10/12/2026): un pedido de cambio que Ventas (G5) rechaza en el reintento queda RECHAZADO.
-- Spec F9 §2 «Pedido rechazado por Ventas» y contrato §5.9. Se puede correr más de una vez.
ALTER TABLE RET_SOLICITUD_CAMBIO_MOSTRADOR DROP CONSTRAINT IF EXISTS chk_cambio_estado_inventario;
ALTER TABLE RET_SOLICITUD_CAMBIO_MOSTRADOR
    ADD CONSTRAINT chk_cambio_estado_inventario
    CHECK (estado_inventario IS NULL OR estado_inventario IN ('PENDIENTE', 'CONFIRMADO', 'RECHAZADO'));
