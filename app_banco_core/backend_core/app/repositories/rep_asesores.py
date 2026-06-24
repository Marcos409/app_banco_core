from typing import Optional
from sqlalchemy.orm import Session
from app.models.mdl_usuarios import Usuario
from app.models.mdl_asesores import Asesor, Agencia

def get_by_codigo(db: Session, codigo_empleado: str) -> Usuario | None:
    return db.query(Usuario).filter(
        Usuario.codigo_empleado == codigo_empleado
    ).first()

def get_by_id(db: Session, usuario_id: str) -> Usuario | None:
    return db.query(Usuario).filter(Usuario.id == usuario_id).first()

get_by_id_uuid = get_by_id


def listar_activos(db: Session, perfiles: Optional[list[str]] = None) -> list[dict]:
    """Lista asesores activos (tabla asesores), opcionalmente filtrados por perfil."""
    q = db.query(
        Asesor.id, Asesor.codigo_empleado, Asesor.nombres, Asesor.apellidos,
        Asesor.perfil, Asesor.agencia_id, Asesor.activo
    ).filter(Asesor.activo == True)
    if perfiles:
        q = q.filter(Asesor.perfil.in_(perfiles))
    rows = q.all()
    return [
        {
            "id": str(r.id),
            "codigo_empleado": r.codigo_empleado,
            "nombres": r.nombres,
            "apellidos": r.apellidos,
            "perfil": r.perfil,
            "agencia_id": r.agencia_id,
            "activo": r.activo,
        }
        for r in rows
    ]


def obtener_con_agencia(db: Session, asesor_id: str) -> Optional[dict]:
    """Obtiene un asesor por ID incluyendo el nombre de su agencia."""
    row = db.query(
        Asesor.id, Asesor.codigo_empleado, Asesor.nombres, Asesor.apellidos,
        Asesor.perfil, Asesor.agencia_id, Asesor.activo,
        Agencia.nombre.label("agencia_nombre")
    ).outerjoin(
        Agencia, Asesor.agencia_id == Agencia.cod_agencia
    ).filter(Asesor.id == asesor_id).first()
    if not row:
        return None
    return {
        "id": str(row.id),
        "codigo_empleado": row.codigo_empleado,
        "nombres": row.nombres,
        "apellidos": row.apellidos,
        "perfil": row.perfil,
        "agencia_id": row.agencia_id,
        "agencia_nombre": row.agencia_nombre,
        "activo": row.activo,
    }
