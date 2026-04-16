from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api.routes import router as api_router
from .core.config import settings
from .core.logging import setup_logging
from .db.database import init_db

setup_logging(settings.log_level)

app = FastAPI(title="Secure Smart Parking API", version="1.0.0")


@app.on_event("startup")
def on_startup() -> None:
    init_db()


app.include_router(api_router)

if settings.cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

ROOT_DIR = Path(__file__).resolve().parents[2]
DASHBOARD_DIR = ROOT_DIR / "dashboard"
if DASHBOARD_DIR.exists():
    app.mount("/dashboard", StaticFiles(directory=str(DASHBOARD_DIR), html=True), name="dashboard")


@app.get("/")
def root() -> dict:
    return {"status": "ok", "dashboard": "/dashboard"}
