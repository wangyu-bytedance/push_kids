"""Approved assisted intake: durable item decisions, isolation and recovery."""

from push_kids.agent_processing.mistake_extraction import AssistedItem, AssistedSheet
from push_kids.persistence.models import LearningRecord, ReviewItem
from sqlalchemy import func, select
from test_mistake_notebook import command, photo, run_sheet


def assisted(*verdicts, more=False):
    return AssistedSheet(
        items=[
            AssistedItem(
                number=str(n),
                pages=[1],
                stem="3 × 4 = ?",
                diagram=None,
                answer="11",
                reference_answer=None,
                mark="×" if verdict == "marked_wrong" else None,
                complete=verdict != "incomplete",
                verdict=verdict,
                expected="12" if verdict in ("wrong", "correct") else None,
                explanation="3乘4等于12" if verdict in ("wrong", "correct") else None,
            )
            for n, verdict in enumerate(verdicts, 1)
        ],
        more=more,
    )


def begin(app, client, h, cid, *verdicts):
    app.state.settings.mistake_assisted_enabled = True
    url = photo(client, h, cid)
    result = run_sheet(app, client, h, url, assisted(*verdicts), mode="assisted")
    return url, result


def decide(client, h, url, result, item, value, key):
    return client.post(
        url + "/decisions",
        headers=command(h, key),
        json={
            "expected_revision": result["revision"],
            "item_id": result["entries"][item]["item_id"],
            "decision": value,
        },
    )


def test_assisted_mixed_receipt_parent_decision_and_correction(app, client, family_headers, child):
    h = family_headers
    url, result = begin(app, client, h, child["id"], "wrong", "correct", "uncertain", "incomplete")
    assert result["saved_count"] == 1 and result["pending_count"] == 1
    assert result["incomplete_count"] == 1 and result["excluded_count"] == 1
    qid = result["saved_ids"][0]
    detail = client.get("/api/v1/mistakes/" + qid, headers=h).json()
    assert detail["basis"] == "ai_checked" and detail["mark"] is None
    assert detail["expected"] == "12" and detail["reference_answer"] is None
    assert detail["input_id"] == url.rsplit("/", 1)[1] and detail["can_decide"]
    assert decide(client, h, url, result, 3, "wrong", "incomplete-wrong").status_code == 422
    r = decide(client, h, url, result, 2, "wrong", "parent-wrong")
    assert r.status_code == 200, r.text
    assert r.json()["saved_count"] == 2
    assert decide(client, h, url, result, 2, "wrong", "parent-wrong").json() == r.json()
    assert decide(client, h, url, result, 1, "wrong", "stale-parent").status_code == 409
    correction = decide(client, h, url, r.json(), 0, "correct", "parent-correct")
    assert correction.status_code == 200, correction.text
    assert client.get("/api/v1/mistakes/" + qid, headers=h).status_code == 404
    assert correction.json()["saved_count"] == 1
    with app.state.database.session_factory() as db:
        for model in (LearningRecord, ReviewItem):
            assert db.scalar(select(func.count()).select_from(model)) == 0


def test_assisted_all_correct_feature_gate_and_tenant(app, client, family_headers, child):
    h = family_headers
    path = f"/api/v1/children/{child['id']}/mistake-capabilities"
    assert client.get(path, headers=h).json() == {"assisted_supported": False}
    url = photo(client, h, child["id"])
    r = client.post(
        url + "/recognize", headers=command(h), json={"mode": "assisted", "input_revision": 1}
    )
    assert r.status_code == 409
    app.state.settings.mistake_assisted_enabled = True
    assert client.get(path, headers=h).json() == {"assisted_supported": True}
    result = run_sheet(app, client, h, url, assisted("correct", "marked_correct"), mode="assisted")
    assert (
        result["phase"] == "saved" and result["saved_count"] == 0 and result["excluded_count"] == 2
    )
    assert client.get(url, headers={"X-Family-ID": "other"}).status_code == 404
    assert client.get(path, headers={"X-Family-ID": "other"}).status_code == 404


def test_retry_keeps_parent_decisions_and_replay_cannot_resurrect(
    app, client, family_headers, child
):
    h = family_headers
    url, first = begin(app, client, h, child["id"], "wrong", "uncertain", "incomplete")
    corrected = decide(client, h, url, first, 0, "correct", "exclude-first").json()
    second = run_sheet(
        app,
        client,
        h,
        url,
        assisted("wrong", "wrong", "incomplete"),
        "retry-pending",
        mode="assisted",
        input_revision=corrected["revision"],
    )
    assert [e["state"] for e in second["entries"]] == ["excluded", "saved", "incomplete"]
    qid = second["saved_ids"][0]
    assert (
        client.delete("/api/v1/mistakes/" + qid + "?confirmed=true", headers=h).status_code == 204
    )
    after_delete = client.get(url, headers=h).json()
    assert not after_delete["saved_ids"]
    assert all(e["stem"] is None for e in after_delete["entries"] if e["number"] == "2")
    replay = client.post(
        url + "/recognize",
        headers=command(h, "retry-pending"),
        json={"mode": "assisted", "input_revision": corrected["revision"]},
    )
    assert replay.status_code == 200 and not replay.json()["saved_ids"]
    assert not app.state.worker.process_one()
    assert client.get("/api/v1/mistakes/" + qid, headers=h).status_code == 404
    assert decide(client, h, url, after_delete, 1, "wrong", "revive-deleted").status_code in (
        404,
        409,
    )


def test_cancel_and_illegal_evidence_cannot_create_attempts(app, client, family_headers, child):
    h = family_headers
    app.state.settings.mistake_assisted_enabled = True
    url = photo(client, h, child["id"])
    invalid = assisted("wrong", "wrong", "marked_wrong")
    invalid.items[0].pages = [2]
    invalid.items[1].number = "1"
    invalid.items[2].mark = None
    result = run_sheet(app, client, h, url, invalid, mode="assisted")
    assert (
        not result["saved_ids"] and result["incomplete_count"] == 1 and result["pending_count"] == 1
    )
    r = client.post(url + "/cancel", headers=h)
    assert r.status_code == 200 and r.json()["phase"] == "cancelled"
    assert not r.json()["entries"]
    replay = client.post(
        url + "/recognize",
        headers=command(h, "recognize-01"),
        json={"mode": "assisted", "input_revision": 1},
    )
    assert replay.status_code == 200 and replay.json()["phase"] == "cancelled"
    assert decide(client, h, url, result, 0, "wrong", "after-cancel").status_code == 409


def test_correcting_one_occurrence_preserves_other_attempt_and_learning(
    app, client, family_headers, child
):
    from test_mistake_notebook import body_for

    h = family_headers
    url, result = begin(app, client, h, child["id"], "wrong")
    qid = result["saved_ids"][0]
    path = "/api/v1/mistakes/" + qid
    q = client.get(path, headers=h).json()
    r = client.post(
        path + "/attempts",
        headers=command(h, "other-attempt"),
        json=body_for(client, h, child["id"], question=q["question"], record_another_event=True),
    )
    assert r.status_code == 201, r.text
    other = r.json()["attempt_id"]
    r = decide(client, h, url, result, 0, "correct", "correct-history")
    assert r.status_code == 200, r.text
    detail = client.get(path, headers=h).json()
    assert (
        detail["attempt_count"] == 1
        and detail["attempt_id"] == other
        and detail["basis"] == "parent"
    )
    assert client.get(path + "/attempts", headers=h).json()["total"] == 1


def test_assisted_actor_viewer_archive_and_scope_guards(app, client):
    from push_kids.persistence.models import Child

    from tests.integration.test_notification_channel import _actor, _create_family, _join

    cid = _create_family(client)["children"][0]["id"]
    h = _actor("parent-a")
    req = _join(client, "grandparent-b", "爷爷")
    assert (
        client.post(
            f"/api/v1/family-requests/{req}/approve",
            headers=command(h, "viewer-role"),
            json={"role": "viewer"},
        ).status_code
        == 200
    )
    url, result = begin(app, client, h, cid, "uncertain")
    viewer = _actor("grandparent-b")
    read = client.get(url, headers=viewer).json()
    assert read["media_ids"] == [] and not read["entries"][0]["can_decide"]
    assert decide(client, viewer, url, result, 0, "wrong", "viewer-decision").status_code == 403
    assert not client.get(f"/api/v1/children/{cid}/mistake-capabilities", headers=viewer).json()[
        "assisted_supported"
    ]
    assert (
        decide(
            client, {"X-Family-ID": "other"}, url, result, 0, "wrong", "other-decision"
        ).status_code
        == 404
    )
    with app.state.database.session_factory.begin() as db:
        db.get(Child, cid).active = False
    assert decide(client, h, url, result, 0, "wrong", "archived-decision").status_code == 409
    assert client.get(url, headers=h).json()["saved_count"] == 0


def test_empty_failure_retry_drift_and_shutdown_correction(app, client, family_headers, child):
    from datetime import timedelta

    from push_kids.persistence.models import AgentJob
    from push_kids.platform.time import utcnow

    h = family_headers
    app.state.settings.mistake_assisted_enabled = True
    url = photo(client, h, child["id"])
    first = run_sheet(app, client, h, url, assisted(), mode="assisted")
    assert first["phase"] == "processing" and not first["saved_ids"]
    with app.state.database.session_factory.begin() as db:
        job = db.scalar(select(AgentJob).where(AgentJob.submission_id == url.rsplit("/", 1)[1]))
        job.max_attempts = 2
        job.available_at = utcnow() - timedelta(seconds=2)
    assert app.state.worker.process_one()
    first = client.get(url, headers=h).json()
    assert first["phase"] == "failed" and not first["saved_ids"]
    recovered = run_sheet(
        app,
        client,
        h,
        url,
        assisted("wrong", "uncertain"),
        "retry-empty",
        mode="assisted",
        input_revision=first["revision"],
    )
    switch = client.post(
        url + "/recognize",
        headers=command(h, "cannot-switch-mode"),
        json={"mode": "numbers", "numbers": ["2"], "input_revision": recovered["revision"]},
    )
    assert switch.status_code == 409
    drift = assisted("wrong", "wrong")
    drift.items[1].number = "9"
    retried = run_sheet(
        app,
        client,
        h,
        url,
        drift,
        "retry-drift",
        mode="assisted",
        input_revision=recovered["revision"],
    )
    assert len(retried["saved_ids"]) == 1 and retried["more"]
    assert [e["number"] for e in retried["entries"]] == ["1", "2"]
    app.state.settings.mistake_assisted_enabled = False
    assert decide(client, h, url, retried, 0, "correct", "shutdown-correct").status_code == 200


def test_result_budget_yields_partial_with_more(app, client, family_headers, child):
    import json

    from push_kids.mistakes.models import MistakeInput

    h = family_headers
    app.state.settings.mistake_assisted_enabled = True
    url = photo(client, h, child["id"])
    result = assisted(*(["wrong"] * 20))
    # Each parsed item is individually valid. Persist only a bounded prefix, with continuation.
    for item in result.items:
        item.stem = "a" * 2800
    status = run_sheet(app, client, h, url, result, mode="assisted")
    assert status["more"] and 0 < status["saved_count"] < 20
    with app.state.database.session_factory() as db:
        row = db.get(MistakeInput, url.rsplit("/", 1)[1])
        assert len(str(row.result_json).encode()) <= 65536
    assert len(json.dumps(status, ensure_ascii=False).encode()) <= 65536


def test_correction_retains_independently_confirmed_learning(app, client, family_headers, child):
    h = family_headers
    url, result = begin(app, client, h, child["id"], "wrong")
    qid = result["saved_ids"][0]
    path = "/api/v1/mistakes/" + qid
    q = client.get(path, headers=h).json()
    r = client.patch(
        path,
        headers=command(h, "classify-first"),
        json={"expected_revision": q["revision"], "question": "8的分与合：8可以分成3和几？"},
    )
    assert r.status_code == 200, r.text
    q = r.json()
    assert q["links"]
    learned = client.post(
        path + "/learning-command",
        headers=command(h, "confirm-learning"),
        json={
            "attempt_id": q["attempt_id"],
            "concept_ids": [q["links"][0]["concept_id"]],
            "expected_revision": q["revision"],
            "confirmed": True,
            "occurred_at": "2026-01-03T10:00:00+08:00",
        },
    )
    assert learned.status_code == 200, learned.text
    corrected = decide(client, h, url, result, 0, "correct", "keep-learning")
    assert corrected.status_code == 200, corrected.text
    assert client.get(path, headers=h).status_code == 404
    with app.state.database.session_factory() as db:
        for model in (LearningRecord, ReviewItem):
            assert db.scalar(select(func.count()).select_from(model)) == 1


def test_terminal_retry_restores_parent_choices_and_correction(app, client, family_headers, child):
    from push_kids.persistence.models import AgentJob

    h = family_headers
    url, first = begin(app, client, h, child["id"], "wrong", "uncertain", "uncertain")
    qpath = "/api/v1/mistakes/" + first["saved_ids"][0]
    with app.state.database.session_factory.begin() as db:
        job = db.scalar(select(AgentJob).where(AgentJob.submission_id == first["id"]))
        job.max_attempts = 1
    app.state.worker.mistake_extractor = lambda paths, scope: assisted()
    pending = client.post(
        url + "/recognize",
        headers=command(h, "retry-empty-after-partial"),
        json={"mode": "assisted", "input_revision": first["revision"]},
    ).json()
    assert pending["phase"] == "processing"
    assert not any(e["can_decide"] for e in pending["entries"])
    assert not client.get(qpath, headers=h).json()["can_decide"]
    assert decide(client, h, url, pending, 1, "wrong", "blocked-during-retry").status_code == 409
    assert app.state.worker.process_one()
    failed = client.get(url, headers=h).json()
    assert failed["phase"] == "failed"
    assert all(e["can_decide"] for e in failed["entries"])
    assert client.get(qpath, headers=h).json()["can_decide"]
    accepted = decide(client, h, url, failed, 1, "wrong", "fallback-parent")
    assert accepted.status_code == 200
    ignored = decide(client, h, url, accepted.json(), 2, "correct", "fallback-ignore")
    assert ignored.status_code == 200
    corrected = decide(client, h, url, ignored.json(), 0, "correct", "fallback-correction")
    assert corrected.status_code == 200
    assert corrected.json()["saved_count"] == 1 and corrected.json()["excluded_count"] == 2
    assert not app.state.worker.process_one()
    assert client.get(qpath, headers=h).status_code == 404


def test_delete_only_target_keeps_unrelated_pending_page(app, client, child, family_headers):
    h = family_headers
    app.state.settings.mistake_assisted_enabled = True
    url = photo(client, h, child["id"], count=2)
    sheet = assisted("wrong", "uncertain", "correct")
    for row in sheet.items[1:]:
        row.pages = [2]
    receipt = run_sheet(app, client, h, url, sheet, mode="assisted")
    qid = receipt["saved_ids"][0]
    path = "/api/v1/mistakes/" + qid
    assert client.delete(path + "?confirmed=true", headers=h).status_code == 204
    remaining = client.get(url, headers=h).json()
    assert remaining["pending_count"] == 1 and remaining["entries"][1]["can_decide"]
    assert remaining["media_ids"] == receipt["media_ids"][1:]
    assert remaining["entries"][0]["stem"] is None
    confirmed = decide(client, h, url, remaining, 1, "wrong", "remaining-item")
    assert confirmed.status_code == 200, confirmed.text
    qid = confirmed.json()["saved_ids"][0]
    detail = client.get("/api/v1/mistakes/" + qid, headers=h).json()
    assert len(detail["sources"]) == 1
    assert decide(client, h, url, confirmed.json(), 2, "wrong", "missed-item").status_code == 200


def test_assisted_late_result_after_cancel_is_discarded(app, client, family_headers, child):
    h = family_headers
    app.state.settings.mistake_assisted_enabled = True
    url = photo(client, h, child["id"])

    def delayed(paths, scope):
        assert client.post(url + "/cancel", headers=h).json()["phase"] == "cancelled"
        return assisted("wrong", "marked_wrong")

    app.state.worker.mistake_extractor = delayed
    response = client.post(
        url + "/recognize",
        headers=command(h, "late-start"),
        json={"mode": "assisted", "input_revision": 1},
    )
    assert response.status_code == 200
    assert app.state.worker.process_one()
    result = client.get(url, headers=h).json()
    assert result["phase"] == "cancelled" and not result["saved_ids"] and not result["entries"]
    assert client.get(f"/api/v1/children/{child['id']}/mistakes", headers=h).json()["total"] == 0
