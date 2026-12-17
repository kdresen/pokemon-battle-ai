# CS470 experimental analysis plan

**Research question.** How often does each decision algorithm win against each alternative, how much thinking time does it require, and how do those results change when the team composition changes?

## Run and reproduce

From the project root in PowerShell, use the project interpreter.

```powershell
.\.venv\Scripts\python.exe study.py --pilot
.\.venv\Scripts\python.exe study.py
```

The pilot is a separate 12-game mirror check. The second command schedules the full 3,000 games. Allow several hours for serial execution, depending on hardware and the number of long games. Ctrl+C stops a run. Repeat the same command to resume. The runner validates and saves each two-battle block before moving on. An interrupted block in `pending/` is excluded and rerun. Use `--output experiments/replication` to start an independent run. Keep the source and data unchanged between checkpoints. A fingerprint protects against mixing versions.

The full output lives in `experiments/study/`. Read `report.md` for the tables and `analysis.json` for exact metrics and move counts. The manifest identifies every scheduled block. Under `pairs/`, each folder contains its two complete battle logs and a timing summary. Battle IDs are local to a folder. Use the folder name and battle ID together when citing a turn.

## Design fixed before the full run

Compare Random, Greedy, depth-3 Minimax and Decoupled UCT with 500 simulations per decision and a 50-turn simulation horizon. Keep default move priority, stat changes, a 200-turn battle limit and fresh HP and PP. No status ailments. Random and Greedy use the active opponent and their own team. Search agents can inspect both rosters. These are comparisons of the implemented agents, including their information and computation budgets.

| Fixed teams | Seeds, inclusive | Purpose | Battles per agent pair |
|---|---|---|---:|
| 1 and 1 | 47000–47049 | Identical rosters | 100 |
| 1 and 5 | 47050–47099 | Change the opposing lead to Blaziken | 100 |
| 1 and 8 | 47100–47149 | Change all three opposing members | 100 |
| 1 and 9 | 47150–47199 | Change the opposing lead to Lucario | 100 |
| 1 and 11 | 47200–47249 | Change the opposing lead and water slot | 100 |

Each seed runs both assignments on fixed sides. Each of the six distinct agent pairs plays 250 swapped blocks, or 500 battles. Each algorithm appears in 1,500 battles. The two directions of a matchup reuse those games. The anchor team limits generalization. This design does not assume a particular type advantage.

## Analysis and interpretation

1. **Primary outcome.** For each row agent, divide wins by all games against the column opponent. Report wins, losses and draws together. The reverse win rate can differ from one minus the first when draws occur. Check 500 games per pair and 3,000 total wins plus drawn battles, counting each drawn battle once.
2. **Uncertainty.** Resample the 50 two-game seed blocks with replacement within each roster scenario. Pool the five resampled groups and repeat 2,000 times. The report shows approximate 95% percentile intervals. Swapping controls assignment bias but does not guarantee identical random events. Deterministic policies can repeat the same trajectory across seeds. Treat the intervals as descriptive for this fixed design.
3. **Roster sensitivity.** Compare each pair's mirror win rate with its four other win rates in percentage points. Identify reversals and the largest changes. Do not attribute a change solely to type when stats and moves also change.
4. **Cost.** Compare total agent-call milliseconds divided by decisions, including free replacements. Compare similar hardware and workloads. Summarize the extra time per decision for any gain over Greedy. The search budgets are fixed independently, so this study cannot establish equal-time superiority.
5. **Behavior.** Compare voluntary switches per game, priority uses per executed move and move frequencies. Separate free replacements and skipped attacks. Count deliberate setup moves by name because `stat_moves` also includes secondary effects. Compare damage per game with battle length and opponent HP. Use a specific battle and turn to illustrate a decision, then check its frequency in the full logs.

## Write-up outline

- State the goal, explain each policy and predict whether search improves on Greedy before examining the full results.
- Describe the paired design, implementation checks and limitations. Include the win-rate matrix, individual matchup records and decision costs. Distinguish pilot observations from the final study.
- Discuss one surprising result using a logged example. Explain what you learned, what failed, and one redesign such as equal-time search budgets or a wider range of teams.
- Link the [runner](../study.py), [analysis code](../src/pokemon_battle/study.py), [battle engine](../src/pokemon_battle/battle/battle.py), [agents](../src/pokemon_battle/agents/) and [tests](../tests/). Cite the external sources actually used and identify code assistance according to course requirements.
- Reconcile your [project hours workbook](../Pokemon-battle-ai-project-hours.xlsx) with dates, actual time, work performed and evidence. Keep unattended simulation runtime separate from your own work. Record actual hours and identify any remaining gap toward 20 hours.
