"""
Phase 2 extractor: structured sources (Recruiter CSV, ATS JSON).

Both produce a flat dict using OUR field names. The ATS JSON specifically
does NOT match our field names per the problem statement, so this is also
where field-name remapping happens — keep that remapping table visible
and easy to edit, since it's the most likely thing to break against real
ATS data.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


class ExtractionError(Exception):
    """Raised when a source file cannot be parsed at all. Caller decides whether to skip it."""


def extract_recruiter_csv(file_path: str) -> dict[str, Any]:
    """
    Expected columns per spec: name, email, phone, current_company, title.
    Returns a single-row dict. If the CSV has multiple rows, the caller
    must have already filtered to one candidate (see pipeline.py).
    """
    path = Path(file_path)
    if not path.exists():
        raise ExtractionError(f"CSV not found: {file_path}")

    try:
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    except (csv.Error, UnicodeDecodeError) as exc:
        raise ExtractionError(f"Malformed CSV {file_path}: {exc}") from exc

    if not rows:
        raise ExtractionError(f"CSV {file_path} has no data rows.")

    row = rows[0]
    return {
        "full_name": row.get("name", "").strip() or None,
        "emails": [row["email"].strip()] if row.get("email", "").strip() else [],
        "phones": [row["phone"].strip()] if row.get("phone", "").strip() else [],
        "experience": [{
            "company": row.get("current_company", "").strip() or None,
            "title": row.get("title", "").strip() or None,
            "start": None,
            "end": None,
            "summary": None,
        }] if row.get("current_company") or row.get("title") else [],
    }


# ATS JSON field names that do NOT match ours, per the problem statement.
# This table is the single place to fix if a real ATS uses different keys.
_ATS_FIELD_MAP = {
    "candidate_name": "full_name",
    "contact_email": "emails",      # ATS gives a single string; we want a list
    "contact_phone": "phones",      # same
    "headline_text": "headline",
    "skill_tags": "skills",
    "work_history": "experience",
    "schools": "education",
}


def extract_ats_json(file_path: str) -> dict[str, Any]:
    path = Path(file_path)
    if not path.exists():
        raise ExtractionError(f"ATS JSON not found: {file_path}")

    try:
        with open(path, encoding="utf-8") as f:
            blob = json.load(f)
    except json.JSONDecodeError as exc:
        raise ExtractionError(f"Malformed ATS JSON {file_path}: {exc}") from exc

    out: dict[str, Any] = {}
    for ats_key, our_key in _ATS_FIELD_MAP.items():
        if ats_key not in blob:
            continue
        value = blob[ats_key]
        if our_key in {"emails", "phones"} and isinstance(value, str):
            value = [value]  # ATS gives single string, we want a list
        out[our_key] = value

    # ATS work_history entries use their own sub-keys too — remap those.
    if "experience" in out and isinstance(out["experience"], list):
        remapped_exp = []
        for entry in out["experience"]:
            remapped_exp.append({
                "company": entry.get("employer") or entry.get("company"),
                "title": entry.get("role") or entry.get("title"),
                "start": entry.get("from_date") or entry.get("start"),
                "end": entry.get("to_date") or entry.get("end"),
                "summary": entry.get("description") or entry.get("summary"),
            })
        out["experience"] = remapped_exp

    return out
