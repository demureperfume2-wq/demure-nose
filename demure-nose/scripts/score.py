"""Score how well two perfumes blend. Weights are fixed by the design plan."""
from catalog import TIERS

WEIGHTS = {"top": 1, "heart": 2, "base": 3}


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


def score_pair(a: dict, b: dict, atlas: dict, wheel: list[str], heat: bool = False,
               learned: float = 0.0) -> dict:
    na, nb = _notes(a), _notes(b)
    shared = sorted(set(na) & set(nb))
    links = sorted({tuple(sorted((x, y))) for x in na for y in nb
                    if x != y and y in atlas[x]["pairs_with"]})
    bridge = min(1.0, (len(shared) + len(links)) / 3)

    fa, fb = dominant_family(a, atlas), dominant_family(b, atlas)
    if fa and fb:
        i, j, n = wheel.index(fa), wheel.index(fb), len(wheel)
        d = min(abs(i - j), n - abs(i - j))
        family = 1 - d / (n / 2)
    else:
        family = 0.0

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
