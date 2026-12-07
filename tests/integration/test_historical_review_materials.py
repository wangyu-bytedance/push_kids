"""Historical material changes preserve the confirmed and planning facts."""

import json
from datetime import timedelta

import pytest
from push_kids.knowledge import historical_rebuild
from push_kids.knowledge.historical_rebuild import (
    HistoricalEdit,
    apply_manifest,
    build_manifest,
    manifest_digest,
    rollback_manifest,
    scan_history,
    scan_knowledge_evidence,
)
from push_kids.knowledge.maintenance import KnowledgeRepairConflict
from push_kids.knowledge.review_models import ReviewMaterial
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
    ReviewScheduleOverride,
)
from push_kids.planning.scheduling import schedule_review
from push_kids.planning.service import PlanningService
from push_kids.platform.time import local_date, utcnow
from sqlalchemy import select

from tests.integration.test_review_inventory import seed


def _confirmed(db, family, child, kid, source, text, *, confirmed=True):
    occurred_at = utcnow() - timedelta(days=30)
    knowledge = db.get(KnowledgeItem, kid)
    submission = LearningSubmission(
        family_id=family,
        child_id=child,
        source=source,
        input_text=text if source == "manual" else None,
        occurred_at=occurred_at,
        state="confirmed" if confirmed else "pending_confirmation",
    )
    db.add(submission)
    db.flush()
    record = LearningRecord(
        family_id=family,
        child_id=child,
        subject_id=knowledge.subject_id,
        submission_id=submission.id,
        occurred_at=occurred_at,
        source=source,
        summary=text,
    )
    db.add(record)
    db.flush()
    db.add(
        KnowledgeOccurrence(
            family_id=family,
            knowledge_item_id=kid,
            learning_record_id=record.id,
            occurred_at=occurred_at,
        )
    )
    return record.id


def test_scan_is_bounded_and_reads_archived_confirmed_scope(app, family_headers, child):
    family, cid = family_headers["X-Family-ID"], child["id"]
    _, ids = seed(app, family, cid, size=3)
    with app.state.database.session_factory.begin() as db:
        db.get(Child, cid).active = False
        # Treat the database as the timestamp authority for the stable high-water key.
        rounded = utcnow().replace(microsecond=0) + timedelta(seconds=5)
        for _, kid in ids:
            db.get(KnowledgeItem, kid).created_at = rounded
        _confirmed(db, family, cid, ids[0][1], "manual", "两数相加")
        _confirmed(db, family, cid, ids[1][1], "photo", "同分母分数加法")
        _confirmed(db, family, cid, ids[2][1], "photo", "异分母分数相加", confirmed=False)
    with app.state.database.session_factory() as db:
        first = scan_history(db, family, cid, limit=2)
        rest = scan_history(db, family, cid, after=first["next"], limit=2)
        entries = {row["id"]: row for row in [*first["items"], *rest["items"]]}
        assert len(first["items"]) == 2
        assert rest["next"] is None
        assert first["archived"]
        assert entries[ids[0][1]]["evidence"][0]["confirmed_text"] == "两数相加"
        assert entries[ids[0][1]]["evidence"][0]["parent_text"] == "两数相加"
        assert entries[ids[1][1]]["evidence"][0]["confirmed_text"] == "同分母分数加法"
        assert entries[ids[1][1]]["evidence"][0]["media_status"] == "unavailable"
        assert entries[ids[2][1]]["status"] == "pending"
        assert not db.dirty and not db.new
        with pytest.raises(KnowledgeRepairConflict, match="child_state"):
            scan_history(db, "other-family", cid)


def test_exact_point_evidence_is_reviewable_without_using_a_shared_summary(
    app, family_headers, child
):
    family, cid = family_headers["X-Family-ID"], child["id"]
    _, ids = seed(app, family, cid, size=2)
    first, other = [row[1] for row in ids]
    factory = app.state.database.session_factory
    with factory.begin() as db:
        record_id = _confirmed(db, family, cid, first, "photo", "混合范围")
        record = db.get(LearningRecord, record_id)
        db.add(
            KnowledgeOccurrence(
                family_id=family,
                learning_record_id=record_id,
                knowledge_item_id=other,
                occurred_at=record.occurred_at,
            )
        )
        db.get(LearningSubmission, record.submission_id).proposal_json = json.dumps(
            {
                "subject_name": "测试数学",
                "knowledge_points": [
                    {
                        "name": db.get(KnowledgeItem, kid).name,
                        "direct_evidence": [{"source": "image", "detail": detail}],
                    }
                    for kid, detail in ((first, "同分母分数加法"), (other, "不同分母通分"))
                ],
            },
            ensure_ascii=False,
        )
    with factory() as db:
        item = next(row for row in scan_history(db, family, cid)["items"] if row["id"] == first)
        assert item["status"] == "reviewable"
        assert item["evidence"][0]["confirmed_text"] == ""
        assert item["evidence"][0]["point_evidence"] == ["同分母分数加法"]
        manifest = build_manifest(
            db,
            family,
            cid,
            [
                HistoricalEdit(
                    knowledge_ids=[first],
                    name="同分母分数加法",
                    category="运算",
                    rules=["混合范围", "同分母分数加法", "不同分母通分"],
                    confirmed_record_ids=[record_id],
                )
            ],
        )
        assert manifest["changes"][0]["rules"] == ["同分母分数加法"]
        assert manifest["changes"][0]["pending_rules"] == ["混合范围", "不同分母通分"]


def test_record_paging_and_ambiguous_scope_remain_reviewable(app, family_headers, child):
    family, cid = family_headers["X-Family-ID"], child["id"]
    _, ids = seed(app, family, cid, size=2)
    oldest_kid, other_kid = [item[1] for item in ids]
    with app.state.database.session_factory.begin() as db:
        db.get(KnowledgeItem, oldest_kid).created_at -= timedelta(days=5)
        records = {_confirmed(db, family, cid, oldest_kid, "manual", f"规则{i}") for i in range(14)}
        ambiguous_id = _confirmed(db, family, cid, other_kid, "photo", "未分开的不同规则")
        db.add(
            KnowledgeOccurrence(
                family_id=family,
                learning_record_id=ambiguous_id,
                knowledge_item_id=oldest_kid,
                occurred_at=utcnow(),
            )
        )
        db.add(
            ReviewScheduleOverride(
                family_id=family,
                child_id=cid,
                review_item_id=ids[1][0],
                requested_on=local_date(),
                scheduled_on=local_date() + timedelta(days=1),
            )
        )
        other_record = _confirmed(db, family, cid, other_kid, "manual", "规则0")
    with app.state.database.session_factory() as db:
        first = scan_knowledge_evidence(db, family, cid, oldest_kid)
        rest = scan_knowledge_evidence(db, family, cid, oldest_kid, after=first["next"])
        assert rest["next"] is None
        assert {row["record_id"] for row in [*first["items"], *rest["items"]]} == (
            records | {ambiguous_id}
        )
        with pytest.raises(KnowledgeRepairConflict, match="cursor_scope"):
            scan_knowledge_evidence(db, family, cid, other_kid, after=first["next"])
        confirmed = next(
            row["record_id"]
            for row in [*first["items"], *rest["items"]]
            if row["confirmed_text"] == "规则0"
        )
        manifest = build_manifest(
            db,
            family,
            cid,
            [
                HistoricalEdit(
                    knowledge_ids=[other_kid],
                    name="整理知识",
                    category="运算",
                    rules=["未分开的不同规则"],
                    confirmed_record_ids=[ambiguous_id],
                ),
                HistoricalEdit(
                    knowledge_ids=[oldest_kid, other_kid],
                    name="整理知识",
                    category="运算",
                    rules=["规则0"],
                    confirmed_record_ids=[confirmed, other_record],
                ),
            ],
        )
        assert not manifest["changes"]
        assert [row["reason"] for row in manifest["pending"]] == [
            "evidence_not_confirmed_or_ambiguous",
            "pending_parent_reservation",
        ]
    with app.state.database.session_factory.begin() as db:
        assert apply_manifest(db, manifest, manifest_digest(manifest)) == "nothing_to_apply"
        assert db.get(KnowledgeItem, other_kid).review_status == "normal"


def test_apply_and_rollback_keep_oldest_progress_plan_and_source(app, family_headers, child):
    family, cid = family_headers["X-Family-ID"], child["id"]
    _, ids = seed(app, family, cid, size=2)
    first, alias = sorted(ids, key=lambda item: item[1])
    with app.state.database.session_factory.begin() as db:
        same_created = utcnow() - timedelta(days=10)
        db.get(KnowledgeItem, first[1]).created_at = same_created
        db.get(KnowledgeItem, alias[1]).created_at = same_created
        first_record = _confirmed(db, family, cid, first[1], "manual", "计算两数相加")
        alias_record = _confirmed(db, family, cid, alias[1], "photo", "两数相加")
        db.get(LearningRecord, alias_record).occurred_at -= timedelta(days=90)
        db.get(ReviewItem, first[0]).review_count = 3
        db.get(ReviewItem, alias[0]).review_count = 9
        db.add(ReviewFeedback(family_id=family, review_item_id=alias[0], action="complete"))
    with app.state.database.session_factory() as db:
        before = PlanningService.daily_review_selection(db, family, cid)
        original_alias = db.get(KnowledgeItem, alias[1]).name
        manifest = build_manifest(
            db,
            family,
            cid,
            [
                HistoricalEdit(
                    knowledge_ids=[alias[1], first[1]],
                    name=original_alias,
                    category="知识点",
                    rules=["两数相加", "不同分母通分"],
                    confirmed_record_ids=[first_record, alias_record],
                    equivalence_basis="两份确认记录都只覆盖计算两数相加。",
                )
            ],
        )
        assert manifest["changes"][0]["target_id"] == first[1]
        assert manifest["changes"][0]["rules"] == ["两数相加"]
        assert manifest["changes"][0]["pending_rules"] == ["不同分母通分"]
        assert not db.dirty and not db.new
    digest = manifest_digest(manifest)
    with (
        app.state.database.session_factory.begin() as db,
        pytest.raises(KnowledgeRepairConflict, match="digest"),
    ):
        apply_manifest(db, manifest, "0" * 64)
    with app.state.database.session_factory.begin() as db:
        assert apply_manifest(db, manifest, digest) == "applied"
    with app.state.database.session_factory.begin() as db:
        assert apply_manifest(db, manifest, digest) == "already_applied"
        assert db.get(KnowledgeItem, alias[1]).superseded_by_knowledge_id == first[1]
        assert db.get(KnowledgeItem, first[1]).name == original_alias
        assert db.get(ReviewItem, first[0]).review_count == 3
        assert db.get(ReviewItem, alias[0]).review_count == 9
        assert db.get(LearningRecord, alias_record).source == "photo"
        assert db.scalar(select(ReviewFeedback.review_item_id)) == alias[0]
        material = db.scalar(select(ReviewMaterial).where(ReviewMaterial.knowledge_id == first[1]))
        assert material is not None and material.status == "queued"
        assert "两数相加" in material.rules_json and "不同分母通分" not in material.rules_json
    with app.state.database.session_factory.begin() as db:
        assert rollback_manifest(db, family, cid, digest) == "rolled_back"
    with app.state.database.session_factory() as db:
        assert rollback_manifest(db, family, cid, digest) == "already_rolled_back"
        assert (
            db.scalar(select(ReviewMaterial).where(ReviewMaterial.knowledge_id == first[1])) is None
        )
        assert db.get(KnowledgeItem, alias[1]).review_status == "normal"
        assert db.get(ReviewItem, first[0]).review_count == 3
        after = PlanningService.daily_review_selection(db, family, cid)
        assert [[item["review_id"] for item in s["items"]] for s in after["sessions"]] == [
            [item["review_id"] for item in s["items"]] for s in before["sessions"]
        ]


def test_archived_stale_and_failed_batches_leave_no_partial_changes(
    app, family_headers, child, monkeypatch
):
    family, cid = family_headers["X-Family-ID"], child["id"]
    _, ids = seed(app, family, cid, size=2)
    with app.state.database.session_factory.begin() as db:
        db.get(Child, cid).active = False
        edits = []
        for index, (_, kid) in enumerate(ids):
            evidence = _confirmed(db, family, cid, kid, "manual", f"已确认的规则{index}")
            edits.append(
                HistoricalEdit(
                    knowledge_ids=[kid],
                    name=f"整理知识{index}",
                    category="运算",
                    rules=[f"已确认的规则{index}"],
                    confirmed_record_ids=[evidence],
                )
            )
    with app.state.database.session_factory() as db:
        manifest = build_manifest(db, family, cid, edits)
    digest = manifest_digest(manifest)
    with app.state.database.session_factory.begin() as db:
        db.get(ReviewItem, ids[0][0]).review_count = 3
    with (
        pytest.raises(KnowledgeRepairConflict, match="baseline"),
        app.state.database.session_factory.begin() as db,
    ):
        apply_manifest(db, manifest, digest)

    with app.state.database.session_factory() as db:
        manifest = build_manifest(db, family, cid, edits)
    digest = manifest_digest(manifest)
    actual = historical_rebuild._apply_change

    def fail_second(db, family, child, change, source):
        if change["target_id"] == ids[1][1]:
            raise RuntimeError("test batch persistence failure")
        return actual(db, family, child, change, source)

    with monkeypatch.context() as patch:
        patch.setattr(historical_rebuild, "_apply_change", fail_second)
        with (
            pytest.raises(RuntimeError, match="test batch persistence failure"),
            app.state.database.session_factory.begin() as db,
        ):
            apply_manifest(db, manifest, digest)
    with app.state.database.session_factory() as db:
        assert [db.get(KnowledgeItem, kid).name for _, kid in ids] == ["知识0", "知识1"]
        assert list(db.scalars(select(ReviewMaterial).where(ReviewMaterial.child_id == cid))) == []
    with app.state.database.session_factory.begin() as db:
        assert apply_manifest(db, manifest, digest) == "applied"
    with app.state.database.session_factory() as db:
        assert not db.get(Child, cid).active
        assert [db.get(KnowledgeItem, kid).category for _, kid in ids] == ["运算", "运算"]
        assert [db.get(KnowledgeItem, kid).name for _, kid in ids] == ["整理知识0", "整理知识1"]


def test_family_deletion_freezes_scan_apply_and_recovery(app, family_headers, child):
    family, cid = family_headers["X-Family-ID"], child["id"]
    _, ids = seed(app, family, cid, size=1)
    kid = ids[0][1]
    factory = app.state.database.session_factory
    with factory.begin() as db:
        db.add(Family(id=family, display_name="测试家庭"))
        record = _confirmed(db, family, cid, kid, "manual", "两数相加")
    with factory() as db:
        manifest = build_manifest(
            db,
            family,
            cid,
            [
                HistoricalEdit(
                    knowledge_ids=[kid],
                    name="两数相加",
                    category="运算",
                    rules=["两数相加"],
                    confirmed_record_ids=[record],
                )
            ],
        )
    digest = manifest_digest(manifest)
    with factory.begin() as db:
        db.get(Family, family).status = "deleting"
    for action in (
        lambda db: scan_history(db, family, cid),
        lambda db: scan_knowledge_evidence(db, family, cid, kid),
        lambda db: apply_manifest(db, manifest, digest),
    ):
        with (
            pytest.raises(KnowledgeRepairConflict, match="family_state_changed"),
            factory.begin() as db,
        ):
            action(db)
    with factory.begin() as db:
        db.get(Family, family).status = "active"
    with factory.begin() as db:
        assert apply_manifest(db, manifest, digest) == "applied"
    with factory.begin() as db:
        db.get(Family, family).status = "deleting"
    with (
        pytest.raises(KnowledgeRepairConflict, match="family_state_changed"),
        factory.begin() as db,
    ):
        rollback_manifest(db, family, cid, digest)
    with factory() as db:
        assert db.get(KnowledgeItem, kid).name == "两数相加"


def test_rollback_restores_existing_parent_created_overbudget_plan(app, family_headers, child):
    family, cid = family_headers["X-Family-ID"], child["id"]
    _, (old, alias, manual) = seed(app, family, cid, size=3)
    factory = app.state.database.session_factory
    today = local_date()
    tomorrow = today + timedelta(days=1)
    with factory.begin() as db:
        db.get(Child, cid).daily_budget_minutes = 10
        db.get(KnowledgeItem, old[1]).created_at -= timedelta(days=1)
        db.get(ReviewItem, manual[0]).due_date = tomorrow + timedelta(days=2)
        evidence = [
            _confirmed(db, family, cid, kid, "manual", "两数相加") for kid in (old[1], alias[1])
        ]
    with factory() as db:
        assert (
            PlanningService.daily_review_selection(db, family, cid, day=tomorrow)["planned_minutes"]
            == 10
        )
    with factory.begin() as db:
        schedule_review(
            db,
            family,
            cid,
            manual[0],
            action="tomorrow",
            base_day=today,
            expected_version=0,
            idempotency_key="historical-budget-fixture",
        )
    with factory() as db:
        assert (
            PlanningService.daily_review_selection(db, family, cid, day=tomorrow)["planned_minutes"]
            == 15
        )
        plan = db.scalar(
            select(DailyReviewPlan).where(
                DailyReviewPlan.family_id == family,
                DailyReviewPlan.child_id == cid,
                DailyReviewPlan.plan_date == tomorrow,
            )
        )
        plan_id = plan.id
        edit = HistoricalEdit(
            knowledge_ids=[old[1], alias[1]],
            name="两数相加",
            category="运算",
            rules=["两数相加"],
            confirmed_record_ids=evidence,
        )
        manifest = build_manifest(db, family, cid, [edit])
    digest = manifest_digest(manifest)
    with factory.begin() as db:
        assert apply_manifest(db, manifest, digest) == "applied"
        assert db.get(DailyReviewPlan, plan_id).total_minutes == 10
    with factory.begin() as db:
        manual_slot = db.scalar(
            select(DailyReviewPlanItem).where(
                DailyReviewPlanItem.plan_id == plan_id,
                DailyReviewPlanItem.review_item_id == manual[0],
            )
        )
        manual_slot_id, original_ordinal = manual_slot.id, manual_slot.ordinal
        manual_slot.ordinal += 1
    with (
        pytest.raises(KnowledgeRepairConflict, match="review_plan_slot_changed"),
        factory.begin() as db,
    ):
        rollback_manifest(db, family, cid, digest)
    with factory.begin() as db:
        assert db.get(KnowledgeItem, alias[1]).review_status == "superseded"
        db.get(DailyReviewPlanItem, manual_slot_id).ordinal = original_ordinal
    with factory.begin() as db:
        assert rollback_manifest(db, family, cid, digest) == "rolled_back"
        assert db.get(DailyReviewPlan, plan_id).total_minutes == 15
        assert db.get(ReviewScheduleOverride, manual[0]).scheduled_on == tomorrow
