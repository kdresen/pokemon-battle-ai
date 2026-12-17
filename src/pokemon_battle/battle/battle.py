from copy import deepcopy
from dataclasses import asdict, dataclass, field
from random import Random
from time import perf_counter_ns
from typing import Protocol

from ..models.pokemon import Pokemon
from ..teams.team_creation import TEAM_SIZE
from .damage import Damage
from .stat_effects import EFFECTS, StatChange, apply_effect


@dataclass(frozen=True)
class Action:
    kind: str
    index: int = 0
    damage: int = 0  # Estimate against the current opponent before switches.


class Agent(Protocol):
    """Choose one supplied action using the roster and opponent snapshots."""

    def choose_action(
        self, team: list[Pokemon], opponent: Pokemon,
        actions: tuple[Action, ...], rng: Random,
    ) -> Action: ...


class StateAgent(Protocol):
    """Search agents receive both rosters, never the other side's pending choice."""

    def choose_from_state(
        self, state: "BattleState", side: int, actions: tuple[Action, ...]
    ) -> Action: ...


@dataclass(frozen=True)
class ActionRecord:
    """One decision in execution order. Target is the actual recipient or incoming member."""

    turn: int
    side: int
    agent: str
    actor: str
    action: Action
    outcome: str
    target: str | None = None
    move: str | None = None
    damage_dealt: int = 0
    hp_before: int | None = None
    remaining_hp: int | None = None
    pp_before: int | None = None
    remaining_pp: int | None = None
    stat_changes: tuple[StatChange, ...] = ()

    def __str__(self):
        changes = "".join(
            f" | P{c.side + 1} {c.stat} {c.delta:+d} (stage {c.stage:+d})"
            for c in self.stat_changes
        )
        return self._description() + changes

    def _description(self):
        prefix = f"Turn {self.turn} | P{self.side + 1}"
        if self.outcome == "replacement":
            return f"{prefix} sent out {self.target}"
        prefix += f" {self.actor}"
        if self.outcome == "switched":
            return f"{prefix} switched to {self.target}"
        if self.outcome == "passed":
            return f"{prefix} passed"
        if self.outcome == "skipped_fainted":
            return f"{prefix} fainted before using {self.move}"
        return (
            f"{prefix} used {self.move} on {self.target} "
            f"for {self.damage_dealt} damage ({self.remaining_hp} HP left)"
        )


@dataclass
class BattleResult:
    winner: int | None  # Zero-based side, or None for a draw.
    turns: int
    records: list[ActionRecord]

    @property
    def history(self) -> list[str]:
        """Render the original human-readable log on demand."""
        return [str(record) for record in self.records]

    def to_dict(self) -> dict:
        return {**asdict(self), "end_reason": self.end_reason}

    @property
    def end_reason(self) -> str:
        return "turn_limit" if self.winner is None else "elimination"


@dataclass
class BattleState:
    """Live rosters stay in their original order. Sides and slots are zero-based."""

    teams: list[list[Pokemon]]
    enable_stat_changes: bool = True
    turn_limit: int = 200
    active: list[int] = field(default_factory=lambda: [0, 0], init=False)
    turn: int = field(default=0, init=False)
    decision_ns: list[int] = field(default_factory=lambda: [0, 0], init=False)

    def __post_init__(self):
        if len(self.teams) != 2 or any(len(team) != TEAM_SIZE for team in self.teams):
            raise ValueError("A battle requires two teams of three Pokemon")
        for team in self.teams:
            for member in team:
                member.stages.clear()

    def team(self, side: int) -> list[Pokemon]:
        if side not in (0, 1):
            raise ValueError("Side must be 0 or 1")
        return self.teams[side]

    def current(self, side: int) -> Pokemon:
        return self.team(side)[self.active[side]]

    def eliminated(self, side: int) -> bool:
        return not any(member.get_current_hp() for member in self.team(side))

    def reserves(self, side: int) -> tuple[int, ...]:
        return tuple(
            index for index, member in enumerate(self.team(side))
            if index != self.active[side] and member.get_current_hp() > 0
        )

    def switch(self, side: int, index: int):
        if index not in self.reserves(side):
            raise ValueError("Switch target must be a living reserve")
        self.current(side).stages.clear()
        self.active[side] = index

    def order_key(self, side: int, action: Action) -> tuple[bool, int, int]:
        """Switch first, then compare move priority and effective Speed."""
        actor = self.current(side)
        priority = actor.moves[action.index].move.priority if action.kind == "attack" else 0
        return action.kind == "switch", priority, actor.effective_stat("speed")

    def legal_actions(self, side: int, *, estimate=True) -> tuple[Action, ...]:
        actor = self.current(side)
        opponent = self.current(1 - side)
        if self.eliminated(0) or self.eliminated(1):
            return ()
        switches = tuple(Action("switch", i) for i in self.reserves(side))
        if not actor.get_current_hp():
            return switches
        if not opponent.get_current_hp():
            return ()  # Wait for the opponent's free replacement.
        attacks = tuple(
            Action("attack", i, Damage(slot.move, actor, opponent).calculate_total_damage()
                   if estimate else 0)
            for i, slot in enumerate(actor.moves)
            if slot.current_pp > 0
            and (slot.move.category != "status" or
                 (self.enable_stat_changes and slot.move.name in EFFECTS))
        )
        return attacks + switches or (Action("pass"),)

    def choose(self, side: int, agent: Agent | StateAgent, rng: Random) -> Action:
        options = self.legal_actions(side)
        if not options:
            raise ValueError("No decision pending for this side")
        if hasattr(agent, "choose_from_state"):
            snapshot = deepcopy(self)
            start = perf_counter_ns()
            action = agent.choose_from_state(snapshot, side, options)
        else:
            team, opponent = deepcopy((self.teams[side], self.current(1 - side)))
            start = perf_counter_ns()
            action = agent.choose_action(team, opponent, options, rng)
        self.decision_ns[side] += perf_counter_ns() - start
        if action not in options:
            raise ValueError("Agent selected an illegal action")
        return action


def _execute_action(state, side, action, agent, rng) -> ActionRecord:
    actor = state.current(side)
    decision = (state.turn, side, type(agent).__name__, actor.name, action)
    if action.kind == "switch":
        outcome = "switched" if actor.get_current_hp() else "replacement"
        state.switch(side, action.index)
        incoming = state.current(side)
        hp = incoming.get_current_hp()
        return ActionRecord(*decision, outcome, target=incoming.name,
                            hp_before=hp, remaining_hp=hp)
    if action.kind == "pass":
        return ActionRecord(*decision, "passed")

    slot = actor.moves[action.index]
    effect = EFFECTS.get(slot.move.name) if state.enable_stat_changes else None
    status = slot.move.category == "status"
    target = actor if status and effect.target == "self" else state.current(1 - side)
    changes = ()
    before = target.get_current_hp()
    pp = slot.current_pp
    if actor.get_current_hp():
        slot.current_pp -= 1
        if not status:
            target.current_hp.take_damage(
                Damage(slot.move, actor, target).calculate_total_damage()
            )
        if effect and (status or target.get_current_hp() < before):
            changes = apply_effect(effect, state, side, rng)
        outcome = "executed"
    else:
        outcome = "skipped_fainted"
    after = target.get_current_hp()
    return ActionRecord(
        *decision, outcome, target=target.name, move=slot.move.name,
        damage_dealt=before - after, hp_before=before, remaining_hp=after,
        pp_before=pp, remaining_pp=slot.current_pp,
        stat_changes=changes,
    )


def resolve_turn(state: BattleState, agents, rng: Random) -> list[ActionRecord]:
    """Resolve one simultaneous decision. The caller handles replacements."""
    choices = [state.choose(side, agents[side], rng) for side in range(2)]
    return apply_choices(state, choices, agents, rng)


def apply_choices(state, choices, agents, rng, *, tie_first=None):
    """Resolve validated choices. Search can specify either speed-tie outcome."""
    state.turn += 1

    keys = [state.order_key(side, choices[side]) for side in range(2)]
    order = [0, 1]
    if keys[0] == keys[1]:
        if tie_first is None:
            rng.shuffle(order)
        else:
            order = [tie_first, 1 - tie_first]
    elif keys[1] > keys[0]:
        order.reverse()

    return [
        _execute_action(state, side, choices[side], agents[side], rng) for side in order
    ]


def _replace_fainted(state, agents, rng, records):
    """Choose a living reserve without spending the next turn's action."""
    for side in range(2):
        if state.current(side).get_current_hp() == 0:
            replacement = state.choose(side, agents[side], rng)
            records.append(_execute_action(state, side, replacement, agents[side], rng))


def run_battle(teams, agents, rng=None, turn_limit=200, *, enable_stat_changes=True,
               decision_ns=None) -> BattleResult:
    """Play two fresh teams in place. Both agents decide before either acts."""
    if type(turn_limit) is not int or turn_limit < 1:
        raise ValueError("turn_limit must be a positive integer")
    if len(agents) != 2:
        raise ValueError("A battle requires two agents")
    rng = rng or Random()
    state = BattleState(teams, enable_stat_changes=enable_stat_changes, turn_limit=turn_limit)
    if decision_ns is not None:
        state.decision_ns = decision_ns
    records = []

    while state.turn < turn_limit:
        records.extend(resolve_turn(state, agents, rng))
        for side in range(2):
            if state.eliminated(side):
                return BattleResult(1 - side, state.turn, records)
        if state.turn < turn_limit:
            _replace_fainted(state, agents, rng, records)
    return BattleResult(None, state.turn, records)
