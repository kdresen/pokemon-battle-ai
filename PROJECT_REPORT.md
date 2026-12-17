# When does looking ahead pay off in 3v3 Pokémon battles?

**CS470 · Experimental AI project · December 2026**

Monte Carlo Tree Search (MCTS) won **1,102 of 1,500 battles (73.5%)**, the best overall record. Greedy finished just 43 wins behind while averaging 0.0134 milliseconds per decision, compared with 347 milliseconds for MCTS. The biggest surprise was the result against depth-3 Minimax. Greedy won 358 of their 500 battles, including every game in which both agents had the same roster.

The Public Github project repository can be found at [kdresen-github-link](https://github.com/kdresen/pokemon-battle-ai). You have full permission to copy and use it for future BYU CS classes.

## Goal and implementation

My goal was to build a small battle simulator where different AI algorithms could play under the same rules. I wanted to find out when looking ahead helped enough to justify the extra computation. I started with two simple strategies, Random and Greedy, then added two search strategies that handle uncertainty differently.

The simulator uses seven Pokémon arranged into 12 premade teams. Each team is a list of three Pokémon, each with four legal moves. One member per side is active. At the start of a turn, both agents choose independently from legal moves and switches. Switches resolve first, then move priority, then effective Speed. A seeded random draw breaks remaining ties. A Pokémon that faints before acting loses its action without spending a move use. Its agent chooses a free replacement if one remains.

The damage calculation uses move power, physical or special combat stats, type effectiveness and a bonus for attacks matching the user's type. Buffs and debuffs change combat stats until the Pokémon switches out. Status ailments, accuracy rolls, critical hits and random damage variation are excluded. The battle ends when one roster is eliminated or 200 turns have elapsed.

Separating the [battle engine](src/pokemon_battle/battle/battle.py) from the [agents](src/pokemon_battle/agents/) made it possible to reuse turn resolution during search. The log records the action chosen, whether it executed, its target, actual HP lost, remaining move uses and stat changes. This distinction matters when a switch redirects an attack or a knockout cancels it.

## Four decision rules

| Agent                                                 | How it chooses                                                                                                                                                                    | What it misses                                                                          |
| ----------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| [Random](src/pokemon_battle/agents/random_agent.py)   | Samples uniformly from legal choices, including switches.                                                                                                                         | It gives a guaranteed knockout and an ineffective move equal probability.               |
| [Greedy](src/pokemon_battle/agents/greedy_agent.py)   | Maximizes immediate damage capped at the target's remaining HP. When it needs a replacement or cannot deal damage, it compares the reserves' strongest usable attacks.            | It assigns no immediate damage to setup moves and does not anticipate incoming attacks. |
| [Minimax](src/pokemon_battle/agents/minimax_agent.py) | Searches three complete turns with alpha-beta pruning. For each action it considers the worst opposing response and selects the best of those outcomes.                           | Its opponent model can be overly cautious against predictable policies.                 |
| [MCTS](src/pokemon_battle/agents/mcts_agent.py)       | Runs 500 simulations per nontrivial decision. Each side independently balances estimated reward against exploration using Decoupled UCT. It selects the most visited root action. | Random simulated play can differ from the real opponent's strategy.                     |

Minimax gives each surviving Pokémon 100 points plus its remaining HP percentage and subtracts the opposing team's total. A full-health member is worth 200 points, a half-health member 150 and a fainted member zero. Wins and losses score +10,000 and −10,000. Speed, typing and stat changes influence simulated turns, but the final heuristic does not separately value them.

MCTS gives a win 1, a loss 0 and a draw or unresolved 50-turn simulation 0.5. After expanding the tree it samples legal actions uniformly. Each side learns from its own rewards. Both search agents see copies of both rosters. Neither sees the opponent's pending choice.

## Experiment and verification

I compared all six distinct algorithm pairs. Each played five roster scenarios with 50 seeds per scenario. For each seed the agents exchanged team assignments and played again with fresh HP and move uses. That produced **500 battles per matchup, 1,500 appearances per agent and 3,000 distinct battles**. The separate pilot is excluded. One pilot seed also appears in the full schedule, so the pilot provides no additional independent evidence.

The [test suite](tests/) passed all 108 tests, including damage calculations, priority, forced replacements, legal actions, search isolation and reproducible logs. One implementation error caught during development was double-counting HP. The imported data already contained level-50 HP, so applying another HP formula inflated Bulbasaur's health from 105 to 320. Correcting it changed which attacks could deliver a knockout.

For the final analysis, all 1,500 paired checkpoints were checked against the schedule. Every battle ended by elimination.

## Results

| Agent   |  Wins | Losses | Win rate | Mean ms per decision | Mean turns per game |
| ------- | ----: | -----: | -------: | -------------------: | ------------------: |
| MCTS    | 1,102 |    398 |    73.5% |             347.0577 |                8.21 |
| Greedy  | 1,059 |    441 |    70.6% |               0.0134 |                7.81 |
| Minimax |   763 |    737 |    50.9% |             143.1562 |                7.47 |
| Random  |    76 |  1,424 |     5.1% |               0.0027 |                8.58 |

Timing covers the agent call, including replacement decisions. It excludes the engine's preparation of snapshots and the time spent writing logs. The agents had different computational budgets. These measurements describe the implementations on the study machine.

### Head-to-head performance

Each row reports the first agent's record against the second. The 95% intervals come from 2,000 bootstrap resamples that kept both games of a seed together and resampled separately within each roster scenario.

| First agent | Opponent | Wins–losses | Win rate | 95% interval |
| ----------- | -------- | ----------: | -------: | -----------: |
| MCTS        | Greedy   |     275–225 |    55.0% |   51.6–58.4% |
| MCTS        | Minimax  |     352–148 |    70.4% |   67.0–73.6% |
| Greedy      | Minimax  |     358–142 |    71.6% |   69.6–73.4% |
| MCTS        | Random   |      475–25 |    95.0% |   93.0–96.8% |
| Greedy      | Random   |      476–24 |    95.2% |   93.2–96.8% |
| Minimax     | Random   |      473–27 |    94.6% |   92.4–96.4% |

All three informed agents won about 95% of their games against Random. Removing those games makes the differences clearer. Against the other two informed agents, MCTS won **62.7%**, Greedy **58.3%** and Minimax **29.0%**. Minimax's overall record above 50% depended heavily on its wins against Random.

### How much did the roster matter?

Each cell is the first agent's wins in 100 games, split evenly between assignments. Team 1 consists of Infernape, Starmie and Garchomp. Team 5 changes the lead to Blaziken. Team 8 uses Blaziken, Lapras and Tyranitar. Team 9 changes the lead to Lucario. Team 11 uses Lucario, Lapras and Garchomp.

| Matchup           | 1 vs 1 | 1 vs 5 | 1 vs 8 | 1 vs 9 | 1 vs 11 |
| ----------------- | -----: | -----: | -----: | -----: | ------: |
| MCTS vs Greedy    |     53 |     52 |     76 |     44 |      50 |
| MCTS vs Minimax   |     83 |     73 |     77 |     67 |      52 |
| Greedy vs Minimax |    100 |     83 |     50 |     75 |      50 |

MCTS's advantage over Greedy was concentrated in one scenario. It won 76 of 100 games with Teams 1 and 8. Across the other four scenarios combined, it won **199 of 400 (49.75%)**. The overall lead is real for this schedule, but a different mix of rosters could change the ranking.

The 50–50 split between MCTS and Greedy on Teams 1 and 11 also hides a strong pattern. MCTS won all 50 games controlling Team 1 and lost all 50 controlling Team 11. Team 1 always occupied the first side, so this design cannot fully separate roster effects from side effects. Swapping algorithms prevented either algorithm from receiving all of that advantage.

### What the agents actually did

| Agent   | Voluntary switches | Executed moves | Dedicated buffs or debuffs | Priority attacks |
| ------- | -----------------: | -------------: | -------------------------: | ---------------: |
| MCTS    |                967 |          9,769 |              1,577 (16.1%) |            1,815 |
| Greedy  |                  0 |          9,756 |                     0 (0%) |            2,376 |
| Minimax |              1,725 |          7,502 |                 184 (2.5%) |              728 |
| Random  |              2,947 |          7,442 |              1,748 (23.5%) |            1,097 |

The setup counts include Bulk Up, Calm Mind, Growl, Leer, Metal Sound, Screech and Swords Dance. They exclude secondary effects from damaging attacks. Forced replacements are excluded from switches.

Greedy never voluntarily switched, yet it came within 2.9 percentage points of MCTS overall. MCTS used setup moves much more often than Minimax. Random used them most frequently and lost most often. These observations suggest that the situation in which an action is chosen matters more than its frequency alone. The study did not isolate the causal effect of setup moves.

### Why Greedy swept the Minimax mirror matchup

In all 100 Team 1 mirror games, Minimax followed the same opening. It switched to Starmie, then selected Ice Beam, Thunderbolt, Ice Beam and Surf. In [seed 47000, battle 1](experiments/study/pairs/greedy-minimax_1-1_47000/battles.jsonl), Starmie entered with 120 HP and took 17 from Mach Punch. On turn 2 it could have knocked out Infernape with Surf before Fire Punch landed. Instead, Ice Beam dealt 29. Three Fire Punch hits reduced Starmie from 103 HP to 10 before it finally used Surf on turn 5.

Greedy's own Starmie then knocked out all three opponents in three turns. A reconstruction of turn 2 showed why the search preferred Ice Beam. Minimax valued protection against a possible Mach Punch or switch, while Greedy predictably chose Fire Punch. Replaying the two pilot assignments with Surf forced on turn 2 changed the result from two Greedy wins to one win each. That experiment identifies a consequential decision, but does not show that one change would fix every matchup. This evidence reminds me how Pokemon games can easily be beaten by only selecting strong attacks for all of your Pokemon, as dealing immediate damage is often the best course of action.

## Lessons and next steps

For this simulator, I would choose MCTS to maximize wins on the tested schedule and Greedy for a fast baseline. Greedy was especially useful for exposing a weakness in the opponent model. A deeper search can still make a poor decision when it gives too much weight to replies the opponent rarely chooses. It reminds me of how a button spamming player of Tekken can often beat a skilled player. It can be hard to plan for optimal choices when your opponent doesn't know what is optimal.

If I started over, I would reserve unseen rosters for final evaluation and independently randomize the side occupied by each roster. I would also compare search agents under equal time limits, test several Minimax depths and compare worst-case responses with an opponent model learned from prior moves. The first comparison I would rerun is MCTS against Greedy without Team 1 as the anchor. That would test whether the small overall lead persists. It would also be interesting to see how a learning model would adapt to the actions of the models it played against.

## Project time and resources

I estimate that I spent **21–23 hours** on the project. I spread setup and battle mechanics across several days, and I tested each part as I implemented it. The three hours of testing appear once as a separate total. The estimate excludes unattended simulation time, which was around 5 additional hours.

| Work area                                      | Evidence                                                                                                                     | Personal hours |
| ---------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- | -------------- |
| Project planning                               | [Simulator design and implementation plan](BATTLE_DESIGN.md)                                                                 | 1              |
| Algorithm research                             | Decision rules, adversarial search and Monte Carlo Tree Search                                                               | 2              |
| Setup and battle mechanics across several days | [Data generation](scripts/), [models](src/pokemon_battle/models/), [damage, turns and switching](src/pokemon_battle/battle/) | 6              |
| Random agent                                   | [Uniform action selection](src/pokemon_battle/agents/random_agent.py)                                                        | 0.5            |
| Greedy agent                                   | [Damage scoring and replacement choices](src/pokemon_battle/agents/greedy_agent.py)                                          | 0.5            |
| Minimax agent                                  | [Depth-limited search and evaluation](src/pokemon_battle/agents/minimax_agent.py)                                            | 2–3            |
| MCTS agent                                     | [Simultaneous search and rollouts](src/pokemon_battle/agents/mcts_agent.py)                                                  | 4-5            |
| Experiment runner                              | [Paired battles, logging and performance summaries](src/pokemon_battle/experiments.py)                                       | 1              |
| Testing throughout implementation              | [Model, battle, agent and experiment tests](tests/)                                                                          | 3              |
| Writing                                        | Project report                                                                                                               | 1              |
| **Estimated total**                            |                                                                                                                              | **20–22**      |

The data generation scripts use [PokéAPI](https://pokeapi.co/). The [move model](src/pokemon_battle/models/move.py) references [Bulbapedia's Generation IV priority table](https://bulbapedia.bulbagarden.net/wiki/Priority#Generation_IV). Codex assisted with implementation, testing, and log analysis.

To reproduce the work from the project root, use Python 3.10 or later. Run `python play.py` for interactive battles, `python -m pytest -q` with pytest installed for verification, and `python study.py --output experiments/replication` for a fresh study. The [generated tables](experiments/study/report.md), [aggregate results](experiments/study/analysis.json) and [raw logs](experiments/study/pairs/) accompany this report.
