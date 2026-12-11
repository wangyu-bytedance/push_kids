"""Transaction-neutral, closed command for SPEC-20261207-REVIEW-START-TODAY-01.

The caller stores the content-free prepared preimage privately and owns commit.
No normal learning policy or historical catalog receipt is changed here.
"""

import hashlib
import json
from datetime import date, datetime
from typing import NoReturn

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from push_kids.children.service import ChildrenService
from push_kids.knowledge.catalog_receipt import get_receipt
from push_kids.persistence.models import (
    Child,
    DailyReviewPlan,
    DailyReviewPlanItem,
    Family,
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    LearningSubmission,
    ReviewFeedback,
    ReviewItem,
    ReviewScheduleChange,
    ReviewScheduleOverride,
    Subject,
)
from push_kids.planning.catalog_release import first_review_dates
from push_kids.planning.queue_projection import projection_drift, rebuild_projection
from push_kids.platform.errors import ConflictError
from push_kids.platform.time import local_date
from push_kids.review_worksheets.models import BankWorksheetPick, ReviewWorksheet

REVISION = "SPEC-20261207-REVIEW-START-TODAY-01"
START_ON = date(2026, 12, 7)
OLD_START = date(2026, 12, 8)
_SCHEDULE_FIELDS = ("due_date", "queue_eligible_on", "interval_days", "state_version", "updated_at")


def _digest(value) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, default=str, separators=(",", ":")).encode()
    ).hexdigest()


def _reject(code: str) -> NoReturn:
    raise ConflictError("catalog_reschedule_" + code)


def _bounded(db: Session, query, maximum: int, *, lock: bool = False):
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    rows = list(db.scalars(query.limit(maximum + 1)))
    if len(rows) > maximum:
        _reject("cap")
    return rows


def _facts(db: Session, family: str, child: str, knowledge_ids: list[str], *, lock: bool) -> dict:
    """Only hashes leave this function; no learning content enters audit/preimage."""
    facts = {}
    for model in (KnowledgeItem, LearningSubmission, LearningRecord, KnowledgeOccurrence):
        table = model.__table__
        condition = table.c.family_id == family
        condition &= (
            table.c.knowledge_item_id.in_(knowledge_ids)
            if model is KnowledgeOccurrence
            else table.c.child_id == child
        )
        query = select(table).where(condition).order_by(table.c.id).limit(128)
        if lock:
            query = query.with_for_update()
        rows = list(db.execute(query).mappings())
        expected = 126 if model in (KnowledgeItem, KnowledgeOccurrence) else 3
        if len(rows) != expected:
            _reject("learning_scope")
        facts[table.name] = _digest([dict(row) for row in rows])
    return facts


def _scope(db: Session, context: dict, *, lock: bool):
    family, child = context["family"], context["child"]
    if lock:
        owner = db.scalar(select(Family).where(Family.id == family).with_for_update())
        if owner is None or owner.status != "active":
            _reject("family")
    query = select(Child).where(Child.family_id == family, Child.id == child)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    profile = db.scalar(query)
    if (
        profile is None
        or not profile.active
        or profile.deleting
        or profile.daily_budget_minutes != 30
    ):
        _reject("child")
    receipt = get_receipt(db, family, child, context["catalog_digest"])
    if receipt is None or receipt["state"] != "verified" or receipt["start_on"] != str(OLD_START):
        _reject("receipt")
    bindings = receipt["new_ids"]
    if bindings != context["bindings"] or len(bindings) != 126:
        _reject("bindings")
    if (
        len({v["review_id"] for v in bindings.values()}) != 126
        or len({v["knowledge_id"] for v in bindings.values()}) != 126
    ):
        _reject("bindings")
    review_query = (
        select(ReviewItem)
        .where(ReviewItem.family_id == family, ReviewItem.child_id == child)
        .order_by(ReviewItem.id)
    )
    if lock:
        review_query = review_query.with_for_update().execution_options(populate_existing=True)
    reviews = _bounded(db, review_query, 126)
    by_id = {row.id: row for row in reviews}
    knowledge = _bounded(
        db,
        select(KnowledgeItem)
        .where(KnowledgeItem.family_id == family, KnowledgeItem.child_id == child)
        .order_by(KnowledgeItem.id),
        126,
        lock=lock,
    )
    by_knowledge = {row.id: row for row in knowledge}
    subjects = {
        row.id: row
        for row in _bounded(
            db,
            select(Subject).where(Subject.family_id == family, Subject.child_id == child),
            100,
            lock=lock,
        )
    }
    if len(reviews) != 126 or len(knowledge) != 126:
        _reject("scope")
    for binding in bindings.values():
        row = by_id.get(binding["review_id"])
        item = by_knowledge.get(binding["knowledge_id"])
        subject = subjects.get(item.subject_id) if item is not None else None
        if (
            row is None
            or item is None
            or row.knowledge_item_id != item.id
            or row.source_submission_id != binding["submission_id"]
            or subject is None
            or subject.kind != "learning"
            or not subject.active
            or item.review_status != "normal"
            or item.estimated_minutes != 5
        ):
            _reject("scope")
    records = _bounded(
        db,
        select(LearningRecord).where(
            LearningRecord.family_id == family, LearningRecord.child_id == child
        ),
        3,
        lock=lock,
    )
    submissions = _bounded(
        db,
        select(LearningSubmission).where(
            LearningSubmission.family_id == family, LearningSubmission.child_id == child
        ),
        3,
        lock=lock,
    )
    if {row.id for row in records} != {v["record_id"] for v in bindings.values()} or {
        row.id for row in submissions
    } != {v["submission_id"] for v in bindings.values()}:
        _reject("learning_scope")
    occurrences = _bounded(
        db,
        select(KnowledgeOccurrence).where(
            or_(
                KnowledgeOccurrence.learning_record_id.in_([row.id for row in records]),
                KnowledgeOccurrence.knowledge_item_id.in_(list(by_knowledge)),
            ),
        ),
        126,
        lock=lock,
    )
    if len(occurrences) != 126 or {row.knowledge_item_id for row in occurrences} != set(
        by_knowledge
    ):
        _reject("learning_scope")
    occurrence_by_knowledge = {row.knowledge_item_id: row for row in occurrences}
    if any(
        occurrence_by_knowledge[b["knowledge_id"]].family_id != family
        or occurrence_by_knowledge[b["knowledge_id"]].learning_record_id != b["record_id"]
        for b in bindings.values()
    ):
        _reject("learning_scope")
    facts = _facts(db, family, child, list(by_knowledge), lock=lock)
    return profile, by_id, facts


def _unused(db: Session, context: dict, reviews: dict, *, lock: bool = False) -> None:
    family, child, ids = context["family"], context["child"], list(reviews)
    for row in reviews.values():
        if (
            not row.active
            or row.step
            or row.review_count
            or row.heat_milli
            or row.lapse_count
            or row.last_reviewed_on is not None
            or row.last_offered_on is not None
            or row.last_feedback is not None
        ):
            _reject("progress")
    for model in (ReviewFeedback, ReviewScheduleOverride, DailyReviewPlanItem):
        query = select(model.review_item_id).where(model.review_item_id.in_(ids))
        if lock:
            query = query.with_for_update()
        if db.scalar(query.limit(1)) is not None:
            _reject("in_use")
    for worksheet_model in (ReviewWorksheet, BankWorksheetPick):
        query = (
            select(worksheet_model.id)
            .where(worksheet_model.family_id == family, worksheet_model.child_id == child)
            .limit(1)
        )
        if lock:
            query = query.with_for_update()
        if db.scalar(query) is not None:
            _reject("in_use")
    plans = _bounded(
        db,
        select(DailyReviewPlan).where(
            DailyReviewPlan.family_id == family, DailyReviewPlan.child_id == child
        ),
        1,
        lock=lock,
    )
    if any(
        plan.plan_date != START_ON
        or plan.materialization_state != "provisional_empty"
        or plan.total_minutes
        or plan.due_count
        for plan in plans
    ):
        _reject("plan")


def _snapshot(reviews: dict) -> dict:
    return {
        rid: {
            field: (str(value) if isinstance(value, (date, datetime)) else value)
            for field in _SCHEDULE_FIELDS
            if (value := getattr(row, field)) is not None
        }
        for rid, row in reviews.items()
    }


def _context(manifest: dict, db: Session) -> dict:
    receipt = get_receipt(db, manifest["family"], manifest["child"], manifest["digest"])
    if receipt is None:
        _reject("receipt")
    return {
        "revision": REVISION,
        "family": manifest["family"],
        "child": manifest["child"],
        "catalog_digest": manifest["digest"],
        "blueprint": manifest["blueprint"],
        "confirmed_on": str(local_date(datetime.fromisoformat(receipt["confirmed_at"]))),
        "bindings": receipt["new_ids"],
    }


def _valid(prepared: dict) -> None:
    if prepared.get("revision") != REVISION or prepared.get("digest") != _digest(
        {key: value for key, value in prepared.items() if key != "digest"}
    ):
        _reject("prepared_digest")
    dates = first_review_dates(prepared["blueprint"], START_ON)
    if set(dates) != set(prepared["bindings"]):
        _reject("blueprint")


def _key(context: dict, rid: str, restore: bool = False) -> str:
    verb = "restore" if restore else "start"
    return f"catalog-{verb}-20261207:{context['catalog_digest'][:16]}:{rid}"


def _audits(db: Session, context: dict, *, restore: bool = False, lock: bool = False) -> dict:
    ids = [value["review_id"] for value in context["bindings"].values()]
    rows = _bounded(
        db,
        select(ReviewScheduleChange).where(
            ReviewScheduleChange.family_id == context["family"],
            ReviewScheduleChange.idempotency_key.in_([_key(context, rid, restore) for rid in ids]),
        ),
        126,
        lock=lock,
    )
    return {row.review_item_id: row for row in rows}


def prepare(db: Session, manifest: dict) -> dict:
    """Read only; the prepared digest seals exact schedulable preimages and facts."""
    if local_date() != START_ON:
        _reject("day_changed")
    context = _context(manifest, db)
    _, reviews, facts = _scope(db, context, lock=False)
    _unused(db, context, reviews)
    old_dates = first_review_dates(context["blueprint"], OLD_START)
    if set(old_dates) != set(context["bindings"]) or any(
        reviews[value["review_id"]].due_date != old_dates[code]
        or reviews[value["review_id"]].state_version != 0
        for code, value in context["bindings"].items()
    ):
        _reject("baseline")
    if (
        db.scalar(
            select(ReviewScheduleChange.id)
            .where(ReviewScheduleChange.review_item_id.in_(list(reviews)))
            .limit(1)
        )
        is not None
    ):
        _reject("in_use")
    context.update(before=_snapshot(reviews), protected_facts=facts)
    context["digest"] = _digest(context)
    return context


def verify(db: Session, prepared: dict, *, lock: bool = False) -> dict:
    """Recognize durable audit without overwriting later parent feedback."""
    _valid(prepared)
    _, reviews, facts = _scope(db, prepared, lock=lock)
    audits = _audits(db, prepared, lock=lock)
    if set(audits) != set(reviews) or facts != prepared["protected_facts"]:
        _reject("verification")
    dates = first_review_dates(prepared["blueprint"], START_ON)
    for code, binding in prepared["bindings"].items():
        rid = binding["review_id"]
        audit = audits[rid]
        if (
            audit.request_fingerprint != prepared["digest"]
            or audit.child_id != prepared["child"]
            or audit.before_due_date != date.fromisoformat(prepared["before"][rid]["due_date"])
            or audit.after_due_date != dates[code]
            or audit.before_version != prepared["before"][rid]["state_version"]
            or audit.after_version != prepared["before"][rid]["state_version"] + 1
        ):
            _reject("audit")
    if projection_drift(db, prepared["family"], prepared["child"]):
        _reject("projection")
    restored = _audits(db, prepared, restore=True, lock=lock)
    if restored and set(restored) != set(reviews):
        _reject("partial_restore")
    return {
        "state": "restored" if restored else "verified",
        "reviews": 126,
        "dates_exact": all(
            reviews[b["review_id"]].due_date == dates[code]
            and reviews[b["review_id"]].queue_eligible_on == dates[code]
            and reviews[b["review_id"]].interval_days
            == max(1, (dates[code] - date.fromisoformat(prepared["confirmed_on"])).days)
            for code, b in prepared["bindings"].items()
        ),
        "projection_drift": 0,
        "first_due": str(START_ON),
        "last_due": str(max(dates.values())),
    }


def apply(db: Session, prepared: dict) -> dict:
    """Caller commits; all validation precedes the first business mutation."""
    _valid(prepared)
    _, reviews, facts = _scope(db, prepared, lock=True)
    existing = _audits(db, prepared, lock=True)
    if existing:
        result = verify(db, prepared, lock=True)
        if result["state"] == "restored":
            _reject("restored")
        return {**result, "state": "already_applied"}
    if local_date() != START_ON:
        _reject("day_changed")
    _unused(db, prepared, reviews, lock=True)
    if _snapshot(reviews) != prepared["before"] or facts != prepared["protected_facts"]:
        _reject("baseline")
    if (
        db.scalar(
            select(ReviewScheduleChange.id)
            .where(ReviewScheduleChange.review_item_id.in_(list(reviews)))
            .limit(1)
        )
        is not None
    ):
        _reject("in_use")
    dates = first_review_dates(prepared["blueprint"], START_ON)
    for code, binding in prepared["bindings"].items():
        row = reviews[binding["review_id"]]
        before = prepared["before"][row.id]
        row.due_date = row.queue_eligible_on = dates[code]
        row.interval_days = max(
            1, (dates[code] - date.fromisoformat(prepared["confirmed_on"])).days
        )
        row.state_version += 1
        db.add(
            ReviewScheduleChange(
                family_id=prepared["family"],
                child_id=prepared["child"],
                review_item_id=row.id,
                idempotency_key=_key(prepared, row.id),
                request_fingerprint=prepared["digest"],
                action="catalog_start",
                before_due_date=date.fromisoformat(before["due_date"]),
                after_due_date=row.due_date,
                before_version=before["state_version"],
                after_version=row.state_version,
                result_json=json.dumps(
                    {"revision": REVISION, "prepared_digest": prepared["digest"]}
                ),
            )
        )
    db.flush()
    rebuild_projection(db, prepared["family"], prepared["child"])
    ChildrenService.invalidate_review_inventory(db, prepared["family"], prepared["child"])
    db.flush()
    return {**verify(db, prepared, lock=True), "state": "applied"}


def restore(db: Session, prepared: dict) -> dict:
    """Guarded inverse; never erase an audit or overwrite any parent activity."""
    _valid(prepared)
    _, reviews, _ = _scope(db, prepared, lock=True)
    result = verify(db, prepared, lock=True)
    if result["state"] == "restored":
        return result
    _unused(db, prepared, reviews, lock=True)
    dates = first_review_dates(prepared["blueprint"], START_ON)
    if not result["dates_exact"] or any(
        reviews[b["review_id"]].due_date != dates[code]
        or reviews[b["review_id"]].state_version
        != prepared["before"][b["review_id"]]["state_version"] + 1
        for code, b in prepared["bindings"].items()
    ):
        _reject("restore_drift")
    for rid, row in reviews.items():
        before = prepared["before"][rid]
        current_due, current_version = row.due_date, row.state_version
        row.due_date = date.fromisoformat(before["due_date"])
        row.queue_eligible_on = (
            date.fromisoformat(before["queue_eligible_on"])
            if "queue_eligible_on" in before
            else None
        )
        row.interval_days = before["interval_days"]
        row.state_version += 1
        db.add(
            ReviewScheduleChange(
                family_id=prepared["family"],
                child_id=prepared["child"],
                review_item_id=rid,
                idempotency_key=_key(prepared, rid, True),
                request_fingerprint=prepared["digest"],
                action="catalog_restore",
                before_due_date=current_due,
                after_due_date=row.due_date,
                before_version=current_version,
                after_version=row.state_version,
                result_json=json.dumps(
                    {"revision": REVISION, "prepared_digest": prepared["digest"]}
                ),
            )
        )
    db.flush()
    rebuild_projection(db, prepared["family"], prepared["child"])
    ChildrenService.invalidate_review_inventory(db, prepared["family"], prepared["child"])
    db.flush()
    return {**verify(db, prepared, lock=True), "state": "restored"}
