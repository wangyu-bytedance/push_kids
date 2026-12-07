import json

import pytest
from push_kids.agent_processing.contracts import AnalysisProposal
from push_kids.agent_processing.review_material_input import prepare_review_materials
from push_kids.bootstrap.app import create_app
from push_kids.knowledge.review_materials import new_material
from push_kids.knowledge.review_models import ReviewMaterial
from push_kids.persistence.models import KnowledgeOccurrence, LearningSubmission
from push_kids.platform.config import Settings
from push_kids.platform.time import utcnow
from sqlalchemy import func, select


@pytest.fixture
def app(tmp_path):
    return create_app(
        Settings(
            PUSH_KIDS_ENV="test",
            PUSH_KIDS_DATABASE_URL="sqlite:///:memory:",
            PUSH_KIDS_MEDIA_ROOT=tmp_path / "uploads",
            PUSH_KIDS_AI_PROVIDER="test",
            PUSH_KIDS_RUN_WORKER=False,
            PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=False,
            PUSH_KIDS_REVIEW_MATERIALS_ENABLED=True,
        )
    )


def draft(client, app, headers, child, details):
    response = client.post(
        "/api/v1/submissions",
        headers=headers,
        json={
            "child_id": child["id"],
            "input_text": "家长原始数学说明",
            "occurred_at": utcnow().isoformat(),
        },
    )
    assert response.status_code == 202
    sid = response.json()["id"]
    proposal = AnalysisProposal(
        summary="本次分合范围",
        subject_name="数学",
        knowledge_points=[
            {
                "name": "数的分与合",
                "category": "数的分与合",
                "direct_evidence": [
                    {"source": "parent_text", "detail": detail} for detail in details
                ],
            }
        ],
    )
    with app.state.database.session_factory() as db:
        submission = db.get(LearningSubmission, sid)
        submission.state = "pending_confirmation"
        submission.proposal_json = proposal.model_dump_json()
        prepare_review_materials(db, submission, proposal)
        db.commit()
    return sid, proposal.model_dump()


def texts(db, sid):
    return {
        row.id: [rule["text"] for rule in json.loads(row.rules_json)]
        for row in db.scalars(select(ReviewMaterial).where(ReviewMaterial.submission_id == sid))
    }


def test_parent_edited_six_is_preserved_and_new_seven_gets_its_own_material(
    client, app, family_headers, child
):
    original = ["6分成1和5", "6分成2和4"]
    sid, proposal = draft(client, app, family_headers, child, original)
    endpoint = f"/api/v1/submissions/{sid}/review-materials"
    (material,) = client.get(endpoint, headers=family_headers).json()["items"]
    edited = [{**material["rules"][0], "text": "家长改为仅复习6分成1和5"}]
    patch = client.patch(
        f"{endpoint}/{material['id']}",
        headers=family_headers,
        json={
            "revision": material["revision"],
            "rules": edited,
            "exam_points": [],
        },
    )
    assert patch.status_code == 200, patch.text
    proposal["knowledge_points"][0]["direct_evidence"].append(
        {"source": "parent_text", "detail": "7分成3和4"}
    )
    confirmed = client.post(
        f"/api/v1/submissions/{sid}/confirm", headers=family_headers, json={"proposal": proposal}
    )
    assert confirmed.status_code == 200, confirmed.text
    with app.state.database.session_factory() as db:
        saved = texts(db, sid)
        assert saved[material["id"]] == [edited[0]["text"]]
        assert len(saved) == 2
        combined = "\n".join(text for rules in saved.values() for text in rules)
        assert "7分成3和4" in combined
        assert "6分成2和4" not in combined


@pytest.mark.parametrize("count", [13, 20])
def test_prepared_material_keeps_every_confirmed_evidence_within_rule_budget(
    client, app, family_headers, child, count
):
    details = [f"分合范围{index:02}：" + "明确的数字关系" * 10 for index in range(count)]
    sid, proposal = draft(client, app, family_headers, child, details)
    with app.state.database.session_factory() as db:
        rules = next(iter(texts(db, sid).values()))
        assert len(rules) <= 12
        assert all(len(rule) <= 300 for rule in rules)
        assert all(detail in "\n".join(rules) for detail in details)
    result = client.post(
        f"/api/v1/submissions/{sid}/confirm", headers=family_headers, json={"proposal": proposal}
    )
    assert result.status_code == 200, result.text
    with app.state.database.session_factory() as db:
        assert all(detail in "\n".join(next(iter(texts(db, sid).values()))) for detail in details)


def test_unrepresentable_material_keeps_editable_draft_and_blocks_confirmation(
    client, app, family_headers, child
):
    details = [f"范围{index:02}" + "数" * 195 for index in range(20)]
    sid, proposal = draft(client, app, family_headers, child, details)
    detail = client.get(f"/api/v1/submissions/{sid}", headers=family_headers).json()
    assert any("分开" in text for text in detail["proposal"]["uncertainties"])
    response = client.post(
        f"/api/v1/submissions/{sid}/confirm", headers=family_headers, json={"proposal": proposal}
    )
    assert response.status_code == 409, response.text
    with app.state.database.session_factory() as db:
        submission = db.get(LearningSubmission, sid)
        assert submission.state == "pending_confirmation"
        assert (
            json.loads(submission.proposal_json)["knowledge_points"][0]["direct_evidence"]
            == (proposal["knowledge_points"][0]["direct_evidence"])
        )
        assert db.scalar(select(func.count()).select_from(KnowledgeOccurrence)) == 0


@pytest.mark.parametrize("edited", [False, True], ids=["old-truncation", "parent-deletion"])
def test_legacy_twenty_source_card_proves_coverage_without_restoring_parent_deletions(
    client, app, family_headers, child, edited
):
    details = [f"旧草稿分合范围{index:02}" for index in range(20)]
    sid, proposal = draft(client, app, family_headers, child, details)
    with app.state.database.session_factory() as db:
        material = db.scalar(select(ReviewMaterial).where(ReviewMaterial.submission_id == sid))
        material.rules_json = json.dumps(
            [{"id": f"r{index}", "text": text} for index, text in enumerate(details[:12])],
            ensure_ascii=False,
        )
        material.source_key = f"s:{sid}:k:00"
        db.commit()
    if edited:
        endpoint = f"/api/v1/submissions/{sid}/review-materials"
        (material,) = client.get(endpoint, headers=family_headers).json()["items"]
        patch = client.patch(
            f"{endpoint}/{material['id']}",
            headers=family_headers,
            json={
                "revision": material["revision"],
                "rules": [material["rules"][0]],
                "exam_points": [],
            },
        )
        assert patch.status_code == 200, patch.text
    response = client.post(
        f"/api/v1/submissions/{sid}/confirm", headers=family_headers, json={"proposal": proposal}
    )
    if edited:
        assert response.status_code == 409, response.text
        with app.state.database.session_factory() as db:
            assert db.get(LearningSubmission, sid).state == "pending_confirmation"
            assert db.scalar(select(func.count()).select_from(KnowledgeOccurrence)) == 0
        return
    assert response.status_code == 200, response.text
    with app.state.database.session_factory() as db:
        saved = texts(db, sid)
        combined = "\n".join(rule for rules in saved.values() for rule in rules)
        assert all(detail in combined for detail in details)
        assert len(saved) == 2


def test_complete_new_twenty_source_card_allows_parent_to_remove_rules(
    client, app, family_headers, child
):
    sid, proposal = draft(
        client, app, family_headers, child, [f"分合{index:02}" for index in range(20)]
    )
    endpoint = f"/api/v1/submissions/{sid}/review-materials"
    (material,) = client.get(endpoint, headers=family_headers).json()["items"]
    patch = client.patch(
        f"{endpoint}/{material['id']}",
        headers=family_headers,
        json={
            "revision": material["revision"],
            "rules": [],
            "exam_points": [],
        },
    )
    assert patch.status_code == 200, patch.text
    response = client.post(
        f"/api/v1/submissions/{sid}/confirm", headers=family_headers, json={"proposal": proposal}
    )
    assert response.status_code == 200, response.text
    with app.state.database.session_factory() as db:
        assert texts(db, sid) == {material["id"]: []}


@pytest.mark.parametrize("with_id", [False, True], ids=["legacy-no-id", "explicit-id"])
def test_removed_card_with_same_source_text_is_not_readopted_when_another_scope_is_added(
    client, app, family_headers, child, with_id
):
    sid, proposal = draft(client, app, family_headers, child, ["同一张材料的分合练习"])
    with app.state.database.session_factory() as db:
        submission = db.get(LearningSubmission, sid)
        original = json.loads(submission.proposal_json)
        original["knowledge_points"][0]["name"] = "6的分解"
        original["knowledge_points"].append({**original["knowledge_points"][0], "name": "7的分解"})
        submission.proposal_json = json.dumps(original, ensure_ascii=False)
        extra = new_material(
            db,
            family_id=submission.family_id,
            child_id=submission.child_id,
            submission_id=sid,
            source_key=f"s:{sid}:k:01",
            knowledge_index=1,
            name="7的分解",
            subject_name="数学",
            evidence=["同一张材料的分合练习"],
        )
        db.commit()
        removed_id = extra.id
    endpoint = f"/api/v1/submissions/{sid}/review-materials"
    first = client.get(endpoint, headers=family_headers).json()["items"][0]
    point = {
        **proposal["knowledge_points"][0],
        "name": "6的分解",
    }
    if with_id:
        point.update(
            review_material_id=first["id"], review_material_edit_version=first["edit_version"]
        )
    proposal["knowledge_points"] = [
        point,
        {
            "name": "8的分解",
            "category": "数的分与合",
            "direct_evidence": [{"source": "parent_text", "detail": "8分成3和5"}],
        },
    ]
    response = client.post(
        f"/api/v1/submissions/{sid}/confirm", headers=family_headers, json={"proposal": proposal}
    )
    assert response.status_code == 200, response.text
    with app.state.database.session_factory() as db:
        assert db.get(ReviewMaterial, removed_id) is None
        saved = texts(db, sid)
        assert first["id"] in saved
        assert len(saved) == 2
        assert any("8分成3和5" in rule for rules in saved.values() for rule in rules)


def test_legacy_no_id_with_genuinely_empty_material_still_accepts_new_ranges(
    client, app, family_headers, child
):
    sid, proposal = draft(client, app, family_headers, child, [])
    proposal["knowledge_points"] = [
        {"name": f"{number}的分解", "category": "数的分与合"} for number in (6, 7)
    ]
    response = client.post(
        f"/api/v1/submissions/{sid}/confirm", headers=family_headers, json={"proposal": proposal}
    )
    assert response.status_code == 200, response.text
    with app.state.database.session_factory() as db:
        combined = "\n".join(rule for rules in texts(db, sid).values() for rule in rules)
        assert "6的分解" in combined and "7的分解" in combined


def test_legacy_no_id_duplicate_exact_sources_remain_editable_instead_of_guessing(
    client, app, family_headers, child
):
    sid, proposal = draft(client, app, family_headers, child, ["6分成3和3"])
    with app.state.database.session_factory() as db:
        submission = db.get(LearningSubmission, sid)
        original = json.loads(submission.proposal_json)
        original["knowledge_points"][0]["name"] = "6的分解"
        submission.proposal_json = json.dumps(original, ensure_ascii=False)
        new_material(
            db,
            family_id=submission.family_id,
            child_id=submission.child_id,
            submission_id=sid,
            source_key=f"s:{sid}:k:01",
            knowledge_index=0,
            name="6的分解",
            subject_name="数学",
            evidence=["6分成3和3"],
        )
        db.commit()
    proposal["knowledge_points"][0]["name"] = "6的分解"
    proposal["knowledge_points"].append(
        {
            "name": "8的分解",
            "category": "数的分与合",
            "direct_evidence": [{"source": "parent_text", "detail": "8分成3和5"}],
        }
    )
    response = client.post(
        f"/api/v1/submissions/{sid}/confirm", headers=family_headers, json={"proposal": proposal}
    )
    assert response.status_code == 409, response.text
    assert "重复来源" in response.json()["error"]["message"]
    with app.state.database.session_factory() as db:
        assert db.get(LearningSubmission, sid).state == "pending_confirmation"
        assert len(texts(db, sid)) == 2
        assert db.scalar(select(func.count()).select_from(KnowledgeOccurrence)) == 0
