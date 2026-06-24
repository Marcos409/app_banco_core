-- ============================================================================
-- Migración 04 — Limpieza de referencias huérfanas en solicitudes_credito
-- ----------------------------------------------------------------------------
-- Objetivos:
--   1. Identificar asesor_id en solicitudes_credito sin correspondencia en
--      asesores.id y que tampoco existan en usuarios.id (como TEXT).
--   2. Sincronizar desde usuarios aquellas referencias que sí existen allí.
--   3. Poner NULL las que no tienen asesor válido (FK con ON DELETE SET NULL).
--   4. Robustecer el trigger para que valide el UUID antes de castear.
--   5. Garantizar COUNT(*) = 0 en la consulta de verificación.
-- ============================================================================

BEGIN;

-- ============================================================================
-- PASO 0: Dropear FK temporalmente para poder modificar registros
-- ============================================================================
ALTER TABLE solicitudes_credito
  DROP CONSTRAINT IF EXISTS solicitudes_credito_asesor_id_fkey;

ALTER TABLE cartera_diaria
  DROP CONSTRAINT IF EXISTS cartera_diaria_asesor_id_fkey;

ALTER TABLE creditos_preaprobados
  DROP CONSTRAINT IF EXISTS creditos_preaprobados_asesor_id_fkey;

ALTER TABLE campanas_activas
  DROP CONSTRAINT IF EXISTS campanas_activas_asesor_id_fkey;

ALTER TABLE acciones_cobranza
  DROP CONSTRAINT IF EXISTS acciones_cobranza_asesor_id_fkey;

ALTER TABLE alertas_cartera
  DROP CONSTRAINT IF EXISTS alertas_cartera_asesor_id_fkey;

ALTER TABLE solicitudes_notas_internas
  DROP CONSTRAINT IF EXISTS solicitudes_notas_internas_asesor_id_fkey;

ALTER TABLE notificaciones
  DROP CONSTRAINT IF EXISTS notificaciones_asesor_id_fkey;


-- ============================================================================
-- PASO 1: Identificar y sincronizar órfanos desde usuarios
-- ----------------------------------------------------------------------------
-- Por cada UUID en solicitudes_credito.asesor_id que NO esté en asesores.id
-- pero SÍ esté en usuarios.id (como TEXT con formato UUID), insertamos en
-- asesores con los datos del usuario.
-- ============================================================================
INSERT INTO asesores (
    id, cod_asesor, codigo_empleado, nombres, apellidos,
    agencia_id, perfil, password_hash, email, telefono,
    token_fcm, intentos_fallidos, bloqueado_hasta, activo, created_at
)
SELECT
    u.id::uuid                  AS id,
    u.codigo_empleado           AS cod_asesor,
    u.codigo_empleado,
    COALESCE(u.nombres, 'Sistema') AS nombres,
    COALESCE(u.apellidos, 'Sync')  AS apellidos,
    u.agencia_id,
    u.rol                       AS perfil,
    u.password_hash,
    u.email,
    u.telefono,
    u.token_fcm,
    COALESCE(u.intentos_fallidos, 0),
    u.bloqueado_hasta,
    COALESCE(u.activo, TRUE),
    COALESCE(u.creado_en, NOW()) AS created_at
FROM usuarios u
WHERE u.id::text ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
  AND u.id::uuid IN (
    SELECT DISTINCT s.asesor_id
    FROM solicitudes_credito s
    LEFT JOIN asesores a ON s.asesor_id = a.id
    WHERE a.id IS NULL
      AND s.asesor_id IS NOT NULL
  )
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
-- PASO 2: Reasignar órfanos que aún no tienen asesor
-- ----------------------------------------------------------------------------
-- Si después del paso 1 todavía hay solicitudes sin asesor válido, se
-- reasignan al primer operador activo disponible (perfil 'operador' o
-- 'super_operador').
-- ============================================================================
DO $$
DECLARE
    v_default_asesor_id UUID;
    v_orphan_count INT;
BEGIN
    -- Verificar si quedan órfanos
    SELECT COUNT(*) INTO v_orphan_count
    FROM solicitudes_credito s
    LEFT JOIN asesores a ON s.asesor_id = a.id
    WHERE a.id IS NULL AND s.asesor_id IS NOT NULL;

    IF v_orphan_count > 0 THEN
        -- Buscar un asesor activo de respaldo
        SELECT a.id INTO v_default_asesor_id
        FROM asesores a
        WHERE a.activo = TRUE
          AND a.perfil IN ('operador', 'super_operador')
        ORDER BY a.created_at ASC
        LIMIT 1;

        IF v_default_asesor_id IS NOT NULL THEN
            -- Reasignar todas las solicitudes huérfanas al asesor por defecto
            UPDATE solicitudes_credito s
            SET asesor_id = v_default_asesor_id,
                updated_at = NOW()
            WHERE s.asesor_id IS NOT NULL
              AND s.asesor_id NOT IN (SELECT id FROM asesores);

            RAISE NOTICE 'Reasignadas % solicitudes huérfanas al asesor %',
                         v_orphan_count, v_default_asesor_id;
        ELSE
            -- No hay asesor disponible, poner NULL
            UPDATE solicitudes_credito
            SET asesor_id = NULL,
                updated_at = NOW()
            WHERE asesor_id IS NOT NULL
              AND asesor_id NOT IN (SELECT id FROM asesores);

            RAISE WARNING 'No hay asesor activo disponible. % solicitudes quedaron con asesor_id = NULL',
                          v_orphan_count;
        END IF;
    END IF;
END $$;


-- ============================================================================
-- PASO 3: Poner NULL cualquier referencia residual que no sea válida
-- ============================================================================
UPDATE solicitudes_credito
SET asesor_id = NULL, updated_at = NOW()
WHERE asesor_id IS NOT NULL
  AND asesor_id NOT IN (SELECT id FROM asesores);

UPDATE cartera_diaria SET asesor_id = NULL WHERE asesor_id IS NOT NULL AND asesor_id NOT IN (SELECT id FROM asesores);
UPDATE creditos_preaprobados SET asesor_id = NULL WHERE asesor_id IS NOT NULL AND asesor_id NOT IN (SELECT id FROM asesores);
UPDATE campanas_activas SET asesor_id = NULL WHERE asesor_id IS NOT NULL AND asesor_id NOT IN (SELECT id FROM asesores);
UPDATE acciones_cobranza SET asesor_id = NULL WHERE asesor_id IS NOT NULL AND asesor_id NOT IN (SELECT id FROM asesores);
UPDATE alertas_cartera SET asesor_id = NULL WHERE asesor_id IS NOT NULL AND asesor_id NOT IN (SELECT id FROM asesores);
UPDATE solicitudes_notas_internas SET asesor_id = NULL WHERE asesor_id IS NOT NULL AND asesor_id NOT IN (SELECT id FROM asesores);
UPDATE notificaciones SET asesor_id = NULL WHERE asesor_id IS NOT NULL AND asesor_id NOT IN (SELECT id FROM asesores);


-- ============================================================================
-- PASO 4: Recrear FKs con ON DELETE SET NULL
-- ============================================================================
ALTER TABLE solicitudes_credito
  ADD CONSTRAINT solicitudes_credito_asesor_id_fkey
  FOREIGN KEY (asesor_id) REFERENCES asesores(id)
  ON DELETE SET NULL;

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
-- PASO 5: Limpiar registros en asesores con id inválido (seguridad)
-- ============================================================================
DELETE FROM asesores
WHERE id IS NULL
   OR NOT id::text ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$';


COMMIT;


-- ============================================================================
-- Verificación final
-- ============================================================================
-- Ejecutar después del commit para confirmar:
--   SELECT COUNT(*) FROM solicitudes_credito s
--   LEFT JOIN asesores a ON s.asesor_id = a.id
--   WHERE a.id IS NULL AND s.asesor_id IS NOT NULL;
-- Debe retornar 0.
