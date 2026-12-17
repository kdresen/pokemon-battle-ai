# represents available attacks

from dataclasses import dataclass
from ..data_loader import load_moves

# Generation IV brackets. The generated move data omits priority, and later
# generations changed several values (including Extreme Speed and Fake Out).
# https://bulbapedia.bulbagarden.net/wiki/Priority#Generation_IV
_PRIORITY_GROUPS = {
    5: ("Helping Hand",),
    4: ("Magic Coat", "Snatch"),
    3: ("Detect", "Endure", "Follow Me", "Protect"),
    2: ("Feint",),
    1: (
        "Aqua Jet", "Bide", "Bullet Punch", "Extreme Speed", "Fake Out",
        "Ice Shard", "Mach Punch", "Quick Attack", "Shadow Sneak",
        "Sucker Punch", "Vacuum Wave",
    ),
    -1: ("Vital Throw",),
    -3: ("Focus Punch",),
    -4: ("Avalanche", "Revenge"),
    -5: ("Counter", "Mirror Coat"),
    -6: ("Roar", "Whirlwind"),
    -7: ("Trick Room",),
}
MOVE_PRIORITY = {
    name: priority for priority, names in _PRIORITY_GROUPS.items() for name in names
}


@dataclass(frozen=True, init=False)
class Move:
    name: str
    type: str
    power: int
    category: str  # "physical" or "special"
    max_pp: int
    priority: int

    def __init__(self, name: str):
        moves = load_moves()

        move = next(
            (move for move in moves.values() if move["name"] == name),
            None,
        )
        if move is None:
            raise ValueError(f"Unknown move: {name}")

        object.__setattr__(self, "name", move["name"])
        object.__setattr__(self, "type", move["type"])
        object.__setattr__(self, "power", move["power"])
        object.__setattr__(self, "category", move["category"])
        object.__setattr__(self, "max_pp", move["max_pp"])
        object.__setattr__(self, "priority", MOVE_PRIORITY.get(name, 0))


@dataclass
class MoveSlot:
    move: Move
    current_pp: int
