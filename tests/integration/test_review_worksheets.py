"""FEAT-014: worksheets follow the selected day plan without review side effects."""

import asyncio
import json
import logging
import re
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeoutError
from datetime import timedelta
from pathlib import Path
from threading import Barrier, Event
from time import monotonic, sleep

import pytest
from fastapi.testclient import TestClient
from push_kids.agent_processing.worksheet_contracts import (
    WorksheetGeneration,
    WorksheetGenerationError,
    WorksheetQuestion,
    WorksheetSource,
)
from push_kids.bootstrap.app import create_app
from push_kids.persistence.models import (
    Child,
    DailyReviewPlan,
    DailyReviewPlanItem,
    Family,
    KnowledgeItem,
    ReviewItem,
    Subject,
)
from push_kids.platform.config import Settings
from push_kids.platform.time import local_date
from push_kids.review_worksheets import worker as worksheet_worker_module
from push_kids.review_worksheets.clock import database_now
from push_kids.review_worksheets.models import ReviewWorksheet, ReviewWorksheetQuestion
from push_kids.review_worksheets.service import purge_data
from sqlalchemy import event, select


@pytest.fixture
def worksheet_app(tmp_path: Path):
    return create_app(
        Settings(
            PUSH_KIDS_ENV="test",
            PUSH_KIDS_DATABASE_URL="sqlite:///:memory:",
            PUSH_KIDS_MEDIA_ROOT=tmp_path / "uploads",
            PUSH_KIDS_AI_PROVIDER="test",
            PUSH_KIDS_RUN_WORKER=False,
            PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=False,
            PUSH_KIDS_REVIEW_WORKSHEETS_ENABLED=True,
        )
    )


@pytest.fixture
def worksheet_client(worksheet_app):
    with TestClient(worksheet_app) as client:
        yield client


def seed_plan(app, family: str, child_id: str) -> str:
    with app.state.database.session_factory() as db:
        plan = DailyReviewPlan(
            family_id=family,
            child_id=child_id,
            plan_date=local_date(),
            budget_minutes=15,
            total_minutes=3,
            due_count=1,
        )
        subject = Subject(family_id=family, child_id=child_id, name="数学", kind="learning")
        db.add_all([plan, subject])
        db.flush()
        knowledge = KnowledgeItem(
            family_id=family,
            child_id=child_id,
            subject_id=subject.id,
            name="分数大小比较",
            normalized_name="分数大小比较",
        )
        db.add(knowledge)
        db.flush()
        review = ReviewItem(
            family_id=family,
            child_id=child_id,
            knowledge_item_id=knowledge.id,
            due_date=local_date(),
        )
        db.add(review)
        db.flush()
        db.add(
            DailyReviewPlanItem(
                family_id=family,
                child_id=child_id,
                plan_id=plan.id,
                review_item_id=review.id,
                ordinal=0,
                estimated_minutes=3,
            )
        )
        db.commit()
        return plan.id


@pytest.mark.parametrize("operation", ["ensure", "retry"])
@pytest.mark.parametrize("membership_change", ["demote", "remove"])
@pytest.mark.parametrize("revocation_first", [True, False])
def test_file_sqlite_serializes_current_editor_with_worksheet_write(
    tmp_path, operation, membership_change, revocation_first
):
    app = create_app(
        Settings(
            PUSH_KIDS_ENV="test",
            PUSH_KIDS_DATABASE_URL=f"sqlite:///{tmp_path / 'worksheet-role.db'}",
            PUSH_KIDS_MEDIA_ROOT=tmp_path / "uploads",
            PUSH_KIDS_AI_PROVIDER="test",
            PUSH_KIDS_RUN_WORKER=False,
            PUSH_KIDS_REVIEW_WORKSHEETS_ENABLED=True,
        )
    )
    database = app.state.database
    manager = {"X-Debug-Actor": "worksheet-file-manager"}
    editor = {"X-Debug-Actor": "worksheet-file-editor"}
    with TestClient(app) as client:
        created = client.post(
            "/api/v1/families",
            headers={**manager, "Idempotency-Key": "worksheet-file-create"},
            json={
                "display_name": "合成家庭",
                "relationship_label": "家长",
                "child": {"name": "合成孩子"},
            },
        )
        assert created.status_code == 201
        child_id = created.json()["children"][0]["id"]
        invite = client.post(
            "/api/v1/families/current/invites",
            headers={**manager, "Idempotency-Key": "worksheet-file-invite"},
            json={"expires_in_hours": 24},
        )
        assert invite.status_code == 201
        requested = client.post(
            "/api/v1/family-requests",
            headers={**editor, "Idempotency-Key": "worksheet-file-join"},
            json={"token": invite.json()["token"], "relationship_label": "家长"},
        )
        assert requested.status_code == 201
        approved = client.post(
            f"/api/v1/family-requests/{requested.json()['id']}/approve",
            headers={**manager, "Idempotency-Key": "worksheet-file-approve"},
            json={"role": "editor"},
        )
        assert approved.status_code == 200
        member_path = f"/api/v1/families/current/members/{approved.json()['id']}"
        plan_id = seed_plan(app, created.json()["family"]["id"], child_id)
        path = f"/api/v1/children/{child_id}/review-worksheets/today"
        body = {"day": local_date().isoformat(), "plan_id": plan_id}
        write_path = path
        if operation == "retry":
            assert client.post(path, headers=editor, json=body).status_code == 200
            with database.session_factory() as db:
                row = db.scalar(select(ReviewWorksheet))
                assert row is not None
                row.state = "failed"
                row.attempts = row.failed_attempt = 2
                row.safe_error_code = "generation_unavailable"
                db.commit()
            write_path += "/retry"
            body["failed_attempt"] = 2

        arrived, resume, revoking = Event(), Event(), Event()
        write_connection = None

        def pause_worksheet():
            arrived.set()
            assert resume.wait(timeout=5)

        def before_begin(conn, _cursor, statement, _params, _ctx, _many):
            nonlocal write_connection
            if statement != "BEGIN IMMEDIATE":
                return
            if write_connection is not None:
                revoking.set()
                return
            write_connection = conn
            if revocation_first:
                pause_worksheet()

        def after_begin(conn, _cursor, statement, _params, _ctx, _many):
            if not revocation_first and statement == "BEGIN IMMEDIATE" and conn is write_connection:
                pause_worksheet()

        def revoke():
            if membership_change == "demote":
                return client.patch(member_path, headers=manager, json={"role": "viewer"})
            return client.delete(member_path, headers=manager)

        event.listen(database.engine, "before_cursor_execute", before_begin)
        event.listen(database.engine, "after_cursor_execute", after_begin)
        try:
            with ThreadPoolExecutor(max_workers=2) as pool:
                writing = pool.submit(client.post, write_path, headers=editor, json=body)
                try:
                    assert arrived.wait(timeout=5)
                    revocation = pool.submit(revoke)
                    assert revoking.wait(timeout=5)
                    if revocation_first:
                        assert revocation.result(timeout=5).status_code in {200, 204}
                    else:
                        # On a separate physical connection the write must wait for the
                        # worksheet's permission check AND lasting write to complete.
                        with pytest.raises(FutureTimeoutError):
                            revocation.result(timeout=0.5)
                finally:
                    resume.set()
                assert writing.result(timeout=5).status_code == (403 if revocation_first else 200)
                assert revocation.result(timeout=5).status_code == (
                    200 if membership_change == "demote" else 204
                )
        finally:
            event.remove(database.engine, "before_cursor_execute", before_begin)
            event.remove(database.engine, "after_cursor_execute", after_begin)

        assert client.post(write_path, headers=editor, json=body).status_code == 403
        with database.session_factory() as db:
            row = db.scalar(select(ReviewWorksheet))
            if revocation_first and operation == "ensure":
                assert row is None
            else:
                assert row is not None
                assert row.state == ("failed" if revocation_first else "queued")
                assert row.explicit_retries == int(operation == "retry" and not revocation_first)


def test_real_family_roles_scope_and_archive_for_worksheet(worksheet_app, worksheet_client):
    def actor(name: str, key: str | None = None) -> dict[str, str]:
        headers = {"X-Debug-Actor": name}
        if key is not None:
            headers["Idempotency-Key"] = key
        return headers

    created = worksheet_client.post(
        "/api/v1/families",
        headers=actor("worksheet-manager", "worksheet-create-family"),
        json={
            "display_name": "题单家庭",
            "relationship_label": "妈妈",
            "child": {"name": "小雨", "grade": "小学二年级", "daily_budget_minutes": 15},
        },
    )
    assert created.status_code == 201
    family_id = created.json()["family"]["id"]
    child_id = created.json()["children"][0]["id"]
    plan_id = seed_plan(worksheet_app, family_id, child_id)
    sibling = worksheet_client.post(
        "/api/v1/children", headers=actor("worksheet-manager"), json={"name": "小星"}
    )
    assert sibling.status_code == 201
    sibling_plan_id = seed_plan(worksheet_app, family_id, sibling.json()["id"])
    foreign = worksheet_client.post(
        "/api/v1/families",
        headers=actor("worksheet-foreign", "worksheet-create-foreign"),
        json={
            "display_name": "另一家庭",
            "relationship_label": "爸爸",
            "child": {"name": "外家孩子", "daily_budget_minutes": 15},
        },
    )
    assert foreign.status_code == 201
    foreign_plan_id = seed_plan(
        worksheet_app, foreign.json()["family"]["id"], foreign.json()["children"][0]["id"]
    )

    for member, role in (("worksheet-viewer", "viewer"), ("worksheet-editor", "editor")):
        invite = worksheet_client.post(
            "/api/v1/families/current/invites",
            headers=actor("worksheet-manager", f"worksheet-invite-{role}"),
            json={"expires_in_hours": 24},
        )
        assert invite.status_code == 201
        request = worksheet_client.post(
            "/api/v1/family-requests",
            headers=actor(member, f"worksheet-join-{role}"),
            json={"token": invite.json()["token"], "relationship_label": role},
        )
        assert request.status_code == 201
        approved = worksheet_client.post(
            f"/api/v1/family-requests/{request.json()['id']}/approve",
            headers=actor("worksheet-manager", f"worksheet-approve-{role}"),
            json={"role": role},
        )
        assert approved.status_code == 200 and approved.json()["role"] == role

    path = f"/api/v1/children/{child_id}/review-worksheets/today"
    body = {"day": local_date().isoformat(), "plan_id": plan_id}
    viewer = actor("worksheet-viewer")
    editor = actor("worksheet-editor")
    assert worksheet_client.post(path, headers=viewer, json=body).status_code == 403
    assert (
        worksheet_client.post(
            path + "/retry", headers=viewer, json={**body, "failed_attempt": 1}
        ).status_code
        == 403
    )
    for wrong_plan_id in (sibling_plan_id, foreign_plan_id):
        wrong = {**body, "plan_id": wrong_plan_id}
        assert worksheet_client.get(path, headers=viewer, params=wrong).status_code == 404
        assert worksheet_client.post(path, headers=editor, json=wrong).status_code == 404
    assert worksheet_client.post(path, headers=editor, json=body).status_code == 200
    assert asyncio.run(worksheet_app.state.worksheet_worker.process_one()) is True
    read = worksheet_client.get(path, headers=viewer, params={**body, "include_questions": True})
    assert read.status_code == 200
    assert read.json()["state"] == "succeeded"
    assert len(read.json()["questions"]) == 1
    archived = worksheet_client.post(
        f"/api/v1/children/{child_id}/archive", headers=actor("worksheet-manager")
    )
    assert archived.status_code == 200
    assert worksheet_client.get(path, headers=viewer, params=body).status_code == 409


def test_today_worksheet_starts_once_and_keeps_review_unchanged(
    worksheet_app, worksheet_client, family_headers
):
    child = worksheet_client.post(
        "/api/v1/children",
        headers=family_headers,
        json={"name": "小雨", "grade": "小学二年级"},
    ).json()
    plan_id = seed_plan(worksheet_app, family_headers["X-Family-ID"], child["id"])
    path = f"/api/v1/children/{child['id']}/review-worksheets/today"
    params = {"day": local_date().isoformat(), "plan_id": plan_id}
    dashboard = worksheet_client.get(
        f"/api/v1/children/{child['id']}/dashboard", headers=family_headers
    )
    assert dashboard.status_code == 200
    assert dashboard.json()["review_worksheet_enabled"] is True
    idle = worksheet_client.get(path, headers=family_headers, params=params)
    assert idle.status_code == 200
    assert idle.json()["state"] == "idle"
    first = worksheet_client.post(path, headers=family_headers, json=params)
    replay = worksheet_client.post(path, headers=family_headers, json=params)
    assert first.status_code == replay.status_code == 200
    assert first.json()["state"] == replay.json()["state"] == "queued"
    assert first.json()["question_count"] == replay.json()["question_count"] == 1
    with worksheet_app.state.database.session_factory() as db:
        review = db.query(ReviewItem).one()
        assert review.review_count == 0
        assert review.last_feedback is None


def test_worker_persists_questions_and_invalidated_plan_items_disappear(
    worksheet_app, worksheet_client, family_headers
):
    child = worksheet_client.post(
        "/api/v1/children", headers=family_headers, json={"name": "小雨"}
    ).json()
    plan_id = seed_plan(worksheet_app, family_headers["X-Family-ID"], child["id"])
    path = f"/api/v1/children/{child['id']}/review-worksheets/today"
    params = {"day": local_date().isoformat(), "plan_id": plan_id}
    assert worksheet_client.post(path, headers=family_headers, json=params).status_code == 200
    assert asyncio.run(worksheet_app.state.worksheet_worker.process_one()) is True
    ready = worksheet_client.get(
        path, headers=family_headers, params={**params, "include_questions": True}
    )
    assert ready.status_code == 200
    payload = ready.json()
    assert payload["state"] == "succeeded"
    assert payload["question_count"] == len(payload["questions"]) == 1
    assert payload["questions"][0]["knowledge_name"] == "分数大小比较"
    assert payload["questions"][0]["answer"]
    assert payload["questions"][0]["source"] is None
    with worksheet_app.state.database.session_factory() as db:
        db.query(DailyReviewPlanItem).one().state = "rescheduled"
        db.commit()
    removed = worksheet_client.get(
        path, headers=family_headers, params={**params, "include_questions": True}
    )
    assert removed.json()["state"] == "empty"
    assert removed.json()["questions"] == []


def test_scope_day_and_archived_profile_reject_generation(
    worksheet_app, worksheet_client, family_headers
):
    child = worksheet_client.post(
        "/api/v1/children", headers=family_headers, json={"name": "小雨"}
    ).json()
    plan_id = seed_plan(worksheet_app, family_headers["X-Family-ID"], child["id"])
    path = f"/api/v1/children/{child['id']}/review-worksheets/today"
    body = {"day": local_date().isoformat(), "plan_id": plan_id}
    other = worksheet_client.get(path, headers={"X-Family-ID": "other-family"}, params=body)
    assert other.status_code == 404
    past = worksheet_client.post(path, headers=family_headers, json={**body, "day": "2020-01-01"})
    assert past.status_code == 409
    with worksheet_app.state.database.session_factory() as db:
        db.query(Subject).one().active = False
        db.commit()
    assert worksheet_client.post(path, headers=family_headers, json=body).json()["state"] == "empty"
    with worksheet_app.state.database.session_factory() as db:
        db.query(Subject).one().active = True
        db.query(Child).one().active = False
        db.commit()
    assert worksheet_client.post(path, headers=family_headers, json=body).status_code == 409


class FailingProvider:
    async def generate(self, *args, **kwargs):
        raise WorksheetGenerationError("network", retryable=True)


def exercise_retry_overlap_and_restart(app):
    with TestClient(app) as client:
        headers = {"X-Family-ID": "worksheet-restart-synthetic"}
        child = client.post("/api/v1/children", headers=headers, json={"name": "合成孩子"}).json()
        plan_id = seed_plan(app, headers["X-Family-ID"], child["id"])
        path = f"/api/v1/children/{child['id']}/review-worksheets/today"
        scope = {"day": local_date().isoformat(), "plan_id": plan_id}
        assert client.post(path, headers=headers, json=scope).status_code == 200
        original = app.state.worksheet_worker
        original.provider = FailingProvider()
        assert asyncio.run(original.process_one())
        with app.state.database.session_factory() as db:
            row = db.scalar(select(ReviewWorksheet))
            row.available_at = database_now(db) - timedelta(seconds=1)
            db.commit()
        assert asyncio.run(original.process_one())
        assert client.get(path, headers=headers, params=scope).json()["failed_attempt"] == 2

        gate = Barrier(2)

        def retry(_):
            gate.wait(timeout=10)
            return client.post(
                path + "/retry", headers=headers, json={**scope, "failed_attempt": 2}
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            replies = list(pool.map(retry, range(2)))
        assert sorted(reply.status_code for reply in replies) == [200, 409]
        with app.state.database.session_factory() as db:
            row = db.scalar(select(ReviewWorksheet))
            assert (row.state, row.attempts, row.explicit_retries) == ("queued", 2, 1)

    # A new app and database engine on the same file/schema simulate process restart.
    restarted = create_app(app.state.settings)
    with TestClient(restarted) as client:
        assert restarted.state.worksheet_worker is not original
        assert restarted.state.database.engine is not app.state.database.engine
        assert asyncio.run(restarted.state.worksheet_worker.process_one())
        result = client.get(path, headers=headers, params={**scope, "include_questions": True})
        assert result.status_code == 200 and result.json()["state"] == "succeeded"
        assert len(result.json()["questions"]) == 1
        with restarted.state.database.session_factory() as db:
            row = db.scalar(select(ReviewWorksheet))
            assert (row.attempts, row.explicit_retries, row.lease_token) == (3, 1, None)
        assert not asyncio.run(restarted.state.worksheet_worker.process_one())


def test_file_sqlite_retry_overlap_and_restart(tmp_path):
    app = create_app(
        Settings(
            PUSH_KIDS_ENV="test",
            PUSH_KIDS_DATABASE_URL=f"sqlite:///{tmp_path / 'worksheet.db'}",
            PUSH_KIDS_MEDIA_ROOT=tmp_path / "uploads",
            PUSH_KIDS_AI_PROVIDER="test",
            PUSH_KIDS_RUN_WORKER=False,
            PUSH_KIDS_REVIEW_WORKSHEETS_ENABLED=True,
        )
    )
    exercise_retry_overlap_and_restart(app)


def test_failed_attempt_retry_is_versioned_and_limited(
    worksheet_app, worksheet_client, family_headers
):
    child = worksheet_client.post(
        "/api/v1/children", headers=family_headers, json={"name": "小雨"}
    ).json()
    plan_id = seed_plan(worksheet_app, family_headers["X-Family-ID"], child["id"])
    path = f"/api/v1/children/{child['id']}/review-worksheets/today"
    body = {"day": local_date().isoformat(), "plan_id": plan_id}
    worksheet_client.post(path, headers=family_headers, json=body)
    worker = worksheet_app.state.worksheet_worker
    worker.provider = FailingProvider()
    assert asyncio.run(worker.process_one()) is True
    with worksheet_app.state.database.session_factory() as db:
        worksheet = db.scalar(select(ReviewWorksheet))
        assert worksheet.state == "queued" and worksheet.attempts == 1
        worksheet.available_at = database_now(db) - timedelta(seconds=1)
        db.commit()
    assert asyncio.run(worker.process_one()) is True
    failed = worksheet_client.get(path, headers=family_headers, params=body).json()
    assert failed["state"] == "failed"
    assert failed["failed_attempt"] == 2
    assert failed["available_retry"] is True
    retry = worksheet_client.post(
        path + "/retry", headers=family_headers, json={**body, "failed_attempt": 2}
    )
    assert retry.status_code == 200 and retry.json()["state"] == "queued"
    assert (
        worksheet_client.post(
            path + "/retry", headers=family_headers, json={**body, "failed_attempt": 2}
        ).status_code
        == 409
    )
    assert asyncio.run(worker.process_one()) is True
    ended = worksheet_client.get(path, headers=family_headers, params=body).json()
    assert ended["state"] == "failed"
    assert ended["available_retry"] is False
    with worksheet_app.state.database.session_factory() as db:
        assert db.scalar(select(ReviewWorksheet)).attempts == 3
        assert db.scalar(select(ReviewWorksheetQuestion)).prompt is None


def test_stale_lease_cannot_overwrite_new_attempt(worksheet_app, worksheet_client, family_headers):
    child = worksheet_client.post(
        "/api/v1/children", headers=family_headers, json={"name": "小雨"}
    ).json()
    plan_id = seed_plan(worksheet_app, family_headers["X-Family-ID"], child["id"])
    path = f"/api/v1/children/{child['id']}/review-worksheets/today"
    body = {"day": local_date().isoformat(), "plan_id": plan_id}
    worksheet_client.post(path, headers=family_headers, json=body)
    worker = worksheet_app.state.worksheet_worker
    first = worker._claim_one()
    assert first is not None
    with worksheet_app.state.database.session_factory() as db:
        worksheet = db.scalar(select(ReviewWorksheet))
        worksheet.lease_until = database_now(db) - timedelta(seconds=1)
        db.commit()
    second = worker._claim_one()
    assert second is not None and second.token != first.token
    result = WorksheetGeneration(
        questions=(
            WorksheetQuestion(
                alias="q1",
                question_type="oral",
                prompt="说出一个例子",
                answer="一个例子",
                explanation="说明理由",
            ),
        ),
        search_status="not_requested",
        search_calls=0,
        generation_calls=1,
    )
    worker._complete(first, result)
    with worksheet_app.state.database.session_factory() as db:
        assert db.scalar(select(ReviewWorksheet)).state == "running"
    worker._complete(second, result)
    current = worksheet_client.get(path, headers=family_headers, params=body)
    assert current.json()["state"] == "succeeded"


def test_cloud_flag_requires_separate_executor_decision():
    settings = Settings(PUSH_KIDS_ENV="cloud", PUSH_KIDS_REVIEW_WORKSHEETS_ENABLED=True)
    with pytest.raises(ValueError, match="持久执行器"):
        settings.validate_cloud_runtime()
    local_without_worker = Settings(
        PUSH_KIDS_ENV="development",
        PUSH_KIDS_RUN_WORKER=False,
        PUSH_KIDS_REVIEW_WORKSHEETS_ENABLED=True,
    )
    with pytest.raises(ValueError, match="本地执行器"):
        create_app(local_without_worker)


def test_disabled_flag_hides_dashboard_capability(client, child, family_headers):
    path = f"/api/v1/children/{child['id']}/dashboard"
    result = client.get(path, headers=family_headers)
    assert result.status_code == 200
    assert result.json()["review_worksheet_enabled"] is False


def test_owner_purge_removes_worksheet_before_planning_rows(
    worksheet_app, worksheet_client, family_headers
):
    child = worksheet_client.post(
        "/api/v1/children", headers=family_headers, json={"name": "小雨"}
    ).json()
    family = family_headers["X-Family-ID"]
    plan_id = seed_plan(worksheet_app, family, child["id"])
    path = f"/api/v1/children/{child['id']}/review-worksheets/today"
    worksheet_client.post(
        path,
        headers=family_headers,
        json={"day": local_date().isoformat(), "plan_id": plan_id},
    )
    with worksheet_app.state.database.session_factory() as db:
        purge_data(db, family, child["id"])
        db.commit()
        assert db.scalar(select(ReviewWorksheet)) is None
        assert db.scalar(select(ReviewWorksheetQuestion)) is None


def test_120_item_plan_keeps_six_question_and_query_budgets(
    worksheet_app, worksheet_client, family_headers
):
    child = worksheet_client.post(
        "/api/v1/children", headers=family_headers, json={"name": "合成孩子"}
    ).json()
    family = family_headers["X-Family-ID"]
    plan_id = seed_plan(worksheet_app, family, child["id"])
    with worksheet_app.state.database.session_factory() as db:
        subject = db.scalar(select(Subject).where(Subject.family_id == family))
        for ordinal in range(1, 120):
            knowledge = KnowledgeItem(
                family_id=family,
                child_id=child["id"],
                subject_id=subject.id,
                name=f"合成知识{ordinal}",
                normalized_name=f"合成知识{ordinal}",
            )
            db.add(knowledge)
            db.flush()
            review = ReviewItem(
                family_id=family,
                child_id=child["id"],
                knowledge_item_id=knowledge.id,
                due_date=local_date(),
            )
            db.add(review)
            db.flush()
            db.add(
                DailyReviewPlanItem(
                    family_id=family,
                    child_id=child["id"],
                    plan_id=plan_id,
                    review_item_id=review.id,
                    ordinal=ordinal,
                    estimated_minutes=1,
                )
            )
        db.commit()
    path = f"/api/v1/children/{child['id']}/review-worksheets/today"
    body = {"day": local_date().isoformat(), "plan_id": plan_id}
    statements = []

    def capture(_conn, _cursor, statement, _params, _context, _many):
        statements.append(statement)

    engine = worksheet_app.state.database.engine
    event.listen(engine, "before_cursor_execute", capture)
    try:
        response = worksheet_client.post(path, headers=family_headers, json=body)
        assert response.status_code == 200
        assert response.json()["eligible_count"] == 120
        assert response.json()["question_count"] == 6
        # Includes the fresh post-commit scope read; no SELECT scales with 120 items.
        assert len([sql for sql in statements if sql.lstrip().upper().startswith("SELECT")]) <= 16
    finally:
        event.remove(engine, "before_cursor_execute", capture)
    assert asyncio.run(worksheet_app.state.worksheet_worker.process_one()) is True
    response = worksheet_client.get(
        path, headers=family_headers, params={**body, "include_questions": True}
    )
    assert response.status_code == 200
    assert len(response.json()["questions"]) == 6
    assert len(response.content) <= 24 * 1024


@pytest.mark.parametrize("display_char", ["𠀄", "\x00"])
def test_six_max_length_questions_keep_the_http_byte_budget(
    worksheet_app, worksheet_client, family_headers, display_char
):
    child = worksheet_client.post(
        "/api/v1/children", headers=family_headers, json={"name": "合成孩子"}
    ).json()
    family = family_headers["X-Family-ID"]
    plan_id = seed_plan(worksheet_app, family, child["id"])
    with worksheet_app.state.database.session_factory() as db:
        subject = db.scalar(select(Subject).where(Subject.family_id == family))
        subject.name = "学" + display_char * 38 + "科"
        for ordinal in range(6):
            title = f"点{ordinal}{display_char * 117}终"
            if ordinal == 0:
                knowledge = db.scalar(
                    select(KnowledgeItem).where(KnowledgeItem.family_id == family)
                )
                knowledge.name = title
                continue
            knowledge = KnowledgeItem(
                family_id=family,
                child_id=child["id"],
                subject_id=subject.id,
                name=title,
                normalized_name=f"知识{ordinal}",
            )
            db.add(knowledge)
            db.flush()
            review = ReviewItem(
                family_id=family,
                child_id=child["id"],
                knowledge_item_id=knowledge.id,
                due_date=local_date(),
            )
            db.add(review)
            db.flush()
            db.add(
                DailyReviewPlanItem(
                    family_id=family,
                    child_id=child["id"],
                    plan_id=plan_id,
                    review_item_id=review.id,
                    ordinal=ordinal,
                    estimated_minutes=1,
                )
            )
        db.commit()

    class LongQuestionProvider:
        async def generate(self, inputs, *args, **kwargs):
            result = WorksheetGeneration(
                questions=tuple(
                    WorksheetQuestion(
                        alias=item.alias,
                        question_type="short_answer",
                        prompt="𠀀" * 240,
                        answer="𠀁" * 120,
                        explanation="𠀂" * 240,
                        source=WorksheetSource(
                            title="𠀃" * 120,
                            url="https://example.org/" + "a" * 1580,
                            domain="example.org",
                        )
                        if index < 2
                        else None,
                    )
                    for index, item in enumerate(inputs)
                ),
                search_status="used",
                search_calls=1,
                generation_calls=1,
            )
            generation_bytes = len(json.dumps(result.model_dump(), ensure_ascii=False).encode())
            assert 19 * 1024 - 128 <= generation_bytes <= 19 * 1024
            return result

    path = f"/api/v1/children/{child['id']}/review-worksheets/today"
    scope = {"day": local_date().isoformat(), "plan_id": plan_id}
    worker = worksheet_app.state.worksheet_worker
    worker.provider = LongQuestionProvider()
    assert worksheet_client.post(path, headers=family_headers, json=scope).status_code == 200
    assert asyncio.run(worker.process_one())
    response = worksheet_client.get(
        path, headers=family_headers, params={**scope, "include_questions": True}
    )
    assert response.status_code == 200
    questions = response.json()["questions"]
    assert len(questions) == 6 and sum(q["source"] is not None for q in questions) == 2
    expected_char = "" if display_char == "\x00" else display_char
    assert all(q["subject_name"] == "学" + expected_char * 38 + "科" for q in questions)
    assert 19 * 1024 < len(response.content) <= 24 * 1024


def test_file_sqlite_overlap_creates_and_claims_only_once(tmp_path):
    app = create_app(
        Settings(
            PUSH_KIDS_ENV="test",
            PUSH_KIDS_DATABASE_URL=f"sqlite:///{tmp_path / 'worksheet.db'}",
            PUSH_KIDS_MEDIA_ROOT=tmp_path / "uploads",
            PUSH_KIDS_AI_PROVIDER="test",
            PUSH_KIDS_RUN_WORKER=False,
            PUSH_KIDS_REVIEW_WORKSHEETS_ENABLED=True,
        )
    )
    with TestClient(app) as client:
        headers = {"X-Family-ID": "worksheet-concurrent"}
        child = client.post("/api/v1/children", headers=headers, json={"name": "合成孩子"}).json()
        plan_id = seed_plan(app, headers["X-Family-ID"], child["id"])
        path = f"/api/v1/children/{child['id']}/review-worksheets/today"
        body = {"day": local_date().isoformat(), "plan_id": plan_id}
        gate = Barrier(2)

        def ensure(_):
            gate.wait(timeout=10)
            return client.post(path, headers=headers, json=body)

        with ThreadPoolExecutor(max_workers=2) as pool:
            replies = list(pool.map(ensure, range(2)))
        assert all(reply.status_code == 200 for reply in replies), [r.text for r in replies]
        with app.state.database.session_factory() as db:
            assert len(list(db.scalars(select(ReviewWorksheet)))) == 1
        worker = app.state.worksheet_worker
        claim_gate = Barrier(2)

        def claim(_):
            claim_gate.wait(timeout=10)
            return worker._claim_one()

        with ThreadPoolExecutor(max_workers=2) as pool:
            claims = list(pool.map(claim, range(2)))
        assert len([item for item in claims if item is not None]) == 1


def test_completed_before_first_open_has_no_reservation(
    worksheet_app, worksheet_client, family_headers
):
    child = worksheet_client.post(
        "/api/v1/children", headers=family_headers, json={"name": "合成孩子"}
    ).json()
    plan_id = seed_plan(worksheet_app, family_headers["X-Family-ID"], child["id"])
    with worksheet_app.state.database.session_factory() as db:
        db.scalar(select(DailyReviewPlanItem)).state = "complete"
        db.commit()
    path = f"/api/v1/children/{child['id']}/review-worksheets/today"
    body = {"day": local_date().isoformat(), "plan_id": plan_id}
    for method in ("get", "post"):
        response = (
            worksheet_client.get(path, headers=family_headers, params=body)
            if method == "get"
            else worksheet_client.post(path, headers=family_headers, json=body)
        )
        assert response.status_code == 200
        assert response.json()["state"] == "empty"
        assert response.json()["eligible_count"] == 0
    with worksheet_app.state.database.session_factory() as db:
        assert db.scalar(select(ReviewWorksheet)) is None


def test_family_tombstone_cancels_late_writeback(worksheet_app, worksheet_client, family_headers):
    family = family_headers["X-Family-ID"]
    child = worksheet_client.post(
        "/api/v1/children", headers=family_headers, json={"name": "合成孩子"}
    ).json()
    plan_id = seed_plan(worksheet_app, family, child["id"])
    path = f"/api/v1/children/{child['id']}/review-worksheets/today"
    body = {"day": local_date().isoformat(), "plan_id": plan_id}
    assert worksheet_client.post(path, headers=family_headers, json=body).status_code == 200
    worker = worksheet_app.state.worksheet_worker
    claim = worker._claim_one()
    assert claim is not None
    with worksheet_app.state.database.session_factory() as db:
        db.add(Family(id=family, display_name="合成家庭", status="deleting"))
        db.commit()
    result = WorksheetGeneration(
        questions=(
            WorksheetQuestion(
                alias="q1",
                question_type="oral",
                prompt="说出例子",
                answer="合适例子",
                explanation="理由正确",
            ),
        ),
        search_status="not_requested",
        search_calls=0,
        generation_calls=1,
    )
    worker._complete(claim, result)
    with worksheet_app.state.database.session_factory() as db:
        worksheet = db.scalar(select(ReviewWorksheet))
        assert worksheet.state == "cancelled"
        assert db.scalar(select(ReviewWorksheetQuestion)).prompt is None


def test_plan_removal_during_generation_cancels_writeback(
    worksheet_app, worksheet_client, family_headers
):
    child = worksheet_client.post(
        "/api/v1/children", headers=family_headers, json={"name": "合成孩子"}
    ).json()
    plan_id = seed_plan(worksheet_app, family_headers["X-Family-ID"], child["id"])
    path = f"/api/v1/children/{child['id']}/review-worksheets/today"
    worksheet_client.post(
        path,
        headers=family_headers,
        json={"day": local_date().isoformat(), "plan_id": plan_id},
    )
    worker = worksheet_app.state.worksheet_worker
    claim = worker._claim_one()
    assert claim is not None
    with worksheet_app.state.database.session_factory() as db:
        db.scalar(select(DailyReviewPlanItem)).state = "rescheduled"
        db.commit()
    result = WorksheetGeneration(
        questions=(
            WorksheetQuestion(
                alias="q1",
                question_type="oral",
                prompt="说出例子",
                answer="合适例子",
                explanation="理由正确",
            ),
        ),
        search_status="not_requested",
        search_calls=0,
        generation_calls=1,
    )
    worker._complete(claim, result)
    with worksheet_app.state.database.session_factory() as db:
        assert db.scalar(select(ReviewWorksheet)).state == "cancelled"
        assert db.scalar(select(ReviewWorksheetQuestion)) is None


@pytest.mark.parametrize("disable_before_claim", [True, False])
def test_subject_reenable_never_resurrects_blank_reserved_question(
    worksheet_app, worksheet_client, family_headers, disable_before_claim
):
    family = family_headers["X-Family-ID"]
    child = worksheet_client.post(
        "/api/v1/children", headers=family_headers, json={"name": "合成孩子"}
    ).json()
    plan_id = seed_plan(worksheet_app, family, child["id"])
    with worksheet_app.state.database.session_factory() as db:
        subject = Subject(family_id=family, child_id=child["id"], name="语文", kind="learning")
        db.add(subject)
        db.flush()
        knowledge = KnowledgeItem(
            family_id=family,
            child_id=child["id"],
            subject_id=subject.id,
            name="部首查字典",
            normalized_name="部首查字典",
        )
        db.add(knowledge)
        db.flush()
        review = ReviewItem(
            family_id=family,
            child_id=child["id"],
            knowledge_item_id=knowledge.id,
            due_date=local_date(),
        )
        db.add(review)
        db.flush()
        db.add(
            DailyReviewPlanItem(
                family_id=family,
                child_id=child["id"],
                plan_id=plan_id,
                review_item_id=review.id,
                ordinal=1,
                estimated_minutes=3,
            )
        )
        subject_id = subject.id
        db.commit()
    path = f"/api/v1/children/{child['id']}/review-worksheets/today"
    body = {"day": local_date().isoformat(), "plan_id": plan_id}
    reserved = worksheet_client.post(path, headers=family_headers, json=body)
    assert reserved.status_code == 200
    assert reserved.json()["question_count"] == 2
    subject_path = f"/api/v1/subjects/{subject_id}"
    if disable_before_claim:
        assert (
            worksheet_client.patch(
                subject_path, headers=family_headers, json={"active": False}
            ).status_code
            == 200
        )
    worker = worksheet_app.state.worksheet_worker
    claim = worker._claim_one()
    assert claim is not None
    if not disable_before_claim:
        assert (
            worksheet_client.patch(
                subject_path, headers=family_headers, json={"active": False}
            ).status_code
            == 200
        )
    result = WorksheetGeneration(
        questions=tuple(
            WorksheetQuestion(
                alias=item.alias,
                question_type="oral",
                prompt=f"请说明{item.alias}",
                answer=f"答案{item.alias}",
                explanation=f"解析{item.alias}",
            )
            for item in claim.inputs
        ),
        search_status="not_requested",
        search_calls=0,
        generation_calls=1,
    )
    worker._complete(claim, result)
    disabled = worksheet_client.get(
        path, headers=family_headers, params={**body, "include_questions": True}
    )
    assert disabled.status_code == 200
    assert disabled.json()["state"] == "succeeded"
    assert len(disabled.json()["questions"]) == 1
    assert (
        worksheet_client.patch(
            subject_path, headers=family_headers, json={"active": True}
        ).status_code
        == 200
    )
    for include_questions in (False, True):
        restored = worksheet_client.get(
            path,
            headers=family_headers,
            params={**body, "include_questions": include_questions},
        )
        assert restored.status_code == 200
        assert restored.json()["state"] == "succeeded"
        assert restored.json()["question_count"] == 1
        if include_questions:
            assert [item["knowledge_name"] for item in restored.json()["questions"]] == [
                "分数大小比较"
            ]


def test_corrupt_succeeded_row_still_fails_loudly(worksheet_app, worksheet_client, family_headers):
    child = worksheet_client.post(
        "/api/v1/children", headers=family_headers, json={"name": "合成孩子"}
    ).json()
    plan_id = seed_plan(worksheet_app, family_headers["X-Family-ID"], child["id"])
    path = f"/api/v1/children/{child['id']}/review-worksheets/today"
    body = {"day": local_date().isoformat(), "plan_id": plan_id}
    assert worksheet_client.post(path, headers=family_headers, json=body).status_code == 200
    assert asyncio.run(worksheet_app.state.worksheet_worker.process_one()) is True
    with worksheet_app.state.database.session_factory() as db:
        db.scalar(select(ReviewWorksheetQuestion)).prompt = None
        db.commit()
    with pytest.raises(RuntimeError, match="stored worksheet is incomplete"):
        worksheet_client.get(path, headers=family_headers, params=body)


def test_unsafe_provider_source_is_not_persisted(worksheet_app, worksheet_client, family_headers):
    child = worksheet_client.post(
        "/api/v1/children", headers=family_headers, json={"name": "合成孩子"}
    ).json()
    plan_id = seed_plan(worksheet_app, family_headers["X-Family-ID"], child["id"])
    path = f"/api/v1/children/{child['id']}/review-worksheets/today"
    worksheet_client.post(
        path,
        headers=family_headers,
        json={"day": local_date().isoformat(), "plan_id": plan_id},
    )
    worker = worksheet_app.state.worksheet_worker
    claim = worker._claim_one()
    assert claim is not None
    result = WorksheetGeneration(
        questions=(
            WorksheetQuestion(
                alias="q1",
                question_type="oral",
                prompt="说出例子",
                answer="合适例子",
                explanation="理由正确",
                source=WorksheetSource(
                    title="私网", domain="127.0.0.1", url="https://127.0.0.1/private"
                ),
            ),
        ),
        search_status="used",
        search_calls=1,
        generation_calls=1,
    )
    worker._complete(claim, result)
    with worksheet_app.state.database.session_factory() as db:
        assert db.scalar(select(ReviewWorksheet)).state == "failed"
        assert db.scalar(select(ReviewWorksheetQuestion)).source_url is None


def test_expired_cleanup_is_bounded_to_fifty_rows(worksheet_app, worksheet_client, family_headers):
    child = worksheet_client.post(
        "/api/v1/children", headers=family_headers, json={"name": "合成孩子"}
    ).json()
    plan_id = seed_plan(worksheet_app, family_headers["X-Family-ID"], child["id"])
    with worksheet_app.state.database.session_factory() as db:
        for days in range(1, 52):
            db.add(
                ReviewWorksheet(
                    family_id=family_headers["X-Family-ID"],
                    child_id=child["id"],
                    plan_id=plan_id,
                    plan_date=local_date() - timedelta(days=days),
                    state="cancelled",
                    available_at=database_now(db),
                )
            )
        db.commit()
    worker = worksheet_app.state.worksheet_worker
    assert worker.purge_expired() == 50
    assert worker.purge_expired() == 1
    assert worker.purge_expired() == 0


def test_unknown_grade_turns_off_public_search_for_generation(
    worksheet_app, worksheet_client, family_headers
):
    child = worksheet_client.post(
        "/api/v1/children", headers=family_headers, json={"name": "合成孩子"}
    ).json()
    plan_id = seed_plan(worksheet_app, family_headers["X-Family-ID"], child["id"])
    with worksheet_app.state.database.session_factory() as db:
        db.scalar(select(Child)).grade = "历史未知年级"
        db.commit()
    path = f"/api/v1/children/{child['id']}/review-worksheets/today"
    worksheet_client.post(
        path,
        headers=family_headers,
        json={"day": local_date().isoformat(), "plan_id": plan_id},
    )

    class RecordingProvider:
        received = None

        async def generate(self, inputs, grade, *, search_enabled, known_names, deadline):
            self.received = (grade, search_enabled)
            return WorksheetGeneration(
                questions=(
                    WorksheetQuestion(
                        alias=inputs[0].alias,
                        question_type="oral",
                        prompt="说出例子",
                        answer="合适例子",
                        explanation="说明理由",
                    ),
                ),
                search_status="not_requested",
                search_calls=0,
                generation_calls=1,
            )

    provider = RecordingProvider()
    worker = worksheet_app.state.worksheet_worker
    worker.provider = provider
    assert asyncio.run(worker.process_one()) is True
    assert provider.received == (None, False)


def test_cleanup_owner_runs_when_feature_flag_is_off(app, client, family_headers):
    child = client.post(
        "/api/v1/children", headers=family_headers, json={"name": "合成孩子"}
    ).json()
    plan_id = seed_plan(app, family_headers["X-Family-ID"], child["id"])
    with app.state.database.session_factory() as db:
        db.add(
            ReviewWorksheet(
                family_id=family_headers["X-Family-ID"],
                child_id=child["id"],
                plan_id=plan_id,
                plan_date=local_date() - timedelta(days=1),
                state="cancelled",
                available_at=database_now(db),
            )
        )
        db.commit()
    assert app.state.worksheet_worker is not None
    assert app.state.worksheet_worker.purge_expired() == 1


def test_worker_sqlite_lock_does_not_block_unrelated_event_loop_heartbeat(tmp_path, monkeypatch):
    app = create_app(
        Settings(
            PUSH_KIDS_ENV="test",
            PUSH_KIDS_DATABASE_URL=f"sqlite:///{tmp_path / 'worksheet-heartbeat.db'}",
            PUSH_KIDS_MEDIA_ROOT=tmp_path / "uploads",
            PUSH_KIDS_AI_PROVIDER="test",
            PUSH_KIDS_RUN_WORKER=False,
            PUSH_KIDS_REVIEW_WORKSHEETS_ENABLED=True,
        )
    )
    with TestClient(app) as client:
        headers = {"X-Family-ID": "worksheet-heartbeat"}
        child = client.post("/api/v1/children", headers=headers, json={"name": "合成孩子"}).json()
        plan_id = seed_plan(app, headers["X-Family-ID"], child["id"])
        response = client.post(
            f"/api/v1/children/{child['id']}/review-worksheets/today",
            headers=headers,
            json={"day": local_date().isoformat(), "plan_id": plan_id},
        )
        assert response.status_code == 200 and response.json()["state"] == "queued"
        worker = app.state.worksheet_worker
        worker._maintenance_at = monotonic() + 60
        acquired, attempted, release = Event(), Event(), Event()
        original_begin = worksheet_worker_module.begin_sqlite_write

        def marked_begin(db):
            attempted.set()
            return original_begin(db)

        monkeypatch.setattr(worksheet_worker_module, "begin_sqlite_write", marked_begin)

        def hold_write_lock():
            with app.state.database.engine.connect() as connection:
                connection.exec_driver_sql("BEGIN IMMEDIATE")
                acquired.set()
                assert release.wait(timeout=5)
                connection.rollback()

        def release_after_actual_contention():
            assert attempted.wait(timeout=3)
            sleep(0.55)
            release.set()

        async def observe():
            async def heartbeat():
                previous = monotonic()
                largest_gap = 0.0
                for _ in range(45):
                    await asyncio.sleep(0.02)
                    now = monotonic()
                    largest_gap = max(largest_gap, now - previous)
                    previous = now
                return largest_gap

            beat = asyncio.create_task(heartbeat())
            await asyncio.sleep(0)
            job = asyncio.create_task(worker.process_one())
            largest_gap = await beat
            assert await job is True
            return largest_gap

        with ThreadPoolExecutor(max_workers=2) as pool:
            holding = pool.submit(hold_write_lock)
            try:
                assert acquired.wait(timeout=3)
                releasing = pool.submit(release_after_actual_contention)
                largest_gap = asyncio.run(observe())
                releasing.result(timeout=3)
                assert attempted.is_set()
                assert largest_gap < 0.15, largest_gap
            finally:
                release.set()
                holding.result(timeout=3)


def test_search_status_tracks_only_currently_visible_sources(
    worksheet_app, worksheet_client, family_headers
):
    family = family_headers["X-Family-ID"]
    child = worksheet_client.post(
        "/api/v1/children", headers=family_headers, json={"name": "合成孩子"}
    ).json()
    plan_id = seed_plan(worksheet_app, family, child["id"])
    with worksheet_app.state.database.session_factory() as db:
        cited_subject = db.scalar(select(Subject).where(Subject.name == "数学"))
        other_subject = Subject(
            family_id=family, child_id=child["id"], name="语文", kind="learning"
        )
        db.add(other_subject)
        db.flush()
        knowledge = KnowledgeItem(
            family_id=family,
            child_id=child["id"],
            subject_id=other_subject.id,
            name="查字典",
            normalized_name="查字典",
        )
        db.add(knowledge)
        db.flush()
        review = ReviewItem(
            family_id=family,
            child_id=child["id"],
            knowledge_item_id=knowledge.id,
            due_date=local_date(),
        )
        db.add(review)
        db.flush()
        db.add(
            DailyReviewPlanItem(
                family_id=family,
                child_id=child["id"],
                plan_id=plan_id,
                review_item_id=review.id,
                ordinal=1,
                estimated_minutes=3,
            )
        )
        cited_subject_id = cited_subject.id
        db.commit()
    path = f"/api/v1/children/{child['id']}/review-worksheets/today"
    body = {"day": local_date().isoformat(), "plan_id": plan_id}
    assert worksheet_client.post(path, headers=family_headers, json=body).status_code == 200
    worker = worksheet_app.state.worksheet_worker
    claim = worker._claim_one()
    assert claim is not None
    result = WorksheetGeneration(
        questions=(
            WorksheetQuestion(
                alias="q1",
                question_type="oral",
                prompt="请比较两个分数",
                answer="比较分母或通分",
                explanation="先看条件",
                source=WorksheetSource(
                    title="公开分数题型",
                    domain="example.org",
                    url="https://example.org/fractions",
                ),
            ),
            WorksheetQuestion(
                alias="q2",
                question_type="oral",
                prompt="请说出查字典步骤",
                answer="先找部首",
                explanation="按步骤说明",
            ),
        ),
        search_status="used",
        search_calls=1,
        generation_calls=1,
    )
    worker._complete(claim, result)

    def observed(include_questions):
        response = worksheet_client.get(
            path,
            headers=family_headers,
            params={**body, "include_questions": include_questions},
        )
        assert response.status_code == 200
        return response.json()

    assert observed(False)["search_status"] == "used"
    initial = observed(True)
    assert sum(question["source"] is not None for question in initial["questions"]) == 1
    subject_path = f"/api/v1/subjects/{cited_subject_id}"
    assert (
        worksheet_client.patch(
            subject_path, headers=family_headers, json={"active": False}
        ).status_code
        == 200
    )
    assert observed(False)["search_status"] == "no_reference"
    without_citation = observed(True)
    assert without_citation["search_status"] == "no_reference"
    assert len(without_citation["questions"]) == 1
    assert without_citation["questions"][0]["source"] is None
    assert (
        worksheet_client.patch(
            subject_path, headers=family_headers, json={"active": True}
        ).status_code
        == 200
    )
    assert observed(False)["search_status"] == "used"
    restored = observed(True)
    assert restored["search_status"] == "used"
    assert sum(question["source"] is not None for question in restored["questions"]) == 1


def test_worker_logs_bounded_safe_attempt_metrics(
    worksheet_app, worksheet_client, family_headers, caplog
):
    family_id = family_headers["X-Family-ID"]
    child = worksheet_client.post(
        "/api/v1/children", headers=family_headers, json={"name": "PrivateChildMarker"}
    ).json()
    plan_id = seed_plan(worksheet_app, family_id, child["id"])
    path = f"/api/v1/children/{child['id']}/review-worksheets/today"
    body = {"day": local_date().isoformat(), "plan_id": plan_id}
    assert worksheet_client.post(path, headers=family_headers, json=body).status_code == 200

    class CitedProvider:
        async def generate(self, *args, **kwargs):
            return WorksheetGeneration(
                questions=(
                    WorksheetQuestion(
                        alias="q1",
                        question_type="oral",
                        prompt="PrivatePromptMarker",
                        answer="口头说明",
                        explanation="解释理由",
                        source=WorksheetSource(
                            title="公开分数练习",
                            domain="example.org",
                            url="https://example.org/private-path-marker",
                        ),
                    ),
                ),
                search_status="used",
                search_calls=1,
                generation_calls=1,
            )

    worker = worksheet_app.state.worksheet_worker
    worker.provider = CitedProvider()
    with caplog.at_level(logging.INFO, logger="push_kids.review_worksheets.worker"):
        assert asyncio.run(worker.process_one()) is True
    messages = [
        record.getMessage()
        for record in caplog.records
        if record.name == "push_kids.review_worksheets.worker"
    ]
    assert len(messages) == 1
    success = re.fullmatch(
        r"worksheet_attempt outcome=succeeded duration_ms=(\d+) attempt=1 "
        r"search_calls=1 generation_calls=1 citations=1 failure_code=none",
        messages[0],
    )
    assert success is not None and 0 <= int(success[1]) <= 120_000
    assert all(
        marker not in messages[0]
        for marker in (
            child["id"],
            plan_id,
            "PrivateChildMarker",
            "PrivatePromptMarker",
            "https://example.org/private-path-marker",
            "分数大小比较",
        )
    )

    second = worksheet_client.post(
        "/api/v1/children", headers=family_headers, json={"name": "SecondPrivateChild"}
    ).json()
    second_plan_id = seed_plan(worksheet_app, family_id, second["id"])
    second_path = f"/api/v1/children/{second['id']}/review-worksheets/today"
    assert (
        worksheet_client.post(
            second_path,
            headers=family_headers,
            json={"day": local_date().isoformat(), "plan_id": second_plan_id},
        ).status_code
        == 200
    )
    worker.provider = FailingProvider()
    caplog.clear()
    with caplog.at_level(logging.INFO, logger="push_kids.review_worksheets.worker"):
        assert asyncio.run(worker.process_one()) is True
    messages = [
        record.getMessage()
        for record in caplog.records
        if record.name == "push_kids.review_worksheets.worker"
    ]
    assert len(messages) == 1
    failed = re.fullmatch(
        r"worksheet_attempt outcome=queued duration_ms=(\d+) attempt=1 "
        r"search_calls=unknown generation_calls=unknown citations=unknown "
        r"failure_code=generation_unavailable",
        messages[0],
    )
    assert failed is not None and 0 <= int(failed[1]) <= 120_000
    assert second["id"] not in messages[0] and second_plan_id not in messages[0]
