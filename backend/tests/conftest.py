"""Shared test fixtures."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_TMP = Path(__file__).resolve().parent / "_tmp_db"
_TMP.mkdir(parents=True, exist_ok=True)
_DB_URL = f"sqlite:///{_TMP / 'test.db'}"
os.environ["AUTODM_DATABASE_URL"] = _DB_URL
os.environ["AUTODM_DATA_DIR"] = str(_TMP)

from fastapi.testclient import TestClient  # noqa: E402

from autodm.api.main import app  # noqa: E402
from autodm.db.session import init_db  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _migrate():
    init_db()


@pytest.fixture()
def client():
    from autodm.db.session import SessionLocal
    from autodm.db.models import (
        Character, CharacterDraft, Party, PartyMember, Campaign, CampaignAdventure,
        Adventure, AdventureRevision, Session, SessionCharacter, NodeVisit,
        Objective, Encounter, Combatant, PendingAction, DiceRoll, GameEvent,
        CommandReceipt, RewardReceipt, ContentRecord, Ruleset, Setting,
    )
    with SessionLocal() as db:
        for model in (CommandReceipt, RewardReceipt, DiceRoll, GameEvent, PendingAction,
                      NodeVisit, Objective, Combatant, Encounter, SessionCharacter,
                      Session, CampaignAdventure, AdventureRevision, Adventure,
                      Campaign, PartyMember, Party, CharacterDraft, Character,
                      ContentRecord, Ruleset, Setting):
            try:
                db.query(model).delete()
            except Exception:
                pass
        db.commit()
    with TestClient(app) as c:
        yield c
