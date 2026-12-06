import pytest
from atlas import load_atlas, load_wheel
from blend import rank_blends, render_markdown
from score import score_blend, score_contrast, score_pair


@pytest.fixture(scope="module")
def ctx():
    return load_atlas(), load_wheel()


def P(pid, top=(), heart=(), base=()):
    return {"id": pid, "name": pid, "top": list(top), "heart": list(heart), "base": list(base)}


FRESH = P("Fresh", top=["bergamot", "lemon"], heart=["neroli"])
DEEP = P("Deep", heart=["rose"], base=["amber", "patchouli", "vetiver"])
FRESH2 = P("Fresh2", top=["lemon", "mandarin"], heart=["basil"])


def test_contrast_prefers_lift_and_anchor(ctx):
    atlas, wheel = ctx
    lift = score_contrast(FRESH, DEEP, atlas, wheel)
    twin = score_contrast(FRESH, FRESH2, atlas, wheel)
    assert lift["total"] > twin["total"]
    assert lift["style"] == "contrast"
    assert "Roles: Fresh lifts, Deep anchors" in lift["reasons"]


def test_contrast_penalises_near_copies(ctx):
    atlas, wheel = ctx
    copy = P("Copy", top=["bergamot", "lemon"], heart=["neroli", "jasmine"])
    assert score_contrast(FRESH, copy, atlas, wheel)["total"] < score_pair(FRESH, copy, atlas, wheel)["total"]


def test_blend_reports_the_stronger_style(ctx):
    atlas, wheel = ctx
    s = score_blend(FRESH, DEEP, atlas, wheel)
    assert s["style"] in ("contrast", "amplify")
    assert s["total"] == max(score_contrast(FRESH, DEEP, atlas, wheel)["total"],
                             score_pair(FRESH, DEEP, atlas, wheel)["total"])


def test_mix_shortlist_shows_both_styles(ctx):
    atlas, wheel = ctx
    cat = [FRESH, DEEP, FRESH2, P("Deep2", base=["amber", "vanilla", "sandalwood"]),
           P("Rosy", heart=["rose", "jasmine"], base=["musk"]),
           P("Green", top=["mint"], heart=["basil", "geranium"])]
    res = rank_blends(cat, atlas, wheel, top=6, style="mix")
    assert {r["score"]["style"] for r in res} == {"contrast", "amplify"}
    assert "- Style: " in render_markdown(res, {})


def test_default_style_is_the_old_ranking(ctx):
    atlas, wheel = ctx
    cat = [FRESH, DEEP, FRESH2]
    assert [r["ids"] for r in rank_blends(cat, atlas, wheel)] == \
        [r["ids"] for r in rank_blends(cat, atlas, wheel, style="amplify")]


def test_mix_contrast_picks_need_a_known_pairing(ctx):
    atlas, wheel = ctx
    cat = [P("Citrus", top=["lemon"]), P("Wood", base=["sandalwood"]), P("Fig", heart=["fig"])]
    res = rank_blends(cat, atlas, wheel, style="mix")
    assert res
    for r in res:
        assert r["score"]["style"] == "amplify" or r["score"]["link"] > 0
