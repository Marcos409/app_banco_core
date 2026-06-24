import uuid
from sqlalchemy import (
    Column, String, Integer, Numeric, Date, DateTime, Text,
    ForeignKey, UniqueConstraint, Index, text,
)
from sqlalchemy.dialects.postgresql import UUID
from app.core.cfg_database import Base


class CarteraDiaria(Base):
    __tablename__ = "cartera_diaria"

    id                 = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asesor_id          = Column(UUID(as_uuid=True), ForeignKey("asesores.id"), nullable=False)
    cliente_id         = Column(UUID(as_uuid=True), ForeignKey("clientes.id"), nullable=False)
    agencia_id         = Column(UUID(as_uuid=True), ForeignKey("agencias.id"))
    fecha_asignacion   = Column(Date, nullable=False)
    tipo_gestion       = Column(String(30), nullable=False)
    prioridad          = Column(String(10), default="normal")
    score_prioridad    = Column(Integer, default=0)
    monto_credito      = Column(Numeric(12, 2))
    estado_visita      = Column(String(20), default="pendiente")
    resultado_visita   = Column(String(30))
    observacion_visita = Column(Text)
    timestamp_visita   = Column(DateTime(timezone=True))
    lat_visita         = Column(Numeric(10, 7))
    lng_visita         = Column(Numeric(10, 7))
    orden_manual       = Column(Integer)

    __table_args__ = (
        UniqueConstraint("asesor_id", "cliente_id", "fecha_asignacion", name="cartera_diaria_asesor_id_cliente_id_fecha_asignacion_key"),
        Index("idx_cartera_asesor_fecha", "asesor_id", "fecha_asignacion"),
        Index("idx_cartera_score", text("score_prioridad DESC")),
    )
