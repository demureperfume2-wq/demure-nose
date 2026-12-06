"""Record blend tests and turn them into a small score adjustment."""
import json
from pathlib import Path

KEYS = ("date", "ids", "ratio", "hours", "temp_c", "verdict", "note")
VERDICT_BONUS = {"liked": 0.1, "ok": 0.0, "rejected": -0.2}


def append_result(path: Path, record: dict) -> None:
    missing = [k for k in KEYS if k not in record]
    if missing:
        raise ValueError(f"Missing fields: {', '.join(missing)}")
    if record["verdict"] not in VERDICT_BONUS:
        raise ValueError("verdict must be liked, ok or rejected")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps({k: record[k] for k in KEYS}, ensure_ascii=False) + "\n")


def learned_bonus(path: Path) -> dict[frozenset, float]:
    totals: dict[frozenset, float] = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            k = frozenset(map(str, r["ids"]))
            totals[k] = totals.get(k, 0.0) + VERDICT_BONUS.get(r["verdict"], 0.0)
    return {k: round(max(-0.3, min(0.2, v)), 2) for k, v in totals.items()}
