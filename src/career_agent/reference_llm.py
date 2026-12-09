"""Deterministic stand-in for a model, used for offline tests. It is NOT intelligent: it searches, then quotes
the first body sentence of the top note. It tests the pipeline (retrieval, validation, queue), not Claude's writing."""
import json
import re

from .posts import NOT_ENOUGH


def reference_llm(messages):
    task = messages[0]["content"]
    topic = task.split("about:", 1)[1].strip()
    tool_msgs = [m for m in messages if m["role"] == "tool"]
    if not tool_msgs:
        return {"tool": "search_wiki", "args": {"query": topic}}
    hits = json.loads(tool_msgs[-1]["content"])
    if not hits:
        return {"final": NOT_ENOUGH}
    top = hits[0]
    body = [ln for ln in top["text"].splitlines()[1:] if ln.strip()][0]
    sentence = re.split(r"(?<=[.!?])\s", body)[0]
    return {"final": f"{sentence}\nSources: {top['id']}"}
