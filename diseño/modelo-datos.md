# Diseño de Base de Datos — Módulo Retail (G4)
## Modelo Entidad-Relación y Diccionario de Datos (Hito 2)

**Proyecto:** Marketplace Multicanal de Artículos Deportivos  
**Canal:** Retail — Venta en Mostrador (Grupo 4)  
**Patrón Arquitectónico:** Database-per-Service (Microservicio desacoplado)  
**Motor Objetivo:** PostgreSQL 15+ / MySQL 8.0+  

---

## 1. Principio de Diseño y Aislamiento de Microservicio

En concordancia con el patrón **Database-per-Service**, el microservicio Retail posee su propio esquema de base de datos relacional independiente. 

> [!IMPORTANT]
> **Desacoplamiento de Entidades Foráneas:**  
> Los atributos `vendedor_id`, `cliente_id`, `producto_id`, `variante_sku_id` y `pedido_id_origen` son **identificadores lógicos desacoplados** (UUIDs provistos por los módulos de Seguridad, Productos o Ventas vía API REST). No se definen como `FOREIGN KEY` físicas a nivel de motor SQL hacia bases de datos externas, garantizando alta cohesión, autonomía de despliegue y tolerancia a fallos.
>
> `tienda_id` es la excepción: guarda el **código textual de sucursal** (`store_code`, por ejemplo `TIENDA-MIRAFLORES`), no un UUID. Es el acuerdo D-05 entre módulos.

---

## 2. Diagrama Entidad-Relación (Mermaid)

El siguiente diagrama representa las **8 tablas del modelo de datos de Retail** y sus relaciones internas directas:

```mermaid
erDiagram
    RET_CAJA_SESION ||--o{ RET_MOVIMIENTO_CAJA : "1:N registra movimientos"
    RET_CARRITO_ESPERA ||--|{ RET_CARRITO_ESPERA_ITEM : "1:N contiene articulos"
    RET_CAJA_SESION ||--o{ RET_SOLICITUD_CAMBIO_MOSTRADOR : "1:N autoriza tramites"
    RET_SOLICITUD_CAMBIO_MOSTRADOR ||--o| RET_VALE_COMPRA : "1:0..1 emite vale (S11, en desuso)"
    RET_SOLICITUD_CAMBIO_MOSTRADOR ||--|{ RET_SOLICITUD_CAMBIO_ITEM : "1:N prendas nuevas (S14)"
    RET_CAJA_SESION ||--o{ RET_COBRO_TURNO : "1:N registra cobros (S11)"
    RET_ACTA_DISCREPANCIA ||--|{ RET_INCIDENCIA_INVENTARIO : "1:N liquida incidencias (S14)"

    RET_CAJA_SESION {
        uuid id_sesion PK "Identificador unico de la sesion de caja"
        text tienda_id "Codigo de sucursal (store_code)"
        string terminal_pos_codigo "Codigo identificador del hardware POS (ej: POS-01)"
        uuid vendedor_id "ID logico del cajero/vendedor responsable (Seguridad)"
        timestamp fecha_hora_apertura "Momento exacto de inicio de turno"
        decimal saldo_inicial_efectivo "Monto asignado como fondo fijo inicial"
        timestamp fecha_hora_cierre "Momento de finalizacion del turno"
        decimal saldo_final_declarado "Monto físico contado por cajero (Arqueo Ciego)"
        decimal saldo_final_sistema "Monto calculado por sistema según ventas y movimientos"
        decimal diferencia_saldo "Diferencia: declarado - sistema (sobrante/faltante)"
        string estado "ABIERTA, CERRADA, OBSERVADA"
        text observaciones_cierre "Comentarios ante descuadres o incidencias de turno"
        timestamp created_at "Auditoria de creacion"
        timestamp updated_at "Auditoria de actualizacion"
    }

    RET_MOVIMIENTO_CAJA {
        uuid id_movimiento PK "Identificador unico del movimiento menor"
        uuid caja_sesion_id FK "Referencia a la sesion de caja activa"
        string tipo_movimiento "INGRESO_MENOR, SALIDA_GASTO"
        decimal monto "Valor monetario de la transaccion menor"
        text motivo "Justificacion operativa (compra insumos, sencillo, etc.)"
        string autorizado_por_supervisor "Nombre/credencial del supervisor que aprobo"
        timestamp fecha_hora "Fecha y hora del registro"
    }

    RET_CARRITO_ESPERA {
        uuid id_carrito_espera PK "Identificador unico del carrito suspendido"
        text tienda_id "Codigo de sucursal (store_code)"
        uuid vendedor_id "ID logico del vendedor que atiende (Seguridad)"
        uuid cliente_id "ID logico opcional del cliente identificado (Seguridad)"
        string alias_ticket "Nombre descriptivo para recuperacion rapida (ej: Probador 2)"
        decimal subtotal_estimado "Total calculado al momento de la suspension"
        timestamp fecha_creacion "Momento en que se guardo el carrito"
        timestamp fecha_expiracion_reserva "Tiempo limite antes de liberar el stock temporal"
        string estado "SUSPENDIDO, REANUDADO, EXPIRADO"
    }

    RET_CARRITO_ESPERA_ITEM {
        uuid id_item PK "Identificador unico del item en espera"
        uuid carrito_espera_id FK "Referencia al carrito en espera cabecera"
        uuid producto_id "ID logico del producto base (Productos)"
        uuid variante_sku_id "ID logico de la variante SKU concreta (Productos)"
        string nombre_producto "Cache legible del articulo congelado"
        string talla_color "Detalle visible de variante (ej: L / Negro)"
        int cantidad "Unidades seleccionadas por el cliente"
        decimal precio_unitario "Precio vigente al momento de suspender el carrito"
    }

    RET_SOLICITUD_CAMBIO_MOSTRADOR {
        uuid id_solicitud PK "Identificador de la solicitud de cambio"
        uuid caja_sesion_id FK "Sesion de caja donde se efectua el tramite"
        uuid pedido_id_origen "ID logico de la orden original (Ventas)"
        uuid variante_sku_devuelta_id "ID logico de la prenda que devuelve el cliente"
        uuid cliente_id "ID logico del cliente (Seguridad)"
        string motivo_cambio "CAMBIO_TALLA, DEFECTO_FABRICA, DISCONFORMIDAD"
        boolean inspeccion_etiquetas "Check: etiquetas y rotulado intactos"
        boolean inspeccion_sin_uso "Check: prenda limpia sin senales de uso corporal"
        boolean inspeccion_empaque "Check: caja o bolsa original presente"
        string estado_aprobacion "APROBADO_EN_TIENDA, RECHAZADO"
        string vale_temporal_codigo "Codigo del vale/nota de credito para canje inmediato"
        decimal monto_acreditado "Saldo a favor para seleccion de nueva prenda"
        timestamp fecha_inspeccion "Momento en que el vendedor valida la prenda"
        string boleta_numero "Boleta de origen B001-00000045 (S11)"
        text tienda_id "Codigo de sucursal (S11)"
        string tipo_cambio "MISMO_VALOR, MAYOR_VALOR (S14)"
        string numero_constancia "CAMB-AAAA-NNNNNN, unico por tienda (S14)"
        decimal monto_credito "Importe pagado por lo devuelto (S14)"
        decimal total_nuevo "Total de las prendas nuevas (S14)"
        decimal diferencia "Lo que paga el cliente en MAYOR_VALOR (S14)"
        text pedido_id_nuevo "Pedido creado en Ventas G5 (S14)"
        uuid venta_nueva_id FK "Boleta del MAYOR_VALOR en RET_VENTA (S14)"
        string estado_inventario "PENDIENTE, CONFIRMADO, RECHAZADO (S14, H6)"
        text pedido_pendiente "Pedido a reenviar a Ventas tras un 503 (S14)"
        int intentos_envio "Reintentos del envio a Ventas (S14)"
    }

    RET_SOLICITUD_CAMBIO_ITEM {
        uuid id_item PK "Identificador de la linea (S14)"
        uuid solicitud_id FK "Cambio al que pertenece"
        text sku "SKU de la prenda nueva (Productos)"
        int cantidad "Unidades nuevas"
        decimal precio_unitario "Precio vigente al registrar el cambio"
    }

    RET_CORRELATIVO {
        text tienda_id PK "Codigo de sucursal (S14)"
        int anio PK "Anio del correlativo"
        string tipo PK "Tipo de documento numerado"
        int ultimo "Ultimo numero asignado"
    }

    RET_VALE_COMPRA {
        uuid id_vale PK "Identificador del vale"
        string codigo_vale UK "VALE-2026-XXXXX, generado por secuencia"
        uuid solicitud_id FK "Solicitud que origina el vale (unico por solicitud)"
        string boleta_numero "Boleta de origen del cambio"
        uuid cliente_id "ID logico opcional del cliente beneficiario (Seguridad)"
        text tienda_id "Codigo de sucursal"
        decimal monto "Saldo a favor emitido"
        timestamp fecha_emision "Momento de emision"
        timestamp fecha_vencimiento "Emision + 30 dias"
        string estado "EMITIDO, CANJEADO, ANULADO"
        timestamp fecha_canje "Momento del canje, si aplica"
    }

    RET_COBRO_TURNO {
        uuid id_cobro PK "Identificador del cobro"
        uuid caja_sesion_id FK "Turno en el que se cobro"
        string idempotency_key UK "Misma llave que viaja a Ventas (G5)"
        string pedido_id "Pedido de G5 (referencia logica, sin FK)"
        string comprobante_serie "Serie de la boleta o factura"
        string comprobante_numero "Correlativo del comprobante"
        string medio_pago "EFECTIVO, TARJETA_POS"
        decimal monto_total "Total de la venta"
        decimal monto_recibido "Monto entregado por el cliente"
        decimal vuelto "monto_recibido - monto_total"
        string estado "PENDIENTE_CONFIRMACION, CONFIRMADO, EN_REVISION_SUPERVISOR, ANULADO"
    }

    RET_INCIDENCIA_INVENTARIO {
        uuid id_incidencia PK "Identificador unico de la incidencia"
        text tienda_id "Codigo de sucursal (store_code)"
        uuid vendedor_reporta_id "ID logico del colaborador que detecta la merma"
        text variante_sku_id "SKU opaco de la prenda afectada (Productos, S14)"
        string nombre_producto "Nombre de la prenda al reportar (S14)"
        string codigo_barras "EAN-13 o SKU escaneado de la prenda"
        string tipo_falla "MANCHADO_PROBADOR, COSTURA_ROTA, EXTRAVIO_NO_UBICADO, DEFECTO_FABRICA"
        text detalle_observacion "Explicacion del dano o extravio (min. 5 caracteres)"
        string evidencia_foto_url "URL o path de fotografia de la prenda danada"
        string estado_cuarentena "EN_CUARENTENA, PENDIENTE_REPORTE, DERIVADO_ALMACEN, BAJA_DEFINITIVA"
        string idempotency_key "Idempotency-Key del reporte (S14)"
        text incidencia_inventory_id "ID de la incidencia en Inventory G6 (S14)"
        uuid acta_id FK "Acta de merma que la liquida (S14)"
        int intentos_reporte "Reintentos de envio a Inventory (S14)"
        text ultimo_error_reporte "Ultimo error al reportar a Inventory (S14)"
        timestamp fecha_reporte "Fecha y hora del aislamiento preventivo"
        timestamp updated_at "Auditoria de actualizacion (S14)"
    }

    RET_ACTA_DISCREPANCIA {
        uuid id_acta PK "Identificador unico del acta (S14)"
        string numero_acta "ACTA-MERMA-AAAA-NNNN, unico"
        text tienda_id "Codigo de sucursal (store_code)"
        uuid supervisor_id "ID logico del SUPERVISOR que emite"
        string tipo_destino "DEVOLUCION_CENTRAL, BAJA_DEFINITIVA, AJUSTE_PERDIDA"
        int total_prendas "Cantidad de incidencias liquidadas"
        text observaciones "Notas del traslado o la baja"
        timestamp fecha_emision "Momento de emision del acta"
    }

    RET_CONTINGENCIA_OFFLINE_LOG {
        uuid id_log PK "Identificador unico de la transaccion offline"
        text tienda_id "Codigo de sucursal (store_code)"
        string terminal_pos_codigo "Terminal que emitio la venta sin conexion"
        string venta_local_uuid "UUID generado localmente en el navegador (IndexedDB)"
        text payload_json_orden "Payload transaccional completo en formato JSON"
        string firma_hash_seguridad "Hash SHA-256 de integridad para prevenir alteraciones"
        string estado_sincronizacion "PENDIENTE, RESINCRONIZADO, CONFLICTO"
        timestamp fecha_emision_offline "Momento en que se cobro al cliente offline"
        timestamp fecha_sincronizacion "Momento en que se resincronizo con el servidor central"
        text error_detalle "Trazabilidad del motivo de conflicto si fallo la subida"
    }

    RET_PERSONAL_TIENDA {
        uuid id_personal PK "Identificador unico de asignacion de personal"
        uuid usuario_id "ID logico del colaborador (sub)"
        text tienda_id "Codigo de sucursal (store_code)"
        string codigo_vendedor "Codigo del colaborador (ej: VEND-1042)"
        string perfil_tienda "VENDEDOR, SUPERVISOR"
        boolean activo "Estado operativo del colaborador"
        timestamp created_at "Auditoria de creacion"
        timestamp updated_at "Auditoria de actualizacion"
    }
    RET_AUDITORIA_OPERACIONES {
        uuid id_auditoria PK "Identificador unico del registro de auditoria"
        text tienda_id "Codigo de sucursal (store_code)"
        uuid usuario_id "ID logico del usuario que ejecuta la accion (Seguridad)"
        uuid caja_sesion_id FK "Turno de caja asociado (opcional)"
        string terminal_pos_codigo "Terminal POS de origen"
        string accion "APERTURA, VENTA, CIERRE"
        string estado "EXITOSO, FALLIDO, OBSERVADO"
        uuid referencia_id "ID logico opcional del pedido (Ventas)"
        text detalle "Descripcion de la operacion"
        jsonb detalle_json "Datos estructurados (montos, saldos, medio de pago)"
        timestamp fecha_hora "Fecha y hora de la operacion"
    }

    RET_CAJA_SESION ||--o{ RET_AUDITORIA_OPERACIONES : "genera"
```

---

## 3. Diccionario de Datos Exhaustivo

### Tabla 1: `RET_CAJA_SESION`
Gestiona la apertura, turnos, fondo fijo inicial y el **arqueo ciego de caja (Cierre Z)** en el mostrador.

| Campo | Tipo SQL | Nulo | Restricciones / Valores | Descripción |
| :--- | :--- | :---: | :--- | :--- |
| `id_sesion` | `UUID` | No | `PRIMARY KEY` | Identificador de la sesión de caja |
| `tienda_id` | `TEXT` | No | — | Identificador de la sucursal física |
| `terminal_pos_codigo` | `VARCHAR(20)` | No | — | Código físico de la máquina POS (ej. `POS-01`) |
| `vendedor_id` | `UUID` | No | Ref. externa Seguridad | Cajero o vendedor asignado |
| `fecha_hora_apertura` | `TIMESTAMP` | No | `DEFAULT CURRENT_TIMESTAMP` | Fecha y hora de apertura de turno |
| `saldo_inicial_efectivo`| `DECIMAL(12,2)` | No | `CHECK (saldo_inicial_efectivo >= 0)` | Fondo fijo de apertura (sencillo) |
| `fecha_hora_cierre` | `TIMESTAMP` | Sí | — | Fecha y hora en que se concluye el turno |
| `saldo_final_declarado`| `DECIMAL(12,2)` | Sí | — | Efectivo físico contado en arqueo ciego |
| `saldo_final_sistema` | `DECIMAL(12,2)` | Sí | — | Saldo calculado (Inicial + Ventas - Egresos) |
| `diferencia_saldo` | `DECIMAL(12,2)` | Sí | — | Saldo declarado menos saldo del sistema |
| `estado` | `VARCHAR(20)` | No | `CHECK IN ('ABIERTA', 'CERRADA', 'OBSERVADA')` | Estado del turno de caja |
| `observaciones_cierre` | `TEXT` | Sí | — | Explicación en caso de sobrante o faltante |
| `created_at` | `TIMESTAMP` | No | `DEFAULT CURRENT_TIMESTAMP` | Auditoría |
| `updated_at` | `TIMESTAMP` | No | `DEFAULT CURRENT_TIMESTAMP` | Auditoría |

---

### Registro de ventas confirmadas de mostrador (F5, Semana 11)

En `G4-Retail-backend`, `src/main/resources/db/registro-venta.sql` y `diseño_bd/migracion-f9-vales.sql` se ejecutan juntos, en ese orden y dentro de una transacción, después del esquema base. Agregan el registro que F9 consulta por tienda, serie y correlativo.

| Tabla | Datos y restricciones |
|-------|-----------------------|
| `RET_VENTA` | Identificador local, turno (`RET_CAJA_SESION`), tienda, `pedido_id` de G5 como texto opaco y único, estado confirmado, serie, correlativo, fecha de emisión y total. El par serie y correlativo es único. |
| `RET_VENTA_ITEM` | Una fila por línea, con número de línea, SKU, cantidad y precio unitario efectivamente pagado. La clave es `(venta_id, numero_linea)`. |
| `RET_VENTA_OPERACION` | Clave de idempotencia, vendedor, huella de la solicitud, fecha, precios congelados y respuesta confirmada. Permite reintentar el mismo pedido de G5 tras un corte. |

Cada serie (`B001`, `F001`) tiene una secuencia durable. El POS representa el correlativo con ocho dígitos. El registro solo admite ventas confirmadas y la cabecera y sus líneas se escriben en la misma transacción. El pedido central sigue en G5.

Para F9, la migración agrega a `RET_SOLICITUD_CAMBIO_MOSTRADOR` la venta local, número de boleta, vendedor, cantidad y clave de idempotencia. Conserva las filas anteriores y convierte las referencias externas a texto. `RET_VALE_COMPRA` vincula un vale con una única solicitud e incluye código, monto, tienda, fechas y estado. La API Retail controla el acceso a los registros nuevos.

---

### Tabla 2: `RET_MOVIMIENTO_CAJA`
Registra movimientos menores de efectivo durante el turno (compras de insumos urgentes, ingreso de sencillo auxiliar).

| Campo | Tipo SQL | Nulo | Restricciones / Valores | Descripción |
| :--- | :--- | :---: | :--- | :--- |
| `id_movimiento` | `UUID` | No | `PRIMARY KEY` | Identificador del movimiento de caja |
| `caja_sesion_id` | `UUID` | No | `FOREIGN KEY (RET_CAJA_SESION)` | Sesión de caja vinculada |
| `tipo_movimiento` | `VARCHAR(30)` | No | `CHECK IN ('INGRESO_MENOR', 'SALIDA_GASTO')` | Sentido del flujo de efectivo |
| `monto` | `DECIMAL(12,2)` | No | `CHECK (monto > 0)` | Monto dinerario del movimiento |
| `motivo` | `TEXT` | No | — | Justificación operativa del movimiento |
| `autorizado_por_supervisor` | `VARCHAR(100)` | No | — | Nombre o credencial del supervisor aprobador |
| `fecha_hora` | `TIMESTAMP` | No | `DEFAULT CURRENT_TIMESTAMP` | Momento exacto del registro |

---

### Tabla 3: `RET_CARRITO_ESPERA`
Permite suspender carritos activos para no retener la cola del POS mientras el cliente se prueba prendas en los probadores.

| Campo | Tipo SQL | Nulo | Restricciones / Valores | Descripción |
| :--- | :--- | :---: | :--- | :--- |
| `id_carrito_espera` | `UUID` | No | `PRIMARY KEY` | Identificador del carrito suspendido |
| `tienda_id` | `TEXT` | No | — | Sucursal donde se origina la atención |
| `vendedor_id` | `UUID` | No | Ref. externa Seguridad | Vendedor que asistió al cliente |
| `cliente_id` | `UUID` | Sí | Ref. externa Seguridad | Cliente identificado (opcional) |
| `alias_ticket` | `VARCHAR(80)` | No | — | Alias visual (ej. `Probador 3 - Casaca Adidas`) |
| `subtotal_estimado` | `DECIMAL(12,2)` | No | `CHECK (subtotal_estimado >= 0)` | Monto preliminar del carrito congelado |
| `fecha_creacion` | `TIMESTAMP` | No | `DEFAULT CURRENT_TIMESTAMP` | Momento de la suspensión |
| `fecha_expiracion_reserva`| `TIMESTAMP` | No | — | Tiempo límite de retención antes de expiración |
| `estado` | `VARCHAR(20)` | No | `CHECK IN ('SUSPENDIDO', 'REANUDADO', 'EXPIRADO')` | Ciclo de vida del carrito en espera |

---

### Tabla 4: `RET_CARRITO_ESPERA_ITEM`
Detalle de artículos contenidos dentro de un carrito puesto en espera.

| Campo | Tipo SQL | Nulo | Restricciones / Valores | Descripción |
| :--- | :--- | :---: | :--- | :--- |
| `id_item` | `UUID` | No | `PRIMARY KEY` | Identificador del ítem en espera |
| `carrito_espera_id` | `UUID` | No | `FOREIGN KEY (RET_CARRITO_ESPERA)` | Carrito padre |
| `producto_id` | `UUID` | No | Ref. externa Productos | Identificador base del producto |
| `variante_sku_id` | `UUID` | No | Ref. externa Productos | SKU específico (talla y color) |
| `nombre_producto` | `VARCHAR(150)` | No | — | Snapshot del nombre del producto |
| `talla_color` | `VARCHAR(50)` | No | — | Resumen de variante (ej. `M / Azul Marino`) |
| `cantidad` | `INTEGER` | No | `CHECK (cantidad > 0)` | Unidades solicitadas |
| `precio_unitario` | `DECIMAL(12,2)` | No | `CHECK (precio_unitario >= 0)` | Precio unitario congelado |

---

### Tabla 5: `RET_SOLICITUD_CAMBIO_MOSTRADOR`
Gobierna la recepción física e inspección de prendas para cambio en tienda presencial. El plazo del cambio (7 días naturales desde la compra según la guía S11) lo valida el servicio, no el esquema.

| Campo | Tipo SQL | Nulo | Restricciones / Valores | Descripción |
| :--- | :--- | :---: | :--- | :--- |
| `id_solicitud` | `UUID` | No | `PRIMARY KEY` | Identificador del trámite de cambio |
| `caja_sesion_id` | `UUID` | No | `FOREIGN KEY (RET_CAJA_SESION)` | Caja donde se realiza el proceso |
| `pedido_id_origen` | `UUID` | No | Ref. externa Ventas | Orden original de compra |
| `variante_sku_devuelta_id`| `UUID` | No | Ref. externa Productos | SKU de la prenda que se devuelve |
| `cliente_id` | `UUID` | No | Ref. externa Seguridad | Cliente que solicita el cambio |
| `motivo_cambio` | `VARCHAR(50)` | No | `CHECK IN ('CAMBIO_TALLA', 'CAMBIO_MODELO', 'FALLA_FABRICA')` | Motivo del cambio según RF-24 |
| `inspeccion_etiquetas` | `BOOLEAN` | No | `DEFAULT FALSE` | Etiquetas de fábrica intactas |
| `inspeccion_sin_uso` | `BOOLEAN` | No | `DEFAULT FALSE` | Prenda limpia sin olores ni señales de uso |
| `inspeccion_empaque` | `BOOLEAN` | No | `DEFAULT FALSE` | Empaque o caja original entregada |
| `estado_aprobacion` | `VARCHAR(30)` | No | `CHECK IN ('APROBADO_EN_TIENDA', 'RECHAZADO')` | Decisión del vendedor tras inspección |
| `vale_temporal_codigo` | `VARCHAR(50)` | Sí | — | Código generado para canje inmediato |
| `monto_acreditado` | `DECIMAL(12,2)` | No | `CHECK (monto_acreditado >= 0)` | Monto a favor para elegir nueva prenda |
| `fecha_inspeccion` | `TIMESTAMP` | No | `DEFAULT CURRENT_TIMESTAMP` | Momento de la inspección técnica |
| `boleta_numero` | `VARCHAR(20)` | Sí | `CHECK ~ '^[BF][0-9]{3}-[0-9]{8}$'` | Boleta de origen (agregada en S11, `schema-s11.sql`) |
| `tienda_id` | `TEXT` | Sí | — | Sucursal del trámite (agregada en S11, `schema-s11.sql`) |

**Cambio directo (S14, `schema-s14-cambio-directo.sql`, contrato §5.9).** Columnas nuevas, todas opcionales salvo `intentos_envio`, para no romper las filas del vale de la S11:

| Campo | Tipo SQL | Nulo | Restricciones / Valores | Descripción |
| :--- | :--- | :---: | :--- | :--- |
| `tipo_cambio` | `VARCHAR(20)` | Sí | `CHECK IN ('MISMO_VALOR', 'MAYOR_VALOR')` | Tipo de cambio según el valor de las prendas nuevas |
| `numero_constancia` | `VARCHAR(20)` | Sí | `CHECK ~ '^CAMB-[0-9]{4}-[0-9]{6}$'`; único por `(tienda_id, numero_constancia)` | Constancia impresa, correlativa por año y tienda (`RET_CORRELATIVO`) |
| `monto_credito` | `DECIMAL(12,2)` | Sí | `CHECK (>= 0)` | Importe efectivamente pagado por las unidades devueltas |
| `total_nuevo` | `DECIMAL(12,2)` | Sí | `CHECK (>= 0)` | Total de las prendas nuevas al precio vigente |
| `diferencia` | `DECIMAL(12,2)` | Sí | `CHECK (>= 0)` | Lo que paga el cliente en `MAYOR_VALOR`; `0` en `MISMO_VALOR` |
| `pedido_id_nuevo` | `TEXT` | Sí | Ref. externa Ventas | Pedido creado en Ventas con `CREDITO_CAMBIO` |
| `venta_nueva_id` | `UUID` | Sí | `FOREIGN KEY (RET_VENTA)` `ON DELETE RESTRICT` | Boleta emitida en `MAYOR_VALOR`; nula en `MISMO_VALOR` |
| `estado_inventario` | `VARCHAR(20)` | Sí | `CHECK IN ('PENDIENTE', 'CONFIRMADO', 'RECHAZADO')` | `CONFIRMADO` cuando Ventas acepta el pedido; `RECHAZADO` si lo rechaza (`4xx`) en un reintento (`migracion-h6-cambio-rechazado.sql`) |
| `pedido_pendiente` | `TEXT` | Sí | — | Pedido que el job reenvía a Ventas cada 5 minutos si respondió `503` |
| `intentos_envio` | `INTEGER` | No | `DEFAULT 0`, `CHECK (>= 0)` | Reintentos del envío a Ventas |

No se exige `diferencia = total_nuevo − monto_credito`: un cambio del mismo modelo es `MISMO_VALOR` con diferencia `0` aunque el precio vigente haya cambiado desde la compra (§5.9).

---

### Tabla 5b: `RET_VALE_COMPRA` (S11)
> **En desuso desde la Semana 14.** El PO reemplazó el vale por el cambio directo (RF-25). La tabla se conserva con sus registros, pero el POS ya no emite ni canjea vales. El cambio directo usa las columnas nuevas de la Tabla 5 y las Tablas 5d y 5e (`diseño/schema-s14-cambio-directo.sql`).

Vale de compra / nota de crédito térmica que Retail emitía tras un cambio aprobado (RF-25, Semana 11). Por el acuerdo R6 con Ventas (G5), los vales son responsabilidad exclusiva de Retail: G5 no los guarda. Se crea con `diseño/schema-s11.sql`.

| Campo | Tipo SQL | Nulo | Restricciones / Valores | Descripción |
| :--- | :--- | :---: | :--- | :--- |
| `id_vale` | `UUID` | No | `PRIMARY KEY` | Identificador del vale |
| `codigo_vale` | `VARCHAR(20)` | No | `UNIQUE`, `CHECK ~ '^VALE-[0-9]{4}-[0-9]{5,}$'` | Código `VALE-2026-XXXXX` generado por `fn_generar_codigo_vale()` |
| `solicitud_id` | `UUID` | No | `FOREIGN KEY (RET_SOLICITUD_CAMBIO_MOSTRADOR)`, índice único | Solicitud que origina el vale; una solicitud emite un solo vale |
| `boleta_numero` | `VARCHAR(20)` | No | `CHECK ~ '^[BF][0-9]{3}-[0-9]{8}$'` | Boleta de origen |
| `cliente_id` | `UUID` | Sí | Ref. externa Seguridad | Cliente beneficiario (opcional en mostrador) |
| `tienda_id` | `TEXT` | No | — | Sucursal que emite el vale |
| `monto` | `DECIMAL(12,2)` | No | `CHECK (monto >= 0)` | Monto a favor emitido |
| `fecha_emision` | `TIMESTAMPTZ` | No | `DEFAULT CURRENT_TIMESTAMP` | Momento de emisión |
| `fecha_vencimiento` | `TIMESTAMPTZ` | No | `DEFAULT emisión + 30 días`, `CHECK > fecha_emision` | Vencimiento del vale |
| `estado` | `VARCHAR(20)` | No | `CHECK IN ('EMITIDO', 'CANJEADO', 'ANULADO')`, `DEFAULT 'EMITIDO'` | Ciclo de vida del vale |
| `fecha_canje` | `TIMESTAMPTZ` | Sí | Obligatoria si `CANJEADO`, nula en otro caso | Momento del canje |

---

### Tabla 5c: `RET_COBRO_TURNO` (S11)
Cobro de una venta asociado al turno de caja, para que el efectivo cuente en el arqueo ciego y en el Reporte Z (F8 + F5). Es un **registro de caja, no la venta**: Retail no guarda pedidos ni pagos (viven en Ventas, G5); aquí solo queda cuánto entró a la gaveta en el turno, con el pedido de G5 como referencia lógica. El efectivo esperado suma `monto_total` (el vuelto ya salió) de los cobros en `EFECTIVO` cuyo estado no sea `ANULADO`. Se crea con `diseño/schema-s11.sql`.

| Campo | Tipo SQL | Nulo | Restricciones / Valores | Descripción |
| :--- | :--- | :---: | :--- | :--- |
| `id_cobro` | `UUID` | No | `PRIMARY KEY` | Identificador del cobro |
| `caja_sesion_id` | `UUID` | No | `FOREIGN KEY (RET_CAJA_SESION)` `ON DELETE RESTRICT` | Turno en el que se cobró |
| `idempotency_key` | `VARCHAR(64)` | No | `UNIQUE` | Misma `Idempotency-Key` que viaja a G5; un reintento no crea otro cobro |
| `pedido_id` | `VARCHAR(40)` | Sí | — | `PED-AAAA-NNNNN` de G5 (o el de contingencia local); vacío mientras está pendiente |
| `comprobante_serie` | `VARCHAR(4)` | Sí | — | Serie de la boleta/factura (`B001`, `F001`) |
| `comprobante_numero` | `VARCHAR(20)` | Sí | — | Correlativo del comprobante |
| `medio_pago` | `VARCHAR(20)` | No | `CHECK IN ('EFECTIVO', 'TARJETA_POS')` | Medio de pago |
| `monto_total` | `DECIMAL(12,2)` | No | `CHECK (monto_total > 0)` | Total de la venta |
| `monto_recibido` | `DECIMAL(12,2)` | No | `CHECK (monto_recibido >= monto_total)` | Monto entregado por el cliente |
| `vuelto` | `DECIMAL(12,2)` | No | `CHECK (>= 0 AND = monto_recibido - monto_total)` | Vuelto entregado |
| `estado` | `VARCHAR(30)` | No | `CHECK IN ('PENDIENTE_CONFIRMACION', 'CONFIRMADO', 'EN_REVISION_SUPERVISOR', 'ANULADO')`, `DEFAULT 'PENDIENTE_CONFIRMACION'` | Estado frente a Ventas: pendiente si G5 no respondió, en revisión si la rechazó |
| `created_at` / `updated_at` | `TIMESTAMPTZ` | No | `DEFAULT CURRENT_TIMESTAMP` | Auditoría de la fila |

---

### Tabla 5d: `RET_SOLICITUD_CAMBIO_ITEM` (S14)
Prendas nuevas que se lleva el cliente en un cambio directo (F9, contrato §5.9). Se crea con `diseño/schema-s14-cambio-directo.sql`.

| Campo | Tipo SQL | Nulo | Restricciones / Valores | Descripción |
| :--- | :--- | :---: | :--- | :--- |
| `id_item` | `UUID` | No | `PRIMARY KEY` | Identificador de la línea |
| `solicitud_id` | `UUID` | No | `FOREIGN KEY (RET_SOLICITUD_CAMBIO_MOSTRADOR)` `ON DELETE RESTRICT` | Cambio al que pertenece |
| `sku` | `TEXT` | No | Ref. externa Productos | SKU de la prenda nueva |
| `cantidad` | `INTEGER` | No | `CHECK (cantidad > 0)` | Unidades nuevas |
| `precio_unitario` | `DECIMAL(12,2)` | No | `CHECK (precio_unitario >= 0)` | Precio vigente con el que se calculó `total_nuevo` |

---

### Tabla 5e: `RET_CORRELATIVO` (S14)
Correlativos que reinician por tienda y año, como la constancia de cambio `CAMB-AAAA-NNNNNN`. Una secuencia de PostgreSQL no sirve porque no reinicia por tienda ni por año. La API toma el siguiente número dentro de la misma transacción del cambio (`UPDATE … SET ultimo = ultimo + 1 … RETURNING ultimo`, o `INSERT … ON CONFLICT` para el primero del año). Se crea con `diseño/schema-s14-cambio-directo.sql`.

| Campo | Tipo SQL | Nulo | Restricciones / Valores | Descripción |
| :--- | :--- | :---: | :--- | :--- |
| `tienda_id` | `TEXT` | No | `PRIMARY KEY (tienda_id, anio, tipo)` | Código de sucursal |
| `anio` | `INTEGER` | No | `CHECK (anio BETWEEN 2000 AND 9999)` | Año del correlativo |
| `tipo` | `VARCHAR(20)` | No | — | Documento numerado (lo define la API de F9) |
| `ultimo` | `INTEGER` | No | `DEFAULT 0`, `CHECK (ultimo >= 0)` | Último número asignado |

---

### Tabla 6: `RET_INCIDENCIA_INVENTARIO`
Proyección local de las incidencias de inventario (prendas dañadas en probadores o extraviadas) que Retail reporta a Inventory (G6). Sirve para la bandeja de cuarentena y para bloquear la venta en el POS (RF-32, RF-33). El saldo central lo lleva Inventory (G4-P0-05). La crea `diseño/schema.sql` y la alinea con el contrato §5.12 `diseño/schema-s14-f12.sql` (S14).

**Ciclo de vida:** `EN_CUARENTENA` (Inventory aceptó el reporte) o `PENDIENTE_REPORTE` (Inventory aún no lo aceptó; se reintenta desde el outbox) → `DERIVADO_ALMACEN` o `BAJA_DEFINITIVA` al emitir el acta (RF-34). La **cuarentena activa**, la que bloquea la venta, son los estados `EN_CUARENTENA` y `PENDIENTE_REPORTE`.

| Campo | Tipo SQL | Nulo | Restricciones / Valores | Descripción |
| :--- | :--- | :---: | :--- | :--- |
| `id_incidencia` | `UUID` | No | `PRIMARY KEY` | Identificador de la incidencia (`incidenciaId`) |
| `tienda_id` | `TEXT` | No | — | Sucursal donde ocurrió el suceso |
| `vendedor_reporta_id`| `UUID` | No | Ref. externa Seguridad | Vendedor que reporta la prenda (CA-RF32-03) |
| `variante_sku_id` | `TEXT` | No | Ref. externa Productos | SKU opaco de la prenda (`sku`). Era `UUID` hasta S14 |
| `nombre_producto` | `VARCHAR(150)` | Sí | — | Nombre de la prenda al reportar, para la bandeja (S14) |
| `codigo_barras` | `VARCHAR(50)` | No | — | Código EAN-13 leído por pistola láser |
| `tipo_falla` | `VARCHAR(50)` | No | `CHECK IN ('MANCHADO_PROBADOR', 'COSTURA_ROTA', 'EXTRAVIO_NO_UBICADO', 'DEFECTO_FABRICA')` | Tipo de incidencia física según RF-32 |
| `detalle_observacion` | `TEXT` | No | `CHECK (char_length(btrim(...)) >= 5)` | Explicación detallada del estado físico |
| `evidencia_foto_url` | `VARCHAR(255)` | Sí | — | URL fotográfica adjunta como evidencia |
| `estado_cuarentena` | `VARCHAR(30)` | No | `CHECK IN ('EN_CUARENTENA', 'DERIVADO_ALMACEN', 'BAJA_DEFINITIVA', 'PENDIENTE_REPORTE')`, `DEFAULT 'EN_CUARENTENA'` | Estado según §5.12 |
| `idempotency_key` | `VARCHAR(64)` | Sí | Índice único parcial | `Idempotency-Key` del `POST /incidencias` (S14) |
| `incidencia_inventory_id` | `TEXT` | Sí | Ref. externa Productos | ID que devuelve Inventory al aceptar el reporte (`incidenciaInventoryId`); nulo mientras está en `PENDIENTE_REPORTE` (S14) |
| `acta_id` | `UUID` | Sí | `FOREIGN KEY (RET_ACTA_DISCREPANCIA)` `ON DELETE RESTRICT`; solo con estado `DERIVADO_ALMACEN` o `BAJA_DEFINITIVA` | Acta de merma que liquida la incidencia (S14) |
| `intentos_reporte` | `INTEGER` | No | `DEFAULT 0`, `CHECK (>= 0)` | Reintentos de envío a Inventory (S14) |
| `ultimo_error_reporte` | `TEXT` | Sí | — | Último error al reportar a Inventory (S14) |
| `fecha_reporte` | `TIMESTAMPTZ` | No | `DEFAULT CURRENT_TIMESTAMP` | Momento del reporte y de la puesta en cuarentena |
| `updated_at` | `TIMESTAMPTZ` | No | `DEFAULT CURRENT_TIMESTAMP`, trigger | Auditoría de actualización (S14) |

---

### Tabla 6b: `RET_ACTA_DISCREPANCIA` (S14)
Acta digital de discrepancia o merma de tienda (RF-34). La emite el `SUPERVISOR` para liquidar prendas en cuarentena. El acta **documenta la salida, pero no cierra el caso**: Inventory resuelve cada incidencia (§5.12). Por eso no guarda un estado de notificación a Productos: el reporte a Inventory viaja por incidencia (`PENDIENTE_REPORTE`) y se eliminó el antiguo `/ajuste-discrepancia` (G4-P0-05). Se crea con `diseño/schema-s14-f12.sql`.

| Campo | Tipo SQL | Nulo | Restricciones / Valores | Descripción |
| :--- | :--- | :---: | :--- | :--- |
| `id_acta` | `UUID` | No | `PRIMARY KEY` | Identificador del acta |
| `numero_acta` | `VARCHAR(30)` | No | `UNIQUE`, `CHECK ~ '^ACTA-MERMA-[0-9]{4}-[0-9]{4}$'` | Correlativo `ACTA-MERMA-2026-0012`. Lo arma la API con la secuencia `ret_acta_merma_seq` |
| `tienda_id` | `TEXT` | No | — | Sucursal que emite el acta |
| `supervisor_id` | `UUID` | No | Ref. externa Seguridad | Supervisor que emite y firma |
| `tipo_destino` | `VARCHAR(30)` | No | `CHECK IN ('DEVOLUCION_CENTRAL', 'BAJA_DEFINITIVA', 'AJUSTE_PERDIDA')` | Destino de las prendas |
| `total_prendas` | `INTEGER` | No | `CHECK (total_prendas > 0)` | Cantidad de incidencias liquidadas (lista vacía → `400 LISTA_VACIA`) |
| `observaciones` | `TEXT` | Sí | — | Notas del traslado o la baja |
| `fecha_emision` | `TIMESTAMPTZ` | No | `DEFAULT CURRENT_TIMESTAMP` | Momento de emisión, impreso en el acta (inmutable) |

Una incidencia entra como máximo en un acta, por eso la relación es la columna `acta_id` de `RET_INCIDENCIA_INVENTARIO` y no una tabla intermedia.

---

### Tabla 7: `RET_CONTINGENCIA_OFFLINE_LOG`
Cola de resiliencia para ventas emitidas en contingencia offline (cuando se cae la red o el servicio central).

| Campo | Tipo SQL | Nulo | Restricciones / Valores | Descripción |
| :--- | :--- | :---: | :--- | :--- |
| `id_log` | `UUID` | No | `PRIMARY KEY` | Identificador del log de contingencia |
| `tienda_id` | `TEXT` | No | — | Sucursal emisora |
| `terminal_pos_codigo` | `VARCHAR(20)` | No | — | Código del terminal POS |
| `venta_local_uuid` | `VARCHAR(64)` | No | `UNIQUE` | UUID de venta generado por IndexedDB en el POS |
| `payload_json_orden` | `JSONB` / `TEXT` | No | — | JSON con el detalle completo de la orden |
| `firma_hash_seguridad` | `VARCHAR(64)` | No | — | Firma SHA-256 para validación de no manipulación |
| `estado_sincronizacion`| `VARCHAR(20)` | No | `CHECK IN ('PENDIENTE', 'RESINCRONIZADO', 'CONFLICTO')` | Estado del proceso de sincronización |
| `fecha_emision_offline`| `TIMESTAMP` | No | — | Fecha y hora en que se concretó en local |
| `fecha_sincronizacion` | `TIMESTAMP` | Sí | — | Momento en que el backend central lo absorbió |
| `error_detalle` | `TEXT` | Sí | — | Detalle de excepción o discrepancia si falló |

---

### Tabla 8: `RET_PERSONAL_TIENDA`
Gestiona la asignación y perfiles operativos del personal dentro de cada sucursal física.

| Campo | Tipo SQL | Nulo | Restricciones / Valores | Descripción |
| :--- | :--- | :---: | :--- | :--- |
| `id_personal` | `UUID` | No | `PRIMARY KEY` | Identificador único de asignación de personal |
| `usuario_id` | `UUID` | No | `UNIQUE` (Ref. lógica `sub`) | Identificador del usuario en el servicio de autenticación |
| `tienda_id` | `TEXT` | No | — | Identificador de la sucursal física |
| `codigo_vendedor` | `VARCHAR(20)` | No | — | Código alfanumérico del colaborador (ej. `VEND-1042`) |
| `perfil_tienda` | `VARCHAR(20)` | No | `CHECK IN ('VENDEDOR', 'SUPERVISOR')` | Perfil operativo asignado en la sucursal |
| `activo` | `BOOLEAN` | No | `DEFAULT TRUE` | Estado operativo del colaborador en la tienda |
| `created_at` | `TIMESTAMP` | No | `DEFAULT CURRENT_TIMESTAMP` | Auditoría de creación |
| `updated_at` | `TIMESTAMP` | No | `DEFAULT CURRENT_TIMESTAMP` | Auditoría de actualización |

---

### Tabla 9: `RET_AUDITORIA_OPERACIONES`
Registra la trazabilidad operativa del mostrador: apertura de turno, ventas y cierre, con usuario, terminal y resultado. Es una tabla **de solo inserción** (inmutable): los registros de apertura y cierre los genera automáticamente un trigger sobre `RET_CAJA_SESION`.

| Campo | Tipo SQL | Nulo | Restricciones / Valores | Descripción |
| :--- | :--- | :---: | :--- | :--- |
| `id_auditoria` | `UUID` | No | `PRIMARY KEY` | Identificador único del registro de auditoría |
| `tienda_id` | `TEXT` | No | — | Identificador de la sucursal física |
| `usuario_id` | `UUID` | No | — (Ref. lógica Seguridad) | Usuario que ejecutó la operación |
| `caja_sesion_id` | `UUID` | Sí | `FOREIGN KEY` → `RET_CAJA_SESION(id_sesion)` `ON DELETE RESTRICT` | Turno de caja asociado |
| `terminal_pos_codigo` | `VARCHAR(20)` | No | — | Terminal POS de origen (ej. `POS-01`) |
| `accion` | `VARCHAR(20)` | No | `CHECK IN ('APERTURA', 'VENTA', 'CIERRE')` | Tipo de operación registrada |
| `estado` | `VARCHAR(20)` | No | `DEFAULT 'EXITOSO'`, `CHECK IN ('EXITOSO', 'FALLIDO', 'OBSERVADO')` | Resultado de la operación |
| `referencia_id` | `UUID` | Sí | — (Ref. lógica Ventas) | Pedido asociado, si aplica |
| `detalle` | `TEXT` | Sí | — | Descripción o motivo de la operación |
| `detalle_json` | `JSONB` | Sí | — | Datos estructurados de la operación (montos, saldos, medio de pago) |
| `fecha_hora` | `TIMESTAMPTZ` | No | `DEFAULT CURRENT_TIMESTAMP` | Momento en que ocurrió la operación |

---

## 4. Índices de Rendimiento Recomendados

```sql
-- Consultas rápidas por estado de sesión de caja y vendedor
CREATE INDEX idx_caja_sesion_tienda_vendedor ON RET_CAJA_SESION(tienda_id, vendedor_id, estado);

-- Búsqueda de carritos suspendidos activos en mostrador
CREATE INDEX idx_carrito_espera_tienda_estado ON RET_CARRITO_ESPERA(tienda_id, estado);

-- Consulta de colas de sincronización pendientes
CREATE INDEX idx_offline_log_estado ON RET_CONTINGENCIA_OFFLINE_LOG(tienda_id, estado_sincronizacion);

-- Búsqueda de incidencias activas en cuarentena
CREATE INDEX idx_incidencia_tienda_estado ON RET_INCIDENCIA_INVENTARIO(tienda_id, estado_cuarentena);

-- Resolución rápida de perfiles operativos del personal de tienda
CREATE INDEX idx_personal_tienda_usuario ON RET_PERSONAL_TIENDA(usuario_id, tienda_id, activo);

-- Consulta cronológica de auditoría por tienda y por usuario/acción
CREATE INDEX idx_auditoria_tienda_fecha ON RET_AUDITORIA_OPERACIONES(tienda_id, fecha_hora DESC);
CREATE INDEX idx_auditoria_usuario_accion ON RET_AUDITORIA_OPERACIONES(usuario_id, accion);
CREATE INDEX idx_auditoria_caja_sesion ON RET_AUDITORIA_OPERACIONES(caja_sesion_id);

-- S11 (schema-s11.sql): cambios y vales por boleta, cliente y tienda
CREATE INDEX idx_cambio_boleta_numero ON RET_SOLICITUD_CAMBIO_MOSTRADOR(boleta_numero);
CREATE INDEX idx_cambio_cliente       ON RET_SOLICITUD_CAMBIO_MOSTRADOR(cliente_id);
CREATE INDEX idx_cambio_tienda_fecha  ON RET_SOLICITUD_CAMBIO_MOSTRADOR(tienda_id, fecha_inspeccion DESC);
CREATE INDEX idx_vale_boleta_numero   ON RET_VALE_COMPRA(boleta_numero);
CREATE INDEX idx_vale_cliente_estado  ON RET_VALE_COMPRA(cliente_id, estado);
CREATE INDEX idx_vale_tienda_estado   ON RET_VALE_COMPRA(tienda_id, estado);
CREATE INDEX idx_cobro_turno_estado   ON RET_COBRO_TURNO(caja_sesion_id, estado);
CREATE INDEX idx_cobro_pedido         ON RET_COBRO_TURNO(pedido_id) WHERE pedido_id IS NOT NULL;

-- S14 (schema-s14-f12.sql): F12 cuarentena, reenvío a Inventory y actas
CREATE UNIQUE INDEX ux_ret_incidencia_clave ON RET_INCIDENCIA_INVENTARIO(idempotency_key) WHERE idempotency_key IS NOT NULL;
CREATE INDEX idx_incidencia_sku_activa       ON RET_INCIDENCIA_INVENTARIO(tienda_id, variante_sku_id)
    WHERE estado_cuarentena IN ('EN_CUARENTENA', 'PENDIENTE_REPORTE');
CREATE INDEX idx_incidencia_pendiente_reporte ON RET_INCIDENCIA_INVENTARIO(fecha_reporte) WHERE estado_cuarentena = 'PENDIENTE_REPORTE';
CREATE INDEX idx_incidencia_acta             ON RET_INCIDENCIA_INVENTARIO(acta_id) WHERE acta_id IS NOT NULL;
CREATE INDEX idx_acta_tienda_fecha           ON RET_ACTA_DISCREPANCIA(tienda_id, fecha_emision DESC);

-- S14 (schema-s14-cambio-directo.sql): F9 cambio directo
CREATE UNIQUE INDEX ux_cambio_tienda_constancia ON RET_SOLICITUD_CAMBIO_MOSTRADOR(tienda_id, numero_constancia)
    WHERE numero_constancia IS NOT NULL;
CREATE INDEX idx_cambio_estado_inventario_pendiente ON RET_SOLICITUD_CAMBIO_MOSTRADOR(fecha_inspeccion)
    WHERE estado_inventario = 'PENDIENTE';
CREATE INDEX idx_cambio_venta_nueva   ON RET_SOLICITUD_CAMBIO_MOSTRADOR(venta_nueva_id) WHERE venta_nueva_id IS NOT NULL;
CREATE INDEX idx_cambio_item_solicitud ON RET_SOLICITUD_CAMBIO_ITEM(solicitud_id);
```

---

## 5. Triggers de Auditoría y Políticas de Seguridad (RLS)

1. **Triggers de actualización automática (`updated_at`)** en `RET_CAJA_SESION`, `RET_PERSONAL_TIENDA` y, desde S14, `RET_INCIDENCIA_INVENTARIO`.
2. **Auditoría automática** (`fn_auditar_caja_sesion`):
   - `trg_ret_caja_sesion_audit_ins`: al abrir un turno (`INSERT` en `RET_CAJA_SESION`) registra una `APERTURA` en `RET_AUDITORIA_OPERACIONES`.
   - `trg_ret_caja_sesion_audit_upd`: al cerrar un turno (`ABIERTA` → `CERRADA`/`OBSERVADA`) registra un `CIERRE` (`EXITOSO` u `OBSERVADO`).
3. **Auditoría inmutable** (`fn_auditoria_inmutable`):
   - `trg_ret_auditoria_inmutable` y `trg_ret_auditoria_no_truncate` bloquean `UPDATE`, `DELETE` y `TRUNCATE` sobre `RET_AUDITORIA_OPERACIONES` (solo inserción). La FK hacia `RET_CAJA_SESION` es `ON DELETE RESTRICT`, por lo que un turno con rastro de auditoría no se puede borrar.
4. **Row Level Security (RLS)**:
   - Todas las tablas (incluidas `RET_VALE_COMPRA`, `RET_COBRO_TURNO`, `RET_ACTA_DISCREPANCIA`, `RET_SOLICITUD_CAMBIO_ITEM` y `RET_CORRELATIVO`) tienen RLS habilitado (`ENABLE ROW LEVEL SECURITY`); `RET_AUDITORIA_OPERACIONES` solo admite `SELECT` e `INSERT`.

### F10: reserva durable de conciliación

`RET_CONTINGENCIA_OFFLINE_LOG` conserva su UUID y `venta_local_uuid` único. La migración `migracion-f10-contingencia.sql` añade `turno_id`, `vendedor_id`, `numero_comprobante` (único, secuencia `ret_contingencia_comprobante_seq`, serie B010) y `pedido_id`. El payload y hash permanecen inmutables. PENDIENTE permite reintentar fallos externos; RESINCRONIZADO conserva resultado; CONFLICTO representa revisión. La reserva se confirma antes de contactar a G5; log y cobro F8 se confirman juntos al conciliar. No altera tablas ni saldos de G6.
