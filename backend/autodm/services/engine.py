"""Game engine service — authoritative session state machine."""
from __future__ import annotations

import hashlib
import json
import random
import uuid
from datetime import datetime, timezone

from sqlalchemy import select, func

from autodm.domain.dice import DiceService
from autodm.domain.rules import derived_stats, apply_equipment, CLASSES, RACES, ability_modifier, proficiency_bonus
from autodm.domain.adventure import evaluate_predicate, check_action_available, definition_hash, validate_structure


class EngineError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400, details: dict | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}


def new_command_id() -> str:
    return f"cmd-{uuid.uuid4().hex[:16]}"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def session_character_snapshot(sc, character) -> dict:
    """Runtime snapshot for a session character."""
    snap = dict(sc.snapshot or {})
    snap["id"] = sc.character_id
    snap["name"] = character.name
    snap["race"] = character.race
    snap["klass"] = character.klass
    snap["level"] = character.level
    snap["xp"] = character.xp
    snap["scores"] = character.scores
    snap["equipment"] = character.equipment or []
    snap["inventory"] = character.inventory or []
    snap["currency"] = character.currency or {}
    snap["features"] = character.features or []
    snap["conditions"] = character.conditions or []
    snap["temp_hp"] = character.temp_hp or 0
    snap["concentration_spell"] = character.concentration_spell
    snap["hp"] = snap.get("hp", derived_stats(character)["max_hp"])
    snap["max_hp"] = snap.get("max_hp", derived_stats(character)["max_hp"])
    snap["spells_known"] = character.spells_known or []
    snap["slots_used"] = snap.get("slots_used", {})
    snap["death_saves"] = character.death_saves or {}
    return snap


def public_character_view(sc, character) -> dict:
    snap = session_character_snapshot(sc, character)
    derived = derived_stats(character)
    snap["ac"] = apply_equipment(derived["ac"], derived["modifiers"]["dex"], snap["equipment"])
    snap["max_hp"] = derived["max_hp"]
    snap["spell_save_dc"] = derived["spell_save_dc"]
    snap["spell_attack"] = derived["spell_attack"]
    snap["proficiency_bonus"] = derived["proficiency_bonus"]
    snap["modifiers"] = derived["modifiers"]
    snap["passive_perception"] = derived["passive_perception"]
    snap["speed"] = derived["speed"]
    snap["size"] = derived["size"]
    snap["languages"] = derived["languages"]
    snap["senses"] = derived["senses"]
    snap["spell_slots"] = derived["spell_slots"]
    snap["hit_die"] = derived["hit_die"]
    return snap


class Engine:
    def __init__(self, db, rng: random.Random | None = None):
        from autodm.db import models  # noqa: F401

        self.db = db
        self.rng = rng or random.Random()
        self.dice = DiceService(self.rng)

    # ---------- helpers ----------
    def _events(self, session_id: str):
        from autodm.db import models

        return (
            self.db.query(models.GameEvent)
            .filter(models.GameEvent.session_id == session_id)
            .order_by(models.GameEvent.seq.asc())
            .all()
        )

    def _next_seq(self, session_id: str) -> int:
        from autodm.db import models

        max_seq = self.db.query(func.max(models.GameEvent.seq)).filter(models.GameEvent.session_id == session_id).scalar()
        return (max_seq or 0) + 1

    def _append_event(self, session_id: str, type: str, text: str, visibility: str = "public", speaker: str = "Dungeon Master", data: dict | None = None):
        from autodm.db import models

        seq = self._next_seq(session_id)
        ev = models.GameEvent(
            session_id=session_id,
            seq=seq,
            type=type,
            visibility=visibility,
            speaker=speaker,
            text=text,
            data=data or {},
        )
        self.db.add(ev)
        return ev

    def _load_session(self, session_id: str):
        from autodm.db import models

        session = self.db.get(models.Session, session_id)
        if not session:
            raise EngineError("not_found", "session not found", 404)
        return session

    def _load_adventure(self, adventure_id: str, revision: int | None = None):
        from autodm.db import models

        adv = self.db.get(models.Adventure, adventure_id)
        if not adv:
            raise EngineError("not_found", "adventure not found", 404)
        if revision is not None and revision != adv.revision:
            rev = (
                self.db.query(models.AdventureRevision)
                .filter(models.AdventureRevision.adventure_id == adventure_id, models.AdventureRevision.revision == revision)
                .first()
            )
            if rev:
                return {**adv.definition, "revision": revision, "title": rev.definition.get("title", adv.title)}
        return adv.definition

    def _node_map(self, definition: dict) -> dict:
        return {n["id"]: n for n in definition.get("nodes", []) if isinstance(n, dict) and n.get("id")}

    def _active_character(self, session):
        from autodm.db import models

        if not session.active_character_id:
            sc = self.db.query(models.SessionCharacter).filter(models.SessionCharacter.session_id == session.id).order_by(models.SessionCharacter.position).first()
            if not sc:
                raise EngineError("no_character", "no character in session")
            session.active_character_id = sc.character_id
            return sc
        sc = self.db.query(models.SessionCharacter).filter(models.SessionCharacter.session_id == session.id, models.SessionCharacter.character_id == session.active_character_id).first()
        if not sc:
            sc = self.db.query(models.SessionCharacter).filter(models.SessionCharacter.session_id == session.id).order_by(models.SessionCharacter.position).first()
        return sc

    def _get_session_character(self, session, character_id):
        from autodm.db import models

        return self.db.query(models.SessionCharacter).filter(models.SessionCharacter.session_id == session.id, models.SessionCharacter.character_id == character_id).first()

    def _load_character(self, character_id: str):
        from autodm.db import models

        return self.db.get(models.Character, character_id)

    def _public_context(self, session, sc) -> dict:
        from autodm.db import models

        definition = self._load_adventure(session.adventure_id, session.adventure_revision)
        nodes = self._node_map(definition)
        node_visits = {}
        for nv in self.db.query(models.NodeVisit).filter(models.NodeVisit.session_id == session.id).all():
            node_visits[nv.node_id] = nv.visit_count
        objectives = {}
        for obj in self.db.query(models.Objective).filter(models.Objective.session_id == session.id).all():
            objectives[obj.key] = {"text": obj.text, "state": obj.state}
        encounter = self.db.query(models.Encounter).filter(models.Encounter.session_id == session.id, models.Encounter.status == "active").first()
        character = self._load_character(sc.character_id)
        snap = public_character_view(sc, character)
        context = {
            "actor_id": sc.character_id,
            "adventure": {
                "flags": session.flags or {},
                "node_visits": node_visits,
                "objectives": objectives,
                "encounter_state": "active" if encounter else "none",
                "current_node": session.current_node_id,
            },
            "session": {"flags": session.flags or {}},
            "actor": {
                "inventory": snap.get("inventory", []),
                "conditions": snap.get("conditions", []),
                "features": snap.get("features", []),
                "hp": snap.get("hp"),
                "max_hp": snap.get("max_hp"),
            },
        }
        return context

    def _node_actions(self, session, sc):
        """Build player-visible action list for the current node."""
        definition = self._load_adventure(session.adventure_id, session.adventure_revision)
        nodes = self._node_map(definition)
        node = nodes.get(session.current_node_id)
        if not node:
            return []
        context = self._public_context(session, sc)
        actions = []
        used = (session.flags or {}).get("actions_used", {}).get(node.get("id"), {})
        for a in node.get("actions", []) or []:
            action_context = dict(context)
            action_context["action_used"] = bool(used.get(a.get("id")))
            available, reason = check_action_available(a, action_context)
            entry = {
                "id": a.get("id"),
                "label": a.get("label", a.get("id", "action")),
                "kind": a.get("kind", "transition"),
                "available": available,
                "reason": reason if not available else "",
                "repeat": a.get("repeat", "unlimited"),
            }
            if a.get("kind") == "check":
                check = a.get("check", {})
                entry["check"] = {"ability": check.get("ability", "dex"), "skill": check.get("skill"), "dc": check.get("dc")}
                entry["dc"] = check.get("dc")  # hidden by default? keep visible per spec for checks the player can attempt
            actions.append(entry)
        return actions

    def get_public_state(self, session_id: str) -> dict:
        from autodm.db import models

        session = self._load_session(session_id)
        sc = self._active_character(session)
        character = self._load_character(sc.character_id)
        snap = public_character_view(sc, character)
        pending = (
            self.db.query(models.PendingAction)
            .filter(models.PendingAction.session_id == session.id, models.PendingAction.status == "pending")
            .order_by(models.PendingAction.created_at)
            .first()
        )
        encounter = self.db.query(models.Encounter).filter(models.Encounter.session_id == session.id, models.Encounter.status == "active").first()
        objectives = self.db.query(models.Objective).filter(models.Objective.session_id == session.id).all()
        events = self._events(session.id)
        return {
            "id": session.id,
            "campaign_id": session.campaign_id,
            "adventure_id": session.adventure_id,
            "adventure_revision": session.adventure_revision,
            "mode": session.mode,
            "status": session.status,
            "current_node_id": session.current_node_id,
            "revision": session.revision,
            "flags": session.flags or {},
            "world_clock": session.world_clock,
            "active_character_id": session.active_character_id,
            "characters": [public_character_view(s, self._load_character(s.character_id)) for s in self.db.query(models.SessionCharacter).filter(models.SessionCharacter.session_id == session.id).order_by(models.SessionCharacter.position).all()],
            "active_character": snap,
            "actions": self._node_actions(session, sc) if session.mode == "exploration" else self._combat_actions(session),
            "pending_roll": self._pending_roll_view(pending) if pending else None,
            "encounter": self._encounter_view(encounter) if encounter else None,
            "objectives": [{"key": o.key, "text": o.text, "state": o.state} for o in objectives],
            "events": [self._event_view(e) for e in events[-50:]],
            "events_cursor": events[-1].seq if events else 0,
        }

    def _pending_roll_view(self, pending) -> dict:
        continuation = pending.continuation or {}
        return {
            "id": pending.id,
            "type": pending.type,
            "actor_id": pending.actor_id,
            "action_id": pending.action_id,
            "dice_spec": pending.dice_spec or {},
            "reason": continuation.get("reason", "Check"),
            "skill": continuation.get("skill"),
            "ability": continuation.get("ability"),
            "dc": continuation.get("dc"),
            "visibility": continuation.get("visibility", "public"),
        }

    def _encounter_view(self, encounter) -> dict | None:
        from autodm.db import models

        combatants = (
            self.db.query(models.Combatant)
            .filter(models.Combatant.encounter_id == encounter.id)
            .order_by(models.Combatant.initiative.desc())
            .all()
        )
        active = next((c for c in combatants if c.id == encounter.active_combatant_id), None)
        return {
            "id": encounter.id,
            "status": encounter.status,
            "round": encounter.round,
            "turn_index": encounter.turn_index,
            "active_combatant_id": encounter.active_combatant_id,
            "active_combatant_name": active.name if active else None,
            "grid": encounter.grid or {},
            "combatants": [
                {
                    "id": c.id,
                    "name": c.name,
                    "type": c.type,
                    "hp": c.hp,
                    "max_hp": c.max_hp,
                    "temp_hp": c.temp_hp,
                    "ac": c.ac,
                    "initiative": c.initiative,
                    "conditions": c.conditions or [],
                    "position": c.position or {},
                    "resources": c.resources or {},
                }
                for c in combatants
            ],
        }

    def _event_view(self, e) -> dict:
        return {
            "id": e.id,
            "seq": e.seq,
            "type": e.type,
            "speaker": e.speaker,
            "text": e.text,
            "visibility": e.visibility,
            "data": e.data or {},
        }

    def _combat_actions(self, session) -> list[dict]:
        """Actions available during combat for the active combatant."""
        from autodm.db import models

        encounter = self.db.query(models.Encounter).filter(models.Encounter.session_id == session.id, models.Encounter.status == "active").first()
        if not encounter:
            return []
        combatant = self.db.query(models.Combatant).filter(models.Combatant.id == encounter.active_combatant_id).first()
        if not combatant:
            return []
        if combatant.type != "pc":
            return [{"id": "wait", "label": "Wait (NPC turn)", "kind": "wait", "available": True, "reason": ""}]
        return [
            {"id": "move", "label": "Move", "kind": "move", "available": True, "reason": ""},
            {"id": "attack", "label": "Attack", "kind": "attack", "available": True, "reason": ""},
            {"id": "cast", "label": "Cast spell", "kind": "cast", "available": True, "reason": ""},
            {"id": "end_turn", "label": "End turn", "kind": "end_turn", "available": True, "reason": ""},
        ]

    # ---------- session lifecycle ----------
    def create_session(self, campaign_id: str, adventure_id: str, party_id: str, active_character_id: str | None = None, seed: int | None = None) -> dict:
        from autodm.db import models

        campaign = self.db.get(models.Campaign, campaign_id)
        if not campaign:
            raise EngineError("not_found", "campaign not found", 404)
        adventure = self.db.get(models.Adventure, adventure_id)
        if not adventure:
            raise EngineError("not_found", "adventure not found", 404)
        party = self.db.get(models.Party, party_id)
        if not party:
            raise EngineError("not_found", "party not found", 404)
        members = (
            self.db.query(models.PartyMember)
            .filter(models.PartyMember.party_id == party_id)
            .order_by(models.PartyMember.position)
            .all()
        )
        if not members:
            raise EngineError("no_members", "party has no members")

        # revision pinning
        pinned = adventure.revision

        session = models.Session(
            campaign_id=campaign_id,
            adventure_id=adventure_id,
            adventure_revision=pinned,
            party_id=party_id,
            mode="exploration",
            status="active",
            current_node_id=adventure.definition.get("start_node_id"),
            active_character_id=active_character_id or members[0].character_id,
            revision=1,
            flags=dict(adventure.definition.get("initial_flags", {})),
            world_clock=campaign.world_clock or 0,
            seed=seed,
        )
        self.db.add(session)
        self.db.flush()

        for i, m in enumerate(members):
            character = self.db.get(models.Character, m.character_id)
            if not character:
                continue
            snap = {
                "hp": derived_stats(character)["max_hp"],
                "max_hp": derived_stats(character)["max_hp"],
                "temp_hp": 0,
                "slots_used": {},
                "xp": character.xp,
                "death_saves": {"successes": 0, "failures": 0},
            }
            sc = models.SessionCharacter(session_id=session.id, character_id=character.id, snapshot=snap, position=i)
            self.db.add(sc)

        # first node narration + entry
        definition = self._load_adventure(adventure_id, pinned)
        start_node = next((n for n in definition.get("nodes", []) if n.get("id") == session.current_node_id), None)
        if start_node:
            self._append_event(session.id, "narration", start_node.get("narration", ""), speaker="Dungeon Master", data={"node_id": start_node.get("id"), "type": "start"})
            self._bump_node_visit(session.id, start_node.get("id"))

        # objectives from start node
        if start_node and start_node.get("objectives"):
            for obj in start_node["objectives"]:
                self.db.add(models.Objective(session_id=session.id, key=obj.get("key", obj.get("text", "objective")), text=obj.get("text", ""), state="active", data=obj))

        self.db.commit()
        self.db.refresh(session)
        return self.get_public_state(session.id)

    def _bump_node_visit(self, session_id: str, node_id: str):
        from autodm.db import models

        nv = (
            self.db.query(models.NodeVisit)
            .filter(models.NodeVisit.session_id == session_id, models.NodeVisit.node_id == node_id)
            .first()
        )
        if nv:
            nv.visit_count += 1
        else:
            self.db.add(models.NodeVisit(session_id=session_id, node_id=node_id, visit_count=1))

    # ---------- commands ----------
    def process_command(self, session_id: str, command: dict) -> dict:
        from autodm.db import models

        command_id = command.get("command_id") or new_command_id()
        payload = command.get("payload", {}) or {}
        # idempotency: identical retry returns stored response
        receipt = self.db.query(models.CommandReceipt).filter(models.CommandReceipt.command_id == command_id).first()
        payload_hash = hashlib.sha256(json.dumps({"type": command.get("type"), "payload": payload, "expected_revision": command.get("expected_revision")}, sort_keys=True, default=str).encode()).hexdigest()
        if receipt:
            if receipt.payload_hash != payload_hash:
                raise EngineError("idempotency_conflict", "command_id reused with different payload", 409)
            return receipt.response

        session = self._load_session(session_id)
        if command.get("expected_revision") is not None and command["expected_revision"] != session.revision:
            raise EngineError("revision_conflict", f"expected revision {command['expected_revision']}, current {session.revision}", 409)

        cmd_type = command.get("type")
        if cmd_type == "select_action":
            result = self._cmd_select_action(session, payload)
        elif cmd_type == "roll_pending":
            result = self._cmd_roll_pending(session, payload)
        elif cmd_type == "free_roll":
            result = self._cmd_free_roll(session, payload)
        elif cmd_type == "end_turn":
            result = self._cmd_end_turn(session, payload)
        elif cmd_type == "attack":
            result = self._cmd_attack(session, payload)
        elif cmd_type == "move":
            result = self._cmd_move(session, payload)
        elif cmd_type == "cast_spell":
            result = self._cmd_cast_spell(session, payload)
        elif cmd_type == "use_item":
            result = self._cmd_use_item(session, payload)
        elif cmd_type == "dialogue_choice":
            result = self._cmd_dialogue_choice(session, payload)
        elif cmd_type == "rest":
            result = self._cmd_rest(session, payload)
        elif cmd_type == "level_up":
            result = self._cmd_level_up(session, payload)
        elif cmd_type == "set_active_character":
            result = self._cmd_set_active_character(session, payload)
        elif cmd_type == "advance_adventure":
            result = self._cmd_advance_adventure(session, payload)
        elif cmd_type == "journal_update":
            result = self._cmd_journal_update(session, payload)
        else:
            raise EngineError("unknown_command", f"unknown command type: {cmd_type}", 400)

        # commit atomically: session state + events + receipt
        session.revision += 1
        self.db.add(models.CommandReceipt(command_id=command_id, session_id=session.id, expected_revision=command.get("expected_revision") or 0, payload_hash=payload_hash, response=result))
        self.db.commit()
        return result

    # ---------- command handlers ----------
    def _cmd_select_action(self, session, payload):
        from autodm.db import models

        action_id = payload.get("action_id")
        definition = self._load_adventure(session.adventure_id, session.adventure_revision)
        nodes = self._node_map(definition)
        node = nodes.get(session.current_node_id)
        if not node:
            raise EngineError("not_in_node", "current node missing")
        action = next((a for a in node.get("actions", []) if a.get("id") == action_id), None)
        if not action:
            raise EngineError("unknown_action", f"action {action_id!r} not in current node")
        sc = self._active_character(session)
        context = self._public_context(session, sc)
        used = (session.flags or {}).get("actions_used", {}).get(node.get("id"), {})
        context["action_used"] = bool(used.get(action_id))
        available, reason = check_action_available(action, context)
        if not available:
            raise EngineError("action_unavailable", f"action unavailable: {reason}", 409)
        # record once-use
        if action.get("repeat") == "once":
            flags = dict(session.flags or {})
            used_map = dict(flags.get("actions_used", {}))
            node_used = dict(used_map.get(node.get("id"), {}))
            node_used[action_id] = True
            used_map[node.get("id")] = node_used
            flags["actions_used"] = used_map
            session.flags = flags

        kind = action.get("kind", "transition")
        if kind == "check":
            check = action.get("check", {})
            skill = check.get("skill")
            ability = check.get("ability", "dex")
            character = self._load_character(sc.character_id)
            derived = derived_stats(character)
            mod = derived["modifiers"].get(ability, 0)
            # skill proficiency bonus
            skill_bonus = mod
            proficient = False
            if skill and skill in (character.proficiencies or []):
                proficient = True
                skill_bonus += derived["proficiency_bonus"]
            dc = check.get("dc", 10)
            continuation = {
                "reason": action.get("label", "Check"),
                "skill": skill,
                "ability": ability,
                "dc": dc,
                "skill_bonus": skill_bonus,
                "proficient": proficient,
                "visibility": action.get("visibility", "public"),
                "action_id": action_id,
                "node_id": node.get("id"),
                "outcomes": action.get("outcomes", {}),
            }
            pending = models.PendingAction(
                session_id=session.id,
                type="check",
                actor_id=sc.character_id,
                action_id=action_id,
                continuation=continuation,
                dice_spec={"expression": "1d20", "modifier": skill_bonus},
                status="pending",
            )
            self.db.add(pending)
            self.db.flush()
            self._append_event(session.id, "pending_roll", f"Roll requested: {continuation['reason']} (DC {dc})", speaker="Dungeon Master", data={"pending_id": pending.id})
            return self.get_public_state(session.id)

        if kind == "transition":
            target = action.get("target_node_id")
            return self._transition_to(session, target, event_text=action.get("transition_text"))

        if kind == "combat_start":
            return self._start_encounter(session, action)

        if kind == "rest":
            return self._cmd_rest(session, {"type": "short_rest"})

        # generic interact/use/inspect: apply effects then stay
        return self._apply_action_effects(session, action, context)

    def _cmd_roll_pending(self, session, payload):
        from autodm.db import models

        pending_id = payload.get("pending_id")
        if not pending_id:
            # resolve the first pending roll
            pending = (
                self.db.query(models.PendingAction)
                .filter(models.PendingAction.session_id == session.id, models.PendingAction.status == "pending")
                .order_by(models.PendingAction.created_at)
                .first()
            )
        else:
            pending = self.db.query(models.PendingAction).filter(models.PendingAction.id == pending_id, models.PendingAction.session_id == session.id).first()
        if not pending:
            raise EngineError("not_found", "pending roll not found", 404)
        if pending.status != "pending":
            raise EngineError("already_resolved", "pending roll already resolved", 409)

        # roll
        spec = pending.dice_spec or {}
        modifier = spec.get("modifier", 0)
        roll_result = self.dice.roll_spec(spec)
        total = roll_result.total

        continuation = pending.continuation or {}
        dc = continuation.get("dc", 10)
        success = total >= dc
        # critical handling
        natural = roll_result.rolls[0] if roll_result.rolls else 0
        crit_success = natural == 20
        crit_fail = natural == 1
        if natural == 20:
            success = True
        if natural == 1:
            success = False

        # record dice roll
        from autodm.db import models as m

        self.db.add(m.DiceRoll(session_id=session.id, actor_id=pending.actor_id, kind=pending.type, dice_spec=spec, result={"rolls": roll_result.rolls, "modifier": roll_result.modifier, "total": total, "success": success, "natural": natural}, visibility=continuation.get("visibility", "public"), consumed=1))

        outcomes = continuation.get("outcomes", {})
        outcome = outcomes.get("success" if success else "failure") or {}
        outcome_text = outcome.get("text", "")
        effects = outcome.get("effects", [])

        self._append_event(
            session.id,
            "dice_result",
            f"{continuation.get('reason', 'Check')}: {roll_result.total} ({'success' if success else 'failure'})",
            speaker="System",
            data={"total": total, "success": success, "dc": dc, "natural": natural},
        )
        if outcome_text:
            self._append_event(session.id, "narration", outcome_text, speaker="Dungeon Master")

        # apply outcome effects (set_flag, grant_xp, etc.)
        self._apply_effects(session, effects, context=self._public_context(session, self._active_character(session)))

        # outcome transition
        target = outcome.get("target_node_id")
        pending.status = "consumed"
        pending.result = {"total": total, "success": success, "natural": natural}
        if target:
            self._transition_to(session, target, event_text=None)

        self.db.commit()
        return self.get_public_state(session.id)

    def _cmd_free_roll(self, session, payload):
        from autodm.db import models

        expression = payload.get("expression", "1d20")
        result = self.dice.roll_expression(expression)
        visibility = payload.get("visibility", "public")
        self.db.add(models.DiceRoll(session_id=session.id, actor_id=payload.get("actor_id"), kind="free", dice_spec={"expression": expression}, result={"rolls": result.rolls, "modifier": result.modifier, "total": result.total}, visibility=visibility, consumed=0))
        self._append_event(session.id, "dice_result", f"Free roll: {expression} = {result.total}", speaker="System", data={"total": result.total, "rolls": result.rolls})
        self.db.commit()
        return {"roll": {"rolls": result.rolls, "modifier": result.modifier, "total": result.total}, "events": [e.text for e in self._events(session.id)[-1:]]}

    def _transition_to(self, session, target_node_id, event_text=None):
        from autodm.db import models

        if not target_node_id:
            return self.get_public_state(session.id)
        definition = self._load_adventure(session.adventure_id, session.adventure_revision)
        nodes = self._node_map(definition)
        target = nodes.get(target_node_id)
        if not target:
            raise EngineError("invalid_target", f"target node {target_node_id!r} missing")
        session.current_node_id = target_node_id
        session.mode = "exploration"
        self._bump_node_visit(session.id, target_node_id)
        # entry effects
        effects = target.get("entry_effects", []) or []
        if effects:
            self._apply_effects(session, effects, context=self._public_context(session, self._active_character(session)))
        narration = target.get("narration", "")
        if event_text:
            narration = event_text + " " + narration
        self._append_event(session.id, "narration", narration, speaker="Dungeon Master", data={"node_id": target_node_id, "type": "transition"})
        # ending detection
        if target.get("type") == "ending":
            ending = target.get("ending", {})
            outcome = ending.get("outcome", "success")
            session.status = "complete"
            session.mode = "adventure_complete"
            self._append_event(session.id, "adventure_complete", f"Adventure complete: {outcome}", speaker="Dungeon Master", data={"outcome": outcome, "node_id": target_node_id})
        self.db.commit()
        return self.get_public_state(session.id)

    def _apply_action_effects(self, session, action, context):
        from autodm.db import models

        effects = action.get("effects", []) or []
        if effects:
            self._apply_effects(session, effects, context=context)
        narration = action.get("narration") or action.get("text") or ""
        if narration:
            self._append_event(session.id, "narration", narration, speaker="Dungeon Master")
        self.db.commit()
        return self.get_public_state(session.id)

    def _apply_effects(self, session, effects, context=None):
        """Apply effects from an outcome; dedupe by key."""
        from autodm.db import models

        if not effects:
            return
        context = context or self._public_context(session, self._active_character(session))
        sc = self._active_character(session)
        character = self._load_character(sc.character_id)
        for effect in effects:
            etype = effect.get("type")
            key = effect.get("key") or f"{etype}:{effect.get('key', '')}:{session.id}"
            # dedupe via reward_receipts for treasure-like effects
            if etype in ("grant_item", "grant_xp", "grant_currency"):
                existing = self.db.query(models.RewardReceipt).filter(models.RewardReceipt.session_id == session.id, models.RewardReceipt.key == key).first()
                if existing:
                    continue
                self.db.add(models.RewardReceipt(session_id=session.id, key=key, data=effect))
            if etype == "set_flag":
                scope = effect.get("scope", "adventure")
                name = effect.get("key")
                value = effect.get("value")
                if scope == "adventure":
                    flags = dict(session.flags or {})
                    flags[name] = value
                    session.flags = flags
                self._append_event(session.id, "flag_set", f"Flag set: {name} = {value}", speaker="System", data={"key": name, "value": value})
            elif etype == "increment_flag":
                name = effect.get("key")
                current = (session.flags or {}).get(name, 0)
                flags = dict(session.flags or {})
                flags[name] = (current if isinstance(current, int) else 0) + int(effect.get("value", 1))
                session.flags = flags
            elif etype == "journal_entry":
                text = effect.get("text", "")
                self._append_event(session.id, "journal", text, speaker="Dungeon Master")
            elif etype == "reveal_clue":
                text = effect.get("text", "")
                self._append_event(session.id, "clue", text, speaker="Dungeon Master", data={"clue": effect.get("clue")})
            elif etype == "grant_item":
                item = effect.get("item", {})
                items = list(character.inventory or [])
                items.append({"name": item.get("name", "item"), "quantity": item.get("quantity", 1), "description": item.get("description", "")})
                character.inventory = items
                self._sync_session_character(sc, character)
                self._append_event(session.id, "reward", f"Received: {item.get('name', 'item')}", speaker="Dungeon Master", data={"item": item})
            elif etype == "grant_xp":
                amount = int(effect.get("amount", 0))
                character.xp = (character.xp or 0) + amount
                self._sync_session_character(sc, character)
                self._append_event(session.id, "reward", f"Gained {amount} XP (total {character.xp})", speaker="Dungeon Master", data={"xp": amount})
            elif etype == "grant_currency":
                amount = effect.get("amount", 0)
                currency = dict(character.currency or {})
                denom = effect.get("denom", "gp")
                currency[denom] = (currency.get(denom, 0) or 0) + int(amount)
                character.currency = currency
                self._sync_session_character(sc, character)
                self._append_event(session.id, "reward", f"Gained {amount} {denom}", speaker="Dungeon Master", data={"currency": currency})
            elif etype == "damage":
                amount = int(effect.get("amount", 0))
                sc.snapshot = dict(sc.snapshot or {})
                sc.snapshot["hp"] = max(0, (sc.snapshot.get("hp", 1)) - amount)
                self._append_event(session.id, "damage", f"Took {amount} damage (HP {sc.snapshot['hp']})", speaker="System")
            elif etype == "heal":
                amount = int(effect.get("amount", 0))
                sc.snapshot = dict(sc.snapshot or {})
                max_hp = sc.snapshot.get("max_hp", 10)
                sc.snapshot["hp"] = min(max_hp, sc.snapshot.get("hp", 0) + amount)
                self._append_event(session.id, "heal", f"Healed {amount} HP (HP {sc.snapshot['hp']})", speaker="System")
            elif etype == "add_condition":
                cond = effect.get("condition")
                conditions = list(character.conditions or [])
                if cond and cond not in conditions:
                    conditions.append(cond)
                character.conditions = conditions
                self._sync_session_character(sc, character)
                self._append_event(session.id, "condition", f"Condition applied: {cond}", speaker="System")
            elif etype == "remove_condition":
                cond = effect.get("condition")
                conditions = [c for c in (character.conditions or []) if c != cond]
                character.conditions = conditions
                self._sync_session_character(sc, character)
            elif etype == "advance_time":
                session.world_clock = (session.world_clock or 0) + int(effect.get("days", 1))
            elif etype == "update_objective":
                key = effect.get("key")
                state = effect.get("state", "completed")
                obj = self.db.query(models.Objective).filter(models.Objective.session_id == session.id, models.Objective.key == key).first()
                if obj:
                    obj.state = state
                    self._append_event(session.id, "objective", f"Objective {key}: {state}", speaker="System")
            elif etype == "transition_node":
                # handled by outcome target_node_id path; no-op here
                pass
            elif etype == "complete_adventure":
                session.status = "complete"
                session.mode = "adventure_complete"
                self._append_event(session.id, "adventure_complete", "Adventure complete", speaker="Dungeon Master")

    def _sync_session_character(self, sc, character):
        sc.snapshot = dict(sc.snapshot or {})
        sc.snapshot["hp"] = sc.snapshot.get("hp", derived_stats(character)["max_hp"])
        sc.snapshot["max_hp"] = derived_stats(character)["max_hp"]
        sc.snapshot["xp"] = character.xp
        sc.snapshot["conditions"] = character.conditions or []
        sc.snapshot["inventory"] = character.inventory or []
        sc.snapshot["currency"] = character.currency or {}

    # ---------- combat ----------
    def _start_encounter(self, session, action):
        from autodm.db import models

        encounter_data = action.get("encounter", {})
        enemies = encounter_data.get("enemies", [])
        if not enemies:
            enemies = [{"name": "Goblin", "hp": 7, "ac": 15, "attack_bonus": 4, "damage": "1d6", "dex_mod": 2, "str_mod": 0}]
        encounter = models.Encounter(session_id=session.id, node_id=session.current_node_id, status="active", round=1, turn_index=0, grid=encounter_data.get("grid", {"width": 10, "height": 10}), active_combatant_id=None)
        self.db.add(encounter)
        self.db.flush()

        # PCs
        session_characters = self.db.query(models.SessionCharacter).filter(models.SessionCharacter.session_id == session.id).order_by(models.SessionCharacter.position).all()
        combatants = []
        for i, sc in enumerate(session_characters):
            character = self._load_character(sc.character_id)
            derived = derived_stats(character)
            snap = public_character_view(sc, character)
            c = models.Combatant(
                encounter_id=encounter.id,
                session_character_id=sc.id,
                name=character.name,
                type="pc",
                hp=snap.get("hp", derived["max_hp"]),
                max_hp=derived["max_hp"],
                temp_hp=0,
                ac=snap.get("ac", 10),
                initiative=0,
                position={"x": 1, "y": i},
                conditions=[],
                resources={"movement_used": 0},
                tactics={},
            )
            self.db.add(c)
            combatants.append(c)
        # enemies
        for j, enemy in enumerate(enemies):
            c = models.Combatant(
                encounter_id=encounter.id,
                name=enemy.get("name", "Enemy"),
                type="npc",
                hp=enemy.get("hp", 10),
                max_hp=enemy.get("hp", 10),
                temp_hp=0,
                ac=enemy.get("ac", 10),
                initiative=0,
                position={"x": 8, "y": j},
                conditions=[],
                resources={"movement_used": 0, "attack_bonus": enemy.get("attack_bonus", 4), "damage": enemy.get("damage", "1d6")},
                tactics=enemy.get("tactics", {}),
            )
            self.db.add(c)
            combatants.append(c)
        self.db.flush()

        # initiative
        for i, c in enumerate(combatants):
            if c.type == "pc" and c.session_character_id:
                character = self._load_character(self.db.get(models.SessionCharacter, c.session_character_id).character_id)
                derived = derived_stats(character)
                c.initiative = self.rng.randint(1, 20) + derived["modifiers"].get("dex", 0)
            else:
                enemy_idx = i - len(session_characters)
                enemy = enemies[enemy_idx] if 0 <= enemy_idx < len(enemies) else {}
                c.initiative = self.rng.randint(1, 20) + enemy.get("dex_mod", 2)
        ordered = sorted(combatants, key=lambda c: (-c.initiative, 0 if c.type == "pc" else 1))
        encounter.active_combatant_id = ordered[0].id if ordered else None
        encounter.turn_index = 0

        session.mode = "combat"
        self._append_event(session.id, "combat_start", "Combat begins!", speaker="Dungeon Master", data={"encounter_id": encounter.id})
        self.db.commit()
        return self.get_public_state(session.id)

    def _next_combat_turn(self, session):
        from autodm.db import models

        encounter = self.db.query(models.Encounter).filter(models.Encounter.session_id == session.id, models.Encounter.status == "active").first()
        if not encounter:
            return
        combatants = self.db.query(models.Combatant).filter(models.Combatant.encounter_id == encounter.id).all()
        ordered = sorted(combatants, key=lambda c: (-c.initiative))
        active_idx = next((i for i, c in enumerate(ordered) if c.id == encounter.active_combatant_id), 0)
        active_idx = (active_idx + 1) % len(ordered)
        # find next living combatant
        for _ in range(len(ordered)):
            candidate = ordered[active_idx]
            if candidate.hp > 0:
                encounter.active_combatant_id = candidate.id
                encounter.turn_index = active_idx
                # reset resources for that combatant
                resources = dict(candidate.resources or {})
                resources["movement_used"] = 0
                resources["action_used"] = False
                resources["bonus_action_used"] = False
                resources["reaction_used"] = False
                candidate.resources = resources
                return
            active_idx = (active_idx + 1) % len(ordered)
        # no living combatants — shouldn't happen

    def _cmd_end_turn(self, session, payload):
        from autodm.db import models

        encounter = self.db.query(models.Encounter).filter(models.Encounter.session_id == session.id, models.Encounter.status == "active").first()
        if not encounter:
            # not in combat — nothing to do
            return self.get_public_state(session.id)
        self._next_combat_turn(session)
        # check victory/defeat
        self._check_encounter_end(session, encounter)
        self.db.commit()
        return self.get_public_state(session.id)

    def _check_encounter_end(self, session, encounter):
        from autodm.db import models

        combatants = self.db.query(models.Combatant).filter(models.Combatant.encounter_id == encounter.id).all()
        living = [c for c in combatants if c.hp > 0]
        pcs = [c for c in living if c.type == "pc"]
        npcs = [c for c in living if c.type == "npc"]
        if not pcs:
            encounter.status = "defeat"
            session.mode = "exploration"
            session.status = "defeated"
            self._append_event(session.id, "combat_end", "The party has fallen...", speaker="Dungeon Master", data={"outcome": "defeat"})
            return
        if not npcs:
            encounter.status = "victory"
            session.mode = "exploration"
            self._append_event(session.id, "combat_end", "Combat victory! The area is clear.", speaker="Dungeon Master", data={"outcome": "victory"})
            return

    def _cmd_attack(self, session, payload):
        from autodm.db import models

        encounter = self.db.query(models.Encounter).filter(models.Encounter.session_id == session.id, models.Encounter.status == "active").first()
        if not encounter:
            raise EngineError("no_encounter", "no active encounter")
        attacker_id = payload.get("attacker_id") or encounter.active_combatant_id
        target_id = payload.get("target_id")
        attacker = self.db.query(models.Combatant).filter(models.Combatant.id == attacker_id).first()
        target = self.db.query(models.Combatant).filter(models.Combatant.id == target_id).first()
        if not attacker or not target:
            raise EngineError("invalid_target", "invalid attacker or target")
        if attacker.type != "pc":
            raise EngineError("not_your_turn", "not a player turn")
        if attacker.hp <= 0:
            raise EngineError("down", "attacker is down")

        # resolve attack
        if attacker.session_character_id:
            character = self._load_character(self.db.get(models.SessionCharacter, attacker.session_character_id).character_id)
            derived = derived_stats(character)
            attack_bonus = derived["proficiency_bonus"] + derived["modifiers"].get("str", 0)
            damage = "1d6"
            damage_mod = derived["modifiers"].get("str", 0)
        else:
            resources = attacker.resources or {}
            attack_bonus = resources.get("attack_bonus", 4)
            damage = resources.get("damage", "1d6")
            damage_mod = 0

        from autodm.domain.combat import resolve_attack

        result = resolve_attack(self.rng, attack_bonus, target.ac, damage, damage_mod)
        target.hp = max(0, target.hp - result["damage"])
        if result["crit"]:
            self._append_event(session.id, "combat_attack", f"{attacker.name} crits {target.name} for {result['damage']} damage!", speaker="Dungeon Master", data={"damage": result["damage"], "crit": True})
        elif result["hit"]:
            self._append_event(session.id, "combat_attack", f"{attacker.name} hits {target.name} for {result['damage']} damage.", speaker="Dungeon Master", data={"damage": result["damage"]})
        else:
            self._append_event(session.id, "combat_attack", f"{attacker.name} misses {target.name}.", speaker="Dungeon Master")

        # spend action
        resources = dict(attacker.resources or {})
        resources["action_used"] = True
        attacker.resources = resources

        self._check_encounter_end(session, encounter)
        self.db.commit()
        return self.get_public_state(session.id)

    def _cmd_move(self, session, payload):
        from autodm.db import models

        encounter = self.db.query(models.Encounter).filter(models.Encounter.session_id == session.id, models.Encounter.status == "active").first()
        if not encounter:
            raise EngineError("no_encounter", "no active encounter")
        target_id = payload.get("target_id") or encounter.active_combatant_id
        target = self.db.query(models.Combatant).filter(models.Combatant.id == target_id).first()
        if not target:
            raise EngineError("invalid_target", "invalid target")
        new_pos = payload.get("position", {})
        resources = dict(target.resources or {})
        movement = resources.get("movement_budget", 6)
        used = resources.get("movement_used", 0)
        if used >= movement:
            raise EngineError("movement_exhausted", "movement budget exhausted")
        resources["movement_used"] = used + 1
        target.resources = resources
        target.position = new_pos or target.position
        self.db.commit()
        return self.get_public_state(session.id)

    def _cmd_cast_spell(self, session, payload):
        from autodm.db import models

        spell_name = payload.get("spell_name")
        character_id = payload.get("actor_id") or session.active_character_id
        character = self._load_character(character_id)
        if not character:
            raise EngineError("not_found", "character not found", 404)
        derived = derived_stats(character)
        klass = CLASSES.get(character.klass, {})
        if not klass.get("spellcasting"):
            raise EngineError("not_a_caster", "character cannot cast spells")
        # find spell in known spells
        known = character.spells_known or []
        spell = next((s for s in known if (s.get("name") or s) == spell_name), None)
        if not spell:
            raise EngineError("unknown_spell", f"spell {spell_name!r} not known")
        spell_dict = spell if isinstance(spell, dict) else {"name": spell}
        slot_level = spell_dict.get("level", 1)
        if slot_level == 0:
            # cantrip
            return self._resolve_spell_effects(session, character, spell_dict, 0)
        # consume slot
        slots_used = dict(session_character_snapshot(self._get_session_character(session, character_id), character).get("slots_used", {}))
        max_slots = derived["spell_slots"].get(slot_level, 0)
        used = slots_used.get(slot_level, 0)
        if used >= max_slots:
            raise EngineError("no_slots", f"no level {slot_level} slots remaining")
        sc = self._get_session_character(session, character_id)
        snap = dict(sc.snapshot or {})
        slots_used[slot_level] = used + 1
        snap["slots_used"] = slots_used
        sc.snapshot = snap
        return self._resolve_spell_effects(session, character, spell_dict, slot_level)

    def _resolve_spell_effects(self, session, character, spell_dict, slot_level):
        sc = self._get_session_character(session, character.id)
        self._append_event(session.id, "spell_cast", f"{character.name} casts {spell_dict.get('name', 'spell')}!", speaker="Dungeon Master", data={"spell": spell_dict.get("name"), "slot_level": slot_level})
        # simple effect: damage or heal
        effect = spell_dict.get("effect", {})
        self.db.commit()
        return self.get_public_state(session.id)

    def _cmd_use_item(self, session, payload):
        from autodm.db import models

        item_name = payload.get("item_name")
        character_id = payload.get("actor_id") or session.active_character_id
        character = self._load_character(character_id)
        items = character.inventory or []
        target = next((i for i in items if i.get("name") == item_name), None)
        if not target:
            raise EngineError("not_found", f"item {item_name!r} not found", 404)
        # simple consumption
        qty = int(target.get("quantity", 1)) - 1
        if qty <= 0:
            items = [i for i in items if i.get("name") != item_name]
        else:
            target["quantity"] = qty
            items = [target if i.get("name") == item_name else i for i in items]
        character.inventory = items
        sc = self._get_session_character(session, character_id)
        self._sync_session_character(sc, character)
        self._append_event(session.id, "item_use", f"{character.name} uses {item_name}", speaker="Dungeon Master")
        self.db.commit()
        return self.get_public_state(session.id)

    def _cmd_dialogue_choice(self, session, payload):
        from autodm.db import models

        choice_id = payload.get("choice_id")
        node = next((n for n in self._node_map(self._load_adventure(session.adventure_id, session.adventure_revision)).values() if n.get("id") == session.current_node_id), None)
        action = next((a for a in (node.get("actions", []) if node else []) if a.get("id") == choice_id), None)
        if not action:
            raise EngineError("unknown_choice", "dialogue choice not found")
        target = action.get("target_node_id")
        return self._transition_to(session, target, event_text=action.get("transition_text"))

    def _cmd_rest(self, session, payload):
        from autodm.db import models

        rest_type = payload.get("type", "short_rest")
        sc = self._active_character(session)
        character = self._load_character(sc.character_id)
        derived = derived_stats(character)
        snap = dict(sc.snapshot or {})
        max_hp = snap.get("max_hp", derived["max_hp"])
        if rest_type == "short_rest":
            # recover half of max HP (simple)
            heal = max(1, max_hp // 2)
            snap["hp"] = min(max_hp, snap.get("hp", 0) + heal)
            # clear conditions except exhaustion
            character.conditions = [c for c in (character.conditions or []) if c not in ("exhausted",)]
            self._append_event(session.id, "rest", f"{character.name} takes a short rest (healed {heal} HP).", speaker="Dungeon Master")
        else:
            # long rest: full HP, full slots
            snap["hp"] = max_hp
            snap["slots_used"] = {}
            character.conditions = []
            self._append_event(session.id, "rest", f"{character.name} takes a long rest (fully restored).", speaker="Dungeon Master")
        sc.snapshot = snap
        character.conditions = character.conditions or []
        self._sync_session_character(sc, character)
        self.db.commit()
        return self.get_public_state(session.id)

    def _cmd_level_up(self, session, payload):
        from autodm.db import models

        character_id = payload.get("actor_id") or session.active_character_id
        character = self._load_character(character_id)
        if not character:
            raise EngineError("not_found", "character not found", 404)
        from autodm.domain.rules import next_level_xp, xp_for_level

        next_xp = next_level_xp(character.level)
        if next_xp is None:
            raise EngineError("max_level", "already at max level")
        if (character.xp or 0) < next_xp:
            raise EngineError("not_enough_xp", f"need {next_xp} XP to reach level {character.level + 1} (have {character.xp})", 409)
        character.level += 1
        self._append_event(session.id, "level_up", f"{character.name} reaches level {character.level}!", speaker="Dungeon Master", data={"level": character.level})
        sc = self._get_session_character(session, character_id)
        if sc:
            snap = dict(sc.snapshot or {})
            derived = derived_stats(character)
            old_max = snap.get("max_hp", derived["max_hp"])
            snap["max_hp"] = derived["max_hp"]
            snap["hp"] = min(snap.get("hp", 0) + max(0, derived["max_hp"] - old_max), derived["max_hp"])
            sc.snapshot = snap
            self._sync_session_character(sc, character)
        self.db.commit()
        return self.get_public_state(session.id)

    def _cmd_set_active_character(self, session, payload):
        character_id = payload.get("character_id")
        sc = self._get_session_character(session, character_id)
        if not sc:
            raise EngineError("not_found", "character not in session", 404)
        session.active_character_id = character_id
        self.db.commit()
        return self.get_public_state(session.id)

    def _cmd_advance_adventure(self, session, payload):
        from autodm.db import models

        campaign = self.db.get(models.Campaign, session.campaign_id)
        if not campaign:
            raise EngineError("not_found", "campaign not found", 404)
        # find next adventure
        adventures = self.db.query(models.CampaignAdventure).filter(models.CampaignAdventure.campaign_id == campaign.id).order_by(models.CampaignAdventure.position).all()
        current_idx = next((i for i, ca in enumerate(adventures) if ca.adventure_id == session.adventure_id), None)
        next_ca = None
        if current_idx is not None and current_idx + 1 < len(adventures):
            next_ca = adventures[current_idx + 1]
        if not next_ca:
            raise EngineError("no_next", "no next adventure")
        # mark current complete
        current = next((ca for ca in adventures if ca.adventure_id == session.adventure_id), None)
        if current:
            current.outcome = "success"
        # start next adventure session
        new_session = self.create_session(campaign.id, next_ca.adventure_id, session.party_id)
        return new_session

    def _cmd_journal_update(self, session, payload):
        text = payload.get("text", "")
        self._append_event(session.id, "journal", text, speaker="Dungeon Master")
        self.db.commit()
        return self.get_public_state(session.id)
