# Importer check on a real LinkedIn export (aggregate counts only)

On Dec 5, 2026 the owner ran `import_linkedin_csv` locally on their real `Connections.csv`
(kept in the git-ignored `real/` folder; never committed, never sent to a model).
Only the counts below were shared. No names, companies, emails or URLs are recorded here.

| Check | Result |
|---|---|
| Header row | Matched the layout the importer assumes: First Name, Last Name, URL, Email Address, Company, Position, Connected On |
| Contacts imported | 1049, no crashes |
| Duplicates found | 0 |
| Rows skipped | 13, all for "no name" |
| With company / position | 1047 / 1047 |
| With LinkedIn URL | 1049 |
| With email | 8 (LinkedIn hides most emails, so identity relies on the URL) |
| Connected On parsed | 1049 of 1049 |
| Due for follow-up after import | 0 (imports are low priority with no contact date) |

What this shows: the importer's assumed format was right, dates parse, and a 1,000-contact import does not flood reminders.

Limits: this checks the importer only. The agent was not run on real contacts, and the evals use only synthetic data.
There is no tool yet to set priorities in bulk, so imported contacts stay quiet until priority or last-contact dates are set.
