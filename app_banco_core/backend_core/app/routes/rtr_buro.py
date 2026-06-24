from datetime import datetime, timezone, timedelta
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session
from app.core.cfg_auth import get_current_asesor
from app.core.cfg_database import get_db
from app.repositories import rep_buro

router = APIRouter()


class ResultadoBuroOut(BaseModel):
    calificacion_sbs: str
    num_entidades_deuda: int
    deuda_total: float
    mayor_deuda: float
    dias_mayor_mora: int


class BuroConsultaIn(BaseModel):
    dni: str
    cliente_id: Optional[str] = None
    asesor_id: Optional[str] = None
    firma_consentimiento_base64: Optional[str] = ""


class BuroConsultaOut(BaseModel):
    resultado_buro: ResultadoBuroOut
    en_lista_negra: bool
    motivo_bloqueo: Optional[str] = None
    interpretacion: str


_PERFILES = {
    0: ("NORMAL", 1, 4500, 4500, 0, False),
    1: ("NORMAL", 2, 12000, 8000, 0, False),
    2: ("CPP", 2, 18000, 12000, 15, False),
    3: ("NORMAL", 0, 0, 0, 0, False),
    4: ("DUDOSO", 3, 25000, 15000, 95, False),
    5: ("DEFICIENTE", 2, 16000, 10000, 45, False),
    6: ("NORMAL", 1, 6000, 6000, 0, False),
    7: ("PERDIDA", 4, 40000, 22000, 210, True),
    8: ("CPP", 1, 9000, 9000, 20, False),
    9: ("NORMAL", 2, 14000, 9000, 0, False),
}


@router.post("/consulta", response_model=BuroConsultaOut)
def consulta_buro(
    data: BuroConsultaIn,
    asesor: dict = Depends(get_current_asesor),
    db: Session = Depends(get_db),
):
    ultimo = int(data.dni[-1]) if data.dni and data.dni[-1].isdigit() else 0
    sbs, entidades, deuda, mayor, mora, lista_negra = _PERFILES[ultimo]

    if lista_negra:
        interp = ("Cliente aparece en lista de inhabilitados. "
                  "No se puede iniciar solicitud.")
        motivo = "Registrado en lista de restriccion del sistema financiero."
    elif entidades == 0:
        interp = "Sin historial crediticio. Cliente nuevo en el sistema."
        motivo = None
    else:
        estado = "sin mora" if mora == 0 else f"con mora de {mora} dias"
        interp = (f"Cliente con historial en {entidades} entidad(es), deuda "
                  f"total de S/{deuda:,.0f}, {estado}. "
                  f"Calificacion SBS: {sbs}.")
        motivo = None

    if data.cliente_id and data.asesor_id:
        rep_buro.guardar_consulta(
            db, asesor_id=data.asesor_id, cliente_id=data.cliente_id,
            dni=data.dni, calificacion=sbs, entidades=entidades,
            deuda_total=deuda, mayor_deuda=mayor, dias_mora=mora,
            lista_negra=lista_negra, motivo=motivo,
            firma=data.firma_consentimiento_base64,
        )

    return BuroConsultaOut(
        resultado_buro=ResultadoBuroOut(
            calificacion_sbs=sbs,
            num_entidades_deuda=entidades,
            deuda_total=float(deuda),
            mayor_deuda=float(mayor),
            dias_mayor_mora=mora,
        ),
        en_lista_negra=lista_negra,
        motivo_bloqueo=motivo,
        interpretacion=interp,
    )


class BuroRecienteOut(BaseModel):
    id: str
    asesor_id: str
    cliente_id: str
    dni_consultado: str
    resultado_buro: ResultadoBuroOut
    en_lista_negra: bool
    motivo_bloqueo: Optional[str] = None
    firma_consentimiento_base64: str
    solicitud_id: Optional[str] = None
    es_reutilizada: bool
    created_at: datetime


@router.get("/reciente/{cliente_id}", response_model=BuroRecienteOut)
def consulta_reciente(
    cliente_id: str,
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_current_asesor),
):
    consulta = rep_buro.obtener_reciente(db, cliente_id)
    if not consulta:
        raise HTTPException(status_code=404, detail="No hay consultas recientes")
    return BuroRecienteOut(
        id=str(consulta.id),
        asesor_id=str(consulta.asesor_id),
        cliente_id=str(consulta.cliente_id),
        dni_consultado=consulta.dni_consultado,
        resultado_buro=ResultadoBuroOut(
            calificacion_sbs=consulta.calificacion_sbs or "NORMAL",
            num_entidades_deuda=consulta.entidades_con_deuda or 0,
            deuda_total=float(consulta.deuda_total_pen or 0),
            mayor_deuda=float(consulta.mayor_deuda or 0),
            dias_mayor_mora=consulta.dias_mayor_mora or 0,
        ),
        en_lista_negra=consulta.en_lista_negra,
        motivo_bloqueo=consulta.motivo_bloqueo,
        firma_consentimiento_base64=consulta.firma_consentimiento_base64 or "",
        solicitud_id=str(consulta.solicitud_id) if consulta.solicitud_id else None,
        es_reutilizada=False,
        created_at=consulta.created_at,
    )
