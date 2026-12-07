import json
from datetime import timedelta

import pytest
from push_kids.knowledge.catalog_refresh import (
    CatalogTarget,
    apply_catalog,
    catalog_baseline,
    rollback_catalog,
)
from push_kids.knowledge.historical_rebuild import manifest_digest
from push_kids.knowledge.maintenance import KnowledgeRepairConflict
from push_kids.persistence.models import (
    DailyReviewPlan,
    DailyReviewPlanItem,
    KnowledgeItem,
    LearningRecord,
    LearningSubmission,
    ReviewFeedback,
    ReviewHistoryLink,
    ReviewItem,
    SubmissionMedia,
)
from push_kids.planning.catalog_history import linked_history
from push_kids.planning.service import PlanningService
from push_kids.platform.time import local_date, utcnow
from push_kids.review_worksheets.models import ReviewWorksheet
from sqlalchemy import func, select

from tests.integration.test_historical_review_materials import _confirmed
from tests.integration.test_review_inventory import seed


def test_refresh_keeps_feedback_with_source_and_reverses(app, family_headers, child):
    family, child_id = family_headers["X-Family-ID"], child["id"]
    subject, [(source_review, source), (keep_review, keep), (_, excluded)] = seed(
        app, family, child_id, size=3
    )
    session = app.state.database.session_factory
    with session.begin() as db:
        db.add(ReviewFeedback(family_id=family, review_item_id=source_review, action="completed"))
        source_state = db.get(ReviewItem, source_review)
        source_state.due_date = local_date() + timedelta(days=5)
        plan = DailyReviewPlan(
            family_id=family,
            child_id=child_id,
            plan_date=local_date(),
            budget_minutes=15,
            total_minutes=5,
        )
        db.add(plan)
        db.flush()
        item = DailyReviewPlanItem(
            family_id=family,
            child_id=child_id,
            plan_id=plan.id,
            review_item_id=source_review,
            state="pending",
            ordinal=0,
            estimated_minutes=5,
            selection_kind="early",
            selected_review_version=0,
            original_due_date=source_state.due_date,
        )
        db.add(item)
        db.flush()
        slot_id = item.id
    with session() as db:
        baseline = catalog_baseline(db, family, child_id)
    targets = [
        CatalogTarget(
            code="A01",
            name="十以内加减",
            subject_id=subject,
            rules=["加减法口算"],
            related={source: "原口算练习"},
        ),
        CatalogTarget(
            code="B01",
            name="知识1",
            subject_id=subject,
            rules=["原学习范围"],
            keep=keep,
        ),
    ]
    manifest = dict(
        family=family,
        child=child_id,
        baseline=baseline,
        targets=[row.model_dump(mode="json") for row in reversed(targets)],
        retire=sorted([source, excluded]),
    )
    digest = manifest_digest(manifest)
    with session.begin() as db:
        result = apply_catalog(db, manifest, digest)
        assert result["status"] == "applied"
        assert result["retired"] == 2
        assert result["links"] == 1
        assert result["removed_slots"] == 1
    with session.begin() as db:
        assert apply_catalog(db, manifest, digest)["status"] == "already_applied"
        old = db.get(ReviewItem, keep_review)
        assert old.review_count == 1
        link = db.scalar(select(ReviewHistoryLink))
        assert link.source_review_id == source_review
        assert (
            linked_history(db, family, child_id, link.target_knowledge_id)[0]["feedback_count"] == 1
        )
        assert not linked_history(db, "other-family", child_id, link.target_knowledge_id)
        assert db.get(KnowledgeItem, source).review_status == "superseded"
        assert db.scalar(select(ReviewFeedback.review_item_id)) == source_review
        target_review = db.scalar(
            select(ReviewItem).where(ReviewItem.knowledge_item_id == link.target_knowledge_id)
        )
        assert target_review.review_count == 0
        assert target_review.due_date == local_date() + timedelta(days=1)
    with session.begin() as db:
        assert rollback_catalog(db, family, child_id, digest) == "rolled_back"
        assert db.scalar(select(func.count(ReviewHistoryLink.source_review_id))) == 0
        assert db.get(KnowledgeItem, source).review_status == "normal"
        assert db.scalar(select(ReviewFeedback.review_item_id)) == source_review
        slot = db.get(DailyReviewPlanItem, slot_id)
        assert slot.state == "pending"
        assert slot.selected_review_version == db.get(ReviewItem, source_review).state_version
    with session() as db:
        PlanningService.feedback(db, family, source_review, "complete")
    with session() as db:
        assert db.get(DailyReviewPlanItem, slot_id).state == "complete"


def test_refresh_rejects_changed_feedback_before_writing(app, family_headers, child):
    family, child_id = family_headers["X-Family-ID"], child["id"]
    subject, [(review, knowledge)] = seed(app, family, child_id, size=1)
    session = app.state.database.session_factory
    with session.begin() as db:
        baseline = catalog_baseline(db, family, child_id)
        db.get(ReviewItem, review).state_version += 1
    manifest = dict(
        family=family,
        child=child_id,
        baseline=baseline,
        targets=[
            CatalogTarget(
                code="A01",
                name="十以内加减",
                subject_id=subject,
                rules=["加减法口算"],
                related={knowledge: "源练习"},
            ).model_dump(mode="json")
        ],
        retire=[knowledge],
    )
    with session.begin() as db:
        with pytest.raises(KnowledgeRepairConflict, match="catalog_baseline_changed"):
            apply_catalog(db, manifest, manifest_digest(manifest))
        assert db.scalar(select(func.count(KnowledgeItem.id))) == 1


def test_refresh_uses_only_confirmed_image_and_waits_for_active_worksheet(
    app, family_headers, child
):
    family, child_id = family_headers["X-Family-ID"], child["id"]
    subject, [(old_review, old_topic)] = seed(app, family, child_id, size=1)
    session = app.state.database.session_factory
    evidence = {"source": "image", "detail": "第二页口算题", "image_index": 2}
    with session.begin() as db:
        record_id = _confirmed(db, family, child_id, old_topic, "photo", "口算")
        record = db.get(LearningRecord, record_id)
        source_id = record.submission_id
        db.get(ReviewItem, old_review).source_submission_id = source_id
        db.get(LearningSubmission, source_id).proposal_json = json.dumps(
            {
                "subject_name": "测试数学",
                "knowledge_points": [{"name": "知识0", "direct_evidence": [evidence]}],
            }
        )
        db.add_all(
            SubmissionMedia(
                submission_id=source_id,
                path=f"synthetic/{pos}.png",
                byte_size=10,
                content_type="image/png",
                sort_order=pos,
            )
            for pos in range(2)
        )
        plan = DailyReviewPlan(
            family_id=family,
            child_id=child_id,
            plan_date=local_date(),
            budget_minutes=15,
        )
        db.add(plan)
        db.flush()
        active = ReviewWorksheet(
            family_id=family,
            child_id=child_id,
            plan_id=plan.id,
            plan_date=local_date(),
            state="running",
            lease_until=utcnow() + timedelta(minutes=5),
        )
        db.add(active)
        db.flush()
        worksheet = active.id
    with session() as db:
        baseline = catalog_baseline(db, family, child_id)
    manifest = dict(
        family=family,
        child=child_id,
        baseline=baseline,
        retire=[old_topic],
        targets=[
            CatalogTarget(
                code="A01",
                name="知识0",
                subject_id=subject,
                rules=["口算"],
                related={old_topic: "原口算题"},
                record_sources={record_id: old_topic},
                image={"record_id": record_id, "index": 2},
            ).model_dump(mode="json")
        ],
    )
    digest = manifest_digest(manifest)
    with session.begin() as db:
        with pytest.raises(
            KnowledgeRepairConflict, match="catalog_pending_parent_reservation_or_lease"
        ):
            apply_catalog(db, manifest, digest)
        db.get(ReviewWorksheet, worksheet).lease_until = None
    with session.begin() as db:
        assert apply_catalog(db, manifest, digest)["status"] == "applied"
        active_topic = db.scalar(
            select(KnowledgeItem).where(KnowledgeItem.review_status == "normal")
        )
        assert json.loads(active_topic.evidence_json) == [evidence]
        new_review = db.scalar(
            select(ReviewItem).where(ReviewItem.knowledge_item_id == active_topic.id)
        )
        assert new_review.source_submission_id == source_id
