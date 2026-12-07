from collections import Counter
from datetime import date, datetime, timedelta

import pytest
from push_kids.planning.catalog_release import first_review_dates


def blueprint():
    codes = [f"A{i:02}" for i in range(1, 100)] + [f"B{i:02}" for i in range(1, 28)]
    offsets = [week * 7 + day for week in range(7) for day in range(6) for _ in range(3)]
    return [dict(code=code, offset=offset) for code, offset in zip(codes, offsets, strict=True)]


def test_catalog_dates_cover_126_once_without_seventh_day_release():
    start = date(2026, 12, 8)
    result = first_review_dates(blueprint(), start)
    assert len(result) == 126
    assert result["A01"] == start
    assert result["B27"] == date(2027, 1, 24)
    assert len(set(result.values())) == 42
    assert set(Counter(result.values()).values()) == {3}
    assert all((day - start).days % 7 != 6 for day in result.values())
    assert first_review_dates(list(reversed(blueprint())), start) == result


@pytest.mark.parametrize("case", ["missing", "duplicate", "code", "rest_day", "bool", "extra"])
def test_catalog_rejects_incomplete_or_untrusted_release_table(case):
    rows = blueprint()
    if case == "missing":
        rows.pop()
    elif case == "duplicate":
        rows[1]["code"] = rows[0]["code"]
    elif case == "code":
        rows[0]["code"] = "C01"
    elif case == "rest_day":
        rows[0]["offset"] = 6
    elif case == "bool":
        rows[0]["offset"] = False
    else:
        rows[0]["subject_id"] = "untrusted"
    with pytest.raises(ValueError, match="catalog_release"):
        first_review_dates(rows, date(2026, 12, 8))


def test_catalog_dates_are_relative_to_real_start_date():
    first = first_review_dates(blueprint(), date(2026, 12, 8))
    shifted = first_review_dates(blueprint(), date(2026, 12, 10))
    assert shifted == {code: day + timedelta(days=2) for code, day in first.items()}
    with pytest.raises(ValueError, match="catalog_release"):
        first_review_dates(blueprint(), datetime(2026, 12, 8))
