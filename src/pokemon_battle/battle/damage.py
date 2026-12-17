"""Deterministic damage predictions shared by agents and the battle engine."""

import math

from ..models.move import Move
from ..models.pokemon import Pokemon
from .type_chart import TYPE_CHART

LEVEL = 50
LEVEL_FACTOR = 2 * LEVEL // 5 + 2


class Damage:

    def __init__(self, move: Move, attacker: Pokemon, defender: Pokemon):
        self.move = move
        self.attacker = attacker
        self.defender = defender

    def calculate_type_multiplier_and_STAB(self):
        move_effectiveness = TYPE_CHART.get(self.move.type, {})

        type_multiplier = math.prod(
            move_effectiveness.get(defender_type, 1.0)
            for defender_type in self.defender.types
        )

        stab = 1.5 if self.move.type in self.attacker.types else 1.0

        return type_multiplier * stab

    def calculate_total_damage(self) -> int:
        """Round down once, after type and STAB bonuses. Leave HP and PP alone."""
        if self.move.category == "status":
            return 0
        modifier = self.calculate_type_multiplier_and_STAB()
        attack, defense = self.get_combat_stats()
        # Keep the base damage as a ratio to avoid floating-point rounding errors.
        denominator = 50 * defense
        numerator = LEVEL_FACTOR * self.move.power * attack + 2 * denominator
        scale, divisor = modifier.as_integer_ratio()
        return (numerator * scale) // (denominator * divisor)

    def get_combat_stats(self):
        if self.move.category == "physical":
            return self.attacker.effective_stat("attack"), self.defender.effective_stat("defense")

        elif self.move.category == "special":
            return self.attacker.effective_stat("sp_attack"), self.defender.effective_stat("sp_defense")

        else:
            raise ValueError(f"Invalid move category: {self.move.category}")
