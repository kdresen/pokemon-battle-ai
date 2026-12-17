# represents pokemon and their stats

from dataclasses import dataclass, field
import random
from ..data_loader import load_learnsets, load_pokemon_stats
from .move import Move, MoveSlot

MAX_MOVE_SLOTS = 4


class Health:
    def __init__(self, max_hp):
        # The stats file already contains level-50 HP.
        self.max_hp = max_hp
        self.current_hp = self.max_hp

    def take_damage(self, damage):
        self.current_hp -= damage
        if self.current_hp < 0:
            self.current_hp = 0

    def heal(self, amount):
        self.current_hp += amount
        if self.current_hp > self.max_hp:
            self.current_hp = self.max_hp

    def get_current_hp(self):
        return self.current_hp


@dataclass
class Pokemon:
    name: str
    moves: tuple[MoveSlot, ...] = ()
    types: tuple[str, ...] = field(init=False)
    learnset: tuple[str, ...] = field(init=False)
    hp: int = field(init=False)
    attack: int = field(init=False)
    defense: int = field(init=False)
    sp_attack: int = field(init=False)
    sp_defense: int = field(init=False)
    speed: int = field(init=False)
    current_hp: Health = field(init=False)
    stages: dict[str, int] = field(default_factory=dict, init=False)

    def change_stage(self, stat: str, delta: int) -> int:
        if stat not in ("attack", "defense", "sp_attack", "sp_defense", "speed"):
            raise ValueError(f"Unsupported combat stat: {stat}")
        old = self.stages.get(stat, 0)
        self.stages[stat] = max(-6, min(6, old + delta))
        return self.stages[stat] - old

    def effective_stat(self, stat: str) -> int:
        stage = self.stages.get(stat, 0)
        base = getattr(self, stat)
        return max(1, base * (2 + max(stage, 0)) // (2 + max(-stage, 0)))

    @classmethod
    def with_moves(cls, name, move_names):
        """Create a Pokémon with manually selected moves."""
        moves = []
        for move_name in move_names:
            move = Move(move_name)
            moves.append(MoveSlot(move=move, current_pp=move.max_pp))
        return cls(name=name, moves=moves)

    @classmethod
    def with_random_moves(cls, name, move_count=MAX_MOVE_SLOTS, rng=None):
        """Create a Pokémon with randomly selected moves from its learnset."""
        if not 0 <= move_count <= MAX_MOVE_SLOTS:
            raise ValueError(f"move_count must be between 0 and {MAX_MOVE_SLOTS}")

        learnsets = load_learnsets()
        try:
            learnset = learnsets[name]
        except KeyError as error:
            raise ValueError(f"Unknown Pokemon: {name}") from error

        random_generator = rng or random
        selected_moves = random_generator.sample(learnset, move_count)
        return cls.with_moves(name, selected_moves)

    def __post_init__(self):
        if len(self.moves) > MAX_MOVE_SLOTS:
            raise ValueError(f"A Pokemon cannot have more than {MAX_MOVE_SLOTS} moves")

        try:
            stats = load_pokemon_stats()[self.name]
        except FileNotFoundError as error:
            raise FileNotFoundError("Pokemon stats data file not found") from error
        except KeyError as error:
            raise ValueError(f"Unknown Pokemon: {self.name}") from error

        try:
            self.learnset = tuple(load_learnsets()[self.name])
        except KeyError as error:
            raise ValueError(f"Learnset not found for Pokemon: {self.name}") from error

        illegal_moves = [
            move_slot.move.name
            for move_slot in self.moves
            if move_slot.move.name not in self.learnset
        ]
        if illegal_moves:
            raise ValueError(f"{self.name} cannot learn: {', '.join(illegal_moves)}")

        self.types = tuple(stats["types"])
        self.hp = stats["hp"]
        self.attack = stats["attack"]
        self.defense = stats["defense"]
        self.sp_attack = stats["sp_attack"]
        self.sp_defense = stats["sp_defense"]
        self.speed = stats["speed"]
        self.current_hp = Health(self.hp)

    def get_current_hp(self):
        return self.current_hp.get_current_hp()

    def get_move_pp(self, move_name):
        for move_slot in self.moves:
            if move_slot.move.name == move_name:
                return move_slot.current_pp
        return 0

    def get_learnset(self):
        return self.learnset
