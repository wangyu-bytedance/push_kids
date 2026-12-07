import json
from datetime import timedelta

import pytest
from push_kids.agent_processing.contracts import AnalysisProposal
from push_kids.knowledge.review_models import ReviewMaterial
from push_kids.learning.catalog_import import import_confirmed_catalog
from push_kids.learning.history import LearningHistory
from push_kids.persistence.models import (
    Child,
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    LearningSubmission,
    ReviewFeedback,
    ReviewItem,
    Subject,
)
from push_kids.platform.time import local_date, utcnow
from sqlalchemy import func, select


def catalog_input(app, family, child_id):
    targets = []
    with app.state.database.session_factory.begin() as db:
        db.get(Child, child_id).deleting = True
        for index, (name, count) in enumerate((("语文", 52), ("数学", 19), ("英语", 55))):
            subject = Subject(family_id=family, child_id=child_id, name=name, kind="learning")
            db.add(subject)
            db.flush()
            for position in range(count):
                number = len(targets) + 1
                targets.append(
                    {
                        "code": f"A{number:02}" if number <= 99 else f"B{number - 99:02}",
                        "subject_id": subject.id,
                        "name": "10以内数的分与合"
                        if index == 1 and position == 0
                        else f"{name}范围{position}",
                        "rules": [f"家长确认范围{position}", "只检查本次已确认范围"],
                    }
                )
    return targets


def test_catalog_import_is_transaction_neutral_exact_and_readable(app, child, family_headers):
    family, child_id = family_headers["X-Family-ID"], child["id"]
    targets = catalog_input(app, family, child_id)
    targets[0]["rules"][0] = "规" * 300
    confirmed_at = utcnow()
    session = app.state.database.session_factory
    with session() as db:
        result = import_confirmed_catalog(db, family, child_id, targets, confirmed_at, "a" * 64)
        assert set(result) == {item["code"] for item in targets}
        assert db.scalar(select(func.count(KnowledgeItem.id))) == 126
        db.rollback()
    with session() as db:
        assert db.scalar(select(func.count(KnowledgeItem.id))) == 0
        assert db.scalar(select(func.count(LearningRecord.id))) == 0
        assert db.scalar(select(func.count(LearningSubmission.id))) == 0
    with session.begin() as db:
        result = import_confirmed_catalog(db, family, child_id, targets, confirmed_at, "a" * 64)
    with session() as db:
        knowledge = list(db.scalars(select(KnowledgeItem)))
        assert {item.name for item in knowledge} == {item["name"] for item in targets}
        assert {item.estimated_minutes for item in knowledge} == {5}
        assert {item.created_at for item in knowledge} == {confirmed_at}
        assert not any("image" in (item.evidence_json or "") for item in knowledge)
        reviews = list(db.scalars(select(ReviewItem)))
        assert len(reviews) == 126
        for item in reviews:
            assert item.review_count == item.step == 0
            assert item.last_reviewed_on is None
            assert item.due_date == local_date(confirmed_at) + timedelta(days=1)
        assert db.scalar(select(func.count(ReviewFeedback.id))) == 0
        records = list(db.scalars(select(LearningRecord)))
        submissions = list(db.scalars(select(LearningSubmission)))
        assert len(records) == len(submissions) == 3
        assert {item.occurred_at for item in records + submissions} == {confirmed_at}
        assert {item.created_at for item in records + submissions} == {confirmed_at}
        assert all(
            item.state == "confirmed" and item.confirmed_at == confirmed_at for item in submissions
        )
        assert all(
            AnalysisProposal.model_validate_json(item.proposal_json).knowledge_points == []
            for item in submissions
        )
        occurrences = list(db.scalars(select(KnowledgeOccurrence)))
        assert len(occurrences) == len({item.knowledge_item_id for item in occurrences}) == 126
        assert {item.occurred_at for item in occurrences} == {confirmed_at}
        materials = list(db.scalars(select(ReviewMaterial)))
        assert len(materials) == 126
        assert all(item.status == "queued" and item.submission_id is None for item in materials)
        assert {item.knowledge_id for item in materials} == {item.id for item in knowledge}
        for target in targets:
            material = next(
                item
                for item in materials
                if item.knowledge_id == result[target["code"]]["knowledge_id"]
            )
            assert [item["text"] for item in json.loads(material.rules_json)] == target["rules"]
        db.get(Child, child_id).deleting = False
        db.commit()
    with session() as db:
        detail_counts = []
        for submission_id in {item["submission_id"] for item in result.values()}:
            detail = LearningHistory.detail(db, family, child_id, submission_id)
            detail_counts.append(sum(len(record["knowledge"]) for record in detail["records"]))
        assert sorted(detail_counts) == [19, 52, 55]


@pytest.mark.parametrize(
    "invalid",
    [
        "duplicate",
        "duplicate_identity",
        "foreign_subject",
        "wrong_counts",
        "old_image",
        "missing_rule",
        "too_many_rules",
        "naive_time",
        "bad_digest",
        "not_frozen",
        "inactive",
    ],
)
def test_catalog_import_rejects_before_writing(app, child, family_headers, invalid):
    family, child_id = family_headers["X-Family-ID"], child["id"]
    targets = catalog_input(app, family, child_id)
    confirmed_at = utcnow()
    if invalid == "duplicate":
        targets[1]["code"] = targets[0]["code"]
    elif invalid == "duplicate_identity":
        targets[1]["name"] = targets[0]["name"]
    elif invalid == "foreign_subject":
        targets[0]["subject_id"] = "outside-subject"
    elif invalid == "wrong_counts":
        targets[0]["subject_id"] = targets[-1]["subject_id"]
    elif invalid == "old_image":
        targets[0]["image"] = {"record_id": "old", "index": 1}
    elif invalid == "missing_rule":
        targets[0]["rules"] = []
    elif invalid == "too_many_rules":
        targets[0]["rules"] = [f"规则{i}" for i in range(9)]
    elif invalid == "naive_time":
        confirmed_at = confirmed_at.replace(tzinfo=None)
    with app.state.database.session_factory() as db:
        if invalid == "not_frozen":
            db.get(Child, child_id).deleting = False
        elif invalid == "inactive":
            db.get(Child, child_id).active = False
        with pytest.raises(ValueError):
            import_confirmed_catalog(
                db,
                family,
                child_id,
                targets,
                confirmed_at,
                "x" * 64 if invalid == "bad_digest" else "a" * 64,
            )
        assert db.scalar(select(func.count(KnowledgeItem.id))) == 0
        assert db.scalar(select(func.count(LearningSubmission.id))) == 0


def test_catalog_import_rejects_nonempty_scope_and_other_family(app, child, family_headers):
    family, child_id = family_headers["X-Family-ID"], child["id"]
    targets = catalog_input(app, family, child_id)
    with app.state.database.session_factory.begin() as db:
        import_confirmed_catalog(db, family, child_id, targets, utcnow(), "a" * 64)
    with app.state.database.session_factory() as db:
        with pytest.raises(ValueError):
            import_confirmed_catalog(db, family, child_id, targets, utcnow(), "a" * 64)
        with pytest.raises(ValueError):
            import_confirmed_catalog(db, "other-family", child_id, targets, utcnow(), "b" * 64)
        assert db.scalar(select(func.count(KnowledgeItem.id))) == 126
