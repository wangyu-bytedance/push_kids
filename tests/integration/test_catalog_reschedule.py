import copy
from datetime import UTC, date, datetime, timedelta

import pytest
from push_kids.data_management.catalog_reset import CatalogReset
from push_kids.persistence.models import (
    Child,
    DailyReviewPlan,
    DailyReviewPlanItem,
    KnowledgeItem,
    LearningRecord,
    LearningSubmission,
    ReviewFeedback,
    ReviewItem,
    ReviewScheduleChange,
    ReviewScheduleOverride,
    Subject,
)
from push_kids.planning import catalog_reschedule
from push_kids.planning.queue_projection import projection_drift
from push_kids.planning.service import PlanningService
from push_kids.platform import time as platform_time
from push_kids.platform.errors import ConflictError
from push_kids.platform.time import utcnow
from push_kids.review_worksheets.models import ReviewWorksheet
from sqlalchemy import func, select

from tests.integration.test_catalog_reset import Storage, reset_input
from tests.integration.test_review_inventory import seed


def freeze_catalog_clock(monkeypatch):
    """Freeze the clock's source, including every previously imported function/default."""

    class CatalogDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            fixed = datetime(2026, 12, 7, 6, 0, 0, tzinfo=UTC)
            return fixed.astimezone(tz) if tz is not None else fixed.replace(tzinfo=None)

    monkeypatch.setattr(platform_time, "datetime", CatalogDateTime)


@pytest.fixture(autouse=True)
def catalog_clock(monkeypatch):
    freeze_catalog_clock(monkeypatch)


def make_catalog(app, family_headers, child):
    family, cid, targets, blueprint = reset_input(app, family_headers, child)
    reset = CatalogReset(app.state.database.session_factory)
    manifest = reset.prepare(family, cid, targets, blueprint)
    reset.freeze(manifest)
    assert reset.apply(manifest, Storage())["state"] == "verified"
    with app.state.database.session_factory.begin() as db:
        db.add(
            DailyReviewPlan(
                family_id=family,
                child_id=cid,
                plan_date=date(2026, 12, 7),
                budget_minutes=30,
                materialization_state="provisional_empty",
            )
        )
    return manifest


def test_catalog_start_today_changes_dates_without_learning_progress(app, family_headers, child):
    manifest = make_catalog(app, family_headers, child)
    with app.state.database.session_factory() as db:
        prepared = catalog_reschedule.prepare(db, manifest)
        before = {r.id: r.due_date for r in db.scalars(select(ReviewItem))}
    with app.state.database.session_factory.begin() as db:
        catalog_reschedule.apply(db, prepared)
    with app.state.database.session_factory() as db:
        reviews = list(db.scalars(select(ReviewItem)))
        assert min(r.due_date for r in reviews) == date(2026, 12, 7)
        assert all(r.due_date == before[r.id] - timedelta(days=1) for r in reviews)
        assert all(r.review_count == r.step == 0 and r.last_reviewed_on is None for r in reviews)
        assert all(r.queue_eligible_on == r.due_date and r.state_version == 1 for r in reviews)
        assert projection_drift(db, manifest["family"], manifest["child"]) == 0


def prepared_catalog(app, family_headers, child):
    manifest = make_catalog(app, family_headers, child)
    with app.state.database.session_factory() as db:
        return catalog_reschedule.prepare(db, manifest)


def schedule_snapshot(app):
    with app.state.database.session_factory() as db:
        return list(
            db.execute(
                select(ReviewItem.id, ReviewItem.due_date, ReviewItem.state_version).order_by(
                    ReviewItem.id
                )
            )
        )


def test_apply_is_idempotent_and_empty_day_rebuilds_through_real_service(
    app, family_headers, child
):
    prepared = prepared_catalog(app, family_headers, child)
    with app.state.database.session_factory.begin() as db:
        assert catalog_reschedule.apply(db, prepared)["state"] == "applied"
    after = schedule_snapshot(app)
    with app.state.database.session_factory.begin() as db:
        assert catalog_reschedule.apply(db, prepared)["state"] == "already_applied"
        assert db.scalar(select(func.count()).select_from(ReviewScheduleChange)) == 126
    assert schedule_snapshot(app) == after
    with app.state.database.session_factory() as db:
        result = PlanningService.daily_review_selection(db, prepared["family"], prepared["child"])
        assert result["selected_count"] == 3
        assert result["selected_minutes"] == 15
    with app.state.database.session_factory.begin() as db:
        review = db.scalar(select(ReviewItem).where(ReviewItem.due_date == date(2026, 12, 7)))
        PlanningService.record_review_event(
            db,
            family_id=prepared["family"],
            review=review,
            action="complete",
            reviewed_on=date(2026, 12, 7),
            source="manual",
        )
    with app.state.database.session_factory.begin() as db:
        assert catalog_reschedule.apply(db, prepared)["state"] == "already_applied"
        reviewed = db.scalar(select(ReviewItem).where(ReviewItem.review_count == 1))
        # Existing complete feedback advances the initial curve to its 3-day interval.
        assert reviewed.due_date == date(2026, 12, 10)
        assert db.scalar(select(func.count()).select_from(ReviewFeedback)) == 1


@pytest.mark.parametrize(
    "mutation",
    [
        "feedback",
        "override",
        "version",
        "learning",
        "submission",
        "fixed_plan",
        "plan_item",
        "worksheet",
    ],
)
def test_intervening_parent_activity_rejects_batch_without_partial_dates(
    app, family_headers, child, mutation
):
    prepared = prepared_catalog(app, family_headers, child)
    with app.state.database.session_factory.begin() as db:
        review = db.scalar(select(ReviewItem))
        plan = db.scalar(select(DailyReviewPlan))
        if mutation == "feedback":
            db.add(
                ReviewFeedback(
                    family_id=prepared["family"], review_item_id=review.id, action="complete"
                )
            )
        elif mutation == "override":
            db.add(
                ReviewScheduleOverride(
                    family_id=prepared["family"],
                    child_id=prepared["child"],
                    review_item_id=review.id,
                    scheduled_on=date(2026, 12, 9),
                    requested_on=date(2026, 12, 7),
                )
            )
        elif mutation == "version":
            review.state_version += 1
        elif mutation == "learning":
            db.scalar(select(LearningRecord)).summary = "changed confirmed fact"
        elif mutation == "submission":
            db.add(
                LearningSubmission(
                    family_id=prepared["family"],
                    child_id=prepared["child"],
                    occurred_at=utcnow(),
                    input_text="new",
                    source="manual",
                )
            )
        elif mutation == "fixed_plan":
            plan.materialization_state = "fixed_due"
        elif mutation == "plan_item":
            db.add(
                DailyReviewPlanItem(
                    family_id=prepared["family"],
                    child_id=prepared["child"],
                    plan_id=plan.id,
                    review_item_id=review.id,
                    ordinal=0,
                    estimated_minutes=5,
                )
            )
        else:
            db.add(
                ReviewWorksheet(
                    family_id=prepared["family"],
                    child_id=prepared["child"],
                    plan_id=plan.id,
                    plan_date=date(2026, 12, 7),
                )
            )
    before = schedule_snapshot(app)
    with pytest.raises(ConflictError), app.state.database.session_factory.begin() as db:
        catalog_reschedule.apply(db, prepared)
    assert schedule_snapshot(app) == before
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(ReviewScheduleChange)) == 0


def test_atomic_failure_rolls_back_dates_queue_and_inventory(
    app, family_headers, child, monkeypatch
):
    prepared = prepared_catalog(app, family_headers, child)
    before = schedule_snapshot(app)
    with app.state.database.session_factory() as db:
        revision = db.get(Child, prepared["child"]).review_inventory_revision

    def fail(*args):
        raise RuntimeError("synthetic_write_failure")

    monkeypatch.setattr(catalog_reschedule, "rebuild_projection", fail)
    with (
        pytest.raises(RuntimeError, match="synthetic_write_failure"),
        app.state.database.session_factory.begin() as db,
    ):
        catalog_reschedule.apply(db, prepared)
    assert schedule_snapshot(app) == before
    with app.state.database.session_factory() as db:
        assert db.get(Child, prepared["child"]).review_inventory_revision == revision
        assert db.scalar(select(func.count()).select_from(ReviewScheduleChange)) == 0
        assert projection_drift(db, prepared["family"], prepared["child"]) == 0


def test_guarded_restore_preserves_audit_and_refuses_new_parent_versions(
    app, family_headers, child
):
    prepared = prepared_catalog(app, family_headers, child)
    with app.state.database.session_factory.begin() as db:
        catalog_reschedule.apply(db, prepared)
    with app.state.database.session_factory.begin() as db:
        assert catalog_reschedule.restore(db, prepared)["state"] == "restored"
        assert db.scalar(select(func.count()).select_from(ReviewScheduleChange)) == 252
    with app.state.database.session_factory() as db:
        assert min(db.scalars(select(ReviewItem.due_date))) == date(2026, 12, 8)
        assert catalog_reschedule.restore(db, prepared)["state"] == "restored"
    with (
        pytest.raises(ConflictError, match="restored"),
        app.state.database.session_factory.begin() as db,
    ):
        catalog_reschedule.apply(db, prepared)


def test_cross_day_tampering_and_restore_drift_refuse_changes(
    app, family_headers, child, monkeypatch
):
    prepared = prepared_catalog(app, family_headers, child)
    before = schedule_snapshot(app)
    monkeypatch.setattr(catalog_reschedule, "local_date", lambda: date(2026, 12, 8))
    with (
        pytest.raises(ConflictError, match="day_changed"),
        app.state.database.session_factory.begin() as db,
    ):
        catalog_reschedule.apply(db, prepared)
    assert schedule_snapshot(app) == before
    monkeypatch.setattr(catalog_reschedule, "local_date", lambda: date(2026, 12, 7))
    changed = {**prepared, "family": "wrong-family"}
    with (
        pytest.raises(ConflictError, match="prepared_digest"),
        app.state.database.session_factory.begin() as db,
    ):
        catalog_reschedule.apply(db, changed)
    with app.state.database.session_factory.begin() as db:
        catalog_reschedule.apply(db, prepared)
        db.scalar(select(ReviewItem)).state_version += 1
    with (
        pytest.raises(ConflictError, match="restore_drift"),
        app.state.database.session_factory.begin() as db,
    ):
        catalog_reschedule.restore(db, prepared)


def test_catalog_fixture_and_real_planning_stay_deterministic_on_future_host(
    app, family_headers, child, monkeypatch
):
    class FutureDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            future = datetime(2035, 2, 12, 6, tzinfo=UTC)
            return future.astimezone(tz) if tz is not None else future.replace(tzinfo=None)

    monkeypatch.setattr(platform_time, "datetime", FutureDateTime)
    assert utcnow().date() == date(2035, 2, 12)
    freeze_catalog_clock(monkeypatch)
    manifest = make_catalog(app, family_headers, child)
    assert manifest["confirmed_at"].startswith("2026-12-07")
    assert manifest["start_on"] == "2026-12-08"
    with app.state.database.session_factory.begin() as db:
        prepared = catalog_reschedule.prepare(db, manifest)
        assert prepared["confirmed_on"] == "2026-12-07"
        catalog_reschedule.apply(db, prepared)
    with app.state.database.session_factory() as db:
        plan = PlanningService.daily_review_selection(db, prepared["family"], prepared["child"])
        assert plan["day"] == "2026-12-07" and plan["selected_count"] == 3


def test_new_apply_preserves_sibling_and_other_family_every_column(
    app, client, family_headers, child
):
    prepared = prepared_catalog(app, family_headers, child)
    protected_children = []
    for family in (prepared["family"], "unrelated-family"):
        headers = {"X-Family-ID": family}
        response = client.post(
            "/api/v1/children",
            headers=headers,
            json={"name": "合成保护档案", "grade": "小学二年级"},
        )
        assert response.status_code == 201
        cid = response.json()["id"]
        seed(app, family, cid, size=2)
        protected_children.append(cid)

    def protected_rows(db):
        result = {}
        for model in (Child, Subject, KnowledgeItem, ReviewItem):
            column = model.id if model is Child else model.child_id
            result[model.__tablename__] = [
                dict(row)
                for row in db.execute(
                    select(model.__table__).where(column.in_(protected_children)).order_by(model.id)
                ).mappings()
            ]
        return result

    with app.state.database.session_factory() as db:
        before = protected_rows(db)
    with app.state.database.session_factory.begin() as db:
        catalog_reschedule.apply(db, prepared)
        assert protected_rows(db) == before
    with app.state.database.session_factory() as db:
        assert protected_rows(db) == before


@pytest.mark.parametrize("invalid", ["scope", "id", "quantity", "blueprint", "old_date"])
def test_invalid_bound_scope_identity_count_and_dates_refuse_without_writes(
    app, family_headers, child, invalid
):
    prepared = prepared_catalog(app, family_headers, child)
    changed = copy.deepcopy(prepared)
    if invalid == "scope":
        changed["child"] = "another-child"
    elif invalid == "id":
        next(iter(changed["bindings"].values()))["review_id"] = "nonexistent-review"
    elif invalid == "quantity":
        changed["blueprint"].pop()
    elif invalid == "blueprint":
        changed["blueprint"][0]["offset"] = -1
    else:
        rid = next(iter(changed["before"]))
        changed["before"][rid]["due_date"] = (
            date.fromisoformat(changed["before"][rid]["due_date"]) + timedelta(days=1)
        ).isoformat()
    # Re-seal deliberately: exercise domain checks beyond the file's digest guard.
    changed["digest"] = catalog_reschedule._digest(
        {key: value for key, value in changed.items() if key != "digest"}
    )
    before = schedule_snapshot(app)
    with (
        pytest.raises((ConflictError, ValueError)),
        app.state.database.session_factory.begin() as db,
    ):
        catalog_reschedule.apply(db, changed)
    assert schedule_snapshot(app) == before
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(ReviewScheduleChange)) == 0
