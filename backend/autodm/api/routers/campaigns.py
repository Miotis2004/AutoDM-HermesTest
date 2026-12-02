"""Campaigns router."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from autodm.db.session import SessionLocal
from autodm.db.models import Campaign, CampaignAdventure, Party

router = APIRouter()


class CampaignCreate(BaseModel):
    name: str
    description: str = ""
    ruleset_id: str = "srd-5.1"
    party_id: str | None = None


class CampaignUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    party_id: str | None = None


@router.get("/campaigns")
def list_campaigns():
    with SessionLocal() as db:
        campaigns = db.query(Campaign).order_by(Campaign.created_at.desc()).all()
        return {"campaigns": [_campaign_view(c) for c in campaigns]}


@router.post("/campaigns")
def create_campaign(body: CampaignCreate):
    with SessionLocal() as db:
        if body.party_id and not db.get(Party, body.party_id):
            raise HTTPException(400, f"unknown party_id: {body.party_id}")
        campaign = Campaign(
            name=body.name,
            description=body.description,
            ruleset_id=body.ruleset_id,
            party_id=body.party_id,
        )
        db.add(campaign)
        db.commit()
        return _campaign_view(campaign)


@router.get("/campaigns/{campaign_id}")
def get_campaign(campaign_id: str):
    with SessionLocal() as db:
        c = db.get(Campaign, campaign_id)
        if not c:
            raise HTTPException(404, "not found")
        return _campaign_view(c)


@router.patch("/campaigns/{campaign_id}")
def update_campaign(campaign_id: str, body: CampaignUpdate):
    with SessionLocal() as db:
        c = db.get(Campaign, campaign_id)
        if not c:
            raise HTTPException(404, "not found")
        if body.name is not None:
            c.name = body.name
        if body.description is not None:
            c.description = body.description
        if body.party_id is not None:
            if body.party_id and not db.get(Party, body.party_id):
                raise HTTPException(400, f"unknown party_id: {body.party_id}")
            c.party_id = body.party_id or None
        db.commit()
        return _campaign_view(c)


@router.post("/campaigns/{campaign_id}/adventures")
def add_adventure_to_campaign(campaign_id: str, body: dict):
    with SessionLocal() as db:
        c = db.get(Campaign, campaign_id)
        if not c:
            raise HTTPException(404, "not found")
        adventure_id = body.get("adventure_id")
        position = body.get("position", 0)
        existing = db.query(CampaignAdventure).filter(CampaignAdventure.campaign_id == campaign_id, CampaignAdventure.adventure_id == adventure_id).first()
        if existing:
            existing.position = position
            db.commit()
            return {"status": "updated", "position": position}
        entry = CampaignAdventure(campaign_id=campaign_id, adventure_id=adventure_id, position=position)
        db.add(entry)
        db.commit()
        return {"status": "added", "position": position}


@router.get("/campaigns/{campaign_id}/adventures")
def list_campaign_adventures(campaign_id: str):
    with SessionLocal() as db:
        c = db.get(Campaign, campaign_id)
        if not c:
            raise HTTPException(404, "not found")
        entries = db.query(CampaignAdventure).filter(CampaignAdventure.campaign_id == campaign_id).order_by(CampaignAdventure.position.asc()).all()
        return {"adventures": [{"adventure_id": e.adventure_id, "position": e.position} for e in entries]}


def _campaign_view(c) -> dict:
    return {
        "id": c.id,
        "name": c.name,
        "description": c.description,
        "ruleset_id": c.ruleset_id,
        "party_id": c.party_id,
        "status": c.status,
        "created_at": c.created_at.isoformat() if c.created_at else None,
    }
