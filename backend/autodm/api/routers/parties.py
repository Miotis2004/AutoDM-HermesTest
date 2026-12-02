"""Parties router."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from autodm.db.session import SessionLocal
from autodm.db.models import Party, PartyMember

router = APIRouter()


class PartyCreate(BaseModel):
    name: str
    description: str = ""
    member_ids: list[str] = []


class PartyUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    member_ids: list[str] | None = None


@router.get("/parties")
def list_parties():
    with SessionLocal() as db:
        parties = db.query(Party).all()
        return {"parties": [_party_view(db, p) for p in parties]}


@router.post("/parties")
def create_party(body: PartyCreate):
    with SessionLocal() as db:
        party = Party(name=body.name, description=body.description)
        db.add(party)
        db.flush()
        for i, cid in enumerate(body.member_ids):
            db.add(PartyMember(party_id=party.id, character_id=cid, position=i))
        db.commit()
        db.refresh(party)
        return _party_view(db, party)


@router.get("/parties/{party_id}")
def get_party(party_id: str):
    with SessionLocal() as db:
        p = db.get(Party, party_id)
        if not p:
            raise HTTPException(404, "not found")
        return _party_view(db, p)


@router.put("/parties/{party_id}")
def update_party(party_id: str, body: PartyUpdate):
    with SessionLocal() as db:
        p = db.get(Party, party_id)
        if not p:
            raise HTTPException(404, "not found")
        if body.name is not None:
            p.name = body.name
        if body.description is not None:
            p.description = body.description
        if body.member_ids is not None:
            for m in list(p.members):
                db.delete(m)
            db.flush()
            for i, cid in enumerate(body.member_ids):
                db.add(PartyMember(party_id=p.id, character_id=cid, position=i))
        db.commit()
        db.refresh(p)
        return _party_view(db, p)


@router.delete("/parties/{party_id}")
def delete_party(party_id: str):
    with SessionLocal() as db:
        p = db.get(Party, party_id)
        if not p:
            raise HTTPException(404, "not found")
        db.delete(p)
        db.commit()
        return {"status": "deleted"}


def _party_view(db, p) -> dict:
    members = db.query(PartyMember).filter(PartyMember.party_id == p.id).order_by(PartyMember.position).all()
    return {
        "id": p.id,
        "name": p.name,
        "description": p.description,
        "members": [{"character_id": m.character_id, "position": m.position} for m in members],
    }
