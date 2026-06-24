from datetime import datetime, timezone, date
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models.mdl_cartera import CarteraDiaria
from app.models.mdl_clientes import Cliente
from app.models.mdl_gestion import CampanaActiva
from app.models.mdl_asesores import Agencia

def listar_por_asesor(db: Session, asesor_id: str, fecha: date) -> list[dict]:
    """Cartera del asesor para una fecha, ordenada por score (RF-09)."""
    filas = (
        db.query(CarteraDiaria, Cliente)
        .join(Cliente, Cliente.id == CarteraDiaria.cliente_id)
        .filter(
            CarteraDiaria.asesor_id == asesor_id,
            CarteraDiaria.fecha_asignacion == fecha,
        )
        .order_by(desc(CarteraDiaria.score_prioridad))
        .all()
    )
    resultados = []
    for c, cli in filas:
        # Campana activa para este cliente
        campana = db.query(CampanaActiva).filter(
            CampanaActiva.cliente_id == cli.id,
            CampanaActiva.asesor_id == asesor_id,
            CampanaActiva.activa == True,
        ).first()
        resultados.append({
            "id": str(c.id),
            "asesor_id": str(c.asesor_id),
            "cliente_id": str(c.cliente_id),
            "agencia_id": str(c.agencia_id) if c.agencia_id else None,
            "fecha_asignacion": c.fecha_asignacion.isoformat() if c.fecha_asignacion else None,
            "tipo_gestion": c.tipo_gestion,
            "prioridad": c.prioridad,
            "score_prioridad": c.score_prioridad or 0,
            "estado_visita": c.estado_visita,
            "resultado_visita": c.resultado_visita,
            "observacion_visita": c.observacion_visita,
            "timestamp_visita": c.timestamp_visita.isoformat() if c.timestamp_visita else None,
            "lat_visita": float(c.lat_visita) if c.lat_visita is not None else None,
            "lng_visita": float(c.lng_visita) if c.lng_visita is not None else None,
            "orden_manual": c.orden_manual,
            "pendiente_sync": 0,
            "nombre_cliente": f"{cli.nombres} {cli.apellidos}",
            "documento_cliente": cli.numero_documento,
            "direccion_cliente": cli.direccion or "",
            "telefono_cliente": cli.telefono,
            "monto_credito": float(c.monto_credito or 0) if c.monto_credito else None,
        })
    return resultados

def marcar_visita(db: Session, asesor_id: str, cartera_id: str, data: dict) -> bool:
    fila = (
        db.query(CarteraDiaria)
        .filter(CarteraDiaria.id == cartera_id, CarteraDiaria.asesor_id == asesor_id)
        .first()
    )
    if not fila:
        return False
    fila.estado_visita = data.get("estado_visita", "visitado")
    fila.resultado_visita = data.get("resultado_visita", data.get("estado_visita"))
    fila.observacion_visita = data.get("observacion_visita", "")
    ts = data.get("timestamp_visita")
    fila.timestamp_visita = datetime.fromisoformat(ts) if ts else datetime.now(timezone.utc)
    fila.lat_visita = data.get("lat_visita")
    fila.lng_visita = data.get("lng_visita")
    db.commit()
    return True
