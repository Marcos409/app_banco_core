from pydantic import BaseModel

class LoginIn(BaseModel):
    codigo_empleado: str
    password: str

class AsesorOut(BaseModel):
    id: str
    user_id: str
    codigo_empleado: str
    nombres: str
    apellidos: str
    perfil: str
    agencia_id: str | None = None
    token_fcm: str | None = None
    activo: bool = True
    token: str | None = None
    email: str | None = None
    telefono: str | None = None

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    asesor: AsesorOut

class TokenFcmIn(BaseModel):
    token_fcm: str
