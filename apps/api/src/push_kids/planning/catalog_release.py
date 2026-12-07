"""Closed first-pass release policy for the approved 126-item catalog."""

import re
from collections import Counter
from datetime import date, timedelta

CATALOG_SIZE = 126
CATALOG_RELEASE_POLICY_REVISION = "catalog-reset-first-pass-v1"
_CODE = re.compile(r"[AB][0-9]{2}")
_OFFSETS = Counter({week * 7 + day: 3 for week in range(7) for day in range(6)})


def first_review_dates(blueprint: list[dict], start_on: date) -> dict[str, date]:
    """Validate the complete approved release table, then apply its relative dates.

    The caller validates catalog identity and subject totals. This policy accepts
    only opaque catalog codes and offsets, so no learning content is embedded here.
    """
    if type(start_on) is not date or not isinstance(blueprint, list):
        raise ValueError("catalog_release_invalid_input")
    if len(blueprint) != CATALOG_SIZE:
        raise ValueError("catalog_release_size")
    offsets: dict[str, int] = {}
    for row in blueprint:
        if not isinstance(row, dict) or set(row) != {"code", "offset"}:
            raise ValueError("catalog_release_row")
        code, offset = row["code"], row["offset"]
        if not isinstance(code, str) or _CODE.fullmatch(code) is None or code in offsets:
            raise ValueError("catalog_release_code")
        if type(offset) is not int:
            raise ValueError("catalog_release_offset")
        offsets[code] = offset
    if Counter(offsets.values()) != _OFFSETS:
        raise ValueError("catalog_release_distribution")
    try:
        return {code: start_on + timedelta(days=offset) for code, offset in offsets.items()}
    except OverflowError as exc:
        raise ValueError("catalog_release_date") from exc
