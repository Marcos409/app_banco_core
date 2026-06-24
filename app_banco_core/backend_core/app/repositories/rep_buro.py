from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta
from app.models.mdl_gestion import ConsultaBuro


def guardar_consulta(
    db: Session, asesor_id: str, cliente_id: str, dni: str,
    calificacion: str, entidades: int, deuda_total: float,
    mayor_deuda: float, dias_mora: int, lista_negra: bool,
    motivo: str | None, firma: str | None,
):
    consulta = ConsultaBuro(
        asesor_id=asesor_id,
        cliente_id=cliente_id,
        dni_consultado=dni,
        calificacion_sbs=calificacion,
        entidades_con_deuda=entidades,
        deuda_total_pen=deuda_total,
        mayor_deuda=mayor_deuda,
        dias_mayor_mora=dias_mora,
        en_lista_negra=lista_negra,
        motivo_bloqueo=motivo,
        firma_consentimiento_base64=firma or "",
        created_at=datetime.now(timezone.utc),
    )
    db.add(consulta)
    db.commit()
    db.refresh(consulta)
    return consulta


def obtener_reciente(db: Session, cliente_id: str):
    hace_30 = datetime.now(timezone.utc) - timedelta(days=30)
    return (
        db.query(ConsultaBuro)
        .filter(
            ConsultaBuro.cliente_id == cliente_id,
            ConsultaBuro.created_at >= hace_30,
        )
        .order_by(ConsultaBuro.created_at.desc())
        .first()
    )
