import uuid
from sqlalchemy import (
    Column, String, Boolean, Integer, DateTime, Text,
    Index, CheckConstraint,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from app.core.cfg_database import Base


class SyncLog(Base):
    __tablename__ = "sync_log"

    id           = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    direccion    = Column(String(15), nullable=False)
    entidad      = Column(String(40), nullable=False)
    referencia   = Column(String(60))
    resultado    = Column(String(15), nullable=False)
    detalle      = Column(Text)
    created_at   = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "direccion IN ('mobile_a_core','core_a_mobile')",
            name="sync_log_direccion_check",
        ),
        CheckConstraint(
            "resultado IN ('ok','error')",
            name="sync_log_resultado_check",
        ),
    )


class SyncOutbox(Base):
    __tablename__ = "sync_outbox"

    id           = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    entidad      = Column(String(40), nullable=False)
    entidad_id   = Column(UUID(as_uuid=True), nullable=False)
    operacion    = Column(String(10), nullable=False)
    payload      = Column(JSONB, nullable=False)
    estado       = Column(String(15), nullable=False, default="pendiente")
    intentos     = Column(Integer, nullable=False, default=0)
    core_ref     = Column(String(40))
    ultimo_error = Column(Text)
    created_at   = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    procesado_at = Column(DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint(
            "operacion IN ('create','update','delete')",
            name="sync_outbox_operacion_check",
        ),
        CheckConstraint(
            "estado IN ('pendiente','procesando','aplicado','error')",
            name="sync_outbox_estado_check",
        ),
        Index("idx_outbox_pendiente", "estado", postgresql_where="(estado = 'pendiente'::text)"),
    )
