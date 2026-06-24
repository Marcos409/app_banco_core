from datetime import datetime, timezone
import uuid
from uuid import uuid4
from sqlalchemy import text
from sqlalchemy.orm import Session
from typing import Optional


def listar_mora(db: Session, asesor_id: Optional[str] = None) -> list[dict]:
    where = "WHERE cr.dias_mora > 0"
    params: dict = {}
    if asesor_id:
        where += " AND cd.asesor_id = :asesor_id"
        params["asesor_id"] = asesor_id

    rows = db.execute(
        text(
            f"""
            SELECT cr.id AS credito_id, cr.cliente_id, cr.dias_mora,
                   cr.saldo_total, cr.saldo_capital, cr.cuotas_pagadas,
                   cr.cuotas_total,
                   c.nombres, c.apellidos, c.numero_documento,
                   c.telefono, c.direccion,
                   (SELECT MAX(ac.timestamp_gestion)
                    FROM acciones_cobranza ac
                    WHERE ac.cliente_id = c.id) AS ultimo_contacto
            FROM cr_creditos cr
            JOIN clientes c ON c.id = cr.cliente_id
            LEFT JOIN cartera_diaria cd ON cd.cliente_id = cr.cliente_id
            {where}
            ORDER BY cr.dias_mora DESC
            """
        ),
        params,
    ).mappings().all()
    return [
        {
            "id": str(r["credito_id"]),
            "cliente_id": str(r["cliente_id"]),
            "credito_id": str(r["credito_id"]),
            "nombre_cliente": f"{r['nombres']} {r['apellidos']}",
            "documento_cliente": r["numero_documento"],
            "telefono": r["telefono"],
            "direccion": r["direccion"],
            "dias_mora": r["dias_mora"],
            "monto_vencido": float(r["saldo_total"] or 0),
            "saldo_actual": float(r["saldo_capital"] or r["saldo_total"] or 0),
            "ultimo_contacto": (
                r["ultimo_contacto"].isoformat()
                if r["ultimo_contacto"]
                else None
            ),
            "cuotas_pagadas": r["cuotas_pagadas"] or 0,
            "total_cuotas": r["cuotas_total"] or 0,
        }
        for r in rows
    ]


def registrar_accion(db: Session, asesor_id: str, d: dict) -> None:
    cod_cuenta = d.get("cod_cuenta_credito")
    credito_id = d.get("credito_id")

    if not cod_cuenta and credito_id:
        row = db.execute(
            text("SELECT cod_cuenta_credito FROM cr_creditos WHERE id = :id"),
            {"id": credito_id},
        ).mappings().first()
        if row:
            cod_cuenta = row["cod_cuenta_credito"]

    db.execute(
        text(
            """
            INSERT INTO acciones_cobranza
              (id, asesor_id, cliente_id, cod_cuenta_credito, tipo_gestion,
               resultado, monto_pagado, fecha_compromiso, monto_compromiso,
               observaciones, lat, lng, timestamp_gestion)
            VALUES (:id,:asesor,:cli,:cod,:tipo,:res,:mp,:fc,:mc,:obs,:lat,:lng,:ts)
            """
        ),
        {
            "id": str(uuid4()),
            "asesor": uuid.UUID(asesor_id),
            "cli": d["cliente_id"],
            "cod": cod_cuenta,
            "tipo": d["tipo_gestion"],
            "res": d["resultado"],
            "mp": d.get("monto_pagado"),
            "fc": d.get("fecha_compromiso"),
            "mc": d.get("monto_compromiso"),
            "obs": d.get("observaciones", ""),
            "lat": d.get("lat"),
            "lng": d.get("lng"),
            "ts": datetime.now(timezone.utc),
        },
    )
    db.commit()
