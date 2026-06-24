from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional
from app.core.cfg_database import get_db
from app.core.cfg_auth import get_current_asesor
from app.schemas.sch_cobranza import MoraItemOut, AccionCobranzaIn
from app.repositories import rep_cobranza

router = APIRouter()


@router.get("/mora", response_model=list[MoraItemOut])
def listar_mora(
    asesor_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_current_asesor),
):
    return rep_cobranza.listar_mora(db, asesor_id)


@router.post("/accion")
def registrar_accion(
    data: AccionCobranzaIn,
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_current_asesor),
):
    rep_cobranza.registrar_accion(db, asesor["asesor_id"], data.model_dump())
    return {"status": "ok"}
