from datetime import date
from sqlalchemy import text
from sqlalchemy.orm import Session


def actualizar_ubicacion(
    db: Session,
    cliente_id: str,
    lat: float,
    lng: float,
    direccion: str | None = None,
) -> bool:
    res = db.execute(
        text(
            """
            UPDATE clientes
               SET lat = :lat,
                   lng = :lng,
                   direccion = COALESCE(:direccion, direccion),
                   updated_at = now()
             WHERE id = :id
            """
        ),
        {"id": cliente_id, "lat": lat, "lng": lng, "direccion": direccion},
    )
    db.commit()
    return res.rowcount > 0


def obtener_ficha(db: Session, cliente_id: str) -> dict | None:
    cli = db.execute(
        text("SELECT * FROM clientes WHERE id = :id"), {"id": cliente_id}
    ).mappings().first()
    if cli is None:
        return None

    pos = db.execute(
        text(
            """
            SELECT
                COALESCE(SUM(saldo_total), 0)                  AS deuda_total,
                COUNT(*) FILTER (WHERE estado = 'vigente')     AS cuentas_vigentes,
                COUNT(*) FILTER (WHERE dias_mora > 0)          AS cuentas_mora,
                COALESCE(MAX(dias_mora), 0)                    AS dias_mayor_mora
            FROM cr_creditos
            WHERE cliente_id = :id
            """
        ),
        {"id": cliente_id},
    ).mappings().first()

    # Ultimo pago del cliente
    ultimo_pago = db.execute(
        text(
            """
            SELECT MAX(fecha_pago) as ultimo_pago
            FROM cr_cronograma_pagos cp
            JOIN cr_creditos cc ON cp.cod_cuenta_credito = cc.cod_cuenta_credito
            WHERE cc.cliente_id = :id AND cp.fecha_pago IS NOT NULL
            """
        ),
        {"id": cliente_id},
    ).scalar()

    historial = db.execute(
        text(
            """
            SELECT id, cod_cuenta_credito, producto, monto_desembolsado,
                   tea, estado, dias_mora, cuotas_total, cuotas_pagadas,
                   fecha_desembolso
            FROM cr_creditos
            WHERE cliente_id = :id
            ORDER BY fecha_desembolso DESC NULLS LAST
            LIMIT 5
            """
        ),
        {"id": cliente_id},
    ).mappings().all()

    oferta = db.execute(
        text(
            """
            SELECT id, cliente_id, monto_maximo, plazo_sugerido_meses, tea_referencial,
                   score_confianza, vigente, fecha_vencimiento
            FROM creditos_preaprobados
            WHERE cliente_id = :id AND vigente = TRUE
              AND (fecha_vencimiento IS NULL OR fecha_vencimiento >= :hoy)
            ORDER BY score_confianza DESC
            LIMIT 1
            """
        ),
        {"id": cliente_id, "hoy": date.today()},
    ).mappings().first()

    dni = cli["numero_documento"] or "0"
    dmora = pos["dias_mayor_mora"]
    comportamiento = [1] * 12
    if dmora > 0:
        n = 1 if dmora <= 30 else (2 if dmora <= 60 else 3)
        for k in range(n):
            comportamiento[11 - k] = 2
    if dni[-1].isdigit() and int(dni[-1]) % 3 == 0:
        comportamiento[0] = 0
        comportamiento[1] = 0

    con_cuota = [m for m in comportamiento if m != 0]
    puntuales = [m for m in con_cuota if m == 1]
    pct_puntual = round(len(puntuales) / len(con_cuota) * 100, 1) if con_cuota else 0

    return {
        "comportamiento": comportamiento,
        "indicadores": {
            "pct_puntual": pct_puntual,
            "dias_prom_mora": dmora,
            "monto_pagado": sum(
                float(h["monto_desembolsado"] or 0)
                for h in historial if h["estado"] == "pagado"
            ),
        },
        "cliente": {
            "id": str(cli["id"]),
            "nombre": f"{cli['nombres']} {cli['apellidos']}",
            "documento": cli["numero_documento"],
            "direccion": cli["direccion"] or "",
            "telefono": cli["telefono"],
            "email": cli["email"],
            "tipo_negocio": cli["tipo_negocio"],
            "antiguedad_negocio": cli["antiguedad_negocio_meses"],
            "lat": float(cli["lat"]) if cli["lat"] is not None else None,
            "lng": float(cli["lng"]) if cli["lng"] is not None else None,
            "calificacion_sbs": cli["calificacion_sbs"] or "NORMAL",
        },
        "posicion": {
            "deuda_total": float(pos["deuda_total"]),
            "cuentas_vigentes": pos["cuentas_vigentes"],
            "cuentas_mora": pos["cuentas_mora"],
            "dias_mayor_mora": pos["dias_mayor_mora"],
            "ultimo_pago": ultimo_pago.isoformat() if ultimo_pago else None,
        },
        "historial": [
            {
                "id": str(h["id"]),
                "producto": h["producto"],
                "monto": float(h["monto_desembolsado"] or 0),
                "plazo_meses": h["cuotas_total"],
                "tea": float(h["tea"] or 0),
                "estado": h["estado"],
                "porcentaje_puntual": 100.0,
                "fecha_apertura": h["fecha_desembolso"].isoformat() if h["fecha_desembolso"] else None,
                "fecha_cierre": None,
            }
            for h in historial
        ],
        "oferta": None
        if oferta is None
        else {
            "id": str(oferta["id"]),
            "cliente_id": str(oferta["cliente_id"]),
            "monto_maximo": float(oferta["monto_maximo"]),
            "plazo_sugerido_meses": oferta["plazo_sugerido_meses"],
            "tea_referencial": float(oferta["tea_referencial"] or 0),
            "score_confianza": oferta["score_confianza"] or 0,
            "vigente": oferta["vigente"],
            "fecha_vencimiento": oferta["fecha_vencimiento"].isoformat()
            if oferta["fecha_vencimiento"]
            else None,
        },
    }


def obtener_pagos(db: Session, cliente_id: str) -> list[dict]:
    pagos = db.execute(
        text(
            """
            SELECT
                EXTRACT(MONTH FROM cp.fecha_vencimiento)::int AS mes,
                EXTRACT(YEAR FROM cp.fecha_vencimiento)::int  AS anio,
                COALESCE(cp.monto_cuota, 0)                   AS monto_pagado,
                CASE
                    WHEN cp.estado_cuota = 'pagada' THEN 'puntual'
                    WHEN cp.dias_mora > 0 THEN 'mora'
                    ELSE 'sinCuota'
                END AS status
            FROM cr_cronograma_pagos cp
            JOIN cr_creditos cc ON cp.cod_cuenta_credito = cc.cod_cuenta_credito
            WHERE cc.cliente_id = :id
            ORDER BY anio DESC, mes DESC
            LIMIT 12
            """
        ),
        {"id": cliente_id},
    ).mappings().all()
    return [
        {
            "mes": p["mes"],
            "anio": p["anio"],
            "monto_pagado": float(p["monto_pagado"]),
            "status": p["status"],
        }
        for p in pagos
    ]
