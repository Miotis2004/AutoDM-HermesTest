#!/usr/bin/env python3
"""Seed the SRD 5.1 ruleset and content corpus.

Creates the 'srd-5.1' ruleset and imports curated SRD content records.
Idempotent: existing records are updated in place.
"""
from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from autodm.db.session import SessionLocal, init_db
from autodm.db import models
from autodm.services.content_import import import_records

RULESET = {
    "id": "srd-5.1",
    "name": "D&D 5e SRD 5.1",
    "version": "5.1",
    "license": "CC BY 4.0",
    "description": "System Reference Document 5.1 — 2014-compatible D&D 5e rules baseline.",
}

RECORDS = [
    # Races
    {"id": "race-human", "kind": "race", "name": "Human", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["race"], "description": "A well-rounded human.",
     "mechanics": {"mods": {"str": 1, "dex": 1, "con": 1, "int": 1, "wis": 1, "cha": 1}, "speed": 30, "size": "medium", "languages": ["common"], "senses": ""}},
    {"id": "race-elf", "kind": "race", "name": "Elf", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["race"], "description": "An agile, long-lived elf.",
     "mechanics": {"mods": {"dex": 2, "int": 1}, "speed": 30, "size": "medium", "languages": ["common", "elvish"], "senses": "darkvision 60ft"}},
    {"id": "race-dwarf", "kind": "race", "name": "Dwarf", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["race"], "description": "A hardy, durable dwarf.",
     "mechanics": {"mods": {"str": 2, "con": 1}, "speed": 25, "size": "medium", "languages": ["common", "dwarvish"], "senses": ""}},
    {"id": "race-halfling", "kind": "race", "name": "Halfling", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["race"], "description": "A small, lucky halfling.",
     "mechanics": {"mods": {"dex": 2, "cha": 1}, "speed": 25, "size": "small", "languages": ["common", "halfling"], "senses": ""}},
    {"id": "race-dragonborn", "kind": "race", "name": "Dragonborn", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["race"], "description": "A proud dragonborn.",
     "mechanics": {"mods": {"str": 2, "cha": 1}, "speed": 30, "size": "medium", "languages": ["common", "draconic"], "senses": "darkvision 60ft"}},
    {"id": "race-tiefling", "kind": "race", "name": "Tiefling", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["race"], "description": "A fiendish tiefling.",
     "mechanics": {"mods": {"int": 1, "cha": 2}, "speed": 30, "size": "medium", "languages": ["common", "infernal"], "senses": "darkvision 60ft"}},
    {"id": "race-gnome", "kind": "race", "name": "Gnome", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["race"], "description": "A curious gnome.",
     "mechanics": {"mods": {"int": 2, "wis": 1}, "speed": 25, "size": "small", "languages": ["common", "gnomish"], "senses": ""}},
    {"id": "race-orc", "kind": "race", "name": "Orc", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["race"], "description": "A brutal orc.",
     "mechanics": {"mods": {"str": 2, "con": 1}, "speed": 30, "size": "medium", "languages": ["common", "orc"], "senses": "darkvision 60ft"}},
    # Classes
    {"id": "class-fighter", "kind": "class", "name": "Fighter", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["class", "martial"], "description": "A master of weapon combat.",
     "mechanics": {"hit_die": 10, "saving_throws": ["str", "con"], "primary": "str", "armor_proficiency": ["light", "medium", "heavy"], "weapon_proficiency": ["simple", "martial"]}},
    {"id": "class-wizard", "kind": "class", "name": "Wizard", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["class", "spellcaster"], "description": "A scholar of arcane magic.",
     "mechanics": {"hit_die": 6, "saving_throws": ["int", "wis"], "primary": "int", "armor_proficiency": [], "weapon_proficiency": ["dagger", "dart", "sling", "quarterstaff", "light crossbow"]}},
    {"id": "class-cleric", "kind": "class", "name": "Cleric", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["class", "spellcaster"], "description": "A divine healer and protector.",
     "mechanics": {"hit_die": 8, "saving_throws": ["wis", "cha"], "primary": "wis", "armor_proficiency": ["light", "medium"], "weapon_proficiency": ["mace", "warhammer", "flail", "morning star", "light mace", "mace", "hammer", "javelin"]}},
    {"id": "class-rogue", "kind": "class", "name": "Rogue", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["class", "martial"], "description": "A cunning and stealthy operative.",
     "mechanics": {"hit_die": 8, "saving_throws": ["dex", "int"], "primary": "dex", "armor_proficiency": ["light"], "weapon_proficiency": ["dagger", "shortsword", "rapier", "shortbow", "longbow", "crossbow", "sling"]}},
    # Spells
    {"id": "spell-fire-bolt", "kind": "spell", "name": "Fire Bolt", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["spell", "cantrip"], "description": "A bolt of fire.",
     "mechanics": {"level": 0, "school": "evocation", "range": "120ft", "components": ["V", "S", "M"], "duration": "instant", "classes": ["wizard", "sorcerer", "warlock"], "effect": {"type": "damage", "dice": "1d10", "damage_type": "fire"}}},
    {"id": "spell-magic-missile", "kind": "spell", "name": "Magic Missile", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["spell", "cantrip"], "description": "A missile of searing light.",
     "mechanics": {"level": 0, "school": "evocation", "range": "120ft", "components": ["V", "S"], "duration": "instant", "classes": ["wizard", "sorcerer", "warlock", "cleric", "druid"], "effect": {"type": "damage", "dice": "3d4", "damage_type": "force"}}},
    {"id": "spell-cure-wounds", "kind": "spell", "name": "Cure Wounds", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["spell", "1st"], "description": "Healing.",
     "mechanics": {"level": 1, "school": "evocation", "range": "60ft", "components": ["V", "S"], "duration": "instant", "classes": ["cleric", "druid"], "effect": {"type": "heal", "dice": "1d8", "per_level": 1}}},
    {"id": "spell-shield", "kind": "spell", "name": "Shield", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["spell", "1st"], "description": "An extra layer of protection.",
     "mechanics": {"level": 1, "school": "abjuration", "range": "self", "components": ["V", "S"], "duration": "1 round", "classes": ["wizard", "cleric", "druid", "paladin", "ranger"], "effect": {"type": "ac_bonus", "value": 5}}},
    # Monsters
    {"id": "monster-goblin", "kind": "monster", "name": "Goblin", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["monster", "low"], "description": "A small, vicious creature.",
     "mechanics": {"hp": 7, "ac": 15, "str": 8, "dex": 14, "con": 10, "int": 10, "wis": 8, "cha": 8, "speed": 30, "size": "small", "type": "humanoid", "ac_type": "leather armor", "attacks": [{"name": "Scimitar", "damage": "5 (1d6+2)", "type": "slashing"}], "xp": 50}},
    {"id": "monster-skeleton", "kind": "monster", "name": "Skeleton", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["monster", "undead"], "description": "An undead skeleton.",
     "mechanics": {"hp": 13, "ac": 13, "str": 13, "dex": 13, "con": 15, "int": 3, "wis": 13, "cha": 3, "speed": 30, "size": "medium", "type": "undead", "ac_type": "chain mail", "attacks": [{"name": "Scimitar", "damage": "5 (1d6+3)", "type": "slashing"}], "xp": 50}},
    {"id": "monster-orc-warrior", "kind": "monster", "name": "Orc Warrior", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["monster", "humanoid"], "description": "A brutal orc warrior.",
     "mechanics": {"hp": 15, "ac": 13, "str": 15, "dex": 12, "con": 14, "int": 10, "wis": 11, "cha": 10, "speed": 30, "size": "medium", "type": "humanoid", "ac_type": "light armor", "attacks": [{"name": "Greataxe", "damage": "7 (1d12+4)", "type": "slashing"}], "xp": 100}},
    # Weapons
    {"id": "weapon-longsword", "kind": "weapon", "name": "Longsword", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["weapon", "martial"], "description": "A versatile martial sword.",
     "mechanics": {"type": "martial", "damage": "1d8", "damage_type": "slashing", "range": "melee", "versatile": "1d10"}},
    {"id": "weapon-shortsword", "kind": "weapon", "name": "Shortsword", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["weapon", "martial"], "description": "A nimble martial sword.",
     "mechanics": {"type": "martial", "damage": "1d6", "damage_type": "piercing", "range": "melee"}},
    {"id": "weapon-longbow", "kind": "weapon", "name": "Longbow", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["weapon", "martial"], "description": "A ranged martial weapon.",
     "mechanics": {"type": "martial", "damage": "1d8", "damage_type": "piercing", "range": "ranged", "range_normal": "150/600"}},
    {"id": "weapon-mace", "kind": "weapon", "name": "Mace", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["weapon", "simple"], "description": "A simple weapon.",
     "mechanics": {"type": "simple", "damage": "1d6", "damage_type": "bludgeoning", "range": "melee"}},
    # Armor
    {"id": "armor-leather", "kind": "armor", "name": "Leather Armor", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["armor", "light"], "description": "Light armor.",
     "mechanics": {"ac": 11, "type": "light", "dex_cap": None, "stealth_disadvantage": False}},
    {"id": "armor-chain", "kind": "armor", "name": "Chain Mail", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["armor", "heavy"], "description": "Heavy armor.",
     "mechanics": {"ac": 16, "type": "heavy", "dex_cap": 0, "stealth_disadvantage": True}},
    {"id": "armor-shield", "kind": "armor", "name": "Shield", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["armor", "shield"], "description": "A shield.",
     "mechanics": {"ac": 2, "type": "shield"}},
    # Backgrounds
    {"id": "background-soldier", "kind": "background", "name": "Soldier", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["background"], "description": "A soldier.",
     "mechanics": {"skills": ["athletics", "intimidation"], "tool_proficiency": ["military equipment"], "feature": "military training"}},
    {"id": "background-sage", "kind": "background", "name": "Sage", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["background"], "description": "A sage.",
     "mechanics": {"skills": ["history", "arcana"], "tool_proficiency": ["calligraphy"], "feature": "researcher"}},
    # Conditions
    {"id": "condition-blinded", "kind": "condition", "name": "Blinded", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["condition"], "description": "A blinded creature cannot see.",
     "mechanics": {"effect": "attack_disadvantage"}},
    {"id": "condition-poisoned", "kind": "condition", "name": "Poisoned", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["condition"], "description": "A poisoned creature has disadvantage on attack rolls and ability checks.",
     "mechanics": {"effect": "attack_disadvantage"}},
    {"id": "condition-prone", "kind": "condition", "name": "Prone", "ruleset_id": "srd-5.1",
     "source": "SRD", "source_version": "5.1", "license": "CC BY 4.0",
     "tags": ["condition"], "description": "A prone creature has disadvantage on attack rolls.",
     "mechanics": {"effect": "attack_disadvantage"}},
]


def main() -> int:
    init_db()
    with SessionLocal() as db:
        # ruleset
        existing = db.get(models.Ruleset, RULESET["id"])
        if not existing:
            db.add(models.Ruleset(**RULESET))
            db.commit()
            print("ruleset created:", RULESET["id"])
        else:
            existing.name = RULESET["name"]
            existing.version = RULESET["version"]
            existing.license = RULESET["license"]
            existing.description = RULESET["description"]
            db.commit()
            print("ruleset updated:", RULESET["id"])
        results = import_records(db, RECORDS)
        print("content import:", results)
    return 0


if __name__ == "__main__":
    sys.exit(main())
