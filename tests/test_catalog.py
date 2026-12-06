import json
from pathlib import Path

import pytest
from atlas import load_atlas
from catalog import load_catalog

SAMPLE = Path(__file__).resolve().parents[1] / "demure-nose" / "examples" / "sample-catalog.json"


def _write(tmp_path, data):
    p = tmp_path / "c.json"
    p.write_text(json.dumps(data))
    return p


def test_sample_catalog_loads():
    perfumes, report = load_catalog(SAMPLE, load_atlas())
    assert len(perfumes) == 12
    assert report == {}


def test_unknown_note_reported(tmp_path):
    p = _write(tmp_path, [{"id": "P1", "name": "X", "top": ["Bergamot", "xyzzy"], "heart": [], "base": ["musk"]}])
    perfumes, report = load_catalog(p, load_atlas())
    assert report == {"P1": ["xyzzy"]}
    assert perfumes[0]["top"] == ["bergamot"]


def test_missing_tier_ok(tmp_path):
    p = _write(tmp_path, [{"id": "P1", "name": "X", "heart": ["rose"], "base": ["musk"]}])
    perfumes, _ = load_catalog(p, load_atlas())
    assert perfumes[0]["top"] == []


def test_duplicate_id_raises(tmp_path):
    p = _write(tmp_path, [{"id": "P1", "name": "X", "base": ["musk"]}, {"id": "P1", "name": "Y", "base": ["oud"]}])
    with pytest.raises(ValueError):
        load_catalog(p, load_atlas())


def test_bad_entries_do_not_crash(tmp_path):
    p = _write(tmp_path, [{"id": "P1", "name": "X", "top": "bergamot, lemon", "heart": [None, "rose"], "base": ["musk"]}])
    perfumes, report = load_catalog(p, load_atlas())
    assert perfumes[0]["top"] == ["bergamot", "lemon"]
    assert perfumes[0]["heart"] == ["rose"]
    assert report == {}
