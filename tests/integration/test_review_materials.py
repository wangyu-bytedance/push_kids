import asyncio
from datetime import UTC, datetime
from threading import Event
from time import monotonic, sleep
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from push_kids.agent_processing import review_material_worker
from push_kids.agent_processing.review_material_provider import ReviewMaterialGenerationError
from push_kids.bootstrap.app import create_app
from push_kids.knowledge.historical_evidence import probe_originals
from push_kids.knowledge.review_material_contracts import GeneratedQuestion
from push_kids.knowledge.review_materials import rules_for
from push_kids.knowledge.review_models import ReviewMaterial, ReviewQuestion
from push_kids.knowledge.review_queries import sample_candidates
from push_kids.persistence.models import DailyReviewPlanItem, ReviewItem, SubmissionMedia
from push_kids.platform.config import Settings
from push_kids.platform.time import local_date
from sqlalchemy import event, select


@pytest.fixture
def app(tmp_path):
    return create_app(
        Settings(
            PUSH_KIDS_ENV="test",
            PUSH_KIDS_DATABASE_URL="sqlite:///:memory:",
            PUSH_KIDS_MEDIA_ROOT=tmp_path / "uploads",
            PUSH_KIDS_AI_PROVIDER="test",
            PUSH_KIDS_RUN_WORKER=False,
            PUSH_KIDS_REVIEW_MATERIALS_ENABLED=True,
        )
    )


@pytest.fixture
def client(app):
    with TestClient(app) as test_client:
        yield test_client


def _submission(client, family_headers, child, text):
    response = client.post(
        "/api/v1/submissions",
        headers=family_headers,
        json={
            "child_id": child["id"],
            "input_text": text,
            "occurred_at": datetime.now(UTC).isoformat(),
        },
    )
    assert response.status_code == 202
    return response.json()["id"]


def _drain(app):
    async def drain():
        for _ in range(20):
            if not await app.state.review_material_worker.process_one():
                return
        pytest.fail("备题队列没有收敛")

    asyncio.run(drain())


def test_parent_added_math_titles_without_evidence_retain_each_confirmed_number(
    client, app, family_headers, child
):
    sid = _submission(client, family_headers, child, "今天学习数学")
    response = client.post(
        f"/api/v1/submissions/{sid}/confirm",
        headers=family_headers,
        json={
            "manual_entry": True,
            "proposal": {
                "summary": "今天学习数学",
                "subject_name": "数学",
                "knowledge_points": [{"name": "6的分解"}, {"name": "7的分解"}],
            },
        },
    )
    assert response.status_code == 200, response.text
    assert len(response.json()["review_item_ids"]) == 1
    saved = client.get(f"/api/v1/submissions/{sid}", headers=family_headers).json()
    (point,) = saved["proposal"]["knowledge_points"]
    assert {(entry["source"], entry["detail"]) for entry in point["direct_evidence"]} == {
        ("parent_text", "6的分解"),
        ("parent_text", "7的分解"),
    }
    with app.state.database.session_factory() as db:
        cards = db.scalars(select(ReviewMaterial).where(ReviewMaterial.submission_id == sid))
        assert {rule.text for card in cards for rule in rules_for(card)} == {"6的分解", "7的分解"}


def test_parent_confirmed_summary_supplies_scope_for_a_canonical_math_title(
    client, app, child, family_headers
):
    detail = "把6分成两个数，3和3合成6"
    topic, _review = _manually_confirm(client, family_headers, child, "数学", "数的分与合", detail)
    with app.state.database.session_factory() as db:
        material = db.scalars(
            select(ReviewMaterial).where(ReviewMaterial.knowledge_id == topic)
        ).one()
        assert [rule.text for rule in rules_for(material)] == [detail]


@pytest.mark.asyncio
async def test_cancelled_review_step_drains_claim_transaction(app, monkeypatch):
    worker = app.state.review_material_worker
    loop = asyncio.get_running_loop()
    claiming = asyncio.Event()
    release = Event()
    finished = Event()

    def claim():
        loop.call_soon_threadsafe(claiming.set)
        assert release.wait(timeout=3)
        finished.set()
        return False, None

    monkeypatch.setattr(worker, "_claim", claim)
    task = asyncio.create_task(worker.process_one())
    try:
        await asyncio.wait_for(claiming.wait(), 2)
        task.cancel()
        await asyncio.sleep(0)
        assert not task.done()
    finally:
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await task
    assert finished.is_set()


def test_analysis_exposes_bound_review_material(client, app, family_headers, child):
    submission_id = _submission(client, family_headers, child, "数学课堂练习十以内加法")
    deadline = monotonic() + 2
    while not app.state.worker.process_one():
        assert monotonic() < deadline
        sleep(0.1)
    endpoint = f"/api/v1/submissions/{submission_id}/review-materials"
    response = client.get(endpoint, headers=family_headers)
    assert response.status_code == 200
    (material,) = response.json()["items"]
    assert material["knowledge_index"] == 0
    assert material["rules"]
    assert client.get(endpoint, headers={"X-Family-ID": "another-family"}).status_code == 404
    _drain(app)
    (material,) = client.get(endpoint, headers=family_headers).json()["items"]
    question_url = f"/api/v1/review-materials/{material['id']}/questions"
    (question,) = client.get(question_url, headers=family_headers).json()["questions"]
    (previous_point,) = material["exam_points"]
    revised = {**previous_point, "label": "判断拼在一起后的总数"}
    patch = {
        "revision": material["revision"],
        "rules": material["rules"],
        "exam_points": [revised],
    }
    response = client.patch(f"{endpoint}/{material['id']}", json=patch, headers=family_headers)
    assert response.status_code == 200, response.text
    assert response.json()["exam_points"][0]["id"] != previous_point["id"]
    assert client.get(question_url, headers=family_headers).json()["questions"] == []
    assert (
        client.patch(f"{endpoint}/{material['id']}", json=patch, headers=family_headers).status_code
        == 409
    )
    detail_url = f"/api/v1/submissions/{submission_id}"
    draft = client.get(detail_url, headers=family_headers).json()
    point = draft["proposal"]["knowledge_points"][0]
    point.update(
        name="十以内加法求总数",
        review_material_id=material["id"],
        review_material_edit_version=material["edit_version"],
    )
    assert (
        client.post(
            detail_url + "/confirm", json={"proposal": draft["proposal"]}, headers=family_headers
        ).status_code
        == 409
    )
    point["review_material_edit_version"] = response.json()["edit_version"]
    confirmed = client.post(
        detail_url + "/confirm", json={"proposal": draft["proposal"]}, headers=family_headers
    )
    assert confirmed.status_code == 200, confirmed.text
    (knowledge_id,) = confirmed.json()["knowledge_item_ids"]
    bank_url = f"/api/v1/knowledge/{knowledge_id}/review-materials/questions"
    pending = client.get(bank_url, headers=family_headers)
    assert pending.json()["status"] == "queued"
    _drain(app)
    final_page = client.get(bank_url, headers=family_headers).json()
    assert final_page["name"] == "十以内加法求总数"
    assert final_page["status"] == "ready"
    (replacement,) = final_page["questions"]
    assert replacement["id"] != question["id"]
    assert replacement["exam_point_label"] == revised["label"]
    assert client.get(bank_url, headers={"X-Family-ID": "another-family"}).status_code == 404
    assert (
        client.patch(f"{endpoint}/{material['id']}", json=patch, headers=family_headers).status_code
        == 409
    )


def _manually_confirm(client, family_headers, child, subject, topic, text):
    submission_id = _submission(client, family_headers, child, text)
    result = client.post(
        f"/api/v1/submissions/{submission_id}/confirm",
        json={
            "manual_entry": True,
            "proposal": {
                "subject_name": subject,
                "summary": text,
                "source": "人工录入",
                "knowledge_points": [{"name": topic, "subject_name": subject}],
            },
        },
        headers=family_headers,
    )
    assert result.status_code == 200, result.text
    return result.json()["knowledge_item_ids"][0], result.json()["review_item_ids"][0]


def test_review_worker_honors_provider_rate_limit_across_queued_jobs(
    client, app, family_headers, child, monkeypatch
):
    for topic, evidence in [("两数和", "将两数合起来求和"), ("两数差", "用减法求两数差")]:
        _manually_confirm(client, family_headers, child, "数学", topic, evidence)

    worker = app.state.review_material_worker
    clock = 100.0
    calls = []
    original = worker.provider.exam_points

    async def exam_points(subject, topic, rules):
        calls.append(topic)
        if len(calls) == 1:
            raise ReviewMaterialGenerationError("rate_limited", retry_after=60)
        return await original(subject, topic, rules)

    async def process():
        nonlocal clock
        assert await worker.process_one()
        clock += 59
        assert not await worker.process_one()
        assert len(calls) == 1
        clock += 1
        assert await worker.process_one()
        assert len(set(calls)) == 2

    monkeypatch.setattr(review_material_worker, "monotonic", lambda: clock, raising=False)
    monkeypatch.setattr(worker.provider, "exam_points", exam_points)
    asyncio.run(process())


def test_today_draws_confirmed_bank_and_fills_only_unoccupied_slots(
    client, app, family_headers, child
):
    _, first_review = _manually_confirm(
        client,
        family_headers,
        child,
        "数学",
        "同分母分数",
        "分母相同，分子大的那个分数大",
    )
    _drain(app)
    _, second_review = _manually_confirm(
        client,
        family_headers,
        child,
        "英语",
        "名词复数",
        "辅音字母加 y 结尾的名词，去 y 加 ies",
    )
    day = local_date()
    with app.state.database.session_factory() as db:
        for review_id in (first_review, second_review):
            review = db.get(ReviewItem, review_id)
            review.due_date = day
            review.queue_eligible_on = day
        db.commit()
    base = f"/api/v1/children/{child['id']}"
    plan = client.get(f"{base}/dashboard", headers=family_headers).json()["review_selection"]
    assert plan["selected_count"] == 2
    assert plan["sessions"][0]["items"][0]["review_material"]["rules"]
    endpoint = f"{base}/review-worksheets/today"
    query = {"day": day.isoformat(), "plan_id": plan["plan_id"], "include_questions": True}

    def worksheet():
        response = client.get(endpoint, params=query, headers=family_headers)
        assert response.status_code == 200, response.text
        return response.json()["questions"]

    (original,) = worksheet()
    assert original["knowledge_name"] == "同分母分数"
    _drain(app)
    filled = worksheet()
    assert filled[0] == original
    assert filled[1]["knowledge_name"] == "名词复数"
    assert worksheet() == filled
    with app.state.database.session_factory() as db:
        selected = next(row for row in plan["all_items"] if row["review_id"] == first_review)
        plan_item = db.get(DailyReviewPlanItem, selected["plan_item_id"])
        plan_item.state = "removed"
        db.commit()
    assert worksheet() == filled[1:]


def test_one_daily_math_review_uses_only_confirmed_decomposition_material(
    app, client, family_headers, child, monkeypatch
):
    six_rule = "把6分成两个数，3和3合成6"
    seven_rule = "把7分成两个数，3和4合成7"
    provider = app.state.review_material_worker.provider
    original = provider.exam_points

    async def label_by_confirmed_rule(subject, topic, rules):
        points = await original(subject, topic, rules)
        return tuple(point.model_copy(update={"label": point.rule}) for point in points)

    monkeypatch.setattr(provider, "exam_points", label_by_confirmed_rule)
    six_topic, six_review = _manually_confirm(
        client, family_headers, child, "数学", "6的分解与组成", six_rule
    )
    _manually_confirm(client, family_headers, child, "数学", "7的分解与组成", seven_rule)
    _submission(client, family_headers, child, "还未确认8的分解")
    _drain(app)

    today = local_date()
    with app.state.database.session_factory.begin() as db:
        review = db.get(ReviewItem, six_review)
        review.due_date = today
        review.queue_eligible_on = today
    base = f"/api/v1/children/{child['id']}"
    dashboard = client.get(base + "/dashboard", headers=family_headers)
    assert dashboard.status_code == 200, dashboard.text
    plan = dashboard.json()["review_selection"]
    assert plan["selected_count"] == 1
    (item,) = plan["sessions"][0]["items"]
    assert {six_rule, seven_rule} <= set(item["review_material"]["rules"])
    bank = client.get(
        f"/api/v1/knowledge/{six_topic}/review-materials/questions", headers=family_headers
    )
    assert bank.status_code == 200, bank.text
    prompts = {q["prompt"] for q in bank.json()["questions"]}
    assert any("3和3合成6" in prompt for prompt in prompts)
    assert any("3和4合成7" in prompt for prompt in prompts)
    assert all("8" not in prompt for prompt in prompts)
    query = {"day": today.isoformat(), "plan_id": plan["plan_id"], "include_questions": True}
    worksheet = client.get(base + "/review-worksheets/today", params=query, headers=family_headers)
    assert worksheet.status_code == 200, worksheet.text
    (question,) = worksheet.json()["questions"]
    assert question["knowledge_name"] == "数的分与合"
    assert question["prompt"] in prompts


def test_preparation_masks_known_child_name_and_discards_returned_name(
    client, app, family_headers, child
):
    worker = app.state.review_material_worker
    baseline = worker.provider
    calls = []

    class Spy:
        async def exam_points(self, subject, topic, rules):
            calls.append(str((subject, topic, rules)))
            return await baseline.exam_points(subject, topic, rules)

        async def questions(self, subject, topic, rules, exam_point):
            calls.append(str((subject, topic, rules, exam_point)))
            return (
                GeneratedQuestion(
                    prompt=f"{child['name']}有多少朵花？",
                    answer="五朵",
                    explanation="根据题干计算",
                ),
                GeneratedQuestion(prompt="计算 3 + 2", answer="5", explanation="取两数的和"),
            )

    worker.provider = Spy()
    kid, _ = _manually_confirm(
        client,
        family_headers,
        child,
        "数学",
        f"{child['name']}的加法",
        f"{child['name']}练习将两组数量相加，联系：13800138000",
    )
    _drain(app)
    assert len(calls) == 2
    assert all(child["name"] not in call and "13800138000" not in call for call in calls)
    endpoint = f"/api/v1/knowledge/{kid}/review-materials/questions"
    (question,) = client.get(endpoint, headers=family_headers).json()["questions"]
    assert question["prompt"] == "计算 3 + 2"


def test_review_selection_seeks_by_topic_and_rotates_with_growing_bank(
    client, app, family_headers, child
):
    first, _ = _manually_confirm(
        client, family_headers, child, "数学", "连加", "按顺序把多个数相加"
    )
    other, _ = _manually_confirm(client, family_headers, child, "数学", "连减", "按顺序减去多个数")
    _drain(app)
    family, child_id = family_headers["X-Family-ID"], child["id"]
    with app.state.database.session_factory() as db:
        materials = {
            str(row.knowledge_id): row
            for row in db.scalars(select(ReviewMaterial).where(ReviewMaterial.family_id == family))
        }
        previous = db.scalar(select(ReviewQuestion).where(ReviewQuestion.knowledge_id == first))
        assert previous is not None
        recent = {first: [(str(previous.id), str(previous.exam_point_label))]}

        def question(topic, label, ordinal):
            return ReviewQuestion(
                family_id=family,
                child_id=child_id,
                knowledge_id=topic,
                material_id=materials[topic].id,
                exam_point_id=uuid4().hex,
                exam_point_key="0" * 64,
                exam_point_label=label,
                ordinal=ordinal,
                prompt="请演算",
                answer="五",
                explanation="根据题干演算",
            )

        target = question(first, "计算结果逐项检查", 1)
        db.add(target)
        db.commit()

        def measure():
            connection = db.connection()
            if connection.dialect.name == "sqlite":
                raw = connection.connection.driver_connection
                steps = 0

                def step():
                    nonlocal steps
                    steps += 1
                    return 0

                raw.set_progress_handler(step, 1)
                try:
                    result = sample_candidates(db, family, child_id, local_date(), recent)
                finally:
                    raw.set_progress_handler(None, 0)
                assert result[first].id == target.id
                return steps
            captured = []

            def capture(conn, cursor, sql, parameters, context, many):
                if " AS preference" in sql and sql.startswith("SELECT"):
                    captured.append((sql, parameters))

            event.listen(connection, "before_cursor_execute", capture)
            try:
                result = sample_candidates(db, family, child_id, local_date(), recent)
            finally:
                event.remove(connection, "before_cursor_execute", capture)
            assert result[first].id == target.id
            assert captured
            sql, params = captured[0]
            plan = connection.exec_driver_sql(f"EXPLAIN {sql}", params).mappings().all()
            assert any(row["key"] == "ix_kquestion_topic_label" for row in plan)
            return 0

        baseline = measure()
        db.add_all(question(other, "无关考点", index) for index in range(1000))
        db.add_all(question(first, previous.exam_point_label, index) for index in range(1000))
        db.commit()
        assert measure() <= baseline + 100


def test_confirmed_original_probe_checks_readability_without_returning_paths(
    client, app, family_headers, child, tmp_path
):
    submission_id = _submission(client, family_headers, child, "把两组苹果合起来数")
    response = client.post(
        f"/api/v1/submissions/{submission_id}/confirm",
        headers=family_headers,
        json={
            "manual_entry": True,
            "proposal": {
                "subject_name": "数学",
                "summary": "把两组苹果合起来数",
                "source": "人工录入",
                "knowledge_points": [{"name": "两个数量的总数"}],
            },
        },
    )
    assert response.status_code == 200
    path = tmp_path / "uploads" / "synthetic.png"
    path.parent.mkdir(exist_ok=True)
    Image.new("RGB", (3, 4), "white").save(path)
    evidence = [{"submission_id": submission_id, "media_status": "reference_only"}]
    with app.state.database.session_factory() as db:
        db.add(
            SubmissionMedia(
                submission_id=submission_id,
                path=str(path),
                content_type="image/png",
                byte_size=path.stat().st_size,
            )
        )
        db.commit()
        probe_originals(
            db, app.state.media_store, family_headers["X-Family-ID"], child["id"], evidence
        )
        assert evidence == [{"submission_id": submission_id, "media_status": "readable"}]
        path.write_bytes(b"broken")
        evidence[0]["media_status"] = "reference_only"
        probe_originals(
            db, app.state.media_store, family_headers["X-Family-ID"], child["id"], evidence
        )
        assert evidence == [{"submission_id": submission_id, "media_status": "unavailable"}]
