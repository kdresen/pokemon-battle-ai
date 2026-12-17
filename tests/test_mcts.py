from random import Random

import pytest

from pokemon_battle.agents.mcts_agent import MCTSAgent, _Node
from pokemon_battle.battle.battle import Action, BattleState
from pokemon_battle.models.pokemon import Pokemon
from pokemon_battle.teams.team_creation import create_premade_team


def opening():
    return BattleState([create_premade_team(1), create_premade_team(8)])


def duel():
    state = opening()
    state.teams[0][0] = Pokemon.with_moves("Lucario", ["Earthquake", "Quick Attack"])
    state.teams[1][0] = Pokemon.with_moves("Garchomp", ["Earthquake"])
    for team in state.teams:
        for i, p in enumerate(team):
            p.current_hp.take_damage(p.hp - (1 if i == 0 else 0))
    return state


@pytest.mark.parametrize("side", [0, 1])
def test_uct_learns_winning_priority_move_on_either_side(side):
    state = duel()
    if side:
        state.teams.reverse()
    agent = MCTSAgent(simulations=40)
    chosen = state.choose(side, agent, Random(1))
    assert chosen.index == 1
    assert agent.last_stats[chosen].mean == 1
    assert agent.last_stats[chosen].visits > 20
    assert sum(s.visits for s in agent.last_stats.values()) == 40


def test_independent_tables_receive_opposite_terminal_rewards():
    root = _Node()
    agent = MCTSAgent()
    for _ in range(20):
        agent._simulate(duel(), root)
    assert root.visits == 20
    assert len(root.tables[0]) == 2
    assert len(root.tables[1]) == 1
    for table in root.tables:
        assert sum(s.visits for s in table.values()) == 20
    assert sum(s.reward for t in root.tables for s in t.values()) == 20


def test_expansion_revisits_nonterminal_children():
    root = _Node()
    agent = MCTSAgent(rollout_limit=3)
    for _ in range(60):
        agent._simulate(opening(), root)
    assert any(child.visits for child in root.children.values())


def test_seeded_search_is_reproducible_without_mutating_live_state():
    state = opening()
    rng = Random(123)
    before = rng.getstate()
    agents = [MCTSAgent(simulations=30, seed=17) for _ in range(2)]
    assert state.choose(0, agents[0], rng) == state.choose(0, agents[1], rng)
    assert agents[0].last_stats == agents[1].last_stats
    assert len(agents[0].last_stats) == 6
    assert rng.getstate() == before
    assert state.turn == 0 and state.active == [0, 0]
    for team in state.teams:
        for p in team:
            assert not p.stages and p.get_current_hp() == p.hp
            assert all(s.current_pp == s.move.max_pp for s in p.moves)


def test_free_replacement_leaves_time_to_win_on_last_turn():
    state = opening()
    state.turn = 199
    state.current(0).current_hp.take_damage(999)
    state.teams[0][1] = Pokemon.with_moves("Starmie", ["Surf"])
    state.teams[0][2] = Pokemon.with_moves("Garchomp", ["Swords Dance"])
    for p in state.team(1)[1:]:
        p.current_hp.take_damage(999)
    state.current(1).current_hp.take_damage(139)
    agent = MCTSAgent(simulations=50, rollout_limit=1)
    assert state.choose(0, agent, Random()) == Action("switch", 1)
    # Exploring another voluntary switch after replacement can still draw.
    assert agent.last_stats[Action("switch", 1)].mean > 0.5
    assert agent.last_stats[Action("switch", 2)].mean == 0.5


@pytest.mark.parametrize("kwargs", [
    {"simulations": 0}, {"rollout_limit": -1}, {"exploration": -1},
])
def test_invalid_settings(kwargs):
    with pytest.raises(ValueError):
        MCTSAgent(**kwargs)
