"""Delete only private canonical facts attributable to a frozen deletion scope."""

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from push_kids.knowledge.catalog_repository import verified_mapping_key
from push_kids.knowledge.identity import family_catalog_scope
from push_kids.knowledge.identity_models import (
    DefinitionMap,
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
    # Existing v1 definitions without a map keep their original ownership rule.
    legacy = "cn:" + definition.definition_signature
    current = "cn2:" + definition.definition_signature
    mapped = select(DefinitionMap.id).where(DefinitionMap.concept_id == definition.id).exists()
    ownership: list = []
    if child_id is not None:
        ownership.extend(
            (
                select(KnowledgeItem.id)
                .where(
                    KnowledgeItem.family_id == family_id,
                    KnowledgeItem.child_id == child_id,
                    or_(
                        KnowledgeItem.identity_key == legacy, KnowledgeItem.identity_key == current
                    ),
                )
                .exists(),
                ~select(KnowledgeItem.id)
                .where(
                    or_(
                        KnowledgeItem.identity_key == legacy, KnowledgeItem.identity_key == current
                    ),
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
    links = select(LegacyExamPointLink.id).join(
        ExamPointDefinition, ExamPointDefinition.id == LegacyExamPointLink.point_id
    )
    links = links.where(ExamPointDefinition.concept_id == definition.id)
    if child_id is None:
        links = links.where(LegacyExamPointLink.family_id != family_id)
    predicates.append(~links.exists())
    if db.info.get("education_schema_ready") is not False:
        _purge_mapped(db, predicates + ownership, family_id, child_id)
        predicates.append(~mapped)
    if child_id is not None:
        predicates.extend(ownership)
        predicates.append(
            select(KnowledgeItem.id)
            .where(
                KnowledgeItem.family_id == family_id,
                KnowledgeItem.child_id == child_id,
                KnowledgeItem.identity_key == "cn:" + definition.definition_signature,
            )
            .exists()
        )
    db.execute(delete(definition).where(*predicates).execution_options(synchronize_session=False))


def _purge_mapped(db: Session, predicates: list, family_id: str, child_id: str | None) -> None:
    """Do not cascade through a missing, conflicting or unverifiable mapping."""
    from sqlalchemy.orm import aliased

    concept = KnowledgeConceptDefinition
    other = aliased(DefinitionMap)
    query = (
        select(concept, DefinitionMap)
        .join(DefinitionMap, DefinitionMap.concept_id == concept.id)
        .where(
            *predicates,
            ~select(other.id)
            .where(other.concept_id == concept.id, other.id != DefinitionMap.id)
            .exists(),
        )
        .order_by(concept.id)
        .limit(100)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    last = ""
    while rows := db.execute(query.where(concept.id > last)).all():
        last = str(rows[-1][0].id)
        candidates = {}
        for row, mapping in rows:
            key = verified_mapping_key(mapping, row)
            if (
                key
                and row.family_id == family_id
                and row.scope_key == family_catalog_scope(family_id)
            ):
                candidates[key] = (row.id, mapping.id)
        if child_id is not None and candidates:
            keys = db.scalars(
                select(KnowledgeItem.identity_key)
                .where(
                    KnowledgeItem.family_id == family_id,
                    KnowledgeItem.child_id == child_id,
                    KnowledgeItem.identity_key.in_(candidates.keys()),
                )
                .distinct()
                .limit(100)
            )
            candidates = {key: candidates[key] for key in keys if key in candidates}
        if candidates:
            ids, mapping_ids = zip(*candidates.values(), strict=True)
            db.execute(delete(DefinitionMap).where(DefinitionMap.id.in_(mapping_ids)))
            db.execute(delete(concept).where(concept.family_id == family_id, concept.id.in_(ids)))
