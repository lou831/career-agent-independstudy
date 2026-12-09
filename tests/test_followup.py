from datetime import date
from pathlib import Path

from career_agent.followup import Contact, evaluate, list_due_followups
from career_agent.loader import load_contacts, load_expected

TODAY = date(2026, 12, 3)  # fixed so tests never depend on the real date
DATA = Path(__file__).resolve().parent.parent / "data" / "synthetic"


def test_every_synthetic_contact_matches_hand_written_expectation():
    contacts = load_contacts(DATA / "contacts.csv")
    expected = load_expected(DATA / "contacts_expected.csv")
    assert len(contacts) == len(expected) >= 20
    for c in contacts:
        r = evaluate(c, TODAY)
        e = expected[c.id]
        assert (r.due, r.flagged) == (e["due"], e["flagged"]), f"{c.id}: {e['note']} -> {r.reason}"


def test_due_list_order_most_overdue_first_ties_by_name():
    # Hand-computed from the rule: overdue days c09=30, c03=16, c06=15, c17=5, c14=1, rest 0.
    due = list_due_followups(load_contacts(DATA / "contacts.csv"), TODAY)
    assert [r.contact.id for r in due] == [
        "c09", "c03", "c06", "c17", "c14", "c01", "c04", "c07", "c10", "c15",
    ]


def test_boundaries_inclusive():
    def c(prio, ago):
        return Contact("x", "X", prio, date.fromordinal(TODAY.toordinal() - ago))
    assert evaluate(c("high", 14), TODAY).due and not evaluate(c("high", 13), TODAY).due
    assert evaluate(c("medium", 30), TODAY).due and not evaluate(c("medium", 29), TODAY).due
    assert evaluate(c("low", 60), TODAY).due and not evaluate(c("low", 59), TODAY).due


def test_unknown_or_missing_priority_treated_as_low():
    def c(prio, ago):
        return Contact("x", "X", prio, date.fromordinal(TODAY.toordinal() - ago))
    for p in ("urgent!!", ""):
        assert not evaluate(c(p, 59), TODAY).due  # low cadence is 60
        assert evaluate(c(p, 60), TODAY).due


def test_flagged_contact_has_reason_and_is_never_listed():
    c = Contact("x", "X", "high", date.fromordinal(TODAY.toordinal() + 3))
    r = evaluate(c, TODAY)
    assert r.flagged and not r.due and "future" in r.reason
    assert list_due_followups([c], TODAY) == []
