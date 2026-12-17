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

| Fixed teams | Seeds, inclusive | Purpose                                 | Battles per agent pair |
| ----------- | ---------------- | --------------------------------------- | ---------------------: |
| 1 and 1     | 47000–47049      | Identical rosters                       |                    100 |
| 1 and 5     | 47050–47099      | Change the opposing lead to Blaziken    |                    100 |
| 1 and 8     | 47100–47149      | Change all three opposing members       |                    100 |
| 1 and 9     | 47150–47199      | Change the opposing lead to Lucario     |                    100 |
| 1 and 11    | 47200–47249      | Change the opposing lead and water slot |                    100 |

Each seed runs both assignments on fixed sides. Each of the six distinct agent pairs plays 250 swapped blocks, or 500 battles. Each algorithm appears in 1,500 battles. The two directions of a matchup reuse those games. The anchor team limits generalization. This design does not assume a particular type advantage.
