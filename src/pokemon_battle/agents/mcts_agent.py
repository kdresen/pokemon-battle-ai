"""Decoupled UCT for simultaneous actions and single-side replacements."""

from copy import deepcopy
from dataclasses import dataclass, field
from math import isfinite, log, sqrt
from random import Random

from ..battle.battle import Action, apply_choices


@dataclass
class ActionStats:
    visits: int = 0
    reward: float = 0.0

    @property
    def mean(self):
        return self.reward / self.visits if self.visits else 0.0


@dataclass
class _Node:
    visits: int = 0
    tables: tuple = field(default_factory=lambda: ({}, {}))
    children: dict = field(default_factory=dict)

    def select(self, side, options, exploration, rng):
        table = self.tables[side]
        if not table:
            table.update((a, ActionStats()) for a in options)
        unseen = [a for a, stats in table.items() if not stats.visits]
        if unseen:
            return rng.choice(unseen)
        bonus = exploration * sqrt(log(self.visits))
        return max(table, key=lambda a: table[a].mean + bonus / sqrt(table[a].visits))


def _position(state):
    # Identical joint actions may produce different speed ties or stat changes.
    return tuple(state.active), tuple(
        (p.get_current_hp(), tuple(s.current_pp for s in p.moves),
         tuple(sorted(p.stages.items())))
        for team in state.teams for p in team
    )


class MCTSAgent:
    def __init__(self, simulations=500, exploration=sqrt(2), rollout_limit=50, seed=0):
        for value in (simulations, rollout_limit):
            if type(value) is not int or value < 1:
                raise ValueError("simulations and rollout_limit must be positive integers")
        if not isfinite(exploration) or exploration < 0:
            raise ValueError("exploration must be finite and nonnegative")
        self.simulations = simulations
        self.exploration = exploration
        self.rollout_limit = rollout_limit
        self.rng = Random(seed)
        self.last_stats: dict[Action, ActionStats] = {}

    def choose_from_state(self, state, side, actions):
        if len(actions) == 1:
            self.last_stats = {}
            return actions[0]
        root = _Node()
        for _ in range(self.simulations):
            self._simulate(deepcopy(state), root)
        # Simulated actions omit damage estimates. Return the actual legal object.
        table = root.tables[side]
        self.last_stats = {a: table[Action(a.kind, a.index)] for a in actions}
        return max(actions, key=lambda a: self.last_stats[a].visits)

    def _simulate(self, state, root):
        node = root
        path = []
        stop = min(state.turn_limit, state.turn + self.rollout_limit)
        while state.turn < stop and not (state.eliminated(0) or state.eliminated(1)):
            # A waiting side has no decision during a free replacement.
            pair = []
            for side in (0, 1):
                options = state.legal_actions(side, estimate=False)
                if not options:
                    pair.append(None)
                elif node is None:
                    pair.append(self.rng.choice(options))
                else:
                    pair.append(node.select(side, options, self.exploration, self.rng))

            if None in pair:
                side = 1 if pair[0] is None else 0
                state.switch(side, pair[side].index)
            else:
                apply_choices(state, pair, (self, self), self.rng)

            if node is not None:
                path.append((node, pair))
                key = (tuple(pair), _position(state))
                if key not in node.children:
                    node.children[key] = _Node()
                    node = None  # One expansion, then uniform random rollout.
                else:
                    node = node.children[key]

        reward = 1.0 if state.eliminated(1) else 0.0 if state.eliminated(0) else 0.5
        for parent, pair in reversed(path):
            parent.visits += 1
            for side, action in enumerate(pair):
                if action is not None:
                    stats = parent.tables[side][action]
                    stats.visits += 1
                    stats.reward += reward if side == 0 else 1 - reward
