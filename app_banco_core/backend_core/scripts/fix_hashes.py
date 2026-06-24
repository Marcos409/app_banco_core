from passlib.context import CryptContext
from sqlalchemy import create_engine, text

ctx = CryptContext(schemes=['bcrypt'], deprecated='auto')
DATABASE_URL = "postgresql://postgres:admin@127.0.0.1:5432/bd_fuerza_ventas"

engine = create_engine(DATABASE_URL)

users = [
    ('111111', '111111'),
    ('123456', '123456'),
    ('654321', '654321'),
    ('222222', '222222'),
]

with engine.connect() as conn:
    for codigo, password in users:
        hashed = ctx.hash(password)
        conn.execute(
            text("UPDATE usuarios SET password_hash = :hash WHERE codigo_empleado = :code"),
            {"hash": hashed, "code": codigo}
        )
        print(f"  {codigo} -> {hashed}")
    conn.commit()

print("\nVerificando:")
with engine.connect() as conn:
    rows = conn.execute(text("SELECT codigo_empleado, password_hash FROM usuarios ORDER BY codigo_empleado"))
    for row in rows:
        h = row[1]
        print(f"  {row[0]} -> {h[:30]}... (starts with $2: {h.startswith('$2')}, len={len(h)})")
