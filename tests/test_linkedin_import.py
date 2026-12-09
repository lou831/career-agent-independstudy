from datetime import date
from pathlib import Path

import pytest

from career_agent.linkedin_import import import_linkedin_csv

SAMPLE = Path(__file__).resolve().parent.parent / "data" / "synthetic" / "linkedin_connections_sample.csv"


# Expected, counted by hand from the file: 12 data rows.
#  new (7): Ana Lopez, Ben Okafor, Chloé Nguyen, Dev Patel, Eli Brandt, Gus Miller, Hana Sato
#  duplicates (2): Ana (same URL, different format), dev patel (same name+company, no URL)
#  skipped (2): no-name row, Fay Kim row with too few columns   (blank line ignored)
def test_counts_match_hand_count():
    r = import_linkedin_csv(SAMPLE)
    assert [c.name for c in r.new] == ["Ana Lopez", "Ben Okafor", "Chloé Nguyen", "Dev Patel", "Eli Brandt", "Gus Miller, Jr.", "Hana Sato"]
    assert len(r.duplicates) == 2
    assert len(r.skipped) == 2
    assert {reason for _, reason in r.skipped} == {"no name", "expected 7 columns, got 5"}


def test_imports_are_quiet_by_default():
    r = import_linkedin_csv(SAMPLE)
    assert all(c.priority == "low" and c.last_contacted is None and c.next_follow_up is None for c in r.new)


def test_reimport_adds_nothing():
    first = import_linkedin_csv(SAMPLE)
    again = import_linkedin_csv(SAMPLE, existing=first.new)
    assert again.new == []
    assert len(again.duplicates) == 9  # all 9 valid rows (7 new + 2 in-file repeats) now count as duplicates


def test_fields_and_bad_date():
    c = {x.name: x for x in import_linkedin_csv(SAMPLE).new}
    assert c["Ana Lopez"].connected_on == date(2026, 11, 4) and c["Ana Lopez"].company == "Northwind Pay"
    assert c["Ben Okafor"].email == "ben@example.com"
    assert c["Eli Brandt"].connected_on is None  # bad date does not drop the contact
    assert c["Gus Miller, Jr."].company == "Acme, Inc."  # comma inside quotes survives


def test_ids_stable_across_runs():
    assert [c.id for c in import_linkedin_csv(SAMPLE).new] == [c.id for c in import_linkedin_csv(SAMPLE).new]


def test_wrong_file_raises_clear_error(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("a,b,c\n1,2,3\n")
    with pytest.raises(ValueError, match="First Name"):
        import_linkedin_csv(p)


def test_preamble_length_does_not_matter(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("First Name,Last Name,URL,Email Address,Company,Position,Connected On\nA,B,,,C,D,01 Jan 2026\n")
    assert len(import_linkedin_csv(p).new) == 1
