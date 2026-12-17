"""Balanced, resumable head-to-head benchmark built on the paired runner."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
from random import Random

from .experiments import AGENTS, run_series

PAIRS = tuple(combinations(AGENTS, 2))
SCENARIOS = ((1, 1), (1, 5), (1, 8), (1, 9), (1, 11))
SEEDS = 50
FIRST_SEED = 47000


def schedule(count=SEEDS, scenarios=SCENARIOS):
    for i in range(count):
        for j, teams in enumerate(scenarios):
            seed = FIRST_SEED + j * SEEDS + i
            for pair in PAIRS:
                yield pair, teams, seed


def fingerprint():
    package = Path(__file__).parent
    digest = hashlib.sha256()
    for path in sorted(package.rglob("*.py")) + sorted((package.parents[1] / "data").glob("*.json")):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def checkpoint(root, job):
    pair, teams, seed = job
    return root / "pairs" / f"{'-'.join(pair)}_{teams[0]}-{teams[1]}_{seed}"


def validate(folder, job):
    pair, teams, seed = job
    rows = [json.loads(line) for line in (folder / "battles.jsonl").read_text().splitlines()]
    summary = json.loads((folder / "summary.json").read_text())
    if len(rows) != 2 or summary["battles"] != 2:
        raise ValueError(f"Incomplete pair: {folder}")
    for row, order in zip(rows, (pair, pair[::-1])):
        winner = None if row["winner"] is None else order[row["winner"]]
        if (tuple(row["agent_ids"]) != order or tuple(row["team_ids"]) != teams
                or row["seed"] != seed or row["winner_agent"] != winner
                or len(row["records"]) < 2 * row["turns"]):
            raise ValueError(f"Unexpected battle assignment or record: {folder}")
    for name in pair:
        stats = summary["agents"][name]
        wins = sum(row["winner_agent"] == name for row in rows)
        draws = sum(row["winner"] is None for row in rows)
        if (stats["wins"], stats["draws"], stats["losses"]) != (wins, draws, 2-wins-draws):
            raise ValueError(f"Result mismatch: {folder}")
    return summary["agents"]


def paired_interval(groups):
    """Resample whole two-game seed blocks separately inside each team scenario."""
    if min(map(len, groups.values())) < 2:
        return None
    rng = Random(470)
    games = 2 * sum(map(len, groups.values()))
    samples = sorted(
        sum(sum(rng.choices(values, k=len(values))) for values in groups.values()) / games
        for _ in range(2000)
    )
    return samples[49], samples[1949]


def aggregate(entries):
    totals = Counter()
    moves = Counter()
    groups = defaultdict(list)
    for teams, stats in entries:
        groups[teams].append(stats["wins"])
        moves.update(stats["moves"])
        for key in ("wins", "losses", "draws", "turns", "decisions", "decision_ns",
                    "damage", "switches", "replacements", "priority_moves", "stat_moves",
                    "skipped", "passes"):
            totals[key] += stats[key]
    games = totals["wins"] + totals["draws"] + totals["losses"]
    return dict(totals, games=games, win_rate=totals["wins"]/games,
                mean_turns=totals["turns"]/games,
                mean_decision_ms=totals["decision_ns"]/totals["decisions"]/1e6,
                switches_per_game=totals["switches"]/games,
                damage_per_game=totals["damage"]/games, moves=dict(moves.most_common()))


def report(root, jobs, pilot=False):
    overall, versus, scenarios = defaultdict(list), defaultdict(list), defaultdict(list)
    for job in jobs:
        pair, teams, seed = job
        stats = validate(checkpoint(root, job), job)
        for name, other in (pair, pair[::-1]):
            entry = (teams, stats[name])
            overall[name].append(entry)
            versus[name, other].append(entry)
            scenarios[name, other, teams].append(entry)
    results = {name: aggregate(entries) for name, entries in overall.items()}
    head = {}
    for (name, other), entries in versus.items():
        groups = defaultdict(list)
        for teams, stats in entries:
            groups[teams].append(stats["wins"])
        head[name, other] = dict(aggregate(entries), interval=paired_interval(groups))
    title = "Pilot only" if pilot else "Full study"
    lines = [f"# {title} · {2 * len(jobs):,} battles", "",
             "## Win rate by opponent", "",
             "Row agent against column opponent. Draws count in the denominator.", "",
             "| Agent | " + " | ".join(AGENTS) + " |",
             "|---|" + "---:|" * len(AGENTS)]
    for name in AGENTS:
        cells = ["—" if name == other else f"{head[name, other]['win_rate']:.1%}"
                 for other in AGENTS]
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    lines += ["", "## Overall performance", "",
              "| Agent | W–L–D | Win rate | ms/decision | Turns/game | Switches/game | Damage/game |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for name, s in results.items():
        lines.append(f"| {name} | {s['wins']}–{s['losses']}–{s['draws']} | {s['win_rate']:.1%} | "
                     f"{s['mean_decision_ms']:.4f} | {s['mean_turns']:.2f} | "
                     f"{s['switches_per_game']:.2f} | {s['damage_per_game']:.1f} |")
    lines += ["", "## Head-to-head results", "",
              "| Agent | Opponent | W–L–D | Win rate | 95% paired bootstrap interval |",
              "|---|---|---:|---:|---:|"]
    for (a, b), s in head.items():
        ci = s["interval"]
        label = f"{ci[0]:.1%}–{ci[1]:.1%}" if ci else "Insufficient seeds"
        lines.append(f"| {a} | {b} | {s['wins']}–{s['losses']}–{s['draws']} | "
                     f"{s['win_rate']:.1%} | {label} |")
    lines += ["", "## Roster sensitivity", "",
              "Win rate for the first agent across both assignments.", "",
              "| Matchup | " + " | ".join(f"Teams {a} / {b}" for a,b in dict.fromkeys(j[1] for j in jobs)) + " |",
              "|---|" + "---:|" * len(set(j[1] for j in jobs))]
    for a,b in PAIRS:
        cells = [f"{aggregate(scenarios[a,b,t])['win_rate']:.1%}" for t in dict.fromkeys(j[1] for j in jobs)]
        lines.append(f"| {a} vs {b} | " + " | ".join(cells) + " |")
    lines += ["", "Timing covers agent calls only. Intervals reflect seed variation within the selected rosters. "
              "Repeated deterministic games can produce zero-width intervals. "
              "These estimates do not measure generalization to other teams."]
    data = dict(battles=2*len(jobs), pilot=pilot, agents=results,
                matchups={f"{a} vs {b}": s for (a,b),s in head.items()},
                scenarios={f"{a} vs {b} teams {t[0]}-{t[1]}": aggregate(v)
                           for (a,b,t),v in scenarios.items()})
    (root / "analysis.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    (root / "report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")


def run(root, pilot=False):
    jobs = list(schedule(1, SCENARIOS[:1]) if pilot else schedule())
    root.mkdir(parents=True, exist_ok=True)
    manifest = root / "manifest.json"
    config = json.dumps(dict(pilot=pilot, fingerprint=fingerprint(), jobs=jobs), indent=2)
    if manifest.exists() and manifest.read_text() != config:
        raise ValueError("Code, data or design changed. Choose a fresh --output folder.")
    manifest.write_text(config)
    for i, job in enumerate(jobs, 1):
        dest = checkpoint(root, job)
        if dest.exists():
            continue
        pair, teams, seed = job
        print(f"Pair {i}/{len(jobs)}: {pair}, teams {teams}, seed {seed}", flush=True)
        folder, _ = run_series(pair, teams, seed=seed, output=root / "pending")
        validate(folder, job)
        dest.parent.mkdir(exist_ok=True)
        folder.rename(dest)
    report(root, jobs, pilot)
    print((root / "report.md").resolve())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", action="store_true", help="12 battles on mirrored Team 1")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    run(args.output or Path("experiments") / ("pilot" if args.pilot else "study"), args.pilot)
