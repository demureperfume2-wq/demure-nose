"""Do published layering pairs score higher than random pairs? 0.50 = chance, 1.00 = always.

For every published pair, the real partner is ranked against every other perfume in the file
that is not a published partner of the same perfume. Usage: python benchmark/run.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "demure-nose" / "scripts"))
from atlas import load_atlas, load_wheel, normalize_note  # noqa: E402
from score import score_contrast, score_pair  # noqa: E402

DATA = Path(__file__).with_name("published-pairs.json")


def load(path: Path, atlas: dict, notes: str = "key") -> tuple[dict[str, dict], list[tuple[str, str]]]:
    """notes="key": only notes the house states. notes="all": plus the unverified extra notes."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    perfumes = {}
    for f in raw["fragrances"]:
        p = {"id": f["id"], "name": f["name"], "top": [], "heart": [], "base": []}
        for n in f["key"] + (f.get("extra", []) if notes == "all" else []):
            canon = normalize_note(n, atlas)
            if canon and canon not in p[atlas[canon]["tier"]]:  # a flat note list takes each note's usual tier
                p[atlas[canon]["tier"]].append(canon)
        perfumes[f["id"]] = p
    return perfumes, [(p["a"], p["b"]) for p in raw["pairs"]]


def run(notes: str = "key", path: Path = DATA) -> dict:
    atlas, wheel = load_atlas(), load_wheel()
    perfumes, pairs = load(path, atlas, notes)
    empty = {i for i, p in perfumes.items() if not (p["top"] or p["heart"] or p["base"])}
    partners: dict[str, set] = {}
    for a, b in pairs:
        partners.setdefault(a, set()).add(b)
        partners.setdefault(b, set()).add(a)
    scorers = {"amplify": lambda x, y: score_pair(x, y, atlas, wheel)["total"],
               "contrast": lambda x, y: score_contrast(x, y, atlas, wheel)["total"]}
    scorers["best"] = lambda x, y: max(scorers["amplify"](x, y), scorers["contrast"](x, y))
    out: dict = {"pairs": 0, "skipped": []}
    sums = dict.fromkeys(scorers, 0.0)
    for a, b in pairs:
        if a in empty or b in empty:
            out["skipped"].append((a, b))
            continue
        out["pairs"] += 1
        for anchor, true in ((a, b), (b, a)):
            rivals = [i for i in perfumes if i not in empty and i != anchor and i not in partners[anchor]]
            for name, fn in scorers.items():
                t = fn(perfumes[anchor], perfumes[true])
                others = [fn(perfumes[anchor], perfumes[r]) for r in rivals]
                sums[name] += (sum(o < t for o in others) + 0.5 * sum(o == t for o in others)) / len(others)
    for name in scorers:
        out[name] = round(sums[name] / (2 * out["pairs"]), 3) if out["pairs"] else 0.0
    return out


if __name__ == "__main__":
    for notes in ("key", "all"):
        r = run(notes)
        print(f"notes={notes:<3} pairs={r['pairs']:>2} skipped={len(r['skipped'])} "
              f"amplify={r['amplify']:.3f} contrast={r['contrast']:.3f} best={r['best']:.3f}")
