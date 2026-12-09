"""Who to reach out to. Deterministic scoring so it can be tested against hand-labeled cases.

Score = 3 if the contact's company is a target company
      + 2 if their position contains a target role keyword (whole word, case-insensitive)
      + 1 if you have been in touch before (a warm contact is easier to approach)
Excluded: contacts with bad data (last_contacted in the future), and anyone contacted in the last 14 days.
Contacts scoring 0 are never suggested (no guessing). Ties: higher priority first, then name.
"""
import re
from dataclasses import dataclass
from datetime import date

from .followup import Contact

RECENT_DAYS = 14
PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}


@dataclass(frozen=True)
class Targets:
    companies: tuple[str, ...] = ()
    role_keywords: tuple[str, ...] = ()


@dataclass(frozen=True)
class Suggestion:
    contact: Contact
    score: int
    reasons: tuple[str, ...]


def _words(s: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", (s or "").lower()))


def suggest(contacts: list[Contact], targets: Targets, today: date, k: int = 3) -> list[Suggestion]:
    companies = {" ".join(c.lower().split()) for c in targets.companies}
    roles = {r.lower() for r in targets.role_keywords}
    out = []
    for c in contacts:
        if c.last_contacted:
            since = (today - c.last_contacted).days
            if since < 0 or since < RECENT_DAYS:
                continue
        score, reasons = 0, []
        if " ".join((c.company or "").lower().split()) in companies:
            score += 3
            reasons.append(f"works at target company {c.company}")
        hit = _words(c.position) & roles
        if hit:
            score += 2
            reasons.append(f"role matches: {', '.join(sorted(hit))}")
        if score == 0:
            continue
        if c.last_contacted:
            score += 1
            reasons.append("warm: you have talked before")
        out.append(Suggestion(c, score, tuple(reasons)))
    out.sort(key=lambda s: (-s.score, PRIORITY_RANK.get((s.contact.priority or "low").lower(), 2), s.contact.name))
    return out[:k]
