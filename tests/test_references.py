import re
from pathlib import Path

from atlas import load_atlas

REF = Path(__file__).resolve().parents[1] / "demure-nose" / "references"
FILES = ["accords.md", "layering.md", "heat-mode.md", "safety.md", "sources.md"]


def test_reference_files_exist():
    for f in FILES:
        assert (REF / f).read_text(encoding="utf-8").strip()


def test_backticked_notes_exist_in_atlas():
    atlas = load_atlas()
    missing = set()
    for f in FILES:
        for note in re.findall(r"`([a-z][a-z \-]+)`", (REF / f).read_text(encoding="utf-8")):
            if note not in atlas:
                missing.add(note)
    assert not missing, missing
