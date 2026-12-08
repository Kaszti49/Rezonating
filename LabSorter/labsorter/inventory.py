"""Parts list: a CSV with one row per storage location. Easy to fill in Excel/LibreOffice.

Columns: location, kind, part, value, package, qty, notes
Later this can be swapped for InvenTree (same location IDs) without touching the robot code.
"""
from __future__ import annotations

import csv
from pathlib import Path

from .config import PROJECT_ROOT

COLUMNS = ["location", "kind", "part", "value", "package", "qty", "notes"]
DEFAULT_INVENTORY = PROJECT_ROOT / "data" / "inventory.csv"


def read(path: str | Path = DEFAULT_INVENTORY) -> list[dict]:
    path = Path(path)
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8-sig") as f:
        return [dict(row) for row in csv.DictReader(f)]


def sync_locations(layout, path: str | Path = DEFAULT_INVENTORY) -> tuple[int, int]:
    """Add a row for every location the layout has and the CSV does not. Never deletes.
    Returns (added, unknown) where unknown = rows whose location is not in the layout."""
    path = Path(path)
    rows = read(path)
    known = {r["location"].upper() for r in rows}
    added = 0
    for s in layout.slots.values():
        if s.id not in known:
            rows.append({"location": s.id, "kind": s.kind})
            added += 1
    unknown = sum(1 for r in rows if r["location"].upper() not in layout.slots)
    rows.sort(key=lambda r: r["location"])
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") or "" for c in COLUMNS})
    return added, unknown


def find(query: str, path: str | Path = DEFAULT_INVENTORY) -> list[dict]:
    """All words of the query must appear somewhere in part/value/package/notes."""
    words = query.lower().split()
    hits = []
    for r in read(path):
        text = " ".join(str(r.get(c) or "") for c in ("part", "value", "package", "notes")).lower()
        if text.strip() and all(w in text for w in words):
            hits.append(r)
    return hits
