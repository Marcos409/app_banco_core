from sqlalchemy import Column, String, Boolean, Integer, DateTime, Text
from sqlalchemy.sql import func
from app.core.cfg_database import Base


class Usuario(Base):
    __tablename__ = "usuarios"

    id                = Column(String, primary_key=True)
    codigo_empleado   = Column(String, unique=True, nullable=False)
    nombres           = Column(String, nullable=False)
    apellidos         = Column(String, nullable=False)
    email             = Column(String)
    telefono          = Column(String)
    password_hash     = Column(Text, nullable=False)
    rol               = Column(String, nullable=False, default="operador")
    agencia_id        = Column(String)
    activo            = Column(Boolean, default=True)
    creado_por        = Column(String)
    creado_en         = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    actualizado_en    = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    token_fcm         = Column(Text)
    intentos_fallidos = Column(Integer, nullable=False, default=0)
    bloqueado_hasta   = Column(DateTime(timezone=True))
