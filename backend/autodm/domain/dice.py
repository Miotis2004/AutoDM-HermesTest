"""Deterministic dice service with injected RNG."""
from __future__ import annotations

import random
import re
from dataclasses import dataclass, field

VALID_SIDES = {4, 6, 8, 10, 12, 20, 100}


@dataclass
class DiceSpec:
    dice: list[int] = field(default_factory=list)  # individual dice faces
    modifier: int = 0
    raw: str = ""

    def expression(self) -> str:
        parts = [f"d{d}" for d in self.dice]
        base = "+".join(parts) if parts else "0"
        if self.modifier:
            base += f"{'+' if self.modifier >= 0 else '-'}{abs(self.modifier)}"
        return base


@dataclass
class DiceResult:
    rolls: list[int] = field(default_factory=list)
    modifier: int = 0
    total: int = 0
    raw: str = ""

    def __str__(self) -> str:
        detail = "+".join(str(r) for r in self.rolls) if self.rolls else "0"
        mod = f"+{self.modifier}" if self.modifier >= 0 else f"{self.modifier}"
        return f"{detail}{mod} = {self.total}"


class DiceError(ValueError):
    pass


def parse_expression(expr: str) -> tuple[list[int], int]:
    """Parse a bounded dice expression like '2d6+3'."""
    if not isinstance(expr, str) or not expr.strip():
        raise DiceError("empty dice expression")
    expr = expr.strip().lower().replace(" ", "")
    # Normalize signs
    m = re.fullmatch(r"(\d*d\d+(?:\+\d+d\d+)*)(?:([+-])(\d+))?", expr)
    if not m:
        raise DiceError(f"invalid dice expression: {expr!r}")
    dice_part, sign, mod_str = m.group(1), m.group(2), m.group(3)
    dice: list[int] = []
    for part in dice_part.split("+"):
        dm = re.fullmatch(r"(\d*)d(\d+)", part)
        if not dm:
            raise DiceError(f"invalid die term: {part!r}")
        count = int(dm.group(1)) if dm.group(1) else 1
        sides = int(dm.group(2))
        if sides not in VALID_SIDES:
            raise DiceError(f"unsupported die d{sides} (allowed: {sorted(VALID_SIDES)})")
        if count < 1 or count > 100:
            raise DiceError(f"die count out of range (max 100)")
        dice.extend([sides] * count)
    modifier = 0
    if sign and mod_str:
        modifier = int(mod_str) * (1 if sign == "+" else -1)
    return dice, modifier


class DiceService:
    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()

    def roll_expression(self, expr: str) -> DiceResult:
        dice, modifier = parse_expression(expr)
        rolls = [self.rng.randint(1, d) for d in dice]
        total = sum(rolls) + modifier
        return DiceResult(rolls=rolls, modifier=modifier, total=total, raw=expr)

    def roll_d20(self, advantage: bool = False, disadvantage: bool = False) -> tuple[int, list[int]]:
        """Roll a d20; advantage/disadvantage as per rules."""
        if advantage and disadvantage:
            advantage = disadvantage = False
        if advantage:
            rolls = [self.rng.randint(1, 20) for _ in range(2)]
            return max(rolls), rolls
        if disadvantage:
            rolls = [self.rng.randint(1, 20) for _ in range(2)]
            return min(rolls), rolls
        roll = self.rng.randint(1, 20)
        return roll, [roll]

    def roll_spec(self, spec: dict) -> DiceResult:
        """Roll a dict-style spec: {expression} or {dice:[sides], modifier}."""
        if "expression" in spec:
            result = self.roll_expression(spec["expression"])
            # spec-level modifier stacks on top of the expression's own modifier
            spec_modifier = int(spec.get("modifier", 0))
            if spec_modifier:
                result.modifier += spec_modifier
                result.total += spec_modifier
            return result
        sides_list = spec.get("dice", [])
        modifier = int(spec.get("modifier", 0))
        rolls = [self.rng.randint(1, s) for s in sides_list]
        return DiceResult(rolls=rolls, modifier=modifier, total=sum(rolls) + modifier, raw=spec.get("raw", ""))

    def roll_advantage_d20(self, advantage: bool, disadvantage: bool) -> DiceResult:
        if advantage and disadvantage:
            advantage = disadvantage = False
        if advantage:
            rolls = [self.rng.randint(1, 20) for _ in range(2)]
            total = max(rolls)
            return DiceResult(rolls=rolls, modifier=0, total=total, raw="2d20 advantage")
        if disadvantage:
            rolls = [self.rng.randint(1, 20) for _ in range(2)]
            total = min(rolls)
            return DiceResult(rolls=rolls, modifier=0, total=total, raw="2d20 disadvantage")
        rolls = [self.rng.randint(1, 20)]
        return DiceResult(rolls=rolls, modifier=0, total=rolls[0], raw="d20")
