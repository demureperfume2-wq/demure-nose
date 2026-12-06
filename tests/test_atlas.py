from atlas import load_atlas, load_wheel, normalize_note


def test_atlas_entries_valid():
    atlas, wheel = load_atlas(), load_wheel()
    assert len(atlas) >= 150
    for n in atlas.values():
        assert n["tier"] in {"top", "heart", "base"}
        assert 1 <= n["volatility"] <= 100
        assert n["family"] in wheel
        for ref in n["pairs_with"] + n["clashes_with"]:
            assert ref in atlas, f"{n['name']} references unknown note {ref}"


def test_normalize_variants():
    a = load_atlas()
    assert normalize_note("Bergamot ", a) == "bergamot"
    assert normalize_note("bergamote", a) == "bergamot"
    assert normalize_note("Madagascar Vanilla", a) == "vanilla"
    assert normalize_note("xyzzy", a) is None
