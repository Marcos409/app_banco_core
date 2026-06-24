import logging
from datetime import datetime, timezone
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.repositories import rep_admin

logger = logging.getLogger(__name__)

ADMIN_ROLES = {"administrador", "admin"}


def listar_usuarios(db: Session, rol=None, activo=None, agencia_id=None) -> list[dict]:
    usuarios = rep_admin.listar_usuarios(db, rol=rol, activo=activo, agencia_id=agencia_id)
    return [
        {
            "id": u.id,
            "codigo_empleado": u.codigo_empleado,
            "nombres": u.nombres,
            "apellidos": u.apellidos,
            "email": u.email,
            "telefono": u.telefono,
            "rol": u.rol,
            "agencia_id": u.agencia_id,
            "activo": u.activo,
            "creado_por": u.creado_por,
            "creado_en": u.creado_en,
        }
        for u in usuarios
    ]


def eliminar_usuario(db: Session, usuario_id: str, asesor_id: str, asesor_perfil: str) -> dict:
    logger.info("eliminar_usuario llamado — usuario_id=%s asesor_id=%s perfil=%s", usuario_id, asesor_id, asesor_perfil)

    if asesor_perfil not in ADMIN_ROLES:
        logger.warning("eliminar_usuario denegado — perfil no admin: %s", asesor_perfil)
        return {"ok": False, "message": "Solo los administradores pueden eliminar usuarios"}

    if usuario_id == asesor_id:
        logger.warning("eliminar_usuario denegado — auto-eliminación usuario_id=%s", usuario_id)
        return {"ok": False, "message": "No puedes eliminarte a ti mismo"}

    usuario = rep_admin.get_by_id(db, usuario_id)
    if not usuario:
        logger.error("eliminar_usuario falló — usuario_id=%s no encontrado en BD", usuario_id)
        return {"ok": False, "message": "Usuario no encontrado"}

    logger.info("eliminar_usuario encontrado — usuario_id=%s codigo=%s nombre=%s %s rol=%s activo=%s",
                usuario_id, usuario.codigo_empleado, usuario.nombres, usuario.apellidos, usuario.rol, usuario.activo)

    if not usuario.activo:
        logger.warning("eliminar_usuario denegado — ya inactivo usuario_id=%s", usuario_id)
        return {"ok": False, "message": "El usuario ya se encuentra inactivo"}

    if usuario.rol in ADMIN_ROLES:
        total_admins = rep_admin.contar_administradores_activos(db)
        logger.info("eliminar_usuario — total administradores activos=%s", total_admins)
        if total_admins <= 1:
            logger.warning("eliminar_usuario denegado — último admin usuario_id=%s", usuario_id)
            return {"ok": False, "message": "No se puede eliminar al último administrador del sistema"}

    ahora = datetime.now(timezone.utc)
    usuario.activo = False
    usuario.actualizado_en = ahora
    db.flush()

    try:
        db.execute(
            text("UPDATE solicitudes_credito SET asesor_id = NULL, estado = 'pendiente' "
                 "WHERE asesor_id::text = :uid AND estado NOT IN ('aprobado', 'rechazado', 'desembolsado')"),
            {"uid": usuario_id},
        )
    except Exception as e:
        logger.error("Error en UPDATE solicitudes_credito: %s", e)
        db.rollback()
        return {"ok": False, "message": f"Error al actualizar solicitudes: {e}"}

    try:
        db.execute(
            text("INSERT INTO auditoria_usuarios (id, usuario_id, accion, detalle, realizado_por, creado_en) "
                 "VALUES (gen_random_uuid()::text, :uid, 'ELIMINAR', :detalle, :realizado_por, :ahora)"),
            {
                "uid": usuario_id,
                "detalle": f"Usuario eliminado (soft delete): {usuario.nombres} {usuario.apellidos} ({usuario.rol})",
                "realizado_por": asesor_id,
                "ahora": ahora,
            },
        )
    except Exception as e:
        logger.error("Error en INSERT auditoria_usuarios: %s", e)
        db.rollback()
        return {"ok": False, "message": f"Error al registrar auditoría: {e}"}

    try:
        db.commit()
    except Exception as e:
        logger.error("Error en commit: %s", e)
        db.rollback()
        return {"ok": False, "message": f"Error al guardar cambios: {e}"}

    logger.info("eliminar_usuario exitoso — usuario_id=%s desactivado", usuario_id)

    return {
        "ok": True,
        "message": f"Usuario {usuario.nombres} {usuario.apellidos} desactivado exitosamente",
    }
