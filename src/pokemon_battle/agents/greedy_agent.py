from ..battle.battle import Agent
from ..battle.damage import Damage


class GreedyAgent(Agent):
    """Maximize immediate HP loss, falling back to a reserve's best hit."""

    @staticmethod
    def score_action(team, opponent, action) -> tuple[int, int]:
        """Return (HP removed now, projected HP removed after a switch)."""
        hp = opponent.get_current_hp()
        if action.kind == "attack":
            return min(action.damage, hp), 0
        if action.kind == "switch":
            member = team[action.index]
            best = max(
                (Damage(slot.move, member, opponent).calculate_total_damage()
                 for slot in member.moves if slot.current_pp > 0),
                default=0,
            )
            return 0, min(best, hp)
        return 0, 0

    def choose_action(self, team, opponent, actions, rng):
        damaging = [a for a in actions if a.kind == "attack" and a.damage > 0]
        candidates = damaging or [a for a in actions if a.kind == "switch"] or actions
        return max(
            candidates,
            key=lambda a: (self.score_action(team, opponent, a), -a.index),
        )
