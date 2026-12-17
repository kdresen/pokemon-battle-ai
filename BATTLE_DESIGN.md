# 3v3 battle simulator

Two agents each control one premade list of three Pokémon. One Pokémon per side is active. The agents choose attacks and switches. The engine owns the rules, and the experiment runner counts results across battles.

## Current implementation

| Area | What works | What remains |
| --- | --- | --- |
| Models and data | Gen 4 data, learnset checks, HP, move slots and PP initialization | Spend PP and apply damage during play. |
| Teams | `create_premade_team(id)` builds fresh lists of three Pokémon for all 12 rosters. | Use the builder for each side of every battle. |
| Damage | `battle/damage.py` calculates deterministic physical and special damage with type effectiveness and same-type bonuses. | Test the calculation independently and reuse it for agent predictions. |
| Execution | `main.py` constructs example Pokémon. | The battle loop and agent modules are placeholders. No match history or win totals exist yet. |

Each lead has a regular attack, a priority attack, a self buff and an opposing debuff. Reserves have specialized movesets. All 12 rosters use the shared species movesets in `teams/team_creation.py`.

## Proposed UML class diagram

```mermaid
classDiagram
    class ExperimentRunner {
        +run_series(team_ids, agents, seeds)
        +wins_by_agent
        +draws
    }
    class TeamCreation {
        <<module>>
        +create_premade_team(id) List~Pokemon~
    }
    class Battle {
        +run() BattleResult
        +legal_actions(side)
        +resolve_turn(state, agents, rng)
        +replace_fainted()
    }
    class BattleState {
        +teams
        +active
        +int turn
        +current(side)
        +legal_actions(side)
        +switch(side, index)
        +eliminated(side)
    }
    class Pokemon {
        +name
        +speed
        +get_current_hp()
    }
    class Health {
        +current_hp
        +take_damage(amount)
    }
    class MoveSlot {
        +current_pp
    }
    class Move {
        +name
        +type
        +power
        +category
        +max_pp
        +priority
    }
    class Damage {
        +calculate_total_damage()
    }
    class Agent {
        <<interface>>
        +choose_action(snapshot, side, legal_actions) Action
    }
    class Action {
        +kind
        +slot_index
    }
    class BattleResult {
        +battle_id
        +seed
        +team_ids
        +agent_ids
        +winner_side
        +end_reason
    }
    class ActionRecord {
        +turn
        +side
        +actor
        +agent
        +action
        +move
        +target
        +outcome
        +damage_dealt
        +hp_before
        +remaining_hp
        +pp_before
        +remaining_pp
    }
    ExperimentRunner ..> TeamCreation : builds fresh teams
    TeamCreation ..> Pokemon
    ExperimentRunner ..> Battle : starts
    ExperimentRunner --> "0..*" BattleResult : aggregates
    Battle *-- BattleState
    BattleState *-- "3" Pokemon : team_a
    BattleState *-- "3" Pokemon : team_b
    Pokemon *-- Health
    Pokemon *-- "0..4" MoveSlot
    MoveSlot --> Move
    Battle --> "2" Agent : asks
    Agent <|.. RandomAgent
    Agent <|.. GreedyAgent
    Agent ..> Action : chooses
    Battle ..> Action : validates
    Battle ..> Damage
    GreedyAgent ..> Damage
    Battle ..> BattleResult : returns
    BattleResult *-- "0..*" ActionRecord
    ActionRecord --> Action
```

`BattleState.teams` holds two ordinary Python `list[Pokemon]` values. A switch changes only the corresponding index in `active`. An attack index identifies a move slot, and a switch index identifies a teammate. The agent receives copies of its roster and the opposing active Pokémon so it cannot change live HP or PP.

## Move priority

Switches resolve first, followed by moves in descending Generation IV priority (default 0). Higher effective Speed acts first within a bracket. The battle RNG breaks remaining ties. Priority affects ordering only. Special requirements such as Fake Out's opening-turn restriction are outside the current rules.

## Depth-3 Minimax

Select `agent 1 minimax` or `agent 2 minimax` in the REPL. The Python constructor accepts a positive depth, defaulting to three complete turns. Minimax gets a private copy of both rosters, including reserve moves and PP. Random and Greedy only need their own roster and the opposing active Pokémon.

For each legal choice, simulate every relevant opposing reply with the battle engine. Keep the lowest resulting score for that choice, then take the choice with the highest minimum. Alpha-beta pruning skips branches that cannot improve the decision. A free replacement costs no depth. Minimax averages both orders only when attacks tie on priority and effective Speed. The search assumes a worst-case reply without seeing the actual opposing decision.

Each surviving member contributes 100 points plus its remaining HP percentage. Subtract the opposing total from the agent's total. A win scores +10,000 and a loss −10,000. A full team scores 600 before subtraction. Dropping one opponent from full to half HP improves the score by 50. Knocking it out from half HP adds another 150. Speed and typing matter through simulated outcomes. Tied action scores favor higher predicted damage, then legal-action order.

Search samples probabilistic stat changes with a private seeded generator. It does not forecast the battle turn cap.

## Simultaneous-move Monte Carlo Tree Search

Use `agent 1 mcts` or `agent 2 mcts`. The Python defaults are `MCTSAgent(simulations=500, exploration=sqrt(2), rollout_limit=50, seed=0)`. Each agent has a private random stream. Choose different seeds for independent replicates. Search starts from a copy of both rosters and does not receive the opponent's live choice.

Decoupled UCT maintains one action table per player at each node. Both players independently try unvisited actions first, then maximize their own mean reward plus `exploration * sqrt(log(node visits) / action visits)`. Joint actions and their resulting positions identify child nodes so different outcomes of a speed tie or stat change can branch separately.

Each simulation expands at most one new child, then samples uniformly from legal actions. Free replacements use no turn. The 50-turn budget includes tree traversal and respects the battle's remaining turn limit. A win earns 1, a loss 0 and an unresolved cutoff or draw 0.5. The agent chooses the most visited root action. Inspect `agent.last_stats` for each action's visits, cumulative reward and mean. A single forced choice skips search.

## Optional stat changes

Stat changes are enabled by default. For damage-only experiments, pass `enable_stat_changes=False` to `run_battle` or `BattleState`. Supported moves are listed in `battle/stat_effects.py`. Unsupported status moves remain unavailable. No status ailments or accuracy rolls are modeled.

Attack, Defense, Special Attack, Special Defense and Speed use stages from −6 to +6. Switching out resets stages. Damage uses the current stages at execution, while effective Speed breaks ties within a priority bracket. Each action records applied stage changes in `stat_changes`.

## Implementation checklist

Each step ends with a check that can run before starting the next one.

- [x] **1. Build premade teams** in `teams/team_creation.py`. All 12 rosters have three members with four legal moves each. Mirror teams have independent HP and PP.
- [x] **2. Verify damage** in `tests/test_damage.py`. Use stored level-50 HP directly. Round damage down once after applying the 1.5× same-type bonus and both defensive type multipliers. Tests cover physical and special stats, resistances, immunity, rounding and prediction without HP or PP changes.
- [x] **3. Define state and legal actions** in `battle/battle.py`. Both sides start at slot zero. Only living reserves can switch in. A living active passes only when it has no PP or reserves. During forced replacement the other side waits. Elimination ends decisions for both sides.
- [x] **4. Resolve one turn** in `battle/battle.py`. `resolve_turn(state, agents, rng)` collects both choices, runs switches before attacks, breaks speed ties with the supplied random generator and returns the turn history. Scripted tests cover redirected attacks, PP use, immunity, forced passes and knockouts. The battle loop handles replacements after the turn.
- [x] **5. Finish a battle** in `battle/battle.py`. Elimination wins even on the final turn. Otherwise the battle draws at the turn limit (default 200). Only request a free replacement if another turn remains. Tests cover three knockouts from either side, skipped attacks, repeated switches and forced passes with exhausted PP.
- [x] **6. Record decisions and outcomes.** `BattleResult.records` holds one immutable record per decision in execution order. `action.damage` is the estimate before switches. `damage_dealt` is actual HP lost. HP fields refer to the target or incoming member, and PP fields refer to the chosen move. Sides and slots are zero-based. Use `history` for text or `history json` for the last matchup and result.
- [x] **7. Implement two agents** in `agents/`. Both implement the `Agent` protocol and receive the same kind of snapshot. Random samples uniformly across legal actions. Greedy scores attacks by the smaller of predicted damage and remaining opponent HP. If no attack can deal damage, it selects the reserve with the greatest projected HP loss from one usable move. Equal scores favor the lowest slot. With no switch available it takes the best remaining legal action. Tests in `tests/test_agents.py` compare both agents on the same opening position.
- [x] **8. Compare agents** using `experiments.run_series`. Every seed runs both agent assignments on fresh copies of the selected teams. Tests verify replayable logs, win attribution, action totals and draws.

## Running experiments

Start `python play.py`. Select teams with `team 1 1` and `team 2 2`. For a two-agent comparison, select `agent 1 minimax` and `agent 2 mcts`, then enter `experiment 5 42`. This plays ten battles across seeds 42–46. Use `tournament 1 42` for all six pairs and 12 battles. The optional starting seed defaults to zero. Experiment results are separate from the interactive score and history.

Each run creates a timestamped folder under `experiments/results/`. Each line of `battles.jsonl` contains a battle, including zero-based sides, team and agent assignments, seed, winner and ordered decisions. The same inputs and code reproduce the logs. `summary.json` includes aggregate and head-to-head statistics. Win rate includes draws in the denominator. Move frequencies count executed moves. Stat moves count executions with recorded stage effects, including secondary effects. Timing covers agent calls including forced replacements, excluding engine snapshot construction. Timing varies between runs.

**First end-to-end check:** Run teams 1 and 2 with one seed and swapped assignments. Inspect both logs for the opening choices, the first knockout and the final result. Report which agent controlled each team so a team victory can be traced to the correct algorithm.
