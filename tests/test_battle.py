from random import Random

import pytest

from pokemon_battle.battle.battle import Action, BattleState, resolve_turn, run_battle
from pokemon_battle.teams.team_creation import create_premade_team
from pokemon_battle.models.pokemon import Pokemon


@pytest.fixture
def state():
    return BattleState([create_premade_team(1), create_premade_team(8)])


def faint(member):
    member.current_hp.take_damage(member.get_current_hp())


def test_opening_choices(state):
    assert state.active == [0, 0]
    assert state.turn == 0
    for side in (0, 1):
        actions = state.legal_actions(side)
        assert [(a.kind, a.index) for a in actions] == [
            ("attack", 0), ("attack", 1), ("attack", 2), ("attack", 3),
            ("switch", 1), ("switch", 2),
        ]


def test_switch_preserves_roster_and_pp(state):
    original = state.team(0).copy()
    state.current(0).moves[1].current_pp = 0
    state.switch(0, 2)
    assert state.current(0) is original[2]
    assert state.active == [2, 0]
    assert state.reserves(0) == (0, 1)
    state.switch(0, 0)
    assert state.team(0) == original
    assert [a.index for a in state.legal_actions(0) if a.kind == "attack"] == [0, 2, 3]


@pytest.mark.parametrize("index", [-1, 0, 1, 3])
def test_invalid_switch(state, index):
    faint(state.team(0)[1])
    with pytest.raises(ValueError, match="living reserve"):
        state.switch(0, index)
    assert state.active == [0, 0]


def test_forced_replacement_and_elimination(state):
    faint(state.current(1))
    faint(state.team(1)[2])
    assert state.legal_actions(1) == (Action("switch", 1),)
    assert state.legal_actions(0) == ()
    state.switch(1, 1)
    assert state.legal_actions(0)
    faint(state.current(1))
    assert state.eliminated(1)
    assert state.legal_actions(0) == state.legal_actions(1) == ()


def test_pass_only_when_no_pp_or_reserves(state):
    for slot in state.current(0).moves:
        slot.current_pp = 0
    assert state.legal_actions(0) == (Action("switch", 1), Action("switch", 2))
    for member in state.team(0)[1:]:
        faint(member)
    assert state.legal_actions(0) == (Action("pass"),)


def test_agent_cannot_change_live_state_or_choose_illegal_action(state):
    class InvalidAgent:
        def choose_action(self, team, opponent, actions, rng):
            team[0].moves[0].current_pp = 0
            faint(opponent)
            return Action("switch", 0)

    with pytest.raises(ValueError, match="illegal action"):
        state.choose(0, InvalidAgent(), Random(1))
    assert state.current(0).moves[0].current_pp > 0
    assert state.current(1).get_current_hp() > 0


def test_invalid_roster_size(state):
    with pytest.raises(ValueError, match="two teams of three"):
        BattleState([state.team(0), state.team(1)[:2]])


class ScriptedAgent:
    def __init__(self, kind, index=0):
        self.choice = (kind, index)

    def choose_action(self, team, opponent, actions, rng):
        self.seen_opponent = opponent.name
        return next(a for a in actions if (a.kind, a.index) == self.choice)


def test_faster_second_side_attacks_first_and_both_spend_one_pp(state):
    state.switch(0, 2)  # Garchomp
    state.current(1).speed = state.current(0).speed + 1
    slots = [state.current(i).moves[3] for i in range(2)]
    before = [slot.current_pp for slot in slots]
    history = resolve_turn(state, [ScriptedAgent("attack", 3) for _ in slots], Random(0))
    assert state.turn == 1
    assert str(history[0]).startswith("Turn 1 | P2 Blaziken used")
    assert str(history[1]).startswith("Turn 1 | P1 Garchomp used")
    assert [slot.current_pp for slot in slots] == [pp - 1 for pp in before]


def test_slower_switch_redirects_attack_and_recalculates_damage(state):
    state.teams[0][0] = Pokemon.with_moves("Infernape", ["Thunder Punch"])
    outgoing = state.current(1)
    incoming = state.team(1)[1]  # Lapras
    assert outgoing.speed < state.current(0).speed
    agents = [ScriptedAgent("attack"), ScriptedAgent("switch", 1)]
    history = resolve_turn(state, agents, Random(0))
    assert history[0].outcome == "switched"
    assert history[1].move == "Thunder Punch"
    assert history[1].target == "Lapras"
    assert history[1].damage_dealt == 89
    assert history[1].action.damage != history[1].damage_dealt
    assert outgoing.get_current_hp() == outgoing.hp
    assert incoming.get_current_hp() == incoming.hp - 89
    assert all(slot.current_pp == slot.move.max_pp for slot in outgoing.moves)


def test_both_switches_chosen_before_either_executes(state):
    agents = [ScriptedAgent("switch", 1), ScriptedAgent("switch", 2)]
    resolve_turn(state, agents, Random(0))
    assert [agent.seen_opponent for agent in agents] == ["Blaziken", "Infernape"]
    assert state.active == [1, 2]
    assert state.turn == 1


def test_knockout_cancels_attack_without_spending_pp(state):
    state.switch(0, 1)  # Starmie uses Surf against Blaziken.
    slower = state.current(1)
    history = resolve_turn(state, [ScriptedAgent("attack") for _ in range(2)], Random(0))
    assert slower.get_current_hp() == 0
    hit, skipped = history
    assert hit.damage_dealt == hit.hp_before == slower.hp
    assert hit.remaining_hp == 0
    assert hit.action.damage > hit.damage_dealt
    assert skipped.outcome == "skipped_fainted"
    assert skipped.move == slower.moves[0].move.name
    assert skipped.damage_dealt == 0
    assert skipped.pp_before == skipped.remaining_pp == slower.moves[0].current_pp
    assert slower.moves[0].current_pp == slower.moves[0].move.max_pp
    assert state.current(0).get_current_hp() == state.current(0).hp
    assert state.current(1) is slower


def test_speed_ties_are_seeded_and_either_side_can_act_first():
    def first_action(seed):
        mirror = BattleState([create_premade_team(1) for _ in range(2)])
        agents = [ScriptedAgent("attack") for _ in range(2)]
        return resolve_turn(mirror, agents, Random(seed))[0]

    assert first_action(7) == first_action(7)
    assert len({first_action(seed) for seed in range(10)}) == 2


def test_immune_target_takes_no_damage_but_attack_costs_pp(state):
    state.switch(0, 2)  # Garchomp is immune to Thunder Punch.
    state.teams[1][0] = Pokemon.with_moves("Blaziken", ["Thunder Punch"])
    slot = state.current(1).moves[0]
    resolve_turn(state, [ScriptedAgent("attack", 3), ScriptedAgent("attack")], Random(0))
    assert slot.current_pp == slot.move.max_pp - 1
    assert state.current(0).get_current_hp() == state.current(0).hp


def test_forced_pass_still_allows_opponent_to_attack(state):
    for member in state.team(0)[1:]:
        faint(member)
    for slot in state.current(0).moves:
        slot.current_pp = 0
    history = resolve_turn(state, [ScriptedAgent("pass"), ScriptedAgent("attack")], Random(0))
    assert history[0].outcome == "passed"
    assert state.current(0).get_current_hp() < state.current(0).hp


class FirstLegalAgent:
    """Attack whenever possible and take the first available replacement."""

    def choose_action(self, team, opponent, actions, rng):
        return actions[0]


@pytest.mark.parametrize("winner", [0, 1])
def test_three_knockouts_on_final_allowed_turn(state, winner):
    # Starmie outspeeds every member of team 8. Set up three guaranteed KOs.
    fast, slow = state.teams
    fast[0], fast[1] = fast[1], fast[0]
    for member in slow:
        member.current_hp.take_damage(member.hp - 1)
    teams = [fast, slow] if winner == 0 else [slow, fast]
    result = run_battle(teams, [FirstLegalAgent(), FirstLegalAgent()], turn_limit=3)

    assert result.winner == winner
    assert result.end_reason == "elimination"
    assert result.turns == 3
    assert len(result.records) == 8  # Two choices per turn plus two replacements.
    replacements = [r for r in result.records if r.outcome == "replacement"]
    assert [(r.turn, r.actor, r.target) for r in replacements] == [
        (1, "Blaziken", "Lapras"), (2, "Lapras", "Tyranitar")
    ]
    assert all(r.side == 1 - winner for r in replacements)
    assert all(r.agent == "FirstLegalAgent" for r in result.records)
    hits = [r for r in result.records if r.side == winner]
    assert all(r.damage_dealt == 1 and r.pp_before - r.remaining_pp == 1 for r in hits)
    assert all(member.get_current_hp() == 0 for member in slow)
    assert all(slot.current_pp == slot.move.max_pp for p in slow for slot in p.moves)
    assert fast[0].moves[0].current_pp == fast[0].moves[0].move.max_pp - 3
    assert [line for line in result.history if "sent out" in line] == [
        f"Turn 1 | P{2 - winner} sent out Lapras",
        f"Turn 2 | P{2 - winner} sent out Tyranitar",
    ]


def test_nonterminal_knockout_at_cap_needs_no_replacement(state):
    state.current(1).current_hp.take_damage(state.current(1).hp - 1)
    agents = [ScriptedAgent("attack"), ScriptedAgent("attack")]
    result = run_battle(state.teams, agents, turn_limit=1)
    assert state.current(1).get_current_hp() == 0
    assert result.winner is None
    assert result.end_reason == "turn_limit"
    assert not any("sent out" in line for line in result.history)


def test_switching_loop_draws_at_default_limit(state):
    class AlwaysSwitch:
        def choose_action(self, team, opponent, actions, rng):
            return next(action for action in actions if action.kind == "switch")

    result = run_battle(state.teams, [AlwaysSwitch(), AlwaysSwitch()], Random(5))
    assert result.winner is None
    assert result.end_reason == "turn_limit"
    assert result.turns == 200
    assert len(result.history) == 400
    assert all("switched to" in line for line in result.history)


def test_exhausted_last_members_pass_until_draw(state):
    for team in state.teams:
        for member in team[1:]:
            faint(member)
        for slot in team[0].moves:
            slot.current_pp = 0
    result = run_battle(state.teams, [FirstLegalAgent(), FirstLegalAgent()], turn_limit=3)
    assert result.winner is None
    assert result.turns == 3
    assert len(result.history) == 6
    assert all(line.endswith("passed") for line in result.history)


@pytest.mark.parametrize("limit", [0, -1, 1.5, True])
def test_invalid_turn_limit(state, limit):
    with pytest.raises(ValueError, match="positive integer"):
        run_battle(state.teams, [FirstLegalAgent(), FirstLegalAgent()], turn_limit=limit)
