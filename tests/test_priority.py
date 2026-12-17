from random import Random

import pytest

from pokemon_battle.agents.minimax_agent import MinimaxAgent
from pokemon_battle.battle.battle import BattleState, resolve_turn
from pokemon_battle.models.move import Move
from pokemon_battle.models.pokemon import Pokemon
from pokemon_battle.teams.team_creation import create_premade_team


class FirstAttack:
    def choose_action(self, team, opponent, actions, rng):
        return actions[0]


def matchup(left, right):
    teams = [create_premade_team(1), create_premade_team(8)]
    teams[0][0], teams[1][0] = left, right
    return BattleState(teams)


@pytest.mark.parametrize("name, priority", [
    ("Extreme Speed", 1), ("Fake Out", 1), ("Feint", 2),
    ("Surf", 0), ("Focus Punch", -3), ("Trick Room", -7),
])
def test_gen_four_brackets(name, priority):
    assert Move(name).priority == priority


@pytest.mark.parametrize("left, right, first", [
    (("Garchomp", "Earthquake"), ("Lapras", "Ice Shard"), 1),
    (("Infernape", "Mach Punch"), ("Lucario", "Quick Attack"), 0),
    (("Starmie", "Avalanche"), ("Garchomp", "Dragon Claw"), 1),
])
def test_priority_then_speed(left, right, first):
    state = matchup(Pokemon.with_moves(left[0], [left[1]]),
                    Pokemon.with_moves(right[0], [right[1]]))
    records = resolve_turn(state, [FirstAttack(), FirstAttack()], Random(0))
    assert records[0].side == first


def test_switch_beats_priority_and_redirects_hit():
    class Switch:
        def choose_action(self, team, opponent, actions, rng):
            return next(a for a in actions if a.kind == "switch")

    state = matchup(Pokemon.with_moves("Infernape", ["Mach Punch"]), Pokemon("Lapras"))
    switch, hit = resolve_turn(state, [FirstAttack(), Switch()], Random(0))
    assert switch.outcome == "switched"
    assert hit.target == switch.target


def test_minimax_recognizes_guaranteed_priority_ko_at_equal_speed():
    left = Pokemon.with_moves("Lucario", ["Earthquake", "Quick Attack"])
    right = Pokemon.with_moves("Blaziken", ["Earthquake"])
    state = matchup(left, right)
    right.speed = left.speed
    for team in state.teams:
        for i, member in enumerate(team):
            member.current_hp.take_damage(member.hp - (1 if i == 0 else 0))
    rng = Random(9)
    before = rng.getstate()
    hit, skipped = resolve_turn(state, [MinimaxAgent(), FirstAttack()], rng)
    assert hit.move == "Quick Attack"
    assert skipped.outcome == "skipped_fainted"
    assert skipped.pp_before == skipped.remaining_pp
    assert rng.getstate() == before
