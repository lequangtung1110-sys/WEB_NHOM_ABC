"""Entrypoint ứng dụng FastAPI theo kiến trúc MVC."""

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.controllers import (
    auth_controller,
    booking_controller,
    management_controller,
)
from app.core.config import settings
from app.core.database import SessionLocal
from app.services.scheduler_service import execute_background_tasks

VIEWS_DIR = Path(__file__).resolve().parent / "views"
STATIC_DIR = VIEWS_DIR / "static"


async def auto_scheduler_loop():
    while True:
        await asyncio.sleep(60)
        db = SessionLocal()
        try:
            execute_background_tasks(db)
        except Exception:
            db.rollback()
        finally:
            db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(auto_scheduler_loop())
    yield
    task.cancel()


app = FastAPI(title=settings.APP_TITLE, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

app.include_router(auth_controller.router)
app.include_router(booking_controller.router)
app.include_router(management_controller.router)


@app.get("/")
def serve_frontend():
    return FileResponse(VIEWS_DIR / "index.html")


@app.get("/login")
def serve_login_page():
    return FileResponse(VIEWS_DIR / "login.html")


@app.get("/register")
def serve_register_page():
    return FileResponse(VIEWS_DIR / "register.html")
