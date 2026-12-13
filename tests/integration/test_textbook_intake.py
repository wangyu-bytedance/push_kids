"""Freeze the active child's version before model work and retain its provenance."""

import json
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


def test_new_batches_use_occurrence_term_evidence_and_old_override_stays_explicit(
    client, app, family_headers, child, monkeypatch
):
    from datetime import date, datetime

    from push_kids.children.curriculum_preferences import CurriculumPreferences
    from push_kids.learning.schemas import IntakeOptions
    from push_kids.persistence.models import Child
    from push_kids.platform.time import local_date

    from tests.integration.test_curriculum_options import choose, install_catalogue, urls

    body = setup(client, app, family_headers, child)
    calls = install_catalogue(app, monkeypatch)
    options_url, preference_url = urls(child)
    selection = choose(client, family_headers, options_url, body["subject_id"])
    saved = client.put(
        preference_url,
        headers={**family_headers, "Idempotency-Key": "term-configuration"},
        json=selection,
    )
    assert saved.status_code == 200
    current = auto({**body, "occurred_at": utcnow().isoformat()})
    response = post(client, family_headers, current)
    assert response.status_code == 202
    sid = response.json()["id"]
    with app.state.database.session_factory() as db:
        frozen = json.loads(db.get(LearningIntent, sid).context_json)
        assert frozen["items"][0]["volume"] == "上册"
        assert frozen["academic_context"]["term"] == "上学期"
        profile = db.get(Child, child["id"])
        # An old stored manual volume cannot pin new batches across terms.
        from push_kids.children.curriculum_models import CurriculumPreference

        preference = db.scalar(
            select(CurriculumPreference).where(CurriculumPreference.child_id == child["id"])
        )
        preference.volume = "上册"
        preference.term = "旧学期"
        db.commit()
        monkeypatch.setattr(
            intake,
            "local_date",
            lambda value=None: local_date(value) if value else date(2027, 2, 1),
        )
        next_input = LearningSubmission(
            family_id="family-test-a",
            child_id=child["id"],
            occurred_at=datetime.fromisoformat("2027-02-01T00:00:00+08:00"),
        )
        next_snapshot = intake._freeze_curriculum(db, profile, next_input, IntakeOptions())
        assert next_snapshot["items"][0]["volume"] == "下册"
        assert next_snapshot["items"][0]["term"] == "下学期"
        assert json.loads(db.get(LearningIntent, sid).context_json) == frozen
        override = IntakeOptions(
            curriculum_context={"subject_id": body["subject_id"], "volume": "上册"}
        )
        explicit = intake._freeze_curriculum(db, profile, next_input, override)
        assert explicit["override"]["volume"] == "上册"
        assert explicit["items"][0]["volume"] == "下册"
        app.state.curriculum_catalog._cache.clear()
        unknown = intake._freeze_curriculum(db, profile, next_input, IntakeOptions())
        assert unknown["items"][0]["volume"] is None
        stored = CurriculumPreferences.snapshot(db, "family-test-a", child["id"])
        assert stored.items[0].volume == "上册" and stored.revision == 1
    assert len(calls) == 1
    # Original replay never reinterprets an already-frozen batch.
    assert post(client, family_headers, current).json()["id"] == sid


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
