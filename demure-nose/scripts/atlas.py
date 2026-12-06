"""Load the notes atlas and normalise free-text note names."""
import difflib
import re
import json
from pathlib import Path

REF = Path(__file__).resolve().parents[1] / "references"
# Origin/grade words that don't change which note it is ("Madagascar vanilla" -> vanilla).
_PREFIXES = ("madagascar", "bulgarian", "turkish", "italian", "sicilian", "calabrian", "indian",
             "haitian", "egyptian", "french", "moroccan", "tahitian", "sri lankan", "laotian",
             "cambodian", "absolute", "essence", "natural", "wild", "fresh", "sweet")


def load_atlas(path: Path | None = None) -> dict[str, dict]:
    entries = json.loads((path or REF / "notes-atlas.json").read_text(encoding="utf-8"))
    return {e["name"]: e for e in entries}


def load_wheel(path: Path | None = None) -> list[str]:
    return json.loads((path or REF / "families.json").read_text(encoding="utf-8"))["wheel"]


def _lookup(atlas: dict) -> dict[str, str]:
    table = {}
    for name, e in atlas.items():
        table[name] = name
        for a in e["aliases"]:
            table.setdefault(a.lower(), name)
    return table


def normalize_note(raw: str, atlas: dict) -> str | None:
    table = _lookup(atlas)
    if raw and "(" in raw:  # "Agarwood (Oud)": try inside, then outside
        inner = raw[raw.find("(") + 1:raw.find(")") if ")" in raw else None]
        outer = raw[:raw.find("(")]
        for part in (outer, inner):
            hit = _match(part, table)
            if hit:
                return hit
    return _match(raw, table)


def _match(raw: str, table: dict[str, str]) -> str | None:
    key = " ".join(raw.lower().replace("-", " ").split()) if raw else ""
    key_hy = " ".join(raw.lower().split()) if raw else ""
    for k in (key_hy, key, key.rstrip("s")):
        if k in table:
            return table[k]
    words = key.split()
    while len(words) > 1 and words[0] in _PREFIXES:
        words = words[1:]
        k = " ".join(words)
        if k in table:
            return table[k]
    words = re.sub(r"[^a-z ]", "", key).split()
    for size in range(len(words) - 1, 0, -1):  # longest sub-phrase first, rightmost first
        for start in range(len(words) - size, -1, -1):
            k = " ".join(words[start:start + size])
            if k in table:
                return table[k]
    match = difflib.get_close_matches(key, list(table), n=1, cutoff=0.85)
    return table[match[0]] if match else None
