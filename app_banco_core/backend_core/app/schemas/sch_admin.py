from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    codigo_empleado: str
    nombres: str
    apellidos: str
    email: Optional[str] = None
    telefono: Optional[str] = None
    rol: str
    agencia_id: Optional[str] = None
    activo: bool = True
    creado_por: Optional[str] = None
    creado_en: Optional[datetime] = None
    ultimo_acceso: Optional[datetime] = None


class DeleteResponse(BaseModel):
    ok: bool
    message: str
