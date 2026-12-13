"""Synthetic material round trips with real SQL, submission and job constraints."""

from datetime import timedelta

import pytest
from push_kids.agent_processing.question_extraction import QuestionLocator
from push_kids.material_analysis import service
from push_kids.material_analysis.contracts import ActorScope, InputBinding, LocateBinding
from push_kids.material_analysis.models import MaterialQuestion, MaterialRun, MaterialSource
from push_kids.material_analysis.queries import InvalidCursor, MaterialReader, StaleRevision
from push_kids.persistence.models import (
    AgentJob,
    LearningRecord,
    LearningSubmission,
    ReviewFeedback,
    Subject,
)
from push_kids.platform.context import RequestContext
from push_kids.platform.errors import NotFoundError
from push_kids.platform.time import utcnow
from sqlalchemy import event, func, select


@pytest.fixture
def material(app, child, family_headers):
    family = family_headers["X-Family-ID"]
    cid = child["id"]
    ctx = RequestContext(family, None, None, None)
    tenant = dict(family_id=family, child_id=cid)
    with app.state.database.session_factory() as db:
        sub = LearningSubmission(
            **tenant,
            intake_actor="local",
            input_text="读字3+1cat",
            occurred_at=utcnow(),
            source="manual",
            state="queued",
        )
        db.add(sub)
        db.flush()
        subjects = {}
        for name in ("语文", "数学", "英语"):
            subject = db.scalar(
                select(Subject).where(
                    Subject.family_id == family, Subject.child_id == cid, Subject.name == name
                )
            )
            if not subject:
                subject = Subject(**tenant, name=name)
                db.add(subject)
                db.flush()
            subjects[name] = subject.id
        source = InputBinding(
            batch_id=sub.id,
            revision=1,
            actor=ActorScope(**tenant, actor_id="local"),
            proposal_revision=0,
            occurred_at=sub.occurred_at,
            created_at=sub.created_at,
            kind="learning",
            authorization="manual_confirm",
            digest="a" * 64,
        )
        service.freeze_input(db, source, [], text=sub.input_text)
        adapter = QuestionLocator(
            source,
            LocateBinding(
                batch_id=sub.id,
                revision=1,
                skill="identify-knowledge",
                stage="locate",
                schema_version="edu.2",
                prompt_sha="a" * 64,
                schema_sha="b" * 64,
                shard=1,
                page_keys=["text-1"],
                selection_digest="c" * 64,
            ),
            [],
            sub.input_text,
            selection_digest="c" * 64,
            subjects=subjects,
        )
        lease = utcnow() + timedelta(minutes=5)
        sub.state = "analyzing"
        job = AgentJob(
            family_id=family, submission_id=sub.id, state="running", attempts=1, lease_until=lease
        )
        db.add(job)
        db.flush()
        params = dict(job_id=job.id, attempt=1, lease=lease, shard=1, fingerprint="b" * 64)
        db.commit()
        yield db, ctx, source, adapter, params


def node(adapter, i, parent=None):
    subject, start, end, quote = [
        ("语文", 0, 2, "读字"),
        ("数学", 2, 5, "3+1"),
        ("英语", 5, 8, "cat"),
    ][(i - 1) % 3]
    return adapter.locate(
        order=i,
        locator="1",
        statement=quote,
        subject=subject,
        status="readable",
        parent=parent,
        fragments=[dict(page_key="text-1", role="stem", start=start, end=end, quote=quote)],
    )


def reserve(db, source, params, cost=10):
    return service.reserve_shard(
        db, source, **params, input_tokens=50, output_tokens=50, cost_fen=cost, elapsed_ms=1000
    )


def publish(db, source, params, nodes):
    assert reserve(db, source, params)
    db.commit()
    assert service.publish_shard(db, source, **params, nodes=nodes)
    db.commit()


def test_repeated_numbers_scope_and_bounded_pages(material):
    db, ctx, s, a, params = material
    parent = node(a, 1)
    nodes = [parent, node(a, 2, parent)] + [node(a, i) for i in range(3, 21)]
    publish(db, s, params, nodes)
    publish(db, s, dict(params, shard=2, fingerprint="d" * 64), [node(a, 21)])
    statements = []

    def observe(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().startswith("SELECT"):
            statements.append(statement)

    engine = db.get_bind()
    event.listen(engine, "before_cursor_execute", observe)
    try:
        reader = MaterialReader(db, ctx, s.actor.child_id, s.batch_id, 1)
        page = reader.questions()
    finally:
        event.remove(engine, "before_cursor_execute", observe)
    assert 1 <= len(statements) <= 8
    assert len(page.items) == 20 and page.next_cursor
    assert [q.display_locator for q in page.items] == ["1"] * 20
    assert len({q.subject_id for q in page.items[:3]}) == 3
    assert len({q.question_id for q in page.items}) == 20
    assert page.items[1].parent_question_id == parent[0].question_id
    assert reader.question(nodes[1][0].question_id).shared_source_ids == [parent[1][0].source_id]
    assert reader.sources(page.items[1].question_id).items[0].quote == "3+1"
    tail = reader.questions(cursor=page.next_cursor)
    assert len(tail.items) == 1 and tail.items[0].reading_order == 21 and not tail.next_cursor
    assert len(reader.questions(limit=50).items) == 21
    with pytest.raises(InvalidCursor):
        reader.questions(cursor=page.next_cursor, subject_id=page.items[0].subject_id)
    with pytest.raises(NotFoundError):
        MaterialReader(db, ctx, "other", s.batch_id, 1)
    with pytest.raises(NotFoundError):
        MaterialReader(
            db, RequestContext("other", None, None, None), s.actor.child_id, s.batch_id, 1
        )
    with pytest.raises(StaleRevision):
        MaterialReader(db, ctx, s.actor.child_id, s.batch_id, 2)
    assert not reserve(db, s, params)
    assert db.scalar(select(func.count()).select_from(MaterialSource)) == 21
    for table in (LearningRecord, ReviewFeedback):
        assert db.scalar(select(func.count()).select_from(table)) == 0


@pytest.mark.parametrize("reason", ["cancel", "reclaimed", "version", "scope", "expired"])
def test_late_write_does_not_change_sources(material, reason):
    db, ctx, s, a, params = material
    assert reserve(db, s, params)
    job = db.get(AgentJob, params["job_id"])
    if reason == "cancel":
        job.state = "cancelled"
    elif reason == "reclaimed":
        job.attempts = 2
    elif reason == "version":
        s = s.model_copy(update={"revision": 2})
    elif reason == "scope":
        s = s.model_copy(update={"actor": s.actor.model_copy(update={"child_id": "foreign"})})
    else:
        job.lease_until = params["lease"] = utcnow() - timedelta(seconds=5)
    db.commit()
    with pytest.raises((StaleRevision, NotFoundError)):
        service.publish_shard(db, s, **params, nodes=[node(a, 1)])
    db.rollback()
    assert db.scalar(select(func.count()).select_from(MaterialQuestion)) == 0
    assert db.scalar(select(func.count()).select_from(MaterialSource)) == 0


def test_caps_and_optimistic_decisions(material):
    db, ctx, s, a, params = material
    row = node(a, 1)
    assert reserve(db, s, params, 300)
    db.commit()
    service.publish_shard(db, s, **params, nodes=[row])
    db.commit()
    with pytest.raises(ValueError, match="budget_exhausted"):
        reserve(db, s, dict(params, shard=2))
    db.rollback()
    assert db.scalar(select(func.count()).select_from(MaterialRun)) == 1
    args = (db, s.actor, s.batch_id, 1)
    input_id, revision, items = service.get_evidence(*args, [row[0].question_id], lock=True)
    assert input_id and revision == 0 and items[row[0].question_id][1] == row
    assert service.advance_decision(*args, expected_decision_revision=0) == 1
    db.commit()
    with pytest.raises(StaleRevision):
        service.advance_decision(*args, expected_decision_revision=0)
    db.rollback()
    assert service.get_evidence(*args, [row[0].question_id])[1] == 1


def test_decision_invalidates_previous_cancel_view(material):
    db, _, s, a, params = material
    publish(db, s, params, [node(a, 1)])
    args = db, s.actor, s.batch_id, 1
    assert service.advance_decision(*args, expected_decision_revision=0) == 1
    db.commit()
    _, view = service.batch_snapshot(*args)
    assert (view.decision_revision, view.cancel_revision) == (1, 1)
    with pytest.raises(StaleRevision):
        service.bump_cancel(*args, expected_cancel_revision=0)
    db.rollback()
    assert service.bump_cancel(*args, expected_cancel_revision=1) == 2
    db.rollback()
    assert service.batch_snapshot(*args)[1].cancel_revision == 1
    assert "cancel_revision" not in service.current_batch(*args)[1].model_dump()


def test_batch_counts_and_source_scope(material):
    db, _, s, a, params = material
    parent = node(a, 1)
    child = node(a, 2, parent)
    publish(db, s, params, [parent, child])
    args = db, s.actor, s.batch_id, 1
    iid, batch = service.current_batch(*args, lock=True, counts=lambda db, iid: (4, 3))
    assert (batch.question_count, batch.shared_parent_count, batch.processed_units) == (2, 1, 1)
    assert (batch.target_count, batch.remaining) == (4, 3)
    sid = child[1][0].source_id
    qid = child[0].question_id
    data = service.source_owners(*args, [sid], lock=True)
    assert data == {sid: (qid, service.get_evidence(*args, [qid])[2][qid][0], 2)}
    history = service.learning_history_sources(
        db, s.actor, input_id=iid, sources=[(sid, data[sid][1])]
    )
    assert history == {sid: (qid, 1, 1)}
    with pytest.raises(NotFoundError):
        service.learning_history_sources(db, s.actor, input_id=iid, sources=[(sid, "alien")])
    with pytest.raises(NotFoundError):
        service.source_owners(*args, [sid, "alien"])
    with pytest.raises(NotFoundError):
        service.historical_evidence(
            *args, input_id=iid, question_id=qid, question_row_id=data[sid][1]
        )
    with pytest.raises(ValueError):
        service.source_owners(*args, [sid, sid])


def test_edit_rollback_replay_and_immutable_old_revision(material):
    from push_kids.material_analysis.contracts import QuestionEdit
    from push_kids.material_analysis.edits import edit_question
    from push_kids.persistence.education_operations import Operations
    from push_kids.platform.errors import ConflictError

    db, ctx, s, a, params = material
    first = node(a, 1)
    publish(db, s, params, [first])
    assert service.seal_location(db, s, **claim(params), fingerprints=[params["fingerprint"]])
    db.get(AgentJob, params["job_id"]).state = "succeeded"
    service.active_input(db, s.actor, s.batch_id).phase = "ready"
    db.commit()
    registry = Operations({"editQuestion"})
    calls = []
    invalidated = []
    original = service.active_input(db, s.actor, s.batch_id).id

    def apply(change, fail=False):
        def invalidate(conn, actor, bid, old, new):
            assert conn is db and actor == s.actor and bid == s.batch_id
            if fail:
                raise RuntimeError("downstream")
            calls.append((old, new))

        body = QuestionEdit.model_validate(
            dict(expected_revision=1, change={"action": "correct_statement", "statement": change})
        )
        return edit_question(
            db,
            ctx,
            s.actor.child_id,
            s.batch_id,
            first[0].question_id,
            "correct-01",
            body,
            registry=registry,
            invalidate=invalidate,
            cancel_learning=lambda *args, **kwargs: invalidated.append((args, kwargs)),
        )

    with pytest.raises(RuntimeError, match="downstream"):
        apply("读词", True)
    db.rollback()
    assert service.current_batch(db, s.actor, s.batch_id)[1].revision == 1
    assert db.scalar(select(func.count()).select_from(MaterialQuestion)) == 1
    db.rollback()
    result = apply("读词")
    assert result.revision == 2 and result.phase == "queued"
    with pytest.raises(StaleRevision):
        service.independent_units(db, s.actor, s.batch_id, 2)
    assert apply("读词") == result and calls == [(1, 2)]
    assert invalidated == [((db, s.actor, original, 0), {"batch_id": s.batch_id})] * 2
    with pytest.raises(ConflictError):
        apply("其他")
    db.rollback()
    assert db.scalar(select(func.count()).select_from(MaterialQuestion)) == 2
    qid = first[0].question_id
    detail, refs, _ = service.get_evidence(db, s.actor, s.batch_id, 2, [qid])[2][qid][1]
    assert detail.statement == "读词" and refs[1].role == "parent_edit"
    assert refs[0].source_id != first[1][0].source_id
    with pytest.raises(StaleRevision):
        service.get_evidence(db, s.actor, s.batch_id, 1, [qid])


def finish(db, s, params, **kw):
    claim = {k: params[k] for k in ("attempt", "job_id", "lease")}
    return service.finish_analysis(db, s, **claim, expected_cancel_revision=0, **kw)


def test_partial_keeps_readable_unreadable_missing_and_notice_separate(material):
    db, ctx, s, a, params = material
    nodes = [node(a, 1)]
    for status in ["unreadable", "missing_material", "no_learning_target"]:
        nodes.append(
            a.locate(
                order=len(nodes) + 1,
                locator=None,
                statement=None,
                subject=None,
                status=status,
                parent=None,
                fragments=[],
            )
        )
    nodes.append(node(a, 5))
    publish(db, s, params, nodes)
    assert finish(db, s, params) == "partial"
    db.commit()
    result = MaterialReader(db, ctx, s.actor.child_id, s.batch_id, 1).questions()
    assert [q.issue for q in result.items] == [
        None,
        "unreadable",
        "missing_material",
        "no_learning_target",
        None,
    ]
    batch = service.batch_snapshot(db, s.actor, s.batch_id, counts=lambda db, i: (2, 2))[1]
    assert (batch.proposal_revision, batch.cancel_revision, batch.processed_units) == (1, 1, 4)
    with pytest.raises(StaleRevision):
        finish(db, s, params)


def test_failed_shard_recovery_skips_successful_work(material):
    db, _, s, a, p = material
    publish(db, s, p, [node(a, 1)])
    second = dict(p, shard=2, fingerprint="d" * 64)
    assert reserve(db, s, second)
    db.commit()
    with pytest.raises(StaleRevision):
        finish(db, s, p)
    db.rollback()
    service.fail_shard(db, s, **second, issue="provider_timeout")
    job = db.get(AgentJob, p["job_id"])
    second["attempt"] = p["attempt"] = job.attempts = 2
    second["lease"] = p["lease"] = job.lease_until = utcnow() + timedelta(minutes=5)
    db.commit()
    assert not reserve(db, s, p)
    publish(db, s, second, [node(a, 2)])
    assert finish(db, s, p) == "ready"
    db.commit()
    assert db.scalar(select(func.sum(MaterialRun.model_calls))) == 3
    assert db.scalar(select(func.count()).select_from(MaterialQuestion)) == 2


def test_question_http_routes_response_scope_and_body(material, app, family_headers):
    from fastapi import FastAPI
    from fastapi.responses import JSONResponse
    from fastapi.testclient import TestClient
    from push_kids.material_analysis.router import build_router
    from push_kids.platform.errors import AppError

    server = FastAPI()
    server.state = app.state
    server.include_router(build_router(enabled=lambda request: True), prefix="/api/v1")

    @server.exception_handler(AppError)
    async def handle(_, exc):
        return JSONResponse(status_code=exc.status_code, content={"code": exc.code})

    db, _, s, a, p = material
    first = node(a, 1)
    publish(db, s, p, [first])
    url = f"/api/v1/children/{s.actor.child_id}/education/batches/{s.batch_id}/questions"
    qid = first[0].question_id
    headers = {**family_headers, "X-Client-Capabilities": "education-2"}
    with TestClient(server, headers=headers) as client:
        result = client.get(url + "?revision=1")
        assert result.status_code == 200 and len(result.content) <= 65536
        assert result.json()["data"]["items"][0]["question_id"] == qid
        assert (
            client.get(url + f"/{qid}/sources?revision=1").json()["data"]["items"][0]["quote"]
            == "读字"
        )
        assert client.get(url + "?revision=1&revision=2").status_code == 422
        assert client.get(url + "?revision=1", headers={"X-Family-ID": "other"}).status_code == 404
        assert (
            client.get(url + "?revision=1", headers={"X-Client-Capabilities": "other"}).status_code
            == 409
        )
        key = {"Idempotency-Key": "unique-001"}
        assert client.patch(url + "/" + qid, content=b"x" * 65537, headers=key).status_code == 413
        assert (
            client.patch(url + "/" + qid, content=b'{"x":1,"x":1}', headers=key).status_code == 422
        )
        assert (
            client.patch(
                url + "/" + qid,
                json={
                    "expected_revision": 1,
                    "change": {"action": "correct_statement", "statement": "读词"},
                },
                headers=key,
            ).status_code
            == 409
        )


def test_cancel_compares_four_original_versions_and_replays_after_stop(material):
    from push_kids.material_analysis.cancellation import cancel_pending
    from push_kids.material_analysis.contracts import CancelPending
    from push_kids.persistence.education_operations import Operations
    from push_kids.platform.errors import ConflictError

    db, _, s, a, p = material
    assert reserve(db, s, p)
    db.commit()
    args = db, s.actor, s.batch_id
    registry = Operations({"cancelPending"})
    original = service.active_input(*args).id
    body = CancelPending(
        expected_revision=1,
        expected_proposal_revision=0,
        expected_decision_revision=0,
        expected_cancel_revision=0,
    )
    calls = []

    def stop(conn, actor, batch):
        assert actor == s.actor and batch == s.batch_id
        job = conn.get(AgentJob, p["job_id"])
        job.state = "cancelled"
        job.lease_until = None
        conn.get(LearningSubmission, batch).state = "cancelled"
        if len(calls) == 1:
            raise RuntimeError("stop")

    def cancel(command, key="cancel-01"):
        return cancel_pending(
            *args,
            command,
            key,
            registry=registry,
            cancel_learning=lambda *pos, **kwargs: calls.append((pos, kwargs)),
            cancel_mistake=None,
            stop_job=stop,
        )

    for field in CancelPending.model_fields:
        with pytest.raises(StaleRevision):
            cancel(body.model_copy(update={field: getattr(body, field) + 1}))
    assert not calls
    with pytest.raises(RuntimeError, match="stop"):
        cancel(body)
    assert service.batch_snapshot(*args)[1].cancel_revision == 0
    assert db.get(AgentJob, p["job_id"]).state == "running"
    assert db.scalar(select(MaterialRun.state)) == "running"
    response = cancel(body)
    assert response.phase == "cancelled" and cancel(body) == response
    assert calls == [((db, s.actor, original, 0), {"batch_id": s.batch_id})] * 2
    assert service.batch_receipt_scope(*args, 1) == (original, 1)
    with pytest.raises(NotFoundError):
        service.batch_snapshot(*args)
    with pytest.raises(StaleRevision):
        service.batch_receipt_scope(*args, 2)
    with pytest.raises(NotFoundError):
        service.batch_receipt_scope(
            db, s.actor.model_copy(update={"child_id": "other"}), s.batch_id, 1
        )
    assert db.scalar(select(MaterialRun.state)) == "cancelled"
    with pytest.raises(ConflictError):
        cancel(body.model_copy(update={"expected_revision": 2}))
    with pytest.raises(StaleRevision):
        cancel(body, "cancel-02")
    with pytest.raises(NotFoundError):
        service.publish_shard(db, s, **p, nodes=[node(a, 1)])
    db.rollback()
    assert db.scalar(select(func.count()).select_from(MaterialQuestion)) == 0


def test_learning_clock_tracks_partial_and_committed(material):
    db, _, s, a, p = material
    publish(db, s, p, [node(a, 1)])
    assert finish(db, s, p) == "ready"
    db.commit()
    args = db, s.actor, s.batch_id, 1
    assert service.get_authorization(*args) == "manual_confirm"
    assert service.mark_learning_progress(*args, remaining=2, expected_cancel_revision=1) == 2
    db.commit()
    assert service.batch_snapshot(*args, counts=lambda db, i: (3, 2))[1].phase == "partial"
    with pytest.raises(StaleRevision):
        service.mark_learning_progress(*args, remaining=0, expected_cancel_revision=1)
    db.rollback()
    assert service.mark_learning_progress(*args, remaining=0, expected_cancel_revision=2) == 3
    db.commit()
    assert service.batch_snapshot(*args, counts=lambda db, i: (3, 0))[1].phase == "committed"
    with pytest.raises(StaleRevision):
        service.mark_learning_progress(*args, remaining=1, expected_cancel_revision=3)


def test_retry_lease_eligibility_and_clock(material):
    from push_kids.material_analysis.contracts import Retry

    db, _, s, a, p = material
    row = node(a, 1)
    publish(db, s, p, [row])
    assert finish(db, s, p, issue="provider_timeout") == "partial"
    db.get(AgentJob, p["job_id"]).state = "failed"
    db.commit()
    args = db, s.actor, s.batch_id, Retry(expected_revision=1, question_ids=[row[0].question_id])
    with pytest.raises(StaleRevision):
        service.queue_retry(*args, expected_cancel_revision=1, eligible_question_ids=[])
    db.rollback()
    assert (
        service.queue_retry(
            *args, expected_cancel_revision=1, eligible_question_ids=[row[0].question_id]
        )
        == 2
    )
    db.commit()
    assert (
        service.batch_snapshot(db, s.actor, s.batch_id, counts=lambda db, i: (1, 1))[1].phase
        == "queued"
    )
    assert db.scalar(select(MaterialRun.model_calls)) == 1
    job = db.get(AgentJob, p["job_id"])
    job.state = "running"
    job.attempts = 2
    job.lease_until = utcnow() + timedelta(minutes=3)
    db.commit()
    claim = dict(job_id=job.id, attempt=2, lease=job.lease_until)
    with pytest.raises(StaleRevision):
        service.resume_analysis(db, s, **claim)
    db.rollback()
    service.resume_analysis(db, s.model_copy(update={"proposal_revision": 1}), **claim)
    assert service.active_input(db, s.actor, s.batch_id).phase == "processing"
    assert db.scalar(select(MaterialRun.model_calls)) == 1


def test_mixed_subject_image_pages_and_frozen_mistake_history(material, tmp_path):
    from hashlib import sha256

    from PIL import Image
    from push_kids.agent_processing.question_extraction import snapshot_page
    from push_kids.persistence.models import SubmissionMedia

    db, ctx, s, original, _ = material
    sub = LearningSubmission(
        family_id=s.actor.family_id,
        child_id=s.actor.child_id,
        intake_actor="local",
        intake_kind="mistake",
        state="queued",
        occurred_at=utcnow(),
        source="photo",
    )
    db.add(sub)
    db.flush()
    source = s.model_copy(
        update=dict(
            batch_id=sub.id,
            kind="mistake",
            authorization="parent_designated",
            occurred_at=sub.occurred_at,
            created_at=sub.created_at,
        )
    )
    staged = service.begin_upload(db, s.actor, source.batch_id, expected_media_count=2)
    assert service.batch_snapshot(db, s.actor, source.batch_id)[1].phase == "uploading"
    pages = []
    for i in range(1, 3):
        path = tmp_path / f"synthetic-{i}.png"
        Image.new("RGB", (80, 80), (0, 20, i)).save(path)
        digest = sha256(path.read_bytes()).hexdigest()
        media = SubmissionMedia(
            submission_id=sub.id,
            path=str(path.with_name(digest + ".png")),
            content_type="image/png",
            byte_size=path.stat().st_size,
            sort_order=i,
        )
        path.rename(media.path)
        db.add(media)
        db.flush()
        from pathlib import Path

        pages.append(snapshot_page(Path(media.path), source, media.id, i, expected_digest=digest))
    with pytest.raises(StaleRevision):
        service.freeze_input(db, source, pages[::-1], text=None)
    iid = service.freeze_input(db, source, pages, text=None)
    assert (
        iid == staged
        and service.batch_snapshot(db, s.actor, source.batch_id)[1].cancel_revision == 1
    )
    b = original.binding.model_copy(
        update=dict(
            batch_id=sub.id, skill="analyze-wrong-questions", page_keys=["image-1", "image-2"]
        )
    )
    locator = QuestionLocator(
        source, b, pages, None, selection_digest=b.selection_digest, subjects=original.subjects
    )
    nodes = []
    for i, subject in enumerate(["语文", "数学", "英语", "语文"], 1):
        alias = "image-2" if i == 4 else "image-1"
        nodes.append(
            locator.locate(
                order=i,
                locator="1",
                statement=subject,
                subject=subject,
                status="readable",
                parent=nodes[0] if i == 4 else None,
                fragments=[
                    dict(
                        role="stem",
                        quote=subject,
                        page_key=alias,
                        region=[0, 100 * i, 200, 100 * i + 30],
                    ),
                    dict(
                        role="answer",
                        quote=str(i),
                        page_key=alias,
                        region=[250, 100 * i, 400, 100 * i + 30],
                    ),
                ],
            )
        )
    sub.state = "analyzing"
    job = AgentJob(
        submission_id=sub.id,
        family_id=s.actor.family_id,
        state="running",
        attempts=1,
        lease_until=utcnow() + timedelta(minutes=5),
    )
    db.add(job)
    db.flush()
    params = dict(job_id=job.id, attempt=1, lease=job.lease_until, shard=1, fingerprint="d" * 64)
    db.commit()
    publish(db, source, params, nodes)
    reader = MaterialReader(db, ctx, s.actor.child_id, source.batch_id, 1)
    assert len({q.subject_id for q in reader.questions().items}) == 3
    qid = nodes[3][0].question_id
    assert reader.question(qid).shared_source_ids == [nodes[0][1][0].source_id]
    assert reader.field(qid, "student_answer").value.text == "4"
    part = reader.sources(qid, limit=1)
    assert part.items[0].page_ordinal == 2 and part.next_cursor
    assert reader.sources(qid, limit=1, cursor=part.next_cursor).items[0].quote == "4"
    assert reader.preview_media(qid, part.items[0].source_id).id == pages[1].page.media_id
    with pytest.raises(NotFoundError):
        reader.preview_media(qid, nodes[0][1][1].source_id)
    args = db, s.actor, source.batch_id, 1
    assert service.seal_location(db, source, **claim(params), fingerprints=[params["fingerprint"]])
    units = service.independent_units(*args)[2]
    assert len(units) == 3 and nodes[0][0].question_id not in units
    assert units[qid] == ("1", [nodes[3][1][0]])
    _, _, loaded, inherited = service.get_context(*args, [qid])
    pk = loaded[qid][0]
    assert inherited[qid] == nodes[0][1][:1]
    old = service.active_input(db, s.actor, source.batch_id)
    old.phase = "stale"
    old.active = False
    db.commit()
    assert service.historical_context(*args, input_id=iid, question_id=qid, question_row_id=pk) == (
        nodes[3],
        nodes[0][1][:1],
    )
    assert (
        service.historical_evidence(*args, input_id=iid, question_id=qid, question_row_id=pk)
        == nodes[3]
    )
    with pytest.raises(NotFoundError):
        service.historical_evidence(*args, input_id=iid, question_id=qid, question_row_id="foreign")
    with pytest.raises(NotFoundError):
        service.get_evidence(*args, [qid])


@pytest.fixture
def material_client(app):
    from fastapi.testclient import TestClient
    from push_kids.bootstrap.education import install_education

    install_education(app, prefix="/api/v1", readable=True, allow_cancel=True)
    with TestClient(app) as client:
        yield client


def test_cancel_inflight_upload_through_negotiated_router(app, material_client, family_headers):
    client = material_client
    child = client.post(
        "/api/v1/children",
        headers=family_headers,
        json={"name": "合成", "grade": "小学二年级", "daily_budget_minutes": 15},
    ).json()
    scope = ActorScope(
        family_id=family_headers["X-Family-ID"], child_id=child["id"], actor_id="local"
    )
    with app.state.database.session_factory.begin() as db:
        sub = LearningSubmission(
            family_id=scope.family_id,
            child_id=scope.child_id,
            intake_actor="local",
            source="photo",
            occurred_at=utcnow(),
            state="queued",
        )
        db.add(sub)
        db.flush()
        batch = sub.id
        service.begin_upload(
            db, scope, batch, expected_media_count=2, authorization="manual_confirm"
        )
    base = f"/api/v1/children/{scope.child_id}/education/batches/{batch}"
    headers = {**family_headers, "X-Client-Capabilities": "education-2, education-2.1"}
    response = client.get(base, headers=headers)
    assert response.status_code == 200
    snap = response.json()["data"]
    assert snap["phase"] == "uploading"
    view = {
        "expected_" + k: snap[k]
        for k in ["revision", "proposal_revision", "decision_revision", "cancel_revision"]
    }
    headers["Idempotency-Key"] = "upload-cancel-01"
    old = {**headers, "X-Client-Capabilities": "education-2"}
    assert (
        client.post(base + "/cancel", headers=old, json={"expected_revision": 1}).status_code == 409
    )
    result = client.post(base + "/cancel", headers=headers, json=view)
    assert result.status_code == 200 and result.json()["data"]["phase"] == "cancelled"
    assert client.post(base + "/cancel", headers=headers, json=view).json() == result.json()
    with app.state.database.session_factory.begin() as db:
        assert db.get(LearningSubmission, batch).state == "cancelled"
        with pytest.raises(NotFoundError):
            service.lock_batch(db, scope, batch)


@pytest.mark.parametrize(
    "phase", ["uploading", "queued", "partial", "committed", "cancelled", "stale"]
)
def test_legacy_exclusion_covers_every_retained_revision(material, phase):
    db, _, s, _, _ = material
    item = service.active_input(db, s.actor, s.batch_id)
    item.phase = phase
    item.active = phase != "stale"
    other = LearningSubmission(
        family_id=s.actor.family_id,
        child_id=s.actor.child_id,
        source="manual",
        occurred_at=utcnow(),
        state="queued",
    )
    db.add(other)
    db.flush()
    sub = LearningSubmission
    guard = service.has_education_input(sub.id, sub.family_id, sub.child_id)
    assert list(db.scalars(select(sub.id).where(~guard))) == [other.id]
    old_job = AgentJob
    assert (
        db.scalar(
            select(old_job.id).where(
                ~service.has_education_input(old_job.submission_id, old_job.family_id)
            )
        )
        is None
    )
    assert not db.scalar(select(service.has_education_input(s.batch_id, "other")))
    assert not db.scalar(
        select(service.has_education_input(s.batch_id, s.actor.family_id, "other"))
    )


def test_book_freeze_is_scoped_immutable_and_distinguishes_absence(material):
    from push_kids.knowledge.curriculum_directory_contracts import BookSnapshot

    db, _, s, a, _ = material
    iid = service.current_batch(db, s.actor, s.batch_id)[0]
    sid = a.subjects["数学"]
    book = BookSnapshot.model_validate(
        dict(
            subject_id=sid,
            preference_revision=4,
            academic_year=2026,
            term="上",
            option_id="a" * 64,
            directory_revision="b" * 64,
            book=dict(
                subject="数学",
                grade=2,
                edition_id="synthetic",
                edition_revision="2026",
                volume="上",
                catalog_revision="c",
                publisher="合成",
                edition_name="合成",
                starting_grade=None,
            ),
        )
    )
    args = db, s.actor, iid, sid
    assert service.read_book(*args, model=BookSnapshot) is None
    for _ in range(2):
        service.freeze_book(*args, model=BookSnapshot, snapshot=book, binding_digest="c" * 64)
    assert service.read_book(*args, model=BookSnapshot) == book
    with pytest.raises(StaleRevision):
        service.freeze_book(*args, model=BookSnapshot, snapshot=book, binding_digest="d" * 64)
    other = db, s.actor, iid, a.subjects["语文"]
    with pytest.raises(ValueError):
        service.freeze_book(*other, model=BookSnapshot, snapshot=book, binding_digest="e" * 64)
    with pytest.raises(ValueError):
        service.freeze_book(*other, model=BookSnapshot, snapshot=None, binding_digest="e" * 64)
    service.freeze_book(
        *other,
        model=BookSnapshot,
        snapshot=None,
        binding_digest="e" * 64,
        issue="lookup_unavailable",
    )
    assert service.read_book(*other, model=BookSnapshot) is None
    with pytest.raises(NotFoundError):
        service.read_book(
            db, s.actor.model_copy(update={"child_id": "other"}), iid, sid, model=BookSnapshot
        )


def test_frozen_deletion_scope_retains_other_profiles_and_rolls_back(material):
    from push_kids.material_analysis.models import MaterialInput
    from push_kids.persistence.models import Child, Family
    from push_kids.platform.errors import ForbiddenError

    db, _, s, a, p = material
    parent = node(a, 1)
    publish(db, s, p, [parent, node(a, 2, parent)])
    scoped_profiles = []
    for family_id in (s.actor.family_id, "another-family"):
        profile = Child(family_id=family_id, name="合成")
        db.add(profile)
        db.flush()
        scoped_profiles.append(profile.id)
        sub = LearningSubmission(
            family_id=family_id,
            child_id=profile.id,
            intake_actor="local",
            source="photo",
            state="queued",
            occurred_at=utcnow(),
        )
        db.add(sub)
        db.flush()
        service.begin_upload(
            db,
            ActorScope(family_id=family_id, child_id=profile.id, actor_id="local"),
            sub.id,
            expected_media_count=1,
            authorization="manual_confirm",
        )
    family = db.get(Family, s.actor.family_id)
    if not family:
        family = Family(id=s.actor.family_id, display_name="合成")
        db.add(family)
    db.commit()
    with pytest.raises(ForbiddenError):
        service.purge_education(db, s.actor.family_id, s.actor.child_id)
    with pytest.raises(ForbiddenError):
        service.purge_education(db, s.actor.family_id, None)
    db.get(Child, s.actor.child_id).deleting = True
    db.commit()
    service.purge_education(db, s.actor.family_id, s.actor.child_id)
    assert db.scalar(select(func.count()).select_from(MaterialQuestion)) == 0
    assert set(db.scalars(select(MaterialInput.child_id))) == set(scoped_profiles)
    db.rollback()
    assert db.scalar(select(func.count()).select_from(MaterialQuestion)) == 2
    assert db.scalar(select(func.count()).select_from(MaterialSource)) == 2
    family.status = "deleting"
    db.flush()
    service.purge_education(db, s.actor.family_id, None)
    service.purge_education(db, s.actor.family_id, None)
    assert list(db.scalars(select(MaterialInput.child_id))) == [scoped_profiles[1]]
    assert db.scalar(select(func.count()).select_from(MaterialRun)) == 0
    assert db.get(AgentJob, p["job_id"]) is not None
    db.rollback()


@pytest.mark.parametrize("kind", ["marked_child", "explicit_blank", "boxed_blank", "unknown"])
def test_locator_to_mistake_check_preserves_authority(kind):
    from push_kids.agent_processing.mistake_evidence import Reading
    from push_kids.agent_processing.mistake_extraction import prepare_question_checks
    from push_kids.agent_processing.question_extraction import question_key
    from push_kids.material_analysis.contracts import StageBinding

    from tests.unit.test_assisted_mistake_check import read
    from tests.unit.test_question_segmentation import binding, locator, snapshot

    source = binding().model_copy(update={"kind": "mistake", "authorization": "assisted"})
    loc = locator().binding.model_copy(
        update={"skill": "analyze-wrong-questions", "page_keys": ["image-1", "image-2"]}
    )
    adapter = QuestionLocator(
        source,
        loc,
        [snapshot(1), snapshot(2)],
        None,
        selection_digest=loc.selection_digest,
        subjects={"数学": "math"},
    )

    def fragment(role, quote, page):
        return dict(page_key=f"image-{page}", role=role, quote=quote, region=[10, 20, 40, 50])

    parent = adapter.locate(
        order=1,
        locator="1",
        statement="共同条件",
        subject="数学",
        status="readable",
        parent=None,
        fragments=[
            fragment("stem", "共同条件", 1),
            fragment("diagram", "图", 1),
            fragment("answer", "家长不可借用", 1),
            fragment("annotation", "√", 1),
        ],
    )
    marked = kind == "marked_child"
    refs = [fragment("stem", "3 × 4", 2), fragment("answer", "11", 2)]
    if marked or kind == "boxed_blank":
        refs.append(fragment("annotation", "×" if marked else None, 2))
    node = adapter.locate(
        order=2,
        locator="2",
        statement="3 × 4",
        subject="数学",
        status="readable",
        parent=parent if marked else None,
        fragments=refs,
        confirmed_blank_roles=frozenset({"annotation"})
        if kind in {"boxed_blank", "explicit_blank"}
        else frozenset(),
    )
    key = question_key(node)
    stage = StageBinding(
        skill="analyze-wrong-questions",
        stage="check",
        schema_version="edu.2",
        prompt_sha="1" * 64,
        schema_sha="2" * 64,
        shard=1,
        keys=[key],
    )
    observed = Reading.model_validate(
        read(
            2,
            pages=[2, 1] if marked else [2],
            diagram="图" if marked else None,
            teacher="wrong" if marked else "none",
            mark="×" if marked else None,
        )
    )
    checked, eligible = prepare_question_checks(
        source,
        stage,
        {key.question_id: node},
        [(key, observed)],
        page_count=2,
        assisted_enabled=True,
        shared={key.question_id: parent[1][:2]} if marked else {},
    )
    if marked:
        assert (
            set(checked) == {key.question_id} and checked[key.question_id].verdict == "marked_wrong"
        )
        assert key.source_ids == [r.source_id for r in node[1] + parent[1][:2]]
        assert not eligible
        shared = parent[1][:2]
        for reading, refs in (
            (observed.model_copy(update={"diagram": None}), shared),
            (observed.model_copy(update={"pages": [2]}), shared),
            (observed, [r.model_copy(update={"question_id": "other"}) for r in shared]),
            (observed, parent[1]),
        ):
            assert prepare_question_checks(
                source,
                stage,
                {key.question_id: node},
                [(key, reading)],
                page_count=2,
                assisted_enabled=True,
                shared={key.question_id: refs},
            ) == ({}, [])
    elif kind == "unknown":
        assert not eligible
    else:
        assert len(eligible) == 1 and set(checked) == {key.question_id}


def claim(p):
    return {k: p[k] for k in ("attempt", "job_id", "lease")}


def automatic(db, s):
    service.active_input(db, s.actor, s.batch_id).authorization = "auto"
    db.commit()
    return s.model_copy(update={"authorization": "auto"})


@pytest.mark.parametrize("check", ["continuation", "auto", "progress", "retry"])
def test_budget_boundary_is_terminal(material, check):
    from push_kids.material_analysis.contracts import Retry

    db, _, s, a, p = material
    s = automatic(db, s)
    row = node(a, 1)
    assert reserve(db, s, p, cost=300)
    db.commit()
    service.publish_shard(db, s, **p, nodes=[row])
    db.commit()
    with pytest.raises(ValueError, match="budget_exhausted"):
        reserve(db, s, dict(p, shard=2, fingerprint="c" * 64))
    db.rollback()
    assert finish(db, s, p, issue="budget_exhausted") == "partial"
    db.get(AgentJob, p["job_id"]).state = "failed"
    db.commit()
    args = db, s.actor, s.batch_id
    if check == "continuation":
        boundary = service.batch_snapshot(*args, counts=lambda db, i: (1, 0))[1].continuation
        assert boundary and boundary.reason == "budget_exhausted" and boundary.remaining_unknown
        assert (boundary.last_reading_order, boundary.after_source_id) == (1, row[1][-1].source_id)
    elif check == "auto":
        with pytest.raises(StaleRevision):
            service.get_authorization(*args, 1)
    elif check == "progress":
        service.mark_learning_progress(*args, 1, remaining=0, expected_cancel_revision=1)
        assert service.active_input(*args).phase == "partial"
    else:
        with pytest.raises(StaleRevision):
            service.queue_retry(
                *args,
                Retry(expected_revision=1, question_ids=[]),
                expected_cancel_revision=1,
                eligible_question_ids=[],
            )
        assert db.scalar(select(func.sum(MaterialRun.cost_fen))) == 300


@pytest.mark.parametrize("inflight", [False, True])
def test_continuation_stops_later_location(material, inflight):
    from push_kids.material_analysis.contracts import Continuation

    db, _, s, a, p = material
    second = dict(p, shard=2, fingerprint="d" * 64)
    row = node(a, 1)
    assert reserve(db, s, p)
    if inflight:
        assert reserve(db, s, second)
    db.commit()
    boundary = Continuation(
        last_reading_order=1,
        page_ordinal=None,
        after_source_id=row[1][-1].source_id,
        reason="needs_split",
        action="split_material",
        remaining_unknown=True,
    )
    assert service.publish_shard(db, s, **p, nodes=[row], continuation=boundary)
    db.commit()
    assert not reserve(db, s, p)
    with pytest.raises(StaleRevision):
        if inflight:
            service.publish_shard(db, s, **second, nodes=[node(a, 2)])
        else:
            reserve(db, s, second)
    db.rollback()
    assert db.scalar(select(func.count()).select_from(MaterialQuestion)) == 1


@pytest.mark.parametrize("exhaust", [False, True])
def test_retry_unknown_location_via_learning_submit(material, exhaust):
    from push_kids.learning.education_intake import submit
    from push_kids.material_analysis.contracts import Retry
    from push_kids.persistence.education_operations import Operations

    db, ctx, s, a, p = material
    s = automatic(db, s)
    publish(db, s, p, [node(a, 1)])
    second = dict(p, shard=2, fingerprint="d" * 64)
    assert reserve(db, s, second)
    db.commit()
    service.fail_shard(db, s, **second, issue="provider_timeout")
    assert finish(db, s, p) == "partial"
    job = db.get(AgentJob, p["job_id"])
    job.state = "failed"
    job.lease_until = None
    db.commit()
    args = db, s.actor, s.batch_id
    enqueued = []
    with pytest.raises(StaleRevision):
        service.get_authorization(*args, 1)
    db.rollback()

    def enqueue(conn, actor, bid, rev, ids):
        assert (conn, actor, bid, rev, ids) == (*args, 1, ())
        job.state = "queued"
        enqueued.append(ids)

    def retry(key="retry-unknown-01"):
        return submit(
            db,
            ctx,
            s.actor,
            Operations({"retryPending"}),
            key,
            Retry(expected_revision=1, question_ids=[]),
            batch_id=s.batch_id,
            enqueue=enqueue,
        )

    queued = retry()
    assert queued.phase == "queued" and retry() == queued and enqueued == [()]
    assert queued.question_count == 1
    assert queued.issue == "provider_timeout" and queued.continuation is None
    job.state = "running"
    job.attempts += 1
    job.lease_until = utcnow() + timedelta(minutes=5)
    db.commit()
    for params in (p, second):
        params.update(attempt=job.attempts, lease=job.lease_until)
    s = s.model_copy(update={"proposal_revision": queued.proposal_revision})
    assert not reserve(db, s, p)
    with pytest.raises(StaleRevision):
        reserve(db, s, dict(second, shard=3))
    db.rollback()
    with pytest.raises(StaleRevision):
        reserve(db, s, dict(second, fingerprint="a" * 64))
    db.rollback()
    if exhaust:
        for attempt in (2, 3):
            assert reserve(db, s, second)
            db.commit()
            service.fail_shard(db, s, **second, issue="provider_timeout")
            assert (
                service.finish_analysis(
                    db, s, **claim(second), expected_cancel_revision=2 * (attempt - 1)
                )
                == "partial"
            )
            job.state = "failed"
            job.lease_until = None
            db.commit()
            if attempt == 2:
                nxt = retry("retry-unknown-02")
                job.state = "running"
                job.attempts += 1
                job.lease_until = utcnow() + timedelta(minutes=5)
                db.commit()
                second.update(attempt=job.attempts, lease=job.lease_until)
                s = s.model_copy(update={"proposal_revision": nxt.proposal_revision})
        with pytest.raises(StaleRevision):
            retry("retry-unknown-03")
        assert enqueued == [(), ()] and job.attempts == 3
        assert db.scalar(select(func.sum(MaterialRun.cost_fen))) == 40
        assert db.scalar(select(func.count()).select_from(MaterialQuestion)) == 1
        return
    row = node(a, 2)
    row = (row[0].model_copy(update={"proposal_revision": queued.proposal_revision}), *row[1:])
    publish(db, s, second, [row])
    assert service.seal_location(
        db, s, **claim(p), fingerprints=[p["fingerprint"], second["fingerprint"]]
    )
    # The recovered location alone does not attest to a completed target plan.
    assert service.finish_analysis(db, s, **claim(p), expected_cancel_revision=2) == "partial"
    db.commit()
    assert db.scalar(select(func.sum(MaterialRun.model_calls))) == 3
    assert db.scalar(select(func.sum(MaterialRun.cost_fen))) == 30
    assert service.active_input(*args).issue == "not_checked"
    with pytest.raises(StaleRevision):
        service.get_authorization(*args, 1)


def test_location_proof_covers_exact_sequence_lease_and_input(material):
    db, _, s, a, p = material
    s = automatic(db, s)
    parent = node(a, 1)
    publish(db, s, p, [parent])
    args = db, s.actor, s.batch_id, 1

    def seal(fingerprints, binding=s, params=p):
        return service.seal_location(db, binding, **claim(params), fingerprints=fingerprints)

    plan = [p["fingerprint"], "d" * 64]
    with pytest.raises(StaleRevision):
        service.independent_units(*args)
    with pytest.raises(StaleRevision):
        seal(plan)
    second = dict(p, shard=2, fingerprint=plan[1])
    assert reserve(db, s, second)
    db.commit()
    with pytest.raises(StaleRevision):
        seal(plan[:1])
    with pytest.raises(StaleRevision):
        seal(plan)
    child = node(a, 2, parent)
    other = node(a, 3)
    notice = a.locate(
        order=4,
        locator=None,
        statement=None,
        subject=None,
        status="no_learning_target",
        parent=None,
        fragments=[],
    )
    assert service.publish_shard(db, s, **second, nodes=[child, other, notice])
    db.commit()
    for wrong in (plan[::-1], plan[:1], [], plan + ["e" * 64]):
        with pytest.raises(StaleRevision):
            seal(wrong)
    with pytest.raises(StaleRevision):
        seal(plan, s.model_copy(update={"revision": 2}))
    expired = utcnow() - timedelta(seconds=1)
    db.get(AgentJob, p["job_id"]).lease_until = expired
    db.flush()
    with pytest.raises(StaleRevision):
        seal(plan, params=dict(p, lease=expired))
    db.rollback()
    assert seal(plan)
    db.commit()
    assert not seal(plan)
    assert not reserve(db, s, second)
    with pytest.raises(StaleRevision):
        reserve(db, s, dict(second, shard=3))
    assert db.scalar(select(func.sum(MaterialRun.model_calls))) == 2
    assert db.scalar(select(func.sum(MaterialRun.cost_fen))) == 20
    result = service.independent_units(*args, lock=True)[2]
    assert set(result) == {child[0].question_id, other[0].question_id}
    for ids in ([child[0].question_id], [parent[0].question_id, child[0].question_id]):
        _, _, loaded, shared = service.get_context(*args, ids)
        assert loaded[child[0].question_id][1][0].shared_source_ids
        assert shared[child[0].question_id] == []
    assert finish(db, s, p) == "partial"
    with pytest.raises(StaleRevision):
        service.get_authorization(*args)


def test_unsealed_ready_is_not_automatic(material):
    db, _, s, a, p = material
    s = automatic(db, s)
    publish(db, s, p, [node(a, 1)])
    assert finish(db, s, p) == "partial"
    db.commit()
    with pytest.raises(StaleRevision):
        service.get_authorization(db, s.actor, s.batch_id, 1)


@pytest.mark.parametrize("spent", [150, 151, 300])
def test_unknown_location_rechecks_remaining_envelope(material, spent):
    from push_kids.material_analysis.contracts import Retry

    db, _, s, _, p = material
    assert reserve(db, s, p, cost=spent)
    db.commit()
    service.fail_shard(db, s, **p, issue="service_failure")
    assert finish(db, s, p) == "failed"
    db.get(AgentJob, p["job_id"]).state = "failed"
    db.commit()

    def retry():
        return service.queue_retry(
            db,
            s.actor,
            s.batch_id,
            Retry(expected_revision=1, question_ids=[]),
            expected_cancel_revision=1,
            eligible_question_ids=[],
        )

    if spent == 150:
        assert retry() == 2
    else:
        with pytest.raises(ValueError, match="budget_exhausted"):
            retry()
        db.rollback()
        assert service.active_input(db, s.actor, s.batch_id).phase == "failed"
    assert db.scalar(select(func.sum(MaterialRun.cost_fen))) == spent


@pytest.mark.parametrize(
    "accepted, change",
    [
        (30, {}),
        (8, {"elapsed_ms": 30000}),
        (8, {"input_tokens": 30000}),
        (16, {"output_tokens": 4000}),
    ],
)
def test_cumulative_call_time_and_token_caps_keep_known_work(material, accepted, change):
    db, _, s, a, p = material
    s = automatic(db, s)
    limits = dict(input_tokens=50, output_tokens=50, cost_fen=1, elapsed_ms=1000)
    limits.update(change)
    for i in range(1, accepted + 1):
        params = dict(p, shard=i, fingerprint=f"{i:064x}")
        assert service.reserve_shard(db, s, **params, **limits)
        db.commit()
        assert service.publish_shard(db, s, **params, nodes=[node(a, i)])
        db.commit()
    with pytest.raises(ValueError, match="budget_exhausted"):
        service.reserve_shard(db, s, **dict(p, shard=accepted + 1), **limits)
    db.rollback()
    assert finish(db, s, p, issue="budget_exhausted") == "partial"
    db.commit()
    batch = service.batch_snapshot(db, s.actor, s.batch_id, counts=lambda db, i: (accepted, 0))[1]
    assert batch.question_count == batch.continuation.last_reading_order == accepted
    assert batch.continuation.remaining_unknown
    with pytest.raises(StaleRevision):
        service.get_authorization(db, s.actor, s.batch_id, 1)
    assert db.scalar(select(func.count()).select_from(LearningRecord)) == 0


def test_only_location_cannot_authorize_targets(material):
    db, _, s, a, p = material
    s = automatic(db, s)
    publish(db, s, p, [node(a, 1)])
    assert service.seal_location(db, s, **claim(p), fingerprints=[p["fingerprint"]])
    finish(db, s, p)
    db.commit()
    with pytest.raises(StaleRevision):
        service.get_authorization(db, s.actor, s.batch_id, 1)
    assert db.scalar(select(func.count()).select_from(LearningRecord)) == 0


def test_target_completion_order_limits_rollback_and_attempt(material):
    """Material participant only. The host and real publication chain have separate tests."""
    db, _, s, a, p = material
    s = automatic(db, s)
    nodes = [node(a, i) for i in (1, 2)]
    publish(db, s, p, nodes)
    one, two = (n[0].subject_id for n in nodes)
    manifest = ((1, one, "a"), (2, two, "b"), (3, one, "c"))
    with pytest.raises(StaleRevision):
        finish(db, s, p, verified_targets=manifest)
    db.rollback()
    assert service.seal_location(db, s, **claim(p), fingerprints=[p["fingerprint"]])
    db.commit()
    proof = select(MaterialRun).where(MaterialRun.stage == "target_complete")
    oversized = tuple((i, one, f"id{i}") for i in range(1, 402))
    for invalid in (
        (),
        manifest[::-1],
        ((True, one, "a"),),
        ((1, one, "a"), (2, two, "a")),
        ((1, one, "bad id"),),
        oversized,
    ):
        with pytest.raises(StaleRevision):
            finish(db, s, p, verified_targets=invalid)
        db.rollback()
        assert db.scalar(proof) is None
    with pytest.raises(StaleRevision):
        finish(db, s, p, issue="budget_exhausted", verified_targets=manifest)
    db.rollback()
    with pytest.raises(StaleRevision):
        service.finish_analysis(
            db, s, **claim(p), expected_cancel_revision=1, verified_targets=manifest
        )
    db.rollback()
    assert db.scalar(proof) is None
    assert finish(db, s, p, verified_targets=oversized[:400]) == "ready"
    assert db.scalar(proof).model_calls == 0
    db.rollback()
    assert db.scalar(proof) is None
    assert finish(db, s, p, verified_targets=manifest) == "ready"
    job = db.get(AgentJob, p["job_id"])
    job.state = "succeeded"
    job.lease_until = None
    db.commit()
    row = db.scalar(proof)
    assert (row.shard, row.generation, row.job_id) == (1, 1, job.id)
    assert (
        row.input_tokens,
        row.output_tokens,
        row.cost_fen,
        row.model_calls,
        row.lookup_calls,
        row.elapsed_ms,
    ) == (0,) * 6
    args = db, s.actor, s.batch_id, 1
    assert service.get_authorization(*args, target_manifest=manifest) == "auto"
    for incomplete in (
        None,
        (),
        manifest[:2],
        manifest[:1],
        ((1, one, "a"), (2, one, "c"), (3, two, "b")),
        ((1, one, "a"), (2, one, "b"), (3, one, "c")),
        ((1, one, "a"), (2, two, "b"), (3, one, "C")),
    ):
        with pytest.raises(StaleRevision):
            service.get_authorization(*args, target_manifest=incomplete)
    job.attempts = 2
    db.flush()
    with pytest.raises(StaleRevision):
        service.get_authorization(*args, target_manifest=manifest)
    db.rollback()
    assert db.scalar(select(func.count()).select_from(LearningRecord)) == 0


def test_explicit_zero_target_completion_never_grants_auto(material):
    db, _, s, a, p = material
    s = automatic(db, s)
    notice = a.locate(
        order=1,
        locator=None,
        statement=None,
        subject=None,
        status="no_learning_target",
        parent=None,
        fragments=[],
    )
    publish(db, s, p, [notice])
    assert service.seal_location(db, s, **claim(p), fingerprints=[p["fingerprint"]])
    db.commit()
    assert finish(db, s, p, verified_targets=()) == "partial"
    db.commit()
    assert db.scalar(select(MaterialRun.id).where(MaterialRun.stage == "target_complete"))
    assert service.active_input(db, s.actor, s.batch_id).issue == "no_learning_target"
    with pytest.raises(StaleRevision):
        service.get_authorization(db, s.actor, s.batch_id, 1, target_manifest=())


@pytest.mark.parametrize("hard", ["needs_split", "budget_exhausted"])
@pytest.mark.parametrize("hard_first", [False, True])
def test_mixed_failures_preserve_hard_boundary(material, hard, hard_first):
    from push_kids.material_analysis.contracts import Retry
    from push_kids.persistence.models import ReviewItem

    db, _, s, a, p = material
    s = automatic(db, s)
    first = node(a, 1)
    publish(db, s, p, [first])
    issues = [hard, "provider_timeout"] if hard_first else ["provider_timeout", hard]
    for i, issue in enumerate(issues, 2):
        params = dict(p, shard=i, fingerprint=f"{i:064x}")
        assert reserve(db, s, params)
        db.commit()
        service.fail_shard(db, s, **params, issue=issue)
        db.commit()
    assert finish(db, s, p) == "partial"
    db.get(AgentJob, p["job_id"]).state = "failed"
    db.commit()
    args = db, s.actor, s.batch_id
    batch = service.batch_snapshot(*args, counts=lambda db, i: (0, 0))[1]
    assert batch.issue == hard and batch.continuation
    point = batch.continuation
    assert point.reason == hard and point.remaining_unknown and point.last_reading_order == 1
    assert point.after_source_id == first[1][-1].source_id
    assert point.action == ("split_material" if hard == "needs_split" else "narrow_scope")
    assert list(db.scalars(select(MaterialRun.issue).order_by(MaterialRun.shard))) == [
        None,
        *issues,
    ]
    with pytest.raises(StaleRevision):
        service.queue_retry(
            *args,
            Retry(expected_revision=1, question_ids=[]),
            expected_cancel_revision=1,
            eligible_question_ids=[],
        )
    db.rollback()
    with pytest.raises(StaleRevision):
        service.get_authorization(*args, 1)
    for table in (LearningRecord, ReviewItem):
        assert db.scalar(select(func.count()).select_from(table)) == 0


@pytest.mark.parametrize("count", [1, 2])
def test_zero_question_retry_never_grows_registered_set(material, count):
    from push_kids.learning.education_intake import submit
    from push_kids.material_analysis.contracts import Retry
    from push_kids.persistence.education_operations import Operations

    db, ctx, s, a, p = material
    pieces = [p, dict(p, shard=2, fingerprint="c" * 64)][:count]
    for piece in pieces:
        assert reserve(db, s, piece)
        db.commit()
        service.fail_shard(db, s, **piece, issue="provider_timeout")
    assert finish(db, s, p) == "failed"
    job = db.get(AgentJob, p["job_id"])
    job.state = "failed"
    job.lease_until = None
    db.commit()

    def enqueue(conn, actor, batch, rev, ids):
        assert (conn, actor, batch, rev, ids) == (db, s.actor, s.batch_id, 1, ())
        job.state = "queued"

    queued = submit(
        db,
        ctx,
        s.actor,
        Operations({"retryPending"}),
        "zero-retry-1",
        Retry(expected_revision=1, question_ids=[]),
        batch_id=s.batch_id,
        enqueue=enqueue,
    )
    assert (queued.question_count, queued.proposal_revision) == (0, 0)
    job.state = "running"
    job.attempts += 1
    job.lease_until = utcnow() + timedelta(minutes=5)
    db.commit()
    for piece in pieces:
        piece.update(attempt=job.attempts, lease=job.lease_until)
    extra = dict(p, shard=count + 1, fingerprint="d" * 64)

    def deny_new():
        with pytest.raises(StaleRevision):
            reserve(db, s, extra)
        db.rollback()

    deny_new()
    for i, piece in enumerate(pieces, 1):
        with pytest.raises(StaleRevision):
            reserve(db, s, dict(piece, fingerprint="e" * 64))
        db.rollback()
        assert reserve(db, s, piece)
        db.commit()
        deny_new()
        assert service.publish_shard(db, s, **piece, nodes=[node(a, i)])
        db.commit()
        db.expire_all()
        assert not reserve(db, s, piece)
        deny_new()
    assert service.active_input(db, s.actor, s.batch_id).issue is None
    assert service.seal_location(
        db, s, **claim(p), fingerprints=[piece["fingerprint"] for piece in pieces]
    )
    assert service.finish_analysis(db, s, **claim(p), expected_cancel_revision=2) == "ready"
    db.commit()
    original = db.scalars(
        select(MaterialRun).where(MaterialRun.stage == "locate").order_by(MaterialRun.shard)
    )
    assert [(r.shard, r.attempts, r.model_calls, r.cost_fen) for r in original] == [
        (i, 2, 2, 20) for i in range(1, count + 1)
    ]
    assert db.scalar(select(func.count()).select_from(MaterialQuestion)) == count


@pytest.mark.parametrize("keep_existing", [False, True])
def test_running_then_mixed_failure_zero_or_existing_boundary(material, keep_existing):
    from push_kids.material_analysis.contracts import Continuation
    from push_kids.persistence.models import ReviewItem

    db, _, s, a, p = material
    s = automatic(db, s)
    second = dict(p, shard=2, fingerprint="c" * 64)
    third = dict(p, shard=3, fingerprint="d" * 64)
    for params in (p, second, third):
        assert reserve(db, s, params)
    db.commit()
    if keep_existing:
        first = node(a, 1)
        point = Continuation(
            last_reading_order=1,
            page_ordinal=None,
            after_source_id=first[1][-1].source_id,
            reason="needs_split",
            action="split_material",
            remaining_unknown=True,
        )
        assert service.publish_shard(db, s, **p, nodes=[first], continuation=point)
    else:
        service.fail_shard(db, s, **p, issue="provider_timeout")
    service.fail_shard(db, s, **second, issue="budget_exhausted")
    db.commit()
    with pytest.raises(StaleRevision):
        finish(db, s, p, issue="provider_timeout")
    db.rollback()
    assert service.active_input(db, s.actor, s.batch_id).cancel_revision == 0
    service.fail_shard(db, s, **third, issue="service_failure")
    assert finish(db, s, p, issue="provider_timeout") == ("partial" if keep_existing else "failed")
    db.commit()
    batch = service.batch_snapshot(db, s.actor, s.batch_id, counts=lambda db, i: (0, 0))[1]
    if keep_existing:
        assert batch.question_count == 1 and batch.continuation == point
        assert batch.issue == "needs_split"
    else:
        assert batch.question_count == 0 and batch.issue == "budget_exhausted"
        assert batch.continuation == Continuation(
            last_reading_order=0,
            page_ordinal=None,
            after_source_id=None,
            reason="budget_exhausted",
            action="narrow_scope",
            remaining_unknown=True,
        )
    assert db.scalar(select(func.sum(MaterialRun.cost_fen))) == 30
    assert db.scalar(select(MaterialRun.issue).where(MaterialRun.shard == 2)) == "budget_exhausted"
    for table in (LearningRecord, ReviewItem):
        assert db.scalar(select(func.count()).select_from(table)) == 0
