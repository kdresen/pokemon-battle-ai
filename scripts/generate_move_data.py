import json
from pathlib import Path
import requests

BASE_URL = "https://pokeapi.co/api/v2"
GEN4 = 4
MOVES_DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "moves_gen4.json"


def load_moves(path=MOVES_DATA_PATH):
    """Load the saved move data as a Python dictionary."""
    with open(path, encoding="utf-8") as file:
        return json.load(file)


GENERATION_NUMBERS = {
    "generation-i": 1,
    "generation-ii": 2,
    "generation-iii": 3,
    "generation-iv": 4,
    "generation-v": 5,
    "generation-vi": 6,
    "generation-vii": 7,
    "generation-viii": 8,
    "generation-ix": 9,
}


def get_gen4_move_data(move):
    # Start with the current move attributes
    power = move["power"]
    pp = move["pp"]
    move_type = move["type"]["name"]
    category = move["damage_class"]["name"]

    # Find the latest historical values applicable to Gen 4
    historical = [
        entry
        for entry in move.get("past_values", [])
        if GENERATION_NUMBERS[entry["version_group"]["name"].split("-")[0]] >= GEN4
    ]

    # PokéAPI version groups don't map directly to generations,
    # so historical values are handled separately below.

    return power, pp, move_type, category


def get_move(move_id):
    url = f"{BASE_URL}/move/{move_id}"
    response = requests.get(url, timeout=15)
    response.raise_for_status()

    data = response.json()

    # Only include moves introduced by Generation 4
    generation = GENERATION_NUMBERS[data["generation"]["name"]]

    if generation > GEN4:
        return None

    power = data["power"]
    pp = data["pp"]
    move_type = data["type"]["name"]
    category = data["damage_class"]["name"]

    # Historical values in PokéAPI are associated with version groups.
    # These identify the last version group using the old values.
    version_groups = {
        "red-blue": 1,
        "yellow": 1,
        "gold-silver": 2,
        "crystal": 2,
        "ruby-sapphire": 3,
        "emerald": 3,
        "firered-leafgreen": 3,
        "diamond-pearl": 4,
        "platinum": 4,
        "heartgold-soulsilver": 4,
        "black-white": 5,
        "black-2-white-2": 5,
        "x-y": 6,
        "omega-ruby-alpha-sapphire": 6,
        "sun-moon": 7,
        "ultra-sun-ultra-moon": 7,
        "lets-go-pikachu-lets-go-eevee": 7,
        "sword-shield": 8,
        "brilliant-diamond-and-shining-pearl": 8,
        "legends-arceus": 8,
        "scarlet-violet": 9,
    }

    applicable = [
        entry
        for entry in data.get("past_values", [])
        if version_groups.get(entry["version_group"]["name"], 0) >= GEN4
    ]

    if applicable:
        # Select the earliest historical record applicable to Gen 4
        earliest = min(
            applicable, key=lambda entry: version_groups[entry["version_group"]["name"]]
        )

        if earliest["power"] is not None:
            power = earliest["power"]

        if earliest["pp"] is not None:
            pp = earliest["pp"]

        if earliest["type"] is not None:
            move_type = earliest["type"]["name"]

    return {
        "name": data["name"].replace("-", " ").title(),
        "type": move_type.capitalize(),
        "power": power if power is not None else 0,
        "category": category,
        "max_pp": pp,
    }


def get_all_gen4_moves():
    # Get the complete move list
    response = requests.get(f"{BASE_URL}/move?limit=2000", timeout=15)
    response.raise_for_status()

    move_list = response.json()["results"]

    moves = {}

    for index, move_info in enumerate(move_list, start=1):
        # Fetch each move's detailed information
        move_id = int(move_info["url"].rstrip("/").split("/")[-1])

        move_data = get_move(move_id)

        if move_data is not None:
            moves[move_id] = move_data

        print(f"Processed {index}/{len(move_list)}")

    return moves


if __name__ == "__main__":
    moves = get_all_gen4_moves()

    MOVES_DATA_PATH.parent.mkdir(exist_ok=True)
    with MOVES_DATA_PATH.open("w", encoding="utf-8") as file:
        json.dump(moves, file, indent=2, ensure_ascii=False)

    print(f"Saved {len(moves)} Generation 1–4 moves!")
