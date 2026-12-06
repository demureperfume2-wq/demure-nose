"""Load a catalogue of finished perfumes and map their notes onto the atlas."""
import json
from pathlib import Path

from atlas import normalize_note

TIERS = ("top", "heart", "base")


def load_catalog(path: Path, atlas: dict) -> tuple[list[dict], dict[str, list[str]]]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    perfumes, report, seen = [], {}, set()
    for item in raw:
        pid = str(item["id"])
        if pid in seen:
            raise ValueError(f"Duplicate perfume id: {pid}")
        seen.add(pid)
        p = {"id": pid, "name": item.get("name", pid)}
        for tier in TIERS:
            notes = []
            entry = item.get(tier) or []
            if isinstance(entry, str):  # "bergamot, lemon"
                entry = entry.split(",")
            for n in entry:
                if not isinstance(n, str) or not n.strip():
                    continue
                canon = normalize_note(n, atlas)
                if canon is None:
                    report.setdefault(pid, []).append(n)
                elif canon not in notes:
                    notes.append(canon)
            p[tier] = notes
        perfumes.append(p)
    return perfumes, report
