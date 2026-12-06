import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmark"))
from atlas import load_atlas  # noqa: E402
from run import load, run  # noqa: E402

DATA = ROOT / "benchmark" / "published-pairs.json"


def test_file_is_consistent():
    raw = json.loads(DATA.read_text(encoding="utf-8"))
    ids = {f["id"] for f in raw["fragrances"]}
    assert len(ids) == len(raw["fragrances"])
    for p in raw["pairs"]:
        assert p["a"] in ids and p["b"] in ids and p["source"] in raw["sources"]
    perfumes, _ = load(DATA, load_atlas(), notes="all")
    assert all(any(p[t] for t in ("top", "heart", "base")) for p in perfumes.values())


def test_runner_reports_each_style():
    out = run(notes="all")
    assert out["pairs"] == len(json.loads(DATA.read_text(encoding="utf-8"))["pairs"])
    for style in ("amplify", "contrast", "best"):
        assert 0.0 <= out[style] <= 1.0
