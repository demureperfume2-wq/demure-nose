from pathlib import Path

import pytest
from atlas import load_atlas, load_wheel
from blend import rank_blends
from catalog import load_catalog
from testlog import append_result, learned_bonus

SAMPLE = Path(__file__).resolve().parents[1] / "demure-nose" / "examples" / "sample-catalog.json"


def rec(ids, verdict):
    return {"date": "2026-12-08", "ids": ids, "ratio": [7, 3], "hours": 6, "temp_c": 33,
            "verdict": verdict, "note": ""}


def test_append_and_read(tmp_path):
    log = tmp_path / "log.jsonl"
    append_result(log, rec(["A", "B"], "liked"))
    append_result(log, rec(["B", "A"], "liked"))
    assert learned_bonus(log) == {frozenset({"A", "B"}): 0.2}


def test_bad_verdict_raises(tmp_path):
    with pytest.raises(ValueError):
        append_result(tmp_path / "log.jsonl", rec(["A", "B"], "great"))


def test_rejected_clamped(tmp_path):
    log = tmp_path / "log.jsonl"
    for _ in range(3):
        append_result(log, rec(["A", "B"], "rejected"))
    assert learned_bonus(log)[frozenset({"A", "B"})] == -0.3


def test_rejected_pair_drops_in_ranking(tmp_path):
    atlas, wheel = load_atlas(), load_wheel()
    perfumes, _ = load_catalog(SAMPLE, atlas)
    first = rank_blends(perfumes, atlas, wheel)[0]["ids"]
    log = tmp_path / "log.jsonl"
    append_result(log, rec(first, "rejected"))
    again = rank_blends(perfumes, atlas, wheel, learned=learned_bonus(log))
    assert set(again[0]["ids"]) != set(first)
