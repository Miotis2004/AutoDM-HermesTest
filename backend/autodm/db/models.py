"""SQLAlchemy models — AutoDM normalized persistence."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    ForeignKey,
)
from sqlalchemy.orm import relationship

from autodm.db.session import Base


def new_id(prefix: str = "id") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class Ruleset(Base, TimestampMixin):
    __tablename__ = "rulesets"

    id = Column(String(32), primary_key=True)
    name = Column(String(128), nullable=False)
    version = Column(String(32), nullable=False, default="5.1")
    license = Column(String(64), nullable=False, default="CC BY 4.0")
    description = Column(Text, nullable=False, default="")


class ContentRecord(Base, TimestampMixin):
    __tablename__ = "content_records"

    id = Column(String(64), primary_key=True)
    ruleset_id = Column(String(32), ForeignKey("rulesets.id"), nullable=False)
    kind = Column(String(64), nullable=False)
    name = Column(String(256), nullable=False)
    source = Column(String(256), nullable=False, default="SRD")
    source_version = Column(String(64), nullable=False, default="")
    license = Column(String(64), nullable=False, default="CC BY 4.0")
    tags = Column(JSON, nullable=False, default=list)
    description = Column(Text, nullable=False, default="")
    mechanics = Column(JSON, nullable=False, default=dict)
    revision = Column(Integer, nullable=False, default=1)


class Character(Base, TimestampMixin):
    __tablename__ = "characters"

    id = Column(String(64), primary_key=True, default=lambda: new_id("pc"))
    name = Column(String(128), nullable=False)
    ruleset_id = Column(String(32), nullable=False, default="srd-5.1")
    race = Column(String(64), nullable=False, default="human")
    subrace = Column(String(64), nullable=True)
    klass = Column(String(64), nullable=False)
    subclass = Column(String(64), nullable=True)
    background = Column(String(64), nullable=True)
    level = Column(Integer, nullable=False, default=1)
    alignment = Column(String(32), nullable=True)
    biography = Column(Text, nullable=False, default="")
    scores = Column(JSON, nullable=False)  # {str,dex,con,int,wis,cha}
    proficiencies = Column(JSON, nullable=False, default=list)
    equipment = Column(JSON, nullable=False, default=list)
    spells_known = Column(JSON, nullable=False, default=list)
    features = Column(JSON, nullable=False, default=list)
    xp = Column(Integer, nullable=False, default=0)
    languages = Column(JSON, nullable=False, default=list)
    conditions = Column(JSON, nullable=False, default=list)
    temp_hp = Column(Integer, nullable=False, default=0)
    inventory = Column(JSON, nullable=False, default=list)
    currency = Column(JSON, nullable=False, default=dict)
    slots = Column(JSON, nullable=False, default=dict)  # level -> used count
    concentration_spell = Column(String(64), nullable=True)
    death_saves = Column(JSON, nullable=False, default=dict)
    notes = Column(Text, nullable=False, default="")
    # derived/cached stats (recomputed on read; persisted for quick display)
    ac = Column(Integer, nullable=True)
    max_hp = Column(Integer, nullable=True)
    spell_save_dc = Column(Integer, nullable=True)
    spell_attack_bonus = Column(Integer, nullable=True)

    def derived(self) -> dict:
        from autodm.domain.rules import derived_stats

        return derived_stats(self)


class CharacterDraft(Base, TimestampMixin):
    __tablename__ = "character_drafts"

    id = Column(String(64), primary_key=True, default=lambda: new_id("draft"))
    name = Column(String(128), nullable=False, default="Draft")
    data = Column(JSON, nullable=False, default=dict)


class Party(Base, TimestampMixin):
    __tablename__ = "parties"

    id = Column(String(64), primary_key=True, default=lambda: new_id("party"))
    name = Column(String(128), nullable=False)
    description = Column(Text, nullable=False, default="")
    ruleset_id = Column(String(32), nullable=False, default="srd-5.1")

    members = relationship("PartyMember", back_populates="party", cascade="all, delete-orphan")


class PartyMember(Base, TimestampMixin):
    __tablename__ = "party_members"

    id = Column(String(64), primary_key=True, default=lambda: new_id("pm"))
    party_id = Column(String(64), ForeignKey("parties.id"), nullable=False)
    character_id = Column(String(64), ForeignKey("characters.id"), nullable=False)
    position = Column(Integer, nullable=False, default=0)
    controlled_by = Column(String(64), nullable=True)

    party = relationship("Party", back_populates="members")
    character = relationship("Character")


class Campaign(Base, TimestampMixin):
    __tablename__ = "campaigns"

    id = Column(String(64), primary_key=True, default=lambda: new_id("camp"))
    name = Column(String(128), nullable=False)
    description = Column(Text, nullable=False, default="")
    ruleset_id = Column(String(32), nullable=False, default="srd-5.1")
    party_id = Column(String(64), ForeignKey("parties.id"), nullable=True)
    status = Column(String(32), nullable=False, default="active")  # active/archived/completed
    flags = Column(JSON, nullable=False, default=dict)
    world_clock = Column(Integer, nullable=False, default=0)  # in game-days
    advancement_policy = Column(String(32), nullable=False, default="xp")

    adventures = relationship("CampaignAdventure", back_populates="campaign", cascade="all, delete-orphan")


class CampaignAdventure(Base, TimestampMixin):
    __tablename__ = "campaign_adventures"

    id = Column(String(64), primary_key=True, default=lambda: new_id("ca"))
    campaign_id = Column(String(64), ForeignKey("campaigns.id"), nullable=False)
    adventure_id = Column(String(64), ForeignKey("adventures.id"), nullable=False)
    position = Column(Integer, nullable=False, default=0)
    unlock_predicate = Column(JSON, nullable=True)
    pinned_revision = Column(Integer, nullable=True)
    outcome = Column(String(32), nullable=True)  # null/success/failure/skipped

    campaign = relationship("Campaign", back_populates="adventures")


class Adventure(Base, TimestampMixin):
    __tablename__ = "adventures"

    id = Column(String(64), primary_key=True)
    title = Column(String(256), nullable=False)
    schema_version = Column(String(32), nullable=False, default="1.0.0")
    ruleset_id = Column(String(32), nullable=False, default="srd-5.1")
    source = Column(String(64), nullable=False, default="imported")  # imported/homebrew
    revision = Column(Integer, nullable=False, default=1)
    definition = Column(JSON, nullable=False)
    definition_hash = Column(String(128), nullable=False, default="")

    revisions = relationship("AdventureRevision", back_populates="adventure", cascade="all, delete-orphan")


class AdventureRevision(Base, TimestampMixin):
    __tablename__ = "adventure_revisions"

    id = Column(String(64), primary_key=True, default=lambda: new_id("arev"))
    adventure_id = Column(String(64), ForeignKey("adventures.id"), nullable=False)
    revision = Column(Integer, nullable=False)
    definition = Column(JSON, nullable=False)
    definition_hash = Column(String(128), nullable=False, default="")

    adventure = relationship("Adventure", back_populates="revisions")


class Session(Base, TimestampMixin):
    __tablename__ = "sessions"

    id = Column(String(64), primary_key=True, default=lambda: new_id("sess"))
    campaign_id = Column(String(64), ForeignKey("campaigns.id"), nullable=False)
    adventure_id = Column(String(64), ForeignKey("adventures.id"), nullable=False)
    adventure_revision = Column(Integer, nullable=True)
    party_id = Column(String(64), ForeignKey("parties.id"), nullable=False)
    mode = Column(String(32), nullable=False, default="exploration")
    status = Column(String(32), nullable=False, default="active")  # active/complete/defeated
    current_node_id = Column(String(128), nullable=True)
    active_character_id = Column(String(64), nullable=True)
    revision = Column(Integer, nullable=False, default=1)
    flags = Column(JSON, nullable=False, default=dict)
    world_clock = Column(Integer, nullable=False, default=0)
    seed = Column(Integer, nullable=True)
    started_at_revision = Column(Integer, nullable=True)

    characters = relationship("SessionCharacter", back_populates="session", cascade="all, delete-orphan")


class SessionCharacter(Base, TimestampMixin):
    __tablename__ = "session_characters"

    id = Column(String(64), primary_key=True, default=lambda: new_id("sc"))
    session_id = Column(String(64), ForeignKey("sessions.id"), nullable=False)
    character_id = Column(String(64), ForeignKey("characters.id"), nullable=False)
    snapshot = Column(JSON, nullable=False, default=dict)  # runtime state snapshot
    position = Column(Integer, nullable=False, default=0)

    session = relationship("Session", back_populates="characters")


class NodeVisit(Base, TimestampMixin):
    __tablename__ = "node_visits"

    id = Column(String(64), primary_key=True, default=lambda: new_id("nv"))
    session_id = Column(String(64), ForeignKey("sessions.id"), nullable=False)
    node_id = Column(String(128), nullable=False)
    visit_count = Column(Integer, nullable=False, default=1)


class Objective(Base, TimestampMixin):
    __tablename__ = "objectives"

    id = Column(String(64), primary_key=True, default=lambda: new_id("obj"))
    session_id = Column(String(64), ForeignKey("sessions.id"), nullable=False)
    key = Column(String(128), nullable=False)
    text = Column(String(256), nullable=False)
    state = Column(String(32), nullable=False, default="active")  # active/completed/failed
    data = Column(JSON, nullable=False, default=dict)


class Encounter(Base, TimestampMixin):
    __tablename__ = "encounters"

    id = Column(String(64), primary_key=True, default=lambda: new_id("enc"))
    session_id = Column(String(64), ForeignKey("sessions.id"), nullable=False)
    node_id = Column(String(128), nullable=True)
    status = Column(String(32), nullable=False, default="active")  # active/victory/defeat/surrender
    round = Column(Integer, nullable=False, default=1)
    turn_index = Column(Integer, nullable=False, default=0)
    active_combatant_id = Column(String(64), nullable=True)
    grid = Column(JSON, nullable=False, default=dict)
    combatants = relationship("Combatant", back_populates="encounter", cascade="all, delete-orphan")


class Combatant(Base, TimestampMixin):
    __tablename__ = "combatants"

    id = Column(String(64), primary_key=True, default=lambda: new_id("com"))
    encounter_id = Column(String(64), ForeignKey("encounters.id"), nullable=False)
    session_character_id = Column(String(64), ForeignKey("session_characters.id"), nullable=True)
    name = Column(String(128), nullable=False)
    type = Column(String(32), nullable=False)  # pc/npc
    hp = Column(Integer, nullable=False, default=10)
    max_hp = Column(Integer, nullable=False, default=10)
    temp_hp = Column(Integer, nullable=False, default=0)
    ac = Column(Integer, nullable=False, default=10)
    initiative = Column(Integer, nullable=False, default=0)
    position = Column(JSON, nullable=False, default=dict)  # {x,y}
    conditions = Column(JSON, nullable=False, default=list)
    resources = Column(JSON, nullable=False, default=dict)
    tactics = Column(JSON, nullable=False, default=dict)

    encounter = relationship("Encounter", back_populates="combatants")


class PendingAction(Base, TimestampMixin):
    __tablename__ = "pending_actions"

    id = Column(String(64), primary_key=True, default=lambda: new_id("pend"))
    session_id = Column(String(64), ForeignKey("sessions.id"), nullable=False)
    type = Column(String(64), nullable=False)
    actor_id = Column(String(64), nullable=False)
    action_id = Column(String(128), nullable=True)
    continuation = Column(JSON, nullable=False, default=dict)
    dice_spec = Column(JSON, nullable=False, default=dict)
    status = Column(String(32), nullable=False, default="pending")  # pending/resolved/consumed
    result = Column(JSON, nullable=True)


class DiceRoll(Base, TimestampMixin):
    __tablename__ = "dice_rolls"

    id = Column(String(64), primary_key=True, default=lambda: new_id("roll"))
    session_id = Column(String(64), ForeignKey("sessions.id"), nullable=False)
    actor_id = Column(String(64), nullable=True)
    kind = Column(String(64), nullable=False, default="free")
    dice_spec = Column(JSON, nullable=False, default=dict)
    result = Column(JSON, nullable=False, default=dict)
    visibility = Column(String(16), nullable=False, default="public")  # public/hidden
    consumed = Column(Integer, nullable=False, default=0)


class GameEvent(Base, TimestampMixin):
    __tablename__ = "game_events"

    id = Column(String(64), primary_key=True, default=lambda: new_id("evt"))
    session_id = Column(String(64), ForeignKey("sessions.id"), nullable=False)
    seq = Column(Integer, nullable=False)
    type = Column(String(64), nullable=False, default="narration")
    visibility = Column(String(16), nullable=False, default="public")  # public/hidden
    speaker = Column(String(128), nullable=False, default="Dungeon Master")
    text = Column(Text, nullable=False, default="")
    data = Column(JSON, nullable=False, default=dict)


class CommandReceipt(Base, TimestampMixin):
    __tablename__ = "command_receipts"

    id = Column(String(64), primary_key=True, default=lambda: new_id("rcpt"))
    command_id = Column(String(128), nullable=False, unique=True)
    session_id = Column(String(64), ForeignKey("sessions.id"), nullable=False)
    expected_revision = Column(Integer, nullable=False, default=0)
    payload_hash = Column(String(128), nullable=False, default="")
    response = Column(JSON, nullable=False, default=dict)


class RewardReceipt(Base, TimestampMixin):
    __tablename__ = "reward_receipts"

    id = Column(String(64), primary_key=True, default=lambda: new_id("rw"))
    session_id = Column(String(64), ForeignKey("sessions.id"), nullable=False)
    key = Column(String(128), nullable=False, unique=True)
    data = Column(JSON, nullable=False, default=dict)


class Setting(Base, TimestampMixin):
    __tablename__ = "settings"

    key = Column(String(64), primary_key=True)
    value = Column(JSON, nullable=False, default=dict)
