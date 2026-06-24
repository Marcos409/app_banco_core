import uuid
from sqlalchemy import (
    Column, String, Boolean, Integer, Date, Numeric, DateTime, Text,
    ForeignKey, CheckConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.core.cfg_database import Base


class Cliente(Base):
    __tablename__ = "clientes"

    id                       = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    cod_cliente              = Column(String(20), unique=True)
    numero_documento         = Column(String(15), unique=True, nullable=False)
    tipo_documento           = Column(String(5), nullable=False, default="DNI")
    nombres                  = Column(String(100), nullable=False)
    apellidos                = Column(String(100), nullable=False)
    fecha_nacimiento         = Column(Date)
    estado_civil             = Column(String(15))
    telefono                 = Column(String(15))
    email                    = Column(String(100))
    direccion                = Column(Text)
    tipo_negocio             = Column(String(30))
    nombre_negocio           = Column(String(100))
    antiguedad_negocio_meses = Column(Integer)
    ingresos_estimados       = Column(Numeric(12, 2))
    lat                      = Column(Numeric(10, 7))
    lng                      = Column(Numeric(10, 7))
    calificacion_sbs         = Column(String(15))
    es_prospecto             = Column(Boolean, nullable=False, default=False)
    created_at               = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at               = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class CreditoPreaprobado(Base):
    __tablename__ = "creditos_preaprobados"

    id                   = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    cliente_id           = Column(UUID(as_uuid=True), ForeignKey("clientes.id"), nullable=False)
    asesor_id            = Column(UUID(as_uuid=True), ForeignKey("asesores.id"))
    monto_maximo         = Column(Numeric(12, 2), nullable=False)
    plazo_sugerido_meses = Column(Integer)
    tea_referencial      = Column(Numeric(5, 2))
    score_confianza      = Column(Integer)
    vigente              = Column(Boolean, nullable=False, default=True)
    fecha_calculo        = Column(Date)
    fecha_vencimiento    = Column(Date)
    created_at           = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "score_confianza BETWEEN 0 AND 100",
            name="creditos_preaprobados_score_confianza_check",
        ),
    )
