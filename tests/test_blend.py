import json
import random
import subprocess
import sys
import time
from pathlib import Path

import pytest
from atlas import load_atlas, load_wheel
from blend import FOOTER, rank_blends, ratio_ladder, render_markdown
from catalog import load_catalog

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "demure-nose" / "examples" / "sample-catalog.json"
CLI = ROOT / "demure-nose" / "scripts" / "blend.py"


@pytest.fixture(scope="module")
def ctx():
    atlas = load_atlas()
    perfumes, report = load_catalog(SAMPLE, atlas)
    return atlas, load_wheel(), perfumes, report


def test_no_self_pairs(ctx):
    atlas, wheel, perfumes, _ = ctx
    dup = perfumes + [dict(perfumes[0], id="S01b")]
    for b in rank_blends(dup, atlas, wheel, top=50):
        assert len(set(b["ids"])) == len(b["ids"])


def test_single_item_catalog(ctx, tmp_path):
    atlas, wheel, perfumes, _ = ctx
    assert rank_blends(perfumes[:1], atlas, wheel) == []
    one = tmp_path / "one.json"
    one.write_text(json.dumps([{"id": "A", "name": "A", "base": ["musk"]}]))
    out = subprocess.run([sys.executable, str(CLI), "--catalog", str(one)], capture_output=True, text=True)
    assert "Need at least 2 perfumes" in out.stdout + out.stderr


def test_anchor_not_found_lists_closest(ctx):
    atlas, wheel, perfumes, _ = ctx
    with pytest.raises(SystemExit) as e:
        rank_blends(perfumes, atlas, wheel, anchor="Velvet Rse")
    assert 'Anchor "Velvet Rse" not found. Closest:' in str(e.value)
    assert "Velvet Rose" in str(e.value)


def test_anchor_limits_pairs(ctx):
    atlas, wheel, perfumes, _ = ctx
    for b in rank_blends(perfumes, atlas, wheel, anchor="smoked oud"):
        assert "S03" in b["ids"]


def test_footer_exact(ctx):
    atlas, wheel, perfumes, report = ctx
    text = render_markdown(rank_blends(perfumes, atlas, wheel), report)
    assert text.rstrip().splitlines()[-1] == "Demure Nose · by Demure Fragrance, Accra" == FOOTER


def test_ladder_pair_shape(ctx):
    atlas, _, perfumes, _ = ctx
    ladder = ratio_ladder(["S01", "S03"], perfumes, atlas, heat=False)
    assert len(ladder) == 5 and all(sum(r) == 10 for r in ladder)


def test_ladder_trio_shape(ctx):
    atlas, _, perfumes, _ = ctx
    ladder = ratio_ladder(["S01", "S03", "S04"], perfumes, atlas, heat=False)
    assert [sorted(r, reverse=True) for r in ladder] == [[6, 3, 1], [5, 3, 2], [4, 4, 2]]
    assert all(r[1] == max(r) for r in ladder)  # S03 has the most base notes, so it leads


def test_400_trios_fast(ctx):
    atlas, wheel, _, _ = ctx
    rnd, names = random.Random(1), list(atlas)
    big = [{"id": f"R{i}", "name": f"R{i}", "top": rnd.sample(names, 2), "heart": rnd.sample(names, 2),
            "base": rnd.sample(names, 2)} for i in range(400)]
    t = time.time()
    res = rank_blends(big, atlas, wheel, size=3)
    assert len(res) == 5 and time.time() - t < 10
