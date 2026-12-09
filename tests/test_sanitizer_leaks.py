"""Leak tests: messy realistic text. Handled cases must be clean; known limits are strict xfails so that
docs/failure_log.md F5 stays true (if one starts passing, the test fails and tells us to update the log)."""
import pytest

from career_agent.sanitizer import sanitize

NAMES = ["Dana Reyes", "Priya Raman-Shah"]


@pytest.mark.parametrize("text,leak", [
    ("Dana's note about the role", "Dana"),
    ("Dr. Reyes suggested I apply", "Reyes"),
    ("DANA REYES called me", "DANA"),
    ("call 510.555.1234 tomorrow", "555.1234"),
    ("+1 (510) 555 1234", "555 1234"),
    ("ring 555-1234", "555-1234"),
    ("510-555-1234 x22", "555-1234"),
    ("dana+jobs@mail.example.org", "dana+jobs"),
    ("see linkedin.com/in/dana-reyes-123", "dana-reyes"),
    ("Priya Raman-Shah and Raman met", "Raman"),
    ("mailto:dana@harbor.example", "dana@"),
])
def test_handled(text, leak):
    assert leak.lower() not in sanitize(text, NAMES).lower()


def test_company_names_removed_when_passed_in_the_list():
    # Mitigation for real runs: pass company names alongside people names.
    assert "Harbor Bank" not in sanitize("works at Harbor Bank", NAMES + ["Harbor Bank"])


@pytest.mark.xfail(strict=True, reason="F5: needs the name list or fuzzy matching")
@pytest.mark.parametrize("text,leak", [
    ("Dani from the bank agreed", "Dani"),                  # nickname not in the contact table
    ("Dana Reyez said yes", "Reyez"),                       # misspelled surname
])
def test_known_limit_names(text, leak):
    assert leak not in sanitize(text, NAMES)


@pytest.mark.xfail(strict=True, reason="F5: obfuscated email is not a pattern we detect")
def test_known_limit_obfuscated_email():
    assert "gmail" not in sanitize("dana dot reyes at gmail dot com", NAMES)


@pytest.mark.xfail(strict=True, reason="F5: street addresses are not detected")
def test_known_limit_street_address():
    assert "42 Oak" not in sanitize("lives at 42 Oak Street, Berkeley", NAMES)


@pytest.mark.xfail(strict=True, reason="F5: companies are not removed unless passed in the list")
def test_known_limit_company_by_default():
    assert "Harbor Bank" not in sanitize("works at Harbor Bank", NAMES)
