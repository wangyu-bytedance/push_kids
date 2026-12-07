"""Isolated MySQL 5.7 worksheet migration, overlap, and FK gate."""

import asyncio
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from threading import Barrier, local
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from push_kids.bootstrap.app import create_app
from push_kids.persistence.models import DailyReviewPlan, DailyReviewPlanItem, Subject
from push_kids.platform.config import Settings
from push_kids.platform.database import Database
from push_kids.platform.time import local_date
from push_kids.review_worksheets.models import ReviewWorksheet, ReviewWorksheetQuestion
from sqlalchemy import create_engine, event, inspect, select, text, update
from sqlalchemy.engine import make_url

from tests.integration.test_review_worksheets import exercise_retry_overlap_and_restart, seed_plan
from tests.integration.test_review_worksheets import (
    test_subject_reenable_never_resurrects_blank_reserved_question as reenable_case,
)

pytestmark = pytest.mark.skipif(
    not os.getenv("PUSH_KIDS_TEST_MYSQL_URL"), reason="isolated MySQL 5.7 not configured"
)


@pytest.fixture
def mysql_app(tmp_path, monkeypatch):
    base = make_url(os.environ["PUSH_KIDS_TEST_MYSQL_URL"])
    assert base.host in {"127.0.0.1", "localhost"}
    name = "worksheet_case_" + uuid4().hex[:12]
    server = create_engine(base.set(database=None))
    with server.begin() as db:
        assert str(db.scalar(text("SELECT VERSION()"))).startswith("5.7.")
        db.exec_driver_sql(f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4")
    url = base.set(database=name).render_as_string(hide_password=False)
    monkeypatch.setenv("PUSH_KIDS_DATABASE_URL", url)
    config = Config()
    config.set_main_option(
        "script_location", str(Path(__file__).parents[2] / "apps/api/migrations")
    )
    command.upgrade(config, "head")
    command.check(config)
    app = create_app(
        Settings(
            PUSH_KIDS_ENV="test",
            PUSH_KIDS_DATABASE_URL=url,
            PUSH_KIDS_MEDIA_ROOT=tmp_path,
            PUSH_KIDS_AI_PROVIDER="test",
            PUSH_KIDS_RUN_WORKER=False,
            PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=False,
            PUSH_KIDS_REVIEW_WORKSHEETS_ENABLED=True,
        )
    )
    try:
        yield app
    finally:
        app.state.database.engine.dispose()
        with server.begin() as db:
            db.exec_driver_sql(f"DROP DATABASE `{name}`")
        server.dispose()


def test_mysql_worksheet_migration_overlap_and_cascade(mysql_app):
    database = mysql_app.state.database
    with database.engine.connect() as db:
        assert db.scalar(text("SELECT version_num FROM alembic_version")) == (
            Database.expected_cloud_revision
        )
    database.verify_cloud_schema(verify_triggers=True)
    assert "review_worksheets" in inspect(database.engine).get_table_names()
    with TestClient(mysql_app) as client:
        headers = {"X-Family-ID": "worksheet-mysql-" + uuid4().hex}
        child = client.post("/api/v1/children", headers=headers, json={"name": "合成孩子"}).json()
        plan_id = seed_plan(mysql_app, headers["X-Family-ID"], child["id"])
        path = f"/api/v1/children/{child['id']}/review-worksheets/today"
        body = {"day": local_date().isoformat(), "plan_id": plan_id}
        gate = Barrier(2)

        def ensure(_):
            gate.wait(timeout=10)
            return client.post(path, headers=headers, json=body)

        with ThreadPoolExecutor(max_workers=2) as pool:
            replies = list(pool.map(ensure, range(2)))
        assert all(reply.status_code == 200 for reply in replies), [r.text for r in replies]
        assert all(reply.json()["state"] == "queued" for reply in replies)
        with database.session_factory() as db:
            assert len(list(db.scalars(select(ReviewWorksheet)))) == 1
            assert len(list(db.scalars(select(ReviewWorksheetQuestion)))) == 1
            plan = (
                db.execute(
                    text(
                        "EXPLAIN SELECT id FROM daily_review_plan_items "
                        "WHERE plan_id=:plan ORDER BY ordinal,id LIMIT 120"
                    ),
                    {"plan": plan_id},
                )
                .mappings()
                .first()
            )
            assert plan is not None and plan["key"] == "ix_daily_plan_items_plan_ordinal"
        worker = mysql_app.state.worksheet_worker
        claim_gate = Barrier(2)

        def claim(_):
            claim_gate.wait(timeout=10)
            return worker._claim_one()

        with ThreadPoolExecutor(max_workers=2) as pool:
            claims = list(pool.map(claim, range(2)))
        assert len([item for item in claims if item is not None]) == 1
        claimed = next(item for item in claims if item is not None)
        generated = asyncio.run(
            worker.provider.generate(
                claimed.inputs,
                claimed.grade,
                search_enabled=False,
                known_names=claimed.known_names,
            )
        )
        worker._complete(claimed, generated)
        result = client.get(path, headers=headers, params={**body, "include_questions": True})
        assert result.status_code == 200 and result.json()["state"] == "succeeded"
        assert len(result.content) <= 24 * 1024
        with database.session_factory() as db:
            row = db.scalar(
                select(DailyReviewPlanItem).where(DailyReviewPlanItem.plan_id == plan_id)
            )
            assert row is not None
            db.delete(row)
            db.commit()
            assert db.scalar(select(ReviewWorksheetQuestion)) is None
        assert client.get(path, headers=headers, params=body).json()["state"] == "empty"


def test_mysql_worksheet_retry_overlap_and_restart(mysql_app):
    exercise_retry_overlap_and_restart(mysql_app)


def test_mysql_worksheet_discovery_indexes_at_fifty_thousand_rows(mysql_app):
    database = mysql_app.state.database
    with TestClient(mysql_app) as client:
        headers = {"X-Family-ID": "worksheet-scale-" + uuid4().hex}
        child = client.post("/api/v1/children", headers=headers, json={"name": "合成孩子"}).json()
        plan_id = seed_plan(mysql_app, headers["X-Family-ID"], child["id"])
    now = datetime.now(UTC).replace(microsecond=0)
    for start in range(0, 50000, 1000):
        rows = [
            {
                "id": f"{index:036d}",
                "family_id": f"worksheet-scale-{index}",
                "child_id": child["id"],
                "plan_id": plan_id,
                "plan_date": local_date(),
                "state": "succeeded",
                "attempts": 1,
                "explicit_retries": 0,
                "available_at": now,
                "search_status": "not_requested",
                "created_at": now,
                "updated_at": now,
            }
            for index in range(start, start + 1000)
        ]
        with database.engine.begin() as db:
            db.execute(ReviewWorksheet.__table__.insert(), rows)
    with database.engine.connect() as db:
        assert db.scalar(text("SELECT COUNT(*) FROM review_worksheets")) == 50000
        queued = (
            db.execute(
                text(
                    "EXPLAIN SELECT id FROM review_worksheets "
                    "FORCE INDEX (ix_worksheet_claim) "
                    "WHERE state='queued' AND available_at<=UTC_TIMESTAMP() "
                    "ORDER BY available_at,id LIMIT 1"
                )
            )
            .mappings()
            .one()
        )
        expired = (
            db.execute(
                text(
                    "EXPLAIN SELECT id FROM review_worksheets "
                    "FORCE INDEX (ix_worksheet_lease) "
                    "WHERE state='running' AND lease_until<UTC_TIMESTAMP() "
                    "ORDER BY lease_until,id LIMIT 1"
                )
            )
            .mappings()
            .one()
        )
        assert queued["key"] == "ix_worksheet_claim"
        assert expired["key"] == "ix_worksheet_lease"
        for prefix in ("family_id=:family", "family_id=:family AND child_id=:child"):
            purge = (
                db.execute(
                    text(f"EXPLAIN SELECT id FROM review_worksheets WHERE {prefix}"),
                    {"family": "worksheet-scale-2481", "child": child["id"]},
                )
                .mappings()
                .one()
            )
            assert purge["key"] == "uq_worksheet_scope_day"
    assert mysql_app.state.worksheet_worker._claim_one() is None


def test_mysql_reenabled_subject_does_not_restore_blank_row(mysql_app):
    with TestClient(mysql_app) as client:
        for before_claim in (True, False):
            headers = {"X-Family-ID": "worksheet-resume-" + uuid4().hex}
            reenable_case(mysql_app, client, headers, before_claim)


@pytest.mark.parametrize("operation", ["ensure", "retry"])
@pytest.mark.parametrize("membership_change", ["demote", "remove"])
def test_mysql_current_editor_permission_is_required_for_worksheet_write(
    mysql_app, operation, membership_change
):
    database = mysql_app.state.database
    with TestClient(mysql_app) as client:
        manager = {"X-Debug-Actor": "worksheet-race-manager"}
        editor = {"X-Debug-Actor": "worksheet-race-editor"}
        created = client.post(
            "/api/v1/families",
            headers={**manager, "Idempotency-Key": "worksheet-race-create"},
            json={
                "display_name": "合成家庭",
                "relationship_label": "家长",
                "child": {"name": "合成孩子"},
            },
        )
        assert created.status_code == 201
        family_id = created.json()["family"]["id"]
        child_id = created.json()["children"][0]["id"]
        invite = client.post(
            "/api/v1/families/current/invites",
            headers={**manager, "Idempotency-Key": "worksheet-race-invite"},
            json={"expires_in_hours": 24},
        )
        assert invite.status_code == 201
        requested = client.post(
            "/api/v1/family-requests",
            headers={**editor, "Idempotency-Key": "worksheet-race-join"},
            json={"token": invite.json()["token"], "relationship_label": "家长"},
        )
        assert requested.status_code == 201
        approved = client.post(
            f"/api/v1/family-requests/{requested.json()['id']}/approve",
            headers={**manager, "Idempotency-Key": "worksheet-race-approve"},
            json={"role": "editor"},
        )
        assert approved.status_code == 200
        member_path = f"/api/v1/families/current/members/{approved.json()['id']}"
        plan_id = seed_plan(mysql_app, family_id, child_id)
        path = f"/api/v1/children/{child_id}/review-worksheets/today"
        body = {"day": local_date().isoformat(), "plan_id": plan_id}
        if operation == "retry":
            assert client.post(path, headers=editor, json=body).status_code == 200
            with database.session_factory() as db:
                row = db.scalar(select(ReviewWorksheet))
                row.state = "failed"
                row.attempts = 2
                row.failed_attempt = 2
                row.safe_error_code = "generation_unavailable"
                db.commit()
            path += "/retry"
            body["failed_attempt"] = 2

        observed = local()
        changed = []

        def commit_membership_change(_conn, _cursor, statement, _params, _ctx, _many):
            sql = statement.lower()
            if changed or not sql.startswith("select"):
                return
            if "wechat_actor_bindings" in sql:
                observed.actor_resolved = True
            if "families" not in sql or "for update" not in sql:
                return
            assert observed.actor_resolved
            changed.append(None)  # Disable this hook when the manager takes the same family lock.
            if membership_change == "demote":
                updated = client.patch(member_path, headers=manager, json={"role": "viewer"})
                assert updated.status_code == 200 and updated.json()["role"] == "viewer"
            else:
                assert client.delete(member_path, headers=manager).status_code == 204

        event.listen(database.engine, "before_cursor_execute", commit_membership_change)
        try:
            attempt = client.post(path, headers=editor, json=body)
        finally:
            event.remove(database.engine, "before_cursor_execute", commit_membership_change)
        assert changed
        assert attempt.status_code == 403
        with database.session_factory() as db:
            worksheet = db.scalar(select(ReviewWorksheet))
            if operation == "ensure":
                assert worksheet is None
            else:
                assert (worksheet.state, worksheet.attempts, worksheet.explicit_retries) == (
                    "failed",
                    2,
                    0,
                )


@pytest.mark.parametrize("removed", ["subject", "plan"])
@pytest.mark.parametrize("operation", ["ensure", "retry"])
def test_mysql_actor_snapshot_cannot_reserve_removed_content(mysql_app, removed, operation):
    database = mysql_app.state.database
    with TestClient(mysql_app) as client:
        actor = {"X-Debug-Actor": "worksheet-stale-actor"}
        created = client.post(
            "/api/v1/families",
            headers={**actor, "Idempotency-Key": "worksheet-stale-create"},
            json={
                "display_name": "并发家庭",
                "relationship_label": "妈妈",
                "child": {"name": "小雨", "daily_budget_minutes": 15},
            },
        )
        assert created.status_code == 201
        child_id = created.json()["children"][0]["id"]
        plan_id = seed_plan(mysql_app, created.json()["family"]["id"], child_id)
        with database.session_factory() as db:
            subject_id = db.scalar(select(Subject.id).where(Subject.child_id == child_id))
            assert subject_id is not None
        path = f"/api/v1/children/{child_id}/review-worksheets/today"
        body = {"day": local_date().isoformat(), "plan_id": plan_id}
        if operation == "retry":
            assert client.post(path, headers=actor, json=body).status_code == 200
            with database.session_factory() as db:
                worksheet = db.scalar(
                    select(ReviewWorksheet).where(ReviewWorksheet.child_id == child_id)
                )
                assert worksheet is not None
                worksheet.state = "failed"
                worksheet.attempts = 2
                worksheet.failed_attempt = 2
                worksheet.safe_error_code = "generation_unavailable"
                db.commit()

        seen: set[str] = set()
        wrote = False

        def remove_between_actor_read_and_family_lock(
            connection, cursor, statement, parameters, context, executemany
        ):
            nonlocal wrote
            sql = statement.lower()
            if "select" not in sql:
                return
            if "wechat_actor_bindings" in sql:
                seen.add("binding")
            if "family_members" in sql:
                seen.add("member")
            if wrote or "families" not in sql or "for update" not in sql:
                return
            assert seen == {"binding"}
            wrote = True
            with database.session_factory() as writer:
                if removed == "subject":
                    writer.execute(
                        update(Subject).where(Subject.id == subject_id).values(active=False)
                    )
                else:
                    writer.execute(
                        update(DailyReviewPlan)
                        .where(DailyReviewPlan.id == plan_id)
                        .values(state="superseded")
                    )
                writer.commit()

        event.listen(
            database.engine, "before_cursor_execute", remove_between_actor_read_and_family_lock
        )
        try:
            response = client.post(
                path if operation == "ensure" else path + "/retry",
                headers=actor,
                json=body if operation == "ensure" else {**body, "failed_attempt": 2},
            )
        finally:
            event.remove(
                database.engine, "before_cursor_execute", remove_between_actor_read_and_family_lock
            )
        assert wrote and seen == {"binding", "member"}
        if removed == "subject" and operation == "ensure":
            assert response.status_code == 200 and response.json()["state"] == "empty"
        elif removed == "subject":
            assert response.status_code == 409
        else:
            assert response.status_code == 404
        with database.session_factory() as db:
            worksheet = db.scalar(
                select(ReviewWorksheet).where(ReviewWorksheet.child_id == child_id)
            )
            if operation == "ensure":
                assert worksheet is None
            else:
                assert worksheet is not None
                assert worksheet.state == "failed"
                assert worksheet.explicit_retries == 0
