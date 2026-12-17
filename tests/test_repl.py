import json
from random import Random

from pokemon_battle.agents.greedy_agent import GreedyAgent
from pokemon_battle.battle.battle import run_battle
from pokemon_battle.main import main
from pokemon_battle.teams.team_creation import create_premade_team


def test_session(monkeypatch, capsys):
    commands = iter([
        "history", "teams", "agents", "team 1 99", "agent 3 greedy",
        "agent 1 random", "agent 2 greedy", "team 1 8", "team 2 11",
        "battle", "team 2 1", "history", "battle", "score", "quit",
    ])
    monkeypatch.setattr("builtins.input", lambda prompt: next(commands))
    main()
    output = capsys.readouterr().out
    assert "No battle played" in output
    assert "Unknown team" in output and "Invalid command" in output
    assert output.count("P1 random (team 8) vs P2 greedy (team 11) |") == 2
    assert "P1 random (team 8) vs P2 greedy (team 1) |" in output
    assert "Turn 1 |" in output and "Wins:" in output


def test_greedy_mirror_finishes():
    teams = [create_premade_team(1) for _ in range(2)]
    result = run_battle(teams, [GreedyAgent(), GreedyAgent()], Random(7))
    assert result.winner in (0, 1)
    assert not any(p.get_current_hp() for p in teams[1 - result.winner])
    assert any("sent out" in line for line in result.history)
    assert any("fainted before" in line for line in result.history)


def test_history_json_preserves_original_matchup(monkeypatch, capsys):
    commands = iter(["battle", "team 1 8", "agent 2 greedy", "history json", "quit"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(commands))
    main()
    output = capsys.readouterr().out
    battle = json.loads(output[output.index("{"):])
    assert battle["team_ids"] == [1, 1]
    assert battle["agent_ids"] == ["greedy", "random"]
    assert battle["records"][0]["turn"] == 1
    assert battle["end_reason"] in ("turn_limit", "elimination")
