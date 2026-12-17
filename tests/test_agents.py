from copy import deepcopy
from random import Random

import pytest

from pokemon_battle.agents.greedy_agent import GreedyAgent
from pokemon_battle.agents.random_agent import RandomAgent
from pokemon_battle.battle.battle import Action, BattleState
from pokemon_battle.models.pokemon import Pokemon
from pokemon_battle.teams.team_creation import create_premade_team


@pytest.fixture
def state():
    return BattleState([create_premade_team(1), create_premade_team(8)])


def test_agents_share_opening_options_without_mutating_them(state):
    actions = state.legal_actions(0)
    team, opponent = deepcopy((state.team(0), state.current(1)))
    greedy = GreedyAgent()
    assert [greedy.score_action(team, opponent, a) for a in actions] == [
        (37, 0), (41, 0), (0, 0), (0, 0), (0, 140), (0, 140)
    ]
    assert greedy.choose_action(team, opponent, actions, Random(1)) == actions[1]
    rng, reference = Random(27), Random(27)
    for _ in range(50):
        assert RandomAgent().choose_action(team, opponent, actions, rng) == reference.choice(actions)
    assert opponent.get_current_hp() == 140
    assert all(s.current_pp == s.move.max_pp for p in team for s in p.moves)


def test_overkill_ties_use_lowest_slot_even_if_actions_reversed(state):
    opponent = state.current(1)
    opponent.current_hp.take_damage(130)
    actions = state.legal_actions(0)
    agent = GreedyAgent()
    assert agent.score_action(state.team(0), opponent, actions[1]) == (10, 0)
    assert agent.choose_action(state.team(0), opponent, actions[::-1], Random()) == actions[0]


def test_immune_attack_prompts_switch(state):
    state.teams[1][0] = create_premade_team(1)[2]  # Garchomp
    state.teams[0][0] = Pokemon.with_moves("Infernape", ["Thunder Punch"])
    assert state.legal_actions(0)[0].damage == 0
    assert state.choose(0, GreedyAgent(), Random()) == Action("switch", 1)


def test_replacement_ignores_exhausted_moves(state):
    state.current(0).current_hp.take_damage(999)
    assert state.choose(0, GreedyAgent(), Random()) == Action("switch", 1)
    for slot in state.team(0)[1].moves:
        slot.current_pp = 0
    assert state.choose(0, GreedyAgent(), Random()) == Action("switch", 2)


@pytest.mark.parametrize("agent", [RandomAgent(), GreedyAgent()])
def test_agents_accept_forced_pass(state, agent):
    for member in state.team(0)[1:]:
        member.current_hp.take_damage(999)
    for slot in state.current(0).moves:
        slot.current_pp = 0
    assert state.choose(0, agent, Random()) == Action("pass")
