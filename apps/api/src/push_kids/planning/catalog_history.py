"""Planning operations for a parent-approved catalog refresh."""

from datetime import date

from sqlalchemy import case, func, select, update
from sqlalchemy.orm import Session, aliased

from push_kids.persistence.models import (
    DailyReviewPlanItem,
    KnowledgeItem,
    ReviewFeedback,
    ReviewHistoryLink,
    ReviewItem,
)
from push_kids.planning.policies import initial_review_state
from push_kids.planning.queue_state import initialize_queue
from push_kids.planning.supersession import PendingPlanSlot, restore_supersession_slots


def create_catalog_review(
    db: Session, target: KnowledgeItem, today: date, *, source_submission_id: str | None = None
) -> ReviewItem:
    state = initial_review_state(today, today)
    review = ReviewItem(
        family_id=target.family_id,
        child_id=target.child_id,
        knowledge_item_id=target.id,
        source_submission_id=source_submission_id,
        step=state.step,
        due_date=state.due_date,
        interval_days=state.interval_days,
        review_count=state.review_count,
    )
    initialize_queue(review, today)
    db.add(review)
    return review


def link_related_review(
    db: Session,
    target: KnowledgeItem,
    source: KnowledgeItem,
    review: ReviewItem,
    related_scope: str,
) -> None:
    if (
        target.id == source.id
        or source.id != review.knowledge_item_id
        or target.family_id != source.family_id
        or target.family_id != review.family_id
        or target.child_id != source.child_id
        or target.child_id != review.child_id
        or target.subject_id != source.subject_id
    ):
        raise ValueError("review_history_scope_mismatch")
    db.add(
        ReviewHistoryLink(
            family_id=target.family_id,
            child_id=target.child_id,
            target_knowledge_id=target.id,
            source_review_id=review.id,
            related_scope=related_scope,
        )
    )


def restore_catalog_slots(
    db: Session,
    family: str,
    child: str,
    slots: dict[str, list[PendingPlanSlot]],
    review_versions: dict[str, int],
) -> None:
    restore_supersession_slots(db, family, child, slots)
    item = DailyReviewPlanItem
    slot_ids = [slot["id"] for group in slots.values() for slot in group]
    db.execute(
        update(item)
        .where(
            item.family_id == family,
            item.child_id == child,
            item.id.in_(slot_ids),
            item.selection_kind == "early",
            item.selected_review_version.is_not(None),
        )
        .values(selected_review_version=case(review_versions, value=item.review_item_id))
    )


def linked_history(
    db: Session, family: str, child: str, target_id: str, *, after: str = "", limit: int = 25
) -> list[dict]:
    """Return an indexed page of related sources and their unchanged feedback totals."""
    if not 1 <= limit <= 25:
        raise ValueError("review_history_page_limit")
    link = ReviewHistoryLink
    source = aliased(KnowledgeItem)
    target = aliased(KnowledgeItem)
    review = ReviewItem
    feedback_count = (
        select(func.count(ReviewFeedback.id))
        .where(ReviewFeedback.family_id == family, ReviewFeedback.review_item_id == review.id)
        .correlate(review)
        .scalar_subquery()
    )
    rows = db.execute(
        select(
            link.source_review_id,
            link.related_scope,
            source.name.label("source_name"),
            feedback_count.label("feedback_count"),
        )
        .join(target, target.id == link.target_knowledge_id)
        .join(review, review.id == link.source_review_id)
        .join(source, source.id == review.knowledge_item_id)
        .where(
            link.family_id == family,
            link.child_id == child,
            link.target_knowledge_id == target_id,
            link.source_review_id > after,
            target.family_id == family,
            target.child_id == child,
            source.family_id == family,
            source.child_id == child,
            review.family_id == family,
            review.child_id == child,
            source.subject_id == target.subject_id,
        )
        .order_by(link.source_review_id)
        .limit(limit)
    ).mappings()
    return [dict(row) for row in rows]
