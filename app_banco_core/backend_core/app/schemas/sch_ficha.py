from pydantic import BaseModel
from typing import Optional


class UbicacionIn(BaseModel):
    lat: float
    lng: float
    direccion: Optional[str] = None


class ClienteFicha(BaseModel):
    id: str
    nombre: str
    documento: str
    direccion: Optional[str] = None
    telefono: Optional[str] = None
    email: Optional[str] = None
    tipo_negocio: Optional[str] = None
    antiguedad_negocio: Optional[int] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    calificacion_sbs: str = "NORMAL"


class PosicionCliente(BaseModel):
    deuda_total: float
    cuentas_vigentes: int
    cuentas_mora: int
    dias_mayor_mora: int
    ultimo_pago: Optional[str] = None


class CreditoHistorial(BaseModel):
    id: str
    producto: Optional[str] = None
    monto: float
    plazo_meses: Optional[int] = None
    tea: float
    estado: Optional[str] = None
    porcentaje_puntual: float = 100
    fecha_apertura: Optional[str] = None
    fecha_cierre: Optional[str] = None


class OfertaPreaprobada(BaseModel):
    id: str
    cliente_id: str
    monto_maximo: float
    plazo_sugerido_meses: Optional[int] = None
    tea_referencial: float
    score_confianza: int
    vigente: bool = True
    fecha_vencimiento: Optional[str] = None


class PagoMensualOut(BaseModel):
    mes: int
    anio: int
    monto_pagado: float
    status: str


class IndicadoresComportamiento(BaseModel):
    pct_puntual: float
    dias_prom_mora: int
    monto_pagado: float


class FichaOut(BaseModel):
    cliente: ClienteFicha
    posicion: PosicionCliente
    historial: list[CreditoHistorial]
    oferta: Optional[OfertaPreaprobada] = None
    comportamiento: list[int] = []
    indicadores: Optional[IndicadoresComportamiento] = None
