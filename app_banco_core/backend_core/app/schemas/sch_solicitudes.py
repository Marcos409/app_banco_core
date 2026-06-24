from pydantic import BaseModel
from typing import Optional


class SolicitudIn(BaseModel):
    id: str | None = None
    # Solicitante
    numero_documento: str
    nombres: str = ""
    apellidos: str = ""
    telefono: Optional[str] = None
    email: Optional[str] = None
    fecha_nacimiento: Optional[str] = None
    estado_civil: Optional[str] = None
    grado_instruccion: Optional[str] = None
    # Negocio
    tipo_negocio: Optional[str] = None
    nombre_negocio: Optional[str] = None
    direccion_negocio: Optional[str] = None
    antiguedad_anios: int = 0
    antiguedad_meses: int = 0
    ingresos_estimados: Optional[float] = None
    gastos_mensuales: Optional[float] = None
    patrimonio: Optional[float] = None
    destino_credito: Optional[str] = None
    actividad_economica: Optional[str] = None
    # Credito
    monto_solicitado: float
    plazo_meses: int
    moneda: str = "PEN"
    tipo_cuota: str = "mensual"
    garantia: str = "sin_garantia"
    cuota_estimada: Optional[float] = None
    tea_referencial: Optional[float] = None
    firma_cliente_base64: Optional[str] = None


class SolicitudCreada(BaseModel):
    id: str
    numero_expediente: str
    estado: str


class SolicitudResumen(BaseModel):
    id: str
    numero_expediente: Optional[str] = None
    cliente_nombre: str = ""
    monto_solicitado: float = 0
    monto_aprobado: Optional[float] = None
    estado: str = ""
    created_at: Optional[str] = None
    asesor_id: Optional[str] = None
    asesor_nombre: Optional[str] = None


class AprobarIn(BaseModel):
    monto_aprobado: float
