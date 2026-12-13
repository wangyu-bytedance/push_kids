from datetime import timedelta

import pytest
from push_kids.learning.intake_models import LearningIntakeRequest, LearningIntent
from push_kids.persistence.models import (
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    LearningSubmission,
    ReviewFeedback,
    ReviewItem,
    SubmissionRequest,
)
from push_kids.platform.time import utcnow
from sqlalchemy import func, select

URL = "/api/v1/submissions"


def payload(child, text="数学，学习了6的分与合", **changes):
    return {
        "child_id": child["id"],
        "occurred_at": (utcnow() - timedelta(days=2)).isoformat(),
        "input_text": text,
        "save_mode": "auto",
        "save_intent": True,
        "input_revision": 1,
        **changes,
    }


def submit(client, family_headers, body, key="canonical-01"):
    return client.post(URL, headers={**family_headers, "Idempotency-Key": key}, json=body)


def test_explicit_intent_only(client, app, family_headers, child):
    # Old servers silently discard unknown fields. The parent must not be told this was saved.
    body = payload(child)
    assert submit(client, family_headers, body).status_code == 409
    app.state.settings.automatic_intake_enabled = True
    for change in (
        {"save_intent": False},
        {"intake_mode": "mistake"},
        {"family_id": "other"},
        {"trusted_result": True},
    ):
        assert submit(client, family_headers, {**body, **change}).status_code == 422
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(LearningRecord.id))) == 0


@pytest.mark.parametrize("photo", [False, True])
def test_disabled_auto_intake_has_a_typed_zero_acceptance_response(
    client, app, family_headers, child, photo
):
    app.state.settings.automatic_intake_enabled = True
    capabilities = client.get(
        f"/api/v1/children/{child['id']}/learning-intake", headers=family_headers
    )
    assert capabilities.status_code == 200
    assert capabilities.json()["automatic_intake_enabled"] is True
    app.state.settings.automatic_intake_enabled = False
    url = URL + "/photo-drafts" if photo else URL
    body = payload(child, **({"expected_media_count": 1} if photo else {}))
    response = client.post(
        url, headers={**family_headers, "Idempotency-Key": "disabled-after-capability"}, json=body
    )
    assert response.status_code == 409
    with app.state.database.session_factory() as db:
        assert [
            db.scalar(select(func.count(column)))
            for column in (
                LearningSubmission.id,
                LearningIntent.submission_id,
                LearningIntakeRequest.id,
                SubmissionRequest.id,
            )
        ] == [0, 0, 0, 0]
    assert response.json()["error"] == {
        "code": "automatic_intake_disabled",
        "message": "当前未启用识别并保存，请使用手动确认",
    }


@pytest.mark.parametrize("photo", [False, True])
def test_accepted_auto_key_replays_before_the_disabled_gate(
    client, app, family_headers, child, photo
):
    app.state.settings.automatic_intake_enabled = True
    url = URL + "/photo-drafts" if photo else URL
    body = payload(child, **({"expected_media_count": 1} if photo else {}))
    headers = {**family_headers, "Idempotency-Key": "accepted-before-disable"}
    first = client.post(url, headers=headers, json=body)
    assert first.status_code == 202, first.text
    app.state.settings.automatic_intake_enabled = False
    replayed = client.post(url, headers=headers, json=body)
    assert replayed.status_code == 202, replayed.text
    assert replayed.json()["id"] == first.json()["id"]
    changed = client.post(url, headers=headers, json={**body, "input_text": "different"})
    assert changed.status_code == 409
    assert changed.json()["error"]["code"] == "conflict"
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(LearningSubmission.id))) == 1
        assert db.scalar(select(func.count(LearningIntent.submission_id))) == 1
        assert db.scalar(select(func.count(LearningIntakeRequest.id))) == 1


def test_receipt_replay_and_occurrence(client, app, family_headers, child):
    client.post(
        "/api/v1/subjects", headers=family_headers, json={"child_id": child["id"], "name": "数学"}
    ).raise_for_status()
    app.state.settings.automatic_intake_enabled = True
    body = payload(child)
    first = submit(client, family_headers, body)
    assert first.status_code == 202, first.text
    sid = first.json()["id"]
    assert first.json()["save_state"] == "processing"
    assert submit(client, family_headers, {**body, "input_text": "changed"}).status_code == 409
    assert app.state.worker.process_one()
    view = client.get(f"{URL}/{sid}", headers=family_headers).json()
    assert view["save_state"] == "saved", view
    assert view["saved_count"] == 1
    assert view["commit_receipts"][0]["new_count"] == 1
    assert submit(client, family_headers, body, "canonical-02").json()["id"] == sid
    assert submit(client, family_headers, body).json()["commit_receipts"] == view["commit_receipts"]
    later = submit(
        client, family_headers, {**body, "occurred_at": utcnow().isoformat()}, "canonical-03"
    )
    assert later.json()["id"] != sid
    assert app.state.worker.process_one()
    view = client.get(f"{URL}/{later.json()['id']}", headers=family_headers).json()
    assert view["commit_receipts"][0]["reused_count"] == 1, view
    with app.state.database.session_factory() as db:
        assert [
            db.scalar(select(func.count(m.id)))
            for m in (
                KnowledgeItem,
                ReviewItem,
                LearningRecord,
                KnowledgeOccurrence,
                ReviewFeedback,
            )
        ] == [1, 1, 2, 2, 0]
