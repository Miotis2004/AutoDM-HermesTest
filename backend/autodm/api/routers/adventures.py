"""Adventures router — validate, import, revisions."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from autodm.db.session import SessionLocal
from autodm.db.models import Adventure, AdventureRevision
from autodm.domain.adventure import validate_structure, definition_hash, SCHEMA_VERSION

router = APIRouter()


class AdventureImport(BaseModel):
    definition: dict
    source: str = "imported"


@router.get("/adventures")
def list_adventures():
    with SessionLocal() as db:
        adventures = db.query(Adventure).order_by(Adventure.title).all()
        return {"adventures": [_adventure_view(a) for a in adventures]}


@router.post("/adventures/validate")
def validate_adventure(body: dict):
    definition = body.get("definition", body)
    return validate_structure(definition)


@router.post("/adventures")
def import_adventure(body: AdventureImport):
    definition = body.definition
    validation = validate_structure(definition)
    if not validation["valid"]:
        raise HTTPException(422, "; ".join(validation["errors"]))
    definition_hash_value = definition_hash(definition)
    with SessionLocal() as db:
        existing = db.get(Adventure, definition.get("id"))
        if existing:
            # revision bump
            new_revision = existing.revision + 1
            db.add(AdventureRevision(adventure_id=existing.id, revision=existing.revision, definition=existing.definition, definition_hash=existing.definition_hash))
            existing.revision = new_revision
            existing.definition = definition
            existing.definition_hash = definition_hash_value
            existing.title = definition.get("title", existing.title)
            existing.schema_version = definition.get("schema_version", SCHEMA_VERSION)
            existing.ruleset_id = definition.get("ruleset_id", existing.ruleset_id)
            db.commit()
            return {"id": existing.id, "status": "updated", "revision": new_revision}
        adventure = Adventure(
            id=definition["id"],
            title=definition.get("title", "Untitled"),
            schema_version=definition.get("schema_version", SCHEMA_VERSION),
            ruleset_id=definition.get("ruleset_id", "srd-5.1"),
            source=body.source,
            revision=1,
            definition=definition,
            definition_hash=definition_hash_value,
        )
        db.add(adventure)
        db.add(AdventureRevision(adventure_id=adventure.id, revision=1, definition=definition, definition_hash=definition_hash_value))
        db.commit()
        return {"id": adventure.id, "status": "created", "revision": 1}


@router.get("/adventures/{adventure_id}")
def get_adventure(adventure_id: str, revision: int | None = None):
    with SessionLocal() as db:
        a = db.get(Adventure, adventure_id)
        if not a:
            raise HTTPException(404, "not found")
        if revision is not None and revision != a.revision:
            rev = db.query(AdventureRevision).filter(AdventureRevision.adventure_id == a.id, AdventureRevision.revision == revision).first()
            if not rev:
                raise HTTPException(404, "revision not found")
            return {"id": a.id, "title": rev.definition.get("title", a.title), "revision": revision, "definition": rev.definition, "schema_version": a.schema_version, "ruleset_id": a.ruleset_id}
        return {"id": a.id, "title": a.title, "revision": a.revision, "definition": a.definition, "schema_version": a.schema_version, "ruleset_id": a.ruleset_id}


@router.get("/adventures/{adventure_id}/revisions")
def list_revisions(adventure_id: str):
    with SessionLocal() as db:
        a = db.get(Adventure, adventure_id)
        if not a:
            raise HTTPException(404, "not found")
        revs = db.query(AdventureRevision).filter(AdventureRevision.adventure_id == a.id).order_by(AdventureRevision.revision.asc()).all()
        return {"revisions": [{"revision": r.revision, "definition_hash": r.definition_hash, "title": r.definition.get("title")} for r in revs]}


@router.get("/adventures/{adventure_id}/export")
def export_adventure(adventure_id: str, revision: int | None = None):
    with SessionLocal() as db:
        a = db.get(Adventure, adventure_id)
        if not a:
            raise HTTPException(404, "not found")
        if revision is not None and revision != a.revision:
            rev = db.query(AdventureRevision).filter(AdventureRevision.adventure_id == a.id, AdventureRevision.revision == revision).first()
            if not rev:
                raise HTTPException(404, "revision not found")
            return rev.definition
        return a.definition


def _adventure_view(a) -> dict:
    return {
        "id": a.id,
        "title": a.title,
        "schema_version": a.schema_version,
        "ruleset_id": a.ruleset_id,
        "source": a.source,
        "revision": a.revision,
        "definition_hash": a.definition_hash,
        "node_count": len(a.definition.get("nodes", [])) if isinstance(a.definition, dict) else 0,
    }
