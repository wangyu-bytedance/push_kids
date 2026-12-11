"""The closed CLI must preserve non-content data and reject stale editorial input."""

import copy
import json
from types import SimpleNamespace

import pytest
from push_kids.persistence.models import DailyReviewPlan, DailyReviewPlanItem, ReviewItem
from push_kids.platform.time import local_date
from push_kids.review_worksheets.catalog_details import guard_selected_questions
from push_kids.review_worksheets.models import BankWorksheetPick
from sqlalchemy import select

from tests.integration.test_catalog_detail_backfill import prepared
from tools import backfill_catalog_review_details as cli


def source_preimages(manifest):
    result = {}
    for m in manifest["before"]["materials"]:
        result[m["id"]] = {
            **{k: m[k] for k in ("revision", "edit_version", "status")},
            "rules": json.loads(m["rules_json"]),
            "points": json.loads(m["exam_points_json"]),
            "questions": [
                {
                    **{k: q[k] for k in ("id", "ordinal", "prompt", "answer", "explanation")},
                    "point_id": q["exam_point_id"],
                    "point": q["exam_point_label"],
                }
                for q in manifest["before"]["questions"]
                if q["material_id"] == m["id"]
            ],
        }
    return {"expected_content": result}


@pytest.mark.parametrize("kind", ["revision", "prompt", "scope"])
def test_editorial_source_cannot_be_rebased_over_changed_content(app, family_headers, child, kind):
    manifest = prepared(app, family_headers, child)
    source = source_preimages(manifest)
    cli.check_source_preimage(manifest, source)
    stale = copy.deepcopy(source)
    item = next(iter(stale["expected_content"].values()))
    if kind == "revision":
        item["revision"] += 1
    elif kind == "prompt":
        item["questions"][0]["prompt"] = "旧稿未覆盖家长修改"
    else:
        stale["expected_content"].pop(next(iter(stale["expected_content"])))
    with pytest.raises(ValueError, match="catalog_detail_source_"):
        cli.check_source_preimage(manifest, stale)


def invoke(monkeypatch, tmp_path, app, manifest, mode):
    with app.state.database.session_factory() as db:
        envelope = {"content": manifest, "protected": cli.protected(db, manifest)}
    envelope["digest"] = cli.digest(envelope)
    path, output = tmp_path / "prepared.json", tmp_path / "result.json"
    cli.private_write(path, envelope)
    store = SimpleNamespace(
        session_factory=app.state.database.session_factory,
        verify_cloud_schema=lambda **kw: None,
        engine=SimpleNamespace(dispose=lambda: None),
    )
    monkeypatch.setattr(cli, "database", lambda: store)
    monkeypatch.setattr(
        "sys.argv", ["details", mode, "--prepared", str(path), "--output", str(output)]
    )
    return output


def test_cli_dry_run_and_apply_protect_progress_and_then_verify(
    app, family_headers, child, monkeypatch, tmp_path
):
    manifest = prepared(app, family_headers, child)
    with app.state.database.session_factory() as db:
        before = cli.protected(db, manifest)
    output = invoke(monkeypatch, tmp_path, app, manifest, "dry-run")
    assert cli.main() == 0
    assert json.loads(output.read_text())["writes_committed"] == 0
    with app.state.database.session_factory() as db:
        assert cli.protected(db, manifest) == before
    invoke(monkeypatch, tmp_path, app, manifest, "apply")
    assert cli.main() == 0
    assert json.loads(output.read_text())["verification"]["state"] == "verified"
    with app.state.database.session_factory() as db:
        assert cli.protected(db, manifest) == before
    invoke(monkeypatch, tmp_path, app, manifest, "apply")
    assert cli.main() == 0
    assert json.loads(output.read_text())["state"] == "already_applied"


@pytest.mark.parametrize("drift_at", [1, 2, 3])
def test_cli_protected_drift_rolls_back_or_reports_postcommit_pending(
    app, family_headers, child, monkeypatch, tmp_path, drift_at
):
    manifest = prepared(app, family_headers, child)
    output = invoke(monkeypatch, tmp_path, app, manifest, "apply")
    actual = cli.protected
    calls = 0

    def protection(db, context):
        nonlocal calls
        calls += 1
        value = actual(db, context)
        return {**value, "drift": True} if calls == drift_at else value

    monkeypatch.setattr(cli, "protected", protection)
    assert cli.main() == 1
    result = json.loads(output.read_text())
    assert result["database_committed"] == (drift_at == 3)
    assert result["state"] == ("verification_pending" if drift_at == 3 else "failed")
    with app.state.database.session_factory() as db:
        if drift_at < 3:
            materials, questions = cli.catalog_detail_backfill._current(db, manifest, False)
            assert cli.catalog_detail_backfill._state(materials, questions) == manifest["before"]
        else:
            assert cli.catalog_detail_backfill.verify(db, manifest)["state"] == "verified"


def test_real_worksheet_owner_guard_blocks_selected_question(app, family_headers, child):
    manifest = prepared(app, family_headers, child)
    q = manifest["before"]["questions"][0]
    with app.state.database.session_factory.begin() as db:
        review = db.scalar(
            select(ReviewItem).where(ReviewItem.knowledge_item_id == q["knowledge_id"])
        )
        plan = DailyReviewPlan(
            family_id=q["family_id"],
            child_id=q["child_id"],
            plan_date=local_date(),
            budget_minutes=30,
        )
        db.add(plan)
        db.flush()
        item = DailyReviewPlanItem(
            family_id=q["family_id"],
            child_id=q["child_id"],
            plan_id=plan.id,
            review_item_id=review.id,
            ordinal=1,
            estimated_minutes=5,
        )
        db.add(item)
        db.flush()
        db.add(
            BankWorksheetPick(
                family_id=q["family_id"],
                child_id=q["child_id"],
                plan_id=plan.id,
                plan_item_id=item.id,
                knowledge_id=q["knowledge_id"],
                question_id=q["id"],
                plan_date=local_date(),
                ordinal=1,
            )
        )
    with app.state.database.session_factory() as db:
        guard_selected_questions(db, q["family_id"], q["child_id"], set())
        guard_selected_questions(db, "other-family", q["child_id"], {q["id"]})
        with pytest.raises(ValueError, match="catalog_detail_selected_question"):
            guard_selected_questions(db, q["family_id"], q["child_id"], {q["id"]})
