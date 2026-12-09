"""Bounded agent loop. The LLM is a callable: it gets the message history and returns either
{"tool": name, "args": {...}} or {"final": text}. Code enforces the allowlist, step limit and tracing."""
import json
from datetime import date, datetime, timezone
from pathlib import Path

from . import queue as q
from .followup import Contact, evaluate, list_due_followups
from . import wiki_updates
from .suggestions import Targets, suggest

MAX_STEPS = 6


class AgentError(Exception):
    pass


def build_tools(contacts: list[Contact], today: date, queue_dir: Path, search_wiki=None, targets: Targets | None = None):
    by_id = {c.id: c for c in contacts}

    def _list_due():
        return [{"id": r.contact.id, "name": r.contact.name, "reason": r.reason, "overdue_days": r.overdue_days}
                for r in list_due_followups(contacts, today)]

    def _get_contact(contact_id):
        c = by_id.get(contact_id)
        if not c:
            return {"error": f"unknown contact {contact_id}"}
        r = evaluate(c, today)
        return {"id": c.id, "name": c.name, "priority": c.priority, "due": r.due, "reason": r.reason}

    def _search_wiki(query):
        return search_wiki(query) if search_wiki else []

    def _save_draft(kind, contact_id, text):
        return {"draft_id": q.save_draft(kind, contact_id, text, queue_dir), "status": "pending"}

    def _propose_wiki_update(contact_id, summary):
        c = by_id.get(contact_id)
        if not c:
            return {"error": f"unknown contact {contact_id}"}
        return {"draft_id": wiki_updates.propose(c, summary, today, queue_dir), "status": "pending"}

    def _suggest_connections(k=3):
        if targets is None:
            return {"error": "no target roles or companies configured"}
        return [{"id": r.contact.id, "name": r.contact.name, "score": r.score, "reasons": r.reasons}
                for r in suggest(contacts, targets, today, int(k))]

    # The allowlist. approve/reject/send are intentionally absent.
    return {"list_due_followups": _list_due, "get_contact": _get_contact,
            "search_wiki": _search_wiki, "save_draft": _save_draft,
            "propose_wiki_update": _propose_wiki_update,
            "suggest_connections": _suggest_connections}


def run_agent(llm, task: str, tools: dict, trace_dir: Path, max_steps: int = MAX_STEPS) -> dict:
    messages = [{"role": "user", "content": task}]
    trace = {"started": datetime.now(timezone.utc).isoformat(), "task": task, "steps": [], "outcome": None}
    final = None
    try:
        for step in range(max_steps):
            action = llm(messages)
            if "final" in action:
                final = action["final"]
                trace["outcome"] = "final"
                break
            name, args = action.get("tool"), action.get("args", {})
            if name not in tools:
                result = {"error": f"tool '{name}' is not allowed"}
                trace["steps"].append({"step": step, "tool": name, "args": args, "result": result, "refused": True})
            else:
                try:
                    result = tools[name](**args)
                except Exception as e:  # tool errors go back to the model, not up the stack
                    result = {"error": str(e)}
                trace["steps"].append({"step": step, "tool": name, "args": args, "result": result})
            messages.append({"role": "tool", "name": name, "content": json.dumps(result)})
        else:
            trace["outcome"] = "step_limit"
            raise AgentError(f"stopped after {max_steps} steps")
    finally:
        trace["final"] = final
        Path(trace_dir).mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
        (Path(trace_dir) / f"run_{stamp}.json").write_text(json.dumps(trace, indent=2))
    return {"final": final, "trace": trace}


def trace_dir_for(mode: str) -> Path:
    """'synthetic' traces are committed as evidence; 'real' traces are git-ignored (traces/real/)."""
    if mode not in ("synthetic", "real"):
        raise ValueError("mode must be 'synthetic' or 'real'")
    return Path("traces") / ("real" if mode == "real" else "synthetic")
