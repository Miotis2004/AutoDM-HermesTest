"""Characters router."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from autodm.db.session import SessionLocal
from autodm.db.models import Character, Ruleset
from autodm.domain.rules import derived_stats, validate_scores, CLASSES, RACES

router = APIRouter()


class CharacterCreate(BaseModel):
    name: str
    race: str = "human"
    klass: str = "fighter"
    level: int = 1
    scores: dict = {"str": 15, "dex": 12, "con": 14, "int": 10, "wis": 12, "cha": 10}
    scoring_method: str = "standard_array"
    background: str | None = None
    ruleset_id: str = "srd-5.1"
    proficiencies: list[str] = []
    equipment: list[dict] = []
    inventory: list[dict] = []
    features: list[str] = []
    languages: list[str] = []
    currency: dict = {"cp": 0, "sp": 0, "ep": 0, "gp": 10, "pp": 0}


class CharacterUpdate(BaseModel):
    name: str | None = None
    race: str | None = None
    klass: str | None = None
    level: int | None = None
    scores: dict | None = None
    background: str | None = None
    proficiencies: list[str] | None = None
    equipment: list[dict] | None = None
    inventory: list[dict] | None = None
    features: list[str] | None = None
    languages: list[str] | None = None
    currency: dict | None = None
    spells_known: list[dict] | None = None
    conditions: list[str] | None = None


@router.get("/characters")
def list_characters():
    with SessionLocal() as db:
        characters = db.query(Character).order_by(Character.name).all()
        return {"characters": [_character_view(c) for c in characters]}


@router.post("/characters")
def create_character(body: CharacterCreate):
    with SessionLocal() as db:
        validation = validate_scores(body.scores, body.scoring_method)
        if not validation["valid"]:
            raise HTTPException(422, "; ".join(validation["errors"]))
        if body.race not in RACES:
            raise HTTPException(422, f"unknown race {body.race!r}")
        if body.klass not in CLASSES:
            raise HTTPException(422, f"unknown class {body.klass!r}")
        character = Character(
            name=body.name,
            race=body.race,
            klass=body.klass,
            level=body.level,
            scores=body.scores,
            background=body.background,
            ruleset_id=body.ruleset_id,
            proficiencies=body.proficiencies,
            equipment=body.equipment,
            inventory=body.inventory,
            features=body.features,
            languages=body.languages,
            currency=body.currency,
            xp=0,
        )
        derived = derived_stats(character)
        character.ac = derived["ac"]
        character.max_hp = derived["max_hp"]
        character.spell_save_dc = derived["spell_save_dc"]
        character.spell_attack_bonus = derived["spell_attack"]
        db.add(character)
        db.commit()
        db.refresh(character)
        return {"id": character.id, "status": "created", "character": _character_view(character)}


@router.get("/characters/{character_id}")
def get_character(character_id: str):
    with SessionLocal() as db:
        c = db.get(Character, character_id)
        if not c:
            raise HTTPException(404, "not found")
        return _character_view(c)


@router.put("/characters/{character_id}")
def update_character(character_id: str, body: CharacterUpdate):
    with SessionLocal() as db:
        c = db.get(Character, character_id)
        if not c:
            raise HTTPException(404, "not found")
        for field, value in body.dict(exclude_unset=True).items():
            setattr(c, field, value)
        derived = derived_stats(c)
        c.ac = derived["ac"]
        c.max_hp = derived["max_hp"]
        c.spell_save_dc = derived["spell_save_dc"]
        c.spell_attack_bonus = derived["spell_attack"]
        db.commit()
        db.refresh(c)
        return _character_view(c)


@router.delete("/characters/{character_id}")
def delete_character(character_id: str):
    with SessionLocal() as db:
        c = db.get(Character, character_id)
        if not c:
            raise HTTPException(404, "not found")
        db.delete(c)
        db.commit()
        return {"status": "deleted"}


def _character_view(c) -> dict:
    derived = derived_stats(c)
    return {
        "id": c.id,
        "name": c.name,
        "race": c.race,
        "klass": c.klass,
        "level": c.level,
        "xp": c.xp or 0,
        "background": c.background,
        "ruleset_id": c.ruleset_id,
        "scores": c.scores,
        "modifiers": derived["modifiers"],
        "ac": derived["ac"],
        "max_hp": derived["max_hp"],
        "hit_die": derived["hit_die"],
        "speed": derived["speed"],
        "proficiency_bonus": derived["proficiency_bonus"],
        "spell_save_dc": derived["spell_save_dc"],
        "spell_attack_bonus": derived["spell_attack"],
        "spell_slots": derived["spell_slots"],
        "passive_perception": derived["passive_perception"],
        "size": derived["size"],
        "languages": derived["languages"],
        "senses": derived["senses"],
        "proficiencies": c.proficiencies or [],
        "equipment": c.equipment or [],
        "inventory": c.inventory or [],
        "features": c.features or [],
        "spells_known": c.spells_known or [],
        "conditions": c.conditions or [],
        "temp_hp": c.temp_hp or 0,
        "concentration_spell": c.concentration_spell,
        "death_saves": c.death_saves or {},
        "currency": c.currency or {},
        "temp_hp": c.temp_hp or 0,
    }
