from datetime import timedelta

import pytest
from push_kids.persistence.models import (
    Child,
    DailyReviewPlan,
    DailyReviewPlanItem,
    Family,
    FamilyMember,
    KnowledgeItem,
    ReviewFeedback,
    ReviewHistoryLink,
    ReviewItem,
    Subject,
    WeChatActorBinding,
)
from push_kids.planning.catalog_release import first_review_dates
from push_kids.planning.catalog_reset import (
    preflight_catalog_learning,
    purge_catalog_learning,
    seed_catalog_reviews,
)
from push_kids.planning.completion_progress import completion_cursor, record_completion
from push_kids.planning.queue_projection import projection_drift
from push_kids.platform.errors import ConflictError, NotFoundError
from push_kids.platform.time import local_date
from sqlalchemy import func, select

from tests.integration.test_review_inventory import seed
from tests.unit.test_catalog_release import blueprint


def frozen(app, family, child_id):
    with app.state.database.session_factory.begin() as db:
        profile = db.get(Child, child_id)
        assert profile.family_id == family
        profile.deleting = True


def seed_zero_catalog(app, family, child_id):
    _, ids = seed(app, family, child_id, size=126)
    with app.state.database.session_factory.begin() as db:
        for rid, _ in ids:
            review = db.get(ReviewItem, rid)
            review.review_count = 0
    frozen(app, family, child_id)
    return {row["code"]: ids[i][0] for i, row in enumerate(blueprint())}


def test_seed_catalog_changes_only_initial_projection_without_feedback(app, family_headers, child):
    family = family_headers["X-Family-ID"]
    mapping = seed_zero_catalog(app, family, child["id"])
    today = local_date()
    dates = first_review_dates(blueprint(), today + timedelta(days=1))
    with app.state.database.session_factory.begin() as db:
        seed_catalog_reviews(db, family, child["id"], mapping, dates, today)
        assert projection_drift(db, family, child["id"]) == 0
    with app.state.database.session_factory() as db:
        rows = list(db.scalars(select(ReviewItem)))
        assert len(rows) == 126
        assert len({row.due_date for row in rows}) == 42
        assert db.scalar(select(func.count()).select_from(ReviewFeedback)) == 0
        for code, rid in mapping.items():
            review = db.get(ReviewItem, rid)
            assert review.due_date == review.queue_eligible_on == dates[code]
            assert review.interval_days == (dates[code] - today).days
            assert review.review_count == review.step == review.state_version == 0
            assert review.last_reviewed_on is None
            assert review.last_offered_on is None
            assert review.last_feedback is None


def test_seed_rejects_existing_progress_before_changing_any_date(app, family_headers, child):
    family = family_headers["X-Family-ID"]
    mapping = seed_zero_catalog(app, family, child["id"])
    with app.state.database.session_factory.begin() as db:
        db.get(ReviewItem, next(iter(mapping.values()))).review_count = 1
    with app.state.database.session_factory.begin() as db:
        before = list(db.execute(select(ReviewItem.id, ReviewItem.due_date)))
        with pytest.raises(ConflictError, match="catalog_review_not_initial"):
            seed_catalog_reviews(
                db,
                family,
                child["id"],
                mapping,
                first_review_dates(blueprint(), local_date() + timedelta(days=1)),
                local_date(),
            )
        assert list(db.execute(select(ReviewItem.id, ReviewItem.due_date))) == before


def test_seed_requires_scope_and_future_dates(app, family_headers, child):
    family = family_headers["X-Family-ID"]
    mapping = seed_zero_catalog(app, family, child["id"])
    dates = first_review_dates(blueprint(), local_date() + timedelta(days=1))
    with app.state.database.session_factory.begin() as db:
        with pytest.raises(NotFoundError):
            seed_catalog_reviews(db, "other-family", child["id"], mapping, dates, local_date())
        dates[next(iter(dates))] = local_date()
        with pytest.raises(ConflictError, match="catalog_initial_date"):
            seed_catalog_reviews(db, family, child["id"], mapping, dates, local_date())


def test_purge_is_scoped_and_transaction_neutral(app, client, family_headers, child):
    family, cid = family_headers["X-Family-ID"], child["id"]
    sid, ids = seed(app, family, cid, size=2)
    other = client.post(
        "/api/v1/children",
        headers=family_headers,
        json={"name": "另一档案", "grade": "小学二年级"},
    ).json()
    _, other_ids = seed(app, family, other["id"], size=1)
    with app.state.database.session_factory.begin() as db:
        plan = DailyReviewPlan(
            family_id=family, child_id=cid, plan_date=local_date(), budget_minutes=30
        )
        db.add(plan)
        db.flush()
        db.add(
            DailyReviewPlanItem(
                family_id=family,
                child_id=cid,
                plan_id=plan.id,
                review_item_id=ids[0][0],
                ordinal=0,
                estimated_minutes=5,
            )
        )
        db.add(ReviewFeedback(family_id=family, review_item_id=ids[0][0], action="complete"))
        db.add(
            ReviewHistoryLink(
                family_id=family,
                child_id=cid,
                target_knowledge_id=ids[1][1],
                source_review_id=ids[0][0],
                related_scope="已确认规则",
            )
        )
    frozen(app, family, cid)
    with app.state.database.session_factory() as db:
        purge_catalog_learning(db, family, cid)
        assert db.scalar(select(func.count()).select_from(KnowledgeItem)) == 1
        assert db.get(ReviewItem, other_ids[0][0]) is not None
        db.rollback()
    with app.state.database.session_factory.begin() as db:
        assert db.get(ReviewItem, ids[0][0]) is not None
        assert db.scalar(select(func.count()).select_from(ReviewFeedback)) == 1
        purge_catalog_learning(db, family, cid)
    with app.state.database.session_factory() as db:
        for model in (ReviewFeedback, ReviewHistoryLink, DailyReviewPlanItem, DailyReviewPlan):
            assert db.scalar(select(func.count()).select_from(model)) == 0
        assert db.scalar(select(func.count()).select_from(KnowledgeItem)) == 1
        assert db.scalar(select(func.count()).select_from(ReviewItem)) == 1
        assert db.get(Subject, sid) is not None
        assert db.get(Child, cid).deleting is True
        assert db.get(ReviewItem, other_ids[0][0]) is not None


def test_purge_refuses_unfrozen_or_nonlearning_scope(app, family_headers, child):
    family, cid = family_headers["X-Family-ID"], child["id"]
    sid, ids = seed(app, family, cid, size=1)
    with app.state.database.session_factory() as db:
        preflight_catalog_learning(db, family, cid)
    with (
        app.state.database.session_factory.begin() as db,
        pytest.raises(ConflictError, match="catalog_maintenance_required"),
    ):
        purge_catalog_learning(db, family, cid)
    frozen(app, family, cid)
    with app.state.database.session_factory.begin() as db:
        db.get(Subject, sid).kind = "activity"
    with app.state.database.session_factory.begin() as db:
        with pytest.raises(ConflictError, match="catalog_nonlearning_scope"):
            preflight_catalog_learning(db, family, cid)
        with pytest.raises(ConflictError, match="catalog_nonlearning_scope"):
            purge_catalog_learning(db, family, cid)
        assert db.get(ReviewItem, ids[0][0]) is not None


def test_purge_rejects_cross_child_plan_reference(app, client, family_headers, child):
    family, cid = family_headers["X-Family-ID"], child["id"]
    _, [(review_id, _)] = seed(app, family, cid, size=1)
    other = client.post(
        "/api/v1/children",
        headers=family_headers,
        json={"name": "另一档案", "grade": "小学二年级"},
    ).json()
    with app.state.database.session_factory.begin() as db:
        plan = DailyReviewPlan(
            family_id=family, child_id=other["id"], plan_date=local_date(), budget_minutes=30
        )
        db.add(plan)
        db.flush()
        db.add(
            DailyReviewPlanItem(
                family_id=family,
                child_id=other["id"],
                plan_id=plan.id,
                review_item_id=review_id,
                ordinal=0,
                estimated_minutes=5,
            )
        )
    frozen(app, family, cid)
    with app.state.database.session_factory.begin() as db:
        with pytest.raises(ConflictError, match="catalog_cross_scope_reference"):
            purge_catalog_learning(db, family, cid)
        assert db.get(ReviewItem, review_id) is not None


def test_purge_preserves_other_family_and_shared_cursor(app, client, family_headers, child):
    family, cid = family_headers["X-Family-ID"], child["id"]
    _, [(target_id, _)] = seed(app, family, cid, size=1)
    other = client.post(
        "/api/v1/children",
        headers={"X-Family-ID": "other-family"},
        json={"name": "独立档案", "grade": "小学二年级"},
    ).json()
    _, [(other_id, _)] = seed(app, "other-family", other["id"], size=1)
    with app.state.database.session_factory.begin() as db:
        for fid, mid in ((family, "member-test"), ("other-family", "other-member")):
            db.add(Family(id=fid, display_name="测试家庭"))
            actor = WeChatActorBinding(app_id="test-app", subject_hmac=mid)
            db.add(actor)
            db.flush()
            db.add(
                FamilyMember(
                    id=mid, family_id=fid, actor_binding_id=actor.id, relationship_label="家长"
                )
            )
            db.flush()
        record_completion(db, family, "member-test", target_id, cid, local_date())
        record_completion(db, "other-family", "other-member", other_id, other["id"], local_date())
        db.add(ReviewFeedback(family_id="other-family", review_item_id=other_id, action="complete"))
    frozen(app, family, cid)
    with app.state.database.session_factory.begin() as db:
        purge_catalog_learning(db, family, cid)
        assert db.get(ReviewItem, target_id) is None
        assert db.get(ReviewItem, other_id) is not None
        assert completion_cursor(db, family, "member-test") == 1
        assert completion_cursor(db, "other-family", "other-member") == 1
        assert db.scalar(select(func.count()).select_from(ReviewFeedback)) == 1


def test_purge_rejects_cap_overflow_without_mutation(app, family_headers, child, monkeypatch):
    family, cid = family_headers["X-Family-ID"], child["id"]
    _, ids = seed(app, family, cid, size=2)
    frozen(app, family, cid)
    monkeypatch.setattr("push_kids.planning.catalog_reset._INVENTORY_CAP", 1)
    with app.state.database.session_factory.begin() as db:
        with pytest.raises(ConflictError, match="catalog_scope_limit"):
            purge_catalog_learning(db, family, cid)
        assert all(db.get(ReviewItem, rid) is not None for rid, _ in ids)


def test_purge_rejects_history_backlink_to_other_child(app, client, family_headers, child):
    family, cid = family_headers["X-Family-ID"], child["id"]
    _, [(review_id, _)] = seed(app, family, cid, size=1)
    other = client.post(
        "/api/v1/children",
        headers=family_headers,
        json={"name": "另一档案", "grade": "小学二年级"},
    ).json()
    _, [(_, knowledge_id)] = seed(app, family, other["id"], size=1)
    with app.state.database.session_factory.begin() as db:
        db.add(
            ReviewHistoryLink(
                family_id=family,
                child_id=other["id"],
                target_knowledge_id=knowledge_id,
                source_review_id=review_id,
                related_scope="非法跨档案",
            )
        )
    frozen(app, family, cid)
    with app.state.database.session_factory.begin() as db:
        with pytest.raises(ConflictError, match="catalog_cross_scope_reference"):
            purge_catalog_learning(db, family, cid)
        assert db.get(ReviewItem, review_id) is not None
        assert db.get(KnowledgeItem, knowledge_id) is not None


def test_seed_rollback_restores_all_dates_and_projection(app, family_headers, child):
    family, cid = family_headers["X-Family-ID"], child["id"]
    mapping = seed_zero_catalog(app, family, cid)
    with app.state.database.session_factory() as db:
        before = list(
            db.execute(select(ReviewItem.id, ReviewItem.due_date).order_by(ReviewItem.id))
        )
        seed_catalog_reviews(
            db,
            family,
            cid,
            mapping,
            first_review_dates(blueprint(), local_date() + timedelta(days=1)),
            local_date(),
        )
        db.rollback()
    with app.state.database.session_factory() as db:
        assert (
            list(db.execute(select(ReviewItem.id, ReviewItem.due_date).order_by(ReviewItem.id)))
            == before
        )
        assert projection_drift(db, family, cid) == 0
