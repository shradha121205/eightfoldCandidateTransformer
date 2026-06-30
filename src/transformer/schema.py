"""
Canonical data model.

Every leaf value in the candidate profile is wrapped in a FieldValue so we
never lose track of where a value came from or how much we trust it.
The CanonicalProfile dataclass mirrors the "Default output schema" table
in the problem statement field-for-field.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class SourceKind(str, Enum):
    """The two required groups, named exactly as the problem statement groups them."""
    RECRUITER_CSV = "recruiter_csv"        # structured
    ATS_JSON = "ats_json"                  # structured
    RESUME = "resume"                      # unstructured (PDF/DOCX prose)
    RECRUITER_NOTES = "recruiter_notes"    # unstructured (free text)
    UNKNOWN = "unknown"


# Trust ranking. Higher number = more trusted when timestamps are close.
# Recruiter notes outrank resumes because a human just typed them; ATS/CSV
# outrank prose extraction because they're machine-structured, not parsed text.
SOURCE_TRUST: dict[SourceKind, float] = {
    SourceKind.RECRUITER_NOTES: 0.95,
    SourceKind.ATS_JSON: 0.90,
    SourceKind.RECRUITER_CSV: 0.85,
    SourceKind.RESUME: 0.60,
    SourceKind.UNKNOWN: 0.20,
}


@dataclass
class FieldValue:
    """A single value plus where it came from, when, and how it was obtained."""
    value: Any
    source: SourceKind
    method: str                 # e.g. "direct_field", "regex_extract", "api_call"
    confidence: float           # 0.0-1.0, computed in confidence.py
    extracted_at: datetime
    conflicted_with: list[SourceKind] = field(default_factory=list)

    def to_provenance_entry(self, field_name: str) -> dict[str, Any]:
        return {
            "field": field_name,
            "source": self.source.value,
            "method": self.method,
        }


@dataclass
class SkillEntry:
    """Matches schema: skills: [{ name, confidence, sources[] }]"""
    name: str
    confidence: float
    sources: list[SourceKind] = field(default_factory=list)


@dataclass
class ExperienceEntry:
    """Matches schema: experience: [{ company, title, start, end, summary }]"""
    company: Optional[str] = None
    title: Optional[str] = None
    start: Optional[str] = None     # YYYY-MM
    end: Optional[str] = None       # YYYY-MM or None (current role)
    summary: Optional[str] = None
    overlap_flag: bool = False      # internal: True if dates clash with another entry


@dataclass
class EducationEntry:
    """Matches schema: education: [{ institution, degree, field, end_year }]"""
    institution: Optional[str] = None
    degree: Optional[str] = None
    field_of_study: Optional[str] = None
    end_year: Optional[int] = None


@dataclass
class LocationInfo:
    """Matches schema: location: { city, region, country }"""
    city: Optional[FieldValue] = None
    region: Optional[FieldValue] = None
    country: Optional[FieldValue] = None  # ISO-3166 alpha-2


@dataclass
class LinksInfo:
    """Matches schema: links: { linkedin, github, portfolio, other[] }"""
    linkedin: Optional[str] = None
    github: Optional[str] = None
    portfolio: Optional[str] = None
    other: list[str] = field(default_factory=list)


@dataclass
class CanonicalProfile:
    """
    The single trustworthy record for one candidate.
    Field names below are exactly the spec's default output schema table.
    """
    candidate_id: str
    full_name: Optional[FieldValue] = None
    emails: list[FieldValue] = field(default_factory=list)
    phones: list[FieldValue] = field(default_factory=list)
    location: LocationInfo = field(default_factory=LocationInfo)
    links: LinksInfo = field(default_factory=LinksInfo)
    headline: Optional[FieldValue] = None
    years_experience: Optional[FieldValue] = None
    skills: list[SkillEntry] = field(default_factory=list)
    experience: list[ExperienceEntry] = field(default_factory=list)
    education: list[EducationEntry] = field(default_factory=list)
    overall_confidence: float = 0.0
    provenance: list[dict[str, Any]] = field(default_factory=list)

    # internal bookkeeping, not part of the public schema but needed for
    # provenance/debugging — excluded from output unless explicitly requested
    _raw_field_meta: dict[str, FieldValue] = field(default_factory=dict, repr=False)
