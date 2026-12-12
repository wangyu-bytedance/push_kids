"""Conservative, side-effect free adjudication of independently collected evidence."""

import operator
import re
from collections import Counter
from fractions import Fraction
from typing import TypeVar
from unicodedata import normalize

from push_kids.agent_processing.mistake_evidence import (
    AssistedItem,
    AssistedSheet,
    Comparison,
    Comparisons,
    Reading,
    Readings,
    Solution,
    Solutions,
)


def _plain(text: str) -> str:
    return normalize("NFKC", text).strip().replace("−", "-")


_NUMBER = r"[+-]?(?:[0-9]{1,18}(?:\.[0-9]{1,18})?|\.[0-9]{1,18})"
_ARITHMETIC = re.compile(rf"({_NUMBER})\s*([+×*÷/\-])\s*({_NUMBER})\s*=?\s*[?？]?")
_OPERATIONS = {
    "+": operator.add,
    "-": operator.sub,
    "×": operator.mul,
    "*": operator.mul,
    "/": operator.truediv,
    "÷": operator.truediv,
}


def _number(text: str) -> Fraction | None:
    value = _plain(text)
    if re.fullmatch(_NUMBER + "%?", value):
        return Fraction(value.rstrip("%")) / (100 if value.endswith("%") else 1)
    if re.fullmatch(r"[+-]?[0-9]{1,18}\s*/\s*[0-9]{1,18}", value):
        a, b = value.split("/")
        if int(b):
            return Fraction(int(a), int(b))
    return None


def _same(a: str, b: str) -> bool:
    if _plain(a) == _plain(b):
        return True
    number = _number(a)
    return number is not None and number == _number(b)


def _contradicts(stem: str, expected: str) -> bool:
    match = _ARITHMETIC.fullmatch(_plain(stem))
    if not match:
        return False
    a, op, b = match.groups()
    try:
        return _OPERATIONS[op](Fraction(a), Fraction(b)) != _number(expected)
    except ZeroDivisionError:
        return True


def _initial(row: Reading, pages: int, duplicated: bool) -> AssistedItem:
    item = AssistedItem(**row.model_dump(exclude={"teacher", "legible"}), verdict="uncertain")
    if (
        not row.complete
        or not row.stem
        or min(row.pages) < 1
        or max(row.pages) > pages
        or len(set(row.pages)) != len(row.pages)
        or duplicated
    ):
        item.verdict = "incomplete"
    elif row.legible and row.answer:
        if row.teacher == "wrong" and row.mark:
            item.verdict = "marked_wrong"
        elif row.teacher == "correct" and not row.mark:
            item.verdict = "marked_correct"
    if item.verdict != "marked_wrong":
        item.mark = None
    return item


def candidates(sheet: Readings, pages: int) -> tuple[AssistedSheet, list[Reading]]:
    counts = Counter(r.number for r in sheet.items)
    result = AssistedSheet(items=[], more=sheet.more)
    eligible = []
    for row in sheet.items:
        item = _initial(row, pages, counts[row.number] > 1)
        result.items.append(item)
        if (
            item.verdict == "uncertain"
            and row.teacher == "none"
            and not row.mark
            and row.legible
            and row.answer
        ):
            eligible.append(row)
    return result, eligible


def _decide(row: AssistedItem, solution: Solution, review: Comparison) -> None:
    expected = solution.expected
    if (
        not solution.unique
        or not expected
        or not row.answer
        or not row.stem
        or not review.verified
        or not review.explanation
        or not review.expected
        or review.comparison == "uncertain"
        or review.pages != row.pages
        or review.stem != row.stem
        or review.answer != row.answer
        or not _same(expected, review.expected)
        or (row.reference_answer and not _same(expected, row.reference_answer))
        or _contradicts(row.stem, expected)
    ):
        return
    matches = _same(expected, row.answer)
    if review.comparison == "wrong":
        if _plain(expected).casefold() == _plain(row.answer).casefold():
            return
        # Differently written measurements, expressions or other mixed numeric
        # forms can be equivalent. Require directly comparable scalar values.
        if matches or (
            any(c.isdigit() for c in expected + row.answer)
            and (_number(expected) is None or _number(row.answer) is None)
        ):
            return
        row.verdict = "wrong"
        row.expected = expected
        row.explanation = review.explanation
    elif matches:
        row.verdict = "correct"
        row.expected = expected
        row.explanation = review.explanation


_Evidence = TypeVar("_Evidence", Solution, Comparison)


def _unique(items: list[_Evidence]) -> dict[str, _Evidence]:
    counts = Counter(x.number for x in items)
    return {x.number: x for x in items if counts[x.number] == 1}


def verify(
    result: AssistedSheet, eligible: list[Reading], solutions: Solutions, checks: Comparisons
) -> None:
    answers = _unique(solutions.items)
    reviews = _unique(checks.items)
    allowed = {r.number for r in eligible}
    for row in result.items:
        n = row.number
        if n in allowed and n in answers and n in reviews:
            _decide(row, answers[n], reviews[n])
