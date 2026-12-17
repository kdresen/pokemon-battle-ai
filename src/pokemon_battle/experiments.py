"""Paired, seeded agent comparisons with one replayable log per series."""

import json
from collections import Counter
from datetime import datetime
from itertools import combinations
from pathlib import Path
from random import Random

from .agents.greedy_agent import GreedyAgent
from .agents.minimax_agent import MinimaxAgent
from .agents.mcts_agent import MCTSAgent
from .agents.random_agent import RandomAgent
from .battle.battle import run_battle
from .models.move import MOVE_PRIORITY
from .teams.team_creation import PREMADE_TEAMS, create_premade_team

AGENTS = {
    "random": RandomAgent, "greedy": GreedyAgent,
    "minimax": MinimaxAgent, "mcts": MCTSAgent,
}


def _stats():
    return dict(wins=0, losses=0, draws=0, turns=0, decisions=0, decision_ns=0,
                damage=0, switches=0, replacements=0, passes=0, skipped=0,
                priority_moves=0, stat_moves=0, moves=Counter())


def _record(stats, result, side, elapsed):
    outcome = "draws" if result.winner is None else (
        "wins" if result.winner == side else "losses"
    )
    stats[outcome] += 1
    stats["turns"] += result.turns
    stats["decision_ns"] += elapsed
    for r in result.records:
        if r.side != side:
            continue
        stats["decisions"] += 1
        if r.outcome == "executed":
            stats["moves"][r.move] += 1
            stats["damage"] += r.damage_dealt
            stats["priority_moves"] += MOVE_PRIORITY.get(r.move, 0) > 0
            stats["stat_moves"] += bool(r.stat_changes)
        else:
            key = {"switched": "switches", "replacement": "replacements",
                   "passed": "passes", "skipped_fainted": "skipped"}[r.outcome]
            stats[key] += 1


def _finish(stats):
    games = stats["wins"] + stats["losses"] + stats["draws"]
    stats.update(
        battles=games, win_rate=stats["wins"] / games,
        mean_turns=stats["turns"] / games,
        mean_decision_ms=stats["decision_ns"] / stats["decisions"] / 1_000_000,
    )


def run_series(names, team_ids, count=1, seed=0, *, output="experiments/results",
               turn_limit=200, progress=None):
    """Play each pair in both assignments for each of count consecutive seeds."""
    names, team_ids = tuple(names), tuple(team_ids)
    if len(set(names)) != len(names) or len(names) < 2 or set(names) - AGENTS.keys():
        raise ValueError("Choose at least two distinct available agents.")
    if len(team_ids) != 2 or any(i not in PREMADE_TEAMS for i in team_ids):
        raise ValueError("Choose two valid premade team IDs.")
    if any(type(x) is not int or x < 1 for x in (count, turn_limit)):
        raise ValueError("Seed count and turn limit must be positive integers.")
    if type(seed) is not int or seed < 0:
        raise ValueError("Starting seed must be a nonnegative integer.")

    directory = Path(output) / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    directory.mkdir(parents=True)
    totals = {name: _stats() for name in names}
    pairs = list(combinations(names, 2))
    matchups = {}
    played = draws = 0
    with (directory / "battles.jsonl").open("x", encoding="utf-8") as log:
        for pair in pairs:
            matchup = {name: _stats() for name in pair}
            matchups[" vs ".join(pair)] = matchup
            for current in range(seed, seed + count):
                for assignment in (pair, pair[::-1]):
                    agents = [MCTSAgent(seed=current) if n == "mcts" else AGENTS[n]()
                              for n in assignment]
                    teams = [create_premade_team(i) for i in team_ids]
                    elapsed = [0, 0]
                    result = run_battle(teams, agents, Random(current), turn_limit,
                                        decision_ns=elapsed)
                    played += 1
                    draws += result.winner is None
                    winner = None if result.winner is None else assignment[result.winner]
                    row = dict(battle_id=played, seed=current, team_ids=team_ids,
                               agent_ids=assignment, winner_agent=winner,
                               turn_limit=turn_limit, **result.to_dict())
                    print(json.dumps(row), file=log, flush=True)
                    for side, name in enumerate(assignment):
                        for stats in (totals[name], matchup[name]):
                            _record(stats, result, side, elapsed[side])
                    if progress:
                        progress(played, len(pairs) * count * 2, winner)
            for stats in matchup.values():
                _finish(stats)
    for stats in totals.values():
        _finish(stats)
    summary = dict(battles=played, draws=draws, team_ids=list(team_ids), first_seed=seed,
                   seed_count=count, turn_limit=turn_limit, agents=totals, matchups=matchups)
    (directory / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return directory, summary
