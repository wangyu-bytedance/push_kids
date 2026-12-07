"""Exercise scoped mathematical identity through the parent confirmation boundary."""

import json
from datetime import timedelta

import pytest
from push_kids.agent_processing.contracts import AnalysisProposal
from push_kids.agent_processing.review_material_input import prepare_review_materials
from push_kids.bootstrap.app import create_app
from push_kids.knowledge.review_models import ReviewMaterial
from push_kids.persistence.models import (
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningSubmission,
    ReviewItem,
)
from push_kids.platform.config import Settings
from push_kids.platform.time import utcnow
from sqlalchemy import func, select


@pytest.fixture(params=[False, True], ids=["bank-off", "bank-on"])
def app(tmp_path, request):
    return create_app(
        Settings(
            PUSH_KIDS_ENV="test",
            PUSH_KIDS_DATABASE_URL="sqlite:///:memory:",
            PUSH_KIDS_MEDIA_ROOT=tmp_path / "uploads",
            PUSH_KIDS_AI_PROVIDER="test",
            PUSH_KIDS_RUN_WORKER=False,
            PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=False,
            PUSH_KIDS_REVIEW_MATERIALS_ENABLED=request.param,
        )
    )


def confirm_math(
    client,
    headers,
    child,
    names,
    *,
    subject="数学",
    days=0,
    category="10以内数的认识",
    existing_id=None,
):
    response = client.post(
        "/api/v1/submissions",
        headers=headers,
        json={
            "child_id": child["id"],
            "occurred_at": (utcnow() - timedelta(days=days)).isoformat(),
            "input_text": "；".join(names),
        },
    )
    assert response.status_code == 202, response.text
    sid = response.json()["id"]
    result = client.post(
        f"/api/v1/submissions/{sid}/confirm",
        headers=headers,
        json={
            "manual_entry": True,
            "proposal": {
                "summary": "家长确认本次学过的内容",
                "subject_name": subject,
                "knowledge_points": [
                    {
                        "name": name,
                        "category": category,
                        "existing_knowledge_id": existing_id,
                        "direct_evidence": [{"source": "parent_text", "detail": name}],
                    }
                    for name in names
                ],
            },
        },
    )
    return sid, result


@pytest.mark.parametrize("days", [0, 2])
def test_confirmed_six_and_seven_share_one_review_and_keep_both_sources(
    client, app, family_headers, child, days
):
    first_sid, first = confirm_math(client, family_headers, child, ["6以内数的分与合"], days=days)
    assert first.status_code == 200, first.text
    second_sid, second = confirm_math(client, family_headers, child, ["7的分解与组成"])
    assert second.status_code == 200, second.text
    assert second.json()["knowledge_item_ids"] == first.json()["knowledge_item_ids"]
    assert second.json()["review_item_ids"] == first.json()["review_item_ids"]
    knowledge_id = first.json()["knowledge_item_ids"][0]
    with app.state.database.session_factory() as db:
        assert db.get(KnowledgeItem, knowledge_id).name == "数的分与合"
        assert db.scalar(select(func.count()).select_from(KnowledgeOccurrence)) == 2
        assert db.scalar(select(func.count()).select_from(ReviewItem)) == 1
        if db.info.get("review_materials_enabled"):
            materials = list(
                db.scalars(
                    select(ReviewMaterial).where(ReviewMaterial.knowledge_id == knowledge_id)
                )
            )
            assert len(materials) == 2
            assert all(material.rules_json != "[]" for material in materials)
    assert first_sid != second_sid
    if days == 0:
        # First learning is scheduled for a later check by the existing planning policy.
        return
    feedback = client.post(
        f"/api/v1/reviews/{first.json()['review_item_ids'][0]}/feedback",
        headers=family_headers,
        json={"action": "complete"},
    )
    assert feedback.status_code == 200, feedback.text
    with app.state.database.session_factory() as db:
        assert db.get(ReviewItem, first.json()["review_item_ids"][0]).review_count == 1


def test_same_batch_decomposition_is_one_identity_with_both_evidence_items(
    client, app, family_headers, child
):
    sid, response = confirm_math(
        client, family_headers, child, ["6以内数的分与合", "7的分解与组成"]
    )
    assert response.status_code == 200, response.text
    assert len(response.json()["knowledge_item_ids"]) == 1
    detail = client.get(f"/api/v1/submissions/{sid}", headers=family_headers).json()
    assert {e["detail"] for e in detail["proposal"]["knowledge_points"][0]["direct_evidence"]} == {
        "6以内数的分与合",
        "7的分解与组成",
    }
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(KnowledgeOccurrence)) == 1


@pytest.mark.parametrize(
    "name",
    [
        "7的分解组成与7的加减法",
        "分解质因数",
        "20以内数的组成",
        "凑十法",
        "6和7的分解与7的加减法",
        "6和17的分解",
        "6的数位组成",
    ],
)
def test_distinct_mathematical_targets_keep_independent_progress(
    client, app, family_headers, child, name
):
    _, first = confirm_math(client, family_headers, child, ["6以内数的分与合"])
    _, other = confirm_math(client, family_headers, child, [name])
    assert first.status_code == other.status_code == 200
    assert first.json()["knowledge_item_ids"] != other.json()["knowledge_item_ids"]


def rename_legacy(app, result, name):
    with app.state.database.session_factory() as db:
        knowledge = db.get(KnowledgeItem, result.json()["knowledge_item_ids"][0])
        knowledge.name = name
        knowledge.normalized_name = name
        knowledge.category = "10以内数的认识"
        db.commit()


def test_single_legacy_alias_is_inherited_without_rewriting_old_progress(
    client, app, family_headers, child
):
    _, first = confirm_math(client, family_headers, child, ["6以内数的分与合"])
    rename_legacy(app, first, "6以内数的分与合")
    _, second = confirm_math(client, family_headers, child, ["7的分解与组成"])
    assert second.status_code == 200, second.text
    assert first.json()["knowledge_item_ids"] == second.json()["knowledge_item_ids"]
    with app.state.database.session_factory() as db:
        assert (
            db.get(KnowledgeItem, first.json()["knowledge_item_ids"][0]).name == "6以内数的分与合"
        )


def test_legacy_combined_title_is_reused_for_another_number(client, app, family_headers, child):
    _, legacy = confirm_math(client, family_headers, child, ["6的分解"])
    rename_legacy(app, legacy, "6和7的分解")
    _, latest = confirm_math(client, family_headers, child, ["8的分解"])
    assert latest.status_code == 200, latest.text
    assert legacy.json()["review_item_ids"] == latest.json()["review_item_ids"]


def test_later_confirmation_keeps_permanent_supersession(client, app, family_headers, child):
    from push_kids.knowledge.supersession import supersede
    from push_kids.planning.supersession import reconcile_superseded

    family, cid = family_headers["X-Family-ID"], child["id"]
    _, first = confirm_math(client, family_headers, child, ["6的分解"])
    _, successor = confirm_math(client, family_headers, child, ["另一已确认目标"])
    original_id = first.json()["knowledge_item_ids"][0]
    covering_id = successor.json()["knowledge_item_ids"][0]
    with app.state.database.session_factory.begin() as db:
        assert supersede(db, family, cid, original_id, covering_id)
        reconcile_superseded(db, family, cid, original_id)
    _, updated = confirm_math(client, family_headers, child, ["7的分解"])
    assert updated.status_code == 200, updated.text
    assert updated.json()["review_item_ids"] == first.json()["review_item_ids"]
    with app.state.database.session_factory() as db:
        original = db.get(KnowledgeItem, original_id)
        assert (original.review_status, original.superseded_by_knowledge_id) == (
            "superseded",
            covering_id,
        )
        assert db.scalar(select(func.count()).select_from(ReviewItem)) == 2


def test_ambiguous_legacy_progress_keeps_draft_and_accepts_exact_parent_choice(
    client, app, family_headers, child
):
    _, first = confirm_math(client, family_headers, child, ["6以内数的分与合"])
    rename_legacy(app, first, "6以内数的分与合")
    with app.state.database.session_factory() as db:
        original = db.get(KnowledgeItem, first.json()["knowledge_item_ids"][0])
        second = KnowledgeItem(
            family_id=original.family_id,
            child_id=original.child_id,
            subject_id=original.subject_id,
            name="7的分解与组成",
            normalized_name="7的分解与组成",
            category=original.category,
            review_method=original.review_method,
            estimated_minutes=3,
        )
        db.add(second)
        db.commit()
    sid, blocked = confirm_math(client, family_headers, child, ["8的分解与组成"])
    assert blocked.status_code == 409, blocked.text
    assert "完整名称" in blocked.json()["error"]["message"]
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(KnowledgeItem)) == 2
    # The shipped editor can change this title, preserving the new source evidence.
    result = client.post(
        f"/api/v1/submissions/{sid}/confirm",
        headers=family_headers,
        json={
            "manual_entry": True,
            "proposal": {
                "summary": "确认8的分合",
                "subject_name": "数学",
                "knowledge_points": [
                    {
                        "name": "6以内数的分与合",
                        "category": "10以内数的认识",
                        "direct_evidence": [{"source": "parent_text", "detail": "8的分解与组成"}],
                    }
                ],
            },
        },
    )
    assert result.status_code == 200, result.text
    assert result.json()["knowledge_item_ids"] == first.json()["knowledge_item_ids"]


@pytest.mark.parametrize("first_title", ["6以内的分解", "6和7的数的分与合"])
def test_users_original_decomposition_titles_and_existing_broad_category(
    client, app, family_headers, child, first_title
):
    _, first = confirm_math(
        client, family_headers, child, [first_title], category="10以内数的认识与加减"
    )
    _, second = confirm_math(
        client, family_headers, child, ["7以内的分解"], category="10以内数的认识与加减"
    )
    assert first.status_code == second.status_code == 200
    assert first.json()["knowledge_item_ids"] == second.json()["knowledge_item_ids"]
    with app.state.database.session_factory() as db:
        assert db.get(KnowledgeItem, first.json()["knowledge_item_ids"][0]).name == "数的分与合"


def test_decomposition_selected_identity_is_scoped_to_child(client, app, family_headers, child):
    _, first = confirm_math(client, family_headers, child, ["6以内数的分与合"])
    second_child = client.post(
        "/api/v1/children",
        headers=family_headers,
        json={
            "name": "另一个孩子",
            "grade": "小学一年级",
            "daily_budget_minutes": 15,
        },
    ).json()
    _, denied = confirm_math(
        client,
        family_headers,
        second_child,
        ["7以内的分解"],
        existing_id=first.json()["knowledge_item_ids"][0],
    )
    assert denied.status_code == 400, denied.text
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(KnowledgeOccurrence)) == 1
    _, own = confirm_math(client, family_headers, second_child, ["7以内的分解"])
    assert own.status_code == 200, own.text
    assert own.json()["knowledge_item_ids"] != first.json()["knowledge_item_ids"]


@pytest.mark.parametrize("stale", [False, True], ids=["current-edit", "stale-edit"])
def test_old_two_material_draft_retains_each_parent_edited_source(
    client, app, family_headers, child, stale
):
    if not app.state.settings.review_materials_enabled:
        pytest.skip("requires review material bank")
    created = client.post(
        "/api/v1/submissions",
        headers=family_headers,
        json={
            "child_id": child["id"],
            "input_text": "6和7的分解",
            "occurred_at": utcnow().isoformat(),
        },
    )
    assert created.status_code == 202
    sid = created.json()["id"]
    proposal = AnalysisProposal(
        summary="本次学过6和7的分解",
        subject_name="数学",
        knowledge_points=[
            {
                "name": f"{number}的分解",
                "category": "10以内数的认识与加减",
                "direct_evidence": [{"source": "parent_text", "detail": f"{number}的分解"}],
            }
            for number in (6, 7)
        ],
    )
    with app.state.database.session_factory() as db:
        submission = db.get(LearningSubmission, sid)
        submission.state = "pending_confirmation"
        submission.proposal_json = proposal.model_dump_json()
        prepare_review_materials(db, submission, proposal)
        db.commit()
    endpoint = f"/api/v1/submissions/{sid}/review-materials"
    materials = client.get(endpoint, headers=family_headers).json()["items"]
    payload = proposal.model_dump()
    expected = {}
    for point, material in zip(payload["knowledge_points"], materials, strict=True):
        rules = [{**rule, "text": f"家长确认：仅{point['name']}"} for rule in material["rules"]]
        edited = client.patch(
            f"{endpoint}/{material['id']}",
            headers=family_headers,
            json={
                "revision": material["revision"],
                "rules": rules,
                "exam_points": material["exam_points"],
            },
        )
        assert edited.status_code == 200, edited.text
        expected[material["id"]] = rules
        point["review_material_id"] = material["id"]
        point["review_material_edit_version"] = (
            material["edit_version"] if stale else edited.json()["edit_version"]
        )
    confirmed = client.post(
        f"/api/v1/submissions/{sid}/confirm", headers=family_headers, json={"proposal": payload}
    )
    if stale:
        assert confirmed.status_code == 409, confirmed.text
        with app.state.database.session_factory() as db:
            assert db.scalar(select(func.count()).select_from(KnowledgeOccurrence)) == 0
        return
    assert confirmed.status_code == 200, confirmed.text
    assert len(confirmed.json()["knowledge_item_ids"]) == 1
    with app.state.database.session_factory() as db:
        rows = list(db.scalars(select(ReviewMaterial).where(ReviewMaterial.submission_id == sid)))
        assert {row.id: json.loads(row.rules_json) for row in rows} == expected
        assert {row.knowledge_id for row in rows} == set(confirmed.json()["knowledge_item_ids"])


def test_similar_legacy_name_with_distinct_category_is_not_inherited(
    client, app, family_headers, child
):
    _, factors = confirm_math(client, family_headers, child, ["6的分解"], category="质因数分解")
    _, split = confirm_math(client, family_headers, child, ["7的分解"])
    assert factors.status_code == split.status_code == 200
    assert factors.json()["knowledge_item_ids"] != split.json()["knowledge_item_ids"]


def test_overflowing_legacy_sources_keep_complete_draft_and_materials(
    client, app, family_headers, child
):
    created = client.post(
        "/api/v1/submissions",
        headers=family_headers,
        json={
            "child_id": child["id"],
            "input_text": "6和7的分解",
            "occurred_at": utcnow().isoformat(),
        },
    )
    sid = created.json()["id"]
    proposal = AnalysisProposal(
        summary="旧草稿保留各次来源与范围",
        subject_name="数学",
        knowledge_points=[
            {
                "name": f"{number}的分解",
                "category": "10以内数的认识与加减",
                "direct_evidence": [
                    {"source": "parent_text", "detail": f"{number}的分解第{index}份来源"}
                    for index in range(20)
                ],
            }
            for number in (6, 7)
        ],
    )
    with app.state.database.session_factory() as db:
        submission = db.get(LearningSubmission, sid)
        submission.state = "pending_confirmation"
        submission.proposal_json = proposal.model_dump_json()
        prepare_review_materials(db, submission, proposal)
        db.commit()
        original_materials = {
            row.id: row.rules_json
            for row in db.scalars(select(ReviewMaterial).where(ReviewMaterial.submission_id == sid))
        }
    response = client.post(
        f"/api/v1/submissions/{sid}/confirm",
        headers=family_headers,
        json={"proposal": proposal.model_dump()},
    )
    assert response.status_code == 400, response.text
    assert "分开" in response.json()["error"]["message"]
    with app.state.database.session_factory() as db:
        submission = db.get(LearningSubmission, sid)
        assert submission.state == "pending_confirmation"
        assert json.loads(submission.proposal_json) == proposal.model_dump()
        assert db.scalar(select(func.count()).select_from(KnowledgeOccurrence)) == 0
        assert db.scalar(select(func.count()).select_from(ReviewItem)) == 0
        assert {
            row.id: row.rules_json
            for row in db.scalars(select(ReviewMaterial).where(ReviewMaterial.submission_id == sid))
        } == original_materials
