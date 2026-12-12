"""Actual API -> frozen learning context -> worker -> pipeline -> completion path."""

from copy import deepcopy
from datetime import timedelta

import httpx
from push_kids.agent_processing.textbook_chapter import TextbookResearch
from push_kids.persistence.models import Child, KnowledgeItem, LearningRecord, ReviewItem
from push_kids.platform.time import utcnow
from sqlalchemy import func, select

from tests.integration.test_canonical_knowledge_intake import URL, auto, post, setup, version
from tests.integration.test_edit_drafts import put
from tests.textbook_chapter_fakes import ChapterServer, ScopedStageFake, chapter_payload, lesson


def test_worker_reads_frozen_scope_and_delivers_private_hint_to_completion(
    client, app, family_headers, child
):
    app.state.settings.automatic_intake_enabled = True
    subject = client.post(
        "/api/v1/subjects",
        headers=family_headers,
        json={"child_id": child["id"], "name": "数学"},
    ).json()
    response = client.post(
        "/api/v1/submissions",
        headers={**family_headers, "Idempotency-Key": "textbook-worker"},
        json={
            "child_id": child["id"],
            "occurred_at": utcnow().isoformat(),
            "input_text": "数学课堂根据两组数量求总数",
            "save_mode": "auto",
            "save_intent": True,
            "input_revision": 1,
            "curriculum_context": {
                "subject_id": subject["id"],
                "edition": "人教版",
                "grade": "二年级",
                "volume": "下册",
            },
        },
    )
    assert response.status_code == 202, response.text
    server = ChapterServer(chapter_payload([lesson(book="人教版数学2年级下册", title="加法")]))
    provider = ScopedStageFake()
    provider.ai_knowledge_supplement_enabled = True
    provider.curriculum_research = TextbookResearch(
        chapters_enabled=True, supplement_enabled=True, transport=httpx.MockTransport(server)
    )
    app.state.worker.provider = provider
    received = []
    sink = app.state.worker._completion_sink

    def capture(db, job, submission, proposal, attempt, lease):
        received.append(deepcopy(proposal._textbook_hints))
        assert proposal._ai_supplement_enabled is True
        return sink(db, job, submission, proposal, attempt, lease)

    app.state.worker._completion_sink = capture
    # A later profile mutation must not replace this batch's explicit grade.
    with app.state.database.session_factory() as db:
        profile = db.get(Child, child["id"])
        profile.grade = "小学三年级"
        db.commit()
    assert app.state.worker.process_one()
    assert received and received[0][0]["source"] == "textbook"
    assert received[0][0]["focus"] == "根据两组数量求总数"
    calls = [message for message in server.messages if message["method"] == "tools/call"]
    assert calls[0]["params"]["arguments"]["grade"] == "二年级"
    assert calls[0]["params"]["arguments"]["query"] == "加法"
    assert len(calls) == 1


class PluralStage(ScopedStageFake):
    async def generate_stage(self, stage, instructions, payload, schema, images, deadline, trace):
        result = await super().generate_stage(
            stage, instructions, payload, schema, images, deadline, trace
        )
        if stage in {"extract", "group", "merge"}:
            for point in result.items:
                point.subject = "英语"
                point.name = "apple的复数"
                if stage == "merge":
                    result.summary = "练习名词的复数变化"
                    point.category = "英语词汇"
                    point.teaching_scope.goal = "掌握名词规则复数变化"
                    point.teaching_scope.boundary = "规则名词复数，不涉及水果义"
                else:
                    point.evidence = "练习apple的名词复数变化"
        return result


def test_grammar_teaching_goal_cannot_auto_commit_a_fruit_meaning(
    client, app, family_headers, child
):
    body = auto(setup(client, app, family_headers, child, "英语"))
    body["input_text"] = "练习apple的名词复数变化"
    provider = PluralStage()
    provider.ai_knowledge_supplement_enabled = True
    provider.curriculum_research = TextbookResearch(chapters_enabled=False, supplement_enabled=True)
    app.state.worker.provider = provider

    def submit(key):
        response = post(client, family_headers, body, key=key)
        assert response.status_code == 202, response.text
        assert app.state.worker.process_one()
        return client.get(URL + "/" + response.json()["id"], headers=family_headers).json()

    first = submit("grammar-batch-1")
    assert first["saved_count"] == 0 and first["unresolved_count"] == 1, first
    slot = first["resolutions"][0]
    definition = slot["textbook"]["suggestion"]
    assert definition["kind"] == "concept" and "复数" in definition["goal"]
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(LearningRecord.id))) == 0
        assert db.scalar(select(func.count(ReviewItem.id))) == 0
    approval = {
        **version(first),
        "slot_id": slot["slot_id"],
        "textbook_confirmation": {**definition, "name": "规则名词复数", "confirmed": True},
    }
    result = post(
        client,
        family_headers,
        approval,
        "/" + first["id"] + "/knowledge-resolutions",
        "approve-grammar",
    )
    assert result.status_code == 200 and result.json()["saved_count"] == 1, result.text
    body["occurred_at"] = (utcnow() - timedelta(days=1)).isoformat()
    second = submit("grammar-batch-2")
    assert second["saved_count"] == 1 and not second["resolutions"], second
    with app.state.database.session_factory() as db:
        assert db.scalars(select(KnowledgeItem.name)).all() == ["规则名词复数"]
        assert db.scalar(select(func.count(LearningRecord.id))) == 2
        assert db.scalar(select(func.count(ReviewItem.id))) == 1


def test_unavailable_chapter_proposal_survives_keep_then_explicit_confirmation(
    client, app, family_headers, child
):
    base = setup(client, app, family_headers, child)
    data = auto(base)
    data["input_text"] = "数学课用十以内加法根据两组数量求总数"
    data["curriculum_context"] = {
        "subject_id": base["subject_id"],
        "publisher": "人教版",
        "grade": "二年级",
        "volume": "下册",
    }

    def unavailable(request):
        return httpx.Response(503)

    provider = ScopedStageFake()
    provider.ai_knowledge_supplement_enabled = True
    provider.curriculum_research = TextbookResearch(
        chapters_enabled=True, supplement_enabled=True, transport=httpx.MockTransport(unavailable)
    )
    app.state.worker.provider = provider
    response = post(client, family_headers, data, key="missing-textbook")
    assert response.status_code == 202, response.text
    assert app.state.worker.process_one()
    path = URL + "/" + response.json()["id"]
    original = client.get(path, headers=family_headers).json()
    assert original["saved_count"] == 0 and len(original["resolutions"]) == 1, original
    slot = original["resolutions"][0]
    origin = slot["textbook"]
    assert origin["source"] == "ai" and not origin["reference"]
    edited = {**origin["suggestion"], "name": "十以内两组合并求和"}
    saved = put(
        client,
        path,
        family_headers,
        {
            "source_version": original["edit_draft_source"],
            "expected_draft_revision": 0,
            "content": {"mode": "pending", "edits": [{"slot_id": slot["slot_id"], "form": edited}]},
        },
    )
    assert saved.status_code == 200, saved.text
    fresh = client.get(path + "/edit-draft", headers=family_headers).json()
    form = fresh["content"]["edits"][0]["form"]
    assert form["name"] == edited["name"] and "confirmed" not in form
    command = {
        **version(original),
        "slot_id": slot["slot_id"],
        "textbook_confirmation": {**edited, "confirmed": True},
    }
    url = "/" + original["id"] + "/knowledge-resolutions"
    assert post(client, family_headers, command, url, "stale-approval").status_code == 409
    command["draft_revision"] = fresh["draft_revision"]
    result = post(client, family_headers, command, url, "explicit-approval")
    assert result.status_code == 200 and result.json()["saved_count"] == 1, result.text
    assert client.get(path + "/edit-draft", headers=family_headers).status_code == 409
