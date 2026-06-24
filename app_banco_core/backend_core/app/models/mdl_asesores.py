import uuid
from sqlalchemy import Column, String, Boolean, Integer, Numeric, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.core.cfg_database import Base


class Agencia(Base):
    __tablename__ = "agencias"

    id          = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    cod_agencia = Column(String(20), unique=True, nullable=False)
    nombre      = Column(String(100), nullable=False)
    region      = Column(String(50))
    lat         = Column(Numeric(10, 7))
    lng         = Column(Numeric(10, 7))
    activa      = Column(Boolean, nullable=False, default=True)
    created_at  = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Asesor(Base):
    __tablename__ = "asesores"

    id                = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    cod_asesor        = Column(String(20), unique=True)
    codigo_empleado   = Column(String(10), unique=True, nullable=False)
    nombres           = Column(String(100), nullable=False)
    apellidos         = Column(String(100), nullable=False)
    agencia_id        = Column(String(20))
    perfil            = Column(String(20), nullable=False, default="operador")
    password_hash     = Column(Text, nullable=False)
    email             = Column(String(100))
    telefono          = Column(String(15))
    token_fcm         = Column(Text)
    intentos_fallidos = Column(Integer, nullable=False, default=0)
    bloqueado_hasta   = Column(DateTime(timezone=True))
    activo            = Column(Boolean, nullable=False, default=True)
    created_at        = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
