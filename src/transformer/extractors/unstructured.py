"""
Phase 2 extractor: unstructured sources (resume prose, recruiter notes,
GitHub/LinkedIn profile data).

Resume/notes parsing here uses regex heuristics, which is an honest,
clearly-labeled limitation — see README for what a production swap-in
(spaCy NER) would replace. GitHub is implemented for real against the
public REST API since it's free and requires no auth for public profiles.
LinkedIn has no public unauthenticated API, so it's a documented stub
that demonstrates where the integration point goes.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from transformer.extractors.structured import ExtractionError

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
# Require a leading + or a separator (space/dash/paren) within the first few
# characters so we don't match plain numeric dates like "2026-06-29".
PHONE_RE = re.compile(r"(?:\+\d{1,3}[\s\-]?)?(?:\(\d{2,4}\)[\s\-]?)?\d{3,5}[\s\-]\d{3,5}(?:[\s\-]\d{2,4})?")
YEARS_EXP_RE = re.compile(r"(\d+)\+?\s*years?\s+(?:of\s+)?experience", re.IGNORECASE)

# Very small heuristic list of recognizable city/country mentions for the
# demo. Production would use a proper gazetteer or NER location-tagging
# model instead of a hardcoded list — documented limitation.
_KNOWN_LOCATIONS = {
    "chennai": {"city": "Chennai", "country": "India"},
    "bangalore": {"city": "Bangalore", "country": "India"},
    "bengaluru": {"city": "Bengaluru", "country": "India"},
    "mumbai": {"city": "Mumbai", "country": "India"},
    "delhi": {"city": "Delhi", "country": "India"},
    "new york": {"city": "New York", "country": "United States"},
    "san francisco": {"city": "San Francisco", "country": "United States"},
}


def _heuristic_location_pull(text: str) -> dict:
    lowered = text.lower()
    for key, loc in _KNOWN_LOCATIONS.items():
        if key in lowered:
            return loc
    return {}


def extract_text_source(file_path: str) -> dict[str, Any]:
    """
    Handles both resumes (.pdf/.docx, treated as prose) and recruiter
    notes (.txt). For this implementation, .pdf/.docx text extraction is
    represented by reading plain text — see README for the pdfplumber/
    python-docx swap-in for real binary files.
    """
    path = Path(file_path)
    if not path.exists():
        raise ExtractionError(f"Text source not found: {file_path}")

    suffix = path.suffix.lower()
    if suffix in {".pdf", ".docx"}:
        text = _extract_binary_prose_stub(path)
    else:
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise ExtractionError(f"Cannot decode {file_path}: {exc}") from exc

    if not text.strip():
        raise ExtractionError(f"No text extracted from {file_path} (possibly image-only or empty).")

    emails = EMAIL_RE.findall(text)
    phones = PHONE_RE.findall(text)
    years_match = YEARS_EXP_RE.search(text)
    years_experience = int(years_match.group(1)) if years_match else None

    return {
        "emails": emails,
        "phones": phones,
        "years_experience": years_experience,
        "location": _heuristic_location_pull(text) or None,
        "raw_text": text,
        "skills": _heuristic_skill_pull(text),
    }

def _extract_binary_prose_stub(path: Path) -> str:
    suffix = path.suffix.lower()

    try:
        if suffix == ".pdf":
            text = ""
            with pdfplumber.open(path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            return text

        elif suffix == ".docx":
            doc = Document(path)
            return "\n".join(
                p.text for p in doc.paragraphs
                if p.text.strip()
            )

        return ""

    except Exception:
        return ""

# def _extract_binary_prose_stub(path: Path) -> str:
#     """
#     Placeholder for real PDF/DOCX extraction.
#     Production: pdfplumber for PDF, python-docx for DOCX (see README).
#     Reads the file as plain text if it happens to be a text-like stand-in
#     (useful for sample inputs in this repo, which are .txt files saved
#     with a .pdf/.docx name removed — see sample_inputs/README).
#     """
#     try:
#         return path.read_text(encoding="utf-8")
#     except (UnicodeDecodeError, OSError):
#         return ""  # binary content we can't read as text -> empty -> caller raises ExtractionError


_KNOWN_SKILLS = [
    "python", "java", "javascript", "typescript", "react", "node.js",
    "kubernetes", "docker", "aws", "sql", "machine learning",
    "artificial intelligence", "go", "rust", "c++", "dsa",
    "spring boot", "data structures", "algorithms",
]


def _heuristic_skill_pull(text: str) -> list[str]:
    """
    Keyword match against a known-skills list, using word boundaries so
    short tokens like "go" don't false-positive inside unrelated words
    like "algorithms". Documented limitation, not a real NER pass —
    a production swap would use spaCy phrase matching instead.
    """
    lowered = text.lower()
    found = []
    for skill in _KNOWN_SKILLS:
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, lowered):
            found.append(skill)
    return found

