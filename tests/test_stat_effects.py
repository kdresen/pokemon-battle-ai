from random import Random

import pytest

from pokemon_battle.battle.battle import BattleState, resolve_turn, run_battle
from pokemon_battle.battle.damage import Damage
from pokemon_battle.models.pokemon import Pokemon
from pokemon_battle.teams.team_creation import create_premade_team


class FirstMove:
    def choose_action(self, team, opponent, actions, rng):
        return actions[0]


def teams_with(left, right):
    teams = [create_premade_team(1), create_premade_team(8)]
    teams[0][0], teams[1][0] = left, right
    return teams


def play(state, seed=0):
    return resolve_turn(state, [FirstMove(), FirstMove()], Random(seed))


def test_damage_only_mode_excludes_status_and_ignores_secondary_effects():
    user = Pokemon.with_moves("Lucario", ["Swords Dance", "Close Combat"])
    teams = teams_with(user, Pokemon.with_moves("Bulbasaur", ["Growl"]))
    result = run_battle(teams, [FirstMove(), FirstMove()], turn_limit=1,
                        enable_stat_changes=False)
    assert result.records[0].outcome == "switched"
    assert result.records[1].move == "Close Combat"
    assert not user.stages
    assert all(not r.stat_changes for r in result.records)


def test_buff_and_debuff_stack_without_hp_damage_and_reset_on_switch():
    user = Pokemon.with_moves("Lucario", ["Swords Dance", "Close Combat"])
    target = Pokemon.with_moves("Bulbasaur", ["Growl"])
    state = BattleState(teams_with(user, target), enable_stat_changes=True)
    attack = Damage(user.moves[1].move, user, target)
    baseline = attack.calculate_total_damage()
    buff, debuff = play(state)
    assert buff.target == debuff.target == "Lucario"
    assert buff.stat_changes[0].stage == 2
    assert debuff.stat_changes[0].stage == 1
    assert user.effective_stat("attack") == user.attack * 3 // 2
    assert attack.calculate_total_damage() > baseline
    for record in (buff, debuff):
        assert record.damage_dealt == 0
        assert record.pp_before == record.remaining_pp + 1
    state.switch(0, 1)
    assert not user.stages
    assert attack.calculate_total_damage() == baseline


def test_speed_change_applies_next_turn_and_ailments_remain_unavailable():
    slow = Pokemon.with_moves("Tyranitar", ["Scary Face"])
    fast = Pokemon.with_moves("Pikachu", ["Thunder Wave", "Growl"])
    state = BattleState(teams_with(slow, fast), enable_stat_changes=True)
    assert play(state)[0].move == "Growl"
    assert play(state)[0].move == "Scary Face"


@pytest.mark.parametrize("sign", [-1, 1])
def test_stage_limits(sign):
    user = Pokemon("Lucario")
    assert user.change_stage("defense", sign * 8) == sign * 6
    assert user.change_stage("defense", sign) == 0
    expected = user.defense * 4 if sign > 0 else user.defense // 4
    assert user.effective_stat("defense") == expected


def test_opt_in_close_combat_lowers_both_defenses_even_on_ko():
    user = Pokemon.with_moves("Lucario", ["Close Combat"])
    teams = teams_with(user, Pokemon.with_moves("Tyranitar", ["Leer"]))
    result = run_battle(teams, [FirstMove(), FirstMove()], turn_limit=1,
                        enable_stat_changes=True)
    assert user.stages == {"defense": -1, "sp_defense": -1}
    assert len(result.to_dict()["records"][0]["stat_changes"]) == 2
    assert not result.records[1].stat_changes


@pytest.mark.parametrize("seed, expected", [(1, -1), (0, 0)])
def test_crunch_uses_battle_rng(seed, expected):
    user = Pokemon.with_moves("Garchomp", ["Crunch"])
    target = Pokemon.with_moves("Lapras", ["Growl"])
    state = BattleState(teams_with(user, target), enable_stat_changes=True)
    play(state, seed)
    assert target.stages.get("defense", 0) == expected
