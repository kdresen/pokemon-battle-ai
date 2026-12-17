"""Pure-action maximin search over simultaneous battle turns."""

from copy import copy
from math import inf
from random import Random

from ..battle.battle import BattleState, apply_choices


def _branch(state, choices):
    """Copy only mutable combat data touched by this pair of choices."""
    child = copy(state)
    child.active = state.active.copy()
    child.teams = [team.copy() for team in state.teams]
    for side, action in enumerate(choices):
        indices = {state.active[side]}
        if action.kind == "switch":
            indices.add(action.index)
        for index in indices:
            member = copy(state.teams[side][index])
            member.stages = member.stages.copy()
            member.current_hp = copy(member.current_hp)
            member.moves = tuple(copy(slot) for slot in member.moves)
            child.teams[side][index] = member
    return child


class MinimaxAgent:
    def __init__(self, depth=3):
        if type(depth) is not int or depth < 1:
            raise ValueError("depth must be a positive integer")
        self.depth = depth

    @staticmethod
    def evaluate(state: BattleState, side: int) -> float:
        """Score from the searching side's perspective."""
        if state.eliminated(side):
            return -10000
        if state.eliminated(1 - side):
            return 10000

        def value(team):
            return sum(
                100 + 100 * p.get_current_hp() / p.current_hp.max_hp
                for p in team if p.get_current_hp()
            )

        return value(state.team(side)) - value(state.team(1 - side))

    def choose_from_state(self, state, side, actions):
        if len(actions) == 1:
            return actions[0]
        search = _Search(side, self)
        return search.node(state, self.depth, -inf, inf, actions)[1]


class _Search:
    def __init__(self, side, agent):
        self.side = side
        self.agents = (agent, agent)
        self.rng = Random(0)  # Isolate optional secondary effects from live play.

    def node(self, state, depth, alpha, beta, actions=None):
        me = self.side
        other = 1 - me
        if depth == 0 or state.eliminated(me) or state.eliminated(other):
            return MinimaxAgent.evaluate(state, me), None

        # A free replacement consumes no search depth.
        for side in (me, other):
            if not state.current(side).get_current_hp():
                maximizing = side == me
                best, choice = (-inf if maximizing else inf), None
                for switch in state.legal_actions(side):
                    child = copy(state)
                    child.active = state.active.copy()
                    child.active[side] = switch.index
                    score, _ = self.node(child, depth, alpha, beta)
                    if (score > best if maximizing else score < best):
                        best, choice = score, switch
                    if maximizing:
                        alpha = max(alpha, best)
                    else:
                        beta = min(beta, best)
                    if alpha >= beta:
                        break
                return best, choice

        options = actions or state.legal_actions(me)
        replies = sorted(state.legal_actions(other), key=lambda a: -a.damage)
        best, choice = -inf, None
        for action in sorted(options, key=lambda a: -a.damage):
            worst = inf
            for reply in replies:
                pair = (action, reply) if me == 0 else (reply, action)
                score = self.pair_value(state, pair, depth, alpha, min(beta, worst))
                worst = min(worst, score)
                if worst <= alpha:
                    break
            if worst > best:
                best, choice = worst, action
            alpha = max(alpha, best)
            if alpha >= beta:
                break
        return best, choice

    def pair_value(self, state, pair, depth, alpha, beta):
        tied = (
            all(a.kind == "attack" for a in pair)
            and state.order_key(0, pair[0]) == state.order_key(1, pair[1])
        )
        if tied:
            # Both branches need exact values before averaging.
            alpha, beta = -inf, inf
        total = 0
        for first in range(2 if tied else 1):
            child = _branch(state, pair)
            apply_choices(child, pair, self.agents, self.rng, tie_first=first)
            total += self.node(child, depth - 1, alpha, beta)[0]
        return total / (2 if tied else 1)
