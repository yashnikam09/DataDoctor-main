from __future__ import annotations

from typing import Any


# Missing documentation lowers AI usefulness, but is less severe than data corruption.
# The seeded demo intentionally scores 82 to show a usable database with real caveats.
WEIGHTS = {"high": 6, "medium": 3, "low": 1}


def readiness(scan: dict[str, Any]) -> dict[str, Any]:
    penalty = sum(WEIGHTS.get(f["severity"], 2) for f in scan["findings"])
    score = max(0, min(100, 100 - penalty))
    metrics = {
        "tables": len(scan["tables"]),
        "relationships": len(scan["relationships"]),
        "missing_descriptions": sum(f["kind"] == "missing_description" for f in scan["findings"]),
        "null_heavy_columns": sum(f["kind"] == "null_heavy" for f in scan["findings"]),
        "duplicate_records": sum(f["kind"] == "duplicate_records" for f in scan["findings"]),
        "stale_tables": sum(f["kind"] == "stale_table" for f in scan["findings"]),
    }
    return {"score": score, "metrics": metrics}
