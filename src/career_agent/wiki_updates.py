"""Wiki update proposals. The agent may only PROPOSE (writes to queue/pending/). A note reaches the Wiki only
when a human approves the draft AND runs apply_approved, which is not an agent tool."""
import json
import re
from datetime import date
from pathlib import Path

from . import queue as q
from .followup import Contact

SAFE_TARGET = re.compile(r"^[a-z0-9][a-z0-9-]*\.md$")


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "contact"


def propose(contact: Contact, summary: str, today: date, queue_dir) -> str:
    if not summary or not summary.strip():
        raise ValueError("summary is empty")
    target = f"contact-{_slug(contact.name)}-{today.isoformat()}.md"
    text = "\n".join([
        f"# Contact note: {contact.name} ({today.isoformat()})",
        f"Company: {contact.company}" if contact.company else "",
        f"Priority: {contact.priority or 'low'}",
        "", summary.strip(), "", "Source: networking tracker (proposed by agent, approved by owner)",
    ]).replace("\n\n\n", "\n\n")
    return q.save_draft("wiki_update", contact.id, text, queue_dir, extra={"target": target})


def apply_approved(draft_id: str, queue_dir, wiki_dir) -> Path:
    """Write an APPROVED wiki_update draft into the Wiki. Refuses anything else."""
    src = Path(queue_dir) / "approved" / f"{draft_id}.json"
    if not src.exists():
        raise FileNotFoundError(f"draft {draft_id} is not approved")
    d = json.loads(src.read_text())
    if d.get("kind") != "wiki_update":
        raise ValueError("not a wiki_update draft")
    target = d.get("target", "")
    if not SAFE_TARGET.match(target):
        raise ValueError(f"unsafe target filename: {target!r}")
    out = Path(wiki_dir) / target
    if out.exists():
        raise FileExistsError(f"{target} already exists; not overwriting")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(d["text"] + "\n", encoding="utf-8")
    return out
