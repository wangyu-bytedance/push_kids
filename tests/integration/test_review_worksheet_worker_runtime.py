"""Readiness reflects the actual local worksheet loop instead of mere task existence."""

import asyncio
from threading import Event
from time import monotonic, sleep

import pytest
from fastapi.testclient import TestClient
from push_kids.bootstrap.app import create_app
from push_kids.persistence.models import Child
from push_kids.platform.config import Settings
from sqlalchemy import event, select
from sqlalchemy.exc import OperationalError


def wait_for(condition):
    deadline = monotonic() + 5
    while monotonic() < deadline:
        if condition():
            return
        sleep(0.015)
    assert condition(), "worksheet readiness did not reach expected state"


def test_worksheet_db_poll_failure_and_recovery_change_readiness(tmp_path, caplog):
    app = create_app(
        Settings(
            PUSH_KIDS_ENV="test",
            PUSH_KIDS_DATABASE_URL=f"sqlite:///{tmp_path / 'worker-ready.db'}",
            PUSH_KIDS_MEDIA_ROOT=tmp_path / "media",
            PUSH_KIDS_AI_PROVIDER="test",
            PUSH_KIDS_RUN_WORKER=True,
            PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=False,
            PUSH_KIDS_REVIEW_WORKSHEETS_ENABLED=True,
            worker_poll_seconds=0.05,
        )
    )
    fault = Event()
    several_failures = Event()
    failures = 0

    def block_worksheet_queries(_conn, _cursor, statement, _params, _ctx, _many):
        nonlocal failures
        if fault.is_set() and "FROM review_worksheets" in statement:
            failures += 1
            if failures >= 3:
                several_failures.set()
            raise OperationalError("synthetic statement detail", None, RuntimeError("private"))

    engine = app.state.database.engine
    event.listen(engine, "before_cursor_execute", block_worksheet_queries)
    try:
        with TestClient(app) as client:
            wait_for(lambda: client.get("/health/ready").status_code == 200)
            assert app.state.worksheet_worker.is_ready
            fault.set()
            assert several_failures.wait(timeout=5)
            wait_for(lambda: not app.state.worksheet_worker.is_ready)
            assert client.get("/health/ready").status_code == 503
            assert client.get("/health/live").status_code == 200
            assert "synthetic statement detail" not in caplog.text
            fault.clear()
            wait_for(lambda: client.get("/health/ready").status_code == 200)
            assert app.state.worksheet_worker.is_ready
    finally:
        event.remove(engine, "before_cursor_execute", block_worksheet_queries)


@pytest.mark.asyncio
async def test_disabled_memory_worksheet_cannot_rollback_foreground_data(tmp_path, monkeypatch):
    app = create_app(
        Settings(
            PUSH_KIDS_ENV="test",
            PUSH_KIDS_DATABASE_URL="sqlite:///:memory:",
            PUSH_KIDS_MEDIA_ROOT=tmp_path / "media",
            PUSH_KIDS_AI_PROVIDER="test",
            PUSH_KIDS_RUN_WORKER=True,
            PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=False,
            PUSH_KIDS_REVIEW_WORKSHEETS_ENABLED=False,
        )
    )

    async def no_other_worker():
        return

    # Isolate worksheet-only activity in the same lifespan and shared physical connection.
    for state_name in (
        "worker",
        "coverage_worker",
        "suggestion_worker",
        "deletion_worker",
        "footprint_worker",
    ):
        monkeypatch.setattr(getattr(app.state, state_name), "run", no_other_worker)
    loop = asyncio.get_running_loop()
    observed = asyncio.Event()
    original_process = app.state.worksheet_worker.process_one

    async def run_iteration():
        result = await original_process()
        loop.call_soon(observed.set)
        return result

    monkeypatch.setattr(app.state.worksheet_worker, "process_one", run_iteration)
    async with app.router.lifespan_context(app):
        with app.state.database.session_factory() as db:
            db.add(Child(family_id="worksheet-local-memory", name="合成孩子"))
            db.flush()
            if app.state.worksheet_worker_task is not None:
                await asyncio.wait_for(observed.wait(), timeout=5)
            db.commit()
        with app.state.database.session_factory() as db:
            assert db.scalar(select(Child).where(Child.family_id == "worksheet-local-memory"))
        assert app.state.worksheet_worker_task is None
