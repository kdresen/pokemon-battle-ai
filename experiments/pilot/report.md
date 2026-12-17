# Pilot only · 12 battles

## Win rate by opponent

Row agent against column opponent. Draws count in the denominator.

| Agent | random | greedy | minimax | mcts |
|---|---:|---:|---:|---:|
| random | — | 0.0% | 0.0% | 0.0% |
| greedy | 100.0% | — | 100.0% | 50.0% |
| minimax | 100.0% | 0.0% | — | 0.0% |
| mcts | 100.0% | 50.0% | 100.0% | — |

## Overall performance

| Agent | W–L–D | Win rate | ms/decision | Turns/game | Switches/game | Damage/game |
|---|---:|---:|---:|---:|---:|---:|
| random | 0–6–0 | 0.0% | 0.0016 | 9.83 | 1.33 | 232.8 |
| greedy | 5–1–0 | 83.3% | 0.0100 | 9.17 | 0.00 | 405.0 |
| minimax | 2–4–0 | 33.3% | 200.2908 | 9.00 | 1.00 | 270.8 |
| mcts | 5–1–0 | 83.3% | 308.8302 | 8.67 | 1.33 | 420.8 |

## Head-to-head results

| Agent | Opponent | W–L–D | Win rate | 95% paired bootstrap interval |
|---|---|---:|---:|---:|
| random | greedy | 0–2–0 | 0.0% | Insufficient seeds |
| greedy | random | 2–0–0 | 100.0% | Insufficient seeds |
| random | minimax | 0–2–0 | 0.0% | Insufficient seeds |
| minimax | random | 2–0–0 | 100.0% | Insufficient seeds |
| random | mcts | 0–2–0 | 0.0% | Insufficient seeds |
| mcts | random | 2–0–0 | 100.0% | Insufficient seeds |
| greedy | minimax | 2–0–0 | 100.0% | Insufficient seeds |
| minimax | greedy | 0–2–0 | 0.0% | Insufficient seeds |
| greedy | mcts | 1–1–0 | 50.0% | Insufficient seeds |
| mcts | greedy | 1–1–0 | 50.0% | Insufficient seeds |
| minimax | mcts | 0–2–0 | 0.0% | Insufficient seeds |
| mcts | minimax | 2–0–0 | 100.0% | Insufficient seeds |

## Roster sensitivity

Win rate for the first agent across both assignments.

| Matchup | Teams 1 / 1 |
|---|---:|
| random vs greedy | 0.0% |
| random vs minimax | 0.0% |
| random vs mcts | 0.0% |
| greedy vs minimax | 100.0% |
| greedy vs mcts | 50.0% |
| minimax vs mcts | 0.0% |

Timing covers agent calls only. Intervals reflect seed variation within the selected rosters. Repeated deterministic games can produce zero-width intervals. These estimates do not measure generalization to other teams.
