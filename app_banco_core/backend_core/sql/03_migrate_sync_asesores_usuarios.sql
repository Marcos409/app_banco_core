-- ============================================================================
-- Migración 03 — Sincronización asesores ↔ usuarios
-- ----------------------------------------------------------------------------
-- Objetivos:
--   1. Cambiar agencia_id en asesores de UUID a VARCHAR(20).
--   2. Eliminar registros huérfanos de asesores.
--   3. Sincronizar datos existentes desde usuarios → asesores (todos los roles).
--   4. Crear trigger que mantenga ambas tablas sincronizadas automáticamente.
-- ============================================================================

BEGIN;

-- ============================================================================
-- PASO 0: Dropear TODOS los FKs que referencian asesores(id)
--          Recrearlos al final con ON DELETE SET NULL
-- ============================================================================
ALTER TABLE cartera_diaria
  DROP CONSTRAINT IF EXISTS cartera_diaria_asesor_id_fkey;

ALTER TABLE creditos_preaprobados
  DROP CONSTRAINT IF EXISTS creditos_preaprobados_asesor_id_fkey;

ALTER TABLE campanas_activas
  DROP CONSTRAINT IF EXISTS campanas_activas_asesor_id_fkey;

ALTER TABLE solicitudes_credito
  DROP CONSTRAINT IF EXISTS solicitudes_credito_asesor_id_fkey;

ALTER TABLE acciones_cobranza
  DROP CONSTRAINT IF EXISTS acciones_cobranza_asesor_id_fkey;

ALTER TABLE alertas_cartera
  DROP CONSTRAINT IF EXISTS alertas_cartera_asesor_id_fkey;

ALTER TABLE solicitudes_notas_internas
  DROP CONSTRAINT IF EXISTS solicitudes_notas_internas_asesor_id_fkey;

ALTER TABLE notificaciones
  DROP CONSTRAINT IF EXISTS notificaciones_asesor_id_fkey;


-- ============================================================================
-- PASO 1: Eliminar FK agencias, convertir UUIDs a cod_agencia, cambiar tipo
-- ============================================================================
ALTER TABLE asesores
  DROP CONSTRAINT IF EXISTS asesores_agencia_id_fkey;

ALTER TABLE asesores
  ALTER COLUMN agencia_id TYPE TEXT
  USING agencia_id::text;

UPDATE asesores a
  SET agencia_id = ag.cod_agencia
  FROM agencias ag
  WHERE a.agencia_id IS NOT NULL
    AND ag.id::text = a.agencia_id;

UPDATE asesores
  SET agencia_id = NULL
  WHERE agencia_id IS NOT NULL
    AND agencia_id ~ '^[0-9a-f]{8}-';

ALTER TABLE asesores
  ALTER COLUMN agencia_id TYPE VARCHAR(20);


-- ============================================================================
-- PASO 2: Eliminar asesores verdaderamente huérfanos
-- ============================================================================
DELETE FROM asesores a
WHERE a.codigo_empleado NOT IN (
    SELECT codigo_empleado FROM usuarios
);


-- ============================================================================
-- PASO 3: Sincronizar datos existentes: asesores ← usuarios
-- ============================================================================
INSERT INTO asesores (
    id, cod_asesor, codigo_empleado, nombres, apellidos,
    agencia_id, perfil, password_hash, email, telefono,
    token_fcm, intentos_fallidos, bloqueado_hasta, activo, created_at
)
SELECT
    u.id::uuid           AS id,
    u.codigo_empleado    AS cod_asesor,
    u.codigo_empleado,
    u.nombres,
    u.apellidos,
    u.agencia_id,
    u.rol                AS perfil,
    u.password_hash,
    u.email,
    u.telefono,
    u.token_fcm,
    COALESCE(u.intentos_fallidos, 0),
    u.bloqueado_hasta,
    u.activo,
    COALESCE(u.creado_en, NOW()) AS created_at
FROM usuarios u
ON CONFLICT (codigo_empleado) DO UPDATE SET
    id                = EXCLUDED.id,
    cod_asesor        = EXCLUDED.cod_asesor,
    nombres           = EXCLUDED.nombres,
    apellidos         = EXCLUDED.apellidos,
    agencia_id        = EXCLUDED.agencia_id,
    perfil            = EXCLUDED.perfil,
    password_hash     = EXCLUDED.password_hash,
    email             = EXCLUDED.email,
    telefono          = EXCLUDED.telefono,
    token_fcm         = EXCLUDED.token_fcm,
    intentos_fallidos = EXCLUDED.intentos_fallidos,
    bloqueado_hasta   = EXCLUDED.bloqueado_hasta,
    activo            = EXCLUDED.activo,
    created_at        = EXCLUDED.created_at;


-- ============================================================================
-- PASO 4: Función helper para validar formato UUID
-- ============================================================================
CREATE OR REPLACE FUNCTION is_valid_uuid(text) RETURNS BOOLEAN
LANGUAGE sql IMMUTABLE
AS $$
    SELECT $1 ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$';
$$;


-- ============================================================================
-- PASO 5: Trigger de sincronización automática (robustecido)
-- ----------------------------------------------------------------------------
-- Ahora valida el formato UUID antes de castear; si el id no es un UUID
-- válido, ignora el registro  (no lo replica a asesores) en lugar de fallar.
-- ============================================================================
CREATE OR REPLACE FUNCTION sync_asesor_from_usuario()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    -- Si el id no es un UUID válido, no podemos sincronizar → salir sin error
    IF NOT is_valid_uuid(NEW.id) THEN
        RETURN COALESCE(NEW, OLD);
    END IF;

    IF TG_OP = 'INSERT' THEN
        INSERT INTO asesores (
            id, cod_asesor, codigo_empleado, nombres, apellidos,
            agencia_id, perfil, password_hash, email, telefono,
            token_fcm, intentos_fallidos, bloqueado_hasta, activo, created_at
        ) VALUES (
            NEW.id::uuid,
            NEW.codigo_empleado,
            NEW.codigo_empleado,
            NEW.nombres,
            NEW.apellidos,
            NEW.agencia_id,
            NEW.rol,
            NEW.password_hash,
            NEW.email,
            NEW.telefono,
            NEW.token_fcm,
            COALESCE(NEW.intentos_fallidos, 0),
            NEW.bloqueado_hasta,
            NEW.activo,
            COALESCE(NEW.creado_en, NOW())
        )
        ON CONFLICT (id) DO UPDATE SET
            cod_asesor        = EXCLUDED.cod_asesor,
            codigo_empleado   = EXCLUDED.codigo_empleado,
            nombres           = EXCLUDED.nombres,
            apellidos         = EXCLUDED.apellidos,
            agencia_id        = EXCLUDED.agencia_id,
            perfil            = EXCLUDED.perfil,
            password_hash     = EXCLUDED.password_hash,
            email             = EXCLUDED.email,
            telefono          = EXCLUDED.telefono,
            token_fcm         = EXCLUDED.token_fcm,
            intentos_fallidos = EXCLUDED.intentos_fallidos,
            bloqueado_hasta   = EXCLUDED.bloqueado_hasta,
            activo            = EXCLUDED.activo;
        RETURN NEW;
    END IF;

    IF TG_OP = 'UPDATE' THEN
        UPDATE asesores SET
            cod_asesor        = NEW.codigo_empleado,
            codigo_empleado   = NEW.codigo_empleado,
            nombres           = NEW.nombres,
            apellidos         = NEW.apellidos,
            agencia_id        = NEW.agencia_id,
            perfil            = NEW.rol,
            password_hash     = NEW.password_hash,
            email             = NEW.email,
            telefono          = NEW.telefono,
            token_fcm         = NEW.token_fcm,
            intentos_fallidos = COALESCE(NEW.intentos_fallidos, 0),
            bloqueado_hasta   = NEW.bloqueado_hasta,
            activo            = NEW.activo
        WHERE id = NEW.id::uuid
           OR codigo_empleado = NEW.codigo_empleado;

        IF NOT FOUND THEN
            INSERT INTO asesores (
                id, cod_asesor, codigo_empleado, nombres, apellidos,
                agencia_id, perfil, password_hash, email, telefono,
                token_fcm, intentos_fallidos, bloqueado_hasta, activo, created_at
            ) VALUES (
                NEW.id::uuid, NEW.codigo_empleado, NEW.codigo_empleado,
                NEW.nombres, NEW.apellidos, NEW.agencia_id, NEW.rol,
                NEW.password_hash, NEW.email, NEW.telefono,
                NEW.token_fcm, COALESCE(NEW.intentos_fallidos, 0),
                NEW.bloqueado_hasta, NEW.activo, NOW()
            );
        END IF;

        RETURN NEW;
    END IF;

    IF TG_OP = 'DELETE' THEN
        DELETE FROM asesores
        WHERE codigo_empleado = OLD.codigo_empleado;
        RETURN OLD;
    END IF;

    RETURN COALESCE(NEW, OLD);
END;
$$;

DROP TRIGGER IF EXISTS trg_sync_asesor_on_usuario ON usuarios;

CREATE TRIGGER trg_sync_asesor_on_usuario
    AFTER INSERT OR UPDATE OR DELETE ON usuarios
    FOR EACH ROW
    EXECUTE FUNCTION sync_asesor_from_usuario();


-- ============================================================================
-- PASO 6: Eliminar NOT NULL, limpiar referencias huérfanas, recrear FKs
-- ============================================================================

-- Dropear NOT NULL temporalmente (luego FK con SET NULL lo reemplaza)
ALTER TABLE cartera_diaria ALTER COLUMN asesor_id DROP NOT NULL;
ALTER TABLE creditos_preaprobados ALTER COLUMN asesor_id DROP NOT NULL;
ALTER TABLE campanas_activas ALTER COLUMN asesor_id DROP NOT NULL;
ALTER TABLE solicitudes_credito ALTER COLUMN asesor_id DROP NOT NULL;
ALTER TABLE acciones_cobranza ALTER COLUMN asesor_id DROP NOT NULL;
ALTER TABLE alertas_cartera ALTER COLUMN asesor_id DROP NOT NULL;
ALTER TABLE solicitudes_notas_internas ALTER COLUMN asesor_id DROP NOT NULL;
ALTER TABLE notificaciones ALTER COLUMN asesor_id DROP NOT NULL;

-- Poner NULL las referencias a asesores que ya no existen
UPDATE cartera_diaria SET asesor_id = NULL WHERE asesor_id IS NOT NULL AND asesor_id NOT IN (SELECT id FROM asesores);
UPDATE creditos_preaprobados SET asesor_id = NULL WHERE asesor_id IS NOT NULL AND asesor_id NOT IN (SELECT id FROM asesores);
UPDATE campanas_activas SET asesor_id = NULL WHERE asesor_id IS NOT NULL AND asesor_id NOT IN (SELECT id FROM asesores);
UPDATE solicitudes_credito SET asesor_id = NULL WHERE asesor_id IS NOT NULL AND asesor_id NOT IN (SELECT id FROM asesores);
UPDATE acciones_cobranza SET asesor_id = NULL WHERE asesor_id IS NOT NULL AND asesor_id NOT IN (SELECT id FROM asesores);
UPDATE alertas_cartera SET asesor_id = NULL WHERE asesor_id IS NOT NULL AND asesor_id NOT IN (SELECT id FROM asesores);
UPDATE solicitudes_notas_internas SET asesor_id = NULL WHERE asesor_id IS NOT NULL AND asesor_id NOT IN (SELECT id FROM asesores);
UPDATE notificaciones SET asesor_id = NULL WHERE asesor_id IS NOT NULL AND asesor_id NOT IN (SELECT id FROM asesores);

ALTER TABLE cartera_diaria
  ADD CONSTRAINT cartera_diaria_asesor_id_fkey
  FOREIGN KEY (asesor_id) REFERENCES asesores(id)
  ON DELETE SET NULL;

ALTER TABLE creditos_preaprobados
  ADD CONSTRAINT creditos_preaprobados_asesor_id_fkey
  FOREIGN KEY (asesor_id) REFERENCES asesores(id)
  ON DELETE SET NULL;

ALTER TABLE campanas_activas
  ADD CONSTRAINT campanas_activas_asesor_id_fkey
  FOREIGN KEY (asesor_id) REFERENCES asesores(id)
  ON DELETE SET NULL;

ALTER TABLE solicitudes_credito
  ADD CONSTRAINT solicitudes_credito_asesor_id_fkey
  FOREIGN KEY (asesor_id) REFERENCES asesores(id)
  ON DELETE SET NULL;

ALTER TABLE acciones_cobranza
  ADD CONSTRAINT acciones_cobranza_asesor_id_fkey
  FOREIGN KEY (asesor_id) REFERENCES asesores(id)
  ON DELETE SET NULL;

ALTER TABLE alertas_cartera
  ADD CONSTRAINT alertas_cartera_asesor_id_fkey
  FOREIGN KEY (asesor_id) REFERENCES asesores(id)
  ON DELETE SET NULL;

ALTER TABLE solicitudes_notas_internas
  ADD CONSTRAINT solicitudes_notas_internas_asesor_id_fkey
  FOREIGN KEY (asesor_id) REFERENCES asesores(id)
  ON DELETE SET NULL;

ALTER TABLE notificaciones
  ADD CONSTRAINT notificaciones_asesor_id_fkey
  FOREIGN KEY (asesor_id) REFERENCES asesores(id)
  ON DELETE SET NULL;


-- ============================================================================
-- PASO 7: Limpiar asesores con id inválido (seguridad)
-- ============================================================================
DELETE FROM asesores
WHERE id IS NULL
   OR NOT id::text ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$';


COMMIT;
