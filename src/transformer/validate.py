"""
Phase 7: VALIDATE

Checks required-field presence, type correctness, and now also
verifies the three always-present metadata fields are well-formed.
Returns a list of human-readable problems. Empty list = clean.
"""

from __future__ import annotations

from typing import Any


_TYPE_CHECKS = {
    "string":   lambda v: isinstance(v, str),
    "number":   lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "string[]": lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v),
    "object":   lambda v: isinstance(v, dict),
    "object[]": lambda v: isinstance(v, list) and all(isinstance(x, dict) for x in v),
}


def validate_output(output: dict[str, Any], config: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    on_missing = config.get("on_missing", "null")

    # validate config-declared fields
    for spec in config.get("fields", []):
        key          = spec["path"]
        required     = spec.get("required", False)
        declared_type = spec.get("type")

        if key not in output:
            if required and on_missing != "omit":
                problems.append(f"Required field '{key}' is absent from output.")
            continue

        value = output[key]

        if required and value is None:
            problems.append(f"Required field '{key}' resolved to null.")
            continue

        if value is not None and declared_type and declared_type in _TYPE_CHECKS:
            if not _TYPE_CHECKS[declared_type](value):
                problems.append(
                    f"Field '{key}' declared type '{declared_type}' but got "
                    f"{type(value).__name__}: {value!r}"
                )

    # validate always-present metadata fields
    prov = output.get("provenance")
    if not isinstance(prov, list):
        problems.append("'provenance' is missing or not a list.")
    elif not all(
        isinstance(e, dict) and {"field", "source", "method"} <= e.keys()
        for e in prov
    ):
        problems.append("'provenance' entries must each have field, source, method keys.")

    pc = output.get("profile_completeness")
    if not isinstance(pc, dict) or "score" not in pc:
        problems.append("'profile_completeness' is missing or malformed.")

    if "warnings" not in output or not isinstance(output["warnings"], list):
        problems.append("'warnings' is missing or not a list.")

    return problems