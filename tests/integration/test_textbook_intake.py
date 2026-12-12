"""Freeze the active child's version before model work and retain its provenance."""

from datetime import timedelta

from push_kids.learning import intake, service
from push_kids.learning.intake_models import LearningIntent
from push_kids.persistence.models import (
    KnowledgeItem,
    LearningRecord,
    LearningSubmission,
    ReviewItem,
)
from push_kids.platform.time import utcnow
from sqlalchemy import func, select

from tests.integration.test_canonical_knowledge_intake import URL, auto, post, setup, version


def test_frozen_subject_does_not_follow_later_changes(client, app, family_headers, child):
    body = setup(client, app, family_headers, child)
    url = f"/api/v1/children/{child['id']}/curriculum-preferences"

    def save(publisher, revision):
        r = client.put(
            url,
            headers={**family_headers, "Idempotency-Key": f"edition-{revision}"},
            json={
                "subject_id": body["subject_id"],
                "expected_revision": revision,
                "publisher": publisher,
                "volume": "上册",
            },
        )
        assert r.status_code == 200, r.text

    save("人教版", 0)
    sid = post(client, family_headers, auto({**body, "occurred_at": utcnow().isoformat()})).json()[
        "id"
    ]
    save("北师大版", 1)
    old = auto({**body, "occurred_at": (utcnow() - timedelta(days=380)).isoformat()})
    historical = post(client, family_headers, old, key="older-material").json()["id"]
    with app.state.database.session_factory() as db:
        sub = db.get(LearningSubmission, sid)
        snapshot, authorized = intake.analysis_context(db, sub)
        assert authorized and not snapshot["historical"]
        assert snapshot["items"][0]["publisher"] == "人教版"
        assert snapshot["items"][0]["subject_name"] == "数学"
        assert "grade" in snapshot
        old_snapshot, _ = intake.analysis_context(db, db.get(LearningSubmission, historical))
        assert old_snapshot["historical"] and old_snapshot["grade"] is None
        assert old_snapshot["items"] == []
        db.get(LearningIntent, sid).phase = "cancelled"
        db.flush()
        assert intake.analysis_context(db, sub) == ({}, False)


def test_foreign_override_is_not_part_of_snapshot(client, app, family_headers, child):
    body = auto(setup(client, app, family_headers, child))
    body["curriculum_context"] = {"subject_id": "other-subject", "publisher": "人教版"}
    assert post(client, family_headers, body).status_code in (404, 409)


def test_confirm_suggested_target_once_then_reuse(client, app, family_headers, child, monkeypatch):
    body = auto(setup(client, app, family_headers, child))
    body["input_text"] = "数学，测量树的高度"
    original = service.make_plan

    def suggest(db, sub, intent, proposal):
        # The chapter adapter has an independent protocol suite. Feed its private output
        # at the worker-to-learning boundary, without trusting the public proposal JSON.
        proposal._ai_supplement_enabled = True
        proposal._textbook_hints = {
            next(
                i for i, p in enumerate(proposal.knowledge_points) if p.name == "测量树的高度"
            ): dict(
                source="ai",
                reason="textbook_unavailable",
                reference="",
                goal="测量高度",
                boundary="用影长比例推算物体高度",
                focus="测量树的高度",
            )
        }
        return original(db, sub, intent, proposal)

    monkeypatch.setattr(service, "make_plan", suggest)

    def submit(key):
        data = post(client, family_headers, body, key=key)
        assert data.status_code == 202, data.text
        assert app.state.worker.process_one()
        return client.get(URL + "/" + data.json()["id"], headers=family_headers).json()

    first = submit("first-batch")
    assert first["saved_count"] == 0
    slot = first["resolutions"][0]
    hint = slot["textbook"]
    assert hint["reason"] == "textbook_unavailable" and not hint["reference"]
    assert hint["source"] == "ai"
    command = {
        **version(first),
        "slot_id": slot["slot_id"],
        "textbook_confirmation": {
            **hint["suggestion"],
            "name": "用影长测量树高",
            "confirmed": True,
        },
    }
    url = "/" + first["id"] + "/knowledge-resolutions"
    bad = {
        **command,
        "textbook_confirmation": {**command["textbook_confirmation"], "confirmed": False},
    }
    assert post(client, family_headers, bad, url, "not-consented").status_code == 422
    bad["textbook_confirmation"]["confirmed"] = 1
    assert post(client, family_headers, bad, url, "numeric-consent").status_code == 422
    assert post(client, {"X-Family-ID": "foreign"}, command, url, "foreign-id").status_code == 404
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(LearningRecord.id))) == 0
    for _ in range(2):
        result = post(client, family_headers, command, url, "parent-intent")
        assert result.status_code == 200, result.text
        assert result.json()["saved_count"] == 1
    body["occurred_at"] = (utcnow() - timedelta(days=1)).isoformat()
    second = submit("second-batch")
    assert second["saved_count"] == 1 and not second["resolutions"], second
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(KnowledgeItem.id))) == 1
        assert db.scalar(select(func.count(LearningRecord.id))) == 2
        assert db.scalar(select(func.count(ReviewItem.id))) == 1
