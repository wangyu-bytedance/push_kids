"""Disposable MySQL5.7 gates; no production database is selected by the harness."""

import os
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from push_kids.persistence.models import Child, LearningRecord, ReviewItem, ReviewScheduleChange
from push_kids.planning import catalog_reschedule
from push_kids.platform.errors import ConflictError
from sqlalchemy import func, select, text

from tests.integration import test_catalog_reschedule as reschedule_cases
from tests.integration import test_supersession_mysql as mysql_fixtures
from tests.integration.test_catalog_reschedule import (
    prepared_catalog,
    schedule_snapshot,
)
from tests.integration.test_catalog_reschedule import (
    test_atomic_failure_rolls_back_dates_queue_and_inventory as rollback_case,
)
from tests.integration.test_catalog_reschedule import (
    test_catalog_start_today_changes_dates_without_learning_progress as apply_case,
)

app = mysql_fixtures.app
client = mysql_fixtures.client
family_headers = mysql_fixtures.family_headers
catalog_clock = reschedule_cases.catalog_clock
pytestmark = pytest.mark.skipif(
    not os.getenv("PUSH_KIDS_TEST_MYSQL_URL"), reason="isolated MySQL5.7 not configured"
)


@pytest.mark.parametrize("case", [apply_case, rollback_case])
def test_mysql_real_projection_and_atomicity(app, family_headers, child, monkeypatch, case):
    with app.state.database.engine.connect() as db:
        assert str(db.scalar(text("SELECT VERSION()"))).startswith("5.7.")
    if case is rollback_case:
        case(app, family_headers, child, monkeypatch)
    else:
        case(app, family_headers, child)


def test_mysql_waiting_scope_and_stale_snapshot_cannot_overwrite_new_facts(
    app, family_headers, child
):
    prepared = prepared_catalog(app, family_headers, child)
    factory = app.state.database.session_factory
    before = schedule_snapshot(app)
    started, completed = Event(), Event()

    def waiting_apply():
        with factory.begin() as db:
            # Establish a REPEATABLE READ snapshot before the owner lock is acquired.
            db.scalar(select(LearningRecord.summary))
            started.set()
            try:
                catalog_reschedule.apply(db, prepared)
            finally:
                completed.set()

    with ThreadPoolExecutor(max_workers=1) as pool:
        with factory.begin() as owner:
            owner.scalar(select(Child).where(Child.id == prepared["child"]).with_for_update())
            future = pool.submit(waiting_apply)
            assert started.wait(5)
            assert not completed.wait(0.1)
            owner.scalar(select(LearningRecord)).summary = "new confirmed parent fact"
        with pytest.raises(ConflictError, match="baseline"):
            future.result(timeout=10)
    assert schedule_snapshot(app) == before
    with factory() as db:
        assert db.scalar(select(func.count()).select_from(ReviewScheduleChange)) == 0
        assert (
            db.scalar(
                select(LearningRecord.summary).where(
                    LearningRecord.summary == "new confirmed parent fact"
                )
            )
            == "new confirmed parent fact"
        )
        assert db.scalar(select(func.count()).select_from(ReviewItem)) == 126
