"""
Tests for project.py — verifies the runtime config engine handles field
subsetting, path remapping, the three missing-value policies, and the
skills[].name map-path syntax correctly.
"""

import sys
from pathlib import Path
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from transformer.schema import SourceKind
from transformer.merge import merge_sources
from transformer.project import project, MissingRequiredFieldError


def _sample_profile():
    now = datetime.now(timezone.utc)
    records = [
        (SourceKind.ATS_JSON, {
            "full_name": "Jane Doe",
            "emails": ["jane@corp.com"],
            "skills": ["Python", "ML"],
        }, now),
    ]
    return merge_sources("C1", records)


def test_field_subset_and_remap():
    profile = _sample_profile()
    config = {
        "fields": [
            {"path": "full_name", "type": "string"},
            {"path": "primary_email", "from": "emails[0]", "type": "string"},
        ],
        "on_missing": "null",
    }
    out = project(profile, config)
    # provenance, profile_completeness, warnings are always present
    assert "full_name" in out
    assert "primary_email" in out
    assert out["primary_email"] == "jane@corp.com"
    assert "provenance" in out
    assert "profile_completeness" in out
    assert "warnings" in out


def test_skills_map_path_syntax():
    profile = _sample_profile()
    config = {
        "fields": [{"path": "skills", "from": "skills[].name", "type": "string[]"}],
        "on_missing": "null",
    }
    out = project(profile, config)
    assert out["skills"] == ["python", "machine learning"]


def test_missing_policy_omit():
    profile = _sample_profile()
    config = {
        "fields": [{"path": "phones", "from": "phones[0]", "type": "string"}],
        "on_missing": "omit",
    }
    out = project(profile, config)
    assert "phones" not in out  # no phone data was ever supplied -> omitted


def test_missing_policy_null():
    profile = _sample_profile()
    config = {
        "fields": [{"path": "phones", "from": "phones[0]", "type": "string"}],
        "on_missing": "null",
    }
    out = project(profile, config)
    assert out["phones"] is None


def test_missing_policy_error_raises_on_required_field():
    # EDGE CASE: required field genuinely absent + on_missing="error" must raise,
    # not silently produce a partial/garbage payload.
    profile = _sample_profile()
    config = {
        "fields": [{"path": "phones", "from": "phones[0]", "type": "string", "required": True}],
        "on_missing": "error",
    }
    try:
        project(profile, config)
        assert False, "expected MissingRequiredFieldError"
    except MissingRequiredFieldError:
        pass


def test_normalize_canonical_lowercases_list():
    profile = _sample_profile()
    config = {
        "fields": [{"path": "skills", "from": "skills[].name", "type": "string[]", "normalize": "canonical"}],
        "on_missing": "null",
    }
    out = project(profile, config)
    assert all(s == s.lower() for s in out["skills"])


if __name__ == "__main__":
    import inspect
    failures = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and inspect.isfunction(fn):
            try:
                fn()
                print(f"PASS: {name}")
            except AssertionError as e:
                failures += 1
                print(f"FAIL: {name} -- {e}")
    print(f"\n{'ALL PASSED' if failures == 0 else f'{failures} FAILURE(S)'}")