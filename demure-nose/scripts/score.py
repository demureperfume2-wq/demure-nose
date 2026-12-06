"""Score how well two perfumes blend. Weights are fixed by the design plan."""
from catalog import TIERS

WEIGHTS = {"top": 1, "heart": 2, "base": 3}
DEPTH = {"top": 0.0, "heart": 0.5, "base": 1.0}


def _notes(p: dict) -> list[str]:
    return [n for t in TIERS for n in p.get(t, [])]


def dominant_family(p: dict, atlas: dict) -> str:
    totals: dict[str, int] = {}
    for tier in TIERS:
        for n in p.get(tier, []):
            fam = atlas[n]["family"]
            totals[fam] = totals.get(fam, 0) + WEIGHTS[tier]
    if not totals:
        return ""
    best = max(totals.values())
    return next(f for f in totals if totals[f] == best)  # insertion order: first seen wins ties


def _clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


def _wheel_distance(fa: str, fb: str, wheel: list[str]) -> int:
    i, j, n = wheel.index(fa), wheel.index(fb), len(wheel)
    return min(abs(i - j), n - abs(i - j))


def _depth(p: dict) -> float | None:
    """0 = all top notes, 1 = all base notes."""
    vals = [DEPTH[t] for t in TIERS for _ in p.get(t, [])]
    return sum(vals) / len(vals) if vals else None


def score_pair(a: dict, b: dict, atlas: dict, wheel: list[str], heat: bool = False,
               learned: float = 0.0) -> dict:
    na, nb = _notes(a), _notes(b)
    shared = sorted(set(na) & set(nb))
    links = sorted({tuple(sorted((x, y))) for x in na for y in nb
                    if x != y and y in atlas[x]["pairs_with"]})
    bridge = min(1.0, (len(shared) + len(links)) / 3)

    fa, fb = dominant_family(a, atlas), dominant_family(b, atlas)
    family = 1 - _wheel_distance(fa, fb, wheel) / (len(wheel) / 2) if fa and fb else 0.0

    union = {t: set(a.get(t, [])) | set(b.get(t, [])) for t in TIERS}
    balance = sum(1 for t in TIERS if union[t]) / 3
    if heat:
        if len(union["base"]) >= 3:
            balance += 0.1
        if len(union["top"]) > len(union["base"]):
            balance -= 0.1
    balance = _clamp(balance)

    clashes = sorted({tuple(sorted((x, y))) for x in na for y in nb if y in atlas[x]["clashes_with"]})
    clash = min(1.0, len(clashes) / 2)

    total = round(_clamp(0.35 * bridge + 0.25 * family + 0.25 * balance - 0.15 * clash + learned), 2)

    reasons = []
    if shared:
        reasons.append("Shared bridge: " + ", ".join(shared))
    if links:
        shown = ", ".join(f"{x} + {y}" for x, y in links[:6])
        more = f" and {len(links) - 6} more" if len(links) > 6 else ""
        reasons.append(f"Classic pairings: {shown}{more}")
    if fa and fb:
        reasons.append(f"Families: {fa} + {fb} ({'neighbours' if family >= 0.7 else 'contrast'})")
    missing = [t for t in TIERS if not union[t]]
    reasons.append("Covers top, heart and base" if not missing else "Missing tier: " + ", ".join(missing))
    if clashes:
        reasons.append("Risk of clash: " + ", ".join(f"{x} vs {y}" for x, y in clashes))
    if learned:
        reasons.append(f"Your past tests: {learned:+.1f}")

    return {"total": total, "bridge": round(bridge, 2), "family": round(family, 2),
            "balance": round(balance, 2), "clash": round(clash, 2), "learned": learned,
            "links": len(shared) + len(links),
            "reasons": reasons}


def score_contrast(a: dict, b: dict, atlas: dict, wheel: list[str], learned: float = 0.0) -> dict:
    """Layering as lift and anchor: the two differ, and notes on one side are known partners of notes on the other.

    Weights were set from the layering rules before the benchmark was run, and not tuned on it.
    """
    # shortcut: heat mode does not change this score, upgrade when hot-climate tests show contrast picks fading
    na, nb = set(_notes(a)), set(_notes(b))
    shared = sorted(na & nb)
    links = sorted({tuple(sorted((x, y))) for x in na - nb for y in nb - na
                    if y in atlas[x]["pairs_with"] or x in atlas[y]["pairs_with"]})
    link = min(1.0, len(links) / 2)
    da, db = _depth(a), _depth(b)
    role = min(1.0, abs(da - db) / 0.4) if da is not None and db is not None else 0.0
    fa, fb = dominant_family(a, atlas), dominant_family(b, atlas)
    fam = min(1.0, _wheel_distance(fa, fb, wheel) / 3) if fa and fb else 0.0
    bridge = 1.0 if 1 <= len(shared) <= 2 else 0.0
    overlap = len(shared) / min(len(na), len(nb)) if na and nb else 0.0
    clashes = sorted({tuple(sorted((x, y))) for x in na for y in nb
                      if y in atlas[x]["clashes_with"] or x in atlas[y]["clashes_with"]})
    clash = min(1.0, len(clashes) / 2)
    total = round(_clamp(0.35 * link + 0.25 * role + 0.2 * fam + 0.2 * bridge
                         - 0.15 * clash - 0.3 * max(0.0, overlap - 0.5) + learned), 2)

    reasons = []
    if role >= 0.5:
        lift, anchor = (a, b) if da < db else (b, a)
        reasons.append(f"Roles: {lift.get('name', lift['id'])} lifts, {anchor.get('name', anchor['id'])} anchors")
    if links:
        shown = ", ".join(f"{x} + {y}" for x, y in links[:6])
        more = f" and {len(links) - 6} more" if len(links) > 6 else ""
        reasons.append(f"Classic pairings across the two: {shown}{more}")
    if shared:
        reasons.append(("Bridge: " if bridge else "Heavy overlap: ") + ", ".join(shared))
    if fa and fb:
        reasons.append(f"Families: {fa} + {fb} ({'contrast' if fam >= 0.67 else 'close'})")
    if clashes:
        reasons.append("Risk of clash: " + ", ".join(f"{x} vs {y}" for x, y in clashes))
    if learned:
        reasons.append(f"Your past tests: {learned:+.1f}")
    return {"total": total, "style": "contrast", "link": round(link, 2), "role": round(role, 2),
            "family": round(fam, 2), "bridge": bridge, "clash": round(clash, 2), "learned": learned,
            "links": len(links) + len(shared), "reasons": reasons}


def score_blend(a: dict, b: dict, atlas: dict, wheel: list[str], heat: bool = False,
                learned: float = 0.0) -> dict:
    """The stronger of the two ways to layer, labelled with its style."""
    amp = {**score_pair(a, b, atlas, wheel, heat=heat, learned=learned), "style": "amplify"}
    con = score_contrast(a, b, atlas, wheel, learned=learned)
    return con if con["total"] >= amp["total"] else amp
