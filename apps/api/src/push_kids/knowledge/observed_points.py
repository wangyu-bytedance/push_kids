"""Append confirmed scope without generating review feedback or learning facts."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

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
