import json
from functools import lru_cache
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parents[2] / "data"


@lru_cache
def load_moves():
    with (DATA_PATH / "moves_gen4.json").open(encoding="utf-8") as file:
        return json.load(file)


@lru_cache
def load_pokemon_stats():
    with (DATA_PATH / "pokemon_stats_gen4.json").open(encoding="utf-8") as file:
        return json.load(file)


@lru_cache
def load_learnsets():
    with (DATA_PATH / "pokemon_learnsets_gen4.json").open(encoding="utf-8") as file:
        return json.load(file)
