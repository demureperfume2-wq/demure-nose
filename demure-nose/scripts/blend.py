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
from score import score_pair  # noqa: E402

FOOTER = "Demure Nose · by Demure Fragrance, Accra"
PAIR_LADDER = [[9, 1], [8, 2], [7, 3], [6, 4], [5, 5]]
TRIO_LADDER = [[6, 3, 1], [5, 3, 2], [4, 4, 2]]
TRIO_SEEDS = 50  # trios extend only the best pairs, so 400 items stays fast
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
    while len(words) > 1 and len(words[-1]) <= 2:  # "Good Girl E" / "Yara A" are versions of one scent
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
                size: int = 2, heat: bool = False, top: int = 5, learned: dict | None = None) -> list[dict]:
    if len(catalog) < 2:
        return []
    learned = learned or {}
    cache: dict[frozenset, dict] = {}

    def pair(x: dict, y: dict) -> dict:
        k = frozenset((x["id"], y["id"]))
        if k not in cache:
            cache[k] = score_pair(x, y, atlas, wheel, heat=heat, learned=learned.get(k, 0.0))
        return cache[k]

    if anchor:
        a = _find(catalog, anchor)
        pairs = [(a, p) for p in catalog if p["id"] != a["id"]]
    else:
        pairs = list(combinations(catalog, 2))
    pairs = [(x, y) for x, y in pairs if not _too_similar(x, y)]
    scored = sorted(((pair(x, y)["total"], x, y) for x, y in pairs),
                    key=lambda t: (-t[0], -pair(t[1], t[2])["links"]))

    results = []
    if size == 3 and len(catalog) >= 3:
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
                reasons = list(dict.fromkeys(r for s in parts for r in s["reasons"]))
                results.append({"ids": [p["id"] for p in trio], "names": [p["name"] for p in trio],
                                "score": {"total": total, "reasons": reasons,
                                          "links": sum(s["links"] for s in parts)}})
    else:
        for total, x, y in scored:
            results.append({"ids": [x["id"], y["id"]], "names": [x["name"], y["name"]],
                            "score": pair(x, y)})
    results.sort(key=lambda r: (-r["score"]["total"], -r["score"]["links"]))
    if anchor:
        results = results[:top]
    else:
        picked, used, seen_sets = [], {}, set()
        for r in results:
            stems = [_stem(n) for n in r["names"]]
            if frozenset(stems) in seen_sets:
                continue
            if all(used.get(st, 0) < MAX_APPEARANCES for st in stems):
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
    args = ap.parse_args(argv)
    atlas = load_atlas()
    catalog, report = load_catalog(args.catalog, atlas)
    learned = {}
    if args.testlog and args.testlog.exists():
        from testlog import learned_bonus
        learned = learned_bonus(args.testlog)
    blends = rank_blends(catalog, atlas, load_wheel(), anchor=args.anchor, size=args.size,
                         heat=args.heat, top=args.top, learned=learned)
    print(render_markdown(blends, report))


if __name__ == "__main__":
    main()
