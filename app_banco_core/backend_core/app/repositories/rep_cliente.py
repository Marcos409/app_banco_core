"""Repositorio del lado app de clientes — consultas sobre bd_core_mobile."""
import uuid
import re
from datetime import date
from sqlalchemy.orm import Session
from app.models.mdl_clientes import Cliente
from app.models.mdl_cliente_mobile import (
    UsuarioCliente, CrCuentaAhorro, CrCredito, CrCronogramaPago,
    CrMovimiento, Tarjeta, OperacionCliente, Notificacion,
)
from app.core.cfg_security import hash_password


REGEX_EMAIL = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
ESTADOS_CIVILES = {"Soltero", "Casado", "Conviviente", "Divorciado", "Viudo"}


def get_cliente_by_dni(db: Session, dni: str) -> Cliente | None:
    return db.query(Cliente).filter(Cliente.numero_documento == dni).first()


def get_cliente_by_email(db: Session, email: str) -> Cliente | None:
    return db.query(Cliente).filter(Cliente.email == email).first()


def registrar_cliente(db: Session, data: dict) -> dict:
    dni = data["numero_documento"].strip()
    nombres = data["nombres"].strip()
    apellidos = data["apellidos"].strip()
    fecha_nacimiento = data.get("fecha_nacimiento")
    estado_civil = data.get("estado_civil", "").strip()
    email = data["email"].strip().lower()
    telefono = data["telefono"].strip()
    direccion = data.get("direccion", "").strip()
    password = data["password"]

    # ── Validaciones ────────────────────────────────────────────
    if not dni.isdigit() or len(dni) != 8:
        return {"status": "error", "message": "DNI debe tener 8 dígitos numéricos"}
    if get_cliente_by_dni(db, dni):
        return {"status": "error", "message": "DNI ya registrado"}
    if not nombres or not apellidos:
        return {"status": "error", "message": "Nombres y apellidos son obligatorios"}

    if isinstance(fecha_nacimiento, str):
        try:
            fecha_nacimiento = date.fromisoformat(fecha_nacimiento)
        except (ValueError, TypeError):
            return {"status": "error", "message": "Fecha de nacimiento inválida. Use formato YYYY-MM-DD"}
    if not fecha_nacimiento:
        return {"status": "error", "message": "Fecha de nacimiento es obligatoria"}

    hoy = date.today()
    edad = hoy.year - fecha_nacimiento.year - ((hoy.month, hoy.day) < (fecha_nacimiento.month, fecha_nacimiento.day))
    if edad < 18:
        return {"status": "error", "message": "Debe ser mayor de 18 años para registrarse"}

    if estado_civil not in ESTADOS_CIVILES:
        return {"status": "error", "message": f"Estado civil inválido. Debe ser uno de: {', '.join(sorted(ESTADOS_CIVILES))}"}

    if not REGEX_EMAIL.match(email):
        return {"status": "error", "message": "Email inválido"}
    if get_cliente_by_email(db, email):
        return {"status": "error", "message": "Email ya registrado"}
    if not telefono.isdigit() or len(telefono) != 9:
        return {"status": "error", "message": "Teléfono debe tener 9 dígitos numéricos"}
    if not direccion:
        return {"status": "error", "message": "Dirección es obligatoria"}
    if len(password) < 6:
        return {"status": "error", "message": "Contraseña debe tener al menos 6 caracteres"}
    if not data.get("acepto_terminos"):
        return {"status": "error", "message": "Debe aceptar los términos y condiciones"}

    # ── Inserción ───────────────────────────────────────────────
    cliente = Cliente(
        numero_documento=dni,
        tipo_documento="DNI",
        nombres=nombres,
        apellidos=apellidos,
        fecha_nacimiento=fecha_nacimiento,
        estado_civil=estado_civil,
        email=email,
        telefono=telefono,
        direccion=direccion,
    )
    db.add(cliente)
    db.flush()

    usuario = UsuarioCliente(
        cliente_id=cliente.id,
        username=dni,
        password_hash=hash_password(password),
        activo=True,
    )
    db.add(usuario)
    db.commit()

    return {"status": "success", "message": "Registro exitoso. Ya puedes iniciar sesión."}


def get_usuario_by_username(db: Session, username: str) -> UsuarioCliente | None:
    return db.query(UsuarioCliente).filter(
        UsuarioCliente.username == username
    ).first()


def get_cliente(db: Session, cliente_id: str) -> Cliente | None:
    return db.query(Cliente).filter(Cliente.id == cliente_id).first()


def cuentas_ahorro(db: Session, cliente_id: str) -> list[CrCuentaAhorro]:
    return db.query(CrCuentaAhorro).filter(
        CrCuentaAhorro.cliente_id == cliente_id
    ).order_by(CrCuentaAhorro.cod_cuenta_ahorro.asc()).all()


def creditos(db: Session, cliente_id: str) -> list[CrCredito]:
    return db.query(CrCredito).filter(
        CrCredito.cliente_id == cliente_id
    ).order_by(CrCredito.fecha_desembolso.desc().nullslast()).all()


def cronograma(db: Session, cod_cuenta_credito: str) -> list[CrCronogramaPago]:
    return db.query(CrCronogramaPago).filter(
        CrCronogramaPago.cod_cuenta_credito == cod_cuenta_credito
    ).order_by(CrCronogramaPago.nro_cuota.asc()).all()


def movimientos(db: Session, cliente_id: str, limit: int = 20) -> list[CrMovimiento]:
    return db.query(CrMovimiento).filter(
        CrMovimiento.cliente_id == cliente_id
    ).order_by(CrMovimiento.fecha_operacion.desc()).limit(limit).all()


def tarjetas(db: Session, cliente_id: str) -> list[Tarjeta]:
    return db.query(Tarjeta).filter(
        Tarjeta.cliente_id == cliente_id
    ).order_by(Tarjeta.created_at.asc()).all()


def notificaciones(db: Session, cliente_id: str, limit: int = 30) -> list[Notificacion]:
    return db.query(Notificacion).filter(
        Notificacion.destinatario_tipo == "cliente",
        Notificacion.cliente_id == cliente_id,
    ).order_by(Notificacion.created_at.desc()).limit(limit).all()


def crear_operacion(db: Session, cliente_id: str, data: dict) -> OperacionCliente:
    op = OperacionCliente(
        cliente_id=cliente_id,
        cod_cuenta_origen=data.get("cod_cuenta_origen"),
        cod_cuenta_destino=data.get("cod_cuenta_destino"),
        tipo=data.get("tipo"),
        monto=data.get("monto"),
        moneda=data.get("moneda", "PEN"),
        estado="pendiente",
    )
    db.add(op)
    db.commit()
    db.refresh(op)
    return op
