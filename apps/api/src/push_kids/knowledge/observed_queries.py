"""Bounded, read-only projections of confirmed observed exam points."""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import and_, func, or_, select, union_all
from sqlalchemy.orm import Session

from push_kids.knowledge.identity import is_canonical_identity
from push_kids.knowledge.identity_models import (
    ExamPointDefinition,
    KnowledgeObservedEvidence,
    KnowledgeObservedPoint,
)
from push_kids.knowledge.review_models import ReviewMaterial
from push_kids.persistence.models import Child, KnowledgeItem, Subject
from push_kids.platform.errors import ConflictError, NotFoundError
from push_kids.platform.pagination import decode_cursor, encode_cursor


def _cursor_scope(family_id: str, child_id: str, knowledge_id: str) -> tuple[str, ...]:
    return ("observed-points-v1", family_id, child_id, knowledge_id)


def _source_count(
    family_id: str,
    child_id: str,
    knowledge_id=KnowledgeObservedPoint.knowledge_id,
    point_id=ExamPointDefinition.id,
):
    return (
        select(func.count(func.distinct(KnowledgeObservedEvidence.occurrence_id)))
        .with_hint(
            KnowledgeObservedEvidence, "FORCE INDEX (ix_kevidence_scope)", dialect_name="mysql"
        )
        .where(
            KnowledgeObservedEvidence.family_id == family_id,
            KnowledgeObservedEvidence.child_id == child_id,
            KnowledgeObservedEvidence.knowledge_id == knowledge_id,
            KnowledgeObservedEvidence.point_id == point_id,
        )
        .correlate_except(KnowledgeObservedEvidence)
        .scalar_subquery()
    )


def _point_view(row) -> dict:
    return {
        "id": str(row.id),
        "point_code": str(row.point_code),
        "name": str(row.name),
        "rule": str(row.rule),
        "source_count": int(row.source_count or 0),
    }


def observed_points_page(
    db: Session,
    family_id: str,
    child_id: str,
    knowledge_id: str,
    *,
    cursor: str | None = None,
    limit: int = 20,
) -> dict:
    if limit < 1 or limit > 50:
        raise ValueError("考点每页应为1至50条")
    item = db.scalar(
        select(KnowledgeItem)
        .join(Child, and_(Child.id == KnowledgeItem.child_id, Child.family_id == family_id))
        .join(
            Subject,
            and_(
                Subject.id == KnowledgeItem.subject_id,
                Subject.family_id == family_id,
                Subject.child_id == child_id,
            ),
        )
        .where(
            KnowledgeItem.id == knowledge_id,
            KnowledgeItem.family_id == family_id,
            KnowledgeItem.child_id == child_id,
            Child.deleting.is_(False),
            Subject.kind == "learning",
        )
    )
    if item is None:
        raise NotFoundError("知识点不存在")
    revision = int(item.observed_scope_revision or 0)
    scope = _cursor_scope(family_id, child_id, knowledge_id)
    anchor = None
    if cursor:
        anchor = decode_cursor(cursor, scope)
        if anchor.get("revision") != revision:
            raise ConflictError("已学考点已更新，请刷新列表")
        if not isinstance(anchor.get("code"), str) or not isinstance(anchor.get("id"), str):
            raise ValueError("考点分页已失效")
    conditions = (
        KnowledgeObservedPoint.family_id == family_id,
        KnowledgeObservedPoint.child_id == child_id,
        KnowledgeObservedPoint.knowledge_id == knowledge_id,
        ExamPointDefinition.active.is_(True),
    )
    query = (
        select(
            ExamPointDefinition.id,
            ExamPointDefinition.point_code,
            ExamPointDefinition.name,
            ExamPointDefinition.rule,
        )
        .select_from(KnowledgeObservedPoint)
        .with_hint(KnowledgeObservedPoint, "FORCE INDEX (ix_kobserved_scope)", dialect_name="mysql")
        .join(ExamPointDefinition, ExamPointDefinition.id == KnowledgeObservedPoint.point_id)
        .where(*conditions)
    )
    total = int(
        db.scalar(
            select(func.count())
            .select_from(KnowledgeObservedPoint)
            .with_hint(
                KnowledgeObservedPoint, "FORCE INDEX (ix_kobserved_scope)", dialect_name="mysql"
            )
            .join(ExamPointDefinition, ExamPointDefinition.id == KnowledgeObservedPoint.point_id)
            .where(*conditions)
        )
        or 0
    )
    if anchor:
        query = query.where(
            or_(
                ExamPointDefinition.point_code > anchor["code"],
                and_(
                    ExamPointDefinition.point_code == anchor["code"],
                    ExamPointDefinition.id > anchor["id"],
                ),
            )
        )
    bounded_page = (
        query.order_by(ExamPointDefinition.point_code, ExamPointDefinition.id)
        .limit(limit + 1)
        .subquery()
    )
    rows = list(
        db.execute(
            select(
                bounded_page,
                _source_count(family_id, child_id, knowledge_id, bounded_page.c.id).label(
                    "source_count"
                ),
            ).order_by(bounded_page.c.point_code, bounded_page.c.id)
        )
    )
    page = rows[:limit]
    next_cursor = None
    if len(rows) > limit:
        last = page[-1]
        next_cursor = encode_cursor(
            scope, {"revision": revision, "code": last.point_code, "id": last.id}
        )
    return {
        "knowledge_id": knowledge_id,
        "canonical_identity": item.identity_key
        if is_canonical_identity(str(item.identity_key))
        else None,
        "revision": revision,
        "items": [_point_view(row) for row in page],
        "exact_total": total,
        "next_cursor": next_cursor,
    }


def decorate_cards(
    db: Session,
    family_id: str,
    child_id: str,
    cards: Sequence[dict],
    identities: dict[str, tuple[str, int]],
) -> None:
    """Three bounded statements; legacy-only pages make no extra queries."""
    if len(identities) > 170 or len(cards) > 340:
        raise ValueError("复习卡片超出单页范围")
    canonical = {key: value for key, value in identities.items() if is_canonical_identity(value[0])}
    for card in cards:
        identity = canonical.get(str(card["knowledge_id"]))
        card.update(
            canonical_identity=identity[0] if identity else None,
            observed_points_preview=[],
            observed_point_count=0 if identity else None,
            point_cursor=None,
            material_status=None,
        )
    if not canonical:
        return
    conditions = (
        KnowledgeObservedPoint.family_id == family_id,
        KnowledgeObservedPoint.child_id == child_id,
        KnowledgeObservedPoint.knowledge_id.in_(canonical),
        ExamPointDefinition.active.is_(True),
    )
    counts = {
        str(knowledge_id): int(count)
        for knowledge_id, count in db.execute(
            select(KnowledgeObservedPoint.knowledge_id, func.count())
            .with_hint(
                KnowledgeObservedPoint, "FORCE INDEX (ix_kobserved_scope)", dialect_name="mysql"
            )
            .join(ExamPointDefinition, ExamPointDefinition.id == KnowledgeObservedPoint.point_id)
            .where(*conditions)
            .group_by(KnowledgeObservedPoint.knowledge_id)
        ).all()
    }
    # Limit each tenant/child/knowledge prefix before collecting rows. A correlated
    # rank over every observed point would make a large single knowledge O(N²).
    prefixes = [
        select(
            KnowledgeObservedPoint.knowledge_id,
            ExamPointDefinition.id,
            ExamPointDefinition.point_code,
            ExamPointDefinition.name,
            ExamPointDefinition.rule,
        )
        .with_hint(KnowledgeObservedPoint, "FORCE INDEX (ix_kobserved_scope)", dialect_name="mysql")
        .join(ExamPointDefinition, ExamPointDefinition.id == KnowledgeObservedPoint.point_id)
        .where(
            KnowledgeObservedPoint.family_id == family_id,
            KnowledgeObservedPoint.child_id == child_id,
            KnowledgeObservedPoint.knowledge_id == knowledge_id,
            ExamPointDefinition.active.is_(True),
        )
        .order_by(ExamPointDefinition.point_code, ExamPointDefinition.id)
        .limit(3)
        .subquery()
        for knowledge_id in canonical
    ]
    selected = union_all(*(select(prefix) for prefix in prefixes)).subquery()
    rows = db.execute(
        select(
            selected,
            _source_count(family_id, child_id, selected.c.knowledge_id, selected.c.id).label(
                "source_count"
            ),
        )
        .order_by(
            selected.c.knowledge_id,
            selected.c.point_code,
            selected.c.id,
        )
        .limit(len(canonical) * 3)
    ).all()
    previews: dict[str, list[dict]] = {}
    for row in rows:
        previews.setdefault(str(row.knowledge_id), []).append(_point_view(row))
    material_prefixes = [
        select(ReviewMaterial.knowledge_id, ReviewMaterial.status)
        .where(
            ReviewMaterial.family_id == family_id,
            ReviewMaterial.child_id == child_id,
            ReviewMaterial.knowledge_id == knowledge_id,
            ReviewMaterial.status.in_(("queued", "running", "failed", "ready")),
        )
        .order_by(
            ReviewMaterial.status.in_(("queued", "running")).desc(),
            (ReviewMaterial.status == "failed").desc(),
            ReviewMaterial.created_at.desc(),
            ReviewMaterial.id.desc(),
        )
        .limit(1)
        .subquery()
        for knowledge_id in canonical
    ]
    selected_materials = union_all(*(select(prefix) for prefix in material_prefixes)).subquery()
    statuses = {
        str(knowledge_id): str(status)
        for knowledge_id, status in db.execute(select(selected_materials))
    }
    for card in cards:
        key = str(card["knowledge_id"])
        if key not in canonical:
            continue
        preview = previews.get(key, [])
        count = int(counts.get(key, 0))
        card["observed_points_preview"] = preview
        card["observed_point_count"] = count
        card["material_status"] = statuses.get(key, "needs_confirmation")
        if count > len(preview) and preview:
            last = preview[-1]
            card["point_cursor"] = encode_cursor(
                _cursor_scope(family_id, child_id, key),
                {"revision": canonical[key][1], "code": last["point_code"], "id": last["id"]},
            )
