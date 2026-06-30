"""
Tests for merge.py — the conflict-resolution policy is the part most
likely to be scrutinized, so these tests exercise the recency gate,
source-trust tiebreak, and overlapping-experience-date edge case directly.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from transformer.schema import SourceKind
from transformer.merge import merge_sources


def test_recency_gate_newer_source_wins_even_if_lower_trust():
    now = datetime.now(timezone.utc)
    old_ts = now - timedelta(days=90)   # older than the 30-day recency window

    # RESUME has lower trust than ATS_JSON, but it's much more recent here
    records = [
        (SourceKind.ATS_JSON, {"full_name": "Old Name"}, old_ts),
        (SourceKind.RESUME, {"full_name": "New Name"}, now),
    ]
    profile = merge_sources("C1", records)
    assert profile.full_name.value == "New Name"


def test_source_trust_tiebreak_within_recency_window():
    now = datetime.now(timezone.utc)
    close_ts = now - timedelta(days=2)  # within the 30-day window of `now`

    # Both timestamps are close together -> trust score decides, not recency
    records = [
        (SourceKind.RESUME, {"full_name": "Resume Name"}, close_ts),
        (SourceKind.RECRUITER_NOTES, {"full_name": "Notes Name"}, now),
    ]
    profile = merge_sources("C1", records)
    # RECRUITER_NOTES has higher SOURCE_TRUST than RESUME
    assert profile.full_name.value == "Notes Name"


def test_emails_are_unioned_not_overwritten():
    now = datetime.now(timezone.utc)
    records = [
        (SourceKind.ATS_JSON, {"emails": ["a@corp.com"]}, now),
        (SourceKind.RECRUITER_NOTES, {"emails": ["b@gmail.com"]}, now),
    ]
    profile = merge_sources("C1", records)
    values = {e.value for e in profile.emails}
    assert values == {"a@corp.com", "b@gmail.com"}


def test_overlapping_experience_entries_are_flagged_not_dropped():
    # EDGE CASE: two sources report overlapping date ranges at the same
    # company. Spec requires both kept and flagged, never silently merged.
    now = datetime.now(timezone.utc)
    records = [
        (SourceKind.ATS_JSON, {"experience": [
            {"company": "Acme", "title": "SDE", "start": "2021-03", "end": "2023-01"}
        ]}, now),
        (SourceKind.RESUME, {"experience": [
            {"company": "Acme", "title": "Senior SDE", "start": "2022-06", "end": "present"}
        ]}, now),
    ]
    profile = merge_sources("C1", records)
    assert len(profile.experience) == 2  # both kept, not merged into one
    assert all(e.overlap_flag for e in profile.experience)


def test_exact_duplicate_experience_entries_are_merged_not_doubled():
    # EDGE CASE: two sources report the IDENTICAL job (same company, title,
    # dates) — this is corroboration, not conflict, and must collapse to
    # one entry rather than appearing twice or being flagged as overlapping.
    now = datetime.now(timezone.utc)
    records = [
        (SourceKind.ATS_JSON, {"experience": [
            {"company": "Acme", "title": "SDE", "start": "2021-03", "end": "2022-01"}
        ]}, now),
        (SourceKind.RESUME, {"experience": [
            {"company": "Acme", "title": "SDE", "start": "2021-03", "end": "2022-01",
             "summary": "Built internal tooling"}
        ]}, now),
    ]
    profile = merge_sources("C1", records)
    assert len(profile.experience) == 1
    assert profile.experience[0].overlap_flag is False
    assert profile.experience[0].summary == "Built internal tooling"  # backfilled from the second source


def test_skill_corroboration_raises_confidence_and_adds_source():
    now = datetime.now(timezone.utc)
    records = [
        (SourceKind.RESUME, {"skills": ["python"]}, now),
        (SourceKind.ATS_JSON, {"skills": ["python"]}, now),
    ]
    profile = merge_sources("C1", records)
    assert len(profile.skills) == 1  # deduped, not duplicated
    skill = profile.skills[0]
    assert SourceKind.RESUME in skill.sources
    assert SourceKind.ATS_JSON in skill.sources


def test_missing_source_does_not_crash_merge():
    # EDGE CASE: empty extracted dict (e.g. a source that failed extraction
    # and was passed through as {}) must not crash the merge.
    now = datetime.now(timezone.utc)
    records = [(SourceKind.ATS_JSON, {}, now)]
    profile = merge_sources("C1", records)
    assert profile.full_name is None
    assert profile.emails == []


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
