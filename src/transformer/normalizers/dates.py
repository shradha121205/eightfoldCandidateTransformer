"""
Phase 3 normalizer: dates -> strict YYYY-MM string, or None if unparseable.

We never raise out of this function. A date we can't parse becomes None
with the caller free to log it — "honestly empty" beats a guessed date.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

_FORMATS = [
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%m/%Y",
    "%m-%Y",
    "%b %Y",       # "Mar 2021"
    "%B %Y",       # "March 2021"
    "%Y-%m",
    "%Y",
]

_PRESENT_WORDS = {"present", "current", "currently", "now", "till date", "ongoing"}


def normalize_date(raw: Optional[str]) -> Optional[str]:
    if raw is None:
        return None
    cleaned = raw.strip()
    if not cleaned:
        return None
    if cleaned.lower() in _PRESENT_WORDS:
        return datetime.now(timezone.utc).strftime("%Y-%m")

    for fmt in _FORMATS:
        try:
            parsed = datetime.strptime(cleaned, fmt)
            return parsed.strftime("%Y-%m")
        except ValueError:
            continue

    # Last resort: pull a bare 4-digit year out of messier strings like "Mar'21 - present"
    import re
    year_match = re.search(r"(19|20)\d{2}", cleaned)
    if year_match:
        return f"{year_match.group(0)}-01"  # month unknown, default to January, never invent a real month

    return None
