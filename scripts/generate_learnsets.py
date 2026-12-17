import json
import os
import time

import requests

TOTAL_POKEMON = 493
VERSION_GROUP = "heartgold-soulsilver"
DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data")
LEARNSETS_PATH = os.path.join(
    DATA_PATH,
    "pokemon_learnsets_gen4.json",
)


def load_learnsets(path=LEARNSETS_PATH):
    """Load the saved learnset JSON as a Python dictionary."""
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def _request_pokemon_data(pokedex_id):
    url = f"https://pokeapi.co/api/v2/pokemon/{pokedex_id}"

    for attempt in range(3):
        try:
            response = requests.get(url, timeout=15)
            response.raise_for_status()
            return response.json()
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
            if attempt == 2:
                raise
            time.sleep(2**attempt)


def get_legal_moves(pokedex_id, level=50):
    return get_legal_moves_from_data(_request_pokemon_data(pokedex_id), level)


def get_all_learnsets(output_path=LEARNSETS_PATH, level=50):
    """Fetch legal Generation 4 moves for every Generation 4 Pokémon."""
    if os.path.exists(output_path):
        with open(output_path, encoding="utf-8") as file:
            learnsets = json.load(file)
    else:
        learnsets = {}

    for pokedex_id in range(1, TOTAL_POKEMON + 1):
        data = _request_pokemon_data(pokedex_id)
        pokemon_name = data["name"].replace("-", " ").title()

        if pokemon_name in learnsets:
            print(f"Already loaded {pokemon_name} ({pokedex_id}/{TOTAL_POKEMON})")
            continue

        learnsets[pokemon_name] = get_legal_moves_from_data(data, level)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(learnsets, file, indent=2, ensure_ascii=False)
        print(f"Loaded {pokemon_name} ({pokedex_id}/{TOTAL_POKEMON})")

    return learnsets


def get_legal_moves_from_data(data, level=50):
    legal_moves = set()

    for move_entry in data["moves"]:
        move_name = move_entry["move"]["name"].replace("-", " ").title()

        for detail in move_entry["version_group_details"]:
            if detail["version_group"]["name"] != VERSION_GROUP:
                continue

            method = detail["move_learn_method"]["name"]
            required_level = detail["level_learned_at"]

            if method == "level-up" and required_level <= level:
                legal_moves.add(move_name)
            elif method in ("machine", "tutor"):
                legal_moves.add(move_name)

    return sorted(legal_moves)


if __name__ == "__main__":
    get_all_learnsets()
    print("Finished generating Pokémon learnsets!")
