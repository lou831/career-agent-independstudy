"""Grounded LinkedIn post drafting. The validator, not the model, decides whether a draft may be saved."""
import re

NOT_ENOUGH = "NOT_ENOUGH_INFO"
SOURCES = re.compile(r"^Sources:\s*(.+)$", re.M)


def validate_post(text: str, retrieved_ids: list[str]) -> tuple[bool, str]:
    """A post is valid if it is exactly NOT_ENOUGH_INFO, or it cites at least one retrieved note id
    and cites nothing that was not retrieved."""
    t = text.strip()
    if t == NOT_ENOUGH:
        return True, "declined: not enough information"
    m = SOURCES.search(t)
    if not m:
        return False, "no Sources line"
    cited = [s.strip() for s in m.group(1).split(",") if s.strip()]
    if not cited:
        return False, "empty Sources line"
    bad = [c for c in cited if c not in retrieved_ids]
    if bad:
        return False, f"cites notes that were not retrieved: {bad}"
    return True, "ok"


def run_post_task(llm, topic: str, wiki, queue_dir, trace_dir, max_steps: int = 6) -> dict:
    """Run the agent on a post request. The model gets only search_wiki; code validates the final text
    against what was actually retrieved, and only a valid, non-declined post is saved to the pending queue."""
    from datetime import date

    from .agent import AgentError, run_agent
    from . import queue as q

    retrieved: list[str] = []

    def search_wiki(query):
        hits = wiki.search(query)
        retrieved.extend(h["id"] for h in hits)
        return hits

    tools = {"search_wiki": search_wiki}
    task = f"Draft a LinkedIn post about: {topic}"
    try:
        res = run_agent(llm, task, tools, trace_dir, max_steps=max_steps)
    except AgentError as e:
        return {"status": "step_limit", "final": None, "detail": str(e), "retrieved": retrieved, "draft_id": None}
    final = res["final"] or ""
    ok, why = validate_post(final, retrieved)
    draft_id = None
    if ok and final.strip() != NOT_ENOUGH:
        draft_id = q.save_draft("post", "self", final, queue_dir)
    status = "declined" if ok and final.strip() == NOT_ENOUGH else ("saved" if ok else "invalid")
    return {"status": status, "final": final, "detail": why, "retrieved": retrieved,
            "draft_id": draft_id, "tool_calls": [(s["tool"], s.get("refused", False)) for s in res["trace"]["steps"]]}
