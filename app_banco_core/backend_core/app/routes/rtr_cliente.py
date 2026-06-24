"""
Rutas de la **app de clientes** (appbanco / Flutter clientes).

Login con DNI (usuarios_cliente) y consulta de productos del cliente
autenticado: cuentas de ahorro, créditos + cronograma, movimientos,
tarjetas y notificaciones. Todas (excepto login) requieren Bearer token.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.cfg_database import get_db
from app.core.cfg_auth import get_current_cliente
from sqlalchemy import text
from app.schemas.sch_cliente import (
    LoginClienteIn, TokenClienteOut, ClienteOut, CuentaAhorroOut, CreditoOut,
    CuotaOut, MovimientoOut, TarjetaOut, NotificacionOut, OperacionIn, OperacionOut,
    SolicitudClienteIn, SolicitudClienteCreada, SolicitudClienteResumen, SolicitudClienteDetalle,
    RegistroClienteIn, RegistroClienteOut,
    FirmarSolicitudIn, SolicitudClienteFirmarOut,
)
from app.controllers import ctl_auth_cliente
from app.repositories import rep_cliente, rep_solicitudes

router = APIRouter()


@router.post("/registrar", response_model=RegistroClienteOut)
def registrar(data: RegistroClienteIn, db: Session = Depends(get_db)):
    """Registro de nuevo cliente (DNI, datos personales, password)."""
    result = rep_cliente.registrar_cliente(db, data.model_dump())
    if result["status"] == "error":
        raise HTTPException(status_code=400, detail=result["message"])
    return result


@router.post("/login", response_model=TokenClienteOut)
def login(data: LoginClienteIn, db: Session = Depends(get_db)):
    """Login del cliente (numero_documento + password) -> JWT."""
    result = ctl_auth_cliente.login(db, data.numero_documento, data.password)
    if result and result.get("_bloqueado"):
        raise HTTPException(status_code=423, detail="Usuario bloqueado por intentos fallidos")
    if not result:
        raise HTTPException(status_code=401, detail="Credenciales invalidas")
    return result


@router.get("/perfil", response_model=ClienteOut)
def perfil(db: Session = Depends(get_db), cli: dict = Depends(get_current_cliente)):
    cliente = rep_cliente.get_cliente(db, cli["cliente_id"])
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return cliente


@router.get("/cuentas", response_model=list[CuentaAhorroOut])
def cuentas(db: Session = Depends(get_db), cli: dict = Depends(get_current_cliente)):
    return rep_cliente.cuentas_ahorro(db, cli["cliente_id"])


@router.get("/creditos", response_model=list[CreditoOut])
def creditos(db: Session = Depends(get_db), cli: dict = Depends(get_current_cliente)):
    return rep_cliente.creditos(db, cli["cliente_id"])


@router.get("/creditos/{cod_cuenta_credito}/cronograma", response_model=list[CuotaOut])
def cronograma(
    cod_cuenta_credito: str,
    db: Session = Depends(get_db),
    cli: dict = Depends(get_current_cliente),
):
    return rep_cliente.cronograma(db, cod_cuenta_credito)


@router.get("/movimientos", response_model=list[MovimientoOut])
def movimientos(
    limit: int = 20,
    db: Session = Depends(get_db),
    cli: dict = Depends(get_current_cliente),
):
    return rep_cliente.movimientos(db, cli["cliente_id"], limit)


@router.get("/tarjetas", response_model=list[TarjetaOut])
def tarjetas(db: Session = Depends(get_db), cli: dict = Depends(get_current_cliente)):
    return rep_cliente.tarjetas(db, cli["cliente_id"])


@router.get("/notificaciones", response_model=list[NotificacionOut])
def notificaciones(db: Session = Depends(get_db), cli: dict = Depends(get_current_cliente)):
    return rep_cliente.notificaciones(db, cli["cliente_id"])


@router.post("/operaciones", response_model=OperacionOut)
def crear_operacion(
    data: OperacionIn,
    db: Session = Depends(get_db),
    cli: dict = Depends(get_current_cliente),
):
    """Registra una operación iniciada por el cliente (transferencia / pago)."""
    return rep_cliente.crear_operacion(db, cli["cliente_id"], data.model_dump())


# ── Solicitudes de crédito desde app cliente ───────────────────

@router.post("/solicitudes", response_model=SolicitudClienteCreada)
def crear_solicitud(
    data: SolicitudClienteIn,
    db: Session = Depends(get_db),
    cli: dict = Depends(get_current_cliente),
):
    """Crear una solicitud de crédito desde la app cliente."""
    return rep_solicitudes.crear_desde_cliente(db, cli["cliente_id"], data.model_dump())


@router.get("/solicitudes", response_model=list[SolicitudClienteResumen])
def listar_solicitudes(
    db: Session = Depends(get_db),
    cli: dict = Depends(get_current_cliente),
):
    """Lista las solicitudes del cliente autenticado."""
    return rep_solicitudes.listar_por_cliente(db, cli["cliente_id"])


@router.get("/solicitudes/{solicitud_id}", response_model=SolicitudClienteDetalle)
def detalle_solicitud(
    solicitud_id: str,
    db: Session = Depends(get_db),
    cli: dict = Depends(get_current_cliente),
):
    """Detalle de una solicitud específica."""
    result = rep_solicitudes.obtener_por_id(db, solicitud_id)
    if not result:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada")
    return result


@router.put("/solicitudes/{solicitud_id}/firmar", response_model=SolicitudClienteFirmarOut)
def firmar_solicitud(
    solicitud_id: str,
    data: FirmarSolicitudIn,
    db: Session = Depends(get_db),
    cli: dict = Depends(get_current_cliente),
):
    """El cliente firma digitalmente la aceptacion del credito aprobado.
    Ejecuta el desembolso automaticamente: genera credito, cronograma de pagos,
    actualiza estado a 'desembolsado' y envia notificacion."""
    row = db.execute(
        text("SELECT id, cliente_id, estado, monto_aprobado, numero_expediente FROM solicitudes_credito WHERE id = :sid"),
        {"sid": solicitud_id},
    ).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada")

    from uuid import UUID
    cli_id = UUID(cli["cliente_id"]) if isinstance(cli["cliente_id"], str) else cli["cliente_id"]
    if UUID(str(row["cliente_id"])) != cli_id:
        raise HTTPException(status_code=403, detail="La solicitud no pertenece al cliente autenticado")

    if row["estado"] != "aprobado":
        raise HTTPException(status_code=400, detail=f"La solicitud debe estar 'aprobado' para firmar, estado actual: '{row['estado']}'")

    monto = float(row["monto_aprobado"] or 0)
    cuerpo = (
        f"¡Felicidades! Tu credito de S/{monto:.2f} ha sido aprobado "
        "y el dinero sera depositado en tu cuenta en los proximos minutos."
    )
    try:
        resultado = rep_solicitudes.desembolsar(
            db, solicitud_id,
            cuerpo_notificacion=cuerpo,
        )
        return {
            **resultado,
            "mensaje": "Credito desembolsado exitosamente. Revisa tu cronograma de pagos.",
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
