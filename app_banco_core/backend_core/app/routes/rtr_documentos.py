import os
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, UploadFile, File, Form
from pydantic import BaseModel
from typing import Optional
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.core.cfg_database import get_db
from app.core.cfg_auth import get_current_asesor, get_asesor_id_or_403

router = APIRouter()

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "uploads", "documentos")


class DocumentoOut(BaseModel):
    id: str
    solicitud_id: str
    tipo_documento: str
    storage_url: Optional[str] = None
    tamanio_kb: Optional[int] = None
    nitidez_score: Optional[float] = None


class DocumentoUploadIn(BaseModel):
    tipo_documento: str
    nitidez_score: Optional[float] = None


@router.post("/{solicitud_id}/upload", response_model=DocumentoOut)
def subir_documento(
    solicitud_id: str,
    tipo_documento: str = Form(...),
    nitidez_score: Optional[float] = Form(None),
    archivo: UploadFile = File(None),
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_asesor_id_or_403),
):
    doc_id = str(uuid.uuid4())
    storage_url = None
    tamanio_kb = None

    if archivo and archivo.filename:
        sol_dir = os.path.join(UPLOAD_DIR, solicitud_id)
        os.makedirs(sol_dir, exist_ok=True)
        ext = os.path.splitext(archivo.filename)[1] or ".jpg"
        filename = f"{tipo_documento}{ext}"
        filepath = os.path.join(sol_dir, filename)
        content = archivo.file.read()
        tamanio_kb = len(content) // 1024
        with open(filepath, "wb") as f:
            f.write(content)
        storage_url = f"documentos/{solicitud_id}/{filename}"

    db.execute(
        text(
            """INSERT INTO solicitudes_documentos
                 (id, solicitud_id, tipo_documento, storage_url, tamanio_kb, nitidez_score)
               VALUES (:id, :sol, :tipo, :url, :kb, :nitidez)"""
        ),
        {
            "id": doc_id,
            "sol": solicitud_id,
            "tipo": tipo_documento,
            "url": storage_url,
            "kb": tamanio_kb,
            "nitidez": nitidez_score,
        },
    )
    db.commit()

    return DocumentoOut(
        id=doc_id,
        solicitud_id=solicitud_id,
        tipo_documento=tipo_documento,
        storage_url=storage_url,
        tamanio_kb=tamanio_kb,
        nitidez_score=nitidez_score,
    )


@router.get("/{solicitud_id}/documentos", response_model=list[DocumentoOut])
def listar_documentos(
    solicitud_id: str,
    db: Session = Depends(get_db),
    asesor: dict = Depends(get_current_asesor),
):
    rows = db.execute(
        text(
            """SELECT id, solicitud_id, tipo_documento, storage_url, tamanio_kb, nitidez_score
               FROM solicitudes_documentos
               WHERE solicitud_id = :sol
               ORDER BY created_at"""
        ),
        {"sol": solicitud_id},
    ).mappings().all()
    return [
        DocumentoOut(
            id=str(r["id"]),
            solicitud_id=str(r["solicitud_id"]),
            tipo_documento=r["tipo_documento"],
            storage_url=r["storage_url"],
            tamanio_kb=r["tamanio_kb"],
            nitidez_score=float(r["nitidez_score"]) if r["nitidez_score"] else None,
        )
        for r in rows
    ]
