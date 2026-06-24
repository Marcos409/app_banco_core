"""Inserta una solicitud de credito por cada cliente existente (25 total)."""
import uuid
import json
from datetime import datetime, timezone
from sqlalchemy import create_engine, text

engine = create_engine("postgresql://postgres:admin@127.0.0.1:5432/bd_fuerza_ventas")

CLIENTES = [
    {"id": "e550d8bb-b12f-4472-97dd-b9a0d9772b5a", "doc": "40000001", "nombres": "Maria", "apellidos": "Flores Lazo"},
    {"id": "7a34f836-9033-4b91-baed-109d1409b71a", "doc": "40000002", "nombres": "Jose", "apellidos": "Huanca Quispe"},
    {"id": "b68884ca-6d2b-4441-ad2c-65d634cbc747", "doc": "40000003", "nombres": "Rosa", "apellidos": "Orihuela Huanca"},
    {"id": "f4e621e0-57a1-4eb5-b620-3eb7cc7750ec", "doc": "40000004", "nombres": "Pedro", "apellidos": "Condori Mamani"},
    {"id": "4da9d568-859c-4e05-b78b-8e517dde10eb", "doc": "40000005", "nombres": "Lucia", "apellidos": "Ramos Taipe"},
    {"id": "dc84e453-7f7d-4a5d-bf67-430185761b36", "doc": "40000006", "nombres": "Juan", "apellidos": "Aliaga Condori"},
    {"id": "7feb289d-44d0-4b64-83bf-d8760d552f57", "doc": "40000007", "nombres": "Carmen", "apellidos": "Beraun Pariona"},
    {"id": "359b4e7d-7053-436b-a512-8b351396de3e", "doc": "40000008", "nombres": "Luis", "apellidos": "Vargas Apaza"},
    {"id": "8804174d-1aa7-4623-b3c4-26935eefd844", "doc": "40000009", "nombres": "Ana", "apellidos": "Lazo Aliaga"},
    {"id": "96f6dc6d-a0cd-4be3-b74a-ee0c0f30a68e", "doc": "40000010", "nombres": "Cesar", "apellidos": "Maravi Huaman"},
    {"id": "1a83cc00-7b82-4bb1-8779-6e8dc565f0c8", "doc": "40000011", "nombres": "Sonia", "apellidos": "Mamani Meza"},
    {"id": "d47e15a6-ac4d-4e32-8360-25c341398035", "doc": "40000012", "nombres": "Walter", "apellidos": "Soto Vargas"},
    {"id": "3cdb352a-0a97-47b1-a604-53d30aa1a9b2", "doc": "40000013", "nombres": "Yolanda", "apellidos": "Pariona Poma"},
    {"id": "1af70e8b-5d0f-4237-9ef3-5142db8178af", "doc": "40000014", "nombres": "Marco", "apellidos": "Salazar Flores"},
    {"id": "bced4885-7d32-42fc-be1f-52b3c63dce7d", "doc": "40000015", "nombres": "Elena", "apellidos": "Huaman Maravi"},
    {"id": "4139df3d-541a-45c1-8676-20dfb8436947", "doc": "40000016", "nombres": "Raul", "apellidos": "Nahui Ccahua"},
    {"id": "cca432d8-be81-4841-ae9d-f2e3c047922d", "doc": "40000017", "nombres": "Gladys", "apellidos": "Poma Orihuela"},
    {"id": "174ca875-debb-47e6-acfe-cbd16225d4b9", "doc": "40000018", "nombres": "Hugo", "apellidos": "Quispe Soto"},
    {"id": "cb687022-bd91-4527-8da3-0c49bb46a283", "doc": "40000019", "nombres": "Nilda", "apellidos": "Ccahua Bravo"},
    {"id": "5d79699c-40fd-4c22-9049-2fddeaa17a4d", "doc": "40000020", "nombres": "Edwin", "apellidos": "Taipe Ramos"},
    {"id": "6f644507-17f5-40bc-ae4a-05b8b7d9d710", "doc": "40000021", "nombres": "Maria", "apellidos": "Bravo Salazar"},
    {"id": "cd69c030-e8e5-40af-b0b0-c15b4d5203ff", "doc": "40000022", "nombres": "Jose", "apellidos": "Apaza Inga"},
    {"id": "2f2e126f-bf86-46d8-8105-fc66bcaa2107", "doc": "40000023", "nombres": "Rosa", "apellidos": "Inga Beraun"},
    {"id": "544816dc-2fdb-4c82-a36c-072aee4004aa", "doc": "40000024", "nombres": "Pedro", "apellidos": "Meza Nahui"},
    {"id": "5179c3ab-55ed-4b27-bb8f-e0f8675fb5d9", "doc": "76252886", "nombres": "Pedro", "apellidos": "Huaqui"},
]

TIPOS_NEGOCIO = ["comercio", "servicios", "agricultura", "ganaderia", "transporte", "textil", "alimentos", "construccion", "tecnologia", "belleza"]
DESTINOS = [
    "Capital de trabajo",
    "Compra de mercaderia",
    "Renovacion de local",
    "Compra de maquinaria",
    "Ampliacion de negocio",
    "Compra de vehiculo",
    "Capital para inventario",
    "Equipamiento",
]

with engine.begin() as conn:
    for i, c in enumerate(CLIENTES):
        sol_id = str(uuid.uuid4())
        expediente = "EXP-" + sol_id.replace("-", "")[:8].upper()
        monto = round(1500 + (i * 350) + (hash(c["id"]) % 5000), 0)  # S/ 1,500 ~ S/ 14,650
        plazo = 6 + (i % 5) * 3  # 6, 9, 12, 15, 18 meses
        tn = TIPOS_NEGOCIO[i % len(TIPOS_NEGOCIO)]
        dest = DESTINOS[i % len(DESTINOS)]
        ingresos = round(monto * (1.8 + (i % 5) * 0.3))
        gastos = round(ingresos * 0.4)

        conn.execute(
            text(
                """INSERT INTO solicitudes_credito
                     (id, numero_expediente, cliente_id, canal,
                      tipo_negocio, nombre_negocio, actividad_economica,
                      antiguedad_negocio_meses, ingresos_estimados, gastos_mensuales,
                      patrimonio_estimado, monto_solicitado, plazo_meses, moneda,
                      tipo_cuota, garantia, destino_credito, estado)
                   VALUES
                     (:id, :exp, :cli, 'cliente',
                      :tn, :nn, :ae, :ant, :ing, :gastos, :pat,
                      :monto, :plazo, 'PEN', 'mensual', 'sin_garantia', :dest,
                      CASE WHEN :idx < 5 THEN 'pendiente'
                           WHEN :idx < 10 THEN 'en_proceso'
                           WHEN :idx < 15 THEN 'enviado'
                           WHEN :idx < 20 THEN 'recibido_comite'
                           ELSE 'aprobado' END)"""
            ),
            {
                "id": sol_id,
                "exp": expediente,
                "cli": c["id"],
                "tn": tn,
                "nn": f"{tn.title()} de {c['nombres']}",
                "ae": str(1000 + (i * 50)),
                "ant": 12 + (i % 24),
                "ing": ingresos,
                "gastos": gastos,
                "pat": round(monto * 2.5),
                "monto": monto,
                "plazo": plazo,
                "dest": dest,
                "idx": i,
            },
        )

        # Sync outbox
        payload = {
            "numero_documento": c["doc"],
            "nombres": c["nombres"],
            "apellidos": c["apellidos"],
            "monto_solicitado": float(monto),
            "plazo_meses": int(plazo),
            "numero_expediente": expediente,
        }
        conn.execute(
            text(
                """INSERT INTO sync_outbox (id, entidad, entidad_id, operacion, payload, estado)
                   VALUES (:id, 'solicitudes_credito', :eid, 'create', CAST(:payload AS jsonb), 'pendiente')"""
            ),
            {
                "id": str(uuid.uuid4()),
                "eid": sol_id,
                "payload": json.dumps(payload),
            },
        )

        print(f"OK {c['doc']} {c['nombres']:8s} -> {expediente}  S/{monto:>8.0f}  {plazo:2d}mes")

print("\n25 solicitudes insertadas correctamente.")
