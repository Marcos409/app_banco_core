from pydantic import BaseModel
from typing import Optional


class MoraItemOut(BaseModel):
    id: str
    cliente_id: str
    credito_id: str
    nombre_cliente: str
    documento_cliente: str
    telefono: Optional[str] = None
    direccion: Optional[str] = None
    dias_mora: int
    monto_vencido: float
    saldo_actual: float
    ultimo_contacto: Optional[str] = None
    cuotas_pagadas: int = 0
    total_cuotas: int = 0


class AccionCobranzaIn(BaseModel):
    cliente_id: str
    tipo_gestion: str
    resultado: str
    monto_pagado: Optional[float] = None
    fecha_compromiso: Optional[str] = None
    monto_compromiso: Optional[float] = None
    observaciones: str = ""
    lat: Optional[float] = None
    lng: Optional[float] = None
    credito_id: Optional[str] = None
    cod_cuenta_credito: Optional[str] = None
