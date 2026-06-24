-- ============================================================================
-- bd_core_mobile — Capa operacional de canales moviles (Banco Andino)
-- ----------------------------------------------------------------------------
-- Base PostgreSQL servida por un backend FastAPI "mobile" (puerto sugerido 8003).
-- La consumen DOS apps moviles:
--   - App Fuerza de Ventas (Flutter)   -> originacion en campo (escritura)
--   - App Clientes appbanco_s8 (Kotlin) -> autoservicio (consulta + solicitudes)
--
-- Relacion con el nucleo bd_core_financiero (core 8001 + homebanking 8002):
--   - mobile -> core : solicitudes capturadas se PROMUEVEN al core via servicio
--                      (cola sync_outbox -> dsolicitud / dcliente del core).
--   - core -> mobile : estados, saldos, cronograma y movimientos se REPLICAN a
--                      las tablas espejo (prefijo cr_) para consulta offline.
--
-- Convencion de nombres: snake_case OLTP, PK UUID, FKs con sufijo _id.
-- Puente al core: columnas cod_* que mapean a los cod* del core
-- (codcliente, codsolicitud, codcuentacredito...). NO se comparten PKs.
-- ============================================================================

-- Requiere PostgreSQL 13+ (gen_random_uuid en pgcrypto / nativo en PG18).
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ============================================================================
-- GRUPO 1 — IDENTIDAD / CATALOGOS  (referencia, algunos espejo del core)
-- ============================================================================

-- Verificar si la tabla agencias ya existe, si no, crearla
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'agencias') THEN
        CREATE TABLE agencias (
            id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            cod_agencia     VARCHAR(20) UNIQUE NOT NULL,
            nombre          VARCHAR(100) NOT NULL,
            region          VARCHAR(50),
            lat             DECIMAL(10,7),
            lng             DECIMAL(10,7),
            activa          BOOLEAN NOT NULL DEFAULT TRUE,
            created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
        );
    END IF;
END $$;

-- Verificar si la tabla asesores ya existe, si no, crearla
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'asesores') THEN
        CREATE TABLE asesores (
            id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            cod_asesor        VARCHAR(20) UNIQUE,
            codigo_empleado   VARCHAR(10) UNIQUE NOT NULL,
            nombres           VARCHAR(100) NOT NULL,
            apellidos         VARCHAR(100) NOT NULL,
            agencia_id        UUID REFERENCES agencias(id),
            perfil            VARCHAR(20) NOT NULL DEFAULT 'operador'
                              CHECK (perfil IN ('operador','super_operador','supervisor','administrador')),
            password_hash     TEXT NOT NULL,
            email             VARCHAR(100),
            telefono          VARCHAR(15),
            token_fcm         TEXT,
            intentos_fallidos INTEGER NOT NULL DEFAULT 0,
            bloqueado_hasta   TIMESTAMPTZ,
            activo            BOOLEAN NOT NULL DEFAULT TRUE,
            created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
        );
    END IF;
END $$;

-- Clientes. Espejo del core (dcliente) + datos capturados en campo.
-- NOTA: Si ya existe la tabla 'clientes' del script anterior, la renombramos
DO $$ 
BEGIN
    -- Verificar si existe la tabla clientes del script anterior
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'clientes' AND table_schema = 'public') THEN
        -- Si existe, verificar si tiene la estructura que esperamos (con cod_cliente)
        IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'clientes' AND column_name = 'cod_cliente') THEN
            -- Es la tabla antigua, la renombramos
            ALTER TABLE clientes RENAME TO clientes_legacy;
            RAISE NOTICE 'Tabla clientes renombrada a clientes_legacy para evitar conflicto';
        END IF;
    END IF;
    
    -- Crear la tabla clientes del core si no existe
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'clientes' AND table_schema = 'public') THEN
        CREATE TABLE clientes (
            id                       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            cod_cliente              VARCHAR(20) UNIQUE,
            numero_documento         VARCHAR(15) UNIQUE NOT NULL,
            tipo_documento           VARCHAR(5) NOT NULL DEFAULT 'DNI' CHECK (tipo_documento IN ('DNI','RUC','CE')),
            nombres                  VARCHAR(100) NOT NULL,
            apellidos                VARCHAR(100) NOT NULL,
            fecha_nacimiento         DATE,
            estado_civil             VARCHAR(15),
            telefono                 VARCHAR(15),
            email                    VARCHAR(100),
            direccion                TEXT,
            tipo_negocio             VARCHAR(30),
            nombre_negocio           VARCHAR(100),
            antiguedad_negocio_meses INTEGER,
            ingresos_estimados       DECIMAL(12,2),
            lat                      DECIMAL(10,7),
            lng                      DECIMAL(10,7),
            calificacion_sbs         VARCHAR(15),
            es_prospecto             BOOLEAN NOT NULL DEFAULT FALSE,
            created_at               TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at               TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        RAISE NOTICE 'Tabla clientes del core creada exitosamente';
    END IF;
END $$;

-- ============================================================================
-- GRUPO 2 — ESPEJO DEL CORE (read-only en mobile; sync core -> mobile)
--   Prefijo cr_ (core-replica). Se actualizan por el servicio de sync.
-- ============================================================================

-- Espejo de dcuentacredito + fagcuentacredito (posicion del credito).
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'cr_creditos') THEN
        CREATE TABLE cr_creditos (
            id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            cod_cuenta_credito   VARCHAR(30) UNIQUE NOT NULL,
            cliente_id           UUID NOT NULL REFERENCES clientes(id),
            producto             VARCHAR(40),
            monto_desembolsado   DECIMAL(12,2),
            saldo_capital        DECIMAL(12,2),
            saldo_total          DECIMAL(12,2),
            dias_mora            INTEGER NOT NULL DEFAULT 0,
            calificacion_interna VARCHAR(20),
            estado               VARCHAR(20),
            fecha_desembolso     DATE,
            tea                  DECIMAL(5,2),
            cuotas_total         INTEGER,
            cuotas_pagadas       INTEGER,
            sync_at              TIMESTAMPTZ NOT NULL DEFAULT now()
        );
    END IF;
END $$;

-- Espejo de fplanpagomes (cronograma de cuotas).
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'cr_cronograma_pagos') THEN
        CREATE TABLE cr_cronograma_pagos (
            id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            cod_cuenta_credito  VARCHAR(30) NOT NULL REFERENCES cr_creditos(cod_cuenta_credito) ON DELETE CASCADE,
            nro_cuota           INTEGER NOT NULL,
            fecha_vencimiento   DATE NOT NULL,
            monto_cuota         DECIMAL(10,2),
            monto_capital       DECIMAL(10,2),
            monto_interes       DECIMAL(10,2),
            saldo               DECIMAL(12,2),
            estado_cuota        VARCHAR(20),
            fecha_pago          DATE,
            sync_at             TIMESTAMPTZ NOT NULL DEFAULT now(),
            UNIQUE (cod_cuenta_credito, nro_cuota)
        );
    END IF;
END $$;

-- Espejo de dcuentaahorro + fcuentaahorro (para app de clientes).
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'cr_cuentas_ahorro') THEN
        CREATE TABLE cr_cuentas_ahorro (
            id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            cod_cuenta_ahorro   VARCHAR(30) UNIQUE NOT NULL,
            cliente_id          UUID NOT NULL REFERENCES clientes(id),
            tipo_cuenta         VARCHAR(40),
            moneda              VARCHAR(3) DEFAULT 'PEN',
            saldo_capital       DECIMAL(12,2),
            saldo_interes       DECIMAL(12,2),
            tea                 DECIMAL(5,2),
            estado              VARCHAR(20),
            sync_at             TIMESTAMPTZ NOT NULL DEFAULT now()
        );
    END IF;
END $$;

-- Espejo de foperaciones (movimientos: pagos, transferencias) para app clientes.
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'cr_movimientos') THEN
        CREATE TABLE cr_movimientos (
            id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            cod_operacion       VARCHAR(40) UNIQUE NOT NULL,
            cliente_id          UUID NOT NULL REFERENCES clientes(id),
            cod_cuenta          VARCHAR(30),
            tipo                VARCHAR(10),
            concepto            VARCHAR(60),
            canal               VARCHAR(20),
            monto               DECIMAL(12,2) NOT NULL,
            moneda              VARCHAR(3) DEFAULT 'PEN',
            fecha_operacion     TIMESTAMPTZ NOT NULL,
            sync_at             TIMESTAMPTZ NOT NULL DEFAULT now()
        );
    END IF;
END $$;

-- ============================================================================
-- GRUPO 3 — OPERACION FUERZA DE VENTAS (origen; escribe la app Flutter)
-- ============================================================================

DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'creditos_preaprobados') THEN
        CREATE TABLE creditos_preaprobados (
            id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            cliente_id           UUID NOT NULL REFERENCES clientes(id),
            asesor_id            UUID REFERENCES asesores(id),
            monto_maximo         DECIMAL(12,2) NOT NULL,
            plazo_sugerido_meses INTEGER,
            tea_referencial      DECIMAL(5,2),
            score_confianza      INTEGER CHECK (score_confianza BETWEEN 0 AND 100),
            vigente              BOOLEAN NOT NULL DEFAULT TRUE,
            fecha_calculo        DATE,
            fecha_vencimiento    DATE,
            created_at           TIMESTAMPTZ NOT NULL DEFAULT now()
        );
    END IF;
END $$;

-- Cartera asignada del dia (RF-09). UNIQUE evita duplicar cliente por dia.
DO $$ 
BEGIN
    -- Verificar si existe la tabla cartera (del script anterior)
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'cartera' AND table_schema = 'public') THEN
        -- Renombrar la tabla antigua si no tiene la estructura que esperamos
        IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'cartera' AND column_name = 'asesor_id') THEN
            ALTER TABLE cartera RENAME TO cartera_legacy;
            RAISE NOTICE 'Tabla cartera renombrada a cartera_legacy para evitar conflicto';
        END IF;
    END IF;
    
    -- Crear la tabla cartera_diaria del core
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'cartera_diaria') THEN
        CREATE TABLE cartera_diaria (
            id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            asesor_id          UUID NOT NULL REFERENCES asesores(id),
            cliente_id         UUID NOT NULL REFERENCES clientes(id),
            agencia_id         UUID REFERENCES agencias(id),
            fecha_asignacion   DATE NOT NULL,
            tipo_gestion       VARCHAR(30) NOT NULL
                               CHECK (tipo_gestion IN ('RENOVACION','AMPLIACION','NUEVA_SOLICITUD',
                                                       'SEGUIMIENTO','RECUPERACION_MORA','DESERTOR')),
            prioridad          VARCHAR(10) DEFAULT 'normal' CHECK (prioridad IN ('alta','media','normal')),
            score_prioridad    INTEGER DEFAULT 0,
            monto_credito      DECIMAL(12,2),
            estado_visita      VARCHAR(20) DEFAULT 'pendiente'
                               CHECK (estado_visita IN ('pendiente','visitado','no_encontrado','reagendado','negocio_cerrado')),
            resultado_visita   VARCHAR(30),
            observacion_visita TEXT,
            timestamp_visita   TIMESTAMPTZ,
            lat_visita         DECIMAL(10,7),
            lng_visita         DECIMAL(10,7),
            orden_manual       INTEGER,
            UNIQUE (asesor_id, cliente_id, fecha_asignacion)
        );
        RAISE NOTICE 'Tabla cartera_diaria creada exitosamente';
    END IF;
END $$;

DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'campanas_activas') THEN
        CREATE TABLE campanas_activas (
            id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            asesor_id         UUID NOT NULL REFERENCES asesores(id),
            cliente_id        UUID NOT NULL REFERENCES clientes(id),
            tipo              VARCHAR(30),
            monto_ofertado    DECIMAL(12,2),
            fecha_vencimiento DATE,
            activa            BOOLEAN NOT NULL DEFAULT TRUE,
            created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
        );
    END IF;
END $$;

-- Solicitud de credito capturada en campo (M5). Se promueve al core (dsolicitud).
DO $$ 
BEGIN
    -- Verificar si existe la tabla solicitudes (del script anterior)
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'solicitudes' AND table_schema = 'public') THEN
        -- Renombrar la tabla antigua
        ALTER TABLE solicitudes RENAME TO solicitudes_legacy;
        RAISE NOTICE 'Tabla solicitudes renombrada a solicitudes_legacy para evitar conflicto';
    END IF;
    
    -- Crear la tabla solicitudes_credito del core
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'solicitudes_credito') THEN
        CREATE TABLE solicitudes_credito (
            id                       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            numero_expediente        VARCHAR(20) UNIQUE,
            cod_solicitud_core       VARCHAR(20),
            asesor_id                UUID REFERENCES asesores(id),  -- nullable para canal='cliente'
            cliente_id               UUID NOT NULL REFERENCES clientes(id),
            agencia_id               UUID REFERENCES agencias(id),
            canal                    VARCHAR(15) NOT NULL DEFAULT 'asesor'
                                     CHECK (canal IN ('asesor','cliente')),
            tipo_negocio             VARCHAR(30),
            nombre_negocio           VARCHAR(100),
            actividad_economica      VARCHAR(10),
            antiguedad_negocio_meses INTEGER,
            ingresos_estimados       DECIMAL(12,2),
            gastos_mensuales         DECIMAL(12,2),
            patrimonio_estimado      DECIMAL(12,2),
            tiene_conyuge            BOOLEAN DEFAULT FALSE,
            conyuge_json             JSONB,
            tiene_garante            BOOLEAN DEFAULT FALSE,
            garante_json             JSONB,
            monto_solicitado         DECIMAL(12,2) NOT NULL,
            plazo_meses              INTEGER,
            moneda                   VARCHAR(3) DEFAULT 'PEN',
            tipo_cuota               VARCHAR(10) DEFAULT 'mensual',
            garantia                 VARCHAR(20),
            destino_credito          TEXT,
            cuota_estimada           DECIMAL(10,2),
            tea_referencial          DECIMAL(5,2),
            estado                   VARCHAR(30) NOT NULL DEFAULT 'borrador'
                                     CHECK (estado IN ('borrador','enviado','recibido_comite','en_evaluacion',
                                                       'aprobado','condicionado','rechazado','desembolsado')),
            monto_aprobado           DECIMAL(12,2),
            motivo_rechazo           TEXT,
            condicion_adicional      TEXT,
            analista_asignado        VARCHAR(100),
            firma_cliente_base64     TEXT,
            lat_captura              DECIMAL(10,7),
            lng_captura              DECIMAL(10,7),
            pendiente_sync           BOOLEAN NOT NULL DEFAULT FALSE,
            created_at               TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at               TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        RAISE NOTICE 'Tabla solicitudes_credito creada exitosamente';
    END IF;
END $$;

-- Solicitudes Documentos
DO $$ 
BEGIN
    -- Verificar si existe la tabla solicitudes_documentos (del script anterior)
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'solicitudes_documentos' AND table_schema = 'public') THEN
        -- Si existe, verificar si tiene la estructura correcta
        IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'solicitudes_documentos' AND column_name = 'storage_url') THEN
            -- Es la tabla del core, no hacer nada
            RAISE NOTICE 'Tabla solicitudes_documentos ya existe con la estructura correcta';
        ELSE
            -- Es la tabla antigua, renombrar
            ALTER TABLE solicitudes_documentos RENAME TO solicitudes_documentos_legacy;
            RAISE NOTICE 'Tabla solicitudes_documentos renombrada a solicitudes_documentos_legacy para evitar conflicto';
        END IF;
    END IF;
    
    -- Crear la tabla solicitudes_documentos del core si no existe
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'solicitudes_documentos') THEN
        CREATE TABLE solicitudes_documentos (
            id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            solicitud_id    UUID NOT NULL REFERENCES solicitudes_credito(id) ON DELETE CASCADE,
            tipo_documento  VARCHAR(40) NOT NULL,
            storage_url     TEXT,
            tamanio_kb      INTEGER,
            nitidez_score   DECIMAL(5,2),
            created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        RAISE NOTICE 'Tabla solicitudes_documentos creada exitosamente';
    END IF;
END $$;

-- Consultas Buro
DO $$ 
BEGIN
    -- Verificar si existe la tabla consultas_buro (del script anterior)
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'consultas_buro' AND table_schema = 'public') THEN
        -- Verificar si tiene la estructura correcta
        IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'consultas_buro' AND column_name = 'resultado_json') THEN
            -- Es la tabla del core, no hacer nada
            RAISE NOTICE 'Tabla consultas_buro ya existe con la estructura correcta';
        ELSE
            -- Es la tabla antigua, renombrar
            ALTER TABLE consultas_buro RENAME TO consultas_buro_legacy;
            RAISE NOTICE 'Tabla consultas_buro renombrada a consultas_buro_legacy para evitar conflicto';
        END IF;
    END IF;
    
    -- Crear la tabla consultas_buro del core si no existe
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'consultas_buro') THEN
        CREATE TABLE consultas_buro (
            id                          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            asesor_id                   UUID NOT NULL REFERENCES asesores(id),
            cliente_id                  UUID NOT NULL REFERENCES clientes(id),
            solicitud_id                UUID REFERENCES solicitudes_credito(id),
            dni_consultado              VARCHAR(15) NOT NULL,
            calificacion_sbs            VARCHAR(20),
            entidades_con_deuda         INTEGER,
            deuda_total_pen             DECIMAL(12,2),
            mayor_deuda                 DECIMAL(12,2),
            dias_mayor_mora             INTEGER,
            en_lista_negra              BOOLEAN NOT NULL DEFAULT FALSE,
            motivo_bloqueo              TEXT,
            resultado_json              JSONB,
            firma_consentimiento_base64 TEXT,
            created_at                  TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        RAISE NOTICE 'Tabla consultas_buro del core creada exitosamente';
    END IF;
END $$;

-- Acciones Cobranza
DO $$ 
BEGIN
    -- Verificar si existe la tabla acciones_cobranza_pendientes (del script anterior)
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'acciones_cobranza_pendientes' AND table_schema = 'public') THEN
        ALTER TABLE acciones_cobranza_pendientes RENAME TO acciones_cobranza_pendientes_legacy;
        RAISE NOTICE 'Tabla acciones_cobranza_pendientes renombrada a acciones_cobranza_pendientes_legacy para evitar conflicto';
    END IF;
    
    -- Crear la tabla acciones_cobranza del core
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'acciones_cobranza') THEN
        CREATE TABLE acciones_cobranza (
            id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            asesor_id         UUID NOT NULL REFERENCES asesores(id),
            cliente_id        UUID NOT NULL REFERENCES clientes(id),
            cod_cuenta_credito VARCHAR(30) REFERENCES cr_creditos(cod_cuenta_credito),
            tipo_gestion      VARCHAR(20) CHECK (tipo_gestion IN ('visita','llamada','mensaje')),
            resultado         VARCHAR(30) CHECK (resultado IN ('compromiso_pago','pago_parcial','sin_contacto','se_niega')),
            monto_pagado      DECIMAL(12,2),
            fecha_compromiso  DATE,
            monto_compromiso  DECIMAL(12,2),
            observaciones     TEXT,
            lat               DECIMAL(10,7),
            lng               DECIMAL(10,7),
            timestamp_gestion TIMESTAMPTZ NOT NULL DEFAULT now(),
            pendiente_sync    BOOLEAN NOT NULL DEFAULT FALSE
        );
        RAISE NOTICE 'Tabla acciones_cobranza creada exitosamente';
    END IF;
END $$;

DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'alertas_cartera') THEN
        CREATE TABLE alertas_cartera (
            id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            asesor_id   UUID NOT NULL REFERENCES asesores(id),
            cliente_id  UUID NOT NULL REFERENCES clientes(id),
            tipo_alerta VARCHAR(30) CHECK (tipo_alerta IN ('primer_dia_mora','mora_30d','mora_60d','pago_parcial','pago_total')),
            mensaje     TEXT,
            leida       BOOLEAN NOT NULL DEFAULT FALSE,
            created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
        );
    END IF;
END $$;

-- Solicitudes Notas Internas
DO $$ 
BEGIN
    -- Verificar si existe la tabla solicitudes_notas_internas (del script anterior)
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'solicitudes_notas_internas' AND table_schema = 'public') THEN
        -- Verificar si tiene la estructura correcta
        IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'solicitudes_notas_internas' AND column_name = 'solicitud_id') THEN
            -- Verificar si la columna solicitud_id referencia a solicitudes_credito o a la antigua
            IF NOT EXISTS (SELECT 1 FROM information_schema.constraint_column_usage 
                           WHERE table_name = 'solicitudes_notas_internas' AND column_name = 'solicitud_id'
                           AND constraint_name LIKE '%solicitudes_credito%') THEN
                -- Es la tabla antigua, renombrar
                ALTER TABLE solicitudes_notas_internas RENAME TO solicitudes_notas_internas_legacy;
                RAISE NOTICE 'Tabla solicitudes_notas_internas renombrada a solicitudes_notas_internas_legacy para evitar conflicto';
            END IF;
        END IF;
    END IF;
    
    -- Crear la tabla solicitudes_notas_internas del core
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'solicitudes_notas_internas') THEN
        CREATE TABLE solicitudes_notas_internas (
            id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            solicitud_id UUID NOT NULL REFERENCES solicitudes_credito(id) ON DELETE CASCADE,
            asesor_id    UUID NOT NULL REFERENCES asesores(id),
            contenido    TEXT NOT NULL CHECK (char_length(contenido) <= 500),
            created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        RAISE NOTICE 'Tabla solicitudes_notas_internas del core creada exitosamente';
    END IF;
END $$;

-- ============================================================================
-- GRUPO 4 — APP DE CLIENTES (autoservicio appbanco_s8)
-- ============================================================================

-- Credenciales del cliente (equivalente a usuarios_homebanking del core).
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'usuarios_cliente') THEN
        CREATE TABLE usuarios_cliente (
            id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            cliente_id        UUID NOT NULL UNIQUE REFERENCES clientes(id),
            username          VARCHAR(50) UNIQUE NOT NULL,
            password_hash     TEXT NOT NULL,
            token_fcm         TEXT,
            activo            BOOLEAN NOT NULL DEFAULT TRUE,
            bloqueado         BOOLEAN NOT NULL DEFAULT FALSE,
            intentos_fallidos INTEGER NOT NULL DEFAULT 0,
            ultimo_acceso     TIMESTAMPTZ,
            created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
        );
    END IF;
END $$;

-- Tarjetas de credito (la app appbanco_s8 las muestra; el core no las modela aun).
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'tarjetas') THEN
        CREATE TABLE tarjetas (
            id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            cliente_id          UUID NOT NULL REFERENCES clientes(id),
            numero_enmascarado  VARCHAR(25) NOT NULL,
            marca               VARCHAR(20),
            linea_credito       DECIMAL(12,2),
            saldo_utilizado     DECIMAL(12,2),
            fecha_corte         DATE,
            fecha_pago          DATE,
            estado              VARCHAR(20) DEFAULT 'activa',
            created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
        );
    END IF;
END $$;

-- Operaciones iniciadas por el cliente (pago de cuota, transferencia).
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'operaciones_cliente') THEN
        CREATE TABLE operaciones_cliente (
            id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            cliente_id         UUID NOT NULL REFERENCES clientes(id),
            cod_cuenta_origen  VARCHAR(30),
            cod_cuenta_destino VARCHAR(30),
            tipo               VARCHAR(20) CHECK (tipo IN ('pago_cuota','transferencia','recarga')),
            monto              DECIMAL(12,2) NOT NULL,
            moneda             VARCHAR(3) DEFAULT 'PEN',
            estado             VARCHAR(20) NOT NULL DEFAULT 'pendiente'
                               CHECK (estado IN ('pendiente','enviada','confirmada','rechazada')),
            cod_operacion_core VARCHAR(40),
            created_at         TIMESTAMPTZ NOT NULL DEFAULT now()
        );
    END IF;
END $$;

-- Notificaciones para ambas apps (push / centro de notificaciones).
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'notificaciones') THEN
        CREATE TABLE notificaciones (
            id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            destinatario_tipo VARCHAR(10) NOT NULL CHECK (destinatario_tipo IN ('asesor','cliente')),
            asesor_id    UUID REFERENCES asesores(id),
            cliente_id   UUID REFERENCES clientes(id),
            titulo       VARCHAR(120) NOT NULL,
            cuerpo       TEXT,
            tipo         VARCHAR(40),
            data_json    JSONB,
            leida        BOOLEAN NOT NULL DEFAULT FALSE,
            created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
        );
    END IF;
END $$;

-- ============================================================================
-- GRUPO 5 — PUENTE DE SINCRONIZACION mobile <-> core
-- ============================================================================

-- Cola de salida: entidades de mobile que deben promoverse/aplicarse al core.
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'sync_outbox') THEN
        CREATE TABLE sync_outbox (
            id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            entidad         VARCHAR(40) NOT NULL,
            entidad_id      UUID NOT NULL,
            operacion       VARCHAR(10) NOT NULL CHECK (operacion IN ('create','update','delete')),
            payload         JSONB NOT NULL,
            estado          VARCHAR(15) NOT NULL DEFAULT 'pendiente'
                            CHECK (estado IN ('pendiente','procesando','aplicado','error')),
            intentos        INTEGER NOT NULL DEFAULT 0,
            core_ref        VARCHAR(40),
            ultimo_error    TEXT,
            created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
            procesado_at    TIMESTAMPTZ
        );
    END IF;
END $$;

-- Bitacora de sincronizacion (auditoria de ambas direcciones).
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'sync_log') THEN
        CREATE TABLE sync_log (
            id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            direccion    VARCHAR(15) NOT NULL CHECK (direccion IN ('mobile_a_core','core_a_mobile')),
            entidad      VARCHAR(40) NOT NULL,
            referencia   VARCHAR(60),
            resultado    VARCHAR(15) NOT NULL CHECK (resultado IN ('ok','error')),
            detalle      TEXT,
            created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
        );
    END IF;
END $$;

-- ============================================================================
-- INDICES recomendados (con verificación de existencia)
-- ============================================================================

DO $$ 
BEGIN
    -- Índice para cartera_diaria
    IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_cartera_asesor_fecha') THEN
        CREATE INDEX idx_cartera_asesor_fecha ON cartera_diaria (asesor_id, fecha_asignacion);
    END IF;
    
    IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_cartera_score') THEN
        CREATE INDEX idx_cartera_score ON cartera_diaria (score_prioridad DESC);
    END IF;
    
    -- Índices para solicitudes_credito
    IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_solicitudes_asesor') THEN
        CREATE INDEX idx_solicitudes_asesor ON solicitudes_credito (asesor_id, created_at DESC);
    END IF;
    
    IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_solicitudes_estado') THEN
        CREATE INDEX idx_solicitudes_estado ON solicitudes_credito (estado);
    END IF;
    
    IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_solicitudes_pendsync') THEN
        CREATE INDEX idx_solicitudes_pendsync ON solicitudes_credito (pendiente_sync) WHERE pendiente_sync = TRUE;
    END IF;
    
    -- Índice para cronograma
    IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_cronograma_credito') THEN
        CREATE INDEX idx_cronograma_credito ON cr_cronograma_pagos (cod_cuenta_credito);
    END IF;
    
    -- Índice para movimientos
    IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_movimientos_cliente') THEN
        CREATE INDEX idx_movimientos_cliente ON cr_movimientos (cliente_id, fecha_operacion DESC);
    END IF;
    
    -- Índice para alertas
    IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_alertas_asesor_noleida') THEN
        CREATE INDEX idx_alertas_asesor_noleida ON alertas_cartera (asesor_id) WHERE leida = FALSE;
    END IF;
    
    -- Índice para sync_outbox
    IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_outbox_pendiente') THEN
        CREATE INDEX idx_outbox_pendiente ON sync_outbox (estado) WHERE estado = 'pendiente';
    END IF;
    
    RAISE NOTICE '✅ Todos los índices fueron verificados/creados correctamente';
END $$;

-- ============================================================================
-- VERIFICACIÓN FINAL
-- ============================================================================

DO $$ 
DECLARE
    v_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO v_count FROM information_schema.tables 
    WHERE table_schema = 'public' 
    AND table_name IN ('agencias', 'asesores', 'clientes', 'cr_creditos', 'cr_cronograma_pagos',
                       'cartera_diaria', 'solicitudes_credito', 'solicitudes_documentos',
                       'consultas_buro', 'acciones_cobranza', 'alertas_cartera',
                       'solicitudes_notas_internas', 'usuarios_cliente', 'tarjetas',
                       'operaciones_cliente', 'notificaciones', 'sync_outbox', 'sync_log');
    
    RAISE NOTICE '✅ Tablas del core mobile creadas/verificadas: % de 19', v_count;
    RAISE NOTICE '✅ Script 01_DDL_create_tables_core_mobile.sql ejecutado exitosamente';
END $$;

-- ============================================================================
-- FIN bd_core_mobile (VERSIÓN CORREGIDA Y COMPATIBLE)
-- ============================================================================


-- ============================================================================
-- bd_core_mobile — 02) CATALOGOS  (datos genericos: agencias + asesores)
-- ----------------------------------------------------------------------------
-- 3 agencias ficticias y 30 asesores (10 por agencia). Datos de demostracion.
-- Login de la app Fuerza de Ventas:  codigo_empleado = 0001..0030
-- Contrasena para TODOS los asesores:  1234
--   (hash bcrypt valido, verificado contra passlib/CryptContext del backend)
-- ============================================================================

DO $$
DECLARE
    v_agencias_count INTEGER;
    v_asesores_count INTEGER;
    v_por_agencia TEXT;
BEGIN
    -- ── Agencias (solo si no existen) ───────────────────────────────────────────
    SELECT COUNT(*) INTO v_agencias_count FROM agencias;
    
    IF v_agencias_count = 0 THEN
        INSERT INTO agencias (cod_agencia, nombre, region, lat, lng, activa) VALUES
            ('AG-01', 'Agencia Norte',  NULL, NULL, NULL, TRUE),
            ('AG-02', 'Agencia Centro', NULL, NULL, NULL, TRUE),
            ('AG-03', 'Agencia Sur',    NULL, NULL, NULL, TRUE);
        RAISE NOTICE '✅ Agencias insertadas: 3';
    ELSE
        RAISE NOTICE 'ℹ️  Agencias ya existen (% registros), omitiendo inserción', v_agencias_count;
    END IF;

    -- ── Asesores (solo si no existen) ───────────────────────────────────────────
    SELECT COUNT(*) INTO v_asesores_count FROM asesores;
    
    IF v_asesores_count = 0 THEN
        INSERT INTO asesores (cod_asesor, codigo_empleado, nombres, apellidos, agencia_id, perfil, password_hash)
        SELECT v.cod_asesor, v.codigo_empleado, v.nombres, v.apellidos, a.id, v.perfil,
               '$2b$12$D.eZtoXYYW79A0.tN9XwgOz4.t2fIqnGbiNoEY.n4Bvq6u/prRrTe'
        FROM (VALUES
            -- AGENCIA NORTE (0001-0010)
            ('A001','0001','Carlos','Ramirez Quispe',  'AG-01','supervisor'),
            ('A002','0002','Lucia','Flores Mamani',     'AG-01','operador'),
            ('A003','0003','Jorge','Huaman Condori',    'AG-01','operador'),
            ('A004','0004','Rosa','Apaza Vargas',       'AG-01','operador'),
            ('A005','0005','Miguel','Ccahua Soto',      'AG-01','operador'),
            ('A006','0006','Elena','Quispe Ramos',      'AG-01','operador'),
            ('A007','0007','Victor','Mamani Huanca',    'AG-01','operador'),
            ('A008','0008','Sofia','Condori Lazo',      'AG-01','operador'),
            ('A009','0009','Raul','Vargas Inga',        'AG-01','operador'),
            ('A010','0010','Carmen','Soto Ñahui',       'AG-01','operador'),
            -- AGENCIA CENTRO (0011-0020)
            ('A011','0011','Pedro','Gutierrez Rojas',   'AG-02','supervisor'),
            ('A012','0012','Ana','Castro Paredes',      'AG-02','operador'),
            ('A013','0013','Luis','Meza Quinto',        'AG-02','operador'),
            ('A014','0014','Diana','Aliaga Camargo',    'AG-02','operador'),
            ('A015','0015','Oscar','Baldeon Sinche',    'AG-02','operador'),
            ('A016','0016','Patricia','Riveros Yupanqui','AG-02','operador'),
            ('A017','0017','Hector','Caceres Bullon',   'AG-02','operador'),
            ('A018','0018','Gloria','Espinoza Matos',   'AG-02','operador'),
            ('A019','0019','Javier','Pariona Taipe',    'AG-02','operador'),
            ('A020','0020','Nadia','Lopez Curo',        'AG-02','operador'),
            -- AGENCIA SUR (0021-0030)
            ('A021','0021','Fernando','Salazar Beraun', 'AG-03','supervisor'),
            ('A022','0022','Monica','Orihuela Cardenas','AG-03','operador'),
            ('A023','0023','Cesar','Bravo Galarza',     'AG-03','operador'),
            ('A024','0024','Veronica','Hinostroza Lozano','AG-03','operador'),
            ('A025','0025','Daniel','Maravi Surichaqui', 'AG-03','operador'),
            ('A026','0026','Karina','Poma Astuhuaman',  'AG-03','operador'),
            ('A027','0027','Renato','Chuquillanqui Veliz','AG-03','operador'),
            ('A028','0028','Ingrid','Ramos Palomino',   'AG-03','operador'),
            ('A029','0029','Alex','Quispe Bendezu',     'AG-03','operador'),
            ('A030','0030','Yesenia','Huaroc Pacheco',  'AG-03','operador')
        ) AS v(cod_asesor, codigo_empleado, nombres, apellidos, cod_agencia, perfil)
        JOIN agencias a ON a.cod_agencia = v.cod_agencia;
        
        RAISE NOTICE '✅ Asesores insertados: 30';
    ELSE
        RAISE NOTICE 'ℹ️  Asesores ya existen (% registros), omitiendo inserción', v_asesores_count;
    END IF;

    -- ── Verificacion rapida (recontar después de posibles inserciones) ─────────
    SELECT COUNT(*) INTO v_agencias_count FROM agencias;
    SELECT COUNT(*) INTO v_asesores_count FROM asesores;
    
    RAISE NOTICE '📊 Verificación final:';
    RAISE NOTICE '   Agencias: %', v_agencias_count;
    RAISE NOTICE '   Asesores: %', v_asesores_count;
    
    -- Mostrar distribución por agencia (usando un enfoque diferente)
    FOR v_por_agencia IN (
        SELECT ag.nombre || ': ' || COUNT(*)::text 
        FROM asesores a 
        JOIN agencias ag ON ag.id = a.agencia_id 
        GROUP BY ag.nombre
        ORDER BY ag.nombre
    ) LOOP
        RAISE NOTICE '   %', v_por_agencia;
    END LOOP;
END $$;

-- ============================================================================
-- FIN catalogos (VERSIÓN CORREGIDA Y COMPATIBLE)
-- ============================================================================





-- ============================================================================
-- bd_core_mobile — 03) CLIENTES  (600 clientes + acceso a la app de clientes)
-- ----------------------------------------------------------------------------
-- 30 asesores x 20 clientes = 600 clientes.
--   cod_cliente : C0001 .. C0600   (numero correlativo = clave de mapeo)
--   numero_documento (DNI) : 40000001 .. 40000600
--   Reparto por asesor: clientes C(20k+1 .. 20k+20) -> asesor k+1 (script 04).
-- Cada cliente tiene acceso a la app:  username = DNI   ·   password = 1234
-- Generacion DETERMINISTA (sin random) -> re-ejecutar produce los mismos datos.
-- ============================================================================

DO $$
DECLARE
    v_nombres   TEXT[] := ARRAY[
        'Maria','Jose','Rosa','Pedro','Lucia','Juan','Carmen','Luis','Ana','Cesar',
        'Sonia','Walter','Yolanda','Marco','Elena','Raul','Gladys','Hugo','Nilda','Edwin'];
    v_apellidos TEXT[] := ARRAY[
        'Quispe','Mamani','Condori','Apaza','Huaman','Vargas','Flores','Ccahua','Soto','Ramos',
        'Inga','Ñahui','Lazo','Huanca','Taipe','Pariona','Aliaga','Meza','Poma','Maravi',
        'Orihuela','Bravo','Salazar','Beraun','Surichaqui'];
    v_negocios  TEXT[] := ARRAY[
        'bodega','restaurante','ferreteria','farmacia','peluqueria',
        'taller mecanico','sastreria','libreria','carpinteria','polleria'];
    i              INT;
    v_dni          TEXT;
    v_nom          TEXT;
    v_ape          TEXT;
    v_neg          TEXT;
    v_hash         TEXT := '$2b$12$D.eZtoXYYW79A0.tN9XwgOz4.t2fIqnGbiNoEY.n4Bvq6u/prRrTe';
    v_cli_id       UUID;
    v_clientes_count INT;
    v_usuarios_count INT;
    v_agencia_dist RECORD;
BEGIN
    -- Verificar si ya hay clientes
    SELECT COUNT(*) INTO v_clientes_count FROM clientes;
    
    IF v_clientes_count > 0 THEN
        RAISE NOTICE 'ℹ️  Ya existen % clientes en la base de datos, omitiendo inserción', v_clientes_count;
        RAISE NOTICE '📊 Clientes existentes: %', v_clientes_count;
        RAISE NOTICE '📊 Usuarios cliente existentes: %', (SELECT COUNT(*) FROM usuarios_cliente);
        RETURN;
    END IF;

    RAISE NOTICE '🔄 Iniciando inserción de 600 clientes...';
    
    FOR i IN 1..600 LOOP
        v_dni := lpad((40000000 + i)::text, 8, '0');
        v_nom := v_nombres[((i - 1) % array_length(v_nombres, 1)) + 1];
        v_ape := v_apellidos[((i * 7  - 1) % array_length(v_apellidos, 1)) + 1] || ' ' ||
                 v_apellidos[((i * 13 - 1) % array_length(v_apellidos, 1)) + 1];
        v_neg := v_negocios[((i - 1) % array_length(v_negocios, 1)) + 1];

        INSERT INTO clientes (
            cod_cliente, numero_documento, tipo_documento, nombres, apellidos,
            fecha_nacimiento, estado_civil, telefono, email, direccion,
            tipo_negocio, nombre_negocio, antiguedad_negocio_meses, ingresos_estimados,
            lat, lng, calificacion_sbs, es_prospecto
        ) VALUES (
            'C' || lpad(i::text, 4, '0'),
            v_dni, 'DNI', v_nom, v_ape,
            DATE '1972-01-01' + ((i * 97) % 9000),
            (ARRAY['soltero','casado','conviviente','viudo'])[((i - 1) % 4) + 1],
            '9' || lpad(((i * 811) % 100000000)::text, 8, '0'),
            lower(v_nom) || '.' || lower(split_part(v_ape, ' ', 1)) || i || '@correo.com',
            'Av. Principal ' || (100 + (i % 900)) || ' - ' ||
                (ARRAY['Agencia Norte','Agencia Centro','Agencia Sur'])[((i - 1) / 200) + 1],
            v_neg, initcap(v_neg) || ' ' || v_nom,
            6 + (i % 90),
            800 + (i % 40) * 150,
            NULL, NULL,
            (ARRAY['Normal','Normal','Normal','CPP','Deficiente'])[((i - 1) % 5) + 1],
            FALSE
        )
        RETURNING id INTO v_cli_id;

        -- Acceso a la app de clientes (appbanco_s8)
        INSERT INTO usuarios_cliente (cliente_id, username, password_hash, activo)
        VALUES (v_cli_id, v_dni, v_hash, TRUE);
        
        -- Mostrar progreso cada 100 clientes
        IF i % 100 = 0 THEN
            RAISE NOTICE '   Progreso: %/600 clientes insertados', i;
        END IF;
    END LOOP;

    -- Verificar resultados finales
    SELECT COUNT(*) INTO v_clientes_count FROM clientes;
    SELECT COUNT(*) INTO v_usuarios_count FROM usuarios_cliente;
    
    RAISE NOTICE '✅ Clientes insertados: %', v_clientes_count;
    RAISE NOTICE '✅ Accesos app creados: %', v_usuarios_count;
    RAISE NOTICE '📊 Distribución por agencia:';
    
    -- Mostrar distribución por agencia usando un loop con RECORD
    FOR v_agencia_dist IN (
        SELECT 
            CASE 
                WHEN (seq - 1) / 200 = 0 THEN 'Agencia Norte'
                WHEN (seq - 1) / 200 = 1 THEN 'Agencia Centro'
                ELSE 'Agencia Sur'
            END || ': ' || COUNT(*)::text AS distribucion
        FROM (
            SELECT generate_series(1, 600) AS seq
        ) AS clientes_series
        GROUP BY (seq - 1) / 200
        ORDER BY (seq - 1) / 200
    ) LOOP
        RAISE NOTICE '   %', v_agencia_dist.distribucion;
    END LOOP;
    
END $$;

-- ============================================================================
-- FIN clientes (VERSIÓN CORREGIDA Y COMPATIBLE)
-- ============================================================================





-- ============================================================================
-- bd_core_mobile — 04) CARTERA  (creditos + cronograma + cartera del dia +
--                                alertas + acciones de cobranza)
-- ----------------------------------------------------------------------------
-- Para cada uno de los 600 clientes (C0001..C0600) se genera 1 credito.
-- Reparto por asesor (20 clientes c/u) y por estado de cartera:
--     posicion  1..12  ->  VIGENTE  (al dia, dias_mora = 0)
--     posicion 13..17  ->  VENCIDA  (atraso 5..29 dias)
--     posicion 18..20  ->  MORA     (atraso 60..90 dias)
--   => por asesor: 12 vigente / 5 vencida / 3 mora
--   => total: 360 vigente / 150 vencida / 90 mora
-- Mapeo: cliente C(n) -> asesor codigo_empleado = lpad( ((n-1) DIV 20)+1 , 4).
-- Fechas relativas a CURRENT_DATE (la data se mantiene "fresca").
-- ============================================================================

DO $$
DECLARE
    n            INT;
    v_pos        INT;      -- 1..20 posicion del cliente dentro del asesor
    v_aseidx     INT;      -- 1..30 numero de asesor
    v_bucket     TEXT;     -- vigente | vencida | mora
    v_cli_id     UUID;
    v_ase_id     UUID;
    v_age_id     UUID;
    v_codcred    TEXT;
    -- financieros
    v_monto      NUMERIC;
    v_tea        NUMERIC;
    v_cuotas     INT;
    v_elapsed    INT;
    v_pagadas    INT;
    v_total      NUMERIC;
    v_cuota      NUMERIC;
    v_cap        NUMERIC;
    v_int        NUMERIC;
    v_desemb     DATE;
    v_diasmora   INT;
    v_estado     TEXT;
    v_calif      TEXT;
    v_saldocap   NUMERIC;
    v_saldotot   NUMERIC;
    -- cronograma
    k            INT;
    v_fven       DATE;
    v_estcuota   TEXT;
    v_fpago      DATE;
    v_saldo      NUMERIC;
    -- cartera diaria
    v_tipogest   TEXT;
    v_prioridad  TEXT;
    v_score      INT;
    -- conteos para verificar
    v_creditos_count INT;
    v_cuotas_count INT;
    v_cartera_count INT;
    v_alertas_count INT;
    v_cobranzas_count INT;
    -- variables RECORD para los loops de verificación
    v_dist_estado RECORD;
    v_dist_agencia RECORD;
BEGIN
    -- Verificar si ya existen creditos
    SELECT COUNT(*) INTO v_creditos_count FROM cr_creditos;
    
    IF v_creditos_count > 0 THEN
        RAISE NOTICE 'ℹ️  Ya existen % creditos en la base de datos, omitiendo inserción', v_creditos_count;
        RAISE NOTICE '📊 Resumen actual:';
        RAISE NOTICE '   Creditos: %', (SELECT COUNT(*) FROM cr_creditos);
        RAISE NOTICE '   Cuotas: %', (SELECT COUNT(*) FROM cr_cronograma_pagos);
        RAISE NOTICE '   Cartera dia: %', (SELECT COUNT(*) FROM cartera_diaria);
        RAISE NOTICE '   Alertas: %', (SELECT COUNT(*) FROM alertas_cartera);
        RAISE NOTICE '   Cobranzas: %', (SELECT COUNT(*) FROM acciones_cobranza);
        RETURN;
    END IF;

    RAISE NOTICE '🔄 Iniciando generación de cartera para 600 clientes...';
    
    FOR n IN 1..600 LOOP
        v_aseidx := ((n - 1) / 20) + 1;          -- 1..30
        v_pos    := ((n - 1) % 20) + 1;          -- 1..20

        IF    v_pos <= 12 THEN v_bucket := 'vigente';
        ELSIF v_pos <= 17 THEN v_bucket := 'vencida';
        ELSE                   v_bucket := 'mora';
        END IF;

        SELECT id INTO v_cli_id FROM clientes WHERE cod_cliente = 'C' || lpad(n::text, 4, '0');
        SELECT a.id, a.agencia_id INTO v_ase_id, v_age_id
            FROM asesores a WHERE a.codigo_empleado = lpad(v_aseidx::text, 4, '0');

        v_codcred := 'CRED-' || lpad(n::text, 5, '0');

        -- ── Parametros del credito ───────────────────────────────────────────
        v_monto  := 5000 + ((n * 317) % 251) * 100;                 -- 5 000 .. 30 100
        v_tea    := 28 + (n % 20);                                  -- 28 .. 47 %
        v_cuotas := (ARRAY[12, 18, 24, 36])[((n - 1) % 4) + 1];
        v_elapsed := GREATEST(3, v_cuotas / 3);                     -- meses transcurridos

        v_total := round(v_monto + v_monto * (v_tea / 100.0) * (v_cuotas / 12.0), 2);
        v_cuota := round(v_total / v_cuotas, 2);
        v_cap   := round(v_monto / v_cuotas, 2);
        v_int   := round(v_cuota - v_cap, 2);

        -- Desembolso: hace v_elapsed meses + un desfase de 5..29 dias.
        v_desemb := (CURRENT_DATE
                     - (v_elapsed || ' months')::interval
                     - ((5 + (n % 25)) || ' days')::interval)::date;

        IF v_bucket = 'vigente' THEN
            v_pagadas  := v_elapsed;          -- al dia
            v_estado   := 'vigente';
            v_calif    := 'normal';
        ELSIF v_bucket = 'vencida' THEN
            v_pagadas  := v_elapsed - 1;      -- debe la ultima cuota vencida
            v_estado   := 'vencido';
            v_calif    := 'cpp';
        ELSE  -- mora
            v_pagadas  := GREATEST(v_elapsed - 3, 1);  -- 3 cuotas vencidas
            v_estado   := 'vencido';
            v_calif    := CASE WHEN (n % 2) = 0 THEN 'deficiente' ELSE 'dudoso' END;
        END IF;

        -- dias de mora reales = dias desde el vencimiento de la 1ra cuota impaga
        IF v_bucket = 'vigente' THEN
            v_diasmora := 0;
        ELSE
            v_diasmora := CURRENT_DATE
                        - (v_desemb + ((v_pagadas + 1) || ' months')::interval)::date;
            IF v_diasmora < 0 THEN v_diasmora := 0; END IF;
        END IF;

        v_saldocap := round(GREATEST(v_monto - v_cap * v_pagadas, 0), 2);
        v_saldotot := round(v_cuota * (v_cuotas - v_pagadas), 2);

        -- ── cr_creditos ──────────────────────────────────────────────────────
        INSERT INTO cr_creditos (
            cod_cuenta_credito, cliente_id, producto, monto_desembolsado,
            saldo_capital, saldo_total, dias_mora, calificacion_interna, estado,
            fecha_desembolso, tea, cuotas_total, cuotas_pagadas
        ) VALUES (
            v_codcred, v_cli_id,
            (ARRAY['Capital de Trabajo','Credito Negocio','Microcredito','Credito Pyme'])[((n - 1) % 4) + 1],
            v_monto, v_saldocap, v_saldotot, v_diasmora, v_calif, v_estado,
            v_desemb, v_tea, v_cuotas, v_pagadas
        );

        -- ── cr_cronograma_pagos ──────────────────────────────────────────────
        FOR k IN 1..v_cuotas LOOP
            v_fven  := (v_desemb + (k || ' months')::interval)::date;
            v_saldo := round(GREATEST(v_monto - v_cap * k, 0), 2);

            IF k <= v_pagadas THEN
                v_estcuota := 'pagada';
                v_fpago    := v_fven - ((1 + (n % 5)) || ' days')::interval;
            ELSIF v_fven < CURRENT_DATE THEN
                v_estcuota := 'vencida';
                v_fpago    := NULL;
            ELSE
                v_estcuota := 'pendiente';
                v_fpago    := NULL;
            END IF;

            INSERT INTO cr_cronograma_pagos (
                cod_cuenta_credito, nro_cuota, fecha_vencimiento, monto_cuota,
                monto_capital, monto_interes, saldo, estado_cuota, fecha_pago
            ) VALUES (
                v_codcred, k, v_fven, v_cuota, v_cap, v_int, v_saldo, v_estcuota, v_fpago
            );
        END LOOP;

        -- ── cartera_diaria (gestion del dia) ─────────────────────────────────
        IF v_bucket = 'vigente' THEN
            v_tipogest  := (ARRAY['RENOVACION','AMPLIACION','NUEVA_SOLICITUD','SEGUIMIENTO'])[((n - 1) % 4) + 1];
            v_prioridad := (ARRAY['normal','media'])[((n - 1) % 2) + 1];
            v_score     := 10 + (n % 40);
        ELSIF v_bucket = 'vencida' THEN
            v_tipogest  := 'RECUPERACION_MORA';
            v_prioridad := 'media';
            v_score     := 50 + (n % 30);
        ELSE
            v_tipogest  := 'RECUPERACION_MORA';
            v_prioridad := 'alta';
            v_score     := 80 + (n % 20);
        END IF;

        INSERT INTO cartera_diaria (
            asesor_id, cliente_id, agencia_id, fecha_asignacion, tipo_gestion,
            prioridad, score_prioridad, monto_credito, estado_visita, orden_manual
        ) VALUES (
            v_ase_id, v_cli_id, v_age_id, CURRENT_DATE, v_tipogest,
            v_prioridad, v_score, v_monto, 'pendiente', v_pos
        );

        -- ── Alertas + acciones de cobranza (solo vencida / mora) ─────────────
        IF v_bucket <> 'vigente' THEN
            INSERT INTO alertas_cartera (asesor_id, cliente_id, tipo_alerta, mensaje, leida)
            VALUES (
                v_ase_id, v_cli_id,
                CASE
                    WHEN v_diasmora <= 3  THEN 'primer_dia_mora'
                    WHEN v_diasmora <= 60 THEN 'mora_30d'
                    ELSE 'mora_60d'
                END,
                'Credito ' || v_codcred || ' con ' || v_diasmora || ' dias de atraso. Saldo S/ ' || v_saldotot,
                FALSE
            );

            INSERT INTO acciones_cobranza (
                asesor_id, cliente_id, cod_cuenta_credito, tipo_gestion, resultado,
                monto_pagado, fecha_compromiso, monto_compromiso, observaciones
            ) VALUES (
                v_ase_id, v_cli_id, v_codcred,
                (ARRAY['visita','llamada','mensaje'])[((n - 1) % 3) + 1],
                (ARRAY['compromiso_pago','pago_parcial','sin_contacto','se_niega'])[((n - 1) % 4) + 1],
                CASE WHEN (n % 4) = 1 THEN round(v_cuota / 2, 2) ELSE NULL END,
                CASE WHEN (n % 4) = 0 THEN CURRENT_DATE + ((3 + (n % 7)) || ' days')::interval ELSE NULL END,
                CASE WHEN (n % 4) = 0 THEN v_cuota ELSE NULL END,
                'Gestion de recuperacion generada por simulacion.'
            );
        END IF;
        
        -- Mostrar progreso cada 100 clientes
        IF n % 100 = 0 THEN
            RAISE NOTICE '   Progreso: %/600 clientes procesados', n;
        END IF;
    END LOOP;

    -- Verificar resultados finales
    SELECT COUNT(*) INTO v_creditos_count FROM cr_creditos;
    SELECT COUNT(*) INTO v_cuotas_count FROM cr_cronograma_pagos;
    SELECT COUNT(*) INTO v_cartera_count FROM cartera_diaria;
    SELECT COUNT(*) INTO v_alertas_count FROM alertas_cartera;
    SELECT COUNT(*) INTO v_cobranzas_count FROM acciones_cobranza;
    
    RAISE NOTICE '✅ Creditos: %', v_creditos_count;
    RAISE NOTICE '✅ Cuotas: %', v_cuotas_count;
    RAISE NOTICE '✅ Cartera dia: %', v_cartera_count;
    RAISE NOTICE '✅ Alertas: %', v_alertas_count;
    RAISE NOTICE '✅ Cobranzas: %', v_cobranzas_count;
    
    -- Mostrar distribución por estado
    RAISE NOTICE '📊 Distribución por estado:';
    FOR v_dist_estado IN (
        SELECT 
            estado || ': ' || COUNT(*)::text AS distribucion
        FROM cr_creditos
        GROUP BY estado
        ORDER BY estado
    ) LOOP
        RAISE NOTICE '   %', v_dist_estado.distribucion;
    END LOOP;
    
    -- Mostrar distribución por agencia
    RAISE NOTICE '📊 Distribución por agencia:';
    FOR v_dist_agencia IN (
        SELECT 
            ag.nombre || ': ' || COUNT(*)::text AS distribucion
        FROM cr_creditos c
        JOIN clientes cl ON cl.id = c.cliente_id
        JOIN cartera_diaria cd ON cd.cliente_id = cl.id
        JOIN agencias ag ON ag.id = cd.agencia_id
        GROUP BY ag.nombre
        ORDER BY ag.nombre
    ) LOOP
        RAISE NOTICE '   %', v_dist_agencia.distribucion;
    END LOOP;
    
END $$;

-- ============================================================================
-- VERIFICACION: distribucion de cartera por agencia y estado
-- ----------------------------------------------------------------------------
-- SELECT ag.nombre AS agencia,
--        SUM((c.estado='vigente')::int)                          AS vigentes,
--        SUM((c.estado='vencido' AND c.dias_mora<=30)::int)      AS vencidos,
--        SUM((c.estado='vencido' AND c.dias_mora>30)::int)       AS en_mora,
--        COUNT(*)                                                AS total
-- FROM cr_creditos c
-- JOIN clientes      cl ON cl.id = c.cliente_id
-- JOIN cartera_diaria cd ON cd.cliente_id = cl.id
-- JOIN agencias      ag ON ag.id = cd.agencia_id
-- GROUP BY ag.nombre ORDER BY ag.nombre;
--   Cada agencia -> 120 vigentes / 50 vencidos / 30 en_mora / 200 total
-- ============================================================================
-- FIN cartera (VERSIÓN CORREGIDA Y COMPATIBLE)
-- ============================================================================