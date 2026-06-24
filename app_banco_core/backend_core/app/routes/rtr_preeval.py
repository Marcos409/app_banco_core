from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional
from app.core.cfg_auth import get_current_asesor

router = APIRouter()


class PreEvalIn(BaseModel):
    documento: str = ""
    nombres: str = ""
    apellidos: str = ""
    fecha_nacimiento: Optional[str] = None
    tipo_negocio: str = ""
    antiguedad_anios: int = 0
    antiguedad_meses: int = 0
    ingresos_estimados: float = 0
    monto_solicitado: float = 0
    destino_credito: str = ""


class PreEvalOut(BaseModel):
    calificacion: str
    motivo: str
    puntaje_estimado: int = 0
    pendiente_sync: int = 0


@router.post("", response_model=PreEvalOut)
def pre_evaluar(data: PreEvalIn, asesor: dict = Depends(get_current_asesor)):
    ingresos_anuales = max(data.ingresos_estimados, 1) * 12
    ratio = data.monto_solicitado / ingresos_anuales if ingresos_anuales else 99

    if data.ingresos_estimados <= 0:
        return PreEvalOut(
            calificacion="REVISAR",
            motivo="Ingresos no declarados; requiere analisis adicional.",
            puntaje_estimado=50,
        )
    if ratio <= 0.6:
        return PreEvalOut(
            calificacion="APTO",
            motivo="Capacidad de pago suficiente para el monto solicitado.",
            puntaje_estimado=85,
        )
    if ratio <= 1.2:
        return PreEvalOut(
            calificacion="REVISAR",
            motivo="El monto solicitado es alto respecto a sus ingresos.",
            puntaje_estimado=60,
        )
    return PreEvalOut(
        calificacion="NO_PROCEDE",
        motivo="El monto supera ampliamente la capacidad de pago estimada.",
        puntaje_estimado=25,
    )
