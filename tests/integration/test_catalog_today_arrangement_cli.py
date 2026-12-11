"""The production wrapper must preserve other owners and report commit honestly."""

import json
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from push_kids.persistence.models import (
    Child,
    DailyReviewPlan,
    DailyReviewPlanItem,
    ReviewItem,
    ReviewScheduleChange,
)
from push_kids.planning import catalog_today_arrangement as operation
from push_kids.review_worksheets import service as worksheets
from push_kids.review_worksheets.models import BankWorksheetPick
from sqlalchemy import func, select

from tests.integration import test_catalog_today_arrangement as cases
from tools import arrange_catalog_reviews_today as cli

DAY = cases.DAY
catalog_clock = cases.catalog_clock


def _prepared(app, family_headers, child):
    source = cases.seed_today(app, family_headers, child)
    with app.state.database.session_factory() as db:
        return operation.prepare(db, source)


def _state(app):
    with app.state.database.session_factory() as db:
        return {
            model.__tablename__: list(
                db.execute(select(model.__table__).order_by(*model.__table__.primary_key)).tuples()
            )
            for model in (
                Child,
                ReviewItem,
                DailyReviewPlan,
                DailyReviewPlanItem,
                ReviewScheduleChange,
            )
        }


def _invoke(monkeypatch, tmp_path, app, prepared, mode="apply", drift_at=0, real=False):
    store = SimpleNamespace(
        session_factory=app.state.database.session_factory,
        verify_cloud_schema=lambda **_kwargs: None,
        engine=SimpleNamespace(dispose=lambda: None),
    )
    monkeypatch.setattr(cli, "database", lambda: store)
    if real:
        with app.state.database.session_factory() as db:
            baseline = cli.protected(db, prepared)
    else:
        baseline = {"sentinel": "same"}
        calls = 0

        def protection(_db, _context):
            nonlocal calls
            calls += 1
            return {"sentinel": "drift" if calls == drift_at else "same"}

        monkeypatch.setattr(cli, "protected", protection)
    envelope = {"planning": prepared, "protected": baseline}
    envelope["digest"] = cli.digest(envelope)
    private = tmp_path / "prepared.json"
    output = tmp_path / "result.json"
    cli.private_write(private, envelope)
    monkeypatch.setattr(
        "sys.argv", ["arrange", mode, "--prepared", str(private), "--output", str(output)]
    )
    status = cli.main()
    return status, json.loads(output.read_text()), envelope


@pytest.mark.parametrize("drift_at", [1, 2])
def test_cli_protection_drift_rolls_back_every_planning_write(
    app, family_headers, child, tmp_path, monkeypatch, drift_at
):
    prepared = _prepared(app, family_headers, child)
    before = _state(app)
    status, result, _ = _invoke(monkeypatch, tmp_path, app, prepared, drift_at=drift_at)
    assert status == 1
    assert result["state"] == "failed" and result["database_committed"] is False
    assert result["error"] == "catalog_today_protected_drift"
    assert _state(app) == before


def test_cli_postcommit_failure_is_pending_and_not_reported_as_rollback(
    app, family_headers, child, tmp_path, monkeypatch
):
    prepared = _prepared(app, family_headers, child)
    status, result, _ = _invoke(monkeypatch, tmp_path, app, prepared, drift_at=3)
    assert status == 1
    assert result["state"] == "verification_pending" and result["database_committed"] is True
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(DailyReviewPlanItem)) == 6
        assert db.scalar(select(func.count()).select_from(ReviewScheduleChange)) == 3


def test_cli_real_protection_allows_exact_append_and_dry_run_leaves_no_rows(
    app, family_headers, child, tmp_path, monkeypatch
):
    prepared = _prepared(app, family_headers, child)
    before = _state(app)
    status, result, _ = _invoke(monkeypatch, tmp_path, app, prepared, mode="dry-run", real=True)
    assert status == 0
    assert result["state"] == "dry_run_rolled_back"
    assert result["writes_committed"] == 0
    assert _state(app) == before


def test_cli_refuses_rollback_after_real_question_selection(
    app, family_headers, child, tmp_path, monkeypatch
):
    # Worksheet ownership uses its database clock, independently of planning's clock.
    monkeypatch.setattr(
        worksheets, "database_now", lambda _db: datetime(2026, 12, 8, 6, tzinfo=UTC)
    )
    prepared = _prepared(app, family_headers, child)
    status, result, envelope = _invoke(monkeypatch, tmp_path, app, prepared, real=True)
    assert status == 0 and result["database_committed"] is True
    with app.state.database.session_factory() as db:
        db.info["review_worksheets_enabled"] = True
        body = worksheets.today(
            db,
            prepared["family"],
            prepared["child"],
            DAY,
            prepared["plan_id"],
            include_questions=True,
        )
        assert body["questions"]
        pick_count = db.scalar(select(func.count()).select_from(BankWorksheetPick))
        assert pick_count > 0
    before = _state(app)
    output = tmp_path / "rollback.json"
    monkeypatch.setattr(
        "sys.argv",
        [
            "arrange",
            "rollback",
            "--prepared",
            str(tmp_path / "prepared.json"),
            "--output",
            str(output),
        ],
    )
    assert cli.main() == 1
    result = json.loads(output.read_text())
    assert result["database_committed"] is False
    assert result["error"] == "catalog_today_protected_drift"
    assert _state(app) == before
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(BankWorksheetPick)) == pick_count
        assert cli.protected(db, prepared) != envelope["protected"]
