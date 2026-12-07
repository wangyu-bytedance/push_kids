"""Curriculum snapshot and replay behavior in a migrated MySQL 5.7 database."""

import os
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from push_kids.persistence.models import AgentJob
from push_kids.platform.time import utcnow
from sqlalchemy import select

from tests.integration.test_curriculum_learning import (
    CheckedResearch,
    confirm,
    get_draft,
    history,
    row_counts,
    submit,
)
from tests.integration.test_curriculum_learning import (
    test_curriculum_history_query_and_response_budgets as budgets_case,
)
from tests.integration.test_curriculum_learning import (
    test_equivalent_history_uses_same_knowledge_and_only_a_committed_review_note as history_case,
)
from tests.integration.test_supersession_mysql import app as mysql_app
from tests.staged_analysis_fakes import StageFake

pytestmark = pytest.mark.skipif(
    not os.getenv("PUSH_KIDS_TEST_MYSQL_URL"), reason="isolated MySQL5.7 not configured"
)


@pytest.fixture
def app(tmp_path, monkeypatch):
    yield from mysql_app.__wrapped__(tmp_path, monkeypatch)


@pytest.fixture
def ready_worker(app, monkeypatch):
    process_one = app.state.worker.process_one

    def run():
        # The real MySQL column rounds to whole seconds; make queued work due now.
        with app.state.database.session_factory() as db:
            job = db.scalar(select(AgentJob).where(AgentJob.state == "queued"))
            job.available_at = utcnow() - timedelta(seconds=2)
            db.commit()
        return process_one()

    monkeypatch.setattr(app.state.worker, "process_one", run)


@pytest.mark.parametrize("stale", [False, True])
def test_mysql_review_only_snapshot(
    client, app, family_headers, child, monkeypatch, ready_worker, stale
):
    history_case(client, app, child, family_headers, monkeypatch, stale)


def test_mysql_curriculum_history_query_response_budgets(
    client, app, family_headers, child, ready_worker
):
    budgets_case(client, app, child, family_headers)


def test_mysql_concurrent_confirmation_commits_one_occurrence_and_note(
    client, app, family_headers, child, ready_worker
):
    provider = StageFake()
    provider.curriculum_research = CheckedResearch()
    app.state.worker.provider = provider
    sid = submit(client, family_headers, child["id"])
    assert app.state.worker.process_one()
    draft = get_draft(client, family_headers, sid)
    (note,) = draft["curriculum_notes"]
    barrier = Barrier(2)

    def attempt(summary):
        barrier.wait(timeout=5)
        response = confirm(
            client,
            family_headers,
            draft,
            curriculum_changes=[
                {
                    "action": "edit",
                    "id": note["id"],
                    "summary": summary,
                    "extension": "",
                    "prompt": "",
                }
            ],
        )
        return response.status_code, summary

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = dict(executor.map(attempt, ["合并两组。", "求一共多少。"]))
    assert set(results) == {200, 409}
    saved = history(client, family_headers, draft).json()
    (record,) = saved["records"]
    (point,) = record["knowledge"]
    (saved_note,) = saved["curriculum_notes"]
    assert saved_note["summary"] == results[200]
    assert (saved_note["record_id"], saved_note["knowledge_id"]) == (record["id"], point["id"])
    assert row_counts(app) == (1, 1, 1)
