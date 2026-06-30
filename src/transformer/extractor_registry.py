"""
Extractor registry.

Fixes two SOLID violations that existed in pipeline.py's original
if/elif dispatch: Open/Closed (adding a new source type required
editing the dispatch function directly) and Dependency Inversion
(the pipeline depended on concrete extractor functions instead of
an abstraction).

Now, adding a new source type means writing one function and adding
one line to EXTRACTOR_REGISTRY — pipeline.py itself never changes.
"""

from __future__ import annotations

from typing import Any, Callable, Optional

from transformer.schema import SourceKind
from transformer.extractors.structured import extract_recruiter_csv, extract_ats_json
from transformer.extractors.unstructured import (
    extract_text_source, 
)

# Every extractor has the same signature: (source_ref: str) -> dict[str, Any]
ExtractorFn = Callable[[str], dict[str, Any]]

EXTRACTOR_REGISTRY: dict[SourceKind, ExtractorFn] = {
    SourceKind.RECRUITER_CSV: extract_recruiter_csv,
    SourceKind.ATS_JSON: extract_ats_json,
    SourceKind.RESUME: extract_text_source,
    SourceKind.RECRUITER_NOTES: extract_text_source,
}


def get_extractor(kind: SourceKind) -> Optional[ExtractorFn]:
    """Returns None for unregistered/unknown kinds; caller decides how to handle that."""
    return EXTRACTOR_REGISTRY.get(kind)


def register_extractor(kind: SourceKind, fn: ExtractorFn) -> None:
    """
    Allows registering a new source type at runtime without touching this
    file or pipeline.py — e.g. a Greenhouse ATS extractor added by a
    downstream consumer of this package.
    """
    EXTRACTOR_REGISTRY[kind] = fn
