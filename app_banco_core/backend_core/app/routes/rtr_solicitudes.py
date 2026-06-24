from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session
from app.core.cfg_database import get_db
from app.core.cfg_auth import get_current_asesor, get_asesor_id_or_403
from app.schemas.sch_solicitudes import (
    SolicitudIn, SolicitudCreada, SolicitudResumen, AprobarIn,
)
from app.repositories import rep_solicitudes

router = APIRouter()


class NotaIn(BaseModel):
    contenido: str


class NotaOut(BaseModel):
    id: str
    solicitud_id: str
    asesor_id: str
    contenido: str
    created_at: str | None = None


class EstadoIn(BaseModel):
    estado: str
    motivo: str = ""


class AsignarIn(BaseModel):
    solicitud_id: str
    asesor_id: str


class PendienteOut(BaseModel):
    id: str
    numero_expediente: Optional[str] = None
    monto_solicitado: float = 0
    moneda: str = "PEN"
    estado: str = ""
    created_at: Optional[str] = None
    cliente_nombre: str = ""
    cliente_documento: Optional[str] = None


class AsignarAutomaticaOut(BaseModel):
    asignadas: int
    mensaje: str


@router.post("", response_model=SolicitudCreada)
def crear_solicitud(
    data: SolicitudIn,
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_asesor_id_or_403),
):
    """Registra una solicitud de credito (M5 / HU-17)."""
    return rep_solicitudes.crear(
        db, asesor["asesor_id"], asesor.get("agencia_id"), data.model_dump()
    )


@router.get("", response_model=list[SolicitudResumen])
def listar_solicitudes(
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_current_asesor),
):
    """Historial de solicitudes del mes (HU-20) y tablero de estado (M9)."""
    return rep_solicitudes.listar(db, asesor["asesor_id"])


@router.get("/pendientes", response_model=list[PendienteOut])
def listar_pendientes(
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_current_asesor),
):
    """Solicitudes sin asignar (pendientes de asignacion a un asesor)."""
    return rep_solicitudes.listar_pendientes(db)


@router.get("/asignadas", response_model=list[SolicitudResumen])
def listar_asignadas(
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_current_asesor),
):
    """Solicitudes asignadas al asesor autenticado (para oficial de credito)."""
    return rep_solicitudes.listar_asignadas(db, asesor["asesor_id"])


@router.post("/asignacion-automatica", response_model=AsignarAutomaticaOut)
def asignacion_automatica(
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_current_asesor),
):
    """Asigna automaticamente solicitudes pendientes a asesores disponibles (balanceo de carga)."""
    if asesor.get("perfil") not in ("admin", "administrador", "supervisor", "jefe", "super_operador"):
        raise HTTPException(status_code=403, detail="Solo administradores o supervisores pueden ejecutar asignacion automatica")
    return rep_solicitudes.asignar_automaticamente(db)


@router.post("/{solicitud_id}/notas")
def agregar_nota(
    solicitud_id: str,
    data: NotaIn,
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_current_asesor),
):
    """Agrega una nota interna a la solicitud (RF-72)."""
    return rep_solicitudes.agregar_nota(
        db, solicitud_id, asesor["asesor_id"], data.contenido
    )


@router.get("/{solicitud_id}/notas", response_model=list[NotaOut])
def listar_notas(
    solicitud_id: str,
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_current_asesor),
):
    """Notas internas de la solicitud (RF-72)."""
    return rep_solicitudes.listar_notas(db, solicitud_id)


@router.patch("/{solicitud_id}/estado")
def cambiar_estado(
    solicitud_id: str,
    data: EstadoIn,
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_current_asesor),
):
    """Transicion de estado. Flujo completo: pendiente -> en_proceso -> recibido_comite -> en_evaluacion -> aprobado/rechazado."""
    try:
        return rep_solicitudes.actualizar_estado(
            db, solicitud_id, data.estado, asesor["asesor_id"], data.motivo
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/comite", response_model=list[SolicitudResumen])
def listar_comite(
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_current_asesor),
):
    """Solicitudes para evaluacion del comite (recibido_comite y en_evaluacion)."""
    return rep_solicitudes.listar_comite(db)


@router.post("/asignar")
def asignar_solicitud(
    data: AsignarIn,
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_current_asesor),
):
    """Asigna una solicitud de cliente a un asesor (manual)."""
    if asesor.get("perfil") not in ("admin", "administrador", "supervisor", "jefe", "super_operador"):
        raise HTTPException(status_code=403, detail="Solo administradores o supervisores pueden asignar solicitudes")
    try:
        return rep_solicitudes.asignar_asesor(db, data.solicitud_id, data.asesor_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{solicitud_id}/enviar-comite")
def enviar_comite(
    solicitud_id: str,
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_asesor_id_or_403),
):
    """El oficial envia la solicitud al comite de evaluacion (en_proceso -> recibido_comite)."""
    try:
        return rep_solicitudes.actualizar_estado(
            db, solicitud_id, "recibido_comite", asesor["asesor_id"]
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/{solicitud_id}/aprobar")
def aprobar_solicitud(
    solicitud_id: str,
    data: AprobarIn,
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_current_asesor),
):
    """El comite aprueba la solicitud (en_evaluacion -> aprobado). Requiere perfil admin/supervisor."""
    if asesor.get("perfil") not in ("admin", "administrador", "supervisor", "jefe", "comite"):
        raise HTTPException(status_code=403, detail="Solo el comite puede aprobar solicitudes")
    try:
        return rep_solicitudes.actualizar_estado(
            db, solicitud_id, "aprobado", asesor["asesor_id"], monto_aprobado=data.monto_aprobado
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/{solicitud_id}/rechazar")
def rechazar_solicitud(
    solicitud_id: str,
    data: EstadoIn,
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_current_asesor),
):
    """El comite rechaza la solicitud. Requiere perfil admin/supervisor/comite."""
    if asesor.get("perfil") not in ("admin", "administrador", "supervisor", "jefe", "comite"):
        raise HTTPException(status_code=403, detail="Solo el comite puede rechazar solicitudes")
    if not data.motivo:
        raise HTTPException(status_code=400, detail="Se requiere motivo para rechazar")
    try:
        return rep_solicitudes.actualizar_estado(
            db, solicitud_id, "rechazado", asesor["asesor_id"], data.motivo
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/{solicitud_id}/desembolsar")
def desembolsar_solicitud(
    solicitud_id: str,
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_current_asesor),
):
    """Desembolsa un credito aprobado (aprobado -> desembolsado).
    Genera automaticamente el credito y el cronograma de pagos.
    Requiere perfil admin / supervisor."""
    if asesor.get("perfil") not in ("admin", "administrador", "supervisor", "jefe"):
        raise HTTPException(status_code=403, detail="Solo administradores/supervisores pueden desembolsar")
    try:
        return rep_solicitudes.desembolsar(db, solicitud_id, asesor["asesor_id"])
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
