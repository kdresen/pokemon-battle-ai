from random import Random

import pytest

from pokemon_battle.agents.greedy_agent import GreedyAgent
from pokemon_battle.agents.minimax_agent import MinimaxAgent
from pokemon_battle.battle.battle import Action, BattleState, run_battle
from pokemon_battle.teams.team_creation import create_premade_team


def mirror():
    return BattleState([create_premade_team(1), create_premade_team(1)])


def test_evaluation_is_relative_and_terminal_wins_dominate():
    state = mirror()
    assert MinimaxAgent.evaluate(state, 0) == 0
    member = state.current(1)
    member.current_hp.take_damage(member.hp // 2)
    assert MinimaxAgent.evaluate(state, 0) == 50
    assert MinimaxAgent.evaluate(state, 1) == -50
    member.current_hp.take_damage(999)
    assert MinimaxAgent.evaluate(state, 0) == 200
    for member in state.team(1):
        member.current_hp.take_damage(999)
    assert MinimaxAgent.evaluate(state, 0) == 10000
    assert MinimaxAgent.evaluate(state, 1) == -10000


def test_lookahead_changes_opening_without_touching_live_battle():
    state = mirror()
    rng = Random(12)
    initial = rng.getstate()
    assert MinimaxAgent().depth == 3
    assert state.choose(0, MinimaxAgent(1), rng).kind == "attack"
    assert state.choose(0, MinimaxAgent(), rng) == Action("switch", 1)
    assert rng.getstate() == initial
    assert state.active == [0, 0] and state.turn == 0
    for team in state.teams:
        for member in team:
            assert member.get_current_hp() == member.hp
            assert all(slot.current_pp == slot.move.max_pp for slot in member.moves)


def test_second_side_replaces_fainted_lead_without_spending_turn():
    state = mirror()
    state.current(1).current_hp.take_damage(999)
    # With no opposing switch, Starmie can KO Infernape before it attacks.
    for reserve in state.team(0)[1:]:
        reserve.current_hp.take_damage(999)
    assert state.choose(1, MinimaxAgent(1), Random()) == Action("switch", 1)
    assert state.turn == 0


def test_minimax_plays_second_side_through_elimination():
    result = run_battle(
        [create_premade_team(8), create_premade_team(1)],
        [GreedyAgent(), MinimaxAgent()], Random(19),
    )
    assert result.end_reason == "elimination"
    assert any(r.side == 1 and r.agent == "MinimaxAgent" for r in result.records)


def test_depth_requires_positive_integer():
    with pytest.raises(ValueError):
        MinimaxAgent(0)
