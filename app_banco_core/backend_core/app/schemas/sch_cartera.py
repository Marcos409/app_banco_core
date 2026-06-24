from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class CarteraItemOut(BaseModel):
    id: str
    asesor_id: str
    cliente_id: str
    agencia_id: Optional[str] = None
    fecha_asignacion: str
    tipo_gestion: str
    prioridad: str
    score_prioridad: int
    estado_visita: str = "pendiente"
    resultado_visita: Optional[str] = None
    observacion_visita: Optional[str] = None
    timestamp_visita: Optional[str] = None
    lat_visita: Optional[float] = None
    lng_visita: Optional[float] = None
    orden_manual: Optional[int] = None
    pendiente_sync: int = 0
    nombre_cliente: str
    documento_cliente: str
    direccion_cliente: str
    telefono_cliente: Optional[str] = None
    monto_credito: Optional[float] = None

class MarcarVisitaIn(BaseModel):
    estado_visita: str            # pendiente/visitado/no_encontrado/reagendado/negocio_cerrado
    resultado_visita: str = ""    # legible
    observacion_visita: str = ""
    timestamp_visita: Optional[str] = None
    lat_visita: Optional[float] = None
    lng_visita: Optional[float] = None
