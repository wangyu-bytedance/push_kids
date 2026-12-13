"""Server-derived identities for the limited set of reviewed curriculum mappings."""

from __future__ import annotations

import re
from dataclasses import dataclass

from push_kids.agent_processing.curriculum_kebiao import supports_standard
from push_kids.agent_processing.curriculum_sources import SearchResult
from push_kids.agent_processing.learning_page import QuestionPoint
from push_kids.agent_processing.stage_contracts import ConsolidatedResult, ExtractedPoint
from push_kids.knowledge.identity import canonical_identity_key
from push_kids.knowledge.math_identity import MATH_STANDARD_POINT, resolve_standard_math


@dataclass(frozen=True)
class PhotoIdentity:
    key: str
    subject: str
    name: str


# Reviewed clauses of the 2025 revision. The page establishes the narrower numeric
# range. It cannot turn the surrounding standard into a citation for that range.
_CLAUSES = {
    "math-number-comparison": ("integer-comparison", "能用符号表示数的大小关系"),
    "math-number-place": ("decimal-place", "能说出不同数位上的数表示的数值"),
    "math-number-ordinal": ("directional-ordinal", "能用数表示物体的个数或事物的顺序"),
}


def resolve_group(
    concept: str, result: SearchResult, members: list[ExtractedPoint]
) -> PhotoIdentity | None:
    if concept not in _CLAUSES or result.status != "ok" or len(result.sources) != 1:
        return None
    source = result.sources[0]
    code = source.point_code
    method, clause = _CLAUSES[concept]
    if (
        code != MATH_STANDARD_POINT
        or source.standard is not supports_standard
        or not source.quoted_body
        or source.host != "www.kebiao.org"
        or source.url != f"https://www.kebiao.org/standards/MA-S1-NA-01#{code}"
        or clause not in {part.strip() for part in re.split("[，。；]", source.text[:120])}
        or not supports_standard(concept, source.text[:120])
    ):
        return None
    resolved = set()
    for point in members:
        if (
            not isinstance(point, QuestionPoint)
            or point.confidence == "low"
            or len(point.evidence) > 160
            or point.evidence != f"{point.locator}：{point.stem}"
            or not all(m.startswith("m") for m in point.materials)
        ):
            return None
        definition = resolve_standard_math(
            point_code=code,
            subject=point.subject,
            name=point.name,
            focus=point.focus,
            evidence=point.stem,
        )
        if (
            definition is None
            or definition.code != method
            or definition
            != resolve_standard_math(
                point_code=code,
                subject=point.subject,
                name=point.name,
                focus=point.focus,
                evidence=point.evidence,
            )
        ):
            return None
        resolved.add(
            PhotoIdentity(
                canonical_identity_key(definition), definition.subject_name, definition.name
            )
        )
    return resolved.pop() if len(resolved) == 1 else None


def reviewed_identities(
    mapped: dict[str, PhotoIdentity],
    points: dict[str, ExtractedPoint],
    original: ConsolidatedResult,
    final: ConsolidatedResult,
) -> dict[int, PhotoIdentity]:
    """A repair or a lossy compression invalidates only the affected shortcut."""
    before = {entry.key: entry for entry in original.evidence}
    after = {entry.key: entry for entry in final.evidence}
    verified = {}
    for index, item in enumerate(final.items):
        if not item.members:
            continue
        identity = mapped.get(item.members[0])
        if (
            identity is None
            or item not in original.items
            or item.subject != identity.subject
            or item.name != identity.name
            or any(mapped.get(k) != identity for k in item.members)
            or any(before.get(k) != after[k] for k in item.evidence_keys)
            or {(after[k].material, after[k].detail) for k in item.evidence_keys}
            != {(alias, points[k].evidence) for k in item.members for alias in points[k].materials}
        ):
            continue
        verified[index] = identity
    return verified
