import pytest

from pokemon_battle.battle.damage import Damage
from pokemon_battle.models.pokemon import Pokemon


@pytest.mark.parametrize(
    "attacker, move, defender, stats, modifier, expected",
    [
        # Physical: (22 * 120 * 103 / 5150 + 2) * 1.5 * 4 = 328.8
        ("Lucario", "Close Combat", "Tyranitar", (103, 103), 6, 328),
        # Special: (22 * 95 * 94 / 4050 + 2) * 4 = 202.03...
        ("Starmie", "Ice Beam", "Garchomp", (94, 81), 4, 202),
        # Ground weakness and Dragon resistance cancel, leaving only STAB.
        ("Starmie", "Surf", "Garchomp", (94, 81), 1.5, 75),
        ("Starmie", "Ice Beam", "Lapras", (94, 90), 0.25, 11),
        ("Starmie", "Thunderbolt", "Garchomp", (94, 81), 0, 0),
        ("Infernape", "Fire Punch", "Starmie", (98, 81), 0.75, 31),
        ("Lucario", "Shadow Claw", "Lapras", (103, 76), 1, 43),
        ("Lapras", "Ice Beam", "Garchomp", (81, 81), 6, 262),
    ],
)
def test_damage_matchups(attacker, move, defender, stats, modifier, expected):
    user = Pokemon.with_moves(attacker, [move])
    target = Pokemon(defender)
    prediction = Damage(user.moves[0].move, user, target)
    assert prediction.get_combat_stats() == stats
    assert prediction.calculate_type_multiplier_and_STAB() == modifier
    assert prediction.calculate_total_damage() == expected


def test_prediction_does_not_apply_damage_or_spend_pp():
    user = Pokemon.with_moves("Starmie", ["Ice Beam"])
    target = Pokemon("Garchomp")
    slot = user.moves[0]
    prediction = Damage(slot.move, user, target)
    assert prediction.calculate_total_damage() == 202
    assert prediction.calculate_total_damage() == 202
    assert slot.current_pp == 10
    assert user.get_current_hp() == 120
    assert target.get_current_hp() == 168

    target.current_hp.take_damage(202)
    assert target.get_current_hp() == 0
