"""Private catalogue lifecycle follows formal ownership without deleting shared facts."""

import hashlib

import pytest
from push_kids.children.curriculum_models import CurriculumPreference, CurriculumPreferenceRequest
from push_kids.knowledge.canonical_cleanup import purge_canonical_data
from push_kids.knowledge.identity import family_catalog_scope
from push_kids.knowledge.identity_models import (
    ConceptAlias,
    ExamPointDefinition,
    KnowledgeConceptDefinition,
)
from push_kids.learning.intake_models import LearningIntent
from push_kids.persistence.models import Child, KnowledgeItem, LearningSubmission, Subject
from push_kids.platform.time import utcnow
from sqlalchemy import select

from tests.integration.test_data_deletion import _actor, _child, _family


def _definition(db, family, name, child_ids=()):
    signature = hashlib.sha256(name.encode()).hexdigest()
    row = KnowledgeConceptDefinition(
        scope_key=family_catalog_scope(family) if family else "public",
        family_id=family,
        subject_name="语文",
        target_kind="character",
        concept_code=name,
        definition_signature=signature,
        structured_identity_json='{"character":"字"}',
        name=name,
        source_kind="parent_private" if family else "registered",
        source_reference="parent confirmation",
        catalog_revision="test-1",
    )
    db.add(row)
    db.flush()
    db.add(
        ConceptAlias(
            scope_key=row.scope_key,
            subject_name="语文",
            concept_id=row.id,
            alias=name,
            alias_signature=signature,
            equivalence_kind="exact",
        )
    )
    db.add(ExamPointDefinition(concept_id=row.id, point_code="p", name="字形", rule="认读字形"))
    for child_id in child_ids:
        subject = db.scalar(
            select(Subject).where(Subject.family_id == family, Subject.child_id == child_id)
        )
        db.add(
            KnowledgeItem(
                family_id=family,
                child_id=child_id,
                subject_id=subject.id,
                name=name,
                normalized_name=name,
                identity_key="cn:" + signature,
            )
        )
    db.flush()
    return row.id


def test_child_deletion_minimizes_only_attributed_unshared_private_catalog(app, client):
    actor = "canonical-child-delete"
    family = _family(client, actor)["family"]["id"]
    child = _child(client, actor, "目标")
    sibling = _child(client, actor, "保留")
    with app.state.database.session_factory.begin() as db:
        removed = _definition(db, family, "目标专用", [child["id"]])
        shared = _definition(db, family, "兄弟共用", [child["id"], sibling["id"]])
        unassigned = _definition(db, family, "家庭未归属")
        public = _definition(db, None, "公开字")
        subject = db.scalar(select(Subject.id).where(Subject.child_id == child["id"]))
    saved = client.put(
        f"/api/v1/children/{child['id']}/curriculum-preferences",
        headers=_actor(actor, "private-textbook"),
        json={"subject_id": subject, "expected_revision": 0, "publisher": "家长设置"},
    )
    assert saved.status_code == 200
    response = client.post(
        f"/api/v1/children/{child['id']}/deletion-requests",
        headers=_actor(actor, "canonical-child-delete"),
        json={"confirmation_name": "目标"},
    )
    assert response.status_code == 202
    assert app.state.deletion_worker.process_one()
    with app.state.database.session_factory() as db:
        assert db.get(KnowledgeConceptDefinition, removed) is None
        assert {row.id for row in db.scalars(select(KnowledgeConceptDefinition))} == {
            shared,
            unassigned,
            public,
        }
        assert db.scalar(select(ConceptAlias).where(ConceptAlias.concept_id == removed)) is None
        for model in (CurriculumPreference, CurriculumPreferenceRequest):
            assert db.scalar(select(model).where(model.child_id == child["id"])) is None
        assert (
            db.scalar(select(ExamPointDefinition).where(ExamPointDefinition.concept_id == removed))
            is None
        )


def test_family_deletion_removes_all_private_catalog_preserves_other_family_and_public(app, client):
    actor = "canonical-family-delete"
    family = _family(client, actor, "清理家庭")["family"]["id"]
    child = _child(client, actor, "孩子")
    other = _family(client, "canonical-other")["family"]["id"]
    with app.state.database.session_factory.begin() as db:
        attributed = _definition(db, family, "已学私有字", [child["id"]])
        unassigned = _definition(db, family, "尚未使用私有字")
        foreign = _definition(db, other, "另一家私有字")
        public = _definition(db, None, "公开通用字")
    response = client.post(
        "/api/v1/families/current/deletion-requests",
        headers=_actor(actor, "canonical-family-delete"),
        json={"confirmation_name": "清理家庭"},
    )
    assert response.status_code == 202
    assert app.state.deletion_worker.process_one()
    with app.state.database.session_factory() as db:
        assert {row.id for row in db.scalars(select(KnowledgeConceptDefinition))} == {
            foreign,
            public,
        }
        for deleted in (attributed, unassigned):
            assert db.scalar(select(ConceptAlias).where(ConceptAlias.concept_id == deleted)) is None
            assert (
                db.scalar(
                    select(ExamPointDefinition).where(ExamPointDefinition.concept_id == deleted)
                )
                is None
            )


@pytest.mark.parametrize("phase,retained", [("needs_input", True), ("cancelled", False)])
def test_pending_sibling_intake_protects_private_definitions(app, client, phase, retained):
    actor = "pending-private-" + phase
    family = _family(client, actor)["family"]["id"]
    child = _child(client, actor, "目标")
    sibling = _child(client, actor, "待处理")
    with app.state.database.session_factory.begin() as db:
        definition = _definition(db, family, "待处理可能引用", [child["id"]])
        sub = LearningSubmission(
            family_id=family,
            child_id=sibling["id"],
            source="manual",
            state="pending_confirmation",
            occurred_at=utcnow(),
        )
        db.add(sub)
        db.flush()
        db.add(
            LearningIntent(
                submission_id=sub.id,
                family_id=family,
                child_id=sibling["id"],
                actor_id="test-parent",
                save_mode="auto",
                input_digest="a" * 64,
                material_key="b" * 64,
                context_json="{}",
                expires_at=utcnow(),
                phase=phase,
            )
        )
    response = client.post(
        f"/api/v1/children/{child['id']}/deletion-requests",
        headers=_actor(actor, "delete-pending-private"),
        json={"confirmation_name": "目标"},
    )
    assert response.status_code == 202
    assert app.state.deletion_worker.process_one()
    with app.state.database.session_factory() as db:
        assert (db.get(KnowledgeConceptDefinition, definition) is not None) is retained


def test_private_definition_cleanup_rolls_back_with_deletion_transaction(app, client):
    actor = "canonical-rollback"
    family = _family(client, actor)["family"]["id"]
    child = _child(client, actor, "目标")
    with app.state.database.session_factory.begin() as db:
        definition = _definition(db, family, "只应随事务删除", [child["id"]])
        db.get(Child, child["id"]).deleting = True
    with app.state.database.session_factory() as db:
        purge_canonical_data(db, family, child["id"])
        assert db.get(KnowledgeConceptDefinition, definition) is None
        db.rollback()
    with app.state.database.session_factory() as db:
        assert db.get(KnowledgeConceptDefinition, definition) is not None
        assert db.scalar(select(ConceptAlias).where(ConceptAlias.concept_id == definition))
