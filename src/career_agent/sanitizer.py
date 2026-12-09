"""Rule-based sanitizer: strips direct identifiers before any text leaves the machine.
Names (and, for real runs, company names) are replaced using a supplied list (from the contact table), plus patterns for
emails, phones and LinkedIn URLs. It is a floor, not a guarantee: real runs are also traced locally only."""
import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
LINKEDIN = re.compile(r"(?:https?://)?(?:[\w]+\.)?linkedin\.com/\S+", re.I)
PHONE = re.compile(r"(?<!\w)(?:\+?\d{1,2}[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]?\d{3}[\s.-]?\d{4}(?!\w)")


PHONE7 = re.compile(r"(?<!\d)\d{3}[-.]\d{4}(?!\d)")


def sanitize(text: str, names: list[str] | None = None) -> str:
    out = LINKEDIN.sub("[LINKEDIN]", text)
    out = EMAIL.sub("[EMAIL]", out)
    out = PHONE.sub("[PHONE]", out)
    out = PHONE7.sub("[PHONE]", out)
    # longest first so "Jane Doe" is replaced before "Jane"
    for i, name in enumerate(sorted({n for n in (names or []) if n.strip()}, key=len, reverse=True)):
        for part in [name] + [p for p in re.split(r"[\s-]+", name) if len(p) > 2]:
            out = re.sub(rf"\b{re.escape(part)}\b", "[NAME]", out, flags=re.I)
    return out
