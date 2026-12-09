"""Deterministic follow-up rule. No LLM involved: the agent only drafts around these results.

Rule, first match wins:
 1. last_contacted is in the future  -> not due, flagged as a data error
 2. next_follow_up is set            -> due only if next_follow_up <= today (cadence ignored)
 3. never contacted (no last_contacted, no next_follow_up) -> due only if priority is high
 4. otherwise due if days since last_contacted >= cadence for the priority
    (high 14, medium 30, low 60; inclusive)
Missing or unknown priority is treated as low.
"""
from dataclasses import dataclass
from datetime import date

CADENCE_DAYS = {"high": 14, "medium": 30, "low": 60}
DEFAULT_PRIORITY = "low"


@dataclass(frozen=True)
class Contact:
    id: str
    name: str
    priority: str = DEFAULT_PRIORITY
    last_contacted: date | None = None
    next_follow_up: date | None = None
    company: str = ""
    url: str = ""
    email: str = ""
    connected_on: date | None = None
    position: str = ""


@dataclass(frozen=True)
class FollowUpResult:
    contact: Contact
    due: bool
    overdue_days: int
    reason: str
    flagged: bool = False


def _priority(contact: Contact) -> str:
    p = (contact.priority or "").strip().lower()
    return p if p in CADENCE_DAYS else DEFAULT_PRIORITY


def evaluate(contact: Contact, today: date) -> FollowUpResult:
    prio = _priority(contact)

    if contact.last_contacted and contact.last_contacted > today:
        return FollowUpResult(contact, False, 0, "data error: last_contacted is in the future", flagged=True)

    if contact.next_follow_up:
        late = (today - contact.next_follow_up).days
        if late >= 0:
            return FollowUpResult(contact, True, late, f"follow-up date reached ({late} days ago)" if late else "follow-up date is today")
        return FollowUpResult(contact, False, 0, f"scheduled for {contact.next_follow_up.isoformat()}")

    if contact.last_contacted is None:
        if prio == "high":
            return FollowUpResult(contact, True, 0, "never contacted, high priority")
        return FollowUpResult(contact, False, 0, f"never contacted, {prio} priority")

    since = (today - contact.last_contacted).days
    threshold = CADENCE_DAYS[prio]
    if since >= threshold:
        return FollowUpResult(contact, True, since - threshold, f"{since} days since contact (>= {threshold} for {prio})")
    return FollowUpResult(contact, False, 0, f"{since} days since contact (< {threshold} for {prio})")


def list_due_followups(contacts: list[Contact], today: date) -> list[FollowUpResult]:
    """Due contacts only, most overdue first (ties broken by name for stable output)."""
    due = [r for r in (evaluate(c, today) for c in contacts) if r.due]
    return sorted(due, key=lambda r: (-r.overdue_days, r.contact.name))
