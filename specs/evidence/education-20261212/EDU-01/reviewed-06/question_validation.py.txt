"""Image geometry, page and key checks for both Education skills."""

from collections import Counter
from collections.abc import Iterable
from decimal import Decimal
from math import ceil, floor
from typing import Literal

from pydantic import TypeAdapter

from push_kids.material_analysis.contracts import (
    Box,
    InputBinding,
    LocateBinding,
    QuestionKey,
    SourceSnapshot,
    StageBinding,
)

_box: TypeAdapter[list[int]] = TypeAdapter(Box)


def legacy_region(values: tuple[float, float, float, float]) -> list[int]:
    if len(values) != 4 or any(type(v) not in (int, float) or not 0 <= v <= 1 for v in values):
        raise ValueError("invalid_evidence")
    x, y, w, h = (Decimal(str(v)) for v in values)
    if not w or not h or x + w > 1 or y + h > 1:
        raise ValueError("invalid_evidence")
    return [floor(1000 * x), floor(1000 * y), ceil(1000 * (x + w)), ceil(1000 * (y + h))]


def uploaded_region(snapshot: SourceSnapshot, box: list[int]) -> list[int]:
    """Undo scale (normalised), clockwise rotation and mirror on the actual pixel crop."""
    x, y, r, b = _box.validate_python(box, strict=True)
    if snapshot.transform_origin == "uploaded":
        if snapshot.rotation or snapshot.mirror_before_rotation or snapshot.crop is not None:
            raise ValueError("invalid_evidence")
        return [x, y, r, b]
    for _ in range(snapshot.rotation // 90):
        x, y, r, b = y, 1000 - r, b, 1000 - x
    if snapshot.mirror_before_rotation:
        x, r = 1000 - r, 1000 - x
    w, h = snapshot.page.width, snapshot.page.height
    left, top, right, bottom = snapshot.crop or [0, 0, 1000, 1000]
    crop_x, crop_y = left * w // 1000, top * h // 1000
    width, height = (right * w + 999) // 1000 - crop_x, (bottom * h + 999) // 1000 - crop_y
    return [
        (1000 * crop_x + x * width) // w,
        (1000 * crop_y + y * height) // h,
        (1000 * crop_x + r * width + w - 1) // w,
        (1000 * crop_y + b * height + h - 1) // h,
    ]


def validate_locate(
    binding: LocateBinding,
    source: InputBinding,
    pages: list[SourceSnapshot],
    *,
    text: str | None,
    selection_digest: str,
) -> None:
    expected: Literal["identify-knowledge", "analyze-wrong-questions"] = (
        "identify-knowledge" if source.kind == "learning" else "analyze-wrong-questions"
    )
    if (
        binding.skill != expected
        or binding.batch_id != source.batch_id
        or binding.revision != source.revision
        or binding.selection_digest != selection_digest
        or len(pages) > 9
        or (not pages and source.kind == "mistake")
        or len({p.page.media_id for p in pages}) != len(pages)
    ):
        raise ValueError("invalid_evidence")
    allowed = {"text-1"} if text and text.strip() and source.kind == "learning" else set()
    for n, p in enumerate(pages, 1):
        if (p.batch_id, p.revision, p.page.page_ordinal) != (source.batch_id, source.revision, n):
            raise ValueError("invalid_evidence")
        allowed.add(f"image-{n}")
    if not allowed >= set(binding.page_keys):
        raise ValueError("invalid_evidence")


def rejected_keys(expected: StageBinding, returned: Iterable[QuestionKey]) -> set[str]:
    """Return untrusted or missing item keys. An unassignable item fails this shard."""
    issued = {k.item_key: k for k in expected.keys}
    observed: Counter[str] = Counter()
    rejected = set()
    for i, key in enumerate(returned, 1):
        if i > 20 or key.item_key not in issued:
            raise ValueError("invalid_result")
        observed[key.item_key] += 1
        original = issued[key.item_key]
        if (key.batch_id, key.revision, key.question_id) != (
            original.batch_id,
            original.revision,
            original.question_id,
        ) or not set(key.source_ids) <= set(original.source_ids):
            rejected.add(key.item_key)
    return rejected | {k for k in issued if observed[k] != 1}
