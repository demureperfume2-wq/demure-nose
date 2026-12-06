import pytest
from atlas import load_atlas, load_wheel
from score import dominant_family, score_pair


@pytest.fixture(scope="module")
def atlas():
    return load_atlas()


@pytest.fixture(scope="module")
def wheel():
    return load_wheel()


def P(top=(), heart=(), base=()):
    return {"id": "x", "name": "x", "top": list(top), "heart": list(heart), "base": list(base)}


def test_classic_pair_beats_clash(atlas, wheel):
    rose_patch = score_pair(P(heart=["rose"], base=["musk"]), P(base=["patchouli", "vetiver"]), atlas, wheel)
    herb_sweet = score_pair(P(top=["basil"], heart=["mint"]), P(heart=["caramel"], base=["vanilla"]), atlas, wheel)
    assert rose_patch["total"] > herb_sweet["total"]
    assert herb_sweet["clash"] > 0


def test_empty_tier_scored(atlas, wheel):
    r = score_pair(P(base=["oud"]), P(base=["amber"]), atlas, wheel)
    assert abs(r["balance"] - 1 / 3) < 0.01


def test_heat_mode_rewards_base(atlas, wheel):
    a, b = P(heart=["rose"], base=["musk", "amber"]), P(base=["oud"])
    assert score_pair(a, b, atlas, wheel, heat=True)["balance"] > score_pair(a, b, atlas, wheel)["balance"]


def test_dominant_family_weights_base(atlas):
    assert dominant_family(P(top=["lemon", "bergamot"], base=["oud"]), atlas) == "woody amber"


def test_total_in_range_and_reasons(atlas, wheel):
    r = score_pair(P(heart=["rose"]), P(heart=["rose"], base=["oud"]), atlas, wheel, learned=0.5)
    assert 0 <= r["total"] <= 1
    assert any("rose" in line for line in r["reasons"])


def test_pairings_reason_capped(atlas, wheel):
    big_a = P(top=["bergamot", "lemon", "pink pepper"], heart=["rose", "jasmine", "iris"], base=["musk", "vanilla", "amber"])
    big_b = P(top=["mandarin", "cardamom"], heart=["orange blossom", "tuberose"], base=["sandalwood", "patchouli", "oud"])
    line = next(r for r in score_pair(big_a, big_b, atlas, wheel)["reasons"] if r.startswith("Classic pairings"))
    assert line.count("+") <= 6 and "more" in line
