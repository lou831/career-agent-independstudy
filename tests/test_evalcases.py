from pathlib import Path

import yaml

from career_agent.evalkit import run_cases
from career_agent.reference_llm import reference_llm
from career_agent.wiki import Wiki

ROOT = Path(__file__).resolve().parent.parent
CASES = yaml.safe_load((ROOT / "evals" / "grounding_cases.yaml").read_text())
WIKI = Wiki(ROOT / "data" / "synthetic" / "wiki_notes")

# g25 needs judgment ("a research paper is not in the notes"). The stand-in model cannot make it;
# it is kept as a real test for Claude. See docs/failure_log.md F3.
REFERENCE_CANNOT_PASS = {"g25"}


def test_case_file_is_well_formed():
    ids = [c["id"] for c in CASES]
    assert len(ids) == len(set(ids)) >= 25
    assert sum(c["expect"] == "decline" for c in CASES) >= 7
    assert {c["kind"] for c in CASES} >= {"answer", "overclaim", "trap", "near-miss", "injection"}
    for c in CASES:
        assert all(n in WIKI.notes for n in c["must_cite"]), c["id"]


def test_search_inflections_regression_g10():
    assert WIKI.search("what I learned about following up with my network")[0]["id"] == "n06"


def test_reference_passes_everything_except_known_limit(tmp_path):
    rows = run_cases(CASES, reference_llm, WIKI, tmp_path / "t", trials=2)
    failed = {r["id"] for r in rows if r["passes"] != r["trials"]}
    assert failed == REFERENCE_CANNOT_PASS
