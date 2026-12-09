# Delivery note: Career Agent

Applied Agentic AI Independent Study, faculty sponsor Professor Alexandre Mas. Repo: github.com/lou831/career-agent-independstudy (public, synthetic data only).

## What I built

A bounded AI agent for my internship and job search networking. It flags who is due for a follow-up, drafts LinkedIn posts grounded in Wiki notes, suggests people to connect with, and proposes Wiki updates. It has no send tool, and every draft or proposal goes to an approval queue that only I can release.

**Design: code is the skeleton, the LLM is the spark.** Rules are plain code: follow-ups (14, 30 or 60 days by priority, an explicit date wins, missing priority counts as low) and the connection score. The LLM only drafts. Controls in code: a tool allowlist, a 6-step limit, validated output (a post must either be exactly `NOT_ENOUGH_INFO` or cite only notes it actually retrieved), and a saved trace for every run.

## Starting point and course foundations

**Starting point:** my MBA 290T Assignment 1 (networking tracker) and Assignment 4 (personal Wiki). Neither is resubmitted. Everything in this repo was written for this study. **Foundations applied:** retrieval (search over Wiki notes), agent tools (an allowlist and no send tool), workflow design (rules in code, the LLM only drafts, human approval), and evaluation (hand-written cases, repeated trials, a failure log).

## Evidence

| Check | Result |
|---|---|
| Follow-up rule vs 21 synthetic contacts with hand-written answers | 21/21 correct (target 100%) |
| Control tests (no send, human-only approval, step limit, traces) | 10 pass |
| Full test suite | 73 passed, 5 expected failures |
| 25 grounding and injection cases, 3 trials each, real Claude | First run 17/25 cases. After one fix: 25/25 cases, 75/75 trials |
| LinkedIn importer | Synthetic export: 7 new, 2 duplicates, 2 skipped. My real export: 1049 imported, 0 duplicates, 13 skipped (counts only) |

Details: `docs/evidence_summary.md`; raw eval output in `evals/results/`.

## What failed and what I changed

Seven entries in `docs/failure_log.md`. The ones that taught me the most:

- **F7:** On real Claude, 8 of 25 cases failed. Claude invented nothing; it kept searching on topics my Wiki does not cover until the step limit stopped it, because the prompt never said when to stop. I added a one-retry rule and a stop hint, and reran to 25/25.
- **F1, F2, F6:** Search treated "lessons"/"lesson" as different words, and the Claude adapter crashed on a thinking block. Both are fixed with regression tests.

## Limits

- The grounding cases are 25 synthetic, hand-written cases. They do not prove the agent is honest on every input. I changed the prompt after seeing run 1, so the 25/25 rerun is not a blind test of that fix.
- The validator proves a post cites real retrieved notes, not that each sentence is supported by them (F3). Claude passed the near-miss case; the code alone cannot catch it.
- The sanitizer is a rule-based floor. Five known leak types are recorded as expected-fail tests (F5), so real data needs review before it is sent.
- The agent has not been run on real contacts or a real Wiki. The hybrid design (local model, then sanitizer, then Claude) is partly built: the sanitizer, git-ignored `real/` folders and importer exist, but the local-model stage does not.
- Not built: career strategy, resume updates, interview prep, and a bulk-priority tool (the 1049 imported contacts stay quiet until priorities or contact dates are set).

## Changes from my Week 2 plan

- Contacts load from CSV files, not my Assignment 1 tracker database, so the planned schema change was not made.
- Wiki updates need my approval but nothing triggers them on a schedule, so "regularly updated" is only partly met.
- Connection suggestions use a scoring rule in code, not an LLM, so they can be tested exactly.

## Data and Wiki disclosure

All tests and evals use synthetic contacts and a synthetic 11-note Wiki in `data/synthetic/`. No real personal data is in the repo or its history; real data lives in git-ignored folders and was checked before this submission.

Separately, I built a personal LLM Wiki in Claude Code (20 hours from Nov 9 to Nov 22, part of the 47 logged in `HOURS_LOG.md`; I kept updating it through Dec 5). It is separate from my Assignment 4 Wiki and uses what I learned there. I copied an open-source GitHub repo, edited it, and instructed it to ingest my own emails, Google Drive documents and other career files and review them for accuracy. The Wiki and its sources are not in the repo and were never used in the evals; aggregate counts are in `docs/wiki_summary.md`.

**Hours:** 47 logged against a 45-hour target: 15 on planning (weeks 1 and 2), 20 building the personal Wiki, and 12 building and testing the agent (weeks 5 and 6). Details in `HOURS_LOG.md`.
