"""Bounded, read-only projection of an already selected daily review plan."""

from dataclasses import dataclass
from datetime import date

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from push_kids.persistence.models import (
    DailyReviewPlan,
    DailyReviewPlanItem,
    KnowledgeItem,
    ReviewItem,
    Subject,
)
from push_kids.platform.errors import ConflictError, NotFoundError


@dataclass(frozen=True)
class WorksheetPlanItem:
    id: str
    subject_id: str
    subject_name: str
    knowledge_name: str
    review_method: str
    state: str
    ordinal: int
    knowledge_id: str = ""


def selected_worksheet_items(
    db: Session,
    family_id: str,
    child_id: str,
    plan_id: str,
    day: date,
    *,
    current: bool = False,
) -> list[WorksheetPlanItem]:
    """Return at most 120 fixed items; lock current source rows in write phases."""
    plan_query = select(DailyReviewPlan.id).where(
        DailyReviewPlan.id == plan_id,
        DailyReviewPlan.family_id == family_id,
        DailyReviewPlan.child_id == child_id,
        DailyReviewPlan.plan_date == day,
        DailyReviewPlan.state == "active",
    )
    plan = db.scalar(plan_query.with_for_update() if current else plan_query)
    if plan is None:
        raise NotFoundError("没有找到当日复习计划")
    rows_query = (
        select(
            DailyReviewPlanItem.id,
            DailyReviewPlanItem.ordinal,
            DailyReviewPlanItem.state,
            Subject.id,
            Subject.name,
            KnowledgeItem.name,
            KnowledgeItem.review_method,
            KnowledgeItem.id,
        )
        .select_from(DailyReviewPlanItem)
        .join(
            ReviewItem,
            and_(
                ReviewItem.id == DailyReviewPlanItem.review_item_id,
                ReviewItem.family_id == family_id,
                ReviewItem.child_id == child_id,
            ),
        )
        .join(
            KnowledgeItem,
            and_(
                KnowledgeItem.id == ReviewItem.knowledge_item_id,
                KnowledgeItem.family_id == family_id,
                KnowledgeItem.child_id == child_id,
            ),
        )
        .join(
            Subject,
            and_(
                Subject.id == KnowledgeItem.subject_id,
                Subject.family_id == family_id,
                Subject.child_id == child_id,
            ),
        )
        .where(
            DailyReviewPlanItem.family_id == family_id,
            DailyReviewPlanItem.child_id == child_id,
            DailyReviewPlanItem.plan_id == plan_id,
            DailyReviewPlanItem.state.in_(("pending", "complete", "partial", "reinforce")),
            or_(DailyReviewPlanItem.state != "pending", ReviewItem.active.is_(True)),
            KnowledgeItem.review_status == "normal",
            Subject.kind == "learning",
            Subject.active.is_(True),
        )
        .order_by(DailyReviewPlanItem.ordinal, DailyReviewPlanItem.id)
        .limit(121)
    )
    rows = db.execute(rows_query.with_for_update() if current else rows_query).all()
    if len(rows) > 120:
        raise ConflictError("当日计划超出可处理范围")
    return [
        WorksheetPlanItem(
            id=item_id,
            subject_id=subject_id,
            subject_name=subject_name,
            knowledge_name=knowledge_name,
            review_method=review_method,
            state=state,
            ordinal=ordinal,
            knowledge_id=knowledge_id,
        )
        for (
            item_id,
            ordinal,
            state,
            subject_id,
            subject_name,
            knowledge_name,
            review_method,
            knowledge_id,
        ) in rows
    ]
