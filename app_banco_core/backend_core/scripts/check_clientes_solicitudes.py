"""Check which clients already have solicitudes."""
from sqlalchemy import create_engine, text

engine = create_engine("postgresql://postgres:admin@127.0.0.1:5432/bd_fuerza_ventas")
with engine.connect() as conn:
    rows = conn.execute(
        text(
            """SELECT c.id, c.numero_documento, c.nombres, c.apellidos,
                      (SELECT COUNT(*) FROM solicitudes_credito s WHERE s.cliente_id = c.id) AS solicitudes
               FROM clientes c
               ORDER BY c.created_at DESC"""
        )
    ).all()
    for r in rows:
        print(f"{r.id} | {r.numero_documento} | {r.nombres} {r.apellidos} | solicitudes: {r.solicitudes}")
