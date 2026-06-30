"""
Phase 3 normalizer: countries -> ISO-3166 alpha-2.

Small lookup table for the demo. Production would swap this for the
`pycountry` library, which covers all ~250 countries plus historical aliases.
"""

from __future__ import annotations

from typing import Optional

_COUNTRY_TO_ISO2 = {
    "united states": "US", "usa": "US", "u.s.a.": "US", "us": "US",
    "india": "IN",
    "united kingdom": "GB", "uk": "GB", "great britain": "GB",
    "canada": "CA",
    "germany": "DE",
    "australia": "AU",
}


def normalize_country(raw: Optional[str]) -> Optional[str]:
    if raw is None:
        return None
    cleaned = raw.strip().lower()
    if not cleaned:
        return None
    if cleaned.upper() in {"US", "IN", "GB", "CA", "DE", "AU"} and len(cleaned) == 2:
        return cleaned.upper()
    return _COUNTRY_TO_ISO2.get(cleaned)  # None if unrecognized — never guess a code
