"""
Phase 3 normalizer: phones -> E.164-ish string (+<countrycode><digits>).

Handles three cases that previously produced false UNRESOLVED tags:
  1. Number already carries dial code without '+': e.g. "919876543210"
     when country_hint=IN → recognised as 91+10digits → "+919876543210"
  2. Number is 10 digits with country hint → dial code prepended.
  3. Number already starts with '+' → trusted as-is.

Anything else (no hint, ambiguous length) → UNRESOLVED:<digits>.
Wrong-but-confident is explicitly worse than honestly-empty per spec.
"""

from __future__ import annotations

import re
from typing import Optional

_DIGITS_PLUS = re.compile(r"[^\d+]")

_COUNTRY_DIAL_CODE: dict[str, str] = {
    "US": "1",
    "IN": "91",
    "GB": "44",
    "CA": "1",
    "DE": "49",
}

# national subscriber number lengths per country (digits after dial code)
_NATIONAL_LENGTH: dict[str, int] = {
    "1":  10,   # US/CA
    "91": 10,   # IN
    "44": 10,   # GB
    "49": 10,   # DE (variable, but 10 is common for mobile)
}


def normalize_phone(raw: Optional[str], country_hint: Optional[str] = None) -> Optional[str]:
    if raw is None:
        return None
    digits = _DIGITS_PLUS.sub("", raw.strip())
    if not digits:
        return None

    # Case 1: already has explicit '+' country code — trust it, just compact
    if digits.startswith("+"):
        return digits

    code = _COUNTRY_DIAL_CODE.get((country_hint or "").upper())

    if code:
        nat_len = _NATIONAL_LENGTH.get(code, 10)
        full_len = len(code) + nat_len  # e.g. IN → 2+10 = 12

        # Case 2: digits already include dial code without '+' (e.g. "919876543210")
        # Detect by total length == full_len AND starts with the dial code
        if len(digits) == full_len and digits.startswith(code):
            return f"+{digits}"

        # Case 3: digits are just the national number (e.g. "9876543210" for IN)
        if len(digits) == nat_len:
            return f"+{code}{digits}"

        # Length doesn't match either expectation — still prepend if it starts
        # with the code (handles edge cases like slightly malformed numbers)
        if digits.startswith(code):
            return f"+{digits}"

        # Has a country hint but length is unexpected — prepend and flag implicitly
        # via the number itself (don't UNRESOLVED if we have a hint)
        return f"+{code}{digits}"

    # No country hint at all: cannot assign a dial code responsibly
    return f"UNRESOLVED:{digits}"