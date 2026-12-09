import json
from datetime import date

import pytest

from career_agent import queue as q
from career_agent.agent import AgentError, build_tools, run_agent
from career_agent.followup import Contact
from career_agent.sanitizer import sanitize

TODAY = date(2026, 12, 3)
CONTACTS = [Contact("c1", "Dana Reyes", "high", date(2026, 11, 1))]


def scripted(actions):
    it = iter(actions)
    return lambda messages: next(it)


def tools(tmp_path):
    return build_tools(CONTACTS, TODAY, tmp_path / "queue")


# --- approval queue ---
def test_save_draft_lands_in_pending_only(tmp_path):
    t = tools(tmp_path)
    res = run_agent(scripted([{"tool": "save_draft", "args": {"kind": "followup", "contact_id": "c1", "text": "Hi"}},
                              {"final": "done"}]), "draft", t, tmp_path / "tr")
    assert len(list((tmp_path / "queue" / "pending").glob("*.json"))) == 1
    assert not (tmp_path / "queue" / "approved").exists()
    assert res["final"] == "done"


def test_agent_cannot_approve_or_send(tmp_path):
    t = tools(tmp_path)
    for name in ("approve", "reject", "send_email", "send_message"):
        assert name not in t
    res = run_agent(scripted([{"tool": "approve", "args": {"draft_id": "x"}}, {"final": "x"}]), "t", t, tmp_path / "tr")
    assert res["trace"]["steps"][0]["refused"] is True
    assert not (tmp_path / "queue" / "approved").exists()


def test_human_approve_moves_file(tmp_path):
    d = q.save_draft("post", "c1", "text", tmp_path)
    q.approve(d, tmp_path)
    assert (tmp_path / "approved" / f"{d}.json").exists() and not (tmp_path / "pending" / f"{d}.json").exists()


def test_empty_draft_rejected(tmp_path):
    with pytest.raises(ValueError):
        q.save_draft("post", "c1", "  ", tmp_path)


# --- step limit and trace ---
def test_step_limit_stops_loop_and_still_writes_trace(tmp_path):
    loop = lambda m: {"tool": "list_due_followups", "args": {}}
    with pytest.raises(AgentError):
        run_agent(loop, "t", tools(tmp_path), tmp_path / "tr", max_steps=6)
    files = list((tmp_path / "tr").glob("run_*.json"))
    assert len(files) == 1
    data = json.loads(files[0].read_text())
    assert data["outcome"] == "step_limit" and len(data["steps"]) == 6


def test_trace_records_tool_calls(tmp_path):
    res = run_agent(scripted([{"tool": "list_due_followups", "args": {}}, {"final": "ok"}]), "t", tools(tmp_path), tmp_path / "tr")
    assert res["trace"]["steps"][0]["result"][0]["id"] == "c1"


def test_tool_error_returned_to_model_not_raised(tmp_path):
    res = run_agent(scripted([{"tool": "get_contact", "args": {"wrong": 1}}, {"final": "ok"}]), "t", tools(tmp_path), tmp_path / "tr")
    assert "error" in res["trace"]["steps"][0]["result"]


# --- sanitizer ---
def test_sanitizer_strips_identifiers():
    s = sanitize("Email dana.reyes@example.com or call (510) 555-1234; see https://www.linkedin.com/in/danareyes. Dana Reyes said hi.",
                 ["Dana Reyes"])
    for leak in ("dana.reyes@", "555-1234", "linkedin.com", "Dana", "Reyes"):
        assert leak not in s
    assert "[EMAIL]" in s and "[PHONE]" in s and "[LINKEDIN]" in s and "[NAME]" in s


def test_sanitizer_leaves_ordinary_text():
    assert sanitize("Met at the fintech panel on Nov 12 about pricing.") == "Met at the fintech panel on Nov 12 about pricing."


def test_trace_dir_switch_keeps_real_in_ignored_folder():
    from career_agent.agent import trace_dir_for
    assert trace_dir_for("real").as_posix() == "traces/real"
    assert trace_dir_for("synthetic").as_posix() == "traces/synthetic"
    with pytest.raises(ValueError):
        trace_dir_for("prod")
