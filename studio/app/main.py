"""FastAPI application entrypoint for The Fifth View Studio (localhost only)."""

from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.db import init_db
from app.web.routes import router as web_router


ALLOWED_HOSTS = {"127.0.0.1", "localhost", "127.0.0.1:8420", "localhost:8420", "testserver"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    init_db(settings.studio_db_path)
    yield


app = FastAPI(title="The Fifth View Studio", version="1.0.0", lifespan=lifespan)

static_dir = Path(__file__).resolve().parents[1] / "static"
static_dir.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


@app.middleware("http")
async def localhost_origin_guard(request: Request, call_next):
    host = request.headers.get("host", "")
    if host and host not in ALLOWED_HOSTS:
        return JSONResponse({"detail": "Forbidden host"}, status_code=403)
    if request.method in ("POST", "PUT", "DELETE", "PATCH"):
        origin = request.headers.get("origin")
        if origin and not origin.startswith(("http://127.0.0.1", "http://localhost")):
            return JSONResponse({"detail": "Cross-origin state mutation blocked"}, status_code=403)
    return await call_next(request)


app.include_router(web_router)
