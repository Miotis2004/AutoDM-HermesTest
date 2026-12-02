"""Application configuration."""
from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("AUTODM_DATA_DIR", PROJECT_ROOT / "data"))
DATABASE_URL = os.environ.get("AUTODM_DATABASE_URL", f"sqlite:///{DATA_DIR / 'autodm.db'}")
FRONTEND_DIST = Path(os.environ.get("AUTODM_FRONTEND_DIST", PROJECT_ROOT / "frontend" / "dist" / "frontend" / "browser"))

APP_VERSION = "0.1.0"
RULESET_ID = "srd-5.1"
