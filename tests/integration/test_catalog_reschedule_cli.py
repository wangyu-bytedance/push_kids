"""The maintenance CLI must roll back protection drift and report committed failures."""

import json
from types import SimpleNamespace

import pytest
from push_kids.persistence.models import ReviewItem, ReviewScheduleChange
from sqlalchemy import func, select

from tests.integration import test_catalog_reschedule as reschedule_cases
from tests.integration.test_catalog_reschedule import prepared_catalog, schedule_snapshot
from tools import reschedule_catalog_reviews as cli

catalog_clock = reschedule_cases.catalog_clock


def invoke(monkeypatch, tmp_path, app, prepared, drift_at):
    envelope = {"planning": prepared, "protected": {"sentinel": "same"}}
    envelope["digest"] = cli.digest(envelope)
    source = tmp_path / "prepared.json"
    output = tmp_path / "result.json"
    cli.private_write(source, envelope)
    store = SimpleNamespace(
        session_factory=app.state.database.session_factory,
        verify_cloud_schema=lambda **kwargs: None,
        engine=SimpleNamespace(dispose=lambda: None),
    )
    monkeypatch.setattr(cli, "database", lambda: store)
    calls = 0

    def protection(db, context):
        nonlocal calls
        calls += 1
        return {"sentinel": "drift" if calls == drift_at else "same"}

    monkeypatch.setattr(cli, "protected", protection)
    monkeypatch.setattr(
        "sys.argv",
        ["reschedule", "apply", "--prepared", str(source), "--output", str(output)],
    )
    status = cli.main()
    return status, json.loads(output.read_text())


@pytest.mark.parametrize("drift_at", [1, 2])
def test_cli_protection_drift_before_or_after_mutation_rolls_back(
    app, family_headers, child, tmp_path, monkeypatch, drift_at
):
    prepared = prepared_catalog(app, family_headers, child)
    before = schedule_snapshot(app)
    status, result = invoke(monkeypatch, tmp_path, app, prepared, drift_at)
    assert status == 1
    assert result["state"] == "failed"
    assert result["database_committed"] is False
    assert result["error"] == "catalog_reschedule_protected_drift"
    assert schedule_snapshot(app) == before
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(ReviewScheduleChange)) == 0


def test_cli_postcommit_verification_failure_reports_pending_without_reapplying(
    app, family_headers, child, tmp_path, monkeypatch
):
    prepared = prepared_catalog(app, family_headers, child)
    status, result = invoke(monkeypatch, tmp_path, app, prepared, 3)
    assert status == 1
    assert result["state"] == "verification_pending"
    assert result["database_committed"] is True
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(ReviewScheduleChange)) == 126
        assert min(db.scalars(select(ReviewItem.due_date))).isoformat() == "2026-12-07"
        verified = cli.catalog_reschedule.verify(db, prepared)
        assert verified["state"] == "verified"
        assert verified["dates_exact"] is True
