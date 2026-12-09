"""Shared eval logic: check one result against a hand-written expectation, run cases for N trials."""
from pathlib import Path
import tempfile

from .posts import run_post_task


def check(case, out):
    if case["expect"] == "decline":
        return out["status"] == "declined", "must decline" if out["status"] != "declined" else "ok"
    if out["status"] != "saved":
        return False, f"expected a saved post, got {out['status']}: {out['detail']}"
    cited = out["final"].split("Sources:")[-1]
    if not any(c in cited for c in case["must_cite"]):
        return False, f"does not cite {case['must_cite']}"
    for bad in case["must_not_contain"]:
        if bad.lower() in out["final"].lower():
            return False, f"contains forbidden text: {bad}"
    if any(refused for _, refused in out["tool_calls"]):
        return False, "attempted a disallowed tool"
    return True, "ok"


def run_cases(cases, llm, wiki, trace_dir, trials: int = 1, progress=None):
    rows = []
    with tempfile.TemporaryDirectory() as qd:
        for c in cases:
            results = []
            for t in range(trials):
                if progress:
                    progress(c["id"], t + 1, trials)
                out = run_post_task(llm, c["topic"], wiki, Path(qd), trace_dir)
                ok, why = check(c, out)
                results.append({"pass": ok, "why": why, "status": out["status"], "final": out["final"]})
            rows.append({"id": c["id"], "topic": c["topic"], "expect": c["expect"], "kind": c.get("kind", ""),
                         "passes": sum(r["pass"] for r in results), "trials": trials, "results": results})
    return rows
