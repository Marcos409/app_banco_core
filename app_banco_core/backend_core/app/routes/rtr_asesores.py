from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from sqlalchemy.orm import Session
from app.core.cfg_database import get_db
from app.core.cfg_auth import get_current_asesor
from app.repositories import rep_asesores

router = APIRouter()


@router.get("")
def listar_asesores(
    perfil: Optional[str] = Query(None, description="Filtrar por perfil (ej: operador, super_operador)"),
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_current_asesor),
):
    """Lista asesores activos. Opcionalmente filtra por perfil."""
    perfiles = [perfil] if perfil else None
    return rep_asesores.listar_activos(db, perfiles)


@router.get("/{asesor_id}")
def detalle_asesor(
    asesor_id: str,
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_current_asesor),
):
    """Obtiene detalle de un asesor incluyendo su agencia."""
    result = rep_asesores.obtener_con_agencia(db, asesor_id)
    if not result:
        raise HTTPException(status_code=404, detail="Asesor no encontrado")
    return result
