"""Content router — search/create/import."""
from __future__ import annotations

from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel

from autodm.db.session import SessionLocal
from autodm.db.models import ContentRecord
from autodm.services.content_import import import_records, validate_content_record

router = APIRouter()


class ContentCreate(BaseModel):
    id: str | None = None
    kind: str
    name: str
    ruleset_id: str = "srd-5.1"
    source: str = "homebrew"
    license: str = "CC BY 4.0"
    tags: list[str] = []
    description: str = ""
    mechanics: dict = {}


@router.get("/content")
def list_content(
    kind: str | None = None,
    ruleset_id: str | None = None,
    q: str | None = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
):
    with SessionLocal() as db:
        query = db.query(ContentRecord)
        if kind:
            query = query.filter(ContentRecord.kind == kind)
        if ruleset_id:
            query = query.filter(ContentRecord.ruleset_id == ruleset_id)
        if q:
            like = f"%{q}%"
            query = query.filter((ContentRecord.name.ilike(like)) | (ContentRecord.description.ilike(like)))
        total = query.count()
        records = query.order_by(ContentRecord.kind, ContentRecord.name).offset(offset).limit(limit).all()
        return {
            "total": total,
            "items": [
                {
                    "id": r.id,
                    "kind": r.kind,
                    "name": r.name,
                    "ruleset_id": r.ruleset_id,
                    "source": r.source,
                    "license": r.license,
                    "tags": r.tags or [],
                    "description": r.description,
                    "revision": r.revision,
                    "mechanics": r.mechanics,
                }
                for r in records
            ],
        }


@router.get("/content/{record_id}")
def get_content(record_id: str):
    with SessionLocal() as db:
        r = db.get(ContentRecord, record_id)
        if not r:
            raise HTTPException(404, "not found")
        return {
            "id": r.id,
            "kind": r.kind,
            "name": r.name,
            "ruleset_id": r.ruleset_id,
            "source": r.source,
            "source_version": r.source_version,
            "license": r.license,
            "tags": r.tags or [],
            "description": r.description,
            "mechanics": r.mechanics,
            "revision": r.revision,
        }


@router.post("/content")
def create_content(body: ContentCreate):
    with SessionLocal() as db:
        import uuid

        record_id = body.id or f"homebrew-{uuid.uuid4().hex[:8]}"
        rec = {
            "id": record_id,
            "kind": body.kind,
            "name": body.name,
            "ruleset_id": body.ruleset_id,
            "source": body.source,
            "license": body.license,
            "tags": body.tags,
            "description": body.description,
            "mechanics": body.mechanics,
        }
        validation = validate_content_record(rec)
        if not validation["valid"]:
            raise HTTPException(422, "; ".join(validation["errors"]))
        if db.get(ContentRecord, record_id):
            raise HTTPException(409, "id already exists")
        db.add(ContentRecord(**rec, revision=1))
        db.commit()
        return {"id": record_id, "status": "created"}


@router.post("/content/import")
def import_content(body: dict):
    records = body.get("records", [])
    if not isinstance(records, list):
        raise HTTPException(422, "records must be a list")
    with SessionLocal() as db:
        result = import_records(db, records, replace=body.get("replace", False))
        return result
