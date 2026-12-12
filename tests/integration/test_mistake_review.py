"""MR01–05: confirmed attempt provenance, derived state and receipt recovery."""

from datetime import timedelta

import pytest
from push_kids.mistakes.models import MistakeSaveReceipt
from push_kids.persistence.models import LearningRecord, ReviewItem
from push_kids.platform.time import local_date
from sqlalchemy import func, select

from tests.integration.test_mistake_assisted import assisted, decide
from tests.integration.test_mistake_notebook import (
    body_for,
    command,
    create,
    photo,
    run_sheet,
    sheet,
)


def learn(client, h, q, key="review-confirm-01", **changes):
    return client.post(
        f"/api/v1/mistakes/{q['id']}/learning-command",
        headers=command(h, key),
        json={
            "attempt_id": q["attempt_id"],
            "expected_revision": q["revision"],
            "concept_ids": list(dict.fromkeys(x["concept_id"] for x in q["links"])),
            "occurred_at": "2026-01-03T10:00:00+08:00",
            "confirmed": True,
            **changes,
        },
    )


def test_review_is_per_confirmed_question_and_tracks_future_schedule(
    app, client, family_headers, child
):
    h, cid = family_headers, child["id"]
    first = create(client, h, cid, question="8的分与合：8可以分成3和几？")
    other = create(client, h, cid, "same-knowledge", question="8的分与合：8可以分成2和几？")
    assert first["review_state"] == other["review_state"] == "recorded"
    path = f"/api/v1/children/{cid}/mistakes"
    cursor = client.get(path, headers=h, params={"limit": 1}).json()["next_cursor"]
    response = learn(client, h, first)
    assert response.status_code == 200, response.text
    record = response.json()["learning_record_id"]
    assert learn(client, h, first, "detail-same-event").json()["learning_record_id"] == record
    assert client.get(path, headers=h, params={"cursor": cursor}).status_code == 409
    with app.state.database.session_factory.begin() as db:
        review = db.scalars(select(ReviewItem)).one()
        review.due_date = local_date() + timedelta(days=7)
        review.last_reviewed_on = local_date()
        review.review_count = 1
        review.state_version += 1
        before = (review.due_date, review.review_count, review.step)
    for state, ident in [("pending_review", first["id"]), ("recorded", other["id"])]:
        result = client.get(path, headers=h, params={"review_state": state}).json()
        assert result["total"] == 1 and result["items"][0]["id"] == ident
        assert result["items"][0]["review_state"] == state
        assert client.get(f"/api/v1/mistakes/{ident}", headers=h).json()["review_state"] == state
    assert learn(client, h, first, "another-retry").status_code == 200
    with app.state.database.session_factory.begin() as db:
        review = db.scalars(select(ReviewItem)).one()
        assert (review.due_date, review.review_count, review.step) == before
        assert db.scalar(select(func.count()).select_from(LearningRecord)) == 1
        review.active = False
    assert (
        client.get(f"/api/v1/mistakes/{first['id']}", headers=h).json()["review_state"]
        == "recorded"
    )
    with app.state.database.session_factory.begin() as db:
        db.scalars(select(ReviewItem)).one().active = True
    assert (
        client.get(f"/api/v1/mistakes/{first['id']}", headers=h).json()["review_state"]
        == "pending_review"
    )


def test_manual_receipt_replays_exact_old_attempt_including_old_receipt(
    app, client, family_headers, child
):
    h, cid = family_headers, child["id"]
    old = create(client, h, cid, question="8的分与合：8可以分成3和几？")
    url = f"/api/v1/mistakes/{old['id']}/attempts"
    body = body_for(
        client, h, cid, question=old["question"], answer="又错一次", record_another_event=True
    )
    newer = client.post(url, headers=command(h, "newer-attempt"), json=body).json()
    assert newer["attempt_id"] != old["attempt_id"]
    # The historical response contained only question ID. Recover using the receipt's
    # immutable input provenance, even when the question now has another latest attempt.
    with app.state.database.session_factory.begin() as db:
        for receipt in db.scalars(
            select(MistakeSaveReceipt).where(
                MistakeSaveReceipt.save_mode.in_(["manual", "manual-material"])
            )
        ):
            receipt.result_json = '{"id":"' + old["id"] + '"}'
    replayed = create(client, h, cid, question=old["question"])
    assert replayed["attempt_id"] == old["attempt_id"]
    assert replayed["answer"] == old["answer"]
    replayed["revision"] = newer["revision"]
    assert learn(client, h, replayed).status_code == 200
    assert (
        client.get(f"/api/v1/mistakes/{old['id']}", headers=h).json()["review_state"]
        == "pending_review"
    )


def test_input_receipt_recovers_exact_attempt_and_current_confirmation_scope(
    app, client, family_headers, child
):
    h, cid = family_headers, child["id"]
    source = photo(client, h, cid)
    result = run_sheet(app, client, h, source, sheet({}))
    saved = result["saved_items"]
    assert len(saved) == 1 and saved[0]["review_state"] == "recorded"
    q = saved[0]
    assert q["attempt_id"] and q["links"]
    body = body_for(
        client, h, cid, question=q["question"], answer="再作答", record_another_event=True
    )
    newer = client.post(
        f"/api/v1/mistakes/{q['id']}/attempts", headers=command(h, "input-new-attempt"), json=body
    ).json()
    refreshed = client.get(source, headers=h).json()["saved_items"][0]
    assert refreshed["attempt_id"] == q["attempt_id"] != newer["attempt_id"]
    assert refreshed["revision"] == newer["revision"]
    response = learn(client, h, refreshed)
    assert response.status_code == 200, response.text
    assert (
        client.get(source, headers=h).json()["saved_items"][0]["review_state"] == "pending_review"
    )


def test_corrected_attempt_loses_only_its_review_link_and_replay_is_rejected(
    app, client, family_headers, child
):
    h, cid = family_headers, child["id"]
    app.state.settings.mistake_assisted_enabled = True
    url = photo(client, h, cid)
    proposal = assisted("wrong", "uncertain", "incomplete")
    proposal.items = [
        i.model_copy(update={"stem": "8的分与合：8可以分成3和几？"}) for i in proposal.items
    ]
    receipt = run_sheet(app, client, h, url, proposal, mode="assisted")
    q = receipt["saved_items"][0]
    assert q["can_confirm_learning"] and q["review_state"] == "recorded"
    confirmed = learn(client, h, q)
    assert confirmed.status_code == 200, confirmed.text
    second = decide(client, h, url, receipt, 1, "wrong", "select-uncertain").json()
    added = next(x for x in second["saved_items"] if x["id"] != q["id"])
    assert added["attempt_id"] and added["review_state"] == "recorded"
    assert second["entries"][1]["attempt_id"] == added["attempt_id"]
    assert second["entries"][1]["revision"] == added["revision"]
    newer = client.post(
        f"/api/v1/mistakes/{q['id']}/attempts",
        headers=command(h, "unconfirmed-new-attempt"),
        json=body_for(
            client, h, cid, question=receipt["entries"][0]["stem"], record_another_event=True
        ),
    )
    assert newer.status_code == 201, newer.text
    correction = decide(client, h, url, second, 0, "correct", "remove-confirmed-attempt")
    assert correction.status_code == 200, correction.text
    assert client.get(f"/api/v1/mistakes/{q['id']}", headers=h).json()["review_state"] == "recorded"
    assert learn(client, h, q).status_code == 404
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(LearningRecord)) == 1
        assert db.scalar(select(func.count()).select_from(ReviewItem)) == 1


def test_confirmation_guards_and_legacy_filter_are_independent(app, client, family_headers, child):
    from push_kids.persistence.models import Child

    h, cid = family_headers, child["id"]
    q = create(client, h, cid, question="8的分与合：8可以分成3和几？")
    path = f"/api/v1/mistakes/{q['id']}"
    assert learn(client, h, q, "unconfirmed-command", confirmed=False).status_code == 400
    assert (
        learn(client, h, q, "future-command-1", occurred_at="2099-01-01T10:00:00+08:00").status_code
        == 422
    )
    assert learn(client, h, q, "wrong-concept-1", concept_ids=["other"]).status_code == 409
    assert learn(client, {"X-Family-ID": "other-family"}, q).status_code == 404
    another = client.post("/api/v1/children", headers=h, json={"name": "乙"}).json()
    foreign = create(client, h, another["id"], "other-child-attempt", question=q["question"])
    assert (
        learn(client, h, q, "wrong-child-source", attempt_id=foreign["attempt_id"]).status_code
        == 404
    )
    edited = client.patch(
        path,
        headers=command(h, "legacy-organize"),
        json={"expected_revision": q["revision"], "state": "organized"},
    ).json()
    assert edited["state"] == "organized" and edited["review_state"] == "recorded"
    assert learn(client, h, q, "stale-revision-1").status_code == 409
    listing = f"/api/v1/children/{cid}/mistakes"
    for params in ({"review_state": "organized"}, {"limit": 51}):
        assert client.get(listing, headers=h, params=params).status_code == 422
    empty = client.get(listing, headers=h, params={"review_state": "pending_review"}).json()
    assert empty["total"] == 0 and empty["items"] == [] and empty["next_cursor"] is None
    assert learn(client, h, edited).status_code == 200
    legacy = client.get(listing, headers=h, params={"state": "organized"}).json()
    assert legacy["total"] == 1 and legacy["items"][0]["review_state"] == "pending_review"
    assert learn(client, h, edited, concept_ids=["changed-same-key"]).status_code == 409
    with app.state.database.session_factory.begin() as db:
        db.get(Child, cid).active = False
    assert learn(client, h, edited).status_code == 409
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(LearningRecord)) == 1


def test_interrupted_confirmation_rolls_back_before_retry(
    app, client, family_headers, child, monkeypatch
):
    from push_kids.mistakes import learning_link
    from push_kids.mistakes.models import MistakeLearningLink

    q = create(client, family_headers, child["id"], question="8的分与合：8可以分成3和几？")
    original = learning_link.confirm_learning

    def interrupt(*args, **kwargs):
        original(*args, **kwargs)
        raise RuntimeError("synthetic transaction interruption")

    monkeypatch.setattr(learning_link, "confirm_learning", interrupt)
    with pytest.raises(RuntimeError, match="synthetic transaction interruption"):
        learn(client, family_headers, q)
    with app.state.database.session_factory() as db:
        for model in (LearningRecord, ReviewItem, MistakeLearningLink):
            assert db.scalar(select(func.count()).select_from(model)) == 0
    monkeypatch.setattr(learning_link, "confirm_learning", original)
    assert learn(client, family_headers, q).status_code == 200


def test_feedback_cursor_versions_and_filter_scope(client, family_headers, child, app):
    h, cid = family_headers, child["id"]
    first = create(client, h, cid, "cursor-first-question", question="8的分与合：8可以分成3和几？")
    create(client, h, cid, "cursor-second-question", question="8的分与合：8可以分成2和几？")
    assert learn(client, h, first).status_code == 200
    path = f"/api/v1/children/{cid}/mistakes"
    page = client.get(path, headers=h, params={"limit": 1}).json()
    cursor = page["next_cursor"]
    assert cursor
    assert (
        client.get(
            path, headers=h, params={"cursor": cursor, "review_state": "recorded"}
        ).status_code
        == 409
    )
    assert client.get(path, headers=h, params={"cursor": "invalid"}).status_code == 409
    with app.state.database.session_factory() as db:
        review_id = db.scalars(select(ReviewItem.id)).one()
    feedback = client.post(
        f"/api/v1/reviews/{review_id}/feedback",
        headers=command(h, "ordinary-feedback"),
        json={"action": "complete"},
    )
    assert feedback.status_code == 200, feedback.text
    assert client.get(path, headers=h, params={"cursor": cursor}).status_code == 409
    assert (
        client.get(f"/api/v1/mistakes/{first['id']}", headers=h).json()["review_state"]
        == "pending_review"
    )


def test_viewer_cannot_confirm_from_receipt_or_detail(app, client):
    from tests.integration.test_notification_channel import _actor, _create_family, _join

    cid = _create_family(client)["children"][0]["id"]
    h = _actor("parent-a")
    req = _join(client, "review-viewer", "爷爷")
    assert (
        client.post(
            f"/api/v1/family-requests/{req}/approve",
            headers=command(h, "review-viewer-role"),
            json={"role": "viewer"},
        ).status_code
        == 200
    )
    url = photo(client, h, cid)
    result = run_sheet(app, client, h, url, sheet({}))
    viewer = _actor("review-viewer")
    saved = client.get(url, headers=viewer).json()["saved_items"][0]
    assert saved["review_state"] == "recorded" and not saved["can_confirm_learning"]
    assert learn(client, viewer, saved).status_code == 403
    assert learn(client, h, result["saved_items"][0]).status_code == 200
    assert learn(client, viewer, saved).status_code == 403


def test_large_confirmation_scopes_keep_input_receipt_bounded(app, client, family_headers, child):
    import json

    from push_kids.mistakes.models import MistakeKnowledgeLink

    h, cid = family_headers, child["id"]
    url = photo(client, h, cid)
    result = run_sheet(app, client, h, url, sheet(*[{} for _ in range(20)]))
    with app.state.database.session_factory.begin() as db:
        for qid in result["saved_ids"]:
            links = list(
                db.scalars(
                    select(MistakeKnowledgeLink)
                    .where(MistakeKnowledgeLink.question_id == qid)
                    .limit(20)
                )
            )
            base = links[0]
            for i in range(20 - len(links)):
                db.add(
                    MistakeKnowledgeLink(
                        family_id=base.family_id,
                        child_id=base.child_id,
                        question_id=qid,
                        concept_id=base.concept_id,
                        point_id=f"large-point-{i}",
                        name="知" * 120,
                        point_name="点" * 120,
                        target_json=base.target_json,
                    )
                )
    response = client.get(url, headers=h)
    payload = response.json()
    assert response.status_code == 200, response.text
    assert len(json.dumps(payload, ensure_ascii=False).encode()) <= 65536
    deferred = [x for x in payload["saved_items"] if x.get("scope_deferred")]
    assert deferred and all(x["attempt_id"] and x["links"] == [] for x in deferred)
    item = deferred[0]
    detail = client.get(
        f"/api/v1/mistakes/{item['id']}", headers=h, params={"attempt": item["attempt_id"]}
    ).json()
    assert detail["attempt_id"] == item["attempt_id"] and len(detail["links"]) == 20


def test_multiple_confirmed_knowledge_items_and_normal_schedule_qualification(
    app, client, family_headers, child
):
    from push_kids.persistence.models import (
        KnowledgeItem,
        KnowledgeOccurrence,
        ReviewScheduleOverride,
        Subject,
    )

    h, cid = family_headers, child["id"]
    first = create(client, h, cid, "scope-eight", question="8的分与合：8可以分成3和几？")
    first_receipt = learn(client, h, first)
    assert first_receipt.status_code == 200
    first_record = first_receipt.json()["learning_record_id"]
    path = f"/api/v1/mistakes/{first['id']}"
    with app.state.database.session_factory.begin() as db:
        original = db.scalars(
            select(KnowledgeOccurrence).where(
                KnowledgeOccurrence.learning_record_id == first_record
            )
        ).one()
        # Model a confirmed record with two actual knowledge items, independent
        # of the notebook classifier's current catalogue coverage.
        other = KnowledgeItem(
            family_id=original.family_id,
            child_id=cid,
            subject_id=first["subject_id"],
            name="第二个已确认知识",
            normalized_name="second-confirmed",
        )
        db.add(other)
        db.flush()
        db.add(
            ReviewItem(
                family_id=original.family_id,
                child_id=cid,
                knowledge_item_id=other.id,
                due_date=local_date() + timedelta(days=7),
            )
        )
        db.add(
            KnowledgeOccurrence(
                family_id=original.family_id,
                learning_record_id=first_record,
                knowledge_item_id=other.id,
                occurred_at=original.occurred_at,
            )
        )
        review = db.scalars(
            select(ReviewItem).where(ReviewItem.knowledge_item_id == original.knowledge_item_id)
        ).one()
        review.active = False
        original_knowledge = original.knowledge_item_id
    assert client.get(path, headers=h).json()["review_state"] == "pending_review"
    with app.state.database.session_factory.begin() as db:
        for review in db.scalars(select(ReviewItem)):
            review.active = False
    assert client.get(path, headers=h).json()["review_state"] == "recorded"
    with app.state.database.session_factory.begin() as db:
        db.get(KnowledgeItem, original_knowledge).review_status = "superseded"
        review = db.scalars(
            select(ReviewItem).where(ReviewItem.knowledge_item_id == original_knowledge)
        ).one()
        review.active = True
        review_id = review.id
    assert client.get(path, headers=h).json()["review_state"] == "recorded"
    with app.state.database.session_factory.begin() as db:
        db.add(
            ReviewScheduleOverride(
                review_item_id=review_id,
                family_id=h["X-Family-ID"],
                child_id=cid,
                scheduled_on=local_date() + timedelta(days=7),
                requested_on=local_date(),
            )
        )
    assert client.get(path, headers=h).json()["review_state"] == "pending_review"
    with app.state.database.session_factory.begin() as db:
        db.get(Subject, first["subject_id"]).active = False
    assert client.get(path, headers=h).json()["review_state"] == "recorded"
