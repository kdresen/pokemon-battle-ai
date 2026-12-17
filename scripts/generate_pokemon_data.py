import json
import math
import os
import time
from pathlib import Path

import requests

LEVEL = 50
POKEMON_STATS_PATH = (
    Path(__file__).resolve().parents[1] / "data" / "pokemon_stats_gen4.json"
)


def load_pokemon_stats(path=POKEMON_STATS_PATH):
    """Load the saved Pokémon statistics as a Python dictionary."""
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def calculate_stat(base, is_hp=False):
    if is_hp:
        return base + 60

    return math.floor((base + 5) * 0.9)


def get_pokemon_data(pokedex_id):
    url = f"https://pokeapi.co/api/v2/pokemon/{pokedex_id}"
    for attempt in range(3):
        try:
            response = requests.get(url, timeout=15)
            break
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
            if attempt == 2:
                raise
            time.sleep(2**attempt)

    response.raise_for_status()
    data = response.json()

    base_stats = {stat["stat"]["name"]: stat["base_stat"] for stat in data["stats"]}

    # Use historical Gen 4 stats where available.
    for past in data.get("past_stats", []):
        if past["generation"]["name"] == "generation-v":
            for stat in past["stats"]:
                base_stats[stat["stat"]["name"]] = stat["base_stat"]

    # Use Gen 4 typing where it differs from modern typing.
    types = data["types"]
    for past in data.get("past_types", []):
        if past["generation"]["name"] == "generation-v":
            types = past["types"]

    return {
        "types": [
            t["type"]["name"].capitalize()
            for t in sorted(types, key=lambda x: x["slot"])
        ],
        "hp": calculate_stat(base_stats["hp"], True),
        "attack": calculate_stat(base_stats["attack"]),
        "defense": calculate_stat(base_stats["defense"]),
        "sp_attack": calculate_stat(base_stats["special-attack"]),
        "sp_defense": calculate_stat(base_stats["special-defense"]),
        "speed": calculate_stat(base_stats["speed"]),
    }


def get_all_pokemon_data(output_path=POKEMON_STATS_PATH):
    if os.path.exists(output_path):
        with open(output_path) as file:
            pokemon_stats = json.load(file)
    else:
        pokemon_stats = {}

    for pokedex_id in range(1, 494):
        pokemon_data = get_pokemon_data(pokedex_id)
        pokemon_name = (
            requests.get(
                f"https://pokeapi.co/api/v2/pokemon/{pokedex_id}",
                timeout=15,
            )
            .json()["name"]
            .replace("-", " ")
            .title()
        )
        if pokemon_name in pokemon_stats:
            print(f"Already loaded {pokemon_name} ({pokedex_id}/493)")
            continue

        pokemon_stats[pokemon_name] = pokemon_data
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(pokemon_stats, file, indent=2)
        print(f"Loaded {pokedex_id}/493")

    return pokemon_stats


if __name__ == "__main__":
    pokemon_stats = get_all_pokemon_data()
    print("Finished generating Pokémon stats!")
