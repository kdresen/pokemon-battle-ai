from collections import Counter
import json

import pytest

from pokemon_battle import study


def test_full_design_is_balanced():
    jobs = list(study.schedule())
    assert len(set(jobs)) == len(jobs) == 1500
    assert len(study.PAIRS) == 6
    assert set(Counter(pair for pair, _, _ in jobs).values()) == {250}
    assert set(Counter((pair, teams) for pair, teams, _ in jobs).values()) == {50}
    assert set(Counter(a for pair, _, _ in jobs for a in pair).values()) == {750}
    assert len(set(seed for _, _, seed in jobs)) == 250


def test_bootstrap_resamples_pairs():
    assert study.paired_interval({"a": [1, 1], "b": [0, 0]}) == (0.25, 0.25)
    assert study.paired_interval({"a": [1]}) is None


def test_resume_and_reporting(tmp_path, monkeypatch):
    real = study.run_series
    calls = []

    def short_series(*args, **kwargs):
        calls.append(args)
        return real(*args, **kwargs, turn_limit=1)

    monkeypatch.setattr(study, "run_series", short_series)
    study.run(tmp_path, pilot=True)
    study.run(tmp_path, pilot=True)
    assert len(calls) == 6
    data = json.loads((tmp_path / "analysis.json").read_text())
    assert data["battles"] == 12
    assert len(data["matchups"]) == 12
    assert all(v["games"] == 6 for v in data["agents"].values())
    assert all(v["draws"] == 2 for v in data["matchups"].values())
    with pytest.raises(ValueError, match="changed"):
        study.run(tmp_path, pilot=False)
