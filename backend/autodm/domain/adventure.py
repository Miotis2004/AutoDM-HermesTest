"""Adventure graph format: schema, validation, predicates, effects."""
from __future__ import annotations

import hashlib
import json

SCHEMA_VERSION = "1.0.0"

NODE_TYPES = {"location", "dialogue", "combat", "puzzle", "trap", "shop", "rest", "ending", "travel", "objective", "environment"}
ACTION_KINDS = {"transition", "check", "dialogue", "use", "inspect", "move", "spell", "item", "rest", "interact", "combat_start", "custom"}

PREDICATE_OPS = {"eq", "ne", "lt", "lte", "gt", "gte", "has_item", "has_condition", "has_feature", "visited", "objective_state", "encounter_state", "all", "any", "not"}

EFFECT_TYPES = {
    "set_flag", "increment_flag", "journal_entry", "reveal_clue", "grant_item", "remove_item",
    "grant_xp", "grant_currency", "damage", "heal", "add_condition", "remove_condition",
    "change_disposition", "spawn_encounter", "advance_time", "update_objective", "transition_node",
    "complete_adventure",
}


class AdventureError(ValueError):
    pass


def definition_hash(definition: dict) -> str:
    canonical = json.dumps(definition, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def validate_structure(definition: dict) -> dict:
    """Validate an adventure graph definition. Returns {valid, errors, warnings}."""
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(definition, dict):
        return {"valid": False, "errors": ["definition must be an object"], "warnings": []}
    if definition.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"unsupported schema_version: {definition.get('schema_version')!r}")
    if not definition.get("id"):
        errors.append("missing adventure id")
    if not definition.get("title"):
        errors.append("missing title")
    if not definition.get("start_node_id"):
        errors.append("missing start_node_id")
    nodes = definition.get("nodes")
    if not isinstance(nodes, list) or not nodes:
        errors.append("nodes must be a non-empty list")
        nodes = []

    ids = set()
    for n in nodes:
        if not isinstance(n, dict):
            errors.append("node must be an object")
            continue
        nid = n.get("id")
        if not nid:
            errors.append("node missing id")
            continue
        if nid in ids:
            errors.append(f"duplicate node id: {nid}")
        ids.add(nid)
        ntype = n.get("type", "location")
        if ntype not in NODE_TYPES:
            errors.append(f"node {nid}: unknown type {ntype!r}")
        if not n.get("narration") and ntype != "ending":
            warnings.append(f"node {nid}: missing narration")
        for a in n.get("actions", []):
            kind = a.get("kind", "transition")
            if kind not in ACTION_KINDS:
                errors.append(f"node {nid}: unknown action kind {kind!r}")
            if kind == "transition" and not a.get("target_node_id"):
                errors.append(f"node {nid}: action {a.get('id')} missing target_node_id")

    start = definition.get("start_node_id")
    if start and start not in ids:
        errors.append(f"start node {start!r} does not exist")

    # reference checks
    node_map = {n["id"]: n for n in nodes if isinstance(n, dict) and n.get("id")}
    for n in nodes:
        if not isinstance(n, dict):
            continue
        for a in n.get("actions", []) or []:
            if not isinstance(a, dict):
                continue
            target = a.get("target_node_id")
            if target and target not in ids:
                errors.append(f"node {n['id']}: action {a.get('id')} targets missing node {target!r}")
            for outcome_key in ("success", "failure"):
                outcome = a.get("outcomes", {}).get(outcome_key)
                if isinstance(outcome, dict):
                    t = outcome.get("target_node_id")
                    if t and t not in ids:
                        errors.append(f"node {n['id']}: outcome {outcome_key} targets missing node {t!r}")

    # ending reachability
    has_ending = any((n.get("type") == "ending") for n in nodes if isinstance(n, dict))
    if not has_ending:
        warnings.append("no ending node")

    # visit counting for loops
    return {"valid": not errors, "errors": errors, "warnings": warnings}


def resolve_path(path: str, context: dict):
    """Resolve a state path like 'adventure.flags.clue_found' or 'session.flags.x'."""
    if not path:
        return None
    parts = path.split(".")
    cur = context
    for p in parts:
        if isinstance(cur, dict):
            if p in cur:
                cur = cur[p]
                continue
            return None
        elif isinstance(cur, (list, tuple)):
            try:
                cur = cur[int(p)]
                continue
            except Exception:
                return None
        else:
            return None
    return cur


def evaluate_predicate(predicate: dict | None, context: dict) -> bool:
    """Evaluate a predicate dict. Missing/invalid -> False (safe default)."""
    if predicate is None:
        return True
    if not isinstance(predicate, dict):
        return False
    op = predicate.get("op")
    if op == "all":
        return all(evaluate_predicate(p, context) for p in predicate.get("args", []))
    if op == "any":
        return any(evaluate_predicate(p, context) for p in predicate.get("args", []))
    if op == "not":
        return not evaluate_predicate(predicate.get("arg"), context)
    if op in ("eq", "ne", "lt", "lte", "gt", "gte"):
        path = predicate.get("path")
        value = predicate.get("value")
        if not path:
            return False
        actual = resolve_path(path, context)
        if actual is None:
            if op == "ne":
                return True
            return False
        try:
            if op == "eq":
                return actual == value
            if op == "ne":
                return actual != value
            if op == "lt":
                return actual < value
            if op == "lte":
                return actual <= value
            if op == "gt":
                return actual > value
            if op == "gte":
                return actual >= value
        except Exception:
            return False
        return False
    if op == "has_item":
        item = predicate.get("item")
        inv = resolve_path(predicate.get("path", "actor.inventory"), context)
        if isinstance(inv, list):
            return any((i.get("name") == item or i.get("id") == item) for i in inv if isinstance(i, dict))
        return False
    if op == "has_condition":
        cond = predicate.get("condition")
        conds = resolve_path(predicate.get("path", "actor.conditions"), context)
        if isinstance(conds, list):
            return cond in conds
        return False
    if op == "has_feature":
        feat = predicate.get("feature")
        feats = resolve_path(predicate.get("path", "actor.features"), context)
        if isinstance(feats, list):
            return feat in feats
        return False
    if op == "visited":
        node = predicate.get("node_id")
        visits = resolve_path("adventure.node_visits", context)
        if isinstance(visits, dict):
            return visits.get(node, 0) > 0
        return False
    if op == "objective_state":
        key = predicate.get("key")
        state = predicate.get("state")
        objs = resolve_path("adventure.objectives", context)
        if isinstance(objs, dict):
            return objs.get(key, {}).get("state") == state
        return False
    if op == "encounter_state":
        state = predicate.get("state")
        enc = resolve_path("adventure.encounter_state", context)
        return enc == state
    return False


def check_action_available(action: dict, context: dict) -> tuple[bool, str]:
    """Check action availability; returns (available, reason)."""
    when = action.get("when")
    if when is not None and not evaluate_predicate(when, context):
        return False, "condition not met"
    if action.get("actor") and action.get("actor") != context.get("actor_id"):
        return False, "not your turn"
    if action.get("repeat") == "once":
        if context.get("action_used", False):
            return False, "already used"
    return True, ""
