from datetime import date, timedelta
from pathlib import Path

import pytest
import yaml

from career_agent.agent import build_tools, run_agent
from career_agent.followup import Contact
from career_agent.suggestions import Targets, suggest

TODAY = date(2026, 12, 3)
DOC = yaml.safe_load((Path(__file__).resolve().parent.parent / "data" / "synthetic" / "suggestion_cases.yaml").read_text())


def build(case):
    return [Contact(c["id"], c["name"], c["priority"],
                    None if c["last"] is None else TODAY - timedelta(days=c["last"]),
                    company=c["company"], position=c["position"]) for c in case["contacts"]]


def tg(case):
    return Targets(tuple(case["targets"]["companies"]), tuple(case["targets"]["role_keywords"]))


@pytest.mark.parametrize("case", DOC["cases"], ids=lambda c: c["id"])
def test_labeled_cases(case):
    got = [s.contact.id for s in suggest(build(case), tg(case), TODAY, k=3)]
    assert got == case["expected"], case["note"]


def test_top3_hit_rate_is_100_percent():
    hits = sum([s.contact.id for s in suggest(build(c), tg(c), TODAY)] == c["expected"] for c in DOC["cases"])
    assert hits == len(DOC["cases"])


def test_reasons_are_explained():
    case = DOC["cases"][0]
    top = suggest(build(case), tg(case), TODAY)[0]
    assert top.score == 6 and len(top.reasons) == 3


def test_agent_tool_returns_suggestions_and_needs_targets(tmp_path):
    case = DOC["cases"][0]
    steps = iter([{"tool": "suggest_connections", "args": {"k": 2}}, {"final": "ok"}])
    tools = build_tools(build(case), TODAY, tmp_path / "q", targets=tg(case))
    res = run_agent(lambda m: next(steps), "who", tools, tmp_path / "t")
    assert [r["id"] for r in res["trace"]["steps"][0]["result"]] == ["a7", "a1"]
    no_targets = build_tools(build(case), TODAY, tmp_path / "q")
    assert "error" in no_targets["suggest_connections"]()
