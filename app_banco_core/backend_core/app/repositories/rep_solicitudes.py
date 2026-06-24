import json
import uuid
from datetime import datetime, timezone
from sqlalchemy import text
from sqlalchemy.orm import Session


def _upsert_cliente(db: Session, d: dict) -> str:
    """Devuelve el cliente_id; lo crea si no existe (por numero_documento)."""
    row = db.execute(
        text("SELECT id FROM clientes WHERE numero_documento = :doc"),
        {"doc": d["numero_documento"]},
    ).first()
    if row:
        return str(row[0])
    cid = str(uuid.uuid4())
    db.execute(
        text(
            """INSERT INTO clientes (id, numero_documento, nombres, apellidos,
                   telefono, email, fecha_nacimiento, estado_civil, direccion,
                   tipo_negocio, nombre_negocio, es_prospecto)
               VALUES (:id,:doc,:nom,:ape,:tel,:email,:fn,:ec,:dir,:tn,:nn,TRUE)"""
        ),
        {
            "id": cid,
            "doc": d["numero_documento"],
            "nom": d.get("nombres", ""),
            "ape": d.get("apellidos", ""),
            "tel": d.get("telefono"),
            "email": d.get("email"),
            "fn": d.get("fecha_nacimiento"),
            "ec": d.get("estado_civil"),
            "dir": d.get("direccion_negocio"),
            "tn": d.get("tipo_negocio"),
            "nn": d.get("nombre_negocio"),
        },
    )
    return cid


def crear(db: Session, asesor_id: str, agencia_id: str | None, d: dict) -> dict:
    """Crea una solicitud de credito (M5 / HU-17)."""
    cliente_id = _upsert_cliente(db, d)
    sol_id = d.get("id") or str(uuid.uuid4())
    expediente = "EXP-" + sol_id.replace("-", "")[:8].upper()
    antiguedad_m = (d.get("antiguedad_anios", 0) * 12) + d.get("antiguedad_meses", 0)
    db.execute(
        text(
            """INSERT INTO solicitudes_credito
                 (id, numero_expediente, asesor_id, cliente_id, agencia_id,
                  canal, tipo_negocio, nombre_negocio, actividad_economica,
                  antiguedad_negocio_meses, ingresos_estimados, gastos_mensuales,
                  patrimonio_estimado, monto_solicitado, plazo_meses, moneda,
                  tipo_cuota, garantia, destino_credito, cuota_estimada,
                  tea_referencial, firma_cliente_base64, estado)
               VALUES
                 (:id,:exp,:asesor,:cli,:ag,'asesor',:tn,:nn,:ae,:ant,:ing,:gastos,:pat,
                  :monto,:plazo,:mon,:tc,:gar,:dest,:cuota,:tea,:firma,'enviado')"""
        ),
        {
            "id": sol_id,
            "exp": expediente,
            "asesor": uuid.UUID(asesor_id),
            "cli": cliente_id,
            "ag": agencia_id,
            "tn": d.get("tipo_negocio"),
            "nn": d.get("nombre_negocio"),
            "ae": d.get("actividad_economica"),
            "ant": antiguedad_m or d.get("antiguedad_negocio_meses"),
            "ing": d.get("ingresos_estimados"),
            "gastos": d.get("gastos_mensuales"),
            "pat": d.get("patrimonio"),
            "monto": d["monto_solicitado"],
            "plazo": d["plazo_meses"],
            "mon": d.get("moneda", "PEN"),
            "tc": d.get("tipo_cuota", "mensual"),
            "gar": d.get("garantia", "sin_garantia"),
            "dest": d.get("destino_credito"),
            "cuota": d.get("cuota_estimada"),
            "tea": d.get("tea_referencial"),
            "firma": d.get("firma_cliente_base64"),
        },
    )

    # Encola para promover al nucleo bancario (puente sync_outbox -> core).
    payload = {
        "numero_documento": d["numero_documento"],
        "nombres": d.get("nombres", ""),
        "apellidos": d.get("apellidos", ""),
        "monto_solicitado": float(d["monto_solicitado"]),
        "plazo_meses": int(d["plazo_meses"]),
        "numero_expediente": expediente,
    }
    db.execute(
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
    db.commit()
    return {"id": sol_id, "numero_expediente": expediente, "estado": "enviado"}


def agregar_nota(db: Session, solicitud_id: str, asesor_id: str, contenido: str) -> dict:
    """Agrega una nota interna a una solicitud (RF-72)."""
    nid = str(uuid.uuid4())
    db.execute(
        text(
            """INSERT INTO solicitudes_notas_internas
                 (id, solicitud_id, asesor_id, contenido)
               VALUES (:id,:sol,:asesor,:cont)"""
        ),
        {"id": nid, "sol": solicitud_id, "asesor": asesor_id, "cont": contenido[:500]},
    )
    db.commit()
    return {"id": nid, "solicitud_id": solicitud_id, "asesor_id": asesor_id, "contenido": contenido[:500]}


def listar_notas(db: Session, solicitud_id: str) -> list[dict]:
    """Notas internas de una solicitud, recientes primero (RF-72)."""
    rows = db.execute(
        text(
            """SELECT id, solicitud_id, asesor_id, contenido, created_at
               FROM solicitudes_notas_internas
               WHERE solicitud_id = :sol
               ORDER BY created_at DESC"""
        ),
        {"sol": solicitud_id},
    ).mappings().all()
    return [
        {
            "id": str(r["id"]),
            "solicitud_id": str(r["solicitud_id"]),
            "asesor_id": str(r["asesor_id"]),
            "contenido": r["contenido"],
            "created_at": r["created_at"].isoformat() if r["created_at"] else None,
        }
        for r in rows
    ]


def listar(db: Session, asesor_id: str) -> list[dict]:
    """Solicitudes del asesor + no asignadas (canal='cliente') del mes actual."""
    rows = db.execute(
        text(
            """
            SELECT s.id, s.numero_expediente, s.monto_solicitado, s.monto_aprobado,
                   s.estado, s.created_at, s.asesor_id,
                   c.nombres, c.apellidos,
                   a.nombres AS asesor_nombres, a.apellidos AS asesor_apellidos
            FROM solicitudes_credito s
            JOIN clientes c ON c.id = s.cliente_id
            LEFT JOIN asesores a ON a.id = s.asesor_id
            WHERE (s.asesor_id = :asesor OR (s.asesor_id IS NULL AND s.canal = 'cliente'))
              AND date_trunc('month', s.created_at) = date_trunc('month', now())
            ORDER BY s.created_at DESC
            """
        ),
        {"asesor": asesor_id},
    ).mappings().all()
    return [
        {
            "id": str(r["id"]),
            "numero_expediente": r["numero_expediente"],
            "cliente_nombre": f"{r['nombres']} {r['apellidos']}",
            "monto_solicitado": float(r["monto_solicitado"] or 0),
            "monto_aprobado": float(r["monto_aprobado"] or 0),
            "estado": r["estado"],
            "created_at": r["created_at"].isoformat() if r["created_at"] else None,
            "asesor_id": str(r["asesor_id"]) if r["asesor_id"] else None,
            "asesor_nombre": f"{r['asesor_nombres']} {r['asesor_apellidos']}".strip() if r["asesor_id"] else None,
        }
        for r in rows
    ]


# ── Operaciones desde app de clientes ──────────────────────────

def crear_desde_cliente(db: Session, cliente_id: str, d: dict) -> dict:
    """Crea una solicitud desde la app de clientes (canal='cliente', sin asesor)."""
    sol_id = str(uuid.uuid4())
    expediente = "EXP-" + sol_id.replace("-", "")[:8].upper()
    antiguedad_m = (d.get("antiguedad_anios", 0) * 12) + d.get("antiguedad_meses", 0)
    db.execute(
        text(
            """INSERT INTO solicitudes_credito
                 (id, numero_expediente, cliente_id, canal,
                  tipo_negocio, nombre_negocio, actividad_economica,
                  antiguedad_negocio_meses, ingresos_estimados, gastos_mensuales,
                  patrimonio_estimado, monto_solicitado, plazo_meses, moneda,
                  tipo_cuota, garantia, destino_credito, estado)
               VALUES
                 (:id,:exp,:cli,'cliente',
                  :tn,:nn,:ae,:ant,:ing,:gastos,:pat,
                  :monto,:plazo,:mon,:tc,:gar,:dest,'pendiente')"""
        ),
        {
            "id": sol_id,
            "exp": expediente,
            "cli": cliente_id,
            "tn": d.get("tipo_negocio"),
            "nn": d.get("nombre_negocio"),
            "ae": d.get("actividad_economica"),
            "ant": antiguedad_m,
            "ing": d.get("ingresos_estimados"),
            "gastos": d.get("gastos_mensuales"),
            "pat": d.get("patrimonio"),
            "monto": d["monto_solicitado"],
            "plazo": d["plazo_meses"],
            "mon": d.get("moneda", "PEN"),
            "tc": d.get("tipo_cuota", "mensual"),
            "gar": d.get("garantia", "sin_garantia"),
            "dest": d.get("destino_credito"),
        },
    )

    payload = {
        "numero_documento": d.get("numero_documento", ""),
        "nombres": d.get("nombres", ""),
        "apellidos": d.get("apellidos", ""),
        "monto_solicitado": float(d["monto_solicitado"]),
        "plazo_meses": int(d["plazo_meses"]),
        "numero_expediente": expediente,
    }
    db.execute(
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
    db.commit()
    return {"id": sol_id, "numero_expediente": expediente, "estado": "pendiente"}


def _crear_notificacion(db: Session, cliente_id: str, titulo: str, cuerpo: str, tipo: str):
    """Crea una notificacion para el cliente."""
    nid = str(uuid.uuid4())
    db.execute(
        text(
            """INSERT INTO notificaciones
                 (id, destinatario_tipo, cliente_id, titulo, cuerpo, tipo)
               VALUES (:id, 'cliente', :cli, :tit, :cuerpo, :tipo)"""
        ),
        {"id": nid, "cli": cliente_id, "tit": titulo[:120], "cuerpo": cuerpo, "tipo": tipo},
    )


def listar_comite(db: Session) -> list[dict]:
    """Lista solicitudes para evaluacion del comite (recibido_comite o en_evaluacion)."""
    rows = db.execute(
        text(
            """SELECT s.id, s.numero_expediente, s.monto_solicitado, s.monto_aprobado,
                      s.estado, s.created_at, s.asesor_id,
                      c.nombres, c.apellidos, c.numero_documento,
                      a.nombres AS asesor_nombres, a.apellidos AS asesor_apellidos
                FROM solicitudes_credito s
                JOIN clientes c ON c.id = s.cliente_id
                LEFT JOIN asesores a ON a.id = s.asesor_id
                WHERE s.estado IN ('recibido_comite', 'en_evaluacion')
                ORDER BY s.created_at ASC"""
        ),
    ).mappings().all()
    return [
        {
            "id": str(r["id"]),
            "numero_expediente": r["numero_expediente"],
            "cliente_nombre": f"{r['nombres']} {r['apellidos']}",
            "cliente_documento": r["numero_documento"],
            "monto_solicitado": float(r["monto_solicitado"] or 0),
            "monto_aprobado": float(r["monto_aprobado"]) if r["monto_aprobado"] else None,
            "estado": r["estado"],
            "created_at": r["created_at"].isoformat() if r["created_at"] else None,
            "asesor_id": str(r["asesor_id"]) if r["asesor_id"] else None,
            "asesor_nombre": f"{r['asesor_nombres']} {r['asesor_apellidos']}".strip() if r["asesor_id"] else None,
        }
        for r in rows
    ]


def actualizar_estado(
    db: Session,
    solicitud_id: str,
    nuevo_estado: str,
    asesor_id: str,
    motivo: str = "",
    monto_aprobado: float | None = None,
    titulo_notificacion: str | None = None,
    cuerpo_notificacion: str | None = None,
) -> dict:
    """Actualiza el estado de una solicitud y notifica al cliente.
    Si se proporcionan titulo_notificacion / cuerpo_notificacion se usan
    en lugar de los valores por defecto."""
    row = db.execute(
        text("SELECT id, cliente_id, monto_solicitado, numero_expediente, estado FROM solicitudes_credito WHERE id = :sid"),
        {"sid": solicitud_id},
    ).mappings().first()
    if not row:
        raise ValueError("Solicitud no encontrada")

    transiciones = {
        "pendiente": ["en_proceso", "recibido_comite", "rechazado"],
        "en_proceso": ["recibido_comite", "rechazado"],
        "enviado": ["recibido_comite", "rechazado"],
        "recibido_comite": ["en_evaluacion", "aprobado", "condicionado", "rechazado"],
        "en_evaluacion": ["aprobado", "condicionado", "rechazado"],
        "condicionado": ["aprobado", "rechazado"],
        "aprobado": ["desembolsado"],
    }
    actual = row["estado"]
    if nuevo_estado not in transiciones.get(actual, []):
        raise ValueError(f"Transicion de '{actual}' a '{nuevo_estado}' no permitida")

    if nuevo_estado in ("rechazado", "condicionado") and not motivo:
        raise ValueError("Se requiere motivo para rechazo/condicionado")

    db.execute(
        text(
            """UPDATE solicitudes_credito
               SET estado = :est,
                   motivo_rechazo = :mot,
                   monto_aprobado = CASE WHEN :monto IS NOT NULL THEN :monto ELSE monto_aprobado END,
                   updated_at = now()
               WHERE id = :sid"""
        ),
        {
            "est": nuevo_estado,
            "mot": motivo if nuevo_estado in ("rechazado", "condicionado") else None,
            "monto": monto_aprobado,
            "sid": solicitud_id,
        },
    )

    monto_mostrar = monto_aprobado if monto_aprobado else float(row["monto_solicitado"])
    titulos = {
        "en_proceso": "Solicitud en proceso",
        "recibido_comite": "Solicitud recibida en comité",
        "en_evaluacion": "Solicitud en evaluación",
        "aprobado": "¡Crédito aprobado!",
        "condicionado": "Solicitud condicionada",
        "rechazado": "Solicitud rechazada",
        "desembolsado": "Crédito desembolsado",
    }
    cuerpos = {
        "en_proceso": f"Su expediente {row['numero_expediente']} ha sido asignado a un asesor.",
        "recibido_comite": f"Expediente {row['numero_expediente']} recibido en comité de evaluación.",
        "en_evaluacion": f"Expediente {row['numero_expediente']} se encuentra en evaluación.",
        "aprobado": f"Su crédito de S/{monto_mostrar:.2f} ha sido aprobado.",
        "condicionado": f"Su solicitud {row['numero_expediente']} ha sido condicionada: {motivo}",
        "rechazado": f"Su solicitud {row['numero_expediente']} fue rechazada: {motivo}",
        "desembolsado": f"Su crédito de S/{monto_mostrar:.2f} ha sido desembolsado. Puede retirar en agencia.",
    }

    _crear_notificacion(
        db,
        row["cliente_id"],
        titulo_notificacion or titulos.get(nuevo_estado, ""),
        cuerpo_notificacion or cuerpos.get(nuevo_estado, ""),
        nuevo_estado,
    )
    db.commit()

    return {"id": solicitud_id, "estado": nuevo_estado, "numero_expediente": row["numero_expediente"]}


def asignar_asesor(db: Session, solicitud_id: str, asesor_id: str) -> dict:
    """Asigna o reasigna un asesor a una solicitud y pasa a 'en_proceso'."""
    try:
        sol_uuid = uuid.UUID(solicitud_id)
        asesor_uuid = uuid.UUID(asesor_id)
    except ValueError:
        raise ValueError("ID de solicitud o asesor no válido")
    row = db.execute(
        text("SELECT id, estado FROM solicitudes_credito WHERE id = :sid AND canal = 'cliente'"),
        {"sid": sol_uuid},
    ).mappings().first()
    if not row:
        raise ValueError("Solicitud no encontrada")
    db.execute(
        text(
            "UPDATE solicitudes_credito SET asesor_id = :aid, estado = 'en_proceso', updated_at = now() WHERE id = :sid"
        ),
        {"aid": asesor_uuid, "sid": sol_uuid},
    )
    db.commit()
    return {"id": solicitud_id, "asesor_id": asesor_id, "estado": "en_proceso"}


def asignar_automaticamente(db: Session) -> dict:
    """Asigna solicitudes pendientes a asesores disponibles (balanceo de carga)."""
    pendientes = db.execute(
        text(
            """SELECT id FROM solicitudes_credito
               WHERE estado = 'pendiente' AND asesor_id IS NULL
               ORDER BY created_at ASC"""
        ),
    ).mappings().all()
    if not pendientes:
        return {"asignadas": 0, "mensaje": "No hay solicitudes pendientes"}

    # Obtener asesores con perfil operador/super_operador activos, ordenados por carga ascendente
    asesores = db.execute(
        text(
            """SELECT a.id, a.nombres, a.apellidos,
                      (SELECT COUNT(*) FROM solicitudes_credito s
                       WHERE s.asesor_id = a.id AND s.estado IN ('en_proceso','enviado')) AS carga
                FROM asesores a
                WHERE a.activo = TRUE AND a.perfil IN ('operador', 'super_operador')
                ORDER BY carga ASC"""
        ),
    ).mappings().all()
    if not asesores:
        return {"asignadas": 0, "mensaje": "No hay oficiales de crédito disponibles"}

    asignadas = 0
    for i, sol in enumerate(pendientes):
        asesor = asesores[i % len(asesores)]
        db.execute(
            text(
                "UPDATE solicitudes_credito SET asesor_id = :aid, estado = 'en_proceso', updated_at = now() WHERE id = :sid"
            ),
            {"aid": uuid.UUID(str(asesor["id"])), "sid": sol["id"]},
        )
        asignadas += 1
    db.commit()
    return {"asignadas": asignadas, "mensaje": f"{asignadas} solicitud(es) asignadas a {len(asesores)} asesor(es)"}


def listar_pendientes(db: Session) -> list[dict]:
    """Lista solicitudes sin asignar (pendientes de asignacion)."""
    rows = db.execute(
        text(
            """SELECT s.id, s.numero_expediente, s.monto_solicitado, s.moneda,
                      s.estado, s.created_at, c.nombres, c.apellidos, c.numero_documento
               FROM solicitudes_credito s
               JOIN clientes c ON c.id = s.cliente_id
               WHERE s.asesor_id IS NULL AND s.canal = 'cliente'
               ORDER BY s.created_at DESC"""
        ),
    ).mappings().all()
    return [
        {
            "id": str(r["id"]),
            "numero_expediente": r["numero_expediente"],
            "monto_solicitado": float(r["monto_solicitado"] or 0),
            "moneda": r["moneda"] or "PEN",
            "estado": r["estado"],
            "created_at": r["created_at"].isoformat() if r["created_at"] else None,
            "cliente_nombre": f"{r['nombres']} {r['apellidos']}",
            "cliente_documento": r["numero_documento"],
        }
        for r in rows
    ]


def listar_asignadas(db: Session, asesor_id: str) -> list[dict]:
    """Lista solicitudes asignadas a un asesor especifico."""
    rows = db.execute(
        text(
            """SELECT s.id, s.numero_expediente, s.monto_solicitado, s.monto_aprobado,
                      s.estado, s.created_at, s.asesor_id,
                      c.nombres, c.apellidos,
                      a.nombres AS asesor_nombres, a.apellidos AS asesor_apellidos
                FROM solicitudes_credito s
                JOIN clientes c ON c.id = s.cliente_id
                LEFT JOIN asesores a ON a.id = s.asesor_id
                WHERE s.asesor_id = :asesor
                ORDER BY s.created_at DESC"""
        ),
        {"asesor": asesor_id},
    ).mappings().all()
    return [
        {
            "id": str(r["id"]),
            "numero_expediente": r["numero_expediente"],
            "cliente_nombre": f"{r['nombres']} {r['apellidos']}",
            "monto_solicitado": float(r["monto_solicitado"] or 0),
            "monto_aprobado": float(r["monto_aprobado"] or 0),
            "estado": r["estado"],
            "created_at": r["created_at"].isoformat() if r["created_at"] else None,
            "asesor_id": str(r["asesor_id"]) if r["asesor_id"] else None,
            "asesor_nombre": f"{r['asesor_nombres']} {r['asesor_apellidos']}".strip() if r["asesor_id"] else None,
        }
        for r in rows
    ]


def listar_por_cliente(db: Session, cliente_id: str) -> list[dict]:
    """Solicitudes del cliente, recientes primero."""
    rows = db.execute(
        text(
            """SELECT s.id, s.numero_expediente, s.monto_solicitado, s.moneda,
                      s.estado, s.created_at
               FROM solicitudes_credito s
               WHERE s.cliente_id = :cli
               ORDER BY s.created_at DESC"""
        ),
        {"cli": cliente_id},
    ).mappings().all()
    return [
        {
            "id": str(r["id"]),
            "numero_expediente": r["numero_expediente"],
            "monto_solicitado": float(r["monto_solicitado"] or 0),
            "moneda": r["moneda"] or "PEN",
            "estado": r["estado"],
            "created_at": r["created_at"].isoformat() if r["created_at"] else None,
        }
        for r in rows
    ]


def desembolsar(
    db: Session,
    solicitud_id: str,
    asesor_id: str = "",
    cuerpo_notificacion: str | None = None,
) -> dict:
    """Desembolsa un credito aprobado: crea el credito (cr_creditos), genera
    cronograma de pagos (cr_cronograma_pagos) y actualiza estado a 'desembolsado'.
    asesor_id es obligatorio solo cuando lo invoca el core (admin / supervisor);
    desde app cliente se omite.
    cuerpo_notificacion permite personalizar el mensaje al cliente."""

    from datetime import date as _date

    row = db.execute(
        text("""
            SELECT s.id, s.cliente_id, s.monto_aprobado, s.plazo_meses,
                   s.tea_referencial, s.numero_expediente, s.estado,
                   c.nombres, c.apellidos
            FROM solicitudes_credito s
            JOIN clientes c ON c.id = s.cliente_id
            WHERE s.id = :sid
        """),
        {"sid": solicitud_id},
    ).mappings().first()
    if not row:
        raise ValueError("Solicitud no encontrada")
    if row["estado"] != "aprobado":
        raise ValueError(
            f"La solicitud debe estar 'aprobado' para desembolsar, esta '{row['estado']}'"
        )

    monto = float(row["monto_aprobado"] or 0)
    if monto <= 0:
        raise ValueError("La solicitud debe tener un monto aprobado valido")

    plazo = row["plazo_meses"] or 12
    tea_decimal = float(row["tea_referencial"] or 15) / 100.0  # default 15 % TEA

    cod_cuenta = f"CFV-{row['numero_expediente']}"
    hoje = _date.today()

    # --- 1. Insertar en cr_creditos ---
    credito_id = str(uuid.uuid4())
    db.execute(
        text("""
            INSERT INTO cr_creditos
                (id, cod_cuenta_credito, cliente_id, producto, monto_desembolsado,
                 saldo_capital, saldo_total, dias_mora, calificacion_interna, estado,
                 fecha_desembolso, tea, cuotas_total, cuotas_pagadas, sync_at)
            VALUES
                (:id, :cod, :cliente_id, :producto, :monto,
                 :saldo, :saldo, 0, 'normal', 'activo',
                 :fecha, :tea, :cuotas, 0, now())
        """),
        {
            "id": credito_id,
            "cod": cod_cuenta,
            "cliente_id": str(row["cliente_id"]),
            "producto": "Credito Personal",
            "monto": monto,
            "saldo": monto,
            "fecha": hoje,
            "tea": round(tea_decimal * 100, 2),
            "cuotas": plazo,
        },
    )

    # --- 2. Generar cronograma de pagos (sistema frances - cuota fija) ---
    r = (1 + tea_decimal) ** (1 / 12) - 1  # tasa mensual efectiva

    if r > 0 and plazo > 0:
        cuota_mensual = monto * r * (1 + r) ** plazo / ((1 + r) ** plazo - 1)
    else:
        cuota_mensual = monto / max(plazo, 1)

    cuota_mensual = round(cuota_mensual, 2)
    saldo_restante = monto

    for cuota_nro in range(1, plazo + 1):
        interes = round(saldo_restante * r, 2) if r > 0 else 0

        if cuota_nro == plazo:
            capital = round(saldo_restante, 2)
            cuota_calc = round(capital + interes, 2)
        else:
            capital = round(cuota_mensual - interes, 2)
            cuota_calc = cuota_mensual

        saldo_restante = round(saldo_restante - capital, 2)

        # fecha de vencimiento = dia del desembolso + N meses
        raw_month = hoje.month - 1 + cuota_nro
        venc_year = hoje.year + raw_month // 12
        venc_month = (raw_month % 12) + 1
        venc_day = min(hoje.day, 28)
        try:
            fecha_venc = _date(venc_year, venc_month, venc_day)
        except ValueError:
            fecha_venc = _date(venc_year, venc_month, 1)

        db.execute(
            text("""
                INSERT INTO cr_cronograma_pagos
                    (id, cod_cuenta_credito, nro_cuota, fecha_vencimiento,
                     monto_cuota, monto_capital, monto_interes, saldo,
                     estado_cuota, sync_at)
                VALUES
                    (:id, :cod, :nro, :fecha,
                     :monto_cuota, :capital, :interes, :saldo,
                     'pendiente', now())
            """),
            {
                "id": str(uuid.uuid4()),
                "cod": cod_cuenta,
                "nro": cuota_nro,
                "fecha": fecha_venc,
                "monto_cuota": cuota_calc,
                "capital": capital,
                "interes": interes,
                "saldo": max(saldo_restante, 0),
            },
        )

    # --- 3. Actualizar estado a 'desembolsado' + notificacion ---
    titulo_feliz = "¡Crédito desembolsado!"
    return actualizar_estado(
        db, solicitud_id, "desembolsado", asesor_id,
        monto_aprobado=monto,
        titulo_notificacion=titulo_feliz,
        cuerpo_notificacion=cuerpo_notificacion,
    )


def obtener_por_id(db: Session, solicitud_id: str) -> dict | None:
    """Devuelve detalle de una solicitud por su ID."""
    row = db.execute(
        text(
            """SELECT s.id, s.numero_expediente, s.monto_solicitado, s.monto_aprobado,
                      s.plazo_meses, s.moneda, s.tipo_cuota, s.garantia,
                      s.destino_credito, s.estado, s.motivo_rechazo,
                      s.condicion_adicional, s.created_at, s.updated_at,
                      c.nombres, c.apellidos
               FROM solicitudes_credito s
               JOIN clientes c ON c.id = s.cliente_id
               WHERE s.id = :sid"""
        ),
        {"sid": solicitud_id},
    ).mappings().first()
    if not row:
        return None
    return {
        "id": str(row["id"]),
        "numero_expediente": row["numero_expediente"],
        "cliente_nombre": f"{row['nombres']} {row['apellidos']}",
        "monto_solicitado": float(row["monto_solicitado"] or 0),
        "monto_aprobado": float(row["monto_aprobado"]) if row["monto_aprobado"] else None,
        "plazo_meses": row["plazo_meses"] or 0,
        "moneda": row["moneda"] or "PEN",
        "tipo_cuota": row["tipo_cuota"] or "mensual",
        "garantia": row["garantia"] or "sin_garantia",
        "destino_credito": row["destino_credito"],
        "estado": row["estado"] or "",
        "motivo_rechazo": row["motivo_rechazo"],
        "condicion_adicional": row["condicion_adicional"],
        "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        "updated_at": row["updated_at"].isoformat() if row["updated_at"] else None,
    }
