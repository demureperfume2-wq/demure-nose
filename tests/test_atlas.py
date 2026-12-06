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


def test_normalize_compound_names():
    a = load_atlas()
    assert normalize_note("Agarwood (Oud)", a) == "oud"
    assert normalize_note("Ambrette (Musk Mallow)", a) == "ambrette"
    assert normalize_note("Sour Cherry", a) == "cherry"
    assert normalize_note("Indonesian Patchouli Leaf", a) == "patchouli"
    assert normalize_note("African Orange Flower", a) == "orange blossom"
    assert normalize_note("Vanilla Pod", a) == "vanilla"


def test_generic_and_catalogue_terms_known():
    a = load_atlas()
    for raw in ["Woody Notes", "Amberwood", "Coumarin", "Licorice", "Spices", "Whipped Cream",
                "Akigalawood", "Citruses", "Cyclamen", "Floral Notes", "Davana", "Hedione"]:
        assert normalize_note(raw, a) is not None, raw


def test_qualifier_words_do_not_win():
    a = load_atlas()
    assert normalize_note("Mint Leaves", a) == "mint"
    assert normalize_note("Coconut Milk", a) == "coconut"
    assert normalize_note("Jasmine Tea", a) == "jasmine"
    assert normalize_note("Cherry Blossom", a) == "cherry blossom"
    assert normalize_note("Lime Blossom", a) == "linden blossom"
    assert normalize_note("pea", a) is None
