"""Content import — validate and commit content bundles."""
from __future__ import annotations

import json

from autodm.db.session import Base

VALID_KINDS = {
    "race", "class", "background", "feat", "skill", "weapon", "armor", "item",
    "spell", "monster", "npc", "condition", "trap", "treasure", "other",
}


def validate_content_record(record: dict) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(record, dict):
        return {"valid": False, "errors": ["record must be an object"], "warnings": []}
    for field in ("id", "kind", "name", "ruleset_id"):
        if not record.get(field):
            errors.append(f"missing {field}")
    kind = record.get("kind")
    if kind and kind not in VALID_KINDS:
        errors.append(f"unknown kind {kind!r}")
    if not isinstance(record.get("mechanics", {}), dict):
        errors.append("mechanics must be an object")
    return {"valid": not errors, "errors": errors, "warnings": warnings}


def import_records(db, records: list[dict], replace: bool = False) -> dict:
    from autodm.db import models

    results = {"imported": 0, "rejected": 0, "errors": []}
    for rec in records:
        validation = validate_content_record(rec)
        if not validation["valid"]:
            results["rejected"] += 1
            results["errors"].append({"id": rec.get("id"), "errors": validation["errors"]})
            continue
        existing = db.get(models.ContentRecord, rec["id"])
        if existing and not replace:
            existing.kind = rec["kind"]
            existing.name = rec["name"]
            existing.source = rec.get("source", existing.source)
            existing.source_version = rec.get("source_version", existing.source_version)
            existing.license = rec.get("license", existing.license)
            existing.tags = rec.get("tags", [])
            existing.description = rec.get("description", "")
            existing.mechanics = rec.get("mechanics", {})
            existing.revision = (existing.revision or 1) + 1
        elif not existing:
            db.add(models.ContentRecord(
                id=rec["id"],
                ruleset_id=rec.get("ruleset_id", "srd-5.1"),
                kind=rec["kind"],
                name=rec["name"],
                source=rec.get("source", "imported"),
                source_version=rec.get("source_version", ""),
                license=rec.get("license", "CC BY 4.0"),
                tags=rec.get("tags", []),
                description=rec.get("description", ""),
                mechanics=rec.get("mechanics", {}),
                revision=1,
            ))
        results["imported"] += 1
    db.commit()
    return results
