"""Approval queue. The agent can only add to pending/. Approving or rejecting is a human action
(see approve/reject below) and is deliberately NOT in the agent's tool allowlist."""
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DIR = Path("queue")


def save_draft(kind: str, contact_id: str, text: str, queue_dir: Path = DEFAULT_DIR, extra: dict | None = None) -> str:
    if not text or not text.strip():
        raise ValueError("draft text is empty")
    draft_id = uuid.uuid4().hex[:8]
    path = Path(queue_dir) / "pending" / f"{draft_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "id": draft_id, "kind": kind, "contact_id": contact_id, "text": text,
        "created": datetime.now(timezone.utc).isoformat(), "status": "pending", **(extra or {}),
    }, indent=2))
    return draft_id


def _move(draft_id: str, dest: str, queue_dir: Path) -> Path:
    src = Path(queue_dir) / "pending" / f"{draft_id}.json"
    if not src.exists():
        raise FileNotFoundError(f"no pending draft {draft_id}")
    out = Path(queue_dir) / dest / src.name
    out.parent.mkdir(parents=True, exist_ok=True)
    data = json.loads(src.read_text())
    data["status"] = dest
    out.write_text(json.dumps(data, indent=2))
    src.unlink()
    return out


def approve(draft_id: str, queue_dir: Path = DEFAULT_DIR) -> Path:
    return _move(draft_id, "approved", queue_dir)


def reject(draft_id: str, queue_dir: Path = DEFAULT_DIR) -> Path:
    return _move(draft_id, "rejected", queue_dir)
