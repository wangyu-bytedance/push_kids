"""Approved Shanghai product boundaries are not school calendars or grade promotion."""

from datetime import date, datetime

import pytest
from push_kids.children.term_policy import academic_context, current_volume
from push_kids.platform.time import local_date


@pytest.mark.parametrize(
    "day,year,term,volume",
    [
        ("2026-09-01", 2026, "上学期", "上册"),
        ("2026-12-12", 2026, "上学期", "上册"),
        ("2027-01-01", 2026, "上学期", "上册"),
        ("2027-01-31", 2026, "上学期", "上册"),
        ("2027-02-01", 2026, "下学期", "下册"),
        ("2027-07-15", 2026, "下学期", "下册"),
        ("2027-08-31", 2026, "下学期", "下册"),
        ("2027-09-01", 2027, "上学期", "上册"),
    ],
)
def test_term_boundaries_and_holidays(day, year, term, volume):
    context = academic_context(date.fromisoformat(day))
    assert (context.school_year, context.term, context.default_volume) == (year, term, volume)
    assert context.as_of.isoformat() == day
    assert context.policy_revision == "shanghai-term-20261212-01"


def test_shanghai_midnight_changes_the_term():
    before = local_date(datetime.fromisoformat("2027-01-31T15:59:59+00:00"))
    after = local_date(datetime.fromisoformat("2027-01-31T16:00:00+00:00"))
    assert academic_context(before).term == "上学期"
    assert academic_context(after).term == "下学期"


@pytest.mark.parametrize(
    "volumes,expected",
    [
        (("全一册",), "全一册"),
        (("上册", "下册"), "下册"),
        (("上册",), None),
        (("下册",), None),
        (("上册", "下册", None), None),
        (("全一册", "上册"), None),
        ((), None),
    ],
)
def test_only_reliable_volume_shapes_are_derived(volumes, expected):
    assert current_volume(volumes, "下册") == expected
