"""
Wires all seven phases together for a single candidate.

Note: NORMALIZE doesn't have its own top-level function call here —
normalization happens inline inside merge.py (dates/phones/countries/skills
are normalized at the point of merging, since normalization sometimes
needs cross-field context, e.g. phone normalization needs the country
field from the same record). This is a deliberate design choice, called
out in the design doc rather than hidden.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from transformer.detect import detect_source, is_structured, is_unstructured
from transformer.schema import SourceKind, CanonicalProfile
from transformer.extractors.structured import ExtractionError
from transformer.extractor_registry import get_extractor
from transformer.merge import merge_sources
from transformer.confidence import compute_profile_confidence
from transformer.project import project, MissingRequiredFieldError
from transformer.validate import validate_output


def _extract_one(source_ref: str) -> tuple[SourceKind, dict[str, Any], datetime]:
    """
    Detect + extract a single source reference (file path or URL).
    Returns (UNKNOWN, {}, now) on any failure rather than raising — a
    missing/garbage source must not crash the run (explicit constraint).

    Dispatches via EXTRACTOR_REGISTRY rather than an if/elif chain, so
    adding a new source type never requires editing this function —
    see extractor_registry.py.
    """
    kind = detect_source(source_ref)
    now = datetime.now(timezone.utc)

    extractor_fn = get_extractor(kind)
    if extractor_fn is None:
        print(f"[WARN] Unrecognized source type for '{source_ref}', skipping.")
        return SourceKind.UNKNOWN, {}, now

    try:
        data = extractor_fn(source_ref)
    except ExtractionError as exc:
        print(f"[WARN] Skipping '{source_ref}': {exc}")
        return SourceKind.UNKNOWN, {}, now

    return kind, data, now


def run_pipeline(
    candidate_id: str,
    source_refs: list[str],
    config: dict[str, Any],
) -> dict[str, Any]:
    """
    Full end-to-end run for ONE candidate.
    source_refs: file paths and/or GitHub/LinkedIn profile URLs.
    config: the runtime projection config (see project.py for shape).

    Returns the final projected+validated output dict. Raises
    MissingRequiredFieldError only if config["on_missing"] == "error"
    and a required field is genuinely absent — every other failure mode
    degrades gracefully and is logged, not thrown.
    """
    # Phases 1-2: DETECT + EXTRACT, one source at a time
    extracted = []
    for ref in source_refs:
        kind, data, ts = _extract_one(ref)
        if kind != SourceKind.UNKNOWN:
            extracted.append((kind, data, ts))

    if not extracted:
        print(f"[WARN] No usable sources for candidate {candidate_id}; producing an empty profile.")

    structured_found = any(is_structured(k) for k, _, _ in extracted)
    unstructured_found = any(is_unstructured(k) for k, _, _ in extracted)
    if not structured_found:
        print(f"[WARN] No structured source for {candidate_id} — spec requires at least one.")
    if not unstructured_found:
        print(f"[WARN] No unstructured source for {candidate_id} — spec requires at least one.")

    # Phases 3-4: NORMALIZE (inline within merge, see module docstring) + MERGE
    profile: CanonicalProfile = merge_sources(candidate_id, extracted)

    # Phase 5: CONFIDENCE — single named call, logic lives in confidence.py
    profile.overall_confidence = compute_profile_confidence(profile)

    # Phase 6: PROJECT
    output = project(profile, config)
    # Phase 7: VALIDATE
    problems = validate_output(output, config)
    if problems:
        print(f"[VALIDATION] {candidate_id} has {len(problems)} issue(s):")
        for p in problems:
            print(f"  - {p}")

    return output
