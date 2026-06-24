"""
Seed: Crea usuarios en bd_core_mobile para la APP FUERZA DE VENTAS.
Coinciden con seed_data.dart de la app Flutter.

Todos los usuarios se crean en la tabla `usuarios` (fuente de verdad).
El trigger `trg_sync_asesor_on_usuario` replica automáticamente a `asesores`
para cualquier rol (operador, super_operador, administrador, supervisor).

Uso:
    python -m scripts.seed_fv_users
"""
import sys, os, uuid
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from app.core.cfg_database import SessionLocal
from app.core.cfg_security import hash_password
from app.models.mdl_asesores import Agencia

USUARIOS_FV = [
    {"codigo_empleado": "123456", "nombres": "Carlos",   "apellidos": "Garcia",
     "email": "carlos.garcia@cofianza.pe", "telefono": "999123456", "perfil": "operador", "password": "123456"},
    {"codigo_empleado": "654321", "nombres": "Maria",    "apellidos": "Fernandez",
     "email": "maria.fernandez@cofianza.pe", "telefono": "999654321", "perfil": "super_operador", "password": "654321"},
    {"codigo_empleado": "111111", "nombres": "Admin",    "apellidos": "Sistema",
     "email": "admin@cofianza.pe", "telefono": "999111111", "perfil": "administrador", "password": "111111"},
    {"codigo_empleado": "222222", "nombres": "Super",    "apellidos": "Operador",
     "email": "super.operador@cofianza.pe", "telefono": "999222222", "perfil": "super_operador", "password": "222222"},
]


def run():
    db = SessionLocal()
    try:
        agencia = db.query(Agencia).first()
        if agencia is None:
            agencia = Agencia(cod_agencia="0001", nombre="Agencia Central", region="Lima")
            db.add(agencia)
            db.flush()

        creados = 0
        for u in USUARIOS_FV:
            existe = db.execute(
                text("SELECT id FROM usuarios WHERE codigo_empleado = :cod"),
                {"cod": u["codigo_empleado"]},
            ).first()
            if existe:
                print(f"  Usuario {u['codigo_empleado']} ya existe, saltando")
                continue

            now = datetime.now(timezone.utc)
            db.execute(
                text("""
                    INSERT INTO usuarios (id, codigo_empleado, nombres, apellidos,
                        email, telefono, password_hash, rol, agencia_id, activo,
                        creado_en, actualizado_en)
                    VALUES (:id, :cod, :nom, :ape, :email, :tel, :pwd, :rol, :ag, TRUE,
                        :ahora, :ahora)
                """),
                {
                    "id": str(uuid.uuid4()),
                    "cod": u["codigo_empleado"],
                    "nom": u["nombres"],
                    "ape": u["apellidos"],
                    "email": u["email"],
                    "tel": u["telefono"],
                    "pwd": hash_password(u["password"]),
                    "rol": u["perfil"],
                    "ag": agencia.cod_agencia,
                    "ahora": now,
                },
            )
            creados += 1

        db.commit()
        print(f"Seed FV users OK. Creados: {creados}")
        for u in USUARIOS_FV:
            print(f"  Login: codigo_empleado={u['codigo_empleado']}  password={u['password']} ({u['perfil']})")
        print("\n  (el trigger replica automáticamente a asesores)")
    finally:
        db.close()

if __name__ == "__main__":
    run()
