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


def test_results_diverse(ctx):
    atlas, wheel, _, _ = ctx
    from collections import Counter
    extras = ["vanilla", "amber", "iris", "jasmine", "sandalwood", "oud", "incense"]
    cat = [{"id": "H", "name": "H", "top": ["bergamot"], "heart": ["rose"], "base": ["musk", "patchouli"]}]
    cat += [{"id": f"P{i}", "name": f"P{i}", "top": ["bergamot"], "heart": ["rose"], "base": [e, "musk"]}
            for i, e in enumerate(extras)]
    counts = Counter(i for b in rank_blends(cat, atlas, wheel, top=5) for i in b["ids"])
    assert max(counts.values()) <= 2


def test_tiebreak_prefers_more_links(ctx):
    atlas, wheel, _, _ = ctx
    a = {"id": "A", "name": "A", "top": ["bergamot"], "heart": ["rose"], "base": ["musk", "patchouli", "vanilla"]}
    thin = {"id": "T", "name": "T", "top": ["bergamot"], "heart": ["rose"], "base": ["musk"]}
    rich = dict(thin, id="R", name="R", top=["bergamot", "pink pepper"])
    res = rank_blends([a, thin, rich], atlas, wheel, anchor="A")
    assert res[0]["score"]["total"] == res[1]["score"]["total"]
    assert res[0]["ids"] == ["A", "R"]


def test_near_identical_not_paired(ctx):
    atlas, wheel, _, _ = ctx
    a = {"id": "A", "name": "Good Girl", "top": ["almond"], "heart": ["jasmine", "tuberose"], "base": ["tonka bean", "chocolate"]}
    a2 = dict(a, id="A2", name="Good Girl E")
    other = {"id": "O", "name": "O", "top": ["bergamot"], "heart": ["rose"], "base": ["vanilla", "musk"]}
    ids = [set(b["ids"]) for b in rank_blends([a, a2, other], atlas, wheel, top=5)]
    assert {"A", "A2"} not in ids


def test_same_name_variants_not_paired(ctx):
    atlas, wheel, _, _ = ctx
    a = {"id": "A", "name": "Good Girl", "top": ["almond"], "heart": ["jasmine"], "base": ["tonka bean"]}
    b = {"id": "B", "name": "Good Girl E", "top": ["bergamot"], "heart": ["rose"], "base": ["vanilla"]}
    c = {"id": "C", "name": "Other", "top": ["lemon"], "heart": ["iris"], "base": ["musk"]}
    assert {"A", "B"} not in [set(r["ids"]) for r in rank_blends([a, b, c], atlas, wheel)]


def test_variant_blends_not_repeated(ctx):
    atlas, wheel, _, _ = ctx
    gg = {"top": ["almond"], "heart": ["jasmine", "tuberose"], "base": ["tonka bean", "chocolate"]}
    cat = [dict(gg, id="G1", name="Good Girl"), dict(gg, id="G2", name="Good Girl E", top=["coffee"]),
           {"id": "X", "name": "Amber X", "top": ["almond"], "heart": ["jasmine"], "base": ["vanilla", "amber"]},
           {"id": "Y", "name": "Rose Y", "top": ["bergamot"], "heart": ["rose"], "base": ["musk"]}]
    stems = [frozenset(n.lower().removesuffix(" e") for n in r["names"]) for r in rank_blends(cat, atlas, wheel)]
    assert len(stems) == len(set(stems))


def test_numbered_oils_are_different_scents(ctx):
    atlas, wheel, _, _ = ctx
    a = {"id": "A", "name": "Oud 24", "top": ["saffron"], "heart": ["rose"], "base": ["oud"]}
    b = {"id": "B", "name": "Oud 75", "top": ["bergamot"], "heart": ["jasmine"], "base": ["amber", "vanilla"]}
    assert rank_blends([a, b], atlas, wheel)


def test_cli_all_pairs_skipped_message(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps([{"id": "A", "name": "Good Girl", "base": ["musk"]},
                             {"id": "B", "name": "Good Girl E", "base": ["musk"]}]))
    out = subprocess.run([sys.executable, str(CLI), "--catalog", str(p)], capture_output=True, text=True)
    assert "All pairs were skipped as versions of the same scent" in out.stdout


def test_cli_duplicate_id_one_line_error(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps([{"id": "A", "name": "X", "base": ["musk"]}, {"id": "A", "name": "Y", "base": ["oud"]}]))
    out = subprocess.run([sys.executable, str(CLI), "--catalog", str(p)], capture_output=True, text=True)
    assert "Traceback" not in out.stderr and "Duplicate perfume id: A" in out.stderr


def test_trio_reasons_merged(ctx):
    atlas, wheel, perfumes, _ = ctx
    for b in rank_blends(perfumes, atlas, wheel, size=3, top=3):
        labels = [r.split(":")[0] for r in b["score"]["reasons"]]
        assert len(labels) == len(set(labels)), labels


def test_anchor_results_skip_variants(ctx):
    atlas, wheel, _, _ = ctx
    hub = {"id": "H", "name": "Hub", "top": ["saffron"], "heart": ["rose"], "base": ["oud", "amber"]}
    g1 = {"id": "G1", "name": "Good Girl", "top": ["almond"], "heart": ["jasmine"], "base": ["tonka bean", "vanilla"]}
    g2 = dict(g1, id="G2", name="Good Girl E", top=["coffee"])
    names = [r["names"][1] for r in rank_blends([hub, g1, g2], atlas, wheel, anchor="Hub")]
    assert len(names) == 1
