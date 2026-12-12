"""Production order of locks, including parent intervention while the model runs."""

import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from time import monotonic, sleep

import pytest
from push_kids.bootstrap.app import create_app
from push_kids.learning.intake_models import LearningCommitReceipt
from push_kids.persistence.models import (
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    ReviewItem,
)
from push_kids.platform.config import Settings
from sqlalchemy import func, select

from tests.integration.test_canonical_knowledge_intake import URL, auto, post, setup, version
from tests.integration.test_supersession_mysql import app as mysql_app


@pytest.fixture(params=["sqlite-file", "mysql57"])
def app(request, tmp_path, monkeypatch):
    if request.param == "mysql57":
        if not os.getenv("PUSH_KIDS_TEST_MYSQL_URL"):
            pytest.skip("isolated MySQL5.7 not configured")
        yield from mysql_app.__wrapped__(tmp_path, monkeypatch)
        return
    application = create_app(
        Settings(
            PUSH_KIDS_ENV="test",
            PUSH_KIDS_DATABASE_URL=f"sqlite:///{tmp_path / 'race.db'}",
            PUSH_KIDS_MEDIA_ROOT=tmp_path / "uploads",
            PUSH_KIDS_AI_PROVIDER="test",
            PUSH_KIDS_RUN_WORKER=False,
            PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=False,
        )
    )
    yield application
    application.state.database.engine.dispose()


def process(app):
    deadline = monotonic() + 5
    while monotonic() < deadline:
        if app.state.worker.process_one():
            return True
        sleep(0.1)
    return False


def counts(app):
    with app.state.database.session_factory() as db:
        return [
            db.scalar(select(func.count(m.id)))
            for m in (
                LearningRecord,
                KnowledgeItem,
                KnowledgeOccurrence,
                ReviewItem,
                LearningCommitReceipt,
            )
        ]


def test_concurrent_upload_replay(app, client, child, family_headers):
    body = auto(setup(client, app, family_headers, child))
    start = Barrier(2)

    def submit(key):
        start.wait(5)
        result = post(client, family_headers, body, key=key)
        assert result.status_code == 202, result.text
        return result.json()["id"]

    with ThreadPoolExecutor(2) as pool:
        ids = list(pool.map(submit, ["concurrent-1", "concurrent-2"]))
    assert len(set(ids)) == 1
    assert process(app)
    assert counts(app) == [1, 1, 1, 1, 1]


@pytest.mark.parametrize("takeover", [True, False])
def test_late_model_cannot_overwrite_manual_or_cancel(
    app, client, child, family_headers, monkeypatch, takeover
):
    body = setup(client, app, family_headers, child)
    view = post(client, family_headers, auto(body)).json()
    path = "/" + view["id"]
    observed = Event()
    release = Event()
    provider = app.state.worker.provider
    before = provider.analyze_with_history

    def pause(*args, **kwargs):
        result = before(*args, **kwargs)
        observed.set()
        assert release.wait(12)
        return result

    monkeypatch.setattr(provider, "analyze_with_history", pause)
    with ThreadPoolExecutor(1) as pool:
        late = pool.submit(process, app)
        try:
            assert observed.wait(10)
            command = {**version(view), "subject_id": body["subject_id"], "input_text": "7的分与合"}
            response = post(
                client,
                family_headers,
                command if takeover else {},
                path + ("/manual-learning" if takeover else "/cancel"),
            )
            assert response.status_code == 200, response.text
        finally:
            release.set()
        assert late.result(timeout=12)
    final = client.get(URL + path, headers=family_headers).json()
    assert final["save_state"] == ("saved" if takeover else "cancelled")
    assert counts(app) == [int(takeover)] * 5
