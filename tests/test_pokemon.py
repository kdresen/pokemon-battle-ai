import pytest
import random
from pokemon_battle.models.move import Move, MoveSlot
from pokemon_battle.models.pokemon import Pokemon


@pytest.fixture
def flamethrower_slot():
    flamethrower = Move("Flamethrower")
    return MoveSlot(flamethrower, flamethrower.max_pp)


def test_loads_stats_from_pokemon_data(flamethrower_slot):
    pokemon = Pokemon("Charizard", (flamethrower_slot,))

    assert pokemon.types == ("Fire", "Flying")
    assert pokemon.hp == 138
    assert pokemon.attack == 80
    assert pokemon.defense == 74
    assert pokemon.sp_attack == 102
    assert pokemon.sp_defense == 81
    assert pokemon.speed == 94


def test_initializes_health_from_loaded_hp():
    pokemon = Pokemon("Bulbasaur", ())

    assert pokemon.get_current_hp() == pokemon.current_hp.max_hp
    assert pokemon.current_hp.max_hp == pokemon.hp == 105


def test_returns_move_pp():
    thunderbolt = Move("Thunderbolt")
    pokemon = Pokemon("Pikachu", (MoveSlot(thunderbolt, thunderbolt.max_pp),))

    assert pokemon.get_move_pp("Thunderbolt") == 15
    assert pokemon.get_move_pp("Missing Move") == 0


def test_loads_learnset(flamethrower_slot):
    pokemon = Pokemon("Charizard", (flamethrower_slot,))

    assert "Flamethrower" in pokemon.get_learnset()


def test_rejects_move_not_in_learnset():
    move = Move("Splash")

    with pytest.raises(ValueError, match="cannot learn"):
        Pokemon("Charizard", (MoveSlot(move, move.max_pp),))


def test_rejects_more_than_four_moves(flamethrower_slot):
    with pytest.raises(ValueError):
        Pokemon("Charizard", (flamethrower_slot,) * 5)


def test_rejects_unknown_pokemon():
    with pytest.raises(ValueError):
        Pokemon("Missingno", ())


def test_creates_pokemon_with_manually_selected_moves():
    pokemon = Pokemon.with_moves("Charizard", ["Flamethrower", "Fly"])

    assert [slot.move.name for slot in pokemon.moves] == ["Flamethrower", "Fly"]
    assert all(slot.current_pp == slot.move.max_pp for slot in pokemon.moves)


def test_creates_pokemon_with_random_learnset_moves():
    pokemon = Pokemon.with_random_moves(
        "Charizard",
        move_count=4,
        rng=random.Random(1),
    )

    assert len(pokemon.moves) == 4
    assert all(slot.move.name in pokemon.get_learnset() for slot in pokemon.moves)


def test_rejects_invalid_random_move_count():
    with pytest.raises(ValueError):
        Pokemon.with_random_moves("Charizard", move_count=5)
