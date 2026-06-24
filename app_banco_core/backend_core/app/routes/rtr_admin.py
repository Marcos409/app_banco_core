import logging
import traceback
from fastapi import APIRouter, Depends, HTTPException, Header, Query
from typing import Optional
from sqlalchemy.orm import Session
from app.core.cfg_database import get_db
from app.core.cfg_auth import get_current_asesor
from app.schemas.sch_admin import UsuarioOut, DeleteResponse
from app.controllers import ctl_admin
from app.repositories import rep_admin

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/usuarios")

ADMIN_ROLES = frozenset({"administrador", "admin"})


def _get_asesor(
    db: Session = Depends(get_db),
    bearer: dict = Depends(get_current_asesor),
    x_codigo: Optional[str] = Header(None, alias="X-Codigo-Empleado"),
) -> dict:
    """Autentica vía JWT (web) o X-Codigo-Empleado (móvil)."""
    if bearer and bearer.get("asesor_id"):
        return bearer
    if x_codigo:
        usuario = rep_admin.get_by_codigo(db, x_codigo)
        if not usuario or not usuario.activo:
            raise HTTPException(status_code=401, detail="Credenciales inválidas")
        return {"asesor_id": usuario.id, "perfil": usuario.rol, "codigo_empleado": usuario.codigo_empleado}
    raise HTTPException(status_code=401, detail="Autenticación requerida")


@router.get("", response_model=list[UsuarioOut])
def listar_usuarios(
    rol: Optional[str] = Query(None, description="Filtrar por rol"),
    activo: Optional[bool] = Query(None, description="Filtrar por estado activo/inactivo"),
    agencia_id: Optional[str] = Query(None, description="Filtrar por agencia"),
    db: Session = Depends(get_db),
    asesor: dict = Depends(_get_asesor),
):
    """Lista todos los usuarios con filtros opcionales. Solo administradores."""
    if asesor.get("perfil") not in ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Solo administradores")
    return ctl_admin.listar_usuarios(db, rol=rol, activo=activo, agencia_id=agencia_id)


@router.delete("/{usuario_id}", response_model=DeleteResponse)
def eliminar_usuario(
    usuario_id: str,
    db: Session = Depends(get_db),
    asesor: dict = Depends(_get_asesor),
):
    """Eliminación lógica (soft delete) de un usuario. Solo administradores."""
    try:
        result = ctl_admin.eliminar_usuario(
            db,
            usuario_id=usuario_id,
            asesor_id=asesor.get("asesor_id"),
            asesor_perfil=asesor.get("perfil"),
        )
        if not result["ok"]:
            raise HTTPException(status_code=400, detail=result["message"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error en eliminar_usuario: %s\n%s", e, traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))
