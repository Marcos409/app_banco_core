from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.core.cfg_security import verify_password, create_access_token, decode_token
from app.repositories import rep_asesores

MAX_INTENTOS = 5
BLOQUEO_MIN = 30

def _asesor_dict(asesor, token: str | None = None) -> dict:
    return {
        "id": str(asesor.id),
        "user_id": str(asesor.id),
        "codigo_empleado": asesor.codigo_empleado,
        "nombres": asesor.nombres,
        "apellidos": asesor.apellidos,
        "perfil": asesor.rol,
        "agencia_id": str(asesor.agencia_id) if asesor.agencia_id else None,
        "token_fcm": asesor.token_fcm,
        "activo": asesor.activo,
        "token": token,
        "email": asesor.email,
        "telefono": asesor.telefono,
    }

def login(db: Session, codigo_empleado: str, password: str) -> dict | None:
    asesor = rep_asesores.get_by_codigo(db, codigo_empleado)
    if not asesor or not asesor.activo:
        return None

    ahora = datetime.now(timezone.utc)
    if asesor.bloqueado_hasta and asesor.bloqueado_hasta > ahora:
        return {"_bloqueado": True, "hasta": asesor.bloqueado_hasta.isoformat()}

    if not verify_password(password, asesor.password_hash):
        asesor.intentos_fallidos = (asesor.intentos_fallidos or 0) + 1
        if asesor.intentos_fallidos >= MAX_INTENTOS:
            asesor.bloqueado_hasta = ahora + timedelta(minutes=BLOQUEO_MIN)
        db.commit()
        return None

    asesor.intentos_fallidos = 0
    asesor.bloqueado_hasta = None
    db.commit()

    token = create_access_token({
        "sub": asesor.codigo_empleado,
        "asesor_id": str(asesor.id),
        "perfil": asesor.rol,
        "nombre": f"{asesor.nombres} {asesor.apellidos}",
    })
    return {
        "access_token": token,
        "token_type": "bearer",
        "asesor": _asesor_dict(asesor, token),
    }

def get_me(db: Session, asesor_id: str) -> dict | None:
    asesor = rep_asesores.get_by_id_uuid(db, asesor_id)
    if not asesor:
        return None
    return _asesor_dict(asesor)

def refresh_token(db: Session, asesor_id: str) -> dict | None:
    asesor = rep_asesores.get_by_id_uuid(db, asesor_id)
    if not asesor or not asesor.activo:
        return None
    token = create_access_token({
        "sub": asesor.codigo_empleado,
        "asesor_id": str(asesor.id),
        "perfil": asesor.rol,
        "nombre": f"{asesor.nombres} {asesor.apellidos}",
    })
    return {
        "access_token": token,
        "token_type": "bearer",
        "asesor": _asesor_dict(asesor, token),
    }

def update_token_fcm(db: Session, asesor_id: str, token_fcm: str) -> bool:
    asesor = rep_asesores.get_by_id_uuid(db, asesor_id)
    if not asesor:
        return False
    asesor.token_fcm = token_fcm
    db.commit()
    return True
