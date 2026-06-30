"""
Phase 5: CONFIDENCE

Confidence = source trust * freshness * completeness.
This is intentionally a simple, explainable formula — not a black box —
because the problem statement explicitly values honest-empty over
confident-but-wrong, which means every score must be defensible in plain
English, not just a number.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional, TYPE_CHECKING

from transformer.schema import SourceKind, SOURCE_TRUST

if TYPE_CHECKING:
    from transformer.schema import CanonicalProfile


def field_confidence(
    value: Any,
    source: SourceKind,
    extracted_at: datetime,
    max_age_days: int = 365,
) -> float:
    if value is None or value == "" or value == []:
        return 0.0

    base = SOURCE_TRUST.get(source, 0.2)

    now = datetime.now(timezone.utc)
    extracted_at_utc = extracted_at if extracted_at.tzinfo else extracted_at.replace(tzinfo=timezone.utc)
    age_days = max(0, (now - extracted_at_utc).days)
    freshness = max(0.5, 1.0 - (age_days / max_age_days))

    return round(base * freshness, 3)


def overall_confidence(field_confidences: list[float], required_count: int) -> float:
    """
    Weighted average across the fields actually populated, but penalized
    for required fields that are entirely missing (treated as 0.0).
    `required_count` lets the caller include zero-score slots for gaps.
    """
    padded = field_confidences + [0.0] * max(0, required_count - len(field_confidences))
    if not padded:
        return 0.0
    return round(sum(padded) / len(padded), 3)


# Which CanonicalProfile fields count toward overall_confidence.
# Centralized here (not scattered in pipeline.py) so the "what counts as
# a required field" decision lives next to the confidence math it feeds.
REQUIRED_PROFILE_FIELDS = 4  # full_name, emails, phones, location.country


def compute_profile_confidence(profile: CanonicalProfile) -> float:
    """
    Phase 5 entry point: derives the profile's overall_confidence from
    its populated fields. This is the single call pipeline.py should make
    for this phase — keeps field-selection logic out of the orchestrator.
    """
    field_confs: list[float] = []
    if profile.full_name:
        field_confs.append(profile.full_name.confidence)
    if profile.emails:
        field_confs.append(max(e.confidence for e in profile.emails))
    if profile.phones:
        field_confs.append(max(p.confidence for p in profile.phones))
    if profile.location.country:
        field_confs.append(profile.location.country.confidence)
    return overall_confidence(field_confs, REQUIRED_PROFILE_FIELDS)
