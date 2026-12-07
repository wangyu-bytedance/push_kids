import json
from collections import Counter
from datetime import date, datetime, time, timedelta

import pytest
from push_kids.data_management.catalog_reset import CatalogReset
from push_kids.footprints.models import FootprintImport, FootprintPhoto, FootprintVisit
from push_kids.knowledge.historical_models import HistoricalReviewBatch
from push_kids.knowledge.learning_context import KnowledgeInputClock
from push_kids.knowledge.review_models import ReviewMaterial, ReviewQuestion
from push_kids.persistence.models import (
    ActivityRecord,
    ActivitySchedule,
    Child,
    DailyReviewPlan,
    DailyReviewPlanItem,
    DailyTask,
    DailyTaskCompletion,
    Family,
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    LearningSubmission,
    MediaObject,
    ReviewFeedback,
    ReviewHistoryLink,
    ReviewItem,
    Subject,
    SubmissionMedia,
    TravelArrangement,
)
from push_kids.planning.service import PlanningService
from push_kids.platform.time import local_date, utcnow
from push_kids.review_worksheets.models import (
    BankWorksheetPick,
    ReviewWorksheet,
    ReviewWorksheetQuestion,
)
from sqlalchemy import func, select

from tests.integration.test_catalog_import import catalog_input
from tests.integration.test_review_inventory import seed as seed_inventory


class Storage:
    def __init__(self, fail=False):
        self.fail = fail
        self.calls = 0
        self.deleted_paths = []

    def delete_and_verify(self, inventory):
        self.calls += 1
        if self.fail:
            raise RuntimeError("media_failure")
        self.deleted_paths.extend(item["path"] for item in inventory["objects"])
        return {"absent": len(inventory["objects"])}

    def verify_absent(self, inventory):
        return {"absent": len(inventory["objects"])}


def reset_input(app, family_headers, child):
    family, cid = family_headers["X-Family-ID"], child["id"]
    targets = catalog_input(app, family, cid)
    with app.state.database.session_factory.begin() as db:
        if db.get(Family, family) is None:
            db.add(Family(id=family, display_name="测试家庭", status="active"))
        profile = db.get(Child, cid)
        profile.deleting = False
        profile.daily_budget_minutes = 30
        db.add(
            LearningSubmission(
                family_id=family,
                child_id=cid,
                occurred_at=utcnow(),
                input_text="old",
                source="manual",
                state="confirmed",
            )
        )
    blueprint = [
        {"code": target["code"], "offset": (i // 18) * 7 + (i % 18) // 3}
        for i, target in enumerate(targets)
    ]
    return family, cid, targets, blueprint


def test_clean_rebuild_is_complete_and_repeat_is_readonly(app, child, family_headers):
    family, cid, targets, blueprint = reset_input(app, family_headers, child)
    reset = CatalogReset(app.state.database.session_factory)
    manifest = reset.prepare(family, cid, targets, blueprint)
    reset.freeze(manifest)
    storage = Storage()
    result = reset.apply(manifest, storage)
    assert result["state"] == "verified"
    with app.state.database.session_factory() as db:
        assert not db.get(Child, cid).deleting
        assert db.scalar(select(func.count(KnowledgeItem.id))) == 126
        assert db.scalar(select(func.count(LearningSubmission.id))) == 3
        reviews = list(db.scalars(select(ReviewItem)))
        assert len(reviews) == 126
        assert all(row.review_count == 0 and row.step == 0 for row in reviews)
        assert min(row.due_date for row in reviews) == local_date(utcnow()) + timedelta(days=1)
    assert reset.apply(manifest, storage)["state"] == "already_applied"
    assert storage.calls == 1


def test_media_failure_keeps_frozen_and_safe_retry(app, child, family_headers):
    family, cid, targets, blueprint = reset_input(app, family_headers, child)
    reset = CatalogReset(app.state.database.session_factory)
    manifest = reset.prepare(family, cid, targets, blueprint)
    reset.freeze(manifest)
    with pytest.raises(RuntimeError, match="media_failure"):
        reset.apply(manifest, Storage(fail=True))
    with app.state.database.session_factory() as db:
        assert db.get(Child, cid).deleting
        assert db.scalar(select(func.count(LearningSubmission.id))) == 1
    assert reset.apply(manifest, Storage())["state"] == "verified"


def test_prepared_manifest_rejects_drift_before_freeze(app, child, family_headers):
    family, cid, targets, blueprint = reset_input(app, family_headers, child)
    reset = CatalogReset(app.state.database.session_factory)
    manifest = reset.prepare(family, cid, targets, blueprint)
    with app.state.database.session_factory.begin() as db:
        row = db.scalar(select(LearningSubmission))
        row.input_text = "changed"
    with pytest.raises(ValueError, match="baseline_drift"):
        reset.freeze(manifest)
    with app.state.database.session_factory() as db:
        assert not db.get(Child, cid).deleting


def historical_inventory(app, family, cid, targets):
    """Synthetic production-shaped history; no real child content enters fixtures."""
    now = utcnow() - timedelta(days=10)
    subjects = list(dict.fromkeys(target["subject_id"] for target in targets))
    with app.state.database.session_factory.begin() as db:
        submissions = list(
            db.scalars(
                select(LearningSubmission).where(
                    LearningSubmission.family_id == family, LearningSubmission.child_id == cid
                )
            )
        )
        submissions += [
            LearningSubmission(
                family_id=family,
                child_id=cid,
                occurred_at=now,
                input_text=f"旧登记{i}",
                source="manual",
                state="confirmed",
            )
            for i in range(130)
        ]
        db.add_all(submissions)
        db.flush()
        records = [
            LearningRecord(
                family_id=family,
                child_id=cid,
                subject_id=subjects[i % 3],
                submission_id=submissions[i].id,
                occurred_at=now,
                summary=f"旧学习{i}",
                source="manual",
            )
            for i in range(120)
        ]
        knowledge = [
            KnowledgeItem(
                family_id=family,
                child_id=cid,
                subject_id=subjects[i % 3],
                name=f"旧知识{i}",
                normalized_name=f"旧知识{i}",
                estimated_minutes=5,
                review_status="superseded" if i < 231 else "normal",
            )
            for i in range(365)
        ]
        db.add_all(records + knowledge)
        db.flush()
        reviews = [
            ReviewItem(
                family_id=family,
                child_id=cid,
                knowledge_item_id=item.id,
                source_submission_id=submissions[i % 131].id,
                due_date=local_date(now),
                review_count=4,
                step=2,
                last_reviewed_on=local_date(now),
                active=i >= 231,
            )
            for i, item in enumerate(knowledge)
        ]
        for item in knowledge[:231]:
            item.superseded_by_knowledge_id = knowledge[-1].id
        db.add_all(reviews)
        db.flush()
        db.add_all(
            [
                KnowledgeOccurrence(
                    family_id=family,
                    knowledge_item_id=knowledge[i].id,
                    learning_record_id=records[i % 120].id,
                    occurred_at=now,
                )
                for i in range(270)
            ]
        )
        db.add_all(
            [
                ReviewFeedback(
                    family_id=family,
                    review_item_id=reviews[i % 365].id,
                    action="complete",
                    occurred_at=now,
                )
                for i in range(449)
            ]
        )
        plans = [
            DailyReviewPlan(
                family_id=family,
                child_id=cid,
                plan_date=local_date(now) - timedelta(days=i),
                budget_minutes=30,
                total_minutes=30,
            )
            for i in range(80)
        ]
        db.add_all(plans)
        db.flush()
        plan_items = [
            DailyReviewPlanItem(
                family_id=family,
                child_id=cid,
                plan_id=plans[i % 80].id,
                review_item_id=reviews[i // 80].id,
                ordinal=i // 80,
                estimated_minutes=5,
            )
            for i in range(748)
        ]
        db.add_all(plan_items)
        db.add_all(
            [
                ReviewHistoryLink(
                    family_id=family,
                    child_id=cid,
                    target_knowledge_id=knowledge[i + 1].id,
                    source_review_id=reviews[i].id,
                    related_scope="旧关联",
                )
                for i in range(10)
            ]
        )
        db.add(
            HistoricalReviewBatch(
                id="old-reset-batch",
                family_id=family,
                child_id=cid,
                state="applied",
                rollback_json='{"private":"old material"}',
            )
        )
        db.add(
            KnowledgeInputClock(
                family_id=family, child_id=cid, observed_since=local_date(now), input_revision=100
            )
        )
        material = ReviewMaterial(
            family_id=family,
            child_id=cid,
            submission_id=submissions[0].id,
            knowledge_id=knowledge[0].id,
            source_key="old-material",
            name="旧知识",
            subject_name="语文",
            status="ready",
        )
        worksheet = ReviewWorksheet(
            family_id=family,
            child_id=cid,
            plan_id=plans[0].id,
            plan_date=plans[0].plan_date,
            state="ready",
        )
        db.add_all([material, worksheet])
        db.flush()
        question = ReviewQuestion(
            family_id=family,
            child_id=cid,
            material_id=material.id,
            knowledge_id=knowledge[0].id,
            exam_point_id="old-point",
            exam_point_key="old-key",
            exam_point_label="旧考点",
            ordinal=0,
            prompt="旧问题",
            answer="旧答案",
            explanation="旧说明",
        )
        db.add(question)
        media = MediaObject(
            family_id=family,
            submission_id=submissions[0].id,
            storage_path="learning/old-catalog.jpg",
            storage_ref="cloud://test.bucket/learning/old-catalog.jpg",
            uploader_subject_hmac="a" * 64,
            idempotency_key="old-upload",
            state="claimed",
            expires_at=now,
            content_type="image/jpeg",
            byte_size=1,
        )
        db.add(media)
        db.flush()
        binding = SubmissionMedia(
            submission_id=submissions[0].id,
            media_object_id=media.id,
            path=media.storage_ref,
            content_type="image/jpeg",
            byte_size=1,
        )
        db.add(binding)
        db.flush()
        db.add(
            ReviewWorksheetQuestion(
                family_id=family,
                child_id=cid,
                worksheet_id=worksheet.id,
                plan_item_id=plan_items[0].id,
                ordinal=0,
                prompt="旧题单",
                answer="旧答案",
            )
        )
        db.add(
            BankWorksheetPick(
                family_id=family,
                child_id=cid,
                plan_id=plans[0].id,
                plan_item_id=plan_items[0].id,
                knowledge_id=knowledge[0].id,
                question_id=question.id,
                plan_date=plans[0].plan_date,
                ordinal=0,
            )
        )
        return {
            model: [row.id for row in rows]
            for model, rows in (
                (KnowledgeItem, knowledge),
                (ReviewItem, reviews),
                (LearningRecord, records),
                (LearningSubmission, submissions),
                (DailyReviewPlan, plans),
                (DailyReviewPlanItem, plan_items),
                (ReviewMaterial, [material]),
                (ReviewQuestion, [question]),
                (ReviewWorksheet, [worksheet]),
                (MediaObject, [media]),
                (SubmissionMedia, [binding]),
            )
        }


def preserved_inventory(app, client, family_headers, cid):
    family = family_headers["X-Family-ID"]
    siblings = []
    for headers in (family_headers, {"X-Family-ID": "unrelated-family"}):
        sibling = client.post(
            "/api/v1/children", headers=headers, json={"name": "独立档案", "grade": "小学三年级"}
        ).json()["id"]
        siblings.append(sibling)
        seed_inventory(app, headers["X-Family-ID"], sibling, size=2)
    with app.state.database.session_factory.begin() as db:
        activity = Subject(family_id=family, child_id=cid, name="游泳", kind="activity")
        task = DailyTask(family_id=family, child_id=cid, name="阅读", target_minutes=20)
        imported = FootprintImport(
            family_id=family,
            child_id=cid,
            member_id="local",
            request_key="album",
            request_fingerprint="f" * 64,
            slot_count=1,
        )
        visit = FootprintVisit(
            family_id=family,
            child_id=cid,
            local_date=local_date(),
            sort_time="10:00:00",
            sort_created_at=utcnow(),
            place_key="park",
            place_name="公园",
        )
        db.add_all([activity, task, imported, visit])
        db.flush()
        db.add_all(
            [
                ActivitySchedule(
                    family_id=family,
                    child_id=cid,
                    subject_id=activity.id,
                    weekdays="1,3",
                    target_per_week=2,
                    note="活动保留",
                ),
                ActivityRecord(
                    family_id=family,
                    child_id=cid,
                    subject_id=activity.id,
                    occurred_at=utcnow(),
                    duration_minutes=45,
                    note="已完成活动",
                ),
                DailyTaskCompletion(
                    family_id=family,
                    child_id=cid,
                    task_id=task.id,
                    day=local_date(),
                    name_snapshot="阅读",
                    minutes_snapshot=20,
                    occurred_at=utcnow(),
                ),
                TravelArrangement(
                    family_id=family,
                    child_id=cid,
                    name="接送",
                    weekdays="1",
                    start_time=time(8),
                    end_time=time(8, 30),
                ),
                FootprintPhoto(
                    family_id=family,
                    child_id=cid,
                    import_id=imported.id,
                    visit_id=visit.id,
                    ordinal=0,
                    state="confirmed",
                    upload_path="album/retained.jpg",
                    original_ref="album/retained.jpg",
                    display_ref="album/display.jpg",
                    thumbnail_ref="album/thumb.jpg",
                    ticket_expires_at=utcnow() + timedelta(days=1),
                ),
            ]
        )
    return siblings


def preserved_snapshot(db, target_child):
    models = (
        Family,
        Child,
        Subject,
        ActivitySchedule,
        ActivityRecord,
        DailyTask,
        DailyTaskCompletion,
        TravelArrangement,
        FootprintImport,
        FootprintVisit,
        FootprintPhoto,
        KnowledgeItem,
        ReviewItem,
    )
    result = {}
    for model in models:
        rows = list(db.scalars(select(model)))
        if model in (KnowledgeItem, ReviewItem):
            rows = [row for row in rows if row.child_id != target_child]
        values = []
        for row in rows:
            columns = [column.name for column in model.__table__.columns]
            if model is Child and row.id == target_child:
                columns = [
                    name
                    for name in columns
                    if name not in {"review_inventory_revision", "review_queue_resumed_on"}
                ]
            values.append(tuple((name, getattr(row, name)) for name in columns))
        result[model.__tablename__] = sorted(values, key=repr)
    return result


def test_production_shaped_history_is_replaced_and_all_other_data_is_unchanged(
    app, client, child, family_headers
):
    family, cid, targets, blueprint = reset_input(app, family_headers, child)
    old_ids = historical_inventory(app, family, cid, targets)
    preserved_inventory(app, client, family_headers, cid)
    with app.state.database.session_factory() as db:
        before = preserved_snapshot(db, cid)
        for model, count in (
            (KnowledgeItem, 365),
            (ReviewItem, 365),
            (LearningRecord, 120),
            (LearningSubmission, 131),
            (DailyReviewPlan, 80),
            (DailyReviewPlanItem, 748),
        ):
            assert (
                db.scalar(
                    select(func.count())
                    .select_from(model)
                    .where(model.family_id == family, model.child_id == cid)
                )
                == count
            )
        assert db.scalar(select(func.count()).select_from(KnowledgeOccurrence)) == 270
        assert db.scalar(select(func.count()).select_from(ReviewFeedback)) == 449
    reset = CatalogReset(app.state.database.session_factory)
    manifest = reset.prepare(family, cid, targets, blueprint)
    with app.state.database.session_factory() as db:
        assert preserved_snapshot(db, cid) == before
        assert db.scalar(select(func.count()).select_from(ReviewFeedback)) == 449
    reset.freeze(manifest)
    storage = Storage()
    assert reset.apply(manifest, storage)["state"] == "verified"
    assert storage.deleted_paths == ["learning/old-catalog.jpg"]
    with app.state.database.session_factory() as db:
        assert preserved_snapshot(db, cid) == before
        for model, ids in old_ids.items():
            assert db.scalar(select(func.count()).select_from(model).where(model.id.in_(ids))) == 0
        for model in (
            ReviewFeedback,
            ReviewHistoryLink,
            ReviewWorksheetQuestion,
            BankWorksheetPick,
        ):
            assert db.scalar(select(func.count()).select_from(model)) == 0
        clock = db.get(KnowledgeInputClock, (family, cid))
        assert clock.input_revision == 1 and clock.observed_since == local_date()
        assert db.get(HistoricalReviewBatch, "old-reset-batch") is None
        receipts = list(db.scalars(select(HistoricalReviewBatch)))
        assert len(receipts) == 1 and receipts[0].state == "verified"
        receipt = json.loads(receipts[0].rollback_json)
        assert set(receipt) == {"kind", "digest", "new_ids", "confirmed_at", "start_on"}
        assert receipt["digest"] == manifest["digest"]
        assert len(receipt["new_ids"]) == 126
        assert all(
            set(binding) == {"knowledge_id", "review_id", "submission_id", "record_id"}
            for binding in receipt["new_ids"].values()
        )
        rows = list(db.scalars(select(ReviewItem).where(ReviewItem.child_id == cid)))
        assert len(rows) == 126
        assert all(
            row.active
            and row.review_count == row.step == row.state_version == 0
            and row.last_reviewed_on is None
            and row.last_feedback is None
            for row in rows
        )
        counts = Counter(row.due_date for row in rows)
        assert len(counts) == 42 and set(counts.values()) == {3}
        confirmed_at = datetime.fromisoformat(manifest["confirmed_at"])
        for model in (LearningRecord, LearningSubmission):
            facts = list(db.scalars(select(model).where(model.child_id == cid)))
            assert len(facts) == 3
            assert all(row.occurred_at == row.created_at == confirmed_at for row in facts)
    report = client.get(
        f"/api/v1/children/{cid}/report", headers=family_headers, params={"days": 100}
    )
    assert report.status_code == 200, report.text
    assert {item["name"]: item["occurrences"] for item in report.json()["subjects"]} == {
        "语文": 52,
        "数学": 19,
        "英语": 55,
    }
    history = client.get(
        f"/api/v1/children/{cid}/history", headers=family_headers, params={"view": "confirmed"}
    ).json()
    assert len(history["items"]) == 3 and history["next_cursor"] is None
    inventory = []
    params = {"view": "count", "review_count": 0, "limit": 50}
    while True:
        response = client.get(
            f"/api/v1/children/{cid}/review-inventory", headers=family_headers, params=params
        )
        assert response.status_code == 200, response.text
        page = response.json()
        inventory.extend(page["items"])
        if not page["next_cursor"]:
            break
        params["cursor"] = page["next_cursor"]
    assert len(inventory) == len({item["review_id"] for item in inventory}) == 126
    superseded = client.get(
        f"/api/v1/children/{cid}/review-inventory",
        headers=family_headers,
        params={"view": "count", "review_status": "superseded"},
    ).json()
    assert superseded["items"] == []


@pytest.mark.parametrize("action", ["defer", "partial", "reinforce"])
def test_rebuilt_catalog_keeps_budget_and_parent_feedback_policy(
    app, child, family_headers, action
):
    family, cid, targets, blueprint = reset_input(app, family_headers, child)
    reset = CatalogReset(app.state.database.session_factory)
    manifest = reset.prepare(family, cid, targets, blueprint)
    reset.freeze(manifest)
    reset.apply(manifest, Storage())
    start = date.fromisoformat(manifest["start_on"])
    with app.state.database.session_factory() as db:
        initial = PlanningService.daily_review_selection(db, family, cid, start)
        assert 0 < initial["planned_count"] <= 6
        assert initial["planned_minutes"] <= 30
        assert sum(item["estimated_minutes"] for item in initial["all_items"]) <= 30
        selected = db.get(ReviewItem, initial["all_items"][0]["review_id"])
        original_due = selected.due_date
        transition = PlanningService.record_review_event(
            db, family_id=family, review=selected, action=action, reviewed_on=start, source="manual"
        )
        assert selected.active and selected.policy_revision == "curve_heat_v1"
        if action == "defer":
            assert transition.review_count == selected.step == 0
            assert selected.last_reviewed_on is None and selected.due_date == original_due
        else:
            assert transition.review_count == 1 and selected.last_reviewed_on == start
            assert selected.step == 0 and selected.due_date == start + timedelta(days=1)
        for offset in (1, 5, 6, 7, 47, 48):
            plan = PlanningService.daily_review_selection(
                db, family, cid, start + timedelta(days=offset)
            )
            assert plan["planned_minutes"] <= 30 and plan["planned_count"] <= 6
        assert db.scalar(select(func.count()).select_from(ReviewFeedback)) == 1
