"""Backups router — backup/restore."""
from __future__ import annotations

import json
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, HTTPException

from autodm.config import DATA_DIR
from autodm.db.session import SessionLocal
from autodm.db.models import Setting

router = APIRouter()


@router.post("/backups")
def create_backup():
    from autodm.config import DATABASE_URL

    # parse sqlite path
    url = DATABASE_URL
    if not url.startswith("sqlite:///"):
        raise HTTPException(400, "unsupported database URL")
    db_path = Path(url.replace("sqlite:///", ""))
    if not db_path.exists():
        raise HTTPException(404, "database not found")
    backup_dir = DATA_DIR / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_path = backup_dir / f"autodm-{timestamp}.db"
    shutil.copy2(str(db_path), str(backup_path))
    return {"backup": str(backup_path), "timestamp": timestamp}


@router.get("/backups")
def list_backups():
    backup_dir = DATA_DIR / "backups"
    if not backup_dir.exists():
        return {"backups": []}
    files = sorted(backup_dir.glob("*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
    return {"backups": [{"path": str(f), "size": f.stat().st_size, "modified": f.stat().st_mtime} for f in files]}


@router.post("/backups/restore")
def restore_backup(body: dict):
    from autodm.config import DATABASE_URL

    backup_path = body.get("path")
    if not backup_path:
        raise HTTPException(422, "path required")
    src = Path(backup_path)
    if not src.exists():
        raise HTTPException(404, "backup not found")
    url = DATABASE_URL
    db_path = Path(url.replace("sqlite:///", ""))
    shutil.copy2(str(src), str(db_path))
    return {"status": "restored", "path": str(src)}


@router.get("/settings")
def list_settings():
    with SessionLocal() as db:
        settings = db.query(Setting).all()
        return {"settings": {s.key: s.value for s in settings}}


@router.put("/settings/{key}")
def set_setting(key: str, body: dict):
    with SessionLocal() as db:
        s = db.get(Setting, key)
        if not s:
            s = Setting(key=key, value=body.get("value"))
            db.add(s)
        else:
            s.value = body.get("value")
        db.commit()
        return {"key": key, "value": body.get("value")}
