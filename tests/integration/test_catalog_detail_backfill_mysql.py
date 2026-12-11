"""Disposable real-MySQL5.7 content-maintenance and current-read gates."""

import os
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from push_kids.knowledge import catalog_detail_backfill as backfill
from push_kids.knowledge.review_models import ReviewMaterial
from push_kids.persistence.models import Child
from push_kids.platform.errors import ConflictError
from sqlalchemy import select, text

from tests.integration import test_catalog_detail_backfill as cases
from tests.integration import test_supersession_mysql as mysql_fixtures

app = mysql_fixtures.app
client = mysql_fixtures.client
family_headers = mysql_fixtures.family_headers
pytestmark = pytest.mark.skipif(
    not os.getenv("PUSH_KIDS_TEST_MYSQL_URL"), reason="isolated MySQL5.7 not configured"
)


@pytest.mark.parametrize(
    "case",
    [
        cases.test_content_apply_preserves_source_and_progress_and_is_idempotent,
        cases.test_prepare_and_transaction_dry_run_make_zero_persistent_writes,
        cases.test_existing_question_edit_requires_selection_guard_and_preserves_id,
        cases.test_truthful_gaps_and_new_points_remain_in_confirmed_rules,
        cases.test_conditional_rollback_restores_content_monotonic_versions_and_checks_selection,
        cases.test_post_edit_refuses_rollback_and_verify,
        cases.test_original_missing_ids_are_not_resurrected,
    ],
)
def test_mysql_maintenance_contract(app, family_headers, child, case):
    with app.state.database.engine.connect() as db:
        assert str(db.scalar(text("SELECT VERSION()"))).startswith("5.7.")
    case(app, family_headers, child)


@pytest.mark.parametrize(
    "mutation",
    [
        "revision",
        "content",
        "question",
        "scope",
        "material",
        "running",
        "queued",
        "lease",
        "deleting",
    ],
)
def test_mysql_drift(app, family_headers, child, mutation):
    cases.test_apply_rejects_current_drift_atomically(app, family_headers, child, mutation)


def test_mysql_stale_snapshot_waits_for_owner_then_reads_current_content(
    app, family_headers, child
):
    manifest = cases.prepared(app, family_headers, child)
    factory = app.state.database.session_factory
    started, completed = Event(), Event()

    def waiting_apply():
        with factory.begin() as db:
            db.scalar(select(ReviewMaterial.rules_json))  # establish old RR read view
            started.set()
            try:
                backfill.apply(db, manifest)
            finally:
                completed.set()

    with ThreadPoolExecutor(max_workers=1) as pool:
        with factory.begin() as owner:
            owner.scalar(select(Child).where(Child.id == manifest["child"]).with_for_update())
            future = pool.submit(waiting_apply)
            assert started.wait(5)
            assert not completed.wait(0.1)
            owner.scalar(select(ReviewMaterial)).exam_points_json += " "
        with pytest.raises(ConflictError, match="preimage_drift"):
            future.result(timeout=10)


def test_mysql_mid_write_failure(app, family_headers, child, monkeypatch):
    cases.test_mid_write_failure_rolls_back_full_batch(app, family_headers, child, monkeypatch)
