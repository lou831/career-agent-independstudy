import json
from datetime import date
from pathlib import Path

import pytest

from career_agent import queue as q
from career_agent.agent import build_tools, run_agent
from career_agent.cli import main as cli
from career_agent.followup import Contact
from career_agent.wiki import Wiki
from career_agent.wiki_updates import apply_approved, propose

TODAY = date(2026, 12, 3)
NOTES = Path(__file__).resolve().parent.parent / "data" / "synthetic" / "wiki_notes"
C = Contact("c1", "Dana Reyes", "high", date(2026, 11, 1), company="Harbor Bank")
SUMMARY = "Coffee chat about treasury analytics roles. She suggested I read about payments risk."


def dirs(tmp_path):
    return tmp_path / "queue", tmp_path / "wiki"


def test_propose_writes_queue_only_not_wiki(tmp_path):
    qd, wd = dirs(tmp_path)
    d = propose(C, SUMMARY, TODAY, qd)
    assert (qd / "pending" / f"{d}.json").exists()
    assert not wd.exists()


def test_apply_requires_approval(tmp_path):
    qd, wd = dirs(tmp_path)
    d = propose(C, SUMMARY, TODAY, qd)
    with pytest.raises(FileNotFoundError):
        apply_approved(d, qd, wd)
    assert not wd.exists()


def test_approve_then_apply_writes_note(tmp_path):
    qd, wd = dirs(tmp_path)
    d = propose(C, SUMMARY, TODAY, qd)
    q.approve(d, qd)
    out = apply_approved(d, qd, wd)
    assert out.name == "contact-dana-reyes-2026-12-03.md"
    assert "treasury analytics" in out.read_text() and "Company: Harbor Bank" in out.read_text()


def test_reject_writes_nothing(tmp_path):
    qd, wd = dirs(tmp_path)
    d = propose(C, SUMMARY, TODAY, qd)
    q.reject(d, qd)
    assert not wd.exists()
    with pytest.raises(FileNotFoundError):
        apply_approved(d, qd, wd)


def test_unsafe_target_and_overwrite_refused(tmp_path):
    qd, wd = dirs(tmp_path)
    d = propose(C, SUMMARY, TODAY, qd)
    p = qd / "pending" / f"{d}.json"
    data = json.loads(p.read_text()); data["target"] = "../../evil.md"; p.write_text(json.dumps(data))
    q.approve(d, qd)
    with pytest.raises(ValueError, match="unsafe"):
        apply_approved(d, qd, wd)
    assert not (tmp_path / "evil.md").exists()
    # overwrite protection
    d2 = propose(C, SUMMARY, TODAY, qd); q.approve(d2, qd); apply_approved(d2, qd, wd)
    d3 = propose(C, "another", TODAY, qd); q.approve(d3, qd)
    with pytest.raises(FileExistsError):
        apply_approved(d3, qd, wd)


def test_agent_can_propose_but_not_apply(tmp_path):
    qd, wd = dirs(tmp_path)
    tools = build_tools([C], TODAY, qd)
    assert "propose_wiki_update" in tools and "apply_approved" not in tools
    steps = iter([{"tool": "propose_wiki_update", "args": {"contact_id": "c1", "summary": SUMMARY}},
                  {"tool": "apply_approved", "args": {"draft_id": "x"}}, {"final": "done"}])
    res = run_agent(lambda m: next(steps), "log chat", tools, tmp_path / "t")
    assert res["trace"]["steps"][1]["refused"] is True
    assert len(list((qd / "pending").glob("*.json"))) == 1 and not wd.exists()


def test_cli_end_to_end_and_new_note_is_searchable(tmp_path, capsys):
    qd, wd = dirs(tmp_path)
    d = propose(C, SUMMARY, TODAY, qd)
    cli(["list", "--queue", str(qd)])
    assert d in capsys.readouterr().out
    with pytest.raises(SystemExit):
        cli(["approve", d, "--queue", str(qd)])  # wiki-dir missing: refused, nothing moved
    assert (qd / "pending" / f"{d}.json").exists()
    import shutil
    shutil.copytree(NOTES, wd)  # realistic corpus size: search scores depend on how many notes exist
    cli(["approve", d, "--queue", str(qd), "--wiki-dir", str(wd)])
    assert Wiki(wd).search("treasury analytics payments risk")[0]["id"].startswith("contact-dana-reyes")


def test_empty_summary_rejected(tmp_path):
    with pytest.raises(ValueError):
        propose(C, "  ", TODAY, tmp_path)
