"""
Phase 6: PROJECT (configurable output engine)

Implements the exact config shape from the problem statement.
Also assembles three always-present output fields:
  - provenance:            [{field, source, method}] per the spec schema table
  - profile_completeness:  0.0-1.0, based on presence of 5 key fields
  - warnings:              list of human-readable data-quality notices

normalize: "best" (new tag)
  When a field spec declares normalize="best" and the source path refers to
  a list field (emails, phones), the projection layer picks the single
  highest-confidence FieldValue from the live profile rather than using a
  positional index. This means the output always shows the most-trusted /
  most-recent value, not just whichever source happened to be ingested first.
  If all FieldValues have equal confidence (single source), the first is
  returned — same result as emails[0], no regression.
"""

from __future__ import annotations

import re
from typing import Any, Optional

from transformer.schema import CanonicalProfile, FieldValue


class MissingRequiredFieldError(Exception):
    """Raised when on_missing == 'error' and a required field resolves to None."""


# ── "best" selection — works on raw FieldValue lists, not the plain dict ─────

# Maps the source-path prefix to the corresponding FieldValue list on the profile.
# Only list fields that carry FieldValue wrappers are eligible for "best" selection.
_BEST_ELIGIBLE: dict[str, str] = {
    "emails":  "emails",
    "phones":  "phones",
}

def _resolve_best(profile: CanonicalProfile, source_path: str) -> Optional[str]:
    """
    For a source_path like "emails[0]" or "emails", pick the FieldValue
    with the highest confidence from profile.emails and return its value.
    Falls back to None if the list is empty.
    """
    # strip any index suffix to get the base field name
    base = re.split(r"\[", source_path)[0]
    attr = _BEST_ELIGIBLE.get(base)
    if attr is None:
        return None  # "best" not supported for this field; caller falls through to normal path

    fv_list: list[FieldValue] = getattr(profile, attr, [])
    if not fv_list:
        return None

    best = max(fv_list, key=lambda fv: fv.confidence)
    return best.value


# ── provenance assembly ───────────────────────────────────────────────────────

def _build_provenance(profile: CanonicalProfile) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []

    def add(field_name: str, fv):
        if fv is not None:
            entries.append({
                "field":  field_name,
                "source": fv.source.value,
                "method": fv.method,
            })

    add("full_name",        profile.full_name)
    add("headline",         profile.headline)
    add("years_experience", profile.years_experience)
    add("location.city",    profile.location.city)
    add("location.region",  profile.location.region)
    add("location.country", profile.location.country)

    for i, fv in enumerate(profile.emails):
        add(f"emails[{i}]", fv)
    for i, fv in enumerate(profile.phones):
        add(f"phones[{i}]", fv)

    for i, sk in enumerate(profile.skills):
        if sk.sources:
            entries.append({
                "field":  f"skills[{i}]",
                "source": ", ".join(s.value for s in sk.sources),
                "method": "normalized",
            })

    for i in range(len(profile.experience)):
        entries.append({"field": f"experience[{i}]", "source": "merged", "method": "merge"})

    for i in range(len(profile.education)):
        entries.append({"field": f"education[{i}]", "source": "merged", "method": "merge"})

    return entries


# ── profile completeness ──────────────────────────────────────────────────────

_COMPLETENESS_FIELDS = [
    ("full_name",  lambda p: p.full_name is not None),
    ("emails",     lambda p: len(p.emails) > 0),
    ("phones",     lambda p: len(p.phones) > 0),
    ("location",   lambda p: p.location.country is not None or p.location.city is not None),
    ("skills",     lambda p: len(p.skills) > 0),
]

def _build_completeness(profile: CanonicalProfile) -> dict[str, Any]:
    present = [name for name, check in _COMPLETENESS_FIELDS if check(profile)]
    missing = [name for name, check in _COMPLETENESS_FIELDS if not check(profile)]
    return {
        "score":   round(len(present) / len(_COMPLETENESS_FIELDS), 2),
        "present": present,
        "missing": missing,
    }


# ── warnings ──────────────────────────────────────────────────────────────────

def _build_warnings(profile: CanonicalProfile, output: dict[str, Any]) -> list[str]:
    warnings: list[str] = []

    seen_emails: set[str] = set()
    for fv in profile.emails:
        if fv.value in seen_emails:
            warnings.append(f"Duplicate email found after normalization: {fv.value}")
        seen_emails.add(fv.value)

    seen_phones: set[str] = set()
    for fv in profile.phones:
        if fv.value in seen_phones:
            warnings.append(f"Duplicate phone found after normalization: {fv.value}")
        seen_phones.add(fv.value)

    for fv in profile.phones:
        if isinstance(fv.value, str) and fv.value.startswith("UNRESOLVED:"):
            warnings.append(
                f"Phone country code could not be resolved: {fv.value} "
                f"(source: {fv.source.value}) — stored as-is, not invented"
            )

    for fv in [profile.full_name, profile.headline, profile.location.country]:
        if fv is not None and fv.conflicted_with:
            warnings.append(
                f"Field had conflicting values across sources; "
                f"winner source: {fv.source.value}, "
                f"overrode: {[s.value for s in fv.conflicted_with]}"
            )

    for ex in profile.experience:
        if ex.overlap_flag:
            warnings.append(
                f"Experience entry '{ex.company} / {ex.title}' has overlapping "
                f"date range with another entry — kept both, flagged for review"
            )

    for k, v in output.items():
        if k in {"provenance", "profile_completeness", "warnings", "overall_confidence"}:
            continue
        if v is not None and not isinstance(v, (str, int, float, bool, list, dict)):
            warnings.append(f"Type mismatch: field '{k}' has unexpected type {type(v).__name__}")

    return warnings


# ── plain-dict serialisation ──────────────────────────────────────────────────

def _profile_to_plain_dict(profile: CanonicalProfile) -> dict[str, Any]:
    def unwrap(fv):
        return fv.value if fv is not None else None

    return {
        "candidate_id":     profile.candidate_id,
        "full_name":        unwrap(profile.full_name),
        "emails":           [fv.value for fv in profile.emails],
        "phones":           [fv.value for fv in profile.phones],
        "location": {
            "city":    unwrap(profile.location.city),
            "region":  unwrap(profile.location.region),
            "country": unwrap(profile.location.country),
        },
        "links": {
            "linkedin":  profile.links.linkedin,
            "github":    profile.links.github,
            "portfolio": profile.links.portfolio,
            "other":     profile.links.other,
        },
        "headline":         unwrap(profile.headline),
        "years_experience": unwrap(profile.years_experience),
        "skills": [
            {"name": s.name, "confidence": s.confidence,
             "sources": [src.value for src in s.sources]}
            for s in profile.skills
        ],
        "experience": [
            {"company": e.company, "title": e.title,
             "start": e.start, "end": e.end, "summary": e.summary}
            for e in profile.experience
        ],
        "education": [
            {"institution": e.institution, "degree": e.degree,
             "field": e.field_of_study, "end_year": e.end_year}
            for e in profile.education
        ],
        "overall_confidence": profile.overall_confidence,
    }


# ── path resolution ───────────────────────────────────────────────────────────

_PATH_TOKEN_RE = re.compile(r"([^.\[\]]+)(\[\])?(\[(\d+)\])?")


def _resolve_from_path(obj: Any, path: str) -> Any:
    segments = path.split(".")
    current  = obj

    for seg in segments:
        match = _PATH_TOKEN_RE.fullmatch(seg)
        if not match:
            raise KeyError(f"Unparseable path segment: {seg!r} in {path!r}")
        key, map_marker, _, index = match.groups()

        if isinstance(current, list):
            raise KeyError(f"Unexpected list at segment {seg!r} in path {path!r}")

        current = current[key]

        if map_marker:
            rest_segments = segments[segments.index(seg) + 1:]
            if not rest_segments:
                return list(current)
            rest_path = ".".join(rest_segments)
            return [_resolve_from_path(item, rest_path) for item in current]

        if index is not None:
            current = current[int(index)]

    return current


def _apply_normalize(value: Any, normalize: Optional[str]) -> Any:
    if value is None or normalize is None:
        return value
    if normalize in {"E164", "best"}:   # "best" is resolved before this point; passthrough here
        return value
    if normalize == "canonical":
        if isinstance(value, list):
            return [v.lower().strip() if isinstance(v, str) else v for v in value]
        return value.lower().strip() if isinstance(value, str) else value
    if normalize == "title_case" and isinstance(value, str):
        return value.title()
    if normalize == "upper" and isinstance(value, str):
        return value.upper()
    return value


# ── main entry point ──────────────────────────────────────────────────────────

def project(profile: CanonicalProfile, config: dict[str, Any]) -> dict[str, Any]:
    """
    Apply the runtime config to a CanonicalProfile and return a plain dict.
    Always appends provenance, profile_completeness, and warnings.
    Never mutates `profile`.
    """
    include_confidence = config.get("include_confidence", False)
    on_missing         = config.get("on_missing", "null")
    field_specs        = config.get("fields", [])

    plain  = _profile_to_plain_dict(profile)
    output: dict[str, Any] = {}

    for spec in field_specs:
        out_key     = spec["path"]
        source_path = spec.get("from", out_key)
        required    = spec.get("required", False)
        normalize   = spec.get("normalize")

        # "best" selection: bypass the plain dict entirely and work off the
        # raw FieldValue list so confidence comparisons are meaningful.
        if normalize == "best":
            value = _resolve_best(profile, source_path)
        else:
            try:
                value = _resolve_from_path(plain, source_path)
            except (KeyError, IndexError, TypeError):
                value = None

        if value is None or value == [] or value == "":
            if required and on_missing == "error":
                raise MissingRequiredFieldError(
                    f"Required field '{out_key}' (from '{source_path}') is missing."
                )
            if on_missing == "omit":
                continue
            output[out_key] = None
            continue

        output[out_key] = _apply_normalize(value, normalize)

    if include_confidence:
        output["overall_confidence"] = profile.overall_confidence

    output["provenance"]           = _build_provenance(profile)
    output["profile_completeness"] = _build_completeness(profile)
    output["warnings"]             = _build_warnings(profile, output)

    return output