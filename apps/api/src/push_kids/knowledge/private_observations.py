"""Direct-source exam points for parent-confirmed private definitions."""

from __future__ import annotations

import hashlib
import unicodedata

from push_kids.knowledge.catalog_contracts import EvidenceFragment, PointDefinition, ResolvedTarget
from push_kids.platform.errors import ConflictError


def normalized_description(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _supports(fragment: EvidenceFragment, focus: str) -> bool:
    return normalized_description(focus) in normalized_description(fragment.detail)


def private_observations(
    evidence: tuple[EvidenceFragment, ...], focus: str | None = None
) -> tuple[tuple[PointDefinition, ...], dict[str, tuple[str, ...]]]:
    """A proposal's focus must be locatable; a manual confirmation can quote its source."""
    descriptions = [focus] if focus is not None else [f.detail.strip() for f in evidence]
    points: dict[str, PointDefinition] = {}
    support: dict[str, tuple[str, ...]] = {}
    for description in descriptions:
        if not description or not description.strip() or len(description) > 300:
            raise ValueError("请填写有直接来源的本次考点")
        description = normalized_description(description)
        keys = tuple(f.key for f in evidence if _supports(f, description))
        if not keys:
            raise ValueError("本次考点须能在材料依据中定位")
        code = (
            "observed-" + hashlib.sha256(normalized_description(description).encode()).hexdigest()
        )
        points[code] = PointDefinition(code=code, name=description[:120], rule=description)
        support[code] = keys
    return tuple(points.values()), support


def verify_private_observations(resolved: ResolvedTarget) -> None:
    if set(resolved.point_evidence) != {p.code for p in resolved.points}:
        raise ConflictError("私有考点缺少可核对的直接来源")
    for point in resolved.points:
        try:
            expected, support = private_observations(resolved.evidence, point.rule)
        except ValueError as exc:
            raise ConflictError("私有考点缺少可核对的直接来源") from exc
        # Display casing and whitespace may differ between equivalent observations.
        if point != expected[0] or resolved.point_evidence.get(point.code) != support[point.code]:
            raise ConflictError("私有考点与本次材料不一致")
