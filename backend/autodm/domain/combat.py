"""Combat engine primitives — initiative, attacks, damage, conditions."""
from __future__ import annotations

import random

CONDITIONS = {
    "prone", "stunned", "unconscious", "incapacitated", "poisoned", "frightened",
    "grappled", "restrained", "blinded", "deafened", "slowed", "petrified",
    "exhausted", "concentrating",
}


def initiative_roll(rng: random.Random, dex_mod: int) -> int:
    return rng.randint(1, 20) + dex_mod


def build_initiative_order(combatants: list[dict], rng: random.Random) -> list[dict]:
    """Sort combatants by initiative (highest first), stable tie-break by input order."""
    for i, c in enumerate(combatants):
        dex_mod = c.get("dex_mod", 0)
        c["initiative"] = initiative_roll(rng, dex_mod)
        c["initiative_order_idx"] = i
    return sorted(combatants, key=lambda c: (-c["initiative"], c["initiative_order_idx"]))


def damage_modifier(klass: str, str_mod: int, con_mod: int) -> int:
    return str_mod


def apply_damage_to_hp(combatant: dict, amount: int, temp_hp: int | None = None) -> tuple[int, int]:
    """Apply damage to temp HP first, then HP. Returns (remaining, temp_hp_used)."""
    temp = combatant.get("temp_hp", temp_hp if temp_hp is not None else 0)
    if temp <= 0:
        temp = combatant.get("temp_hp", 0)
    if amount <= 0:
        return 0, 0
    absorbed = min(temp, amount)
    temp -= absorbed
    combatant["temp_hp"] = temp
    amount -= absorbed
    if amount > 0:
        combatant["hp"] = max(0, combatant.get("hp", 0) - amount)
    return amount, absorbed


def attack_hit(rng: random.Random, attack_bonus: int, target_ac: int) -> tuple[bool, int, int]:
    """Resolve an attack. Returns (hit, roll, total)."""
    roll = rng.randint(1, 20)
    total = roll + attack_bonus
    crit = roll == 20
    return (total >= target_ac or crit), roll, total


def critical_multiplier(roll: int) -> int:
    return 2 if roll == 20 else 1


def resolve_attack(rng: random.Random, attack_bonus: int, target_ac: int, damage_dice: str, damage_mod: int) -> dict:
    hit, roll, total = attack_hit(rng, attack_bonus, target_ac)
    crit = roll == 20
    if not hit:
        return {"hit": False, "roll": roll, "total": total, "crit": False, "damage": 0}
    # roll damage dice
    import re
    dm = re.fullmatch(r"(\d*)d(\d+)", damage_dice)
    if not dm:
        raise ValueError(f"bad damage dice: {damage_dice}")
    count = int(dm.group(1)) if dm.group(1) else 1
    sides = int(dm.group(2))
    if crit:
        count *= 2
    rolls = [rng.randint(1, sides) for _ in range(count)]
    damage = sum(rolls) + damage_mod
    return {"hit": True, "roll": roll, "total": total, "crit": crit, "damage": damage, "damage_rolls": rolls}


def move_budget_used(combatant: dict, distance: int = 1) -> dict:
    """Consume movement. Distance in grid cells (5ft each)."""
    combatant.setdefault("resources", {})
    used = combatant["resources"].get("movement_used", 0) + distance
    combatant["resources"]["movement_used"] = used
    return combatant["resources"]
