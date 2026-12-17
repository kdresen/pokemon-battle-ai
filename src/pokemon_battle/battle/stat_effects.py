"""Opt-in effects for supported moves. No status ailments or accuracy rolls."""

from dataclasses import dataclass


@dataclass(frozen=True)
class StatEffect:
    target: str
    changes: tuple[tuple[str, int], ...]
    chance: float = 1.0


def _self(**changes):
    return StatEffect("self", tuple(changes.items()))


def _opponent(chance=1.0, **changes):
    return StatEffect("opponent", tuple(changes.items()), chance)


EFFECTS = {
    "Swords Dance": _self(attack=2),
    "Howl": _self(attack=1),
    "Harden": _self(defense=1),
    "Iron Defense": _self(defense=2),
    "Nasty Plot": _self(sp_attack=2),
    "Amnesia": _self(sp_defense=2),
    "Agility": _self(speed=2),
    "Dragon Dance": _self(attack=1, speed=1),
    "Bulk Up": _self(attack=1, defense=1),
    "Calm Mind": _self(sp_attack=1, sp_defense=1),
    "Growl": _opponent(attack=-1),
    "Charm": _opponent(attack=-2),
    "Tail Whip": _opponent(defense=-1),
    "Leer": _opponent(defense=-1),
    "Screech": _opponent(defense=-2),
    "Fake Tears": _opponent(sp_defense=-2),
    "Metal Sound": _opponent(sp_defense=-2),
    "Scary Face": _opponent(speed=-2),
    "Close Combat": _self(defense=-1, sp_defense=-1),
    "Crunch": _opponent(0.2, defense=-1),
    "Psychic": _opponent(0.1, sp_defense=-1),
}


@dataclass(frozen=True)
class StatChange:
    side: int
    stat: str
    delta: int
    stage: int


def apply_effect(effect, state, side, rng):
    recipient = side if effect.target == "self" else 1 - side
    member = state.current(recipient)
    if not member.get_current_hp() or (effect.chance < 1 and rng.random() >= effect.chance):
        return ()
    changes = []
    for stat, amount in effect.changes:
        delta = member.change_stage(stat, amount)
        changes.append(StatChange(recipient, stat, delta, member.stages[stat]))
    return tuple(changes)
