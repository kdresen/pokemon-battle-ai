import random

from ..data_loader import load_moves, load_pokemon_stats
from ..models.pokemon import Pokemon

TEAM_SIZE = 3


POKEMON_MOVESETS = {
    "Infernape": [7, 183, 339, 43],  # Fire Punch, Mach Punch, Bulk Up, Leer
    "Blaziken": [299, 98, 14, 45],  # Blaze Kick, Quick Attack, Swords Dance, Growl
    "Lucario": [94, 410, 347, 319],  # Psychic, Vacuum Wave, Calm Mind, Metal Sound
    "Starmie": [57, 58, 85, 94],  # Surf, Ice Beam, Thunderbolt, Psychic
    "Lapras": [57, 58, 420, 45],  # Surf, Ice Beam, Ice Shard, Growl
    "Garchomp": [89, 337, 14, 242],  # Earthquake, Dragon Claw, Swords Dance, Crunch
    "Tyranitar": [89, 103, 444, 242],  # Earthquake, Screech, Stone Edge, Crunch
}

PREMADE_TEAMS = {
    1: ["Infernape", "Starmie", "Garchomp"],
    2: ["Infernape", "Starmie", "Tyranitar"],
    3: ["Infernape", "Lapras", "Garchomp"],
    4: ["Infernape", "Lapras", "Tyranitar"],
    5: ["Blaziken", "Starmie", "Garchomp"],
    6: ["Blaziken", "Starmie", "Tyranitar"],
    7: ["Blaziken", "Lapras", "Garchomp"],
    8: ["Blaziken", "Lapras", "Tyranitar"],
    9: ["Lucario", "Starmie", "Garchomp"],
    10: ["Lucario", "Starmie", "Tyranitar"],
    11: ["Lucario", "Lapras", "Garchomp"],
    12: ["Lucario", "Lapras", "Tyranitar"],
}


def get_team_data(team_id):
    return [
        {"pokemon_name": pokemon_name, "move_ids": POKEMON_MOVESETS[pokemon_name]}
        for pokemon_name in PREMADE_TEAMS[team_id]
    ]


def create_premade_team(team_id: int) -> list[Pokemon]:
    """Build a fresh team in roster order, with full HP and PP."""
    if team_id not in PREMADE_TEAMS:
        raise ValueError(f"Unknown premade team: {team_id}")
    moves = load_moves()
    return [
        Pokemon.with_moves(
            member["pokemon_name"],
            [moves[str(move_id)]["name"] for move_id in member["move_ids"]],
        )
        for member in get_team_data(team_id)
    ]


def create_random_team(
    team_size=TEAM_SIZE,
    move_count=4,
    rng=None,
):
    """Create a team of distinct Pokémon with randomly selected legal moves."""
    if not 1 <= team_size <= len(load_pokemon_stats()):
        raise ValueError("team_size must be between 1 and the number of Pokémon")
    if not 0 <= move_count <= 4:
        raise ValueError("move_count must be between 0 and 4")

    random_generator = rng or random
    pokemon_names = random_generator.sample(
        list(load_pokemon_stats()),
        team_size,
    )
    return [
        Pokemon.with_random_moves(
            pokemon_name,
            move_count=move_count,
            rng=random_generator,
        )
        for pokemon_name in pokemon_names
    ]
