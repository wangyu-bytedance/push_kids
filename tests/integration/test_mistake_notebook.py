"""Real application boundary for MISTAKE-NOTEBOOK-SPEC-01."""

from push_kids.agent_processing.mistake_extraction import ExtractedItem, ExtractedSheet
from push_kids.persistence.models import LearningRecord, ReviewItem
from sqlalchemy import func, select


def subject(client, headers, child_id):
    subjects = client.get(f"/api/v1/children/{child_id}/subjects", headers=headers).json()
    for item in subjects:
        if item["name"] == "数学":
            return item["id"]
    return client.post(
        "/api/v1/subjects",
        headers=headers,
        json={"child_id": child_id, "name": "数学", "kind": "learning"},
    ).json()["id"]


def command(headers, key="mistake-001"):
    return {**headers, "Idempotency-Key": key}


def body_for(client, headers, cid, **changes):
    return {
        "subject_id": subject(client, headers, cid),
        "occurred_at": "2026-01-02T09:00:00+08:00",
        "question": "把8分成两部分，一部分是3，另一部分是几？",
        "answer": "6",
        "confirmed_wrong": True,
        **changes,
    }


def create(client, headers, cid, key="mistake-001", **changes):
    r = client.post(
        f"/api/v1/children/{cid}/mistakes",
        headers=command(headers, key),
        json=body_for(client, headers, cid, **changes),
    )
    assert r.status_code == 201, r.text
    return r.json()


def test_manual_is_separate_idempotent_and_does_not_grade(app, client, family_headers, child):
    cid = child["id"]
    item = create(client, family_headers, cid)
    assert item["answer"] == "6" and item["reference_answer"] is None
    assert item["reason"] is None
    assert create(client, family_headers, cid) == item
    assert create(client, family_headers, cid, "second-key")["id"] == item["id"]
    path = f"/api/v1/children/{cid}/mistakes"
    listing = client.get(path, headers=family_headers).json()
    assert listing["total"] == 1 and listing["items"][0]["attempt_count"] == 1
    with app.state.database.session_factory() as db:
        for model in [LearningRecord, ReviewItem]:
            assert db.scalar(select(func.count()).select_from(model)) == 0
    assert (
        client.post(
            path,
            headers=command(family_headers),
            json=body_for(client, family_headers, cid, answer="5"),
        ).status_code
        == 409
    )
    assert (
        client.post(
            path,
            headers=command(family_headers, "not-wrong"),
            json=body_for(client, family_headers, cid, confirmed_wrong=False),
        ).status_code
        == 422
    )


def test_manual_attempt_cursor_revision_delete_and_scope(client, family_headers, child):
    h = family_headers
    cid = child["id"]
    q = create(client, h, cid, question="请读图，找出平行线。")
    url = "/api/v1/mistakes/" + q["id"]
    assert client.get(url, headers={"X-Family-ID": "another-family"}).status_code == 404
    assert client.get(url, headers=h).json()["state"] == "unclassified"
    newer = create(client, h, cid, "another-question", question="圈出下面的平行线。")
    assert newer["id"] != q["id"]
    path = f"/api/v1/children/{cid}/mistakes"
    first = client.get(path + "?limit=1", headers=h).json()
    assert first["total"] == 2 and first["next_cursor"]
    second = client.get(path, headers=h, params={"limit": 1, "cursor": first["next_cursor"]}).json()
    assert second["items"][0]["id"] != first["items"][0]["id"]
    payload = {"expected_revision": q["revision"], "note": "明天核对图示"}
    saved = client.patch(url, json=payload, headers=command(h, "update-0001"))
    assert saved.status_code == 200, saved.text
    assert client.patch(url, json=payload, headers=command(h, "update-0002")).status_code == 409
    assert client.get(path, headers=h, params={"cursor": first["next_cursor"]}).status_code in (
        400,
        409,
    )
    attempt = body_for(
        client, h, cid, question=q["question"], answer="第二次", record_another_event=True
    )
    for _ in range(2):
        r = client.post(url + "/attempts", json=attempt, headers=command(h, "next-attempt"))
        assert r.status_code == 201, r.text
    assert client.get(url + "/attempts", headers=h).json()["total"] == 2
    assert client.get(path, headers=h).json()["total"] == 2
    for _ in range(2):
        assert (
            client.delete(url + "?confirmed=true", headers=command(h, "delete-mistake")).status_code
            == 204
        )
    assert client.get(url, headers=h).status_code == 404
    assert client.get(path, headers=h).json()["total"] == 1


def test_parent_learning_is_separate_and_survives_removal(app, client, family_headers, child):
    h = family_headers
    q = create(client, h, child["id"], question="8的分与合：8可以分成3和几？")
    assert q["links"], q
    link = q["links"][0]
    path = "/api/v1/mistakes/" + q["id"]
    body = {
        "attempt_id": q["attempt_id"],
        "concept_ids": [link["concept_id"]],
        "expected_revision": q["revision"],
        "confirmed": True,
        "occurred_at": "2026-01-03T10:00:00+08:00",
    }
    for key in ["first-learning", "first-learning", "same-learning-day"]:
        r = client.post(path + "/learning-command", headers=command(h, key), json=body)
        assert r.status_code == 200, r.text
    assert client.delete(path + "?confirmed=true", headers=h).status_code == 204
    with app.state.database.session_factory() as db:
        for model in [LearningRecord, ReviewItem]:
            assert db.scalar(select(func.count()).select_from(model)) == 1


def photo(client, h, cid, key="photo-key", count=1):
    path = f"/api/v1/children/{cid}/mistake-inputs"
    draft = client.post(
        path,
        headers=command(h, key),
        json={
            "expected_media_count": count,
            "subject_id": subject(client, h, cid),
            "occurred_at": "2026-01-02T09:00:00+08:00",
        },
    )
    assert draft.status_code == 201, draft.text
    sid = draft.json()["id"]
    for n in range(count):
        r = client.post(
            f"/api/v1/submissions/{sid}/media",
            headers=h,
            files={"file": ("sample.jpg", b"\xff\xd8\xff" + bytes([n]), "image/jpeg")},
        )
        assert r.status_code == 200, r.text
    assert client.get(f"/api/v1/submissions/{sid}", headers=h).status_code == 404
    return f"/api/v1/mistake-inputs/{sid}"


def sheet(*changes):
    return ExtractedSheet(
        items=[
            ExtractedItem(
                **{
                    "number": str(i + 1),
                    "pages": [1],
                    "stem": "8的分与合：8可以分成3和几？",
                    "mark": "×",
                    "answer": "6",
                    "diagram": None,
                    "reference_answer": None,
                    "complete": True,
                    **data,
                }
            )
            for i, data in enumerate(changes)
        ],
        more=False,
    )


def run_due(worker):
    # Both deletion and analysis use DATETIME, rounded to seconds by MySQL 5.7.
    from time import sleep

    for _ in range(25):
        if worker.process_one():
            return
        sleep(0.05)
    raise AssertionError("任务没有在截止时间内领取")


def saved_evidence(app, qid):
    import json

    from push_kids.mistakes.models import MistakeKnowledgeLink

    with app.state.database.session_factory() as db:
        raw = db.scalar(
            select(MistakeKnowledgeLink.target_json)
            .where(MistakeKnowledgeLink.question_id == qid)
            .limit(1)
        )
        return {(f["source"], f["image_index"]) for f in json.loads(raw)["evidence"]}


def run_sheet(app, client, h, url, extraction, key="recognize-01", **params):
    app.state.worker.mistake_extractor = lambda paths, scope: extraction
    body = {"mode": "marked", "input_revision": 1, **params}
    call = client.post(url + "/recognize", headers=command(h, key), json=body)
    assert call.status_code == 200, call.text
    if call.json()["phase"] == "processing":
        run_due(app.state.worker)
    r = client.get(url, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def test_marked_sheet_scope_supplement_and_private_preview(app, client, family_headers, child):
    h = family_headers
    cid = child["id"]
    url = photo(client, h, cid, count=2)
    first = run_sheet(app, client, h, url, sheet({"mark": None}))
    assert first["phase"] == "needs_selection" and not first["saved_ids"], first
    region = {"item": "1", "media_id": "foreign", "box": [0.1, 0.1, 0.6, 0.5]}
    for bad in (region, {**region, "media_id": first["media_ids"][0], "box": [0.3, 0.6, 1, 1]}):
        call = client.post(
            url + "/recognize",
            headers=command(h, "bad-region"),
            json={"mode": "regions", "regions": [bad], "input_revision": 2},
        )
        assert call.status_code == 422, call.text
    regions = [{**region, "media_id": m} for m in first["media_ids"]]
    result = run_sheet(
        app,
        client,
        h,
        url,
        sheet({"pages": [1, 2], "mark": None, "diagram": "两行圆点"}, {}),
        "region-accept",
        mode="regions",
        input_revision=2,
        regions=regions,
    )
    assert result["phase"] == "saved" and len(result["saved_ids"]) == 1, result
    path = "/api/v1/mistakes/" + result["saved_ids"][0]
    q = client.get(path, headers=h).json()
    assert len(q["sources"]) == 2 and q["basis"] == "regions" and q["mark"] is None
    assert q["diagram"] == "两行圆点" and q["links"]
    assert saved_evidence(app, q["id"]) == {("image", 1), ("image", 2)}
    edit = client.patch(
        path,
        headers=command(h, "parent-classifies"),
        json={"expected_revision": q["revision"], "evidence": [q["question"]]},
    )
    assert edit.status_code == 200, edit.text
    assert saved_evidence(app, q["id"]) == {("parent_text", None)}
    src = q["sources"][0]
    assert src["region"] == region["box"]
    preview = "/api/v1/mistake-sources/" + src["id"] + "/preview?child_id="
    assert client.get(preview + cid, headers={"X-Family-ID": "other"}).status_code == 404
    assert client.get(preview + "other", headers=h).status_code == 404
    cap = client.get(preview + cid, headers=h)
    assert cap.headers["cache-control"] == "no-store"
    local = "/api/v1" + cap.json()["download_path"]
    assert client.get(local, headers=h).content.startswith(b"\xff\xd8\xff")
    assert client.delete(path + "?confirmed=true", headers=h).status_code == 204
    assert client.get(local, headers=h).status_code == 404
    assert not client.get(url, headers=h).json()["saved_ids"]
    assert not list(app.state.settings.media_root.rglob("*.jpg"))


def test_partial_retry_and_duplicate_photo(app, client, family_headers, child):
    h = family_headers
    cid = child["id"]
    url = photo(client, h, cid)
    result = run_sheet(
        app, client, h, url, sheet({}, {"stem": None, "complete": False}, {"mark": None})
    )
    assert (
        result["phase"] == "partial"
        and result["pending"] == ["2"]
        and len(result["saved_ids"]) == 1
    ), result
    result2 = run_sheet(
        app,
        client,
        h,
        url,
        sheet({}, {"stem": "第二题"}),
        "partial-002",
        mode="numbers",
        numbers=["1", "2"],
        input_revision=2,
    )
    assert result2["phase"] == "saved" and len(result2["saved_ids"]) == 2, result2
    duplicate = photo(client, h, cid, "repeat-file")
    again = client.post(
        duplicate + "/recognize",
        headers=command(h, "repeat-photo"),
        json={"input_revision": 1, "mode": "marked"},
    )
    assert again.status_code == 200 and set(again.json()["saved_ids"]) == set(
        result2["saved_ids"]
    ), again.text
    path = f"/api/v1/children/{cid}/mistakes"
    assert client.get(path, headers=h).json()["total"] == 2
    with app.state.database.session_factory() as db:
        for model in (LearningRecord, ReviewItem):
            assert not db.scalar(select(func.count()).select_from(model))


def test_cancel_during_extraction_and_manual_photo(app, client, family_headers, child):
    h = family_headers
    cid = child["id"]
    url = photo(client, h, cid)

    def delayed(paths, scope):
        assert "checks" not in scope and not set(scope) & {"child_id", "family_id"}
        assert client.post(url + "/cancel", headers=h).json()["phase"] == "cancelled"
        return sheet({})

    app.state.worker.mistake_extractor = delayed
    assert (
        client.post(
            url + "/recognize", headers=command(h), json={"mode": "marked", "input_revision": 1}
        ).status_code
        == 200
    )
    assert app.state.worker.process_one()
    assert client.get(url, headers=h).json()["phase"] == "cancelled"
    path = f"/api/v1/children/{cid}/mistakes"
    assert client.get(path, headers=h).json()["total"] == 0
    second = photo(client, h, cid, "manual-picture")
    missing = client.post(
        second + "/recognize",
        headers=command(h, "all-unguarded"),
        json={"mode": "all", "input_revision": 1},
    )
    assert missing.status_code == 422
    q = run_sheet(
        app, client, h, second, None, "manual-no-model", mode="manual", confirmed_all=True
    )
    assert len(q["saved_ids"]) == 1 and not app.state.worker.process_one()
    assert client.get(path, headers=h).json()["total"] == 1


def test_viewer_archived_and_parent_learning_guards(app, client):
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
    q = create(client, h, cid, question="请读图，找出平行线。")
    path = "/api/v1/mistakes/" + q["id"]
    viewer = _actor("grandparent-b")
    assert client.get(path, headers=viewer).status_code == 200
    assert client.delete(path + "?confirmed=true", headers=viewer).status_code == 403
    assert (
        client.patch(
            path, headers=command(viewer), json={"expected_revision": 1, "answer": "2"}
        ).status_code
        == 403
    )
    learn = {
        "expected_revision": 1,
        "confirmed": True,
        "attempt_id": q["attempt_id"],
        "concept_ids": ["other"],
        "occurred_at": "2026-01-04T10:00:00+08:00",
    }
    assert (
        client.post(path + "/learning-command", headers=command(h), json=learn).status_code == 409
    )
    with app.state.database.session_factory.begin() as db:
        db.get(Child, cid).active = False
    assert (
        client.patch(
            path, headers=command(h), json={"expected_revision": 1, "answer": "2"}
        ).status_code
        == 409
    )


def test_child_and_family_erasure_covers_real_media(app, client):
    from push_kids.mistakes.models import (
        MistakeAttempt,
        MistakeInput,
        MistakeQuestion,
        MistakeSaveReceipt,
        MistakeSource,
    )

    from tests.integration.test_data_deletion import _actor, _child, _family

    h = _actor("notebook-erasure")
    family = _family(client, "notebook-erasure")["family"]["id"]
    ids = []
    for i in range(2):
        cid = _child(client, "notebook-erasure", f"学生{i}")["id"]
        ids.append(cid)
        url = photo(client, h, cid, key=f"photo-child-{i}")
        assert run_sheet(app, client, h, url, sheet({}), key=f"save-child-{i}")["saved_ids"]
    for i, (path, name) in enumerate(
        [(f"/api/v1/children/{ids[0]}", "学生0"), ("/api/v1/families/current", "小芽的家")]
    ):
        response = client.post(
            path + "/deletion-requests",
            headers=command(h, f"deletion-{i}"),
            json={"confirmation_name": name},
        )
        assert response.is_success, response.text
        run_due(app.state.deletion_worker)
        with app.state.database.session_factory() as db:
            for model in (
                MistakeInput,
                MistakeQuestion,
                MistakeAttempt,
                MistakeSource,
                MistakeSaveReceipt,
            ):
                assert not db.scalar(
                    select(model.id)
                    .where(model.family_id == family, model.child_id == ids[i])
                    .limit(1)
                ), model.__name__
        assert len(list(app.state.settings.media_root.rglob("*.jpg"))) == 1 - i


def test_bounded_50k_notebook_scale_and_index(app, client, family_headers, child):
    import tracemalloc

    from push_kids.mistakes.models import MistakeAttempt, MistakeQuestion
    from push_kids.platform.time import utcnow
    from sqlalchemy import event, insert

    dbm = app.state.database
    family = family_headers["X-Family-ID"]
    cid = child["id"]
    sid = subject(client, family_headers, cid)
    now = utcnow().replace(microsecond=0)
    common = dict(family_id=family, child_id=cid, occurred_at=now)
    with dbm.session_factory.begin() as db:
        for offset in range(0, 50000, 500):
            rows = [
                dict(
                    **common,
                    id=f"q{i:08}",
                    subject_id=sid,
                    subject_name="数学",
                    question="测" * (8000 if i >= 49940 else 10),
                    stem_hash="e" * 64,
                    attempt_count=2,
                    latest_id=f"a{i:08}",
                )
                for i in range(offset, offset + 500)
            ]
            db.execute(insert(MistakeQuestion), rows)
            db.execute(
                insert(MistakeAttempt),
                [
                    dict(
                        **common,
                        id=f"{prefix}{i:08}",
                        question_id=f"q{i:08}",
                        input_id=f"i{i:08}",
                        input_revision=1,
                        source_item_key=prefix,
                        basis="parent",
                    )
                    for i in range(offset, offset + 500)
                    for prefix in "ab"
                ],
            )
    calls = []

    def observe(conn, cursor, statement, params, ctx, many):
        if statement.lstrip().upper().startswith("SELECT"):
            calls.append((statement, params))

    event.listen(dbm.engine, "before_cursor_execute", observe)
    tracemalloc.start()
    try:
        url = f"/api/v1/children/{cid}/mistakes"
        r = client.get(url, headers=family_headers, params={"limit": 50, "subject": sid})
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
        event.remove(dbm.engine, "before_cursor_execute", observe)
    payload = r.json()
    assert r.status_code == 200 and payload["total"] == 50000 and len(payload["items"]) == 50
    assert max(len(x["question"]) for x in payload["items"]) <= 300
    assert len(r.content) <= 256 * 1024 and len(calls) <= 10 and peak < 16 * 1024 * 1024
    stmt, params = next(
        (sql, p) for sql, p in calls if "FROM mistake_questions" in sql and "ORDER BY" in sql
    )
    mysql = dbm.engine.dialect.name == "mysql"
    with dbm.engine.connect() as conn:
        plan = (
            conn.exec_driver_sql(("EXPLAIN " if mysql else "EXPLAIN QUERY PLAN ") + stmt, params)
            .mappings()
            .all()
        )
    print("M08", dbm.engine.dialect.name, len(calls), len(r.content), peak, plan)
    assert "ix_mistake_subject" in str(plan)
    if mysql:
        assert plan[0]["key"] == "ix_mistake_subject" and "filesort" not in str(plan[0]["Extra"])
    else:
        assert "TEMP B-TREE" not in str(plan)
    page = client.get(
        url, headers=family_headers, params={"subject": sid, "cursor": payload["next_cursor"]}
    ).json()
    assert page["total"] == 50000 and len(page["items"]) == 20
    assert not {x["id"] for x in payload["items"]} & {x["id"] for x in page["items"]}


def test_shared_source_lives_until_last_question_and_partial_replay(
    app, client, family_headers, child
):
    h = family_headers
    cid = child["id"]
    url = photo(client, h, cid, count=2)
    r = run_sheet(
        app, client, h, url, sheet({}, {"stem": "题目二"}, {"pages": [2]}, {"complete": False})
    )
    assert len(r["saved_ids"]) == 3 and r["phase"] == "partial"
    repeated = photo(client, h, cid, key="partial-repeat", count=2)
    replay = client.post(
        repeated + "/recognize",
        headers=command(h, "repeat-partial-recognition"),
        json={"mode": "marked", "input_revision": 1},
    )
    assert replay.json()["saved_ids"] == r["saved_ids"]
    for qid, expected in zip(r["saved_ids"], [2, 1, 0], strict=True):
        assert client.delete(f"/api/v1/mistakes/{qid}?confirmed=true", headers=h).status_code == 204
        assert len(list(app.state.settings.media_root.rglob("*.jpg"))) == expected


def test_existing_learning_surfaces_and_photo_evidence(app, client, family_headers, child):
    import json

    from push_kids.mistakes.models import MistakeKnowledgeLink

    cid = child["id"]
    h = family_headers
    url = photo(client, h, cid)
    base = f"/api/v1/children/{cid}"

    def check():
        dashboard = client.get(base + "/dashboard", headers=h).json()
        assert not any(
            dashboard[k] for k in ("pending_confirmation_count", "analyzing_count", "failed_count")
        )
        assert client.get("/api/v1/submissions", params={"child_id": cid}, headers=h).json() == []
        for view in ("confirmed", "pending"):
            page = client.get(base + "/history", params={"view": view}, headers=h)
            assert page.status_code == 200, page.text
            assert not page.json()["items"]

    check()
    saved = run_sheet(app, client, h, url, sheet({"mark": None}), mode="all", confirmed_all=True)
    check()
    qid = saved["saved_ids"][0]
    with app.state.database.session_factory() as db:
        payload = db.scalar(
            select(MistakeKnowledgeLink.target_json)
            .where(MistakeKnowledgeLink.question_id == qid)
            .limit(1)
        )
        fragment = json.loads(payload)["evidence"][0]
        assert fragment["source"] == "image" and fragment["image_index"] == 1
    concept = client.get(base + "/mistake-concepts", headers=h).json()["items"][0]["id"]
    result = client.get(
        base + "/mistakes", params={"concept": concept, "state": "pending"}, headers=h
    ).json()
    assert result["total"] == 1 and result["items"][0]["id"] == qid


def test_photo_learning_keeps_only_independent_confirmed_evidence(
    app, client, family_headers, child
):
    from push_kids.knowledge.identity_models import KnowledgeObservedEvidence
    from push_kids.persistence.models import LearningSubmission, SubmissionMedia

    h = family_headers
    url = photo(client, h, child["id"], count=2)
    row = run_sheet(
        app,
        client,
        h,
        url,
        sheet({"pages": [1, 2], "stem": "8的分与合：独有题干，8可以分成3和几？"}),
    )
    qid = row["saved_ids"][0]
    path = f"/api/v1/mistakes/{qid}"
    q = client.get(path, headers=h).json()
    body = {
        "attempt_id": q["attempt_id"],
        "concept_ids": [q["links"][0]["concept_id"]],
        "expected_revision": q["revision"],
        "confirmed": True,
        "occurred_at": "2026-01-03T10:00:00+08:00",
    }
    ids = set()
    for key in ["photo-confirm", "photo-confirm", "new-key-same-day"]:
        r = client.post(path + "/learning-command", headers=command(h, key), json=body)
        assert r.status_code == 200, r.text
        ids.add(r.json()["learning_record_id"])
    assert len(ids) == 1
    assert saved_evidence(app, qid) == {("image", 1), ("image", 2)}

    def check():
        with app.state.database.session_factory() as db:
            record = db.scalars(select(LearningRecord)).one()
            assert record.id in ids
            formal = db.get(LearningSubmission, record.submission_id)
            assert formal.source == "manual"
            assert not db.scalar(
                select(SubmissionMedia.id).where(SubmissionMedia.submission_id == formal.id)
            )
            evidence = db.scalars(select(KnowledgeObservedEvidence)).all()
            assert {(e.source, e.image_index) for e in evidence} == {("parent_text", None)}
            assert len(evidence) == len({e.point_id for e in evidence}) == 2
            assert all(e.detail in formal.input_text for e in evidence)
            assert "8的分与合" in formal.input_text and "独有题干" not in formal.input_text
            assert db.scalar(select(func.count()).select_from(ReviewItem)) == 1
            return {(e.id, e.fragment_key, e.detail) for e in evidence}

    before = check()
    assert client.delete(path + "?confirmed=true", headers=h).status_code == 204
    assert not list(app.state.settings.media_root.rglob("*.jpg"))
    assert check() == before
