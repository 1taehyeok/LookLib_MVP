from __future__ import annotations

import json
from pathlib import Path


ZONES = ["Front Zone", "Denim Wall", "Minimal Rail", "Outer Archive", "New Season"]
RACKS = ["A-01", "A-02", "B-01", "B-02", "C-01"]


def derive_manual_metadata(index: int, source_item_id: str) -> dict:
    zone = ZONES[index % len(ZONES)]
    rack = RACKS[index % len(RACKS)]
    return {
        "displayZone": zone,
        "displayRack": rack,
        "displayNote": f"{zone} / rack {rack}",
        "notes": f"Curated for pilot item {source_item_id}",
    }


def load_manual_metadata(path: Path | None) -> dict[str, dict]:
    if not path or not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))
