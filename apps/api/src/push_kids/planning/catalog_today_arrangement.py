"""Closed, transaction-neutral maintenance for ADD-THREE-TODAY-SPEC-02.

Caller owns commit/rollback and private preimages. Only planning rows are written.
"""

import hashlib
import json
from collections.abc import Callable
from datetime import date, datetime
from typing import NoReturn
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.children.service import ChildrenService
from push_kids.knowledge.review_queries import material_questions, material_scope
from push_kids.persistence.models import (
    Child,
    DailyReviewPlan,
    DailyReviewPlanItem,
    Family,
    KnowledgeItem,
    ReviewFeedback,
    ReviewItem,
    ReviewScheduleChange,
    ReviewScheduleOverride,
    Subject,
)
from push_kids.planning.queue_projection import projection_drift, rebuild_projection
from push_kids.planning.queue_state import record_offered
from push_kids.platform.errors import ConflictError
from push_kids.platform.time import local_date

REVISION = "ADD-THREE-TODAY-SPEC-02"
DAY = date(2026, 12, 8)
_PLAN_FIELDS = (
    "total_minutes",
    "due_count",
    "eligible_subject_count",
    "covered_subject_count",
    "earliest_due",
    "evaluated_inventory_revision",
    "state",
    "updated_at",
)


def _digest(value) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode()
    ).hexdigest()


def _reject(reason: str) -> NoReturn:
    raise ConflictError("catalog_today_" + reason)


def _row(row) -> dict:
    return {
        column.name: value.isoformat() if isinstance(value, (date, datetime)) else value
        for column in row.__table__.columns
        for value in (getattr(row, column.name),)
    }


def _rows(db: Session, query, cap: int, lock: bool):
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    rows = list(db.scalars(query.limit(cap + 1)))
    if len(rows) > cap:
        _reject("cap")
    return rows


def _source(source: dict) -> dict:
    if not isinstance(source, dict) or source.get("day") != str(DAY):
        _reject("source")
    if source.get("revision", REVISION) != REVISION:
        _reject("revision")
    if any(
        not isinstance(source.get(key), str) or not 0 < len(source[key]) <= 80
        for key in ("family", "child")
    ):
        _reject("scope")
    targets = source.get("targets")
    if not isinstance(targets, list) or len(targets) != 3:
        _reject("targets")
    for target in targets:
        if (
            not isinstance(target, dict)
            or any(
                not isinstance(target.get(key), str) or not 0 < len(target[key]) <= 36
                for key in ("review_id", "knowledge_id", "material_id")
            )
            or type(target.get("expected_version")) is not int
            or target["expected_version"] < 0
        ):
            _reject("targets")
    if any(
        len({target[key] for target in targets}) != 3
        for key in ("review_id", "knowledge_id", "material_id")
    ):
        _reject("targets")
    return {
        "revision": REVISION,
        "family": source["family"],
        "child": source["child"],
        "day": str(DAY),
        "targets": sorted(
            [
                {
                    key: target[key]
                    for key in ("review_id", "knowledge_id", "material_id", "expected_version")
                }
                for target in targets
            ],
            key=lambda target: target["review_id"],
        ),
    }


def _valid(prepared: dict) -> None:
    _source(prepared)
    if prepared.get("digest") != _digest({k: v for k, v in prepared.items() if k != "digest"}):
        _reject("prepared_digest")
    if (
        len(prepared.get("added_item_ids", [])) != 3
        or len(set(prepared["added_item_ids"])) != 3
        or len(prepared.get("audit_keys", [])) != 3
        or len(set(prepared["audit_keys"])) != 3
    ):
        _reject("prepared_ids")


def _collect(db: Session, context: dict, *, lock: bool):
    family, child = context["family"], context["child"]
    owners = _rows(db, select(Family).where(Family.id == family), 1, lock)
    profiles = _rows(db, select(Child).where(Child.family_id == family, Child.id == child), 1, lock)
    if not owners or owners[0].status != "active" or not profiles:
        _reject("scope")
    profile = profiles[0]
    if not profile.active or profile.deleting or profile.daily_budget_minutes != 30:
        _reject("child")
    ids = [target["review_id"] for target in context["targets"]]
    targets = _rows(
        db,
        select(ReviewItem)
        .where(ReviewItem.family_id == family, ReviewItem.child_id == child, ReviewItem.id.in_(ids))
        .order_by(ReviewItem.id),
        3,
        lock,
    )
    if len(targets) != 3:
        _reject("scope")
    plans = _rows(
        db,
        select(DailyReviewPlan).where(
            DailyReviewPlan.family_id == family,
            DailyReviewPlan.child_id == child,
            DailyReviewPlan.plan_date == DAY,
        ),
        1,
        lock,
    )
    if not plans:
        _reject("plan")
    plan = plans[0]
    if plan.materialization_state != "fixed_due" or plan.budget_minutes != 30:
        _reject("plan")
    items = _rows(
        db,
        select(DailyReviewPlanItem)
        .where(
            DailyReviewPlanItem.family_id == family,
            DailyReviewPlanItem.child_id == child,
            DailyReviewPlanItem.plan_id == plan.id,
        )
        .order_by(DailyReviewPlanItem.ordinal, DailyReviewPlanItem.id),
        120,
        lock,
    )
    reviews = _rows(
        db,
        select(ReviewItem)
        .where(ReviewItem.family_id == family, ReviewItem.child_id == child)
        .order_by(ReviewItem.id),
        124,
        lock,
    )
    knowledge = _rows(
        db,
        select(KnowledgeItem)
        .where(KnowledgeItem.family_id == family, KnowledgeItem.child_id == child)
        .order_by(KnowledgeItem.id),
        124,
        lock,
    )
    subjects = _rows(
        db,
        select(Subject)
        .where(Subject.family_id == family, Subject.child_id == child)
        .order_by(Subject.id),
        100,
        lock,
    )
    by_knowledge = {row.id: row for row in knowledge}
    by_subject = {row.id: row for row in subjects}
    subject_ids = set()
    materials = {}
    for binding, review in zip(context["targets"], targets, strict=True):
        item = by_knowledge.get(binding["knowledge_id"])
        subject = by_subject.get(item.subject_id) if item is not None else None
        if (
            review.knowledge_item_id != binding["knowledge_id"]
            or item is None
            or subject is None
            or not subject.active
            or subject.kind != "learning"
            or item.review_status != "normal"
            or item.estimated_minutes != 5
        ):
            _reject("knowledge")
        subject_ids.add(subject.id)
        material, material_child = material_scope(db, family, binding["material_id"], lock=lock)
        if (
            material_child.id != child
            or material.knowledge_id != item.id
            or material.status != "ready"
        ):
            _reject("material")
        card = material_questions(db, family, material.id, None, 120, False)
        if not card["questions"] or card["next_cursor"] is not None:
            _reject("questions")
        materials[item.id] = {"material": _digest(_row(material)), "questions": _digest(card)}
    if len(subject_ids) != 3:
        _reject("subjects")
    all_ids = [review.id for review in reviews]
    feedback = _rows(
        db,
        select(ReviewFeedback)
        .where(ReviewFeedback.family_id == family, ReviewFeedback.review_item_id.in_(all_ids))
        .order_by(ReviewFeedback.id),
        512,
        lock,
    )
    overrides = _rows(
        db,
        select(ReviewScheduleOverride)
        .where(
            ReviewScheduleOverride.family_id == family,
            ReviewScheduleOverride.child_id == child,
            ReviewScheduleOverride.review_item_id.in_(ids),
        )
        .order_by(ReviewScheduleOverride.review_item_id),
        3,
        lock,
    )
    occupied = _rows(
        db,
        select(DailyReviewPlanItem)
        .where(
            DailyReviewPlanItem.family_id == family,
            DailyReviewPlanItem.child_id == child,
            DailyReviewPlanItem.review_item_id.in_(ids),
            DailyReviewPlanItem.plan_id != plan.id,
        )
        .order_by(DailyReviewPlanItem.id),
        120,
        lock,
    )
    if overrides or occupied or any(row.review_item_id in ids for row in feedback):
        _reject("parent_activity")
    audits = _rows(
        db,
        select(ReviewScheduleChange)
        .where(
            ReviewScheduleChange.family_id == family,
            ReviewScheduleChange.child_id == child,
            ReviewScheduleChange.review_item_id.in_(ids),
        )
        .order_by(ReviewScheduleChange.id),
        124,
        lock,
    )
    own = [row for row in audits if row.idempotency_key in context.get("audit_keys", [])]
    protected = {
        "knowledge": _digest([_row(row) for row in knowledge]),
        "subjects": _digest([_row(row) for row in subjects]),
        "materials": materials,
        "feedback": _digest([_row(row) for row in feedback]),
        "other_reviews": _digest([_row(row) for row in reviews if row.id not in ids]),
        "other_audits": _digest([_row(row) for row in audits if row not in own]),
    }
    snapshot = {
        "child": _row(profile),
        "plan": _row(plan),
        "targets": {row.id: _row(row) for row in targets},
        "items": [_row(row) for row in items],
        "protected": protected,
    }
    return profile, plan, targets, items, own, snapshot


def _initial(context, profile, plan, targets, items) -> None:
    if (
        len(items) != 3
        or any(item.state != "complete" or item.estimated_minutes != 5 for item in items)
        or plan.total_minutes != 15
        or plan.due_count < 0
        or plan.total_minutes + 15 > min(plan.budget_minutes, profile.daily_budget_minutes)
    ):
        _reject("baseline_plan")
    for binding, row in zip(context["targets"], targets, strict=True):
        if (
            not row.active
            or row.due_date <= DAY
            or row.state_version != binding["expected_version"]
            or row.step
            or row.review_count
            or row.heat_milli
            or row.lapse_count
            or row.last_reviewed_on is not None
            or row.last_feedback is not None
            or row.last_offered_on is not None
        ):
            _reject("baseline_review")


def prepare(db: Session, source: dict) -> dict:
    """No writes. Seal the exact bounded preimage and allocate operation identities."""
    context = _source(source)
    if local_date() != DAY:
        _reject("day_changed")
    profile, plan, targets, items, _, snapshot = _collect(db, context, lock=False)
    _initial(context, profile, plan, targets, items)
    if projection_drift(db, context["family"], context["child"]):
        _reject("projection")
    context.update(
        plan_id=plan.id,
        operation_id=str(uuid4()),
        added_item_ids=[str(uuid4()) for _ in range(3)],
        before=snapshot,
    )
    context["fingerprint"] = _digest(context)
    context["audit_keys"] = [
        f"catalog-today:{context['fingerprint'][:20]}:{row.id}" for row in targets
    ]
    context["digest"] = _digest(context)
    return context


def _receipt(audits: list, prepared: dict) -> dict:
    if len(audits) != 3 or {row.idempotency_key for row in audits} != set(prepared["audit_keys"]):
        _reject("audit")
    receipts = []
    for row in audits:
        before = prepared["before"]["targets"].get(row.review_item_id)
        if (
            before is None
            or row.request_fingerprint != prepared["fingerprint"]
            or row.action != "catalog_today"
            or row.before_version != before["state_version"]
            or row.after_version != before["state_version"] + 1
            or str(row.before_due_date) != before["due_date"]
            or row.after_due_date != DAY
        ):
            _reject("audit")
        receipts.append(json.loads(row.result_json))
    if any(value != receipts[0] for value in receipts):
        _reject("audit")
    return receipts[0]


def _preserved(prepared: dict, snapshot: dict) -> None:
    before = prepared["before"]
    original_ids = {row["id"] for row in before["items"]}
    originals = [row for row in snapshot["items"] if row["id"] in original_ids]
    if originals != before["items"] or snapshot["protected"] != before["protected"]:
        _reject("protected_drift")
    for field, value in before["plan"].items():
        if field not in _PLAN_FIELDS and snapshot["plan"][field] != value:
            _reject("protected_plan_drift")


def verify(db: Session, prepared: dict, *, lock: bool = False) -> dict:
    """Read-only strict postimage verification; later parent activity is a conflict."""
    _valid(prepared)
    _, _, _, _, audits, snapshot = _collect(db, prepared, lock=lock)
    _preserved(prepared, snapshot)
    receipt = _receipt(audits, prepared)
    if receipt["snapshot_digest"] != _digest(snapshot):
        _reject("postimage_drift")
    if projection_drift(db, prepared["family"], prepared["child"], lock=lock):
        _reject("projection")
    return {
        "state": receipt["state"],
        "added_count": 3,
        "total_minutes": snapshot["plan"]["total_minutes"],
        "projection_drift": 0,
    }


def apply(
    db: Session,
    prepared: dict,
    *,
    protect: Callable[[Session, dict], None] | None = None,
) -> dict:
    """Validate before mutation; caller rolls back the transaction on any exception."""
    _valid(prepared)
    if protect is None:
        _reject("protection_required")
    if local_date() != DAY:
        _reject("day_changed")
    profile, plan, targets, items, audits, snapshot = _collect(db, prepared, lock=True)
    protect(db, prepared)
    if local_date() != DAY:
        _reject("day_changed")
    if audits:
        result = verify(db, prepared, lock=True)
        if result["state"] == "restored":
            _reject("restored")
        return {**result, "state": "already_applied"}
    if plan.id != prepared["plan_id"] or snapshot != prepared["before"]:
        _reject("baseline_drift")
    _initial(prepared, profile, plan, targets, items)
    if plan.total_minutes + 15 > min(plan.budget_minutes, profile.daily_budget_minutes):
        _reject("budget")
    for index, row in enumerate(targets):
        row.due_date = row.queue_eligible_on = DAY
        knowledge = db.get(KnowledgeItem, row.knowledge_item_id)
        assert knowledge is not None
        row.interval_days = max(1, (DAY - local_date(knowledge.created_at)).days)
        row.state_version += 1
        db.add(
            DailyReviewPlanItem(
                id=prepared["added_item_ids"][index],
                family_id=prepared["family"],
                child_id=prepared["child"],
                plan_id=plan.id,
                review_item_id=row.id,
                ordinal=max(item.ordinal for item in items) + index + 1,
                estimated_minutes=5,
                state="pending",
                selection_kind="due",
                original_due_date=DAY,
                selected_review_version=row.state_version,
            )
        )
    covered = set()
    for rid in [row.id for row in targets] + [item.review_item_id for item in items]:
        review = db.get(ReviewItem, rid)
        assert review is not None
        knowledge = db.get(KnowledgeItem, review.knowledge_item_id)
        assert knowledge is not None
        covered.add(knowledge.subject_id)
    plan.total_minutes += 15
    plan.due_count += 3
    plan.eligible_subject_count = len(covered)
    plan.covered_subject_count = len(covered)
    plan.earliest_due = min(plan.earliest_due or DAY, DAY)
    plan.state = "active"
    record_offered(db, prepared["family"], prepared["child"], [row.id for row in targets], DAY)
    ChildrenService.invalidate_review_inventory(db, prepared["family"], prepared["child"])
    plan.evaluated_inventory_revision = profile.review_inventory_revision
    db.flush()
    rebuild_projection(db, prepared["family"], prepared["child"])
    after = _collect(db, prepared, lock=True)[-1]
    _preserved(prepared, after)
    result_json = json.dumps(
        {
            "revision": REVISION,
            "state": "verified",
            "snapshot_digest": _digest(after),
            "plan_id": plan.id,
            "added_item_ids": prepared["added_item_ids"],
        },
        sort_keys=True,
    )
    for index, row in enumerate(targets):
        before = prepared["before"]["targets"][row.id]
        db.add(
            ReviewScheduleChange(
                family_id=prepared["family"],
                child_id=prepared["child"],
                review_item_id=row.id,
                idempotency_key=prepared["audit_keys"][index],
                request_fingerprint=prepared["fingerprint"],
                action="catalog_today",
                before_due_date=date.fromisoformat(before["due_date"]),
                after_due_date=DAY,
                before_version=before["state_version"],
                after_version=row.state_version,
                result_json=result_json,
            )
        )
    db.flush()
    return {**verify(db, prepared, lock=True), "state": "applied"}


def rollback(
    db: Session, prepared: dict, *, protect: Callable[[Session, dict], None] | None = None
) -> dict:
    """Guarded inverse; caller supplies cross-owner protection before and after deletion."""
    _valid(prepared)
    if protect is None:
        _reject("protection_required")
    profile, plan, targets, items, audits, _ = _collect(db, prepared, lock=True)
    protect(db, prepared)
    result = verify(db, prepared, lock=True)
    if result["state"] == "restored":
        return result
    for item in items:
        if item.id in prepared["added_item_ids"]:
            if item.state != "pending":
                _reject("parent_activity")
            db.delete(item)
    for row in targets:
        before = prepared["before"]["targets"][row.id]
        row.due_date = date.fromisoformat(before["due_date"])
        row.queue_eligible_on = (
            date.fromisoformat(before["queue_eligible_on"]) if before["queue_eligible_on"] else None
        )
        row.last_offered_on = (
            date.fromisoformat(before["last_offered_on"]) if before["last_offered_on"] else None
        )
        row.interval_days = before["interval_days"]
        row.state_version += 1
    for field in _PLAN_FIELDS:
        value = prepared["before"]["plan"][field]
        if value is not None and field == "earliest_due":
            value = date.fromisoformat(value)
        elif value is not None and field == "updated_at":
            value = datetime.fromisoformat(value)
        setattr(plan, field, value)
    ChildrenService.invalidate_review_inventory(db, prepared["family"], prepared["child"])
    plan.evaluated_inventory_revision = profile.review_inventory_revision
    db.flush()
    rebuild_projection(db, prepared["family"], prepared["child"])
    after = _collect(db, prepared, lock=True)[-1]
    _preserved(prepared, after)
    for audit in audits:
        receipt = json.loads(audit.result_json)
        receipt.update(state="restored", snapshot_digest=_digest(after))
        audit.result_json = json.dumps(receipt, sort_keys=True)
    db.flush()
    protect(db, prepared)
    return verify(db, prepared, lock=True)
