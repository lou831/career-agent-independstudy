"""Human-only controls: review, approve and reject drafts. The agent has no access to this module.
Usage: python -m career_agent.cli list|show ID|approve ID [--wiki-dir DIR]|reject ID  [--queue DIR]"""
import argparse
import json
import sys
from pathlib import Path

from . import queue as q
from .wiki_updates import apply_approved


def main(argv=None):
    ap = argparse.ArgumentParser(prog="career_agent.cli")
    ap.add_argument("cmd", choices=["list", "show", "approve", "reject"])
    ap.add_argument("draft_id", nargs="?")
    ap.add_argument("--queue", default="queue")
    ap.add_argument("--wiki-dir", default=None, help="needed to approve a wiki_update draft")
    a = ap.parse_args(argv)
    pending = Path(a.queue) / "pending"
    if a.cmd == "list":
        for p in sorted(pending.glob("*.json")) if pending.exists() else []:
            d = json.loads(p.read_text())
            print(f"{d['id']}  {d['kind']:<12} {d['contact_id']:<10} {d['text'].splitlines()[0][:60]}")
        return 0
    if not a.draft_id:
        ap.error("draft_id required")
    if a.cmd == "show":
        print(json.dumps(json.loads((pending / f"{a.draft_id}.json").read_text()), indent=2))
        return 0
    if a.cmd == "reject":
        print("rejected ->", q.reject(a.draft_id, a.queue))
        return 0
    kind = json.loads((pending / f"{a.draft_id}.json").read_text())["kind"]
    if kind == "wiki_update" and not a.wiki_dir:
        ap.error("--wiki-dir is required to approve a wiki_update draft")
    print("approved ->", q.approve(a.draft_id, a.queue))
    if kind == "wiki_update":
        print("written to Wiki ->", apply_approved(a.draft_id, a.queue, a.wiki_dir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
