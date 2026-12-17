import pytest
from pokemon_battle.battle.battle import BattleState
from pokemon_battle.battle.stat_effects import EFFECTS

from pokemon_battle.data_loader import load_moves
from pokemon_battle.models.pokemon import Pokemon
from pokemon_battle.teams.team_creation import (
    POKEMON_MOVESETS,
    PREMADE_TEAMS,
    create_premade_team,
)


@pytest.mark.parametrize("team_id", PREMADE_TEAMS)
def test_premade_team_matches_roster(team_id):
    team = create_premade_team(team_id)
    assert isinstance(team, list)
    assert len(team) == 3
    assert [member.name for member in team] == PREMADE_TEAMS[team_id]
    for member in team:
        assert isinstance(member, Pokemon)
        assert member.get_current_hp() == member.current_hp.max_hp
        assert len(member.moves) == 4
        assert [slot.move.name for slot in member.moves] == [
            load_moves()[str(mid)]["name"] for mid in POKEMON_MOVESETS[member.name]
        ]
        for slot in member.moves:
            assert slot.move.name in member.learnset
            if slot.move.category == "status":
                assert slot.move.name in EFFECTS
            else:
                assert slot.move.power > 0
            assert slot.current_pp == slot.move.max_pp

    state = BattleState([team, create_premade_team(1)])
    assert len(state.legal_actions(0)) == 6
    moves = [slot.move for member in team for slot in member.moves]
    assert any(m.priority > 0 and m.power for m in moves)
    assert any(m.priority == 0 and m.power for m in moves)
    assert {EFFECTS[m.name].target for m in moves if m.category == "status"} == {
        "self", "opponent"
    }


def test_mirror_teams_have_independent_hp_and_pp():
    left = create_premade_team(1)
    right = create_premade_team(1)
    left[0].current_hp.take_damage(10)
    left[0].moves[0].current_pp -= 1
    assert right[0].get_current_hp() == right[0].current_hp.max_hp
    assert right[0].moves[0].current_pp == right[0].moves[0].move.max_pp


def test_unknown_premade_team():
    with pytest.raises(ValueError, match="Unknown premade team"):
        create_premade_team(-1)
