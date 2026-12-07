"""Knowledge-owned history/context cleanup for the approved catalog reset."""

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from push_kids.knowledge.historical_models import HistoricalReviewBatch
from push_kids.knowledge.learning_context import KnowledgeInputClock, purge_context
from push_kids.persistence.models import Child
from push_kids.platform.errors import ConflictError, NotFoundError

_JOURNAL_CAP = 1000


def preflight_catalog_cleanup(db: Session, family_id: str, child_id: str) -> None:
    """Validate ownership without loading any private rollback payloads."""
    child = db.scalar(select(Child).where(Child.family_id == family_id, Child.id == child_id))
    if child is None:
        raise NotFoundError("child_not_found")
    for model in (HistoricalReviewBatch, KnowledgeInputClock):
        foreign = db.scalar(
            select(model.child_id)
            .where(
                model.child_id == child_id,
                model.family_id != family_id,
            )
            .limit(1)
        )
        if foreign is not None:
            raise ConflictError("catalog_knowledge_cross_scope_reference")
    count = (
        db.scalar(
            select(func.count())
            .select_from(HistoricalReviewBatch)
            .where(
                HistoricalReviewBatch.family_id == family_id,
                HistoricalReviewBatch.child_id == child_id,
            )
        )
        or 0
    )
    if count > _JOURNAL_CAP:
        raise ConflictError("catalog_knowledge_scope_limit")


def purge_catalog_cleanup(db: Session, family_id: str, child_id: str) -> None:
    """Remove old recovery journals and confirmation clock; never commit."""
    child = db.scalar(
        select(Child)
        .where(
            Child.family_id == family_id,
            Child.id == child_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if child is None:
        raise NotFoundError("child_not_found")
    if not child.active or not child.deleting:
        raise ConflictError("catalog_maintenance_required")
    preflight_catalog_cleanup(db, family_id, child_id)
    db.execute(
        delete(HistoricalReviewBatch).where(
            HistoricalReviewBatch.family_id == family_id,
            HistoricalReviewBatch.child_id == child_id,
        )
    )
    purge_context(db, family_id, child_id)
