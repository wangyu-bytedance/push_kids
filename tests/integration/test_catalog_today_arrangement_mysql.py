"""Real disposable MySQL5.7 maintenance and REPEATABLE READ concurrency gates."""

import os
from concurrent.futures import ThreadPoolExecutor
from threading import Event, get_ident
from types import SimpleNamespace

import pytest
from push_kids.knowledge.review_models import ReviewMaterial
from push_kids.persistence.models import Child, Family, ReviewItem
from push_kids.planning import catalog_today_arrangement as operation
from push_kids.platform.errors import ConflictError
from push_kids.review_worksheets import service as worksheets
from push_kids.review_worksheets.models import BankWorksheetPick
from sqlalchemy import event, func, select, text

from tests.integration import test_catalog_today_arrangement as cases
from tests.integration import test_catalog_today_arrangement_cli as cli_cases
from tests.integration import test_supersession_mysql as mysql_fixtures
from tools import arrange_catalog_reviews_today as cli

app = mysql_fixtures.app
client = mysql_fixtures.client
family_headers = mysql_fixtures.family_headers
catalog_clock = cases.catalog_clock
pytestmark = pytest.mark.skipif(
    not os.getenv("PUSH_KIDS_TEST_MYSQL_URL"), reason="isolated MySQL5.7 not configured"
)


@pytest.mark.parametrize(
    "case",
    [
        cases.test_exact_append_keeps_original_completed_item,
        cases.test_prepare_and_verify_never_write_and_idempotent_apply_is_exact,
        cases.test_restoration_keeps_original_rows_and_monotonic_target_versions,
    ],
)
def test_mysql_exact_idempotent_and_restoration(app, family_headers, child, case):
    with app.state.database.engine.connect() as db:
        assert str(db.scalar(text("SELECT VERSION()"))).startswith("5.7.")
    case(app, family_headers, child)


def test_mysql_full_dryrun_and_atomic_failure(app, family_headers, child, monkeypatch):
    cases.test_full_dry_run_and_midwrite_failure_rollback(app, family_headers, child, monkeypatch)


@pytest.mark.parametrize(
    "change",
    ["version", "feedback", "reservation", "future_plan", "material", "original_item"],
)
def test_mysql_intervening_parent_drift(app, family_headers, child, change):
    cases.test_parent_drift_rejects_without_partial_write(app, family_headers, child, change)


@pytest.mark.parametrize("change", ["version", "material"])
def test_mysql_waiting_rr_snapshot_rejects_new_parent_fact(app, family_headers, child, change):
    prepared = cases.prepared_arrangement(app, family_headers, child)
    factory = app.state.database.session_factory
    target = prepared["targets"][0]
    started, completed = Event(), Event()

    def waiting_apply():
        with factory.begin() as db:
            # Pre-existing RR snapshot and identity-map entries must never defeat current reads.
            db.get(Child, prepared["child"])
            db.get(ReviewItem, target["review_id"])
            db.get(ReviewMaterial, target["material_id"])
            started.set()
            try:
                return operation.apply(db, prepared, protect=cases.no_external_change)
            finally:
                completed.set()

    with ThreadPoolExecutor(max_workers=1) as pool:
        with factory.begin() as owner:
            owner.scalar(select(Family).where(Family.id == prepared["family"]).with_for_update())
            owner.scalar(select(Child).where(Child.id == prepared["child"]).with_for_update())
            future = pool.submit(waiting_apply)
            assert started.wait(5)
            assert not completed.wait(0.1)
            if change == "version":
                owner.get(ReviewItem, target["review_id"]).state_version += 1
            else:
                owner.get(ReviewMaterial, target["material_id"]).edit_version += 1
        with pytest.raises(ConflictError, match="baseline_drift"):
            future.result(timeout=10)
    with factory() as db:
        assert not list(db.scalars(select(ReviewItem).where(ReviewItem.due_date == cases.DAY)))
        assert len(list(db.scalars(select(ReviewItem)))) == 6


def test_mysql_concurrent_duplicate_serializes_once(app, family_headers, child):
    prepared = cases.prepared_arrangement(app, family_headers, child)
    factory = app.state.database.session_factory
    ready, finished = Event(), Event()

    def waiting_apply():
        with factory.begin() as db:
            db.scalar(select(Child.id))
            ready.set()
            try:
                return operation.apply(db, prepared, protect=cases.no_external_change)
            finally:
                finished.set()

    with ThreadPoolExecutor(max_workers=1) as pool:
        with factory.begin() as first:
            assert (
                operation.apply(first, prepared, protect=cases.no_external_change)["state"]
                == "applied"
            )
            duplicate = pool.submit(waiting_apply)
            assert ready.wait(5)
            assert not finished.wait(0.1)
        assert duplicate.result(timeout=10)["state"] == "already_applied"
    with factory() as db:
        assert operation.verify(db, prepared)["state"] == "verified"


@pytest.mark.parametrize("mode", ["apply", "rollback"])
def test_mysql_cli_protection_sees_picks_committed_while_waiting(
    app, family_headers, child, tmp_path, monkeypatch, mode
):
    prepared = cases.prepared_arrangement(app, family_headers, child)
    factory = app.state.database.session_factory
    if mode == "rollback":
        with factory.begin() as db:
            operation.apply(db, prepared, protect=cases.no_external_change)
    with factory() as db:
        envelope = {"planning": prepared, "protected": cli.protected(db, prepared)}
    envelope["digest"] = cli.digest(envelope)
    private, output = tmp_path / "prepared.json", tmp_path / "result.json"
    cli.private_write(private, envelope)
    store = SimpleNamespace(
        session_factory=factory,
        verify_cloud_schema=lambda **_kwargs: None,
        engine=SimpleNamespace(dispose=lambda: None),
    )
    monkeypatch.setattr(cli, "database", lambda: store)
    monkeypatch.setattr(
        "sys.argv", ["arrange", mode, "--prepared", str(private), "--output", str(output)]
    )
    before = cli_cases._state(app)
    waiting, completed = Event(), Event()
    owner_thread = get_ident()

    def capture(_connection, _cursor, statement, _parameters, _context, _many):
        if (
            get_ident() != owner_thread
            and "FROM families" in statement
            and "FOR UPDATE" in statement
        ):
            waiting.set()

    def run_cli():
        try:
            return cli.main()
        finally:
            completed.set()

    event.listen(app.state.database.engine, "before_cursor_execute", capture)
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            with factory.begin() as owner:
                owner.info["review_worksheets_enabled"] = True
                owner.scalar(
                    select(Family).where(Family.id == prepared["family"]).with_for_update()
                )
                owner.scalar(select(Child).where(Child.id == prepared["child"]).with_for_update())
                future = pool.submit(run_cli)
                assert waiting.wait(10)
                assert not completed.is_set()
                body = worksheets.today(
                    owner,
                    prepared["family"],
                    prepared["child"],
                    cases.DAY,
                    prepared["plan_id"],
                    include_questions=True,
                )
                assert body["question_count"] > 0
            assert future.result(timeout=20) == 1
    finally:
        event.remove(app.state.database.engine, "before_cursor_execute", capture)
    assert cli_cases._state(app) == before
    with factory() as db:
        assert (
            db.scalar(select(func.count()).select_from(BankWorksheetPick)) == body["question_count"]
        )
