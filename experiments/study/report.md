# Full study · 3,000 battles

## Win rate by opponent

Row agent against column opponent. Draws count in the denominator.

| Agent | random | greedy | minimax | mcts |
|---|---:|---:|---:|---:|
| random | — | 4.8% | 5.4% | 5.0% |
| greedy | 95.2% | — | 71.6% | 45.0% |
| minimax | 94.6% | 28.4% | — | 29.6% |
| mcts | 95.0% | 55.0% | 70.4% | — |

## Overall performance

| Agent | W–L–D | Win rate | ms/decision | Turns/game | Switches/game | Damage/game |
|---|---:|---:|---:|---:|---:|---:|
| random | 76–1424–0 | 5.1% | 0.0027 | 8.58 | 1.96 | 201.8 |
| greedy | 1059–441–0 | 70.6% | 0.0134 | 7.81 | 0.00 | 388.2 |
| minimax | 763–737–0 | 50.9% | 143.1562 | 7.47 | 1.15 | 335.4 |
| mcts | 1102–398–0 | 73.5% | 347.0577 | 8.21 | 0.64 | 379.7 |

## Head-to-head results

| Agent | Opponent | W–L–D | Win rate | 95% paired bootstrap interval |
|---|---|---:|---:|---:|
| random | greedy | 24–476–0 | 4.8% | 3.2%–6.6% |
| greedy | random | 476–24–0 | 95.2% | 93.2%–96.8% |
| random | minimax | 27–473–0 | 5.4% | 3.6%–7.6% |
| minimax | random | 473–27–0 | 94.6% | 92.4%–96.4% |
| random | mcts | 25–475–0 | 5.0% | 3.2%–7.0% |
| mcts | random | 475–25–0 | 95.0% | 93.0%–96.8% |
| greedy | minimax | 358–142–0 | 71.6% | 69.6%–73.4% |
| minimax | greedy | 142–358–0 | 28.4% | 26.6%–30.4% |
| greedy | mcts | 225–275–0 | 45.0% | 41.6%–48.4% |
| mcts | greedy | 275–225–0 | 55.0% | 51.6%–58.4% |
| minimax | mcts | 148–352–0 | 29.6% | 26.4%–33.0% |
| mcts | minimax | 352–148–0 | 70.4% | 67.0%–73.6% |

## Roster sensitivity

Win rate for the first agent across both assignments.

| Matchup | Teams 1 / 1 | Teams 1 / 5 | Teams 1 / 8 | Teams 1 / 9 | Teams 1 / 11 |
|---|---:|---:|---:|---:|---:|
| random vs greedy | 5.0% | 4.0% | 3.0% | 4.0% | 8.0% |
| random vs minimax | 4.0% | 4.0% | 10.0% | 6.0% | 3.0% |
| random vs mcts | 8.0% | 4.0% | 2.0% | 6.0% | 5.0% |
| greedy vs minimax | 100.0% | 83.0% | 50.0% | 75.0% | 50.0% |
| greedy vs mcts | 47.0% | 48.0% | 24.0% | 56.0% | 50.0% |
| minimax vs mcts | 17.0% | 27.0% | 23.0% | 33.0% | 48.0% |

Timing covers agent calls only. Intervals reflect seed variation within the selected rosters. Repeated deterministic games can produce zero-width intervals. These estimates do not measure generalization to other teams.
