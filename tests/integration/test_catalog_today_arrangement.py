"""Closed three-target operation, using synthetic data and real database writes."""

import json
from datetime import UTC, date, datetime, timedelta

import pytest
from push_kids.knowledge.review_models import ReviewMaterial, ReviewQuestion
from push_kids.persistence.models import (
    Base,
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
from push_kids.planning import catalog_today_arrangement as operation
from push_kids.planning.queue_projection import projection_drift, rebuild_projection
from push_kids.platform import time as platform_time
from push_kids.platform.errors import ConflictError
from push_kids.platform.time import utcnow
from push_kids.review_worksheets.models import BankWorksheetPick
from sqlalchemy import event, func, select

DAY = date(2026, 12, 8)


@pytest.fixture(autouse=True)
def catalog_clock(monkeypatch):
    class CatalogDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            fixed = datetime(2026, 12, 8, 6, tzinfo=UTC)
            return fixed.astimezone(tz) if tz is not None else fixed.replace(tzinfo=None)

    monkeypatch.setattr(platform_time, "datetime", CatalogDateTime)


def seed_today(app, family_headers, child):
    app.state.database.session_factory.configure(info={"review_materials_enabled": True})
    family, cid = family_headers["X-Family-ID"], child["id"]
    source = {"family": family, "child": cid, "day": str(DAY), "targets": []}
    with app.state.database.session_factory.begin() as db:
        if db.get(Family, family) is None:
            db.add(Family(id=family, display_name="合成家庭"))
        db.get(Child, cid).daily_budget_minutes = 30
        subjects = [
            Subject(family_id=family, child_id=cid, name=name, kind="learning")
            for name in ("语文", "数学", "英语")
        ]
        db.add_all(subjects)
        db.flush()
        plan = DailyReviewPlan(
            family_id=family,
            child_id=cid,
            plan_date=DAY,
            budget_minutes=30,
            total_minutes=15,
            due_count=3,
            eligible_subject_count=3,
            covered_subject_count=3,
            earliest_due=DAY,
            materialization_state="fixed_due",
        )
        db.add(plan)
        db.flush()
        for i in range(6):
            knowledge = KnowledgeItem(
                family_id=family,
                child_id=cid,
                subject_id=subjects[i % 3].id,
                name=f"合成知识{i}",
                normalized_name=f"合成知识{i}",
                estimated_minutes=5,
                created_at=utcnow(),
            )
            db.add(knowledge)
            db.flush()
            review = ReviewItem(
                family_id=family,
                child_id=cid,
                knowledge_item_id=knowledge.id,
                due_date=DAY + timedelta(days=1 + i % 2),
                interval_days=1 + i % 2,
                queue_eligible_on=DAY + timedelta(days=1 + i % 2),
            )
            db.add(review)
            db.flush()
            if i < 3:
                review.review_count = 1
                review.last_reviewed_on = DAY
                db.add(
                    ReviewFeedback(family_id=family, review_item_id=review.id, action="complete")
                )
                db.add(
                    DailyReviewPlanItem(
                        family_id=family,
                        child_id=cid,
                        plan_id=plan.id,
                        review_item_id=review.id,
                        ordinal=i,
                        estimated_minutes=5,
                        state="complete",
                    )
                )
            else:
                source["targets"].append(
                    {"review_id": review.id, "knowledge_id": knowledge.id, "expected_version": 0}
                )
            material = ReviewMaterial(
                family_id=family,
                child_id=cid,
                knowledge_id=knowledge.id,
                source_key=knowledge.id,
                name="合成",
                subject_name="合成",
                status="ready",
            )
            db.add(material)
            db.flush()
            if i >= 3:
                source["targets"][-1]["material_id"] = material.id
            db.add(
                ReviewQuestion(
                    family_id=family,
                    child_id=cid,
                    material_id=material.id,
                    knowledge_id=knowledge.id,
                    exam_point_id="synthetic",
                    exam_point_key="synthetic",
                    exam_point_label="合成考点",
                    ordinal=0,
                    prompt="合成题",
                    answer="合成答案",
                    explanation="合成解析",
                )
            )
        db.flush()
        rebuild_projection(db, family, cid)
    return source


def prepared_arrangement(app, family_headers, child):
    source = seed_today(app, family_headers, child)
    with app.state.database.session_factory() as db:
        return operation.prepare(db, source)


def snapshot(app):
    """Synthetic whole-database facts: rejected operations must leave every row unchanged."""
    with app.state.database.session_factory() as db:
        return {
            table.name: [
                dict(row)
                for row in db.execute(select(table).order_by(*table.primary_key.columns)).mappings()
            ]
            for table in Base.metadata.sorted_tables
        }


def no_external_change(db, prepared):
    """Only for fixtures with no worksheet rows; production CLI supplies its full guard."""
    if db.scalar(select(func.count()).select_from(BankWorksheetPick)):
        raise ConflictError("fixture_external_change")


def test_exact_append_keeps_original_completed_item(app, family_headers, child):
    source = seed_today(app, family_headers, child)
    with app.state.database.session_factory() as db:
        prepared = operation.prepare(db, source)
        table = DailyReviewPlanItem.__table__
        originals = [
            dict(row) for row in db.execute(select(table).order_by(table.c.ordinal)).mappings()
        ]
    with app.state.database.session_factory.begin() as db:
        assert operation.apply(db, prepared, protect=no_external_change)["state"] == "applied"
    with app.state.database.session_factory() as db:
        plan = db.scalar(select(DailyReviewPlan))
        items = list(db.scalars(select(DailyReviewPlanItem).order_by(DailyReviewPlanItem.ordinal)))
        assert plan.total_minutes == 30 and plan.budget_minutes == 30 and plan.due_count == 6
        assert len(items) == 6
        preserved = db.execute(
            select(table)
            .where(table.c.id.in_([row["id"] for row in originals]))
            .order_by(table.c.ordinal)
        ).mappings()
        assert [dict(row) for row in preserved] == originals
        assert all(item.state == "complete" for item in items[:3])
        assert all(item.state == "pending" and item.selection_kind == "due" for item in items[3:])
        assert all(
            item.original_due_date == DAY and item.selected_review_version == 1
            for item in items[3:]
        )
        assert plan.covered_subject_count == plan.eligible_subject_count == 3
        assert plan.materialization_state == "fixed_due"
        assert all(
            db.get(ReviewItem, item.review_item_id).last_offered_on == DAY for item in items[3:]
        )
        assert projection_drift(db, source["family"], source["child"]) == 0


def test_prepare_and_verify_never_write_and_idempotent_apply_is_exact(app, family_headers, child):
    source = seed_today(app, family_headers, child)
    before = snapshot(app)
    with app.state.database.session_factory.begin() as db:
        prepared = operation.prepare(db, source)
    assert snapshot(app) == before
    with app.state.database.session_factory.begin() as db:
        operation.apply(db, prepared, protect=no_external_change)
    after = snapshot(app)
    with app.state.database.session_factory.begin() as db:
        assert (
            operation.apply(db, prepared, protect=no_external_change)["state"] == "already_applied"
        )
        assert operation.verify(db, prepared)["state"] == "verified"
        assert db.scalar(select(func.count()).select_from(ReviewScheduleChange)) == 3
    assert snapshot(app) == after


def test_full_dry_run_and_midwrite_failure_rollback(app, family_headers, child, monkeypatch):
    prepared = prepared_arrangement(app, family_headers, child)
    before = snapshot(app)
    with app.state.database.session_factory() as db:
        operation.apply(db, prepared, protect=no_external_change)
        db.rollback()
    assert snapshot(app) == before

    def fail(*args):
        raise RuntimeError("synthetic_write_failure")

    monkeypatch.setattr(operation, "rebuild_projection", fail)
    with (
        pytest.raises(RuntimeError, match="synthetic_write_failure"),
        app.state.database.session_factory.begin() as db,
    ):
        operation.apply(db, prepared, protect=no_external_change)
    assert snapshot(app) == before


@pytest.mark.parametrize(
    "change",
    [
        "version",
        "date",
        "feedback",
        "reservation",
        "future_plan",
        "knowledge_name",
        "subject_name",
        "subject_inactive",
        "child_inactive",
        "material",
        "question",
        "original_item",
        "original_feedback",
        "plan_budget",
        "plan_total",
        "inventory",
    ],
)
def test_parent_drift_rejects_without_partial_write(app, family_headers, child, change):
    prepared = prepared_arrangement(app, family_headers, child)
    target = prepared["targets"][0]
    with app.state.database.session_factory.begin() as db:
        review = db.get(ReviewItem, target["review_id"])
        knowledge = db.get(KnowledgeItem, target["knowledge_id"])
        plan = db.get(DailyReviewPlan, prepared["plan_id"])
        if change == "version":
            review.state_version += 1
        elif change == "date":
            review.due_date += timedelta(days=1)
        elif change == "feedback":
            db.add(
                ReviewFeedback(
                    family_id=prepared["family"], review_item_id=review.id, action="complete"
                )
            )
        elif change == "reservation":
            db.add(
                ReviewScheduleOverride(
                    family_id=prepared["family"],
                    child_id=prepared["child"],
                    review_item_id=review.id,
                    scheduled_on=DAY + timedelta(days=1),
                    requested_on=DAY,
                )
            )
        elif change == "future_plan":
            future = DailyReviewPlan(
                family_id=prepared["family"],
                child_id=prepared["child"],
                plan_date=DAY + timedelta(days=1),
                budget_minutes=30,
                materialization_state="fixed_due",
            )
            db.add(future)
            db.flush()
            db.add(
                DailyReviewPlanItem(
                    family_id=prepared["family"],
                    child_id=prepared["child"],
                    plan_id=future.id,
                    review_item_id=review.id,
                    ordinal=0,
                    estimated_minutes=5,
                )
            )
        elif change == "knowledge_name":
            knowledge.name = "家长改名"
        elif change == "subject_name":
            db.get(Subject, knowledge.subject_id).name = "家长改名科目"
        elif change == "subject_inactive":
            db.get(Subject, knowledge.subject_id).active = False
        elif change == "child_inactive":
            db.get(Child, prepared["child"]).active = False
        elif change == "material":
            db.get(ReviewMaterial, target["material_id"]).edit_version += 1
        elif change == "question":
            db.scalar(
                select(ReviewQuestion).where(ReviewQuestion.material_id == target["material_id"])
            ).prompt = "家长编辑题"
        elif change == "original_item":
            db.scalar(select(DailyReviewPlanItem)).ordinal += 1
        elif change == "original_feedback":
            db.scalar(select(ReviewFeedback)).action = "skip"
        elif change == "plan_budget":
            plan.budget_minutes = 15
        elif change == "plan_total":
            plan.total_minutes = 25
        else:
            db.get(Child, prepared["child"]).review_inventory_revision += 1
    before = snapshot(app)
    with pytest.raises(ConflictError), app.state.database.session_factory.begin() as db:
        operation.apply(db, prepared, protect=no_external_change)
    assert snapshot(app) == before


@pytest.mark.parametrize(
    "change", ["family", "child", "duplicate", "count", "knowledge", "version", "day"]
)
def test_invalid_source_refuses_no_writes(app, family_headers, child, change):
    source = seed_today(app, family_headers, child)
    if change in ("family", "child"):
        source[change] = "other-scope"
    elif change == "duplicate":
        source["targets"][1] = source["targets"][0]
    elif change == "count":
        source["targets"].pop()
    elif change == "knowledge":
        source["targets"][0]["knowledge_id"] = source["targets"][1]["knowledge_id"]
    elif change == "version":
        source["targets"][0]["expected_version"] = 99
    else:
        source["day"] = "2026-12-09"
    before = snapshot(app)
    with pytest.raises(ConflictError), app.state.database.session_factory.begin() as db:
        operation.prepare(db, source)
    assert snapshot(app) == before


def test_restoration_keeps_original_rows_and_monotonic_target_versions(app, family_headers, child):
    prepared = prepared_arrangement(app, family_headers, child)
    before = snapshot(app)
    with (
        pytest.raises(ConflictError, match="protection_required"),
        app.state.database.session_factory.begin() as db,
    ):
        operation.apply(db, prepared)
    assert snapshot(app) == before
    with app.state.database.session_factory.begin() as db:
        operation.apply(db, prepared, protect=no_external_change)
    with (
        pytest.raises(ConflictError, match="protection_required"),
        app.state.database.session_factory.begin() as db,
    ):
        operation.rollback(db, prepared)
    with app.state.database.session_factory.begin() as db:
        assert operation.rollback(db, prepared, protect=no_external_change)["state"] == "restored"
    after = snapshot(app)
    for table in ("daily_review_plan_items", "review_feedback", "knowledge_items"):
        assert before[table] == after[table]
    with app.state.database.session_factory.begin() as db:
        assert operation.rollback(db, prepared, protect=no_external_change)["state"] == "restored"
        assert db.get(DailyReviewPlan, prepared["plan_id"]).total_minutes == 15
        for target in prepared["targets"]:
            review = db.get(ReviewItem, target["review_id"])
            assert review.state_version == 2 and review.last_offered_on is None
            assert str(review.due_date) == prepared["before"]["targets"][review.id]["due_date"]
    with (
        pytest.raises(ConflictError, match="restored"),
        app.state.database.session_factory.begin() as db,
    ):
        operation.apply(db, prepared, protect=no_external_change)


@pytest.mark.parametrize("parent_change", ["feedback", "item", "external"])
def test_later_parent_activity_rejects_reapply_and_rollback(
    app, family_headers, child, parent_change
):
    prepared = prepared_arrangement(app, family_headers, child)
    with app.state.database.session_factory.begin() as db:
        operation.apply(db, prepared, protect=no_external_change)

    def guard(db, prepared):
        if parent_change == "external":
            raise ConflictError("fixture_worksheet_filled")

    if parent_change != "external":
        with app.state.database.session_factory.begin() as db:
            if parent_change == "feedback":
                db.add(
                    ReviewFeedback(
                        family_id=prepared["family"],
                        review_item_id=prepared["targets"][0]["review_id"],
                        action="complete",
                    )
                )
            else:
                db.get(DailyReviewPlanItem, prepared["added_item_ids"][0]).state = "complete"
    before = snapshot(app)
    with pytest.raises(ConflictError), app.state.database.session_factory.begin() as db:
        operation.rollback(db, prepared, protect=guard)
    if parent_change != "external":
        with pytest.raises(ConflictError), app.state.database.session_factory.begin() as db:
            operation.apply(db, prepared, protect=no_external_change)
    assert snapshot(app) == before


def test_cross_day_and_envelope_tampering_reject(app, family_headers, child, monkeypatch):
    prepared = prepared_arrangement(app, family_headers, child)
    before = snapshot(app)
    with (
        pytest.raises(ConflictError, match="prepared_digest"),
        app.state.database.session_factory.begin() as db,
    ):
        operation.apply(db, {**prepared, "plan_id": "tampered"}, protect=no_external_change)
    monkeypatch.setattr(operation, "local_date", lambda *args: date(2026, 12, 9))
    with (
        pytest.raises(ConflictError, match="day_changed"),
        app.state.database.session_factory.begin() as db,
    ):
        operation.apply(db, prepared, protect=no_external_change)
    assert snapshot(app) == before


def test_apply_rechecks_date_after_waiting_for_scope_lock(app, family_headers, child, monkeypatch):
    prepared = prepared_arrangement(app, family_headers, child)
    before = snapshot(app)
    collect = operation._collect

    def lock_then_cross_day(db, context, *, lock):
        result = collect(db, context, lock=lock)
        if lock:
            monkeypatch.setattr(operation, "local_date", lambda *args: DAY + timedelta(days=1))
        return result

    monkeypatch.setattr(operation, "_collect", lock_then_cross_day)
    with (
        pytest.raises(ConflictError, match="day_changed"),
        app.state.database.session_factory.begin() as db,
    ):
        operation.apply(db, prepared, protect=no_external_change)
    assert snapshot(app) == before


@pytest.mark.parametrize("change", ["empty_questions", "not_ready", "initial_progress", "cap"])
def test_initial_eligibility_and_inventory_cap_are_closed(app, family_headers, child, change):
    source = seed_today(app, family_headers, child)
    target = source["targets"][0]
    with app.state.database.session_factory.begin() as db:
        if change == "empty_questions":
            db.delete(
                db.scalar(
                    select(ReviewQuestion).where(
                        ReviewQuestion.material_id == target["material_id"]
                    )
                )
            )
        elif change == "not_ready":
            db.get(ReviewMaterial, target["material_id"]).status = "running"
        elif change == "initial_progress":
            db.get(ReviewItem, target["review_id"]).review_count = 1
        else:
            knowledge = db.get(KnowledgeItem, target["knowledge_id"])
            for index in range(119):
                extra = KnowledgeItem(
                    family_id=source["family"],
                    child_id=source["child"],
                    subject_id=knowledge.subject_id,
                    name=f"extra{index}",
                    normalized_name=f"extra{index}",
                )
                db.add(extra)
                db.flush()
                db.add(
                    ReviewItem(
                        family_id=source["family"],
                        child_id=source["child"],
                        knowledge_item_id=extra.id,
                        due_date=DAY,
                    )
                )
    before = snapshot(app)
    with pytest.raises(ConflictError), app.state.database.session_factory.begin() as db:
        operation.prepare(db, source)
    assert snapshot(app) == before


def test_cross_owner_guard_failure_after_delete_rolls_back_inverse(app, family_headers, child):
    prepared = prepared_arrangement(app, family_headers, child)
    with app.state.database.session_factory.begin() as db:
        operation.apply(db, prepared, protect=no_external_change)
    before = snapshot(app)
    calls = []

    def guard(db, prepared):
        calls.append(True)
        if len(calls) == 2:
            raise ConflictError("fixture_cascade_detected")

    with (
        pytest.raises(ConflictError, match="fixture_cascade_detected"),
        app.state.database.session_factory.begin() as db,
    ):
        operation.rollback(db, prepared, protect=guard)
    assert len(calls) == 2 and snapshot(app) == before


def test_inventory_124_has_constant_queries_and_bounded_private_preimage(
    app, family_headers, child
):
    source = seed_today(app, family_headers, child)
    captured = []

    def capture(_connection, _cursor, statement, parameters, context, many):
        captured.append(statement)

    engine = app.state.database.engine
    event.listen(engine, "before_cursor_execute", capture)
    try:
        with app.state.database.session_factory() as db:
            small = operation.prepare(db, source)
        small_queries = len(captured)
        with app.state.database.session_factory.begin() as db:
            knowledge = db.get(KnowledgeItem, source["targets"][0]["knowledge_id"])
            for index in range(118):
                item = KnowledgeItem(
                    family_id=source["family"],
                    child_id=source["child"],
                    subject_id=knowledge.subject_id,
                    name=f"boundary{index}",
                    normalized_name=f"boundary{index}",
                )
                db.add(item)
                db.flush()
                db.add(
                    ReviewItem(
                        family_id=source["family"],
                        child_id=source["child"],
                        knowledge_item_id=item.id,
                        due_date=DAY + timedelta(days=10),
                    )
                )
            db.flush()
            rebuild_projection(db, source["family"], source["child"])
        captured.clear()
        with app.state.database.session_factory() as db:
            large = operation.prepare(db, source)
        assert len(captured) == small_queries
        assert len(json.dumps(large)) < 12000
        assert len(json.dumps(large)) == len(json.dumps(small))
    finally:
        event.remove(engine, "before_cursor_execute", capture)
