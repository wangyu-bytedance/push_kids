"""Append confirmed scope without generating review feedback or learning facts."""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.knowledge.batch_aggregation import SupportedTarget
from push_kids.knowledge.catalog_contracts import IdentityTarget, KnowledgeScope, ResolvedTarget
from push_kids.knowledge.catalog_repository import definition_id, validate_scope, verify_resolution
from push_kids.knowledge.identity import resolve_targets
from push_kids.knowledge.identity_models import (
    ExamPointDefinition,
    KnowledgeObservedEvidence,
    KnowledgeObservedPoint,
)
from push_kids.persistence.models import KnowledgeItem, KnowledgeOccurrence, LearningRecord
from push_kids.platform.errors import ConflictError, NotFoundError


def record_observed_points(
    db: Session,
    scope: KnowledgeScope,
    knowledge_id: str,
    occurrence_id: str,
    resolved: ResolvedTarget,
) -> tuple[str, ...]:
    """Caller owns all locks, final permission rechecks and transaction completion."""
    validate_scope(db, scope)
    verify_resolution(db, scope, resolved)
    allowed = db.scalar(
        select(KnowledgeOccurrence.id)
        .join(KnowledgeItem, KnowledgeItem.id == KnowledgeOccurrence.knowledge_item_id)
        .join(LearningRecord, LearningRecord.id == KnowledgeOccurrence.learning_record_id)
        .where(
            KnowledgeOccurrence.id == occurrence_id,
            KnowledgeOccurrence.family_id == scope.family_id,
            KnowledgeItem.id == knowledge_id,
            KnowledgeItem.family_id == scope.family_id,
            KnowledgeItem.child_id == scope.child_id,
            KnowledgeItem.subject_id == scope.subject_id,
            KnowledgeItem.identity_key == resolved.identity_key,
            LearningRecord.family_id == scope.family_id,
            LearningRecord.child_id == scope.child_id,
            LearningRecord.subject_id == scope.subject_id,
        )
    )
    if allowed is None:
        raise NotFoundError("学习来源不存在")
    if not resolved.points:
        return ()
    definitions = list(
        db.scalars(
            select(ExamPointDefinition).where(
                ExamPointDefinition.concept_id == definition_id(resolved.definition),
                ExamPointDefinition.point_code.in_([point.code for point in resolved.points]),
                ExamPointDefinition.active.is_(True),
            )
        )
    )
    if len(definitions) != len(resolved.points):
        raise ConflictError("考点定义未登记，请重新匹配")
    ids = [str(point.id) for point in definitions]
    observed = set(
        db.scalars(
            select(KnowledgeObservedPoint.point_id).where(
                KnowledgeObservedPoint.family_id == scope.family_id,
                KnowledgeObservedPoint.child_id == scope.child_id,
                KnowledgeObservedPoint.knowledge_id == knowledge_id,
                KnowledgeObservedPoint.point_id.in_(ids),
            )
        )
    )
    old_evidence = {
        (str(point_id), str(fragment_key))
        for point_id, fragment_key in db.execute(
            select(
                KnowledgeObservedEvidence.point_id, KnowledgeObservedEvidence.fragment_key
            ).where(
                KnowledgeObservedEvidence.family_id == scope.family_id,
                KnowledgeObservedEvidence.child_id == scope.child_id,
                KnowledgeObservedEvidence.occurrence_id == occurrence_id,
                KnowledgeObservedEvidence.point_id.in_(ids),
            )
        ).all()
    }
    # Derive each source link from its own observation. A union of actions on
    # the same object must not attribute every action to every source.
    support: dict[str, set[str]] = {}
    for fragment in resolved.evidence:
        if resolved.definition.source_kind == "parent_private":
            support[fragment.key] = {
                code for code, keys in resolved.point_evidence.items() if fragment.key in keys
            }
            continue
        observation = resolve_targets(
            scope,
            (
                IdentityTarget(
                    kind=resolved.definition.kind,
                    structured_identity=resolved.definition.structured_identity,
                    source_index=resolved.source_index,
                    evidence=(fragment,),
                ),
            ),
        )
        support[fragment.key] = {p.code for t in observation.ready for p in t.points}
    changed = False
    for point in definitions:
        if not any(point.point_code in codes for codes in support.values()):
            raise ConflictError("考点缺少可核对的直接来源")
        if point.id not in observed:
            changed = True
            db.add(
                KnowledgeObservedPoint(
                    family_id=scope.family_id,
                    child_id=scope.child_id,
                    knowledge_id=knowledge_id,
                    point_id=point.id,
                )
            )
        for fragment in resolved.evidence:
            key = (str(point.id), fragment.key)
            if key in old_evidence or point.point_code not in support[fragment.key]:
                continue
            changed = True
            db.add(
                KnowledgeObservedEvidence(
                    family_id=scope.family_id,
                    child_id=scope.child_id,
                    knowledge_id=knowledge_id,
                    occurrence_id=occurrence_id,
                    point_id=point.id,
                    fragment_key=fragment.key,
                    source=fragment.source,
                    image_index=fragment.image_index,
                    detail=fragment.detail,
                )
            )
            old_evidence.add(key)
    if changed:
        knowledge = db.scalar(
            select(KnowledgeItem)
            .where(
                KnowledgeItem.id == knowledge_id,
                KnowledgeItem.family_id == scope.family_id,
                KnowledgeItem.child_id == scope.child_id,
            )
            .with_for_update()
        )
        assert knowledge is not None
        knowledge.observed_scope_revision = int(knowledge.observed_scope_revision or 0) + 1
    db.flush()
    return tuple(ids)


def observe_supported_points(
    db: Session,
    scope: KnowledgeScope,
    *,
    knowledge_id: str,
    occurrence_id: str,
    semantic_key: str,
    concept_id: str,
    members: Sequence[SupportedTarget],
    allow_private_registration: bool,
) -> dict[str, str]:
    """Observe supported points only. The caller links each exact support to its occurrence."""
    from push_kids.knowledge.catalog_repository import reviewed_identities
    from push_kids.knowledge.identity import family_catalog_scope
    from push_kids.knowledge.identity_models import KnowledgeConceptDefinition

    binding = reviewed_identities(db, scope, [semantic_key], lock=True).get(semantic_key)
    if not binding or binding[0] != concept_id:
        raise ConflictError("定义已变化")
    item = db.scalar(
        select(KnowledgeItem)
        .join(KnowledgeOccurrence, KnowledgeOccurrence.knowledge_item_id == KnowledgeItem.id)
        .join(LearningRecord, LearningRecord.id == KnowledgeOccurrence.learning_record_id)
        .where(
            KnowledgeItem.family_id == scope.family_id,
            KnowledgeItem.child_id == scope.child_id,
            KnowledgeItem.subject_id == scope.subject_id,
            KnowledgeItem.id == knowledge_id,
            KnowledgeItem.identity_key == binding[1],
            KnowledgeOccurrence.id == occurrence_id,
            KnowledgeOccurrence.family_id == scope.family_id,
            LearningRecord.family_id == scope.family_id,
            LearningRecord.child_id == scope.child_id,
            LearningRecord.subject_id == scope.subject_id,
        )
        .with_for_update()
    )
    if not item or item.id != knowledge_id or item.identity_key != binding[1]:
        raise NotFoundError("学习来源不存在")
    points: dict[str, tuple[str, str]] = {}
    for member in members:
        if member.semantic != semantic_key or member.target.subject_id != scope.subject_id:
            raise ConflictError("考点不属于当前知识")
        for point in member.target.focus:
            if points.setdefault(point.code, (point.name, point.rule)) != (point.name, point.rule):
                raise ConflictError("考点定义不一致")
    if not points:
        return {}
    model = ExamPointDefinition
    existing = {
        str(p.point_code): p
        for p in db.scalars(
            select(model)
            .where(
                model.concept_id == concept_id,
                model.point_code.in_(points.keys()),
            )
            .order_by(model.point_code)
            .limit(len(points) + 1)
            .with_for_update()
        )
    }
    if set(existing) != set(points):
        private = db.scalar(
            select(KnowledgeConceptDefinition.id).where(
                KnowledgeConceptDefinition.id == concept_id,
                KnowledgeConceptDefinition.scope_key == family_catalog_scope(scope.family_id),
                KnowledgeConceptDefinition.family_id == scope.family_id,
                KnowledgeConceptDefinition.source_kind == "parent_private",
            )
        )
        if not allow_private_registration or private != concept_id:
            raise ConflictError("有未核对的考点")
    for code, (name, rule) in sorted(points.items()):
        p = existing.get(code)
        if p is None:
            existing[code] = model(concept_id=concept_id, point_code=code, name=name, rule=rule)
            db.add(existing[code])
        elif not p.active or (p.name, p.rule) != (name, rule):
            raise ConflictError("已登记考点发生变化")
    db.flush()
    ids = {code: str(p.id) for code, p in existing.items()}
    seen = set(
        db.scalars(
            select(KnowledgeObservedPoint.point_id)
            .where(
                KnowledgeObservedPoint.family_id == scope.family_id,
                KnowledgeObservedPoint.child_id == scope.child_id,
                KnowledgeObservedPoint.knowledge_id == knowledge_id,
                KnowledgeObservedPoint.point_id.in_(ids.values()),
            )
            .limit(len(ids))
        )
    )
    for pid in set(ids.values()) - seen:
        db.add(
            KnowledgeObservedPoint(
                family_id=scope.family_id,
                child_id=scope.child_id,
                knowledge_id=knowledge_id,
                point_id=pid,
            )
        )
    item.observed_scope_revision = int(item.observed_scope_revision or 0) + 1
    db.flush()
    return ids
