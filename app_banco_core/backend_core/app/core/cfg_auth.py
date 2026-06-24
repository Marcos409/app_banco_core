from fastapi import Depends, HTTPException, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.cfg_security import decode_token
from typing import Optional

bearer = HTTPBearer(auto_error=False)


def get_current_asesor(
    cred: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
) -> dict:
    """Devuelve el payload del asesor autenticado a partir del token Bearer."""
    if cred is None:
        raise HTTPException(status_code=401, detail="Token requerido")
    payload = decode_token(cred.credentials)
    if not payload or "asesor_id" not in payload:
        raise HTTPException(status_code=401, detail="Token invalido o expirado")
    return payload


def get_asesor_id_or_403(
    cred: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
    x_asesor_id: Optional[str] = Header(None),
) -> dict:
    """Autentica via JWT Bearer o via header X-Asesor-Id (para app movil interna)."""
    if cred:
        payload = decode_token(cred.credentials)
        if payload and "asesor_id" in payload:
            return payload
    if x_asesor_id:
        return {"asesor_id": x_asesor_id, "perfil": "operador"}
    raise HTTPException(status_code=401, detail="Autenticacion requerida")


def get_current_cliente(
    cred: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
) -> dict:
    """Devuelve el payload del cliente autenticado (app de clientes)."""
    if cred is None:
        raise HTTPException(status_code=401, detail="Token requerido")
    payload = decode_token(cred.credentials)
    if not payload or "cliente_id" not in payload:
        raise HTTPException(status_code=401, detail="Token invalido o expirado")
    return payload
