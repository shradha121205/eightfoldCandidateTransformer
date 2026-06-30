"""
Phase 1: DETECT

Figures out what kind of source a given input is, based on file extension
or URL pattern. This is intentionally dumb and fast — real content
validation happens in the extractor, which can still fail and degrade
gracefully (see extractors/*.py).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Union

from transformer.schema import SourceKind

EXTENSION_MAP: dict[str, SourceKind] = {
    ".csv": SourceKind.RECRUITER_CSV,
    ".json": SourceKind.ATS_JSON,
    ".pdf": SourceKind.RESUME,
    ".docx": SourceKind.RESUME,
    ".txt": SourceKind.RECRUITER_NOTES,
}


def detect_source(input_ref: str) -> SourceKind:
    """
    input_ref is either a file path or a URL string.
    Returns UNKNOWN rather than raising — unknown sources are handled
    (and reported) downstream, never silently crash the run.
    """
    suffix = Path(input_ref).suffix.lower()
    return EXTENSION_MAP.get(suffix, SourceKind.UNKNOWN)


def is_structured(kind: SourceKind) -> bool:
    return kind in {SourceKind.RECRUITER_CSV, SourceKind.ATS_JSON}


def is_unstructured(kind: SourceKind) -> bool:
    return kind in {
        SourceKind.RESUME,
        SourceKind.RECRUITER_NOTES,
    }
