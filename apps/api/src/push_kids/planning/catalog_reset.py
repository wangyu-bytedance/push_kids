"""Planning-owned contracts for the approved maintenance catalog replacement.

All mutations belong to the caller's transaction. The caller freezes the child,
purges worksheet dependents first, and owns learning records, media and unfreezing.
"""

from datetime import date

from sqlalchemy import and_, delete, func, not_, or_, select
from sqlalchemy.orm import Session

from push_kids.persistence.models import (
    Child,
    DailyReviewPlan,
    DailyReviewPlanItem,
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    ReviewEarlySlot,
    ReviewFeedback,
    ReviewFeedbackRequest,
    ReviewHistoryLink,
    ReviewItem,
    ReviewMemberCompletionReceipt,
    ReviewQueueEntry,
    ReviewScheduleChange,
    ReviewScheduleOverride,
    Subject,
)
from push_kids.planning.catalog_release import CATALOG_SIZE, first_review_dates
from push_kids.planning.queue_projection import rebuild_projection
from push_kids.planning.queue_state import initialize_queue
from push_kids.planning.service import PlanningService
from push_kids.platform.errors import ConflictError, NotFoundError

_INVENTORY_CAP = 1000
_PLAN_ITEM_CAP = 5000


def _maintenance_child(db: Session, family_id: str, child_id: str) -> None:
    child = db.scalar(
        select(Child)
        .where(Child.family_id == family_id, Child.id == child_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if child is None:
        raise NotFoundError("child_not_found")
    if not child.active or not child.deleting:
        raise ConflictError("catalog_maintenance_required")


def _has(db: Session, query) -> bool:
    return db.scalar(query.limit(1)) is not None


def _bounded_ids(db: Session, model, family_id: str, child_id: str) -> list[str]:
    # Every list subsequently materialized by the legacy purge contract has this
    # explicit maintenance cap. Aggregates never load the historical collection.
    scope = (model.family_id == family_id, model.child_id == child_id)
    count = db.scalar(select(func.count()).select_from(model).where(*scope)) or 0
    if count > _INVENTORY_CAP:
        raise ConflictError("catalog_scope_limit")
    return list(db.scalars(select(model.id).where(*scope).limit(_INVENTORY_CAP)))


def preflight_catalog_learning(db: Session, family_id: str, child_id: str) -> None:
    """Check learning-only ownership and caps before irreversible media cleanup."""
    if (
        db.scalar(select(Child.id).where(Child.family_id == family_id, Child.id == child_id))
        is None
    ):
        raise NotFoundError("child_not_found")
    knowledge_ids = _bounded_ids(db, KnowledgeItem, family_id, child_id)
    review_ids = _bounded_ids(db, ReviewItem, family_id, child_id)
    record_ids = _bounded_ids(db, LearningRecord, family_id, child_id)
    plan_ids = _bounded_ids(db, DailyReviewPlan, family_id, child_id)
    knowledge_scope = and_(
        KnowledgeItem.id.in_(knowledge_ids),
        Subject.family_id == family_id,
        Subject.child_id == child_id,
        Subject.kind == "learning",
    )
    valid_knowledge = db.scalar(
        select(func.count())
        .select_from(KnowledgeItem)
        .join(Subject, Subject.id == KnowledgeItem.subject_id)
        .where(knowledge_scope)
    )
    if valid_knowledge != len(knowledge_ids):
        raise ConflictError("catalog_nonlearning_scope")
    valid_records = db.scalar(
        select(func.count())
        .select_from(LearningRecord)
        .join(Subject, Subject.id == LearningRecord.subject_id)
        .where(
            LearningRecord.id.in_(record_ids),
            Subject.family_id == family_id,
            Subject.child_id == child_id,
            Subject.kind == "learning",
        )
    )
    if valid_records != len(record_ids):
        raise ConflictError("catalog_nonlearning_scope")
    valid_review = and_(
        ReviewItem.family_id == family_id,
        ReviewItem.child_id == child_id,
        ReviewItem.knowledge_item_id.in_(knowledge_ids),
    )
    if _has(
        db,
        select(ReviewItem.id).where(
            or_(ReviewItem.id.in_(review_ids), ReviewItem.knowledge_item_id.in_(knowledge_ids)),
            not_(valid_review),
        ),
    ):
        raise ConflictError("catalog_cross_scope_reference")

    touched_items = or_(
        DailyReviewPlanItem.plan_id.in_(plan_ids),
        DailyReviewPlanItem.review_item_id.in_(review_ids),
        and_(DailyReviewPlanItem.family_id == family_id, DailyReviewPlanItem.child_id == child_id),
    )
    valid_item = and_(
        DailyReviewPlanItem.family_id == family_id,
        DailyReviewPlanItem.child_id == child_id,
        DailyReviewPlanItem.plan_id.in_(plan_ids),
        DailyReviewPlanItem.review_item_id.in_(review_ids),
    )
    count = (
        db.scalar(select(func.count()).select_from(DailyReviewPlanItem).where(touched_items)) or 0
    )
    if count > _PLAN_ITEM_CAP:
        raise ConflictError("catalog_scope_limit")
    if _has(db, select(DailyReviewPlanItem.id).where(touched_items, not_(valid_item))):
        raise ConflictError("catalog_cross_scope_reference")
    touched_links = or_(
        ReviewHistoryLink.target_knowledge_id.in_(knowledge_ids),
        ReviewHistoryLink.source_review_id.in_(review_ids),
        and_(ReviewHistoryLink.family_id == family_id, ReviewHistoryLink.child_id == child_id),
    )
    valid_link = and_(
        ReviewHistoryLink.family_id == family_id,
        ReviewHistoryLink.child_id == child_id,
        ReviewHistoryLink.target_knowledge_id.in_(knowledge_ids),
        ReviewHistoryLink.source_review_id.in_(review_ids),
    )
    if _has(
        db, select(ReviewHistoryLink.target_knowledge_id).where(touched_links, not_(valid_link))
    ):
        raise ConflictError("catalog_cross_scope_reference")
    touched_occurrences = or_(
        KnowledgeOccurrence.knowledge_item_id.in_(knowledge_ids),
        KnowledgeOccurrence.learning_record_id.in_(record_ids),
    )
    valid_occurrence = and_(
        KnowledgeOccurrence.family_id == family_id,
        KnowledgeOccurrence.knowledge_item_id.in_(knowledge_ids),
        KnowledgeOccurrence.learning_record_id.in_(record_ids),
    )
    if _has(db, select(KnowledgeOccurrence.id).where(touched_occurrences, not_(valid_occurrence))):
        raise ConflictError("catalog_cross_scope_reference")
    for model in (ReviewFeedback, ReviewFeedbackRequest):
        if _has(
            db,
            select(model.id).where(
                model.review_item_id.in_(review_ids),
                model.family_id != family_id,
            ),
        ):
            raise ConflictError("catalog_cross_scope_reference")
    for scoped_model in (
        ReviewScheduleOverride,
        ReviewScheduleChange,
        ReviewQueueEntry,
        ReviewEarlySlot,
    ):
        scope = and_(scoped_model.family_id == family_id, scoped_model.child_id == child_id)
        linked = scoped_model.review_item_id.in_(review_ids)
        if _has(
            db,
            select(scoped_model.review_item_id).where(
                or_(scope, linked),
                not_(and_(scope, linked)),
            ),
        ):
            raise ConflictError("catalog_cross_scope_reference")
    receipt_scope = and_(
        ReviewMemberCompletionReceipt.family_id == family_id,
        ReviewMemberCompletionReceipt.child_id == child_id,
    )
    receipt_linked = ReviewMemberCompletionReceipt.review_id.in_(review_ids)
    if _has(
        db,
        select(ReviewMemberCompletionReceipt.review_id).where(
            or_(receipt_scope, receipt_linked),
            not_(and_(receipt_scope, receipt_linked)),
        ),
    ):
        raise ConflictError("catalog_cross_scope_reference")


def purge_catalog_learning(db: Session, family_id: str, child_id: str) -> None:
    """Delete frozen-child planning data, keeping unrelated business ownership.

    Subjects, child, daily tasks, activities, footprints and the shared member
    completion cursor survive. Worksheet dependents must be purged by their owner.
    """
    _maintenance_child(db, family_id, child_id)
    preflight_catalog_learning(db, family_id, child_id)
    db.execute(
        delete(ReviewHistoryLink).where(
            ReviewHistoryLink.family_id == family_id,
            ReviewHistoryLink.child_id == child_id,
        )
    )
    PlanningService.purge_data(db, family_id, child_id)


def seed_catalog_reviews(
    db: Session,
    family_id: str,
    child_id: str,
    code_to_review_id: dict[str, str],
    dates: dict[str, date],
    confirmed_on: date,
) -> None:
    """Seed first dates into exactly 126 fresh reviews; create no feedback or plans."""
    _maintenance_child(db, family_id, child_id)
    if (
        type(confirmed_on) is not date
        or len(code_to_review_id) != CATALOG_SIZE
        or len(set(code_to_review_id.values())) != CATALOG_SIZE
        or set(dates) != set(code_to_review_id)
        or any(type(day) is not date or day <= confirmed_on for day in dates.values())
    ):
        raise ConflictError("catalog_initial_date_or_mapping")
    start_on = min(dates.values())
    first_review_dates(
        [{"code": code, "offset": (day - start_on).days} for code, day in dates.items()], start_on
    )
    review_ids = list(code_to_review_id.values())
    rows = list(
        db.scalars(
            select(ReviewItem)
            .where(
                ReviewItem.family_id == family_id,
                ReviewItem.child_id == child_id,
                ReviewItem.id.in_(review_ids),
            )
            .with_for_update()
            .limit(CATALOG_SIZE + 1)
        )
    )
    total = db.scalar(
        select(func.count())
        .select_from(ReviewItem)
        .where(
            ReviewItem.family_id == family_id,
            ReviewItem.child_id == child_id,
        )
    )
    knowledge_count = db.scalar(
        select(func.count())
        .select_from(KnowledgeItem)
        .where(
            KnowledgeItem.family_id == family_id,
            KnowledgeItem.child_id == child_id,
        )
    )
    valid = db.scalar(
        select(func.count())
        .select_from(ReviewItem)
        .join(KnowledgeItem, KnowledgeItem.id == ReviewItem.knowledge_item_id)
        .join(Subject, Subject.id == KnowledgeItem.subject_id)
        .where(
            ReviewItem.id.in_(review_ids),
            KnowledgeItem.family_id == family_id,
            KnowledgeItem.child_id == child_id,
            Subject.family_id == family_id,
            Subject.child_id == child_id,
            Subject.kind == "learning",
            KnowledgeItem.estimated_minutes == 5,
        )
    )
    if (
        len(rows) != CATALOG_SIZE
        or total != CATALOG_SIZE
        or knowledge_count != CATALOG_SIZE
        or valid != CATALOG_SIZE
    ):
        raise ConflictError("catalog_review_scope")
    if any(
        not row.active
        or row.step != 0
        or row.review_count != 0
        or row.heat_milli != 0
        or row.lapse_count != 0
        or row.state_version != 0
        or row.last_reviewed_on is not None
        or row.last_offered_on is not None
        or row.last_feedback is not None
        for row in rows
    ):
        raise ConflictError("catalog_review_not_initial")
    for model in (
        ReviewFeedback,
        ReviewFeedbackRequest,
        ReviewScheduleOverride,
        ReviewScheduleChange,
        DailyReviewPlanItem,
    ):
        if _has(db, select(model.review_item_id).where(model.review_item_id.in_(review_ids))):
            raise ConflictError("catalog_review_not_initial")
    if _has(
        db,
        select(DailyReviewPlan.id).where(
            DailyReviewPlan.family_id == family_id,
            DailyReviewPlan.child_id == child_id,
        ),
    ) or _has(
        db,
        select(ReviewHistoryLink.source_review_id).where(
            or_(
                ReviewHistoryLink.source_review_id.in_(review_ids),
                ReviewHistoryLink.target_knowledge_id.in_([row.knowledge_item_id for row in rows]),
            ),
        ),
    ):
        raise ConflictError("catalog_review_not_initial")
    by_id = {row.id: row for row in rows}
    for code, review_id in code_to_review_id.items():
        review = by_id[review_id]
        review.due_date = dates[code]
        review.interval_days = (dates[code] - confirmed_on).days
        initialize_queue(review, confirmed_on)
    db.flush()
    rebuild_projection(db, family_id, child_id)
