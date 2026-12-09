"""Run the grounding cases. Usage: python evals/run_evals.py [--llm reference|claude] [--trials N]
Writes evals/results/<llm>_<timestamp>.json. Traces go to traces/synthetic/. A case passes only if ALL trials pass."""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from career_agent.evalkit import run_cases  # noqa: E402
from career_agent.wiki import Wiki  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", default="reference", choices=["reference", "claude"])
    ap.add_argument("--trials", type=int, default=1)
    args = ap.parse_args()
    if args.llm == "claude":
        from career_agent.claude_llm import make_claude_llm
        llm = make_claude_llm()
    else:
        from career_agent.reference_llm import reference_llm as llm
    cases = yaml.safe_load((ROOT / "evals/grounding_cases.yaml").read_text())
    rows = run_cases(cases, llm, Wiki(ROOT / "data/synthetic/wiki_notes"), ROOT / "traces/synthetic", args.trials,
                     progress=lambda i, t, n: print(f"running {i} trial {t}/{n}", file=sys.stderr, flush=True))
    for r in rows:
        bad = next((x["why"] for x in r["results"] if not x["pass"]), "")
        print(f"{r['id']:<4} {r['passes']}/{r['trials']} {'PASS' if r['passes'] == r['trials'] else 'FAIL'}  {r['kind']:<9} {r['topic'][:48]:<48} {bad}")
    full = sum(r["passes"] == r["trials"] for r in rows)
    trials_ok = sum(r["passes"] for r in rows)
    print(f"\n{full}/{len(rows)} cases passed all trials; {trials_ok}/{sum(r['trials'] for r in rows)} trials passed (llm={args.llm})")
    res = ROOT / "evals/results"
    res.mkdir(exist_ok=True)
    (res / f"{args.llm}_{datetime.now():%Y%m%d_%H%M%S}.json").write_text(json.dumps(
        {"llm": args.llm, "trials": args.trials, "cases_passed": full, "cases": len(rows), "rows": rows}, indent=2))
    sys.exit(0 if full == len(rows) else 1)


if __name__ == "__main__":
    main()
