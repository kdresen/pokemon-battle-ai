from ..battle.battle import Agent


class RandomAgent(Agent):
    """Uniform baseline: each legal action has probability 1 / len(actions)."""

    def choose_action(self, team, opponent, actions, rng):
        return rng.choice(actions)
