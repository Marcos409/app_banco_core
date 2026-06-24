-- ============================================================================
-- Migracion: Agregar columnas email y telefono a la tabla asesores
-- Necesario para compatibilidad con AsesorModel de APP FUERZA DE VENTAS
-- ============================================================================

ALTER TABLE asesores
  ADD COLUMN IF NOT EXISTS email    VARCHAR(100),
  ADD COLUMN IF NOT EXISTS telefono VARCHAR(15);
