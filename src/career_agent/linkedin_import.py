"""Import a LinkedIn Connections.csv export into Contacts.

ASSUMED FORMAT (from LinkedIn help pages, not yet checked against a real export): a few 'Notes:' lines,
then a header row with First Name, Last Name, URL, Email Address, Company, Position, Connected On, then data rows.
Dates look like '04 Dec 2026'. The importer finds the header row itself, so the preamble length does not matter.

Rules: never crash on a bad row (skip it and say why); never create duplicates (same LinkedIn URL, or same
name + company when there is no URL); re-importing the same file adds nothing. New contacts get priority 'low'
and no last_contacted, so a 400-person import stays quiet until you raise a priority.
"""
import csv
import hashlib
import io
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .followup import Contact

REQUIRED = ("First Name", "Last Name")


@dataclass
class ImportResult:
    new: list[Contact] = field(default_factory=list)
    duplicates: list[str] = field(default_factory=list)
    skipped: list[tuple[int, str]] = field(default_factory=list)  # (line number, reason)


def _norm_url(u: str) -> str:
    u = (u or "").strip().lower()
    u = re.sub(r"^https?://(www\.)?", "", u)
    return u.split("?")[0].rstrip("/")


def _key(name: str, company: str, url: str) -> str:
    return _norm_url(url) or f"{' '.join(name.lower().split())}|{' '.join(company.lower().split())}"


def _date(s: str):
    try:
        return datetime.strptime(s.strip(), "%d %b %Y").date()
    except ValueError:
        return None


def import_linkedin_csv(path, existing: list[Contact] | None = None) -> ImportResult:
    text = Path(path).read_text(encoding="utf-8-sig")
    lines = text.splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.lstrip().startswith("First Name")), None)
    if start is None:
        raise ValueError("no header row starting with 'First Name' found: is this a LinkedIn Connections.csv?")
    reader = csv.reader(io.StringIO("\n".join(lines[start:])))
    header = [h.strip() for h in next(reader)]
    idx = {h: i for i, h in enumerate(header)}
    missing = [h for h in REQUIRED if h not in idx]
    if missing:
        raise ValueError(f"missing required columns: {missing}")

    seen = {_key(c.name, c.company, c.url) for c in (existing or [])}
    res = ImportResult()

    def get(row, col):
        i = idx.get(col)
        return row[i].strip() if i is not None and i < len(row) else ""

    for offset, row in enumerate(reader, start=start + 2):
        if not any(cell.strip() for cell in row):
            continue
        if len(row) != len(header):
            res.skipped.append((offset, f"expected {len(header)} columns, got {len(row)}"))
            continue
        first, last = get(row, "First Name"), get(row, "Last Name")
        if not first and not last:
            res.skipped.append((offset, "no name"))
            continue
        name = f"{first} {last}".strip()
        company, url = get(row, "Company"), get(row, "URL")
        k = _key(name, company, url)
        if k in seen:
            res.duplicates.append(name)
            continue
        seen.add(k)
        res.new.append(Contact(
            id="li_" + hashlib.sha1(k.encode()).hexdigest()[:8], name=name, priority="low",
            company=company, url=url, position=get(row, "Position"), email=get(row, "Email Address"), connected_on=_date(get(row, "Connected On")),
        ))
    return res
