"""Rulesets router."""
from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import func, select

from autodm.db.session import SessionLocal
from autodm.db.models import Ruleset, ContentRecord

router = APIRouter()


@router.get("/rulesets")
def list_rulesets():
    with SessionLocal() as db:
        rulesets = db.query(Ruleset).all()
        out = []
        for r in rulesets:
            counts = {}
            for kind in db.query(ContentRecord.kind, func.count(ContentRecord.id)).filter(ContentRecord.ruleset_id == r.id).group_by(ContentRecord.kind).all():
                counts[kind[0]] = kind[1]
            out.append({
                "id": r.id,
                "name": r.name,
                "version": r.version,
                "license": r.license,
                "description": r.description,
                "content_counts": counts,
                "total_records": sum(counts.values()),
            })
        return {"rulesets": out}
