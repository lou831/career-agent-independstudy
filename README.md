# Career Agent

A small AI agent that helps with my internship and job search networking. Built for the Applied Agentic AI Independent Study (Haas, faculty sponsor Professor Alexandre Mas), extending my MBA 290T Assignment 1 (networking tracker) and Assignment 4 (personal Wiki).

## What it does

- Flags which contacts are due for a follow-up, using rules in code.
- Drafts LinkedIn posts grounded in notes from a Wiki, and says "not enough information" when the notes do not cover something.
- Sends nothing. The agent has no send tool; drafts go to an approval queue that only I can release.

## Design

Code is the skeleton and the LLM is the spark: rules live in code, and the LLM handles only drafting.

- Tools: `list_due_followups`, `get_contact`, `search_wiki`, `save_draft`
- Controls in code: tool allowlist, step limit, approval queue, a saved trace for every run
- Privacy layer in code: a sanitizer between local real data and the cloud model

## Data and privacy (hybrid design)

All tests and evals use **synthetic** contacts and a **synthetic** Wiki in `data/synthetic/`. No real personal data is committed to this repo.

The intended design for real data is a hybrid, and only part of it is built:

1. **Local (planned, not built):** a local model (Gemma, from my Assignment 4 Wiki) would read real files and pull out the facts needed.
2. **Sanitize, then cloud (built):** a rule-based sanitizer in code strips names, emails, phone numbers, and other identifiers. Only sanitized text would go to Claude through the API for drafting.

What exists today: the sanitizer (unit-tested on synthetic data, with known leaks recorded in `docs/failure_log.md` F5), git-ignored `real/` and `traces/real/` folders, and a LinkedIn importer that was checked on my real export (aggregate counts only, `docs/real_data_check.md`). The agent itself has only been run on synthetic data.

Contacts are loaded from CSV files. The agent is not connected to the Assignment 1 tracker database.

## Layout

| Folder | Purpose |
| --- | --- |
| `src/` | Agent code: rules, tools, agent loop, approval queue |
| `tests/` | Unit tests (follow-up rules, allowlist, step limit) |
| `data/synthetic/` | Synthetic contacts and the synthetic Wiki notes |
| `evals/` | Eval prompts, results, and the failure log |
| `traces/` | One saved trace per run |
| `queue/` | Approval queue for drafts |
| `docs/` | Delivery note, evidence summary, failure log |

## Status

Built and tested: connection suggestions (rule-based, 6 labeled cases), Wiki update proposals (approve-then-apply CLI), LinkedIn CSV importer (synthetic sample only so far), follow-up rule, approval queue, tool allowlist, step limit, traces, sanitizer, synthetic Wiki and search, grounded post pipeline with validator, grounding evals.

Run tests: `pip install -r requirements.txt && python -m pytest -q`
Run evals: `python evals/run_evals.py --llm reference` (offline) or `--llm claude` (needs `ANTHROPIC_API_KEY`).

Evidence: 25 grounding/injection cases run 3 times each against real Claude: 25/25 cases, 75/75 trials passed (after one prompt fix; see docs/failure_log.md F6, F7).

Deliverables: `docs/DELIVERY_NOTE.md`, `HOURS_LOG.md`, `docs/evidence_summary.md`, `docs/failure_log.md`.
