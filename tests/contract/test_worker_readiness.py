import asyncio
import logging
from pathlib import Path
from threading import Event
from unittest.mock import Mock

import httpx
import pytest
from push_kids.agent_processing import worker as analysis_worker
from push_kids.agent_processing.review_material_worker import ReviewMaterialWorker
from push_kids.bootstrap.app import create_app
from push_kids.platform.config import Settings
from push_kids.platform.database import Database
from push_kids.platform.time import utcnow
from sqlalchemy import event
from sqlalchemy.exc import OperationalError


@pytest.fixture
def app(tmp_path: Path):
    # The readiness probes and real workers need independent database transactions.
    return create_app(
        Settings(
            PUSH_KIDS_ENV="test",
            PUSH_KIDS_DATABASE_URL=f"sqlite:///{tmp_path / 'readiness.db'}",
            PUSH_KIDS_MEDIA_ROOT=tmp_path / "uploads",
            PUSH_KIDS_AI_PROVIDER="test",
            PUSH_KIDS_RUN_WORKER=False,
            PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=False,
        )
    )


@pytest.mark.asyncio
async def test_readiness_tracks_running_backoff_and_recovery(app, monkeypatch):
    app.state.settings.run_worker = True
    worker = app.state.worker
    waiting = asyncio.Event()
    resume = asyncio.Event()
    broken = False

    def process():
        if broken:
            raise RuntimeError("private-provider-message")
        return False

    async def wait(delay):
        waiting.set()
        await resume.wait()
        resume.clear()

    async def wait_for_initial_readiness(client):
        while True:
            response = await client.get("/health/ready")
            if response.status_code == 200:
                return
            assert response.status_code == 503
            assert response.json()["error"]["code"] == "worker_unavailable"
            await asyncio.sleep(0.01)

    monkeypatch.setattr(worker, "process_one", process)
    monkeypatch.setattr(worker, "_wait", wait, raising=False)
    async with app.router.lifespan_context(app):
        try:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app), base_url="http://test"
            ) as client:
                await asyncio.wait_for(waiting.wait(), 2)
                # Deletion and footprint workers finish their first poll independently.
                await asyncio.wait_for(wait_for_initial_readiness(client), 2)
                broken = True
                waiting.clear()
                resume.set()
                await asyncio.wait_for(waiting.wait(), 2)
                response = await client.get("/health/ready")
                assert response.status_code == 503
                assert response.json()["error"]["code"] == "worker_unavailable"
                assert "private-provider-message" not in response.text
                assert (await client.get("/health/live")).status_code == 200
                broken = False
                waiting.clear()
                resume.set()
                await asyncio.wait_for(waiting.wait(), 2)
                assert (await client.get("/health/ready")).json() == {"status": "ready"}
        finally:
            worker.stop()
            resume.set()


@pytest.mark.asyncio
async def test_busy_worker_stays_ready_after_healthy_poll(app, monkeypatch):
    app.state.settings.run_worker = True
    worker = app.state.worker
    analyzing = asyncio.Event()
    release = Event()
    loop = asyncio.get_running_loop()
    calls = 0

    def process():
        nonlocal calls
        calls += 1
        if calls == 1:
            return False
        loop.call_soon_threadsafe(analyzing.set)
        if not release.wait(timeout=5):
            raise TimeoutError("test analysis was not released")
        return True

    monkeypatch.setattr(worker, "process_one", process)
    async with app.router.lifespan_context(app):
        try:
            await asyncio.wait_for(analyzing.wait(), 2)
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app), base_url="http://test"
            ) as client:
                assert (await client.get("/health/ready")).status_code == 200
                worker.stop()
                assert (await client.get("/health/ready")).status_code == 503
        finally:
            release.set()


@pytest.mark.asyncio
@pytest.mark.parametrize("recovering", [False, True])
async def test_first_claimed_task_is_ready_during_analysis(
    client, app, child, family_headers, monkeypatch, recovering
):
    response = client.post(
        "/api/v1/submissions",
        headers=family_headers,
        json={
            "child_id": child["id"],
            "occurred_at": utcnow().isoformat(),
            "input_text": "数学分数",
        },
    )
    assert response.status_code == 202
    app.state.settings.run_worker = True
    worker = app.state.worker
    analyzing = asyncio.Event()
    release = Event()
    loop = asyncio.get_running_loop()
    original = worker.provider.analyze_with_history
    failed = False

    def analyze(data, search_history, *, max_turns):
        loop.call_soon_threadsafe(analyzing.set)
        if not release.wait(timeout=5):
            raise TimeoutError("test analysis was not released")
        return original(data, search_history, max_turns=max_turns)

    def inject(conn, cursor, statement, parameters, context, executemany):
        nonlocal failed
        if recovering and not failed and statement.startswith("SELECT agent_jobs"):
            failed = True
            raise OperationalError("synthetic claim failure", None, RuntimeError("private"))

    async def fast_wait(delay):
        await asyncio.sleep(0)

    monkeypatch.setattr(worker.provider, "analyze_with_history", analyze)
    monkeypatch.setattr(worker, "_wait", fast_wait)
    event.listen(app.state.database.engine, "before_cursor_execute", inject)
    try:
        async with app.router.lifespan_context(app):
            try:
                await asyncio.wait_for(analyzing.wait(), 2)
                assert worker.is_ready
                async with httpx.AsyncClient(
                    transport=httpx.ASGITransport(app), base_url="http://test"
                ) as probe:
                    async with asyncio.timeout(2):
                        while (await probe.get("/health/ready")).status_code != 200:
                            # Deletion and footprint workers also need to finish one poll.
                            await asyncio.sleep(0.01)
                assert failed == recovering
            finally:
                worker.stop()
                release.set()
    finally:
        event.remove(app.state.database.engine, "before_cursor_execute", inject)


@pytest.mark.asyncio
@pytest.mark.parametrize("cancel", [False, True])
async def test_dead_worker_not_ready_and_database_disposed(app, monkeypatch, caplog, cancel):
    app.state.settings.run_worker = True
    entered = asyncio.Event()
    dispose = Mock(wraps=app.state.database.engine.dispose)
    monkeypatch.setattr(app.state.database.engine, "dispose", dispose)

    async def exit_worker():
        entered.set()
        if cancel:
            raise asyncio.CancelledError
        raise RuntimeError("secret-never-log-this")

    monkeypatch.setattr(app.state.worker, "run", exit_worker)
    async with app.router.lifespan_context(app):
        await entered.wait()
        await asyncio.sleep(0)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app), base_url="http://test"
        ) as client:
            assert (await client.get("/health/ready")).status_code == 503
            assert (await client.get("/health/live")).status_code == 200
    dispose.assert_called_once()
    assert "secret-never-log-this" not in caplog.text


def test_disabled_worker_keeps_readiness(client):
    assert client.get("/health/ready").json() == {"status": "ready"}


@pytest.mark.asyncio
async def test_enabled_worker_not_started_is_not_ready(app):
    app.state.database.create_schema()
    app.state.settings.run_worker = True
    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app), base_url="http://test"
        ) as client:
            assert (await client.get("/health/ready")).status_code == 503
    finally:
        app.state.database.engine.dispose()


@pytest.mark.asyncio
@pytest.mark.parametrize("enabled", [True, False])
async def test_cloud_review_step_yields_to_analysis(tmp_path, monkeypatch, enabled):
    # Keep cloud startup wiring, using an isolated SQLite database for this policy test.
    monkeypatch.setattr("push_kids.bootstrap.app.configure_cloud_logging", lambda: None)
    monkeypatch.setattr(Settings, "validate_cloud_runtime", lambda _settings: None)
    monkeypatch.setattr(Database, "verify_cloud_schema", Database.create_schema)
    review_started = asyncio.Event()
    review_cancelled = asyncio.Event()
    first_analysis = asyncio.Event()
    next_analysis = asyncio.Event()
    allow_idle = Event()
    release_analysis = Event()
    loop = asyncio.get_running_loop()
    review_calls = 0

    async def prepare_one(_worker):
        nonlocal review_calls
        review_calls += 1
        review_started.set()
        try:
            await loop.create_future()
        finally:
            review_cancelled.set()

    def analyze_one():
        loop.call_soon_threadsafe(first_analysis.set)
        if not allow_idle.is_set():
            return True
        if review_started.is_set() or not enabled:
            loop.call_soon_threadsafe(next_analysis.set)
            if enabled:
                assert release_analysis.wait(timeout=5)
        return False

    monkeypatch.setattr(ReviewMaterialWorker, "process_one", prepare_one)
    app = create_app(
        Settings(
            _env_file=None,
            PUSH_KIDS_ENV="cloud",
            PUSH_KIDS_DATABASE_URL=f"sqlite:///{tmp_path / 'cloud-review.db'}",
            PUSH_KIDS_MEDIA_BACKEND="wechat_cloud",
            COS_BUCKET="fixture-1234567890",
            CBR_ENV_ID="fixture-env",
            WECHAT_APP_ID="wxfixture",
            PUSH_KIDS_ACTOR_HMAC_KEY="fixture" * 5,
            PUSH_KIDS_AI_PROVIDER="ark",
            ARK_API_KEY="fixture",
            PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=False,
            PUSH_KIDS_REVIEW_MATERIALS_ENABLED=enabled,
            worker_poll_seconds=0.01,
        )
    )
    worker = app.state.worker
    monkeypatch.setattr(worker, "process_one", analyze_one)
    async with app.router.lifespan_context(app):
        try:
            await asyncio.wait_for(first_analysis.wait(), 2)
            assert review_calls == 0
            allow_idle.set()
            if enabled:
                await asyncio.wait_for(review_started.wait(), 2)
            await asyncio.wait_for(next_analysis.wait(), 2)
            assert worker.is_ready
            assert review_calls == int(enabled)
            worker.stop()
            if enabled:
                await asyncio.wait_for(review_cancelled.wait(), 2)
        finally:
            release_analysis.set()
    assert review_cancelled.is_set() == enabled


@pytest.mark.asyncio
async def test_review_poll_paces_empty_and_failed_attempts(app, monkeypatch, caplog):
    worker = app.state.worker
    now = 100.0
    review_calls = []

    async def review_one():
        review_calls.append(now)
        if len(review_calls) == 1:
            raise RuntimeError("private-provider-message")
        return False

    async def wait_for_analysis_poll(_delay):
        nonlocal now
        await asyncio.sleep(0)
        assert worker.is_ready
        assert review_calls in ([100.0], [100.0, 105.0], [100.0, 105.0, 110.0])
        now += 1
        if now == 111.0:
            worker.stop()

    monkeypatch.setattr(analysis_worker, "monotonic", lambda: now)
    monkeypatch.setattr(logging.getLogger("push_kids"), "propagate", True)
    monkeypatch.setattr(worker, "process_one", lambda: False)
    monkeypatch.setattr(worker, "_review_step", review_one)
    monkeypatch.setattr(worker, "_wait", wait_for_analysis_poll)
    await asyncio.wait_for(worker.run(), 2)
    assert review_calls == [100.0, 105.0, 110.0]
    assert "review_material_iteration_failed" in caplog.text
    assert "private-provider-message" not in caplog.text
