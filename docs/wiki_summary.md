# Personal Wiki: aggregate evidence

The personal LLM Wiki described in the delivery note is not in this repo, because it is built from my own emails and Google Drive files. This page records counts and structure only. It contains no note text, source text, or names. I ran the counts on Dec 8, 2026.

| Item | Value |
|---|---|
| Wiki notes | 73 (concepts 33, projects 38, entities 1, synthesis 1) |
| Source files in the raw folder | 26 (25 markdown, 1 JSON; two macOS system files excluded) |
| Reusable skill playbooks | 19 (for example `case-interview-method`, `resume-system`, `warm-referral-playbook`, `mcs-technoeconomic-playbook`) |
| Git commits | 74, from Nov 12 to Dec 5, 2026 |
| Control files | `CLAUDE.md` (33 lines, instructions to Claude), `index.md` (116 lines), `log.md` (158 lines), `hot.md` (28 lines) |

## Ingestion policy and maintenance

`CLAUDE.md` contains the ingestion policy: include files related to my career, and do not include personal or sensitive information. I reviewed what was ingested for accuracy. I built the Wiki starting in mid-November and kept updating it through Dec 5, 2026 (the date of the last commit).

The 26 source files in the raw folder bundle about 170 Berkeley email threads (plus subject-line scans of about 700 more), about 70 Google Drive documents, 23 local resume and job-search files, 78 claude.ai chats, 11 Claude Code session and memory files, and 11 LinkedIn profile files.

## Structure

Top-level folders: `_raw` (sources), `_staging`, `_archives`, `_meta`, `concepts`, `projects`, `entities`, `journal`, `references`, `synthesis`, `skills`. The layout follows the pattern of raw sources, a maintained wiki, and a schema file (`CLAUDE.md`), with an index and a running log.

## How it relates to this study

The agent in this repo is designed to retrieve from a Wiki like this one and draft posts grounded in its notes. For testing, the repo uses a synthetic 11-note Wiki, not this one, so no real notes were sent to a model or used in the evals.

## What this page does not show

Counts show scale, not quality. I have not included any note content, and I have not measured how accurate the notes are.
