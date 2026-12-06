"""Rank blends of finished perfumes and build ratio ladders to test.

Usage: python blend.py --catalog PATH [--anchor NAME] [--size 2|3] [--heat] [--top N] [--testlog PATH]
"""
import argparse
import difflib
import sys
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from atlas import load_atlas, load_wheel  # noqa: E402
from catalog import load_catalog  # noqa: E402
from score import score_blend, score_contrast, score_pair  # noqa: E402

STYLE_LABEL = {"contrast": "lift and anchor (two different characters that complete each other)",
               "amplify": "amplify (two similar characters, more of the same)"}
FOOTER = "Demure Nose · by Demure Fragrance, Accra"
PAIR_LADDER = [[9, 1], [8, 2], [7, 3], [6, 4], [5, 5]]
TRIO_LADDER = [[6, 3, 1], [5, 3, 2], [4, 4, 2]]
TRIO_SEEDS = 50  # trios extend only the best pairs, so 400 items stays fast
VERSION_WORDS = {"edp", "edt", "edc", "parfum", "extrait", "intense", "elixir"}
MAX_SIMILARITY = 0.8  # same scent in two versions adds nothing as a blend
MAX_APPEARANCES = 2  # keep the shortlist varied when one perfume pairs well with everything


def _find(catalog: list[dict], anchor: str) -> dict:
    key = anchor.strip().lower()
    for p in catalog:
        if key in (p["id"].lower(), p["name"].lower()):
            return p
    closest = difflib.get_close_matches(anchor, [p["name"] for p in catalog], n=3, cutoff=0)
    raise SystemExit(f'Anchor "{anchor}" not found. Closest: {", ".join(closest)}')


def _stem(name: str) -> str:
    words = name.lower().split()
    # "Good Girl E" / "Yara A" / "Libre EDP" are versions of one scent; "Oud 24" and "Oud 75" are not.
    while len(words) > 1 and (words[-1] in VERSION_WORDS or (len(words[-1]) <= 2 and words[-1].isalpha())):
        words.pop()
    return " ".join(words)


def _too_similar(x: dict, y: dict) -> bool:
    if _stem(x.get("name", x["id"])) == _stem(y.get("name", y["id"])):
        return True
    nx = {n for t in ("top", "heart", "base") for n in x.get(t, [])}
    ny = {n for t in ("top", "heart", "base") for n in y.get(t, [])}
    return bool(nx | ny) and len(nx & ny) / len(nx | ny) >= MAX_SIMILARITY


def _base_weight(p: dict) -> int:
    return len(p.get("base", []))


def _merge_reasons(trio: list[dict], parts: list[dict]) -> list[str]:
    """One line per kind of reason for a trio, instead of three pairs' worth."""
    items: dict[str, list[str]] = {}
    for part in parts:
        for line in part["reasons"]:
            label, _, rest = line.partition(": ")
            if label in ("Shared bridge", "Classic pairings", "Risk of clash", "Families"):
                rest = rest.split(" (")[0].split(" and ")[0] if label == "Families" else rest.split(" and ")[0]
                for item in rest.split(" + ") if label == "Families" else rest.split(", "):
                    items.setdefault(label, [])
                    if item not in items[label]:
                        items[label].append(item)
    out = []
    for label in ("Shared bridge", "Classic pairings", "Families", "Risk of clash"):
        if label in items:
            vals = items[label]
            joined = " + ".join(vals) if label == "Families" else ", ".join(vals[:6])
            more = f" and {len(vals) - 6} more" if label != "Families" and len(vals) > 6 else ""
            out.append(f"{label}: {joined}{more}")
    missing = [t for t in ("top", "heart", "base") if not any(p.get(t) for p in trio)]
    out.append("Covers top, heart and base" if not missing else "Missing tier: " + ", ".join(missing))
    return out


def ratio_ladder(ids: list[str], catalog: list[dict], atlas: dict, heat: bool) -> list[list[int]]:
    by_id = {p["id"]: p for p in catalog}
    ps = [by_id[i] for i in ids]
    if len(ps) == 3:
        order = sorted(range(3), key=lambda k: -_base_weight(ps[k]))
        out = []
        for rung in TRIO_LADDER:
            r = [0, 0, 0]
            for share, k in zip(rung, order):
                r[k] = share
            out.append(r)
        return out
    a, b = ps
    lead_first = _base_weight(a) >= _base_weight(b)
    lead = a if lead_first else b
    rungs = PAIR_LADDER
    if heat and len(lead.get("top", [])) > len(lead.get("base", [])):
        rungs = rungs[1:]
    return [r if lead_first else r[::-1] for r in rungs]


def rank_blends(catalog: list[dict], atlas: dict, wheel: list[str], anchor: str | None = None,
                size: int = 2, heat: bool = False, top: int = 5, learned: dict | None = None,
                style: str = "amplify") -> list[dict]:
    """style: "amplify" (similar scents), "contrast" (lift and anchor), or "mix" (alternates the two)."""
    a = _find(catalog, anchor) if anchor else None
    if len(catalog) < 2:
        return []
    learned = learned or {}
    cache: dict[tuple, dict] = {}

    def pair(x: dict, y: dict, s: str | None = None) -> dict:
        s = s or ("best" if style == "mix" else style)
        ids = frozenset((x["id"], y["id"]))
        if (ids, s) not in cache:
            bonus = learned.get(ids, 0.0)
            cache[ids, s] = (score_blend(x, y, atlas, wheel, heat=heat, learned=bonus) if s == "best" else
                             score_contrast(x, y, atlas, wheel, learned=bonus) if s == "contrast" else
                             {**score_pair(x, y, atlas, wheel, heat=heat, learned=bonus), "style": "amplify"})
        return cache[ids, s]

    if a:
        pairs = [(a, p) for p in catalog if p["id"] != a["id"]]
    else:
        pairs = list(combinations(catalog, 2))
    pairs = [(x, y) for x, y in pairs if not _too_similar(x, y)]
    results = []
    if size == 3 and len(catalog) >= 3:
        scored = sorted(((pair(x, y)["total"], x, y) for x, y in pairs),
                        key=lambda t: (-t[0], -pair(t[1], t[2])["links"]))
        seen = set()
        for _, x, y in scored[:TRIO_SEEDS]:
            for z in catalog:
                k = frozenset((x["id"], y["id"], z["id"]))
                if len(k) < 3 or k in seen or _too_similar(x, z) or _too_similar(y, z):
                    continue
                seen.add(k)
                trio = [x, y, z]
                parts = [pair(m, n) for m, n in combinations(trio, 2)]
                total = round(sum(s["total"] for s in parts) / 3 + learned.get(k, 0.0), 2)
                reasons = _merge_reasons(trio, parts)
                results.append({"ids": [p["id"] for p in trio], "names": [p["name"] for p in trio],
                                "score": {"total": total, "reasons": reasons,
                                          "links": sum(s["links"] for s in parts)}})
    else:
        def ranked(s: str) -> list[dict]:
            out = [{"ids": [x["id"], y["id"]], "names": [x["name"], y["name"]], "score": pair(x, y, s)}
                   for x, y in pairs]
            return sorted(out, key=lambda r: (-r["score"]["total"], -r["score"]["links"]))
        if style == "mix":  # the variety filter below drops a pair's second appearance
            amp = ranked("amplify")
            # a contrast pick is shown only when a known pairing backs it: without one the score is a guess
            con = [r for r in ranked("contrast") if r["score"]["link"] > 0]
            results = [r for i in range(len(pairs)) for r in amp[i:i + 1] + con[i:i + 1]]
        else:
            results = ranked(style)
    if size == 3:
        results.sort(key=lambda r: (-r["score"]["total"], -r["score"]["links"]))
    # Keep the shortlist varied: no repeated scent pair, each scent at most twice (the anchor is exempt).
    picked, used, seen_sets = [], {}, set()
    for r in results:
        stems = [_stem(n) for n in r["names"]]
        if frozenset(stems) in seen_sets:
            continue
        if all(used.get(st, 0) < MAX_APPEARANCES or (a and st == _stem(a["name"])) for st in stems):
            picked.append(r)
            seen_sets.add(frozenset(stems))
            for st in stems:
                used[st] = used.get(st, 0) + 1
        if len(picked) == top:
            break
    results = picked
    for r in results:
        r["ladder"] = ratio_ladder(r["ids"], catalog, atlas, heat)
    return results


def render_markdown(blends: list[dict], unknown_report: dict) -> str:
    lines = ["# Demure Nose: blends to test", ""]
    if not blends:
        lines.append("Need at least 2 perfumes to suggest a blend.")
    for i, b in enumerate(blends, 1):
        lines.append(f"## {i}. {' + '.join(b['names'])} (score {b['score']['total']:.2f})")
        if b["score"].get("style"):
            lines.append("- Style: " + STYLE_LABEL[b["score"]["style"]])
        lines += [f"- {r}" for r in b["score"]["reasons"]]
        lines.append("- Ratios to try (parts, same order): " + " · ".join(":".join(map(str, r)) for r in b["ladder"]))
        lines.append("")
    if blends:
        lines.append("Test each ratio on a blotter and on skin, rest the mix 24 h, check at 1 h, 3 h, 6 h and 8 h, "
                     "and log the result on the test card. These are suggestions; your nose decides.")
        lines.append("")
    if unknown_report:
        lines.append("Notes not in the atlas (ignored): " +
                     "; ".join(f"{k}: {', '.join(v)}" for k, v in unknown_report.items()))
        lines.append("")
    lines.append(FOOTER)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--catalog", required=True, type=Path)
    ap.add_argument("--anchor")
    ap.add_argument("--size", type=int, choices=(2, 3), default=2)
    ap.add_argument("--heat", action="store_true")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--testlog", type=Path)
    ap.add_argument("--style", choices=("mix", "contrast", "amplify"), default="mix",
                    help="mix (default): lift-and-anchor pairs with some amplify pairs; or one style only")
    args = ap.parse_args(argv)
    atlas = load_atlas()
    try:
        catalog, report = load_catalog(args.catalog, atlas)
    except (ValueError, OSError) as e:
        raise SystemExit(str(e))
    learned = {}
    if args.testlog and args.testlog.exists():
        from testlog import learned_bonus
        learned = learned_bonus(args.testlog)
    blends = rank_blends(catalog, atlas, load_wheel(), anchor=args.anchor, size=args.size,
                         heat=args.heat, top=args.top, learned=learned, style=args.style)
    if not blends and len(catalog) >= 2:
        print("All pairs were skipped as versions of the same scent. Add more distinct perfumes.")
        return
    print(render_markdown(blends, report))


if __name__ == "__main__":
    main()
