"""D&D 5e (2014 SRD 5.1) rules profile — derived statistics and validation."""
from __future__ import annotations

import math

ABILITY_NAMES = ["str", "dex", "con", "int", "wis", "cha"]
ABILITY_FULL = {
    "str": "Strength", "dex": "Dexterity", "con": "Constitution",
    "int": "Intelligence", "wis": "Wisdom", "cha": "Charisma",
}

# SRD 2014 class hit dice and starting proficiencies (simplified reference data)
CLASSES = {
    "fighter": {
        "hit_die": 10,
        "proficiency_abilities": ["str", "dex"],
        "saving_throws": ["str", "con"],
        "equipment": ["chain_mail", "shield", "longsword", "battleaxe"],
        "spellcasting": False,
        "skills": ["athletics", "intimidation"],
    },
    "wizard": {
        "hit_die": 6,
        "proficiency_abilities": ["int"],
        "saving_throws": ["int", "wis"],
        "equipment": ["staff", "spellbook", "rope", "torch"],
        "spellcasting": True,
        "spellcasting_ability": "int",
        "skills": ["arcana", "history", "investigation", "medicine"],
    },
    "cleric": {
        "hit_die": 8,
        "proficiency_abilities": ["wis"],
        "saving_throws": ["wis", "cha"],
        "equipment": ["mace", "shield", "holy_symbol"],
        "spellcasting": True,
        "spellcasting_ability": "wis",
        "skills": ["medicine", "religion"],
    },
    "rogue": {
        "hit_die": 8,
        "proficiency_abilities": ["dex"],
        "saving_throws": ["dex", "int"],
        "equipment": ["dagger", "shortbow", "backpack"],
        "spellcasting": False,
        "skills": ["stealth", "sleight_of_hand", "perception", "deception"],
    },
    "bard": {
        "hit_die": 8,
        "proficiency_abilities": ["cha"],
        "saving_throws": ["dex", "cha"],
        "equipment": ["lute", "leather_armor", "backpack"],
        "spellcasting": True,
        "spellcasting_ability": "cha",
        "skills": ["charisma", "performance", "deception", "intimidation"],
    },
    "paladin": {
        "hit_die": 10,
        "proficiency_abilities": ["str", "cha"],
        "saving_throws": ["str", "cha"],
        "equipment": ["chain_mail", "shield", "longsword", "holy_symbol"],
        "spellcasting": True,
        "spellcasting_ability": "cha",
        "skills": ["intimidation", "athletics", "perception", "history"],
    },
    "ranger": {
        "hit_die": 10,
        "proficiency_abilities": ["str", "dex"],
        "saving_throws": ["str", "dex"],
        "equipment": ["longbow", "leather_armor", "quiver"],
        "spellcasting": True,
        "spellcasting_ability": "wis",
        "skills": ["perception", "survival", "stealth", "athletics"],
    },
    "barbarian": {
        "hit_die": 12,
        "proficiency_abilities": ["str"],
        "saving_throws": ["str", "con"],
        "equipment": ["greataxe", "torch"],
        "spellcasting": False,
        "skills": ["athletics", "intimidation"],
    },
    "monk": {
        "hit_die": 8,
        "proficiency_abilities": ["dex", "wis"],
        "saving_throws": ["str", "dex"],
        "equipment": ["short_sword", "monk_focus", "dagger"],
        "spellcasting": False,
        "skills": ["athletics", "perception", "sleight_of_hand", "stealth"],
    },
    "druid": {
        "hit_die": 8,
        "proficiency_abilities": ["wis"],
        "saving_throws": ["wis", "int"],
        "equipment": ["staff", "leather_armor", "pouch"],
        "spellcasting": True,
        "spellcasting_ability": "wis",
        "skills": ["nature", "perception", "survival", "medicine"],
    },
    "sorcerer": {
        "hit_die": 6,
        "proficiency_abilities": ["cha"],
        "saving_throws": ["dex", "cha"],
        "equipment": ["staff", "pouch", "torch"],
        "spellcasting": True,
        "spellcasting_ability": "cha",
        "skills": ["arcana", "deception", "intimidation", "performance"],
    },
    "warlock": {
        "hit_die": 8,
        "proficiency_abilities": ["cha"],
        "saving_throws": ["wis", "cha"],
        "equipment": ["dagger", "leather_armor", "pouch"],
        "spellcasting": True,
        "spellcasting_ability": "cha",
        "skills": ["arcana", "deception", "intimidation", "perception"],
    },
    "artificer": {
        "hit_die": 8,
        "proficiency_abilities": ["int", "dex"],
        "saving_throws": ["int", "dex"],
        "equipment": ["rapier", "leather_armor", "pouch"],
        "spellcasting": True,
        "spellcasting_ability": "int",
        "skills": ["arcana", "history", "investigation", "technology"],
    },
    "hunter": {
        "hit_die": 10,
        "proficiency_abilities": ["dex", "wis"],
        "saving_throws": ["str", "dex"],
        "equipment": ["longbow", "leather_armor", "quiver"],
        "spellcasting": False,
        "skills": ["perception", "survival", "stealth", "athletics"],
    },
    "champion": {
        "hit_die": 12,
        "proficiency_abilities": ["str"],
        "saving_throws": ["str", "con"],
        "equipment": ["greatsword", "shield", "leather_armor"],
        "spellcasting": False,
        "skills": ["athletics", "intimidation"],
    },
}

# SRD 2014 race table: ability modifiers, speed, size, languages, senses
RACES = {
    "human": {"mods": {"str": 1, "dex": 1, "con": 1, "int": 1, "wis": 1, "cha": 1}, "speed": 30, "size": "medium", "languages": ["any"], "senses": ""},
    "elf": {"mods": {"dex": 2, "int": 1}, "speed": 30, "size": "medium", "languages": ["common", "elven"], "senses": "darkvision 60ft"},
    "dwarf": {"mods": {"con": 2, "wis": 1}, "speed": 25, "size": "medium", "languages": ["common", "dwarvish"], "senses": ""},
    "halfling": {"mods": {"dex": 2, "cha": 1}, "speed": 25, "size": "small", "languages": ["common", "halfling"], "senses": ""},
    "dragonborn": {"mods": {"str": 2, "cha": 1}, "speed": 30, "size": "medium", "languages": ["common", "draconic"], "senses": "darkvision 60ft"},
    "aasimar": {"mods": {"int": 1, "wis": 1, "cha": 1}, "speed": 30, "size": "medium", "languages": ["common", "celestial"], "senses": "darkvision 60ft"},
    "half_orc": {"mods": {"str": 2, "con": 1}, "speed": 30, "size": "medium", "languages": ["common", "orc"], "senses": "darkvision 60ft"},
    "tiefling": {"mods": {"int": 1, "cha": 2}, "speed": 30, "size": "medium", "languages": ["common", "infernal"], "senses": "darkvision 60ft"},
    "gnome": {"mods": {"int": 2, "wis": 1}, "speed": 25, "size": "small", "languages": ["common", "gnomish"], "senses": ""},
    "orc": {"mods": {"str": 2, "con": 1}, "speed": 30, "size": "medium", "languages": ["common", "orc"], "senses": "darkvision 60ft"},
}

# Standard ability array
STANDARD_ARRAY = [15, 14, 13, 12, 10, 8]

# Point buy costs: score -> points
POINT_BUY_COST = {8: 0, 9: 1, 10: 2, 11: 3, 12: 4, 13: 5, 14: 7, 15: 9, 16: 10, 17: 12, 18: 14}
POINT_BUY_BUDGET = 27

# XP thresholds for levels 1-20 (SRD)
XP_THRESHOLDS = {
    1: 0, 2: 300, 3: 900, 4: 2700, 5: 6500, 6: 14000, 7: 23000, 8: 34000,
    9: 48000, 10: 64000, 11: 85000, 12: 100000, 13: 120000, 14: 140000,
    15: 165000, 16: 195000, 17: 225000, 18: 265000, 19: 305000, 20: 355000,
}

# Spell slots by level (SRD 2014 full casters)
SPELL_SLOTS = {
    1: {1: 2},
    2: {1: 3},
    3: {1: 4, 2: 2},
    4: {1: 4, 2: 3},
    5: {1: 4, 2: 3, 3: 2},
    6: {1: 4, 2: 3, 3: 3},
    7: {1: 4, 2: 3, 3: 3, 4: 1},
    8: {1: 4, 2: 3, 3: 3, 4: 2},
    9: {1: 4, 2: 3, 3: 3, 4: 3},
    10: {1: 4, 2: 3, 3: 3, 4: 3, 5: 1},
    11: {1: 4, 2: 3, 3: 3, 4: 3, 5: 2},
    12: {1: 4, 2: 3, 3: 3, 4: 3, 5: 2},
    13: {1: 4, 2: 3, 3: 3, 4: 3, 5: 2, 6: 1},
    14: {1: 4, 2: 3, 3: 3, 4: 3, 5: 2, 6: 1},
    15: {1: 4, 2: 3, 3: 3, 4: 3, 5: 2, 6: 1, 7: 1},
    16: {1: 4, 2: 3, 3: 3, 4: 3, 5: 2, 6: 1, 7: 1},
    17: {1: 4, 2: 3, 3: 3, 4: 3, 5: 2, 6: 1, 7: 1},
    18: {1: 4, 2: 3, 3: 3, 4: 3, 5: 2, 6: 1, 7: 1},
    19: {1: 4, 2: 3, 3: 3, 4: 3, 5: 2, 6: 1, 7: 2},
    20: {1: 4, 2: 3, 3: 3, 4: 3, 5: 2, 6: 1, 7: 2},
}


def ability_modifier(score: int) -> int:
    return (score - 10) // 2


def proficiency_bonus(level: int) -> int:
    if level < 1:
        return 2
    if level <= 4:
        return 2
    if level <= 8:
        return 3
    if level <= 12:
        return 4
    if level <= 16:
        return 5
    return 6


def xp_for_level(level: int) -> int:
    return XP_THRESHOLDS.get(level, 355000)


def next_level_xp(level: int) -> int | None:
    return XP_THRESHOLDS.get(level + 1)


def hit_die_average(hit_die: int) -> float:
    return (hit_die + 1) / 2.0


def calc_hp(klass: str, con_mod: int, level: int, con_score: int | None = None) -> int:
    hit_die = CLASSES.get(klass, {}).get("hit_die", 8)
    # level 1: max(1, hit_die + con_mod); later levels: avg + con_mod
    if level <= 1:
        return max(1, hit_die + con_mod)
    avg = (hit_die + 1) // 2
    return hit_die + con_mod + (avg + con_mod) * (level - 1)


def calc_ac(dex_mod: int, armor_ac: int, dex_cap: int | None = None, stealth: bool = False) -> int:
    cap = dex_cap if dex_cap is not None else 10
    if stealth:
        return armor_ac
    effective_dex = min(dex_mod, cap) if dex_cap is not None else dex_mod
    return armor_ac + effective_dex


def spell_dc(prof: int, caster_mod: int) -> int:
    return 8 + prof + caster_mod


def spell_attack_bonus(prof: int, caster_mod: int) -> int:
    return prof + caster_mod


def point_buy_cost(scores: dict[str, int]) -> int:
    total = 0
    for s in scores.values():
        if s not in POINT_BUY_COST:
            raise ValueError(f"invalid score {s}")
        total += POINT_BUY_COST[s]
    return total


def validate_scores(scores: dict[str, int], method: str = "standard_array") -> dict:
    """Validate ability scores; return {valid, errors, method}."""
    errors: list[str] = []
    if set(scores.keys()) != set(ABILITY_NAMES):
        errors.append("missing abilities")
        return {"valid": False, "errors": errors, "method": method}
    for k, v in scores.items():
        if not isinstance(v, int) or v < 1 or v > 20:
            errors.append(f"{k} out of range (1-20)")
    if errors:
        return {"valid": False, "errors": errors, "method": method}
    if method == "standard_array":
        values = sorted(scores.values(), reverse=True)
        if values != sorted(STANDARD_ARRAY, reverse=True):
            errors.append("standard array values must be 15,14,13,12,10,8")
    elif method == "point_buy":
        try:
            cost = point_buy_cost(scores)
        except ValueError as e:
            errors.append(str(e))
            return {"valid": False, "errors": errors, "method": method}
        if cost > POINT_BUY_BUDGET:
            errors.append(f"point buy cost {cost} exceeds budget {POINT_BUY_BUDGET}")
    elif method == "manual":
        pass
    elif method == "rolled":
        # nothing more to check beyond ranges
        pass
    else:
        errors.append(f"unknown scoring method: {method}")
    return {"valid": not errors, "errors": errors, "method": method}


def derived_stats(character) -> dict:
    """Compute derived statistics for a character (ORM object or dict)."""
    if isinstance(character, dict):
        scores = character.get("scores", {})
        klass = character.get("klass") or character.get("class") or "fighter"
        level = character.get("level", 1)
        race = character.get("race", "human")
    else:
        scores = character.scores
        klass = character.klass
        level = character.level
        race = character.race

    race_mods = RACES.get(race, {}).get("mods", {})
    final_scores = {}
    for ab in ABILITY_NAMES:
        base = scores.get(ab, 10)
        final_scores[ab] = base + race_mods.get(ab, 0)

    mods = {ab: ability_modifier(final_scores[ab]) for ab in ABILITY_NAMES}
    prof = proficiency_bonus(level)
    con_mod = mods["con"]
    max_hp = calc_hp(klass, con_mod, level)
    klass_data = CLASSES.get(klass, {})
    ac = 10 + mods["dex"]  # base AC; equipment adjusts later
    spell_save = None
    spell_atk = None
    if klass_data.get("spellcasting"):
        caster_ab = klass_data.get("spellcasting_ability", "int")
        spell_save = spell_dc(prof, mods[caster_ab])
        spell_atk = spell_attack_bonus(prof, mods[caster_ab])
    passive_perception = 10 + mods["wis"]
    spell_slots = SPELL_SLOTS.get(level, {}) if klass_data.get("spellcasting") else {}
    # apply equipment to AC
    equipment = character.get("equipment") if isinstance(character, dict) else getattr(character, "equipment", None)
    if equipment:
        ac = apply_equipment(ac, mods["dex"], equipment)
    return {
        "scores": final_scores,
        "base_scores": dict(scores),
        "modifiers": mods,
        "proficiency_bonus": prof,
        "max_hp": max_hp,
        "ac": ac,
        "passive_perception": passive_perception,
        "spell_save_dc": spell_save,
        "spell_attack": spell_atk,
        "speed": RACES.get(race, {}).get("speed", 30),
        "size": RACES.get(race, {}).get("size", "medium"),
        "languages": RACES.get(race, {}).get("languages", ["common"]),
        "senses": RACES.get(race, {}).get("senses", ""),
        "spell_slots": spell_slots,
        "hit_die": klass_data.get("hit_die", 8),
    }


def apply_equipment(ac: int, dex_mod: int, equipment: list[dict]) -> int:
    """Apply armor/shield effects to AC. Simple deterministic model."""
    armor_ac = 10 + dex_mod
    shield_bonus = 0
    has_armor = False
    for item in equipment:
        name = (item.get("name") or "").lower()
        if "shield" in name:
            shield_bonus = 2
        elif "chain_mail" in name:
            armor_ac = 16
            has_armor = True
        elif "plate" in name:
            armor_ac = 18
            has_armor = True
        elif "half_plate" in name:
            armor_ac = 15
            has_armor = True
        elif "leather" in name or "studded" in name:
            armor_ac = 11 + dex_mod
            has_armor = True
        elif "scale" in name:
            armor_ac = 14 + dex_mod
            has_armor = True
        elif "chain_shirt" in name:
            armor_ac = 13 + dex_mod
            has_armor = True
    if not has_armor:
        armor_ac = 10 + dex_mod
    return armor_ac + shield_bonus
