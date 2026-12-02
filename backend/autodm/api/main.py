"""FastAPI application — AutoDM."""
from __future__ import annotations

import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError

from autodm.config import FRONTEND_DIST, APP_VERSION
from autodm.db.session import init_db
from autodm.services.engine import EngineError

app = FastAPI(title="AutoDM API", version=APP_VERSION, description="Automatic Dungeon Master — local-first D&D 5e application")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:4200", "http://localhost:4200", "http://127.0.0.1:8123", "http://localhost:8123"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup():
    init_db()


@app.exception_handler(EngineError)
async def engine_error_handler(request: Request, exc: EngineError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.code, "message": exc.message, "details": exc.details, "request_id": str(uuid.uuid4())},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"code": "validation_error", "message": "request validation failed", "details": exc.errors(), "request_id": str(uuid.uuid4())},
    )


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception):
    import traceback

    traceback.print_exc()
    return JSONResponse(
        status_code=500,
        content={"code": "internal_error", "message": "internal server error", "details": {}, "request_id": str(uuid.uuid4())},
    )


@app.get("/api/v1/health")
def health():
    from autodm.db.session import SessionLocal

    try:
        with SessionLocal() as db:
            from sqlalchemy import text

            db.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception as e:
        db_status = f"error: {e}"
    return {
        "status": "ok" if db_status == "ok" else "degraded",
        "database": db_status,
        "version": APP_VERSION,
        "ruleset_id": "srd-5.1",
        "timestamp": time.time(),
    }


from autodm.api.routers import rulesets, content, characters, parties, campaigns, adventures, sessions, backups

app.include_router(rulesets.router, prefix="/api/v1", tags=["rulesets"])
app.include_router(content.router, prefix="/api/v1", tags=["content"])
app.include_router(characters.router, prefix="/api/v1", tags=["characters"])
app.include_router(parties.router, prefix="/api/v1", tags=["parties"])
app.include_router(campaigns.router, prefix="/api/v1", tags=["campaigns"])
app.include_router(adventures.router, prefix="/api/v1", tags=["adventures"])
app.include_router(sessions.router, prefix="/api/v1", tags=["sessions"])
app.include_router(backups.router, prefix="/api/v1", tags=["backups"])


# Production SPA serving
if FRONTEND_DIST.exists():
    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa_fallback(full_path: str):
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(str(candidate))
        index = FRONTEND_DIST / "index.html"
        if index.exists():
            return FileResponse(str(index))
        return Response(status_code=404)
