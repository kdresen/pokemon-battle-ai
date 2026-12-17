import json

import pytest

from pokemon_battle.experiments import run_series
from pokemon_battle.main import main


def test_replayable_pairs_and_metrics(tmp_path):
    args = (["greedy", "random"], [1, 2], 2, 42)
    first, report = run_series(*args, output=tmp_path)
    second, _ = run_series(*args, output=tmp_path)
    assert first != second
    assert (first / "battles.jsonl").read_bytes() == (second / "battles.jsonl").read_bytes()
    rows = [json.loads(line) for line in (first / "battles.jsonl").read_text().splitlines()]
    assert json.loads((first / "summary.json").read_text()) == report
    assert [r["seed"] for r in rows] == [42, 42, 43, 43]
    assert [r["agent_ids"] for r in rows] == [args[0], args[0][::-1]] * 2
    assert all(r["team_ids"] == [1, 2] for r in rows)
    assert sum(s["wins"] for s in report["agents"].values()) + report["draws"] == 4
    for name, stats in report["agents"].items():
        actions = [a for r in rows for a in r["records"] if r["agent_ids"][a["side"]] == name]
        assert stats["wins"] == sum(r["winner_agent"] == name for r in rows)
        assert stats["decisions"] == len(actions)
        assert stats["damage"] == sum(a["damage_dealt"] for a in actions)
        assert sum(stats["moves"].values()) == sum(a["outcome"] == "executed" for a in actions)
        assert stats["mean_decision_ms"] >= 0


def test_round_robin_draws_and_search_reproducibility(tmp_path):
    names = ["greedy", "mcts", "random"]
    first, report = run_series(names, [1, 8], output=tmp_path, turn_limit=1)
    second, _ = run_series(names, [1, 8], output=tmp_path, turn_limit=1)
    assert (first / "battles.jsonl").read_bytes() == (second / "battles.jsonl").read_bytes()
    assert report["draws"] == report["battles"] == 6
    assert len(report["matchups"]) == 3
    for stats in report["agents"].values():
        assert stats["draws"] == stats["battles"] == 4
        assert stats["win_rate"] == 0


def test_repl_series_is_separate_from_single_games(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    commands = iter(["experiment 0", "experiment 1 5", "score", "history", "quit"])
    monkeypatch.setattr("builtins.input", lambda _: next(commands))
    main()
    output = capsys.readouterr().out
    assert "positive integers" in output
    assert "[2/2]" in output and "ms/decision" in output
    assert "No battle played yet" in output
    assert "Wins: random 0, greedy 0" in output


def test_rejects_duplicate_agents(tmp_path):
    with pytest.raises(ValueError, match="distinct"):
        run_series(["random", "random"], [1, 2], output=tmp_path)
