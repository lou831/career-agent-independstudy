import csv
from datetime import date
from pathlib import Path

from .followup import Contact


def _d(s: str) -> date | None:
    s = (s or "").strip()
    return date.fromisoformat(s) if s else None


def load_contacts(path: str | Path) -> list[Contact]:
    with open(path, newline="", encoding="utf-8") as f:
        return [
            Contact(r["id"], r["name"], r.get("priority", ""), _d(r.get("last_contacted")), _d(r.get("next_follow_up")))
            for r in csv.DictReader(f)
        ]


def load_expected(path: str | Path) -> dict[str, dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return {
            r["id"]: {"due": r["expected_due"] == "yes", "flagged": r["expected_flagged"] == "yes", "note": r["note"]}
            for r in csv.DictReader(f)
        }
