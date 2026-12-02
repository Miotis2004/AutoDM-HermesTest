"""Sessions router — gameplay engine."""
from __future__ import annotations

import random

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from autodm.db.session import SessionLocal
from autodm.db.models import Session as SessionModel
from autodm.services.engine import Engine

router = APIRouter()


class SessionCreate(BaseModel):
    campaign_id: str
    adventure_id: str
    party_id: str
    active_character_id: str | None = None
    seed: int | None = None


class Command(BaseModel):
    type: str
    payload: dict = {}
    expected_revision: int | None = None
    command_id: str | None = None


def _engine(db, seed=None):
    rng = random.Random(seed) if seed is not None else random.Random()
    return Engine(db, rng=rng)


@router.post("/sessions")
def create_session(body: SessionCreate):
    with SessionLocal() as db:
        engine = _engine(db, body.seed)
        return engine.create_session(body.campaign_id, body.adventure_id, body.party_id, body.active_character_id, seed=body.seed)


def _engine_for_session(db, session_id):
    from autodm.db.models import Session as SessionModel
    s = db.get(SessionModel, session_id)
    seed = s.seed if s else None
    return _engine(db, seed)


@router.get("/sessions/{session_id}")
def get_session(session_id: str):
    with SessionLocal() as db:
        engine = _engine_for_session(db, session_id)
        return engine.get_public_state(session_id)


@router.get("/sessions")
def list_sessions():
    with SessionLocal() as db:
        sessions = db.query(SessionModel).order_by(SessionModel.created_at.desc()).limit(50).all()
        return {"sessions": [{"id": s.id, "campaign_id": s.campaign_id, "adventure_id": s.adventure_id, "mode": s.mode, "status": s.status, "current_node_id": s.current_node_id, "revision": s.revision} for s in sessions]}


@router.post("/sessions/{session_id}/command")
def send_command(session_id: str, body: Command):
    with SessionLocal() as db:
        engine = _engine_for_session(db, session_id)
        return engine.process_command(session_id, {"type": body.type, "payload": body.payload, "expected_revision": body.expected_revision, "command_id": body.command_id})


@router.post("/sessions/{session_id}/free-roll")
def free_roll(session_id: str, body: dict):
    with SessionLocal() as db:
        engine = _engine_for_session(db, session_id)
        return engine._cmd_free_roll(engine._load_session(session_id), body)
