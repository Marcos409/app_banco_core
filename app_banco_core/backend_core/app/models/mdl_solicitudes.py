import uuid
from sqlalchemy import (
    Column, String, Boolean, Integer, Numeric, Date, DateTime, Text,
    ForeignKey, Index, CheckConstraint, text,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from app.core.cfg_database import Base


class SolicitudCredito(Base):
    __tablename__ = "solicitudes_credito"

    id                       = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    numero_expediente        = Column(String(20), unique=True)
    cod_solicitud_core       = Column(String(20))
    asesor_id                = Column(UUID(as_uuid=True), ForeignKey("asesores.id"), nullable=True)
    cliente_id               = Column(UUID(as_uuid=True), ForeignKey("clientes.id"), nullable=False)
    agencia_id               = Column(UUID(as_uuid=True), ForeignKey("agencias.id"))
    canal                    = Column(String(15), nullable=False, default="asesor")
    tipo_negocio             = Column(String(30))
    nombre_negocio           = Column(String(100))
    actividad_economica      = Column(String(10))
    antiguedad_negocio_meses = Column(Integer)
    ingresos_estimados       = Column(Numeric(12, 2))
    gastos_mensuales         = Column(Numeric(12, 2))
    patrimonio_estimado      = Column(Numeric(12, 2))
    tiene_conyuge            = Column(Boolean, default=False)
    conyuge_json             = Column(JSONB)
    tiene_garante            = Column(Boolean, default=False)
    garante_json             = Column(JSONB)
    monto_solicitado         = Column(Numeric(12, 2), nullable=False)
    plazo_meses              = Column(Integer)
    moneda                   = Column(String(3), default="PEN")
    tipo_cuota               = Column(String(10), default="mensual")
    garantia                 = Column(String(20))
    destino_credito          = Column(Text)
    cuota_estimada           = Column(Numeric(10, 2))
    tea_referencial          = Column(Numeric(5, 2))
    estado                   = Column(String(30), nullable=False, default="borrador")
    monto_aprobado           = Column(Numeric(12, 2))
    motivo_rechazo           = Column(Text)
    condicion_adicional      = Column(Text)
    analista_asignado        = Column(String(100))
    firma_cliente_base64     = Column(Text)
    lat_captura              = Column(Numeric(10, 7))
    lng_captura              = Column(Numeric(10, 7))
    pendiente_sync           = Column(Boolean, nullable=False, default=False)
    created_at               = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at               = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint("canal IN ('asesor','cliente')", name="solicitudes_credito_canal_check"),
        CheckConstraint(
            "estado IN ('borrador','pendiente','en_proceso','enviado','recibido_comite','en_evaluacion',"
            "'aprobado','condicionado','rechazado','desembolsado')",
            name="solicitudes_credito_estado_check",
        ),
        Index("idx_solicitudes_asesor", "asesor_id", text("created_at DESC")),
        Index("idx_solicitudes_estado", "estado"),
        Index("idx_solicitudes_pendsync", "pendiente_sync", postgresql_where="(pendiente_sync = true)"),
    )


class SolicitudDocumento(Base):
    __tablename__ = "solicitudes_documentos"

    id             = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    solicitud_id   = Column(UUID(as_uuid=True), ForeignKey("solicitudes_credito.id", ondelete="CASCADE"), nullable=False)
    tipo_documento = Column(String(40), nullable=False)
    storage_url    = Column(Text)
    tamanio_kb     = Column(Integer)
    nitidez_score  = Column(Numeric(5, 2))
    created_at     = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class SolicitudNotaInterna(Base):
    __tablename__ = "solicitudes_notas_internas"

    id           = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    solicitud_id = Column(UUID(as_uuid=True), ForeignKey("solicitudes_credito.id", ondelete="CASCADE"), nullable=False)
    asesor_id    = Column(UUID(as_uuid=True), ForeignKey("asesores.id"), nullable=False)
    contenido    = Column(Text, nullable=False)
    created_at   = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint("char_length(contenido) <= 500", name="solicitudes_notas_internas_contenido_check"),
    )
