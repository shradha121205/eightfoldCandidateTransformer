"""
Unit tests for the normalizer functions. Focus is on edge cases called
out in the design doc: ambiguous phone country codes, cyclic skill
aliases, and unparseable dates degrading to None rather than crashing.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from transformer.normalizers.dates import normalize_date
from transformer.normalizers.phones import normalize_phone
from transformer.normalizers.skills import normalize_skill, split_skill_blob
from transformer.normalizers.countries import normalize_country


def test_normalize_date_standard_formats():
    assert normalize_date("2021-03-15") == "2021-03"
    assert normalize_date("03/2021") == "2021-03"
    assert normalize_date("March 2021") == "2021-03"


def test_normalize_date_present_keyword():
    # "present" resolves to the current month, not a frozen historical date
    from datetime import datetime, timezone
    result = normalize_date("present")
    assert result == datetime.now(timezone.utc).strftime("%Y-%m")


def test_normalize_date_unparseable_returns_none():
    # EDGE CASE: garbage date input must not crash and must not guess
    assert normalize_date("not a date at all") is None
    assert normalize_date("") is None
    assert normalize_date(None) is None


def test_normalize_date_bare_year_fallback():
    # The fallback only recognizes unambiguous 4-digit years (19xx/20xx);
    # a 2-digit year like "Mar'21" is deliberately NOT guessed at, since
    # that would require assuming a century.
    assert normalize_date("Mar 2021 - present").startswith("2021")
    assert normalize_date("circa 2019, exact month unclear") == "2019-01"


def test_normalize_phone_with_explicit_country_code():
    assert normalize_phone("+1 917 888 4567") == "+19178884567"


def test_normalize_phone_with_country_hint():
    assert normalize_phone("9876543210", country_hint="IN") == "+919876543210"
    assert normalize_phone("9178884567", country_hint="US") == "+19178884567"


def test_normalize_phone_ambiguous_no_hint():
    # EDGE CASE: no country code and no hint -> must NOT guess a country.
    # Wrong-but-confident is explicitly called out as worse than honest gaps.
    result = normalize_phone("9876543210")
    assert result.startswith("UNRESOLVED:")


def test_normalize_phone_none_input():
    assert normalize_phone(None) is None


def test_normalize_skill_aliases_collapse():
    # EDGE CASE: cyclic skill syntax — "ML", "machine-learning", "Machine Learning"
    # must all collapse to the same canonical name.
    assert normalize_skill("ML") == "machine learning"
    assert normalize_skill("Machine-Learning") == "machine learning"
    assert normalize_skill("machine learning") == "machine learning"
    assert normalize_skill("  Machine   Learning  ") == "machine learning"


def test_normalize_skill_unknown_passthrough():
    assert normalize_skill("Golang") == "golang"


def test_split_skill_blob_multi_separator():
    assert split_skill_blob("ml/ai") == ["machine learning", "artificial intelligence"]
    assert split_skill_blob("python, django; flask") == ["python", "django", "flask"]


def test_normalize_country_aliases():
    assert normalize_country("United States") == "US"
    assert normalize_country("usa") == "US"
    assert normalize_country("IN") == "IN"
    assert normalize_country("india") == "IN"


def test_normalize_country_unrecognized_returns_none():
    # EDGE CASE: unrecognized country string must not produce a fabricated code
    assert normalize_country("Narnia") is None
    assert normalize_country(None) is None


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
