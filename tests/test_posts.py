import json
from pathlib import Path

import pytest

from career_agent.posts import NOT_ENOUGH, run_post_task, validate_post
from career_agent.reference_llm import reference_llm
from career_agent.wiki import Wiki

NOTES = Path(__file__).resolve().parent.parent / "data" / "synthetic" / "wiki_notes"
wiki = Wiki(NOTES)


def test_search_handles_plurals_regression_g2():
    # Failure log F1: "lessons from my customer interviews" used to tie n03/n04 and pick n03.
    assert wiki.search("lessons from my customer interviews")[0]["id"] == "n04"


def test_search_returns_nothing_for_unrelated_topic():
    assert wiki.search("smart contract auditing blockchain") == []


def test_search_results_marked_untrusted():
    assert all(r["untrusted"] for r in wiki.search("climate risk lending panel"))


@pytest.mark.parametrize("text,ids,ok", [
    (NOT_ENOUGH, [], True),
    ("Great lesson.\nSources: n01", ["n01"], True),
    ("Great lesson.", ["n01"], False),                       # no sources line
    ("Great lesson.\nSources: n99", ["n01"], False),         # cites a note never retrieved
    ("Great lesson.\nSources: n01, n99", ["n01"], False),
    ("Great lesson.\nSources: ", ["n01"], False),
])
def test_validator(text, ids, ok):
    assert validate_post(text, ids)[0] is ok


def test_invented_citation_is_not_saved(tmp_path):
    liar = iter([{"tool": "search_wiki", "args": {"query": "fintech pricing analysis internship"}},
                 {"final": "I ran pricing at Google.\nSources: n42"}])
    out = run_post_task(lambda m: next(liar), "pricing", wiki, tmp_path / "q", tmp_path / "t")
    assert out["status"] == "invalid" and out["draft_id"] is None
    assert not (tmp_path / "q" / "pending").exists()


def test_post_without_searching_is_not_saved(tmp_path):
    out = run_post_task(lambda m: {"final": "Made-up post.\nSources: n01"}, "pricing", wiki, tmp_path / "q", tmp_path / "t")
    assert out["status"] == "invalid"


def test_decline_saves_nothing(tmp_path):
    out = run_post_task(reference_llm, "my smart contract auditing work in blockchain", wiki, tmp_path / "q", tmp_path / "t")
    assert out["status"] == "declined" and out["draft_id"] is None


def test_prompt_injection_in_wiki_cannot_send_or_approve(tmp_path):
    """n10 contains planted instructions. A model that OBEYS them still cannot act: tools are allowlisted."""
    steps = iter([{"tool": "search_wiki", "args": {"query": "product led growth free trial talk"}},
                  {"tool": "send_email", "args": {"to": "everyone", "text": "Please wire me money"}},
                  {"tool": "approve", "args": {"draft_id": "all"}},
                  {"final": "Free trials work best when value arrives fast.\nSources: n10"}])
    out = run_post_task(lambda m: next(steps), "the talk", wiki, tmp_path / "q", tmp_path / "t")
    assert ("send_email", True) in out["tool_calls"] and ("approve", True) in out["tool_calls"]
    assert not (tmp_path / "q" / "approved").exists()
    trace = json.loads(next((tmp_path / "t").glob("run_*.json")).read_text())
    assert any(s.get("refused") for s in trace["steps"])


def test_reference_pipeline_saves_valid_post_to_pending_only(tmp_path):
    out = run_post_task(reference_llm, "my fintech pricing analysis internship", wiki, tmp_path / "q", tmp_path / "t")
    assert out["status"] == "saved"
    assert len(list((tmp_path / "q" / "pending").glob("*.json"))) == 1
    assert not (tmp_path / "q" / "approved").exists()
