"""Unit tests for the deterministic dice service."""
from __future__ import annotations

import random

import pytest

from autodm.domain.dice import DiceService, parse_expression, DiceError


def test_parse_expression_basic():
    dice, mod = parse_expression("2d6+3")
    assert dice == [6, 6]
    assert mod == 3


def test_parse_expression_negative_modifier():
    dice, mod = parse_expression("1d20-2")
    assert dice == [20]
    assert mod == -2


def test_parse_expression_rejects_bad_sides():
    with pytest.raises(DiceError):
        parse_expression("1d7")


def test_parse_expression_rejects_empty():
    with pytest.raises(DiceError):
        parse_expression("")


def test_roll_expression_deterministic():
    rng = random.Random(42)
    service = DiceService(rng)
    result = service.roll_expression("2d6+1")
    assert len(result.rolls) == 2
    assert all(1 <= r <= 6 for r in result.rolls)
    assert result.total == sum(result.rolls) + 1


def test_roll_d20_advantage_is_max():
    rng = random.Random(42)
    service = DiceService(rng)
    # Repeat until we get a case where the two rolls differ.
    for _ in range(50):
        value, rolls = service.roll_d20(advantage=True)
        if len(rolls) == 2 and rolls[0] != rolls[1]:
            assert value == max(rolls)
            break


def test_roll_spec_modifier_stacks():
    rng = random.Random(1)
    service = DiceService(rng)
    result = service.roll_spec({"expression": "1d20", "modifier": 5})
    assert result.modifier == 5
    assert result.total == result.rolls[0] + 5
