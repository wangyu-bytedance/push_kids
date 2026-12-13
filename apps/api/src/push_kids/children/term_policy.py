"""Closed product term policy; input is a Shanghai calendar day, never a grade change."""

from dataclasses import dataclass
from datetime import date
from typing import Literal

from push_kids.children.grade_policy import school_year

POLICY_REVISION = "shanghai-term-20261212-01"


@dataclass(frozen=True)
class AcademicContext:
    school_year: int
    term: Literal["上学期", "下学期"]
    default_volume: Literal["上册", "下册"]
    as_of: date
    policy_revision: str = POLICY_REVISION


def academic_context(day: date) -> AcademicContext:
    upper = day.month >= 9 or day.month == 1
    return AcademicContext(
        school_year=school_year(day),
        term="上学期" if upper else "下学期",
        default_volume="上册" if upper else "下册",
        as_of=day,
    )


def current_volume(volumes: tuple[str | None, ...], default: str) -> str | None:
    """A complete pair or an unambiguous single-volume catalogue is necessary evidence."""
    if set(volumes) == {"全一册"}:
        return "全一册"
    if set(volumes) == {"上册", "下册"}:
        return default
    return None
