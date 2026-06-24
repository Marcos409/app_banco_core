import uuid
from sqlalchemy import (
    Column, String, Boolean, Integer, Numeric, Date, DateTime, Text,
    ForeignKey, Index, CheckConstraint,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from app.core.cfg_database import Base


class CampanaActiva(Base):
    __tablename__ = "campanas_activas"

    id                = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asesor_id         = Column(UUID(as_uuid=True), ForeignKey("asesores.id"), nullable=False)
    cliente_id        = Column(UUID(as_uuid=True), ForeignKey("clientes.id"), nullable=False)
    tipo              = Column(String(30))
    monto_ofertado    = Column(Numeric(12, 2))
    fecha_vencimiento = Column(Date)
    activa            = Column(Boolean, nullable=False, default=True)
    created_at        = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ConsultaBuro(Base):
    __tablename__ = "consultas_buro"

    id                          = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asesor_id                   = Column(UUID(as_uuid=True), ForeignKey("asesores.id"), nullable=False)
    cliente_id                  = Column(UUID(as_uuid=True), ForeignKey("clientes.id"), nullable=False)
    solicitud_id                = Column(UUID(as_uuid=True), ForeignKey("solicitudes_credito.id"))
    dni_consultado              = Column(String(15), nullable=False)
    calificacion_sbs            = Column(String(20))
    entidades_con_deuda         = Column(Integer)
    deuda_total_pen             = Column(Numeric(12, 2))
    mayor_deuda                 = Column(Numeric(12, 2))
    dias_mayor_mora             = Column(Integer)
    en_lista_negra              = Column(Boolean, nullable=False, default=False)
    motivo_bloqueo              = Column(Text)
    resultado_json              = Column(JSONB)
    firma_consentimiento_base64 = Column(Text)
    created_at                  = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class AccionCobranza(Base):
    __tablename__ = "acciones_cobranza"

    id                = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asesor_id         = Column(UUID(as_uuid=True), ForeignKey("asesores.id"), nullable=False)
    cliente_id        = Column(UUID(as_uuid=True), ForeignKey("clientes.id"), nullable=False)
    cod_cuenta_credito = Column(String(30), ForeignKey("cr_creditos.cod_cuenta_credito"))
    tipo_gestion      = Column(String(20))
    resultado         = Column(String(30))
    monto_pagado      = Column(Numeric(12, 2))
    fecha_compromiso  = Column(Date)
    monto_compromiso  = Column(Numeric(12, 2))
    observaciones     = Column(Text)
    lat               = Column(Numeric(10, 7))
    lng               = Column(Numeric(10, 7))
    timestamp_gestion = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    pendiente_sync    = Column(Boolean, nullable=False, default=False)

    __table_args__ = (
        CheckConstraint(
            "tipo_gestion IN ('visita','llamada','mensaje')",
            name="acciones_cobranza_tipo_gestion_check",
        ),
        CheckConstraint(
            "resultado IN ('compromiso_pago','pago_parcial','sin_contacto','se_niega')",
            name="acciones_cobranza_resultado_check",
        ),
    )


class AlertaCartera(Base):
    __tablename__ = "alertas_cartera"

    id          = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asesor_id   = Column(UUID(as_uuid=True), ForeignKey("asesores.id"), nullable=False)
    cliente_id  = Column(UUID(as_uuid=True), ForeignKey("clientes.id"), nullable=False)
    tipo_alerta = Column(String(30))
    mensaje     = Column(Text)
    leida       = Column(Boolean, nullable=False, default=False)
    created_at  = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "tipo_alerta IN ('primer_dia_mora','mora_30d','mora_60d','pago_parcial','pago_total')",
            name="alertas_cartera_tipo_alerta_check",
        ),
        Index("idx_alertas_asesor_noleida", "asesor_id", postgresql_where="(leida = false)"),
    )
