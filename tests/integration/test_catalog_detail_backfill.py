"""Content maintenance must never recreate learning or move review progress."""

import copy
import json
from datetime import timedelta
from uuid import uuid4

import pytest
from push_kids.knowledge import catalog_detail_backfill as backfill
from push_kids.knowledge.catalog_receipt import mark_verified, record_commit
from push_kids.knowledge.historical_models import HistoricalReviewBatch
from push_kids.knowledge.review_material_contracts import ExamPoint, Rule
from push_kids.knowledge.review_materials import encode, point_key
from push_kids.knowledge.review_models import ReviewMaterial, ReviewQuestion
from push_kids.persistence.models import Family, KnowledgeItem, ReviewItem, Subject
from push_kids.platform.errors import ConflictError
from push_kids.platform.time import local_date, utcnow
from sqlalchemy import select


def seed(app, family_headers, child):
    family, cid = family_headers["X-Family-ID"], child["id"]
    targets, knowledge_ids, bindings = [], [], {}
    with app.state.database.session_factory.begin() as db:
        if db.get(Family, family) is None:
            db.add(Family(id=family, display_name="测试家庭"))
        subject = Subject(family_id=family, child_id=cid, name="数学", kind="learning")
        db.add(subject)
        db.flush()
        for index in range(3):
            knowledge = KnowledgeItem(
                family_id=family,
                child_id=cid,
                subject_id=subject.id,
                name=f"计算{index}",
                normalized_name=f"计算{index}",
                category="知识点",
            )
            db.add(knowledge)
            db.flush()
            review = ReviewItem(
                family_id=family,
                child_id=cid,
                knowledge_item_id=knowledge.id,
                due_date=local_date() + timedelta(days=5),
                review_count=2,
                step=2,
            )
            rule = Rule(id=uuid4().hex, text="10以内加法")
            point = ExamPoint(
                id=uuid4().hex,
                label="计算加法",
                rule="把两部分合起来。",
                example="3+5=8。",
                rule_ids=(rule.id,),
            )
            material = ReviewMaterial(
                family_id=family,
                child_id=cid,
                knowledge_id=knowledge.id,
                source_key=f"h:{knowledge.id}:catalog-reset:{'a' * 64}",
                name=knowledge.name,
                subject_name="数学",
                status="ready",
                rules_json=encode([rule]),
                exam_points_json=encode([point]),
                checked_points_json=json.dumps([point.id]),
                points_prepared=True,
            )
            db.add_all([review, material])
            db.flush()
            question = ReviewQuestion(
                family_id=family,
                child_id=cid,
                material_id=material.id,
                knowledge_id=knowledge.id,
                exam_point_id=point.id,
                exam_point_key=point_key(point),
                exam_point_label=point.label,
                ordinal=1,
                prompt="3+5=？",
                answer="8",
                explanation="把3和5合起来是8。",
            )
            db.add(question)
            db.flush()
            revised = point.model_copy(
                update={"rule": "合并两部分的数量时用加法；算出总数，再代回检查。"}
            )
            targets.append(
                {
                    "knowledge_id": knowledge.id,
                    "material_id": material.id,
                    "exam_points": [revised.model_dump(mode="json")],
                    "questions": [
                        {
                            "id": None,
                            "exam_point_id": point.id,
                            "ordinal": 2,
                            "prompt": "4+5=？",
                            "answer": "9",
                            "explanation": "把4和5合起来是9。",
                        }
                    ],
                    "gap_codes": [],
                }
            )
            knowledge_ids.append(str(knowledge.id))
            bindings[f"A{index:02}"] = {"knowledge_id": str(knowledge.id)}
        record_commit(db, family, cid, "a" * 64, bindings, utcnow().isoformat(), str(local_date()))
        mark_verified(db, family, cid, "a" * 64)
    return family, cid, knowledge_ids, targets


def prepared(app, family_headers, child):
    family, cid, ids, targets = seed(app, family_headers, child)
    with app.state.database.session_factory() as db:
        return backfill.prepare(db, family, cid, "a" * 64, targets, expected_knowledge_ids=ids)


def test_content_apply_preserves_source_and_progress_and_is_idempotent(app, family_headers, child):
    manifest = prepared(app, family_headers, child)
    factory = app.state.database.session_factory
    with factory() as db:
        before_rules = {m.id: m.rules_json for m in db.scalars(select(ReviewMaterial))}
        before_questions = {
            q.id: (q.prompt, q.answer, q.explanation) for q in db.scalars(select(ReviewQuestion))
        }
        before_progress = [
            (r.id, r.due_date, r.review_count, r.step, r.updated_at)
            for r in db.scalars(select(ReviewItem).order_by(ReviewItem.id))
        ]
    with factory.begin() as db:
        result = backfill.apply(db, manifest)
        assert result["state"] == "applied"
    with factory() as db:
        materials = list(db.scalars(select(ReviewMaterial)))
        assert len(materials) == 3
        assert {m.id: m.rules_json for m in materials} == before_rules
        assert {m.revision for m in materials} == {2}
        assert {m.edit_version for m in materials} == {2}
        assert all("代回检查" in json.loads(m.exam_points_json)[0]["rule"] for m in materials)
        questions = list(db.scalars(select(ReviewQuestion)))
        assert len(questions) == 6
        assert all(
            (q.prompt, q.answer, q.explanation) == before_questions[q.id]
            for q in questions
            if q.id in before_questions
        )
        assert [
            (r.id, r.due_date, r.review_count, r.step, r.updated_at)
            for r in db.scalars(select(ReviewItem).order_by(ReviewItem.id))
        ] == before_progress
        assert backfill.verify(db, manifest)["state"] == "verified"
    with factory.begin() as db:
        assert backfill.apply(db, manifest)["state"] == "already_applied"


def snapshot(app):
    with app.state.database.session_factory() as db:
        return {
            model.__tablename__: [
                backfill._snapshot(row) for row in db.scalars(select(model).order_by(model.id))
            ]
            for model in (
                KnowledgeItem,
                ReviewItem,
                ReviewMaterial,
                ReviewQuestion,
                HistoricalReviewBatch,
            )
        }


def test_prepare_and_transaction_dry_run_make_zero_persistent_writes(app, family_headers, child):
    family, cid, ids, targets = seed(app, family_headers, child)
    before = snapshot(app)
    factory = app.state.database.session_factory
    with factory() as db:
        manifest = backfill.prepare(db, family, cid, "a" * 64, targets, expected_knowledge_ids=ids)
        assert not db.new and not db.dirty and not db.deleted
        db.commit()
    assert snapshot(app) == before
    with factory() as db:
        backfill.apply(db, manifest)
        assert backfill.verify(db, manifest)["state"] == "verified"
        db.rollback()
    assert snapshot(app) == before


@pytest.mark.parametrize(
    "mutation",
    [
        "revision",
        "content",
        "question",
        "scope",
        "material",
        "running",
        "queued",
        "lease",
        "deleting",
    ],
)
def test_apply_rejects_current_drift_atomically(app, family_headers, child, mutation):
    manifest = prepared(app, family_headers, child)
    factory = app.state.database.session_factory
    with factory.begin() as db:
        material = db.scalar(select(ReviewMaterial).order_by(ReviewMaterial.id))
        if mutation == "revision":
            material.edit_version += 1
        elif mutation == "content":
            material.rules_json += " "
        elif mutation == "question":
            db.scalar(select(ReviewQuestion)).answer = "家长后改答案"
        elif mutation == "scope":
            db.add(
                KnowledgeItem(
                    family_id=manifest["family"],
                    child_id=manifest["child"],
                    subject_id=db.scalar(select(Subject.id)),
                    name="后增范围",
                    normalized_name="后增范围",
                    category="知识点",
                )
            )
        elif mutation == "material":
            db.delete(material)
        elif mutation in {"running", "queued"}:
            material.status = mutation
        elif mutation == "lease":
            material.lease_token = str(uuid4())
        elif mutation == "deleting":
            from push_kids.persistence.models import Child

            db.get(Child, manifest["child"]).deleting = True
    baseline = snapshot(app)
    with pytest.raises(ConflictError), factory.begin() as db:
        backfill.apply(db, manifest)
    assert snapshot(app) == baseline


@pytest.mark.parametrize(
    "mutation",
    [
        "family",
        "child",
        "expected",
        "new_rule",
        "old_point_removed",
        "rule_ids",
        "duplicate_slot",
        "digest",
    ],
)
def test_rejects_cross_scope_and_invalid_content(app, family_headers, child, mutation):
    family, cid, ids, targets = seed(app, family_headers, child)
    if mutation == "family":
        family = "other-family"
    elif mutation == "child":
        cid = str(uuid4())
    elif mutation == "expected":
        ids = ids[:-1]
    elif mutation == "new_rule":
        targets[0]["exam_points"][0]["rule_ids"] = [str(uuid4())]
    elif mutation == "old_point_removed":
        targets[0]["exam_points"][0]["id"] = str(uuid4())
    elif mutation == "rule_ids":
        targets[0]["exam_points"][0]["rule_ids"] *= 2
    elif mutation == "duplicate_slot":
        targets[0]["questions"] *= 2
    factory = app.state.database.session_factory
    if mutation == "digest":
        with factory() as db:
            manifest = backfill.prepare(
                db, family, cid, "a" * 64, targets, expected_knowledge_ids=ids
            )
        manifest["after"]["materials"][0]["rules_json"] = "[]"
        with pytest.raises(ConflictError, match="manifest_digest"), factory.begin() as db:
            backfill.apply(db, manifest)
    else:
        with pytest.raises((ConflictError, ValueError)), factory() as db:
            backfill.prepare(db, family, cid, "a" * 64, targets, expected_knowledge_ids=ids)


def test_existing_question_edit_requires_selection_guard_and_preserves_id(
    app, family_headers, child
):
    family, cid, ids, targets = seed(app, family_headers, child)
    factory = app.state.database.session_factory
    with factory() as db:
        question = db.scalar(
            select(ReviewQuestion).where(ReviewQuestion.material_id == targets[0]["material_id"])
        )
        qid = question.id
        targets[0]["questions"].append(
            {
                "id": qid,
                "exam_point_id": question.exam_point_id,
                "ordinal": 1,
                "prompt": "2+5=？",
                "answer": "7",
                "explanation": "合并2和5得7。",
            }
        )
        manifest = backfill.prepare(db, family, cid, "a" * 64, targets, expected_knowledge_ids=ids)
    with pytest.raises(ConflictError, match="selection_guard_required"), factory.begin() as db:
        backfill.apply(db, manifest)

    def selected(db, family, child, question_ids):
        assert question_ids == {qid}
        raise ConflictError("selected_question")

    with pytest.raises(ConflictError, match="selected_question"), factory.begin() as db:
        backfill.apply(db, manifest, selection_guard=selected)
    with factory.begin() as db:
        backfill.apply(db, manifest, selection_guard=lambda *args: None)
    with factory() as db:
        assert db.get(ReviewQuestion, qid).answer == "7"


def test_truthful_gaps_and_new_points_remain_in_confirmed_rules(app, family_headers, child):
    family, cid, ids, targets = seed(app, family_headers, child)
    targets[0]["exam_points"][0]["example"] = ""
    targets[0]["gap_codes"] = ["该考点缺少原题条件，需要家长补充材料。"]
    point = copy.deepcopy(targets[1]["exam_points"][0])
    point["id"] = str(uuid4())
    point["label"] = "第二个加法例子"
    targets[1]["exam_points"].append(point)
    factory = app.state.database.session_factory
    with factory() as db:
        manifest = backfill.prepare(db, family, cid, "a" * 64, targets, expected_knowledge_ids=ids)
    with factory.begin() as db:
        backfill.apply(db, manifest)
    with factory() as db:
        assert db.get(ReviewMaterial, targets[0]["material_id"]).status == "needs_confirmation"
        assert db.get(ReviewMaterial, targets[1]["material_id"]).status == "needs_confirmation"
        assert db.get(ReviewMaterial, targets[2]["material_id"]).status == "ready"


def test_conditional_rollback_restores_content_monotonic_versions_and_checks_selection(
    app, family_headers, child
):
    manifest = prepared(app, family_headers, child)
    factory = app.state.database.session_factory
    with factory.begin() as db:
        backfill.apply(db, manifest)
    with pytest.raises(ConflictError, match="selection_guard_required"), factory.begin() as db:
        backfill.rollback(db, manifest)

    def selected(*args):
        raise ConflictError("selected_question")

    with pytest.raises(ConflictError, match="selected_question"), factory.begin() as db:
        backfill.rollback(db, manifest, selection_guard=selected)
    with factory.begin() as db:
        assert (
            backfill.rollback(db, manifest, selection_guard=lambda *args: None)["state"]
            == "rolled_back"
        )
    with factory() as db:
        material_state = [
            backfill._snapshot(row)
            for row in db.scalars(select(ReviewMaterial).order_by(ReviewMaterial.id))
        ]
        expected = copy.deepcopy(manifest["before"]["materials"])
        for row in expected:
            row["revision"] += 2
            row["edit_version"] += 2
        assert material_state == expected
        assert [
            backfill._snapshot(row)
            for row in db.scalars(select(ReviewQuestion).order_by(ReviewQuestion.id))
        ] == manifest["before"]["questions"]
    with factory.begin() as db:
        assert backfill.rollback(db, manifest)["state"] == "already_rolled_back"


def test_post_edit_refuses_rollback_and_verify(app, family_headers, child):
    manifest = prepared(app, family_headers, child)
    factory = app.state.database.session_factory
    with factory.begin() as db:
        backfill.apply(db, manifest)
    with factory.begin() as db:
        db.scalar(select(ReviewMaterial)).exam_points_json += " "
    before = snapshot(app)
    with pytest.raises(ConflictError, match="preimage_drift"), factory.begin() as db:
        backfill.rollback(db, manifest, selection_guard=lambda *args: None)
    with pytest.raises(ConflictError, match="preimage_drift"), factory() as db:
        backfill.verify(db, manifest)
    assert snapshot(app) == before


def test_original_missing_ids_are_not_resurrected(app, family_headers, child):
    family, cid, ids, targets = seed(app, family_headers, child)
    factory = app.state.database.session_factory
    missing = str(uuid4())
    with factory.begin() as db:
        receipt = db.get(HistoricalReviewBatch, "a" * 64)
        payload = json.loads(receipt.rollback_json)
        payload["new_ids"]["A99"] = {"knowledge_id": missing}
        receipt.rollback_json = json.dumps(payload)
    with factory() as db:
        manifest = backfill.prepare(db, family, cid, "a" * 64, targets, expected_knowledge_ids=ids)
    with factory.begin() as db:
        backfill.apply(db, manifest)
    with factory() as db:
        assert db.get(KnowledgeItem, missing) is None
        assert set(db.scalars(select(KnowledgeItem.id))) == set(ids)


def test_resealed_manifest_cannot_change_confirmed_rules_or_delete_questions(
    app, family_headers, child
):
    manifest = prepared(app, family_headers, child)
    manifest["after"]["materials"][0]["rules_json"] = "[]"
    manifest["digest"] = backfill._digest(
        {key: value for key, value in manifest.items() if key != "digest"}
    )
    with (
        pytest.raises(ConflictError, match="manifest_content"),
        app.state.database.session_factory.begin() as db,
    ):
        backfill.apply(db, manifest)


def test_mid_write_failure_rolls_back_full_batch(app, family_headers, child, monkeypatch):
    manifest = prepared(app, family_headers, child)
    before = snapshot(app)
    original_write = backfill._write

    def broken_write(*args):
        original_write(*args)
        raise RuntimeError("synthetic storage failure after flush")

    monkeypatch.setattr(backfill, "_write", broken_write)
    with pytest.raises(RuntimeError), app.state.database.session_factory.begin() as db:
        backfill.apply(db, manifest)
    assert snapshot(app) == before
