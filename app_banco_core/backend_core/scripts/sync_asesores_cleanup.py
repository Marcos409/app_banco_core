"""
sync_asesores_cleanup.py — Sincronización inicial y limpieza de asesores.

1. Elimina asesores verdaderamente huérfanos (cuyo codigo_empleado no existe
   en usuarios en absoluto).
2. Inserta o actualiza asesores desde usuarios (TODOS los roles, no solo
   operador/super_operador).
3. Asegura que usuarios.id == asesores.id (UUID string ↔ UUID).

Uso:
    python -m scripts.sync_asesores_cleanup

Ejecutar UNA SOLA VEZ después de aplicar 03_migrate_sync_asesores_usuarios.sql.
"""
import sys
import os
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from app.core.cfg_database import SessionLocal


def run():
    db = SessionLocal()
    try:
        print("=== Sincronización asesores ← usuarios ===\n")

        # ── 1. Eliminar huérfanos (no existen en usuarios en absoluto) ──
        result = db.execute(
            text("""
                DELETE FROM asesores a
                WHERE a.codigo_empleado NOT IN (
                    SELECT codigo_empleado FROM usuarios
                )
                RETURNING id, codigo_empleado
            """),
        )
        borrados = result.fetchall()
        print(f"  Asesores huérfanos eliminados: {len(borrados)}")
        for b in borrados:
            print(f"    - {b.codigo_empleado} (id={b.id})")

        # ── 2. Insertar/actualizar TODOS los usuarios en asesores ──
        result = db.execute(
            text("""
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
                    created_at        = EXCLUDED.created_at
                RETURNING id, codigo_empleado, perfil
            """),
        )
        sincronizados = result.fetchall()
        print(f"\n  Asesores sincronizados: {len(sincronizados)}")
        for s in sincronizados:
            print(f"    + {s.codigo_empleado} | perfil={s.perfil} | id={s.id}")

        # ── 3. Verificar consistencia de IDs ──
        result = db.execute(
            text("""
                SELECT COUNT(*) AS total
                FROM asesores a
                JOIN usuarios u ON u.codigo_empleado = a.codigo_empleado
                WHERE a.id::text = u.id
            """),
        )
        ok = result.scalar() or 0

        result = db.execute(
            text("""
                SELECT COUNT(*) AS total
                FROM asesores a
                JOIN usuarios u ON u.codigo_empleado = a.codigo_empleado
            """),
        )
        total = result.scalar() or 0

        print(f"\n  Coincidencia de IDs (asesores.id == usuarios.id): {ok}/{total}")
        if ok == total:
            print("  ✅ Todos los IDs coinciden.")
        else:
            print(f"  ⚠️  {total - ok} registros tienen IDs diferentes.")

        db.commit()
        print("\n=== Sincronización completada ===")

    finally:
        db.close()


if __name__ == "__main__":
    run()
