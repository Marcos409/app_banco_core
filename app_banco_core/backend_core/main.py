import os
import logging
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.routes import (
    rtr_auth, rtr_cartera, rtr_ficha, rtr_cobranza, rtr_preeval, rtr_buro,
    rtr_solicitudes, rtr_reportes, rtr_alertas, rtr_campanas, rtr_sync,
    rtr_cliente, rtr_documentos, rtr_asesores, rtr_admin,
)
from app.core.cfg_database import get_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

app = FastAPI(
    title="Financiera Confianza — App Fuerza de Ventas",
    description="Capa operacional de canales moviles: fuerza de ventas en campo "
                "y app de clientes. Alimenta al core bd_core_financiero.",
    version="1.0.0",
)

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads", "documentos")
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads/documentos", StaticFiles(directory=UPLOAD_DIR), name="documentos")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # apps moviles (Flutter / Android) — ajustar en produccion
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(rtr_auth.router,    prefix="/auth",     tags=["Auth"])
app.include_router(rtr_cartera.router, prefix="/cartera",  tags=["Cartera"])
app.include_router(rtr_ficha.router,   prefix="/clientes", tags=["Ficha"])
app.include_router(rtr_cobranza.router, prefix="/cobranza", tags=["Cobranza"])
app.include_router(rtr_preeval.router, prefix="/pre-evaluar", tags=["PreEvaluacion"])
app.include_router(rtr_buro.router,    prefix="/buro",      tags=["Buro"])
app.include_router(rtr_solicitudes.router, prefix="/solicitudes", tags=["Solicitudes"])
app.include_router(rtr_reportes.router, prefix="/reportes", tags=["Reportes"])
app.include_router(rtr_alertas.router, prefix="/alertas", tags=["Alertas"])
app.include_router(rtr_campanas.router, prefix="/campanas", tags=["Campanas"])
app.include_router(rtr_sync.router, prefix="/sync", tags=["Sync (Puente al Core)"])
app.include_router(rtr_documentos.router, prefix="/documentos", tags=["Documentos"])

# App de clientes (appbanco / Flutter clientes) — login DNI + productos
app.include_router(rtr_cliente.router, prefix="/cliente", tags=["Cliente (App)"])

# Asesores / oficiales de crédito
app.include_router(rtr_asesores.router, prefix="/asesores", tags=["Asesores"])

# Admin / gestión de usuarios
app.include_router(rtr_admin.router, tags=["Admin"])

@app.get("/")
def root():
    return {"sistema": "Financiera Confianza — App Fuerza de Ventas", "version": "1.0.0", "status": "ok"}

@app.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {e}"
    return {
        "sistema": "Financiera Confianza — App Fuerza de Ventas",
        "version": "1.0.0",
        "database": db_status,
        "status": "ok" if db_status == "connected" else "degraded",
    }
