import json
from collections import Counter

from .experiments import AGENTS, run_series
from .battle.battle import run_battle
from .teams.team_creation import PREMADE_TEAMS, create_premade_team

HELP = """teams                     List premade rosters
agents                    List available agents
agent <side> <name>       Example: agent 1 greedy
team <side> <id>          Example: team 2 8
show                      Show current matchup
battle                    Start a fresh battle with current settings
experiment <count> [seed] Compare current agents twice per seed (default seed 0)
tournament <count> [seed] Compare all six pairs on current teams (12 battles per seed)
history                   Show the last battle's actions
history json              Show the last result and action records as JSON
score                     Show session wins and draws
help / quit               Show commands or exit"""


def main():
    names = ["greedy", "random"]
    ids = [1, 1]
    wins = Counter()
    draws = 0
    last = None

    def matchup():
        return " vs ".join(f"P{i + 1} {names[i]} (team {ids[i]})" for i in range(2))

    print(HELP)
    print(matchup())
    while True:
        try:
            words = input("battle> ").lower().split()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        match words:
            case []:
                continue
            case ["quit" | "exit"]:
                return
            case ["help"]:
                print(HELP)
            case ["teams"]:
                for number, roster in PREMADE_TEAMS.items():
                    print(f"{number:2}  {', '.join(roster)}")
            case ["agents"]:
                print(", ".join(AGENTS))
            case ["agent", side, name] if side in ("1", "2") and name in AGENTS:
                names[int(side) - 1] = name
                print(matchup())
            case ["team", side, number] if side in ("1", "2"):
                if number not in {str(key) for key in PREMADE_TEAMS}:
                    print("Unknown team. Type 'teams' to see roster IDs.")
                    continue
                ids[int(side) - 1] = int(number)
                print(matchup())
            case ["show"]:
                print(matchup())
            case ["experiment" | "tournament" as mode, count, *rest] if len(rest) <= 1:
                try:
                    count = int(count)
                    seed = int(rest[0]) if rest else 0
                except ValueError:
                    print("Use an integer seed count and optional starting seed.")
                    continue
                participants = tuple(AGENTS) if mode == "tournament" else names

                def report(done, total, winner):
                    print(f"[{done}/{total}] {winner or 'draw'}", flush=True)

                try:
                    directory, summary = run_series(
                        participants, ids, count, seed, progress=report
                    )
                except (ValueError, OSError) as error:
                    print(f"Experiment error: {error}")
                    continue
                for name, stats in summary["agents"].items():
                    print(f"{name}: {stats['wins']}W {stats['losses']}L {stats['draws']}D"
                          f" | {stats['win_rate']:.1%} wins"
                          f" | {stats['mean_decision_ms']:.3f} ms/decision")
                print(f"Results saved in {directory.resolve()}")
            case ["battle" | "start"]:
                label = matchup()
                teams = [create_premade_team(number) for number in ids]
                result = run_battle(teams, [AGENTS[name]() for name in names])
                if result.winner is None:
                    draws += 1
                    outcome = "Draw (turn limit)"
                else:
                    winner = names[result.winner]
                    wins[winner] += 1
                    outcome = f"P{result.winner + 1} {winner} won"
                summary = f"{label} | {outcome} after {result.turns} turns"
                last = (summary, result, ids.copy(), names.copy())
                print(summary)
            case ["history"] | ["history", "json"]:
                if last is None:
                    print("No battle played yet.")
                elif len(words) == 2:
                    _, result, team_ids, agent_ids = last
                    print(json.dumps({
                        "team_ids": team_ids, "agent_ids": agent_ids, **result.to_dict()
                    }, indent=2))
                else:
                    print(last[0], *last[1].history, sep="\n")
            case ["score"]:
                print("Wins:", ", ".join(f"{name} {wins[name]}" for name in AGENTS))
                print("Draws:", draws)
            case _:
                print("Invalid command or selection. Use side 1 or 2. Type 'help' for commands.")


if __name__ == "__main__":
    main()
