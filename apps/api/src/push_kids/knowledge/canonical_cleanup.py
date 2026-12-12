"""Delete only private canonical facts attributable to a frozen deletion scope."""

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from push_kids.knowledge.identity import family_catalog_scope
from push_kids.knowledge.identity_models import (
    ExamPointDefinition,
    KnowledgeConceptDefinition,
    KnowledgeObservedEvidence,
    KnowledgeObservedPoint,
    LegacyExamPointLink,
)
from push_kids.persistence.models import Child, Family, KnowledgeItem
from push_kids.platform.errors import ConflictError


def purge_canonical_data(
    db: Session,
    family_id: str,
    child_id: str | None,
    *,
    preserve_private_definitions: bool = False,
) -> None:
    """Run before formal knowledge deletion, inside the deletion owner's transaction.

    A child's definitions are family-owned. Only its formally used, unshared
    definitions may be removed; unattached private definitions are retained until
    whole-family deletion. Pending sibling intake conservatively retains these
    definitions as well. No query materializes an unbounded identifier list.
    """
    if child_id is None:
        frozen = db.scalar(
            select(Family.id).where(Family.id == family_id, Family.status == "deleting")
        )
    else:
        frozen = db.scalar(
            select(Child.id).where(
                Child.family_id == family_id,
                Child.id == child_id,
                Child.deleting.is_(True),
            )
        )
    if frozen is None:
        raise ConflictError("canonical_deletion_scope_not_frozen")
    if child_id is not None and preserve_private_definitions:
        return
    definition = KnowledgeConceptDefinition
    predicates = [
        definition.family_id == family_id,
        definition.scope_key == family_catalog_scope(family_id),
    ]
    identity = "cn:" + definition.definition_signature
    if child_id is not None:
        predicates.extend(
            (
                select(KnowledgeItem.id)
                .where(
                    KnowledgeItem.family_id == family_id,
                    KnowledgeItem.child_id == child_id,
                    KnowledgeItem.identity_key == identity,
                )
                .exists(),
                ~select(KnowledgeItem.id)
                .where(
                    KnowledgeItem.identity_key == identity,
                    or_(
                        KnowledgeItem.family_id != family_id,
                        KnowledgeItem.child_id != child_id,
                    ),
                )
                .exists(),
            )
        )
    # A foreign reference cannot authorize cascading its private evidence away.
    for model in (KnowledgeObservedPoint, KnowledgeObservedEvidence):
        outside = [model.family_id != family_id]
        if child_id is not None:
            outside.append(model.child_id != child_id)
        predicates.append(
            ~select(model.id)
            .join(ExamPointDefinition, ExamPointDefinition.id == model.point_id)
            .where(ExamPointDefinition.concept_id == definition.id, or_(*outside))
            .exists()
        )
    # Legacy links have no child ownership. Retain their definitions for a child
    # deletion; a whole-family deletion may cascade only its own links.
    legacy = select(LegacyExamPointLink.id).join(
        ExamPointDefinition, ExamPointDefinition.id == LegacyExamPointLink.point_id
    )
    legacy = legacy.where(ExamPointDefinition.concept_id == definition.id)
    if child_id is None:
        legacy = legacy.where(LegacyExamPointLink.family_id != family_id)
    predicates.append(~legacy.exists())
    db.execute(delete(definition).where(*predicates).execution_options(synchronize_session=False))
