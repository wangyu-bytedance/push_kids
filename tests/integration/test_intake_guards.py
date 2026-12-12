"""Behavior at media, replay, permission and resolution boundaries."""

import json
from datetime import timedelta

import pytest
from push_kids.learning.intake_models import LearningCommitReceipt, LearningIntent
from push_kids.persistence.models import (
    AgentJob,
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    ReviewFeedback,
    ReviewItem,
)
from push_kids.platform.time import utcnow
from sqlalchemy import func, select

from tests.integration.test_canonical_knowledge_intake import URL, auto, post, setup, version


def test_private_word_meanings_share_title_but_not_identity(client, app, family_headers, child):
    body = setup(client, app, family_headers, child, "英语")
    stored = {}
    for i, sense in enumerate(("金融机构", "河岸")):
        evidence = "bank " + sense
        view = post(
            client,
            family_headers,
            {**body, "input_text": evidence},
            "/manual-learning",
            f"word-intake-{i}",
        ).json()
        slot = view["resolutions"][0]
        supplement = {
            "kind": "word",
            "name": "bank",
            "structured_identity": {"lemma": "bank", "sense": sense},
            "evidence": evidence,
            "independent_from": "仅指" + sense,
            "confirmed": True,
        }
        saved = post(
            client,
            family_headers,
            {**version(view), "slot_id": slot["slot_id"], "supplement": supplement},
            "/" + view["id"] + "/knowledge-resolutions",
            f"word-defined-{i}",
        )
        assert saved.status_code == 200, saved.text
        stored[sense] = saved.json()["commit_receipts"][0]["knowledge_item_ids"][0]
    assert len(set(stored.values())) == 2
    view = post(
        client, family_headers, {**body, "input_text": "bank"}, "/manual-learning", "word-ambiguous"
    ).json()
    assert view["saved_count"] == 0
    slot = view["resolutions"][0]
    candidates = {i["description"]: i["id"] for i in slot["candidates"]}
    assert candidates.keys() == stored.keys()
    selected = post(
        client,
        family_headers,
        {**version(view), "slot_id": slot["slot_id"], "candidate_id": candidates["河岸"]},
        "/" + view["id"] + "/knowledge-resolutions",
        "word-river-selected",
    ).json()
    assert selected["commit_receipts"][0]["knowledge_item_ids"] == [stored["河岸"]]
    with app.state.database.session_factory() as db:
        assert [
            db.scalar(select(func.count(m.id)))
            for m in (KnowledgeItem, ReviewItem, KnowledgeOccurrence)
        ] == [2, 2, 3]


def test_same_object_evidence_does_not_cross_actions(client, app, family_headers, child):
    from push_kids.knowledge.identity_models import ExamPointDefinition, KnowledgeObservedEvidence

    body = setup(client, app, family_headers, child, "语文")
    saved = post(
        client,
        family_headers,
        {**body, "input_text": "清认读，晴书写，清听写", "kind": "hanzi"},
        "/manual-learning",
    ).json()
    assert saved["saved_count"] == 2
    with app.state.database.session_factory() as db:
        pairs = db.execute(
            select(ExamPointDefinition.name, KnowledgeObservedEvidence.detail).join(
                KnowledgeObservedEvidence,
                KnowledgeObservedEvidence.point_id == ExamPointDefinition.id,
            )
        ).all()
        assert sorted(pairs) == sorted([("认读", "清认读"), ("书写", "晴书写"), ("听写", "清听写")])


@pytest.mark.parametrize(
    ("text", "wanted"),
    [
        ("清和晴认读", {"清", "晴"}),
        ("清与晴认读", {"清", "晴"}),
        ("清、晴认读", {"清", "晴"}),
        ("认读清以及晴", {"清", "晴"}),
        ("和", {"和"}),
        ("与", {"与"}),
        ("和、与、及认读", {"和", "与", "及"}),
        ("清、和、晴认读", {"清", "和", "晴"}),
        ("清与晴认读，和书写", {"清", "晴", "和"}),
        ("清和晴认读，和书写", {"清", "晴", "和"}),
        ("清认读和书写", {"清"}),
        ("认读清和晴，书写晴", {"清", "晴"}),
    ],
)
def test_hanzi_conjunctions_are_not_learned_objects(
    client, app, child, family_headers, text, wanted
):
    body = setup(client, app, family_headers, child, "语文")
    saved = post(
        client, family_headers, {**body, "input_text": text, "kind": "hanzi"}, "/manual-learning"
    ).json()
    assert saved["saved_count"] == len(wanted), saved
    actual = {i["name"]: i["points"] for i in saved["commit_receipts"][0]["items"]}
    assert actual.keys() == wanted
    if "和书写" in text and "和" in wanted:
        assert actual["和"] == ["书写"]
    if text == "清认读和书写":
        assert actual["清"] == ["认读", "书写"]
    if text == "认读清和晴，书写晴":
        assert actual == {"清": ["认读"], "晴": ["认读", "书写"]}
    with app.state.database.session_factory() as db:
        assert set(db.scalars(select(KnowledgeItem.name))) == wanted
        assert db.scalar(select(func.count(ReviewItem.id))) == len(wanted)


@pytest.mark.parametrize(
    ("text", "wanted"),
    [
        ("学习汉字清、晴认读", {"清", "晴"}),
        ("学习了生字清和晴", {"清", "晴"}),
        ("练习汉字：清与晴书写", {"清", "晴"}),
        ("认读生字清、晴", {"清", "晴"}),
        ("今天学习了汉字清和晴", {"清", "晴"}),
        ("学习汉字汉、字、生", {"汉", "字", "生"}),
        ("汉", {"汉"}),
        ("字", {"字"}),
        ("生", {"生"}),
        ("清认读晴书写", set()),
        ("课堂里学习了生字清和晴", set()),
        ("学习汉字清、晴还有其他字", set()),
        ("学习汉字清、晴，课堂里学习了生字树和花", set()),
        ("认读和书写", set()),
    ],
)
def test_hanzi_complete_list_or_pending(client, app, child, family_headers, text, wanted):
    body = setup(client, app, family_headers, child, "语文")
    view = post(
        client, family_headers, {**body, "input_text": text, "kind": "hanzi"}, "/manual-learning"
    ).json()
    assert view["saved_count"] == len(wanted), view
    if not wanted:
        assert view["save_state"] == "needs_input" and not view["commit_receipts"]
    with app.state.database.session_factory() as db:
        assert set(db.scalars(select(KnowledgeItem.name))) == wanted
        assert db.scalar(select(func.count(ReviewItem.id))) == len(wanted)


def test_hanzi_lists_and_actions_do_not_count_as_extra_knowledge(
    client, app, child, family_headers
):
    body = setup(client, app, family_headers, child, "语文")
    for i, text in enumerate(("学习汉字清、晴认读", "练习生字清与晴书写")):
        result = post(
            client,
            family_headers,
            {**body, "input_text": text, "kind": "hanzi"},
            "/manual-learning",
            f"report-objects-{i}",
        ).json()
        assert result["saved_count"] == 2 and result["new_count"] == 2 * (1 - i)
    report = client.get(
        f"/api/v1/children/{child['id']}/report?days=7", headers=family_headers
    ).json()
    assert report["overview"]["new_knowledge_items"] == 2
    assert report["overview"]["learning_records"] == 2
    assert sum(b["new_knowledge_items"] for b in report["overview_trends"]["buckets"]) == 2
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(ReviewItem.id))) == 2
        assert db.scalar(select(func.count(ReviewFeedback.id))) == 0


def test_hanzi_actions_are_bound_to_their_own_fragments(client, app, family_headers, child):
    body = setup(client, app, family_headers, child, "语文")
    view = post(
        client,
        family_headers,
        {**body, "input_text": "清认读，晴书写", "kind": "hanzi"},
        "/manual-learning",
    ).json()
    items = view["commit_receipts"][0]["items"]
    assert {item["name"]: item["points"] for item in items} == {"清": ["认读"], "晴": ["书写"]}
    pending = post(
        client,
        family_headers,
        {**body, "input_text": "清认读晴书写", "kind": "hanzi"},
        "/manual-learning",
        "mixed-targets",
    ).json()
    assert pending["saved_count"] == 0 and pending["unresolved_count"] == 1


def test_mixed_client_partial_replays_only_saved_and_eligible_slots(
    client, app, family_headers, child
):
    body = setup(client, app, family_headers, child, "语文")
    body["kind"] = "hanzi"
    body["input_text"] = "清晴情请青睛树木花草日月星空上下左右东西南北"
    view = post(client, family_headers, body, "/manual-learning").json()
    assert view["saved_count"] == 20
    url = "/" + view["id"] + "/confirm"
    command = {"subject_id": body["subject_id"], "proposal": view["proposal"]}
    for _ in range(2):
        response = post(client, family_headers, command, url)
        assert response.status_code == 200, response.text
        result = response.json()
        assert len(result["records"]) == 2 and len(set(result["knowledge_item_ids"])) == 22
        assert result["saved_count"] == 22 and result["remaining_count"] == 0
    assert client.get(URL + "/" + view["id"], headers=family_headers).json()["saved_count"] == 22


def test_legacy_unknown_without_registered_identity_stays_pending(
    client, app, family_headers, child
):
    body = setup(client, app, family_headers, child)
    old = post(
        client,
        family_headers,
        {"child_id": child["id"], "occurred_at": body["occurred_at"], "input_text": "估测树高"},
    ).json()
    response = post(
        client,
        family_headers,
        {
            "manual_entry": True,
            "subject_id": body["subject_id"],
            "proposal": {
                "subject_name": "数学",
                "summary": "估测树高",
                "knowledge_points": [{"name": "估测树高"}],
            },
        },
        "/" + old["id"] + "/confirm",
    )
    assert response.status_code == 409
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(LearningRecord.id))) == 0


def test_legacy_confirmation_cannot_fork_existing_progress(client, app, family_headers, child):
    body = setup(client, app, family_headers, child, "英语")
    body["input_text"] = "apple"
    first = post(client, family_headers, body, "/manual-learning").json()
    assert first["saved_count"] == 1
    old = post(
        client,
        family_headers,
        {k: body[k] for k in ("child_id", "input_text", "occurred_at")},
        key="legacy-test",
    ).json()
    response = post(
        client,
        family_headers,
        {
            "manual_entry": True,
            "subject_id": body["subject_id"],
            "proposal": {
                "subject_name": "英语",
                "summary": "apple",
                "knowledge_points": [{"name": "apple", "category": "知识点"}],
            },
        },
        "/" + old["id"] + "/confirm",
    )
    assert response.status_code == 200, response.text
    assert (
        response.json()["knowledge_item_ids"] == first["commit_receipts"][0]["knowledge_item_ids"]
    )
    with app.state.database.session_factory() as db:
        assert [db.scalar(select(func.count(m.id))) for m in (KnowledgeItem, ReviewItem)] == [1, 1]


def test_deferred_photo_order_retry_and_snapshot(client, app, family_headers, child):
    body = auto(setup(client, app, family_headers, child))
    fields = {
        **body,
        "defer_analysis": "true",
        "expected_media_count": 2,
        "curriculum_context": json.dumps({"edition": "本批说明"}),
    }

    def create(key="photo-option", **changes):
        return client.post(
            URL + "/upload",
            headers={**family_headers, "Idempotency-Key": key},
            data={**fields, **changes},
            files={"files": ("one.png", b"\x89PNG\r\n\x1a\nfirst", "image/png")},
        )

    for invalid in (
        {"family_id": "foreign"},
        {"intake_mode": "mistake"},
        {"trusted_result": "yes"},
        {"curriculum_context": "{"},
    ):
        assert create(**invalid).status_code == 422
    first = create()
    assert first.status_code == 202, first.text
    sid = first.json()["id"]
    assert create().json()["id"] == sid
    assert post(client, family_headers, {}, "/" + sid + "/finalize").status_code == 409
    assert not app.state.worker.process_one()
    file = {"file": ("two.png", b"\x89PNG\r\n\x1a\nsecond", "image/png")}
    assert (
        client.post(URL + "/" + sid + "/media", headers=family_headers, files=file).status_code
        == 200
    )
    assert (
        client.post(URL + "/" + sid + "/media", headers=family_headers, files=file).status_code
        == 409
    )
    assert post(client, family_headers, {}, "/" + sid + "/finalize").status_code == 200
    assert app.state.worker.process_one()
    view = post(client, family_headers, {}, "/" + sid + "/finalize").json()
    assert view["save_state"] == "saved", view
    with app.state.database.session_factory() as db:
        intent = db.get(LearningIntent, sid)
        assert json.loads(intent.context_json)["override"] == {"edition": "本批说明"}
        assert db.scalar(select(func.count(AgentJob.id))) == 1


def test_actor_removed_or_flag_closed_between_submission_and_save(
    client, app, family_headers, child
):
    body = auto(setup(client, app, family_headers, child))
    sid = post(client, family_headers, body).json()["id"]
    with app.state.database.session_factory() as db:
        db.get(LearningIntent, sid).actor_id = "removed-member"
        db.commit()
    assert app.state.worker.process_one()
    assert client.get(URL + "/" + sid, headers=family_headers).json()["save_state"] == "cancelled"
    second = post(
        client, family_headers, {**body, "input_text": "数学学习了7的分与合"}, key="another-upload"
    ).json()
    app.state.settings.automatic_intake_enabled = False
    assert app.state.worker.process_one()
    view = client.get(URL + "/" + second["id"], headers=family_headers).json()
    assert view["save_state"] == "needs_input" and view["saved_count"] == 0
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(LearningRecord.id))) == 0


def test_same_day_explicit_second_event_and_single_authorization(
    client, app, family_headers, child
):
    body = auto(setup(client, app, family_headers, child))
    for key, another in (("first-event", False), ("second-event", True)):
        payload = {**body, "record_another_event": another}
        initial = post(client, family_headers, payload, key=key).json()
        assert app.state.worker.process_one()
        view = post(client, family_headers, payload, key=key).json()
        assert view["id"] == initial["id"] and view["saved_count"] == 1, view
    with app.state.database.session_factory() as db:
        assert [
            db.scalar(select(func.count(m.id)))
            for m in (
                LearningRecord,
                KnowledgeOccurrence,
                KnowledgeItem,
                ReviewItem,
                ReviewFeedback,
            )
        ] == [2, 2, 1, 1, 0]


def test_resolution_is_pinned_private_and_replayable(client, app, family_headers, child):
    body = setup(client, app, family_headers, child)
    body["input_text"] = "测量树高"
    view = post(client, family_headers, body, "/manual-learning").json()
    assert view["save_state"] == "needs_input", view
    slot = view["resolutions"][0]
    url = "/" + view["id"] + "/knowledge-resolutions"
    command = {**version(view), "slot_id": slot["slot_id"], "subject_id": body["subject_id"]}
    assert (
        post(client, family_headers, {**command, "candidate_id": "forged"}, url).status_code == 409
    )
    command["supplement"] = {
        "kind": "math",
        "name": "测量树高",
        "evidence": "用影长测量树高",
        "independent_from": "需根据影长求未知高度",
        "confirmed": True,
        "structured_identity": {"method_code": "shadow-method", "boundary": "仅影长比"},
    }
    assert post(client, {"X-Family-ID": "foreign"}, command, url).status_code == 404
    for _ in range(2):
        saved = post(client, family_headers, command, url, "parent-choice")
        assert saved.status_code == 200, saved.text
        assert saved.json()["saved_count"] == 1
    assert post(client, family_headers, command, url, "stale-selection").status_code == 409
    assert (
        post(
            client, family_headers, {**command, "slot_id": "other"}, url, "parent-choice"
        ).status_code
        == 409
    )
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(LearningCommitReceipt.id))) == 1


def test_cancel_and_expired_intent_never_write(client, app, family_headers, child):
    body = auto(setup(client, app, family_headers, child))
    sid = post(client, family_headers, body).json()["id"]
    assert (
        post(client, family_headers, {}, "/" + sid + "/cancel").json()["save_state"] == "cancelled"
    )
    assert not app.state.worker.process_one()
    other = post(client, family_headers, body, key="resubmitted").json()["id"]
    assert other != sid
    with app.state.database.session_factory() as db:
        db.get(LearningIntent, other).expires_at = utcnow() - timedelta(seconds=2)
        db.commit()
    assert app.state.worker.process_one()
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(LearningRecord.id))) == 0
