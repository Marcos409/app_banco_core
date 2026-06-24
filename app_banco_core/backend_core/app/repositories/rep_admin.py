from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.models.mdl_usuarios import Usuario


def listar_usuarios(
    db: Session,
    rol: Optional[str] = None,
    activo: Optional[bool] = None,
    agencia_id: Optional[str] = None,
) -> list[Usuario]:
    q = db.query(Usuario)
    if rol:
        q = q.filter(Usuario.rol == rol)
    if activo is not None:
        q = q.filter(Usuario.activo == activo)
    if agencia_id:
        q = q.filter(Usuario.agencia_id == agencia_id)
    q = q.order_by(Usuario.nombres.asc())
    return q.all()


def get_by_id(db: Session, usuario_id: str) -> Optional[Usuario]:
    return db.query(Usuario).filter(Usuario.id == usuario_id).first()


def get_by_codigo(db: Session, codigo: str) -> Optional[Usuario]:
    return db.query(Usuario).filter(Usuario.codigo_empleado == codigo).first()


def contar_administradores_activos(db: Session) -> int:
    return db.query(Usuario).filter(
        Usuario.rol.in_(["administrador", "admin"]),
        Usuario.activo == True,
    ).count()
