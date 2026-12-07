"""Planning-owned consequences of an already validated knowledge status change."""

import json
from collections import defaultdict
from datetime import date
from hashlib import sha256
from typing import NotRequired, TypedDict

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from push_kids.children.service import ChildrenService
from push_kids.persistence.models import (
    DailyReviewPlan,
    DailyReviewPlanItem,
    ReviewItem,
    ReviewScheduleOverride,
)
from push_kids.planning.scheduling import refresh_future_due_stats, withdraw_pending
from push_kids.platform.time import local_date

MAX_RECOVERY_PLAN_ITEMS = 120


def reconcile_superseded(db: Session, family_id: str, child_id: str, knowledge_id: str) -> None:
    review = db.scalar(
        select(ReviewItem)
        .where(
            ReviewItem.family_id == family_id,
            ReviewItem.child_id == child_id,
            ReviewItem.knowledge_item_id == knowledge_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if review:
        manual = db.scalar(
            select(ReviewScheduleOverride.review_item_id).where(
                ReviewScheduleOverride.review_item_id == review.id,
                ReviewScheduleOverride.family_id == family_id,
                ReviewScheduleOverride.child_id == child_id,
            )
        )
        if not manual:
            withdraw_pending(db, family_id, child_id, str(review.id), local_date())
        review.state_version = int(review.state_version or 0) + 1
        db.flush()
        refresh_future_due_stats(db, family_id, child_id, local_date())
    ChildrenService.invalidate_review_inventory(db, family_id, child_id)


class PendingPlanSlot(TypedDict):
    id: str
    plan_id: str
    day: str
    minutes: int
    over_budget: NotRequired["OverBudgetPlan"]


class OverBudgetPlan(TypedDict):
    budget_minutes: int
    total_minutes: int
    members_digest: str


class SupersessionRecoveryConflict(RuntimeError):
    """The plan changed since supersession and cannot be undone automatically."""


def _members_digest(
    db: Session, family: str, child: str, plan_id: str, restore_ids: tuple[str, ...] = ()
) -> str:
    item = DailyReviewPlanItem
    rows = db.execute(
        select(item.id, item.review_item_id, item.state, item.ordinal, item.estimated_minutes)
        .where(
            item.family_id == family,
            item.child_id == child,
            item.plan_id == plan_id,
            or_(item.state != "rescheduled", item.id.in_(restore_ids)),
        )
        .order_by(item.id)
        .limit(MAX_RECOVERY_PLAN_ITEMS + 1)
    ).all()
    if len(rows) > MAX_RECOVERY_PLAN_ITEMS:
        raise SupersessionRecoveryConflict("review_plan_recovery_limit_exceeded")
    snapshot = [
        (slot_id, review_id, "pending" if slot_id in restore_ids else state, ordinal, minutes)
        for slot_id, review_id, state, ordinal, minutes in rows
    ]
    return sha256(json.dumps(snapshot, separators=(",", ":")).encode()).hexdigest()


def pending_supersession_slots(
    db: Session, family: str, child: str, review_id: str, *, limit: int
) -> list[PendingPlanSlot]:
    rows = db.execute(
        select(DailyReviewPlanItem, DailyReviewPlan)
        .join(DailyReviewPlan, DailyReviewPlan.id == DailyReviewPlanItem.plan_id)
        .where(
            DailyReviewPlan.family_id == family,
            DailyReviewPlan.child_id == child,
            DailyReviewPlan.plan_date >= local_date(),
            DailyReviewPlanItem.family_id == family,
            DailyReviewPlanItem.child_id == child,
            DailyReviewPlanItem.review_item_id == review_id,
            DailyReviewPlanItem.state == "pending",
        )
        .order_by(DailyReviewPlanItem.id)
        .limit(limit)
    ).all()
    slots: list[PendingPlanSlot] = []
    for item, plan in rows:
        slot: PendingPlanSlot = {
            "id": str(item.id),
            "plan_id": str(item.plan_id),
            "day": plan.plan_date.isoformat(),
            "minutes": int(item.estimated_minutes),
        }
        if plan.total_minutes > plan.budget_minutes:
            slot["over_budget"] = {
                "budget_minutes": int(plan.budget_minutes),
                "total_minutes": int(plan.total_minutes),
                "members_digest": _members_digest(db, family, child, str(plan.id)),
            }
        slots.append(slot)
    return slots


def restore_supersession_slots(
    db: Session, family: str, child: str, by_review: dict[str, list[PendingPlanSlot]]
) -> None:
    """Restore the migration's removed slots, preserving later changes to other slots."""
    by_plan: dict[str, list[tuple[PendingPlanSlot, DailyReviewPlanItem, DailyReviewPlan]]] = (
        defaultdict(list)
    )
    first_day = local_date()
    for review_id, slot in ((key, slot) for key, slots in by_review.items() for slot in slots):
        row = db.execute(
            select(DailyReviewPlanItem, DailyReviewPlan)
            .join(DailyReviewPlan, DailyReviewPlan.id == DailyReviewPlanItem.plan_id)
            .where(
                DailyReviewPlan.family_id == family,
                DailyReviewPlan.child_id == child,
                DailyReviewPlan.id == slot["plan_id"],
                DailyReviewPlanItem.family_id == family,
                DailyReviewPlanItem.child_id == child,
                DailyReviewPlanItem.review_item_id == review_id,
                DailyReviewPlanItem.id == slot["id"],
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        ).one_or_none()
        if row is None:
            raise SupersessionRecoveryConflict("review_plan_slot_missing")
        item, plan = row
        if (
            item.state != "rescheduled"
            or item.estimated_minutes != slot["minutes"]
            or plan.plan_date.isoformat() != slot["day"]
        ):
            raise SupersessionRecoveryConflict("review_plan_slot_changed")
        first_day = min(first_day, date.fromisoformat(slot["day"]))
        by_plan[slot["plan_id"]].append((slot, item, plan))
    for plan_id, rows in by_plan.items():
        plan = rows[0][2]
        assert plan.total_minutes is not None and plan.budget_minutes is not None
        restored_total = plan.total_minutes + sum(slot["minutes"] for slot, _, _ in rows)
        if restored_total > plan.budget_minutes:
            original = rows[0][0].get("over_budget")
            if (
                original is None
                or original["budget_minutes"] != plan.budget_minutes
                or original["total_minutes"] != restored_total
                or any(slot.get("over_budget") != original for slot, _, _ in rows)
                or _members_digest(
                    db, family, child, plan_id, tuple(slot["id"] for slot, _, _ in rows)
                )
                != original["members_digest"]
            ):
                raise SupersessionRecoveryConflict("review_plan_slot_changed")
        plan.total_minutes = restored_total
        for _, item, _ in rows:
            item.state = "pending"
    db.flush()
    refresh_future_due_stats(db, family, child, first_day)
