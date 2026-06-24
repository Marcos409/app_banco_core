"""Schemas Pydantic del lado app de clientes."""
from datetime import date, datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, field_validator


ESTADOS_CIVILES = {"Soltero", "Casado", "Conviviente", "Divorciado", "Viudo"}


# ── Autenticación ──────────────────────────────────────────────
class LoginClienteIn(BaseModel):
    numero_documento: str   # DNI (= usuarios_cliente.username)
    password: str


class ClienteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    cod_cliente: str | None = None
    numero_documento: str
    nombres: str
    apellidos: str
    fecha_nacimiento: date | None = None
    estado_civil: str | None = None
    email: str | None = None
    telefono: str | None = None
    direccion: str | None = None


class TokenClienteOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    cliente: ClienteOut


# ── Productos ──────────────────────────────────────────────────
class CuentaAhorroOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    cod_cuenta_ahorro: str
    tipo_cuenta: str | None = None
    moneda: str | None = None
    saldo_capital: float | None = None
    saldo_interes: float | None = None
    tea: float | None = None
    estado: str | None = None


class CreditoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    cod_cuenta_credito: str
    producto: str | None = None
    monto_desembolsado: float | None = None
    saldo_capital: float | None = None
    saldo_total: float | None = None
    dias_mora: int = 0
    calificacion_interna: str | None = None
    estado: str | None = None
    fecha_desembolso: date | None = None
    tea: float | None = None
    cuotas_total: int | None = None
    cuotas_pagadas: int | None = None


class CuotaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    cod_cuenta_credito: str
    nro_cuota: int
    fecha_vencimiento: date
    monto_cuota: float | None = None
    monto_capital: float | None = None
    monto_interes: float | None = None
    saldo: float | None = None
    estado_cuota: str | None = None
    fecha_pago: date | None = None


class MovimientoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    cod_operacion: str
    cod_cuenta: str | None = None
    tipo: str | None = None      # DEB / CRE / TRF
    concepto: str | None = None
    canal: str | None = None
    monto: float
    moneda: str | None = None
    fecha_operacion: datetime


class TarjetaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    numero_enmascarado: str
    marca: str | None = None
    linea_credito: float | None = None
    saldo_utilizado: float | None = None
    fecha_corte: date | None = None
    fecha_pago: date | None = None
    estado: str | None = None


class NotificacionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    titulo: str
    cuerpo: str | None = None
    tipo: str | None = None
    leida: bool = False
    created_at: datetime


# ── Solicitudes de crédito desde app cliente ───────────────────
class SolicitudClienteIn(BaseModel):
    numero_documento: str
    nombres: str = ""
    apellidos: str = ""
    telefono: str | None = None
    email: str | None = None
    fecha_nacimiento: str | None = None
    estado_civil: str | None = None
    tipo_negocio: str | None = None
    nombre_negocio: str | None = None
    direccion_negocio: str | None = None
    antiguedad_anios: int = 0
    antiguedad_meses: int = 0
    ingresos_estimados: float | None = None
    gastos_mensuales: float | None = None
    patrimonio: float | None = None
    destino_credito: str | None = None
    actividad_economica: str | None = None
    monto_solicitado: float
    plazo_meses: int
    moneda: str = "PEN"
    tipo_cuota: str = "mensual"
    garantia: str = "sin_garantia"

class SolicitudClienteCreada(BaseModel):
    id: str
    numero_expediente: str
    estado: str

class SolicitudClienteResumen(BaseModel):
    id: str
    numero_expediente: str | None = None
    monto_solicitado: float = 0
    moneda: str = "PEN"
    estado: str = ""
    created_at: str | None = None

class SolicitudClienteDetalle(BaseModel):
    id: str
    numero_expediente: str | None = None
    cliente_nombre: str = ""
    monto_solicitado: float = 0
    monto_aprobado: float | None = None
    plazo_meses: int = 0
    moneda: str = "PEN"
    tipo_cuota: str = "mensual"
    garantia: str = "sin_garantia"
    destino_credito: str | None = None
    estado: str = ""
    motivo_rechazo: str | None = None
    condicion_adicional: str | None = None
    created_at: str | None = None
    updated_at: str | None = None

# ── Registro de nuevo cliente ──────────────────────────────────
class RegistroClienteIn(BaseModel):
    numero_documento: str  # DNI 8 dígitos
    nombres: str
    apellidos: str
    fecha_nacimiento: date
    estado_civil: str
    email: str
    telefono: str          # 9 dígitos
    direccion: str
    password: str
    acepto_terminos: bool = False

    @field_validator("fecha_nacimiento")
    @classmethod
    def validate_edad_minima(cls, v: date) -> date:
        hoy = date.today()
        edad = hoy.year - v.year - ((hoy.month, hoy.day) < (v.month, v.day))
        if edad < 18:
            raise ValueError("Debe ser mayor de 18 años")
        return v

    @field_validator("estado_civil")
    @classmethod
    def validate_estado_civil(cls, v: str) -> str:
        if v not in ESTADOS_CIVILES:
            raise ValueError(f"Estado civil inválido. Debe ser uno de: {', '.join(sorted(ESTADOS_CIVILES))}")
        return v

class RegistroClienteOut(BaseModel):
    status: str
    message: str


# ── Firma / aceptación de crédito aprobado ─────────────────────
class FirmarSolicitudIn(BaseModel):
    firma_base64: str | None = None

class SolicitudClienteFirmarOut(BaseModel):
    id: str
    estado: str
    numero_expediente: str | None = None
    mensaje: str = ""

# ── Operaciones iniciadas por el cliente ───────────────────────
class OperacionIn(BaseModel):
    cod_cuenta_origen: str
    cod_cuenta_destino: str | None = None
    tipo: str   # pago_cuota / transferencia / recarga
    monto: float
    moneda: str = "PEN"


class OperacionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    cod_cuenta_origen: str | None = None
    cod_cuenta_destino: str | None = None
    tipo: str | None = None
    monto: float
    moneda: str | None = None
    estado: str
    created_at: datetime
