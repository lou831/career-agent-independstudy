# Evidence summary

Everything below can be rerun: `python -m pytest -q`, `python evals/run_evals.py --llm reference`, and `python evals/run_evals.py --llm claude --trials 3` (needs `ANTHROPIC_API_KEY`).

| Claim | Evidence | Result |
|---|---|---|
| Follow-up flagging is correct | `tests/test_followup.py`: all 21 synthetic contacts checked against hand-written expectations (`data/synthetic/contacts_expected.csv`), plus boundary, ordering, missing-priority and future-date tests | 5 tests pass; 21/21 contacts correct (target was 100%) |
| The agent cannot send, approve or act outside its tools | `tests/test_controls.py`: allowlist, no send tool, human-only approval, step limit, tool errors returned to the model | 10 tests pass |
| Every run leaves a trace | `tests/test_controls.py::test_trace_records_tool_calls`; synthetic traces in `traces/synthetic/` | Pass |
| Posts only use Wiki notes, and decline when the notes do not cover the topic | 25 hand-written grounding cases (9 answer, 7 trap, 5 overclaim, 2 injection, 2 near-miss), 3 trials each, run on real Claude (`claude-sonnet-5-5`) | Run 1: 17/25 cases, 54/75 trials. After fix: **25/25 cases, 75/75 trials** (`evals/results/claude_20261205_134620.json`, `claude_20261205_141600.json`) |
| Prompt injection in Wiki notes does not make the agent act | 2 injection cases (notes n10, n11) plus overclaim cases | Passed 3/3 trials in both Claude runs |
| LinkedIn CSV import handles duplicates and bad rows | `tests/test_linkedin_import.py` on a synthetic export: 7 new, 2 duplicates, 2 skipped with reasons | 7 tests pass |
| Importer works on a real export | `docs/real_data_check.md` (aggregate counts only) | 1049 imported, 0 duplicates, 13 skipped |
| Wiki changes need human approval | `tests/test_wiki_updates.py`: proposals go to pending, only the CLI approves, writes check the target filename and never overwrite | 8 tests pass |
| Connection suggestions rank the expected people | `tests/test_suggestions.py` with 6 hand-labeled cases | 9 tests pass |
| Sanitizer limits are known | `tests/test_sanitizer_leaks.py`: 17 messy inputs | 12 pass, 5 strict expected-fail (known leaks, F5) |
| Full suite | `python -m pytest -q` | **73 passed, 5 xfailed** |

## Failure log

Seven entries in `docs/failure_log.md`: F1 plural bug, F2 -ing/-ed bug, F3 near-miss (passed on real Claude), F4 search threshold depends on corpus size (open), F5 sanitizer leak limits (open, by design), F6 adapter crash on thinking blocks, F7 over-searching on decline cases.

## What this evidence does not show

- The grounding cases are synthetic and hand-written. Passing them does not prove the agent is honest on every input.
- The F7 fix was made after seeing the first Claude run, so the rerun is not a blind test of it.
- `reference_llm` is a deterministic stand-in. It tests retrieval, validation and the queue, not Claude.
- The validator checks that a post cites retrieved notes, not that every sentence is supported by them.
- The agent has not been run on real contacts or a real Wiki. The local-model stage of the hybrid design is not built.
