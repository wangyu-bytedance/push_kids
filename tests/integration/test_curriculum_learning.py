from __future__ import annotations

import io
import json
import logging
from datetime import timedelta
from time import monotonic
from types import SimpleNamespace

import httpx
import pytest
from PIL import Image
from push_kids.agent_processing.curriculum import CurriculumResearch
from push_kids.agent_processing.curriculum_search import SEARCH_URL, CurriculumSearch
from push_kids.agent_processing.runner import AnalysisAgentRunner
from push_kids.persistence.models import (
    AgentJob,
    KnowledgeItem,
    LearningRecord,
    LearningSubmission,
    ReviewFeedback,
    ReviewItem,
)
from push_kids.platform.time import utcnow
from sqlalchemy import event, func, select

from tests.staged_analysis_fakes import StageFake

SOURCE = {
    "title": "人教版小学数学一年级上册教材解读",
    "url": "https://www.pep.com.cn/xjc/primary-math.html",
    "kind": "reference",
}


class CheckedResearch:
    def __init__(self):
        self.calls = []

    async def align(self, data, merged, provider, trace, deadline):
        from push_kids.agent_processing.curriculum_contracts import (
            CurriculumAlignment,
            CurriculumContent,
        )

        self.calls.append((merged.items[0].name, merged.evidence[0].detail))
        assert provider.review_calls == 1
        return {
            0: CurriculumAlignment(
                canonical_name="10以内的加法",
                content=CurriculumContent(
                    status="grade_reference",
                    summary="把两组数量合起来，求一共有多少。",
                    extension="可以用图或小棒表示两个加数。",
                    prompt="用小棒摆出 3 加 2。",
                    sources=[SOURCE],
                ),
            )
        }


def submit(client, headers, child_id, text="数学课堂练习十以内加法", occurred_at=None):
    response = client.post(
        "/api/v1/submissions",
        headers=headers,
        json={
            "child_id": child_id,
            "occurred_at": (occurred_at or utcnow()).isoformat(),
            "input_text": text,
        },
    )
    assert response.status_code == 202
    return response.json()["id"]


def row_counts(app):
    with app.state.database.session_factory() as db:
        return tuple(
            db.scalar(select(func.count(model.id)))
            for model in (LearningRecord, KnowledgeItem, ReviewItem)
        )


def test_audited_curriculum_follows_the_analysis_job_and_parent_confirmation(
    client,
    app,
    family_headers,
    child,
):
    research = CheckedResearch()
    baseline_sid = submit(client, family_headers, child["id"], "十以内加法")
    app.state.worker.provider = StageFake()
    assert app.state.worker.process_one()
    baseline = client.get(f"/api/v1/submissions/{baseline_sid}", headers=family_headers).json()
    assert baseline["proposal"]["knowledge_points"][0]["name"] == "十以内加法"
    assert not baseline.get("curriculum_notes")

    sid = submit(client, family_headers, child["id"])
    provider = StageFake()
    app.state.worker.provider = provider
    provider.curriculum_research = research
    assert app.state.worker.process_one()
    draft = client.get(f"/api/v1/submissions/{sid}", headers=family_headers).json()
    assert draft["state"] == "pending_confirmation"
    assert draft["proposal"]["knowledge_points"][0]["name"] == "10以内的加法"
    assert research.calls == [("十以内加法", "根据两组数量求总数")]
    assert row_counts(app) == (0, 0, 0)
    assert (
        draft["proposal"]["knowledge_points"][0]["direct_evidence"]
        == (baseline["proposal"]["knowledge_points"][0]["direct_evidence"])
    )
    note = draft["curriculum_notes"][0]
    assert (note["knowledge_index"], note["status"], note["sources"][0]["url"]) == (
        0,
        "grade_reference",
        SOURCE["url"],
    )

    response = client.post(
        f"/api/v1/submissions/{sid}/confirm",
        headers=family_headers,
        json={
            "proposal": draft["proposal"],
            "curriculum_changes": [
                {
                    "id": note["id"],
                    "action": "edit",
                    "summary": "把两个数加起来。",
                    "extension": "用积木摆出来。",
                    "prompt": "摆一摆 3 加 2。",
                }
            ],
        },
    )
    assert response.status_code == 200, response.json()
    result = SimpleNamespace(**response.json())
    detail = client.get(
        f"/api/v1/children/{child['id']}/history/{sid}", headers=family_headers
    ).json()
    saved = detail["curriculum_notes"][0]
    assert saved["knowledge_id"] == result.knowledge_item_ids[0]
    assert saved["record_id"] == result.record_id
    assert (saved["summary"], saved["edited"], saved["sources"][0]["url"]) == (
        "把两个数加起来。",
        True,
        SOURCE["url"],
    )
    assert row_counts(app) == (1, 1, 1)


def get_draft(client, headers, submission_id):
    response = client.get(f"/api/v1/submissions/{submission_id}", headers=headers)
    assert response.status_code == 200
    draft = response.json()
    assert draft["state"] == "pending_confirmation", draft
    return draft


def confirm(client, headers, draft, **changes):
    return client.post(
        f"/api/v1/submissions/{draft['id']}/confirm",
        headers=headers,
        json={"proposal": draft["proposal"], **changes},
    )


def history(client, headers, draft):
    return client.get(
        f"/api/v1/children/{draft['child_id']}/history/{draft['id']}", headers=headers
    )


@pytest.mark.parametrize("photo", [False, True])
def test_job_runs_bounded_public_search_after_material_review(
    client, app, child, family_headers, photo, caplog
):
    private = "合成学生小麦，测试学校，座位号 AB-987"
    teaching_excerpt = "加法表示把两组的数量合在一起。"
    outbound = []

    def serve(request):
        assert str(request.url) == SEARCH_URL
        payload = json.loads(request.content)
        outbound.append(payload["Query"])
        assert payload["QueryControl"]["QueryRewrite"] is False
        assert payload["Count"] == 6
        assert not any(part in request.content.decode() for part in ("AB-987", child["id"]))
        return httpx.Response(
            200,
            json={
                "ResponseMetadata": {},
                "Result": {
                    "WebResults": [
                        {
                            "Title": "人教版小学数学二年级上册教材解读",
                            "Url": "https://www.pep.com.cn/xjc/primary-math.html?utm_source=test",
                            "Content": teaching_excerpt,
                        }
                    ]
                },
            },
        )

    class ResearchWithHTTP(StageFake):
        async def generate_stage(
            self, stage, instructions, payload, schema, images, deadline, trace
        ):
            if stage == "merge":
                assert payload["curriculum_material_context"] == 1
                assert "同一目标的来源" in instructions
            if stage == "curriculum_select":
                assert self.review_calls == 1 and not images
                return schema.model_validate(
                    {"selections": [{"target": 0, "concept": "math-add-subtract"}]}
                )
            if stage == "curriculum_summarize":
                assert outbound and not images
                return schema.model_validate(
                    {
                        "alignments": [
                            {
                                "target": 0,
                                "canonical_name": None,
                                "summary": "把两组数量合在一起。",
                                "extension": "用小棒摆出两个加数。",
                                "prompt": "试着摆出 2 加 3。",
                                "citations": [
                                    {
                                        "source": 1,
                                        "excerpt": teaching_excerpt,
                                        "support": "both",
                                        "unit": None,
                                    }
                                ],
                            }
                        ]
                    }
                )
            return await super().generate_stage(
                stage, instructions, payload, schema, images, deadline, trace
            )

    if photo:
        file = io.BytesIO()
        Image.new("RGB", (64, 64), "white").save(file, format="PNG")
        upload = client.post(
            "/api/v1/submissions/upload",
            headers=family_headers,
            data={"child_id": child["id"], "occurred_at": utcnow().isoformat()},
            files={"files": ("synthetic-lesson.png", file.getvalue(), "image/png")},
        )
        assert upload.status_code == 202, upload.text
        sid = upload.json()["id"]
    else:
        sid = submit(client, family_headers, child["id"], f"{private}，今天练习十以内加法")

    provider = ResearchWithHTTP()
    provider.curriculum_research = CurriculumResearch(
        CurriculumSearch("synthetic-key", transport=httpx.MockTransport(serve))
    )
    app.state.worker.provider = provider
    caplog.set_level(logging.INFO, logger="push_kids.worker")
    assert app.state.worker.process_one()
    draft = get_draft(client, family_headers, sid)
    assert len(outbound) == 1 and "二年级" in outbound[0] and "加减法" in outbound[0]
    assert teaching_excerpt not in caplog.text and private not in caplog.text
    note = draft["curriculum_notes"][0]
    assert note["status"] == "grade_reference"
    assert note["sources"][0]["url"] == SOURCE["url"]
    assert note["extension"] == "用小棒摆出两个加数。"
    evidence = draft["proposal"]["knowledge_points"][0]["direct_evidence"][0]
    assert evidence["source"] == ("image" if photo else "parent_text")
    assert evidence["image_index"] == (1 if photo else None)
    assert row_counts(app) == (0, 0, 0)


@pytest.mark.parametrize(
    "action", ["unchanged", "edit", "remove", "rename", "switch", "untrusted", "manual"]
)
def test_notes_follow_only_the_actual_parent_confirmation(
    client, app, child, family_headers, action
):
    sid = submit(client, family_headers, child["id"])
    provider = StageFake()
    provider.curriculum_research = CheckedResearch()
    app.state.worker.provider = provider
    assert app.state.worker.process_one()
    draft = get_draft(client, family_headers, sid)
    (note,) = draft["curriculum_notes"]
    point = draft["proposal"]["knowledge_points"][0]
    listing = client.get(
        "/api/v1/submissions", params={"child_id": child["id"]}, headers=family_headers
    )
    assert listing.status_code == 200 and all(
        "curriculum_notes" not in item for item in listing.json()
    )
    assert (
        client.get(
            f"/api/v1/submissions/{sid}", headers={"X-Family-ID": "different-family"}
        ).status_code
        == 404
    )

    changes = {}
    if action == "edit":
        changes = {
            "curriculum_changes": [
                {
                    "id": note["id"],
                    "action": "edit",
                    "summary": "",
                    "extension": "自己再摆一次。",
                    "prompt": "",
                }
            ]
        }
    if action == "remove":
        changes = {"curriculum_changes": [{"id": note["id"], "action": "remove"}]}
    if action == "rename":
        point["name"] = "用数轴做加法"
    if action == "switch":
        point["category"], point["display_kind"] = "概念", "concept"
    if action == "manual":
        changes = {"manual_entry": True}
    if action == "untrusted":
        unknown = {"id": "another-draft-note", "action": "remove"}
        forged = {
            "id": note["id"],
            "action": "edit",
            "summary": "",
            "extension": "",
            "prompt": "",
            "sources": [SOURCE],
        }
        assert confirm(client, family_headers, draft, curriculum_changes=[unknown]).status_code in {
            400,
            422,
        }
        assert (
            confirm(client, family_headers, draft, curriculum_changes=[forged]).status_code == 422
        )
        assert row_counts(app) == (0, 0, 0)
        assert get_draft(client, family_headers, sid)["curriculum_notes"] == [note]
        draft["proposal"]["_curriculum_notes"] = [{"name": "forged source"}]

    confirmation = confirm(client, family_headers, draft, **changes)
    assert confirmation.status_code == 200, confirmation.text
    same_child = history(client, family_headers, draft).json()
    wrong_child = client.get(f"/api/v1/children/unknown/history/{sid}", headers=family_headers)
    assert wrong_child.status_code == 404
    actual = same_child.get("curriculum_notes", [])
    assert bool(actual) == (action in {"unchanged", "edit", "untrusted"})
    if action == "edit":
        assert actual[0]["edited"] and actual[0]["extension"] == "自己再摆一次。"
    if actual:
        assert actual[0]["sources"] == note["sources"]
    assert row_counts(app) == (1, 1, 1)
    knowledge_id = confirmation.json()["knowledge_item_ids"][0]
    assert (
        client.delete(
            f"/api/v1/children/{child['id']}/knowledge/{knowledge_id}", headers=family_headers
        ).status_code
        == 204
    )
    assert not history(client, family_headers, draft).json().get("curriculum_notes")


@pytest.mark.parametrize("stored", ["{", "[]"])
def test_legacy_history_remains_readable_without_a_curriculum_snapshot(
    client, app, child, family_headers, stored
):
    sid = submit(client, family_headers, child["id"])
    app.state.worker.provider = StageFake()
    assert app.state.worker.process_one()
    draft = get_draft(client, family_headers, sid)
    assert confirm(client, family_headers, draft).status_code == 200
    with app.state.database.session_factory() as db:
        db.get(LearningSubmission, sid).proposal_json = stored
        db.commit()
    detail = history(client, family_headers, draft)
    assert detail.status_code == 200
    assert detail.json()["knowledge"][0]["name"] == "十以内加法"
    assert "curriculum_notes" not in detail.json()


def test_curriculum_history_query_and_response_budgets(client, app, child, family_headers):
    # Create genuine record/review identities with the old confirmation format.
    sid = submit(client, family_headers, child["id"], occurred_at=utcnow() - timedelta(days=4))
    app.state.worker.provider = StageFake()
    assert app.state.worker.process_one()
    draft = get_draft(client, family_headers, sid)
    draft["proposal"]["knowledge_points"] += [
        {"name": f"数学课堂目标 {index}", "subject_name": "数学", "category": "知识点"}
        for index in range(1, 20)
    ]
    result = confirm(client, family_headers, draft)
    assert result.status_code == 200, result.text
    learning = result.json()
    assert len(learning["knowledge_item_ids"]) == len(learning["review_item_ids"]) == 20

    # Use the real review-only confirmation to produce a second history detail shape.
    rsid = submit(client, family_headers, child["id"], "今天复习十以内加法，另举一道")
    assert app.state.worker.process_one()
    replay = get_draft(client, family_headers, rsid)
    assert replay["proposal"]["todo_matches"] and not replay["proposal"]["knowledge_points"]
    assert confirm(client, family_headers, replay).status_code == 200

    # Fill the read projection with distinct, valid scoped bindings to exercise its cap.
    with app.state.database.session_factory() as db:
        bindings = db.execute(
            select(ReviewItem.id, ReviewItem.knowledge_item_id)
            .where(ReviewItem.id.in_(learning["review_item_ids"]))
            .order_by(ReviewItem.id)
        ).all()
    notes = [
        {
            "id": f"note-{index}",
            "name": f"数学课堂目标 {index}",
            "subject_name": "数学",
            "status": "grade_reference",
            "summary": "复习课堂知识，尝试举一个例子。" * 2,
            "extension": "用图形举例，比较两种做法，再说说结果。" * 3,
            "prompt": "你能自己举一个例子吗？",
            "sources": [SOURCE],
            "review_id": rid,
            "knowledge_id": kid,
        }
        for index, (rid, kid) in enumerate(bindings)
    ]
    record_notes = [
        note | {"record_id": learning["record_id"], "review_id": None} for note in notes
    ]

    def count_reads(target):
        statements = []
        engine = app.state.database.engine

        def observe(conn, cursor, statement, params, context, executemany):
            if statement.lstrip().startswith("SELECT"):
                statements.append(statement)

        event.listen(engine, "before_cursor_execute", observe)
        try:
            response = history(client, family_headers, target)
        finally:
            event.remove(engine, "before_cursor_execute", observe)
        assert response.status_code == 200, response.text
        return len(statements), response

    drafted_reads, drafted_response = count_reads(draft)
    replay_reads, replay_response = count_reads(replay)
    for target, saved, original_reads, original_response, additional in (
        (draft, record_notes, drafted_reads, drafted_response, 0),
        (draft, record_notes[:1] + notes[1:], drafted_reads, drafted_response, 1),
        (replay, notes, replay_reads, replay_response, 1),
    ):
        with app.state.database.session_factory() as db:
            stored = db.get(LearningSubmission, target["id"])
            stored.proposal_json = json.dumps(
                json.loads(stored.proposal_json) | {"_curriculum_notes": saved}, ensure_ascii=False
            )
            db.commit()
        reads, response = count_reads(target)
        assert reads == original_reads + additional
        assert len(response.json()["curriculum_notes"]) == 20
        added_bytes = len(response.content) - len(original_response.content)
        assert 0 < added_bytes <= 16_384 + 21
        print(f"history SELECT={reads}/{original_reads}, added bytes={added_bytes}")


@pytest.mark.parametrize("stale", [False, True])
def test_equivalent_history_uses_same_knowledge_and_only_a_committed_review_note(
    client, app, child, family_headers, monkeypatch, stale
):
    from push_kids.agent_processing import runner

    first = submit(client, family_headers, child["id"], occurred_at=utcnow() - timedelta(days=4))
    app.state.worker.provider = StageFake()
    assert app.state.worker.process_one()
    original = confirm(client, family_headers, get_draft(client, family_headers, first)).json()
    requests = []
    search_history = runner.search_history_items

    def observe(db, *, family_id, child_id, request):
        requests.append(request.keywords)
        return search_history(db, family_id=family_id, child_id=child_id, request=request)

    monkeypatch.setattr(runner, "search_history_items", observe)
    provider = StageFake()
    provider.curriculum_research = CheckedResearch()
    app.state.worker.provider = provider
    second = submit(client, family_headers, child["id"], "今天复习十以内加法，另举一题")
    assert app.state.worker.process_one()
    draft = get_draft(client, family_headers, second)
    assert requests == [("十以内加法", "10以内的加法")]
    assert not draft["proposal"]["knowledge_points"]
    assert len(draft["proposal"]["todo_matches"]) == 1
    (note,) = draft["curriculum_notes"]
    assert note["review_id"] == original["review_item_ids"][0]
    if stale:
        with app.state.database.session_factory() as db:
            review = db.get(ReviewItem, note["review_id"])
            review.state_version += 1
            db.commit()
    response = confirm(client, family_headers, draft)
    assert response.status_code == 200, response.text
    assert bool(response.json()["updated_reviews"]) is not stale
    persisted = history(client, family_headers, draft).json().get("curriculum_notes", [])
    assert bool(persisted) is not stale
    if not stale:
        assert persisted[0]["knowledge_id"] == original["knowledge_item_ids"][0]
        assert persisted[0]["record_id"] is None
    assert row_counts(app) == (1, 1, 1)
    with app.state.database.session_factory() as db:
        events = db.scalar(select(func.count(ReviewFeedback.id)))
        assert events == (0 if stale else 1)
    assert (
        client.delete(
            f"/api/v1/children/{child['id']}/knowledge/{note['knowledge_id']}",
            headers=family_headers,
        ).status_code
        == 204
    )
    detail = history(client, family_headers, draft)
    assert detail.status_code in (200, 410)
    assert not detail.json().get("curriculum_notes")


def test_low_lease_budget_skips_optional_calls_and_preserves_the_pending_draft(
    client, app, child, family_headers, monkeypatch
):
    original_run = AnalysisAgentRunner.run

    def close_to_cutoff(self, data, **kwargs):
        return original_run(self, data, **(kwargs | {"time_budget_seconds": 9}))

    monkeypatch.setattr(AnalysisAgentRunner, "run", close_to_cutoff)
    sid = submit(client, family_headers, child["id"])
    provider = StageFake()
    research = CheckedResearch()
    provider.curriculum_research = research
    app.state.worker.provider = provider
    assert app.state.worker.process_one()
    draft = get_draft(client, family_headers, sid)
    assert not research.calls
    assert draft["curriculum_notes"][0]["status"] == "unverified"
    assert draft["proposal"]["knowledge_points"][0]["name"] == "十以内加法"


def test_curriculum_late_result_cannot_overwrite_a_parent_cancellation(
    client, app, child, family_headers
):
    sid = submit(client, family_headers, child["id"])

    class LateResearch(CheckedResearch):
        async def align(self, data, merged, provider, trace, deadline):
            assert 0 < deadline - monotonic() <= 15
            response = client.post(f"/api/v1/submissions/{sid}/cancel", headers=family_headers)
            assert response.status_code == 200, response.text
            return await super().align(data, merged, provider, trace, deadline)

    provider = StageFake()
    provider.curriculum_research = LateResearch()
    app.state.worker.provider = provider
    assert app.state.worker.process_one()
    with app.state.database.session_factory() as db:
        assert db.get(LearningSubmission, sid).proposal_json is None
        assert db.scalar(select(AgentJob.state).where(AgentJob.submission_id == sid)) == "cancelled"
    assert row_counts(app) == (0, 0, 0)
