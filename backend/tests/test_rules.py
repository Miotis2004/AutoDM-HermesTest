"""Unit tests for the rules engine."""
from __future__ import annotations

import pytest

from autodm.domain.rules import (
    ability_modifier, proficiency_bonus, xp_for_level, next_level_xp,
    calc_hp, calc_ac, spell_dc, spell_attack_bonus, point_buy_cost,
    validate_scores, derived_stats, CLASSES, RACES, STANDARD_ARRAY,
)


def test_ability_modifier_table():
    assert ability_modifier(8) == -1
    assert ability_modifier(10) == 0
    assert ability_modifier(15) == 2
    assert ability_modifier(20) == 5


def test_proficiency_bonus_thresholds():
    assert proficiency_bonus(1) == 2
    assert proficiency_bonus(5) == 3
    assert proficiency_bonus(9) == 4
    assert proficiency_bonus(13) == 5
    assert proficiency_bonus(17) == 6


def test_xp_thresholds():
    assert xp_for_level(1) == 0
    assert xp_for_level(2) == 300
    assert next_level_xp(1) == 300


def test_calc_hp_level_one_uses_hit_die_plus_con():
    # Fighter hit die 10, con 14 (mod +2) -> 12 at level 1
    hp = calc_hp("fighter", 2, 1)
    assert hp == 12


def test_calc_ac_with_dex():
    # Leather armor AC 11 + dex +2 = 13
    assert calc_ac(2, 11) == 13


def test_spell_dc_and_attack():
    assert spell_dc(2, 4) == 14
    assert spell_attack_bonus(2, 4) == 6


def test_point_buy_cost_standard():
    # 15=9, 14=7, 13=5, 12=4, 10=2, 8=0 -> 27
    scores = {"str": 15, "dex": 12, "con": 14, "int": 10, "wis": 13, "cha": 8}
    assert point_buy_cost(scores) == 27


def test_validate_scores_standard_array():
    good = {"str": 15, "dex": 14, "con": 13, "int": 12, "wis": 10, "cha": 8}
    assert validate_scores(good, "standard_array")["valid"] is True

    bad = {"str": 15, "dex": 14, "con": 13, "int": 12, "wis": 10, "cha": 10}
    result = validate_scores(bad, "standard_array")
    assert result["valid"] is False


def test_validate_scores_point_buy_budget():
    over = {"str": 18, "dex": 18, "con": 18, "int": 18, "wis": 18, "cha": 18}
    assert validate_scores(over, "point_buy")["valid"] is False


def test_validate_scores_rejects_out_of_range():
    result = validate_scores({"str": 25, "dex": 12, "con": 14, "int": 10, "wis": 10, "cha": 8}, "manual")
    assert result["valid"] is False


def test_derived_stats_fighter():
    class FakeChar:
        klass = "fighter"
        race = "human"
        level = 1
        scores = {"str": 15, "dex": 12, "con": 14, "int": 10, "wis": 13, "cha": 8}
        equipment = []
        proficiencies = []
    d = derived_stats(FakeChar())
    assert d["ac"] >= 10
    assert d["max_hp"] >= 10
    assert d["proficiency_bonus"] == 2
    # human +1 mod to str: 15+1=16 -> +3
    assert d["modifiers"]["str"] == 3
    assert d["hit_die"] == 10


def test_races_and_classes_exist():
    assert "human" in RACES
    assert "fighter" in CLASSES
    assert "wizard" in CLASSES
