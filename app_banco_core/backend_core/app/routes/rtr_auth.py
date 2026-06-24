from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.cfg_database import get_db
from app.core.cfg_auth import get_current_asesor
from app.schemas.sch_auth import LoginIn, TokenOut, AsesorOut, TokenFcmIn
from app.controllers import ctl_auth

router = APIRouter()

@router.post("/login", response_model=TokenOut)
def login(data: LoginIn, db: Session = Depends(get_db)):
    result = ctl_auth.login(db, data.codigo_empleado, data.password)
    if result and result.get("_bloqueado"):
        raise HTTPException(
            status_code=423,
            detail=f"Cuenta bloqueada por intentos fallidos hasta {result['hasta']}",
        )
    if not result:
        raise HTTPException(status_code=401, detail="Credenciales invalidas")
    return result

@router.get("/me", response_model=AsesorOut)
def get_me(payload: dict = Depends(get_current_asesor), db: Session = Depends(get_db)):
    asesor_id = payload.get("asesor_id")
    result = ctl_auth.get_me(db, asesor_id)
    if not result:
        raise HTTPException(status_code=404, detail="Asesor no encontrado")
    return result

@router.post("/refresh", response_model=TokenOut)
def refresh(payload: dict = Depends(get_current_asesor), db: Session = Depends(get_db)):
    asesor_id = payload.get("asesor_id")
    result = ctl_auth.refresh_token(db, asesor_id)
    if not result:
        raise HTTPException(status_code=401, detail="No se pudo renovar el token")
    return result

@router.put("/token-fcm")
def update_token_fcm(
    data: TokenFcmIn,
    payload: dict = Depends(get_current_asesor),
    db: Session = Depends(get_db),
):
    asesor_id = payload.get("asesor_id")
    ok = ctl_auth.update_token_fcm(db, asesor_id, data.token_fcm)
    if not ok:
        raise HTTPException(status_code=404, detail="Asesor no encontrado")
    return {"ok": True}
