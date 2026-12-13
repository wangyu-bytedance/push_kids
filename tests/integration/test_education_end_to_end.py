"""Read the actual daily-plan and Todo projections, without a model or user data."""

import pytest
from push_kids.persistence.models import KnowledgeItem, ReviewItem
from push_kids.planning.service import PlanningService
from push_kids.platform.time import local_date

from tests.integration.test_education_migration import deletion_app as deletion_app
from tests.integration.test_knowledge_catalog import catalogue_scope


def test_mixed_identity_versions_keep_original_plan_and_todos(app, client, child):
    with app.state.database.session_factory() as db:
        scope = catalogue_scope(db, child["id"])
        expected = {}
        for index, key in enumerate(("cn:" + "a" * 64, "cn2:" + "b" * 64, "cn2:invalid")):
            point = KnowledgeItem(
                family_id=scope.family_id,
                child_id=scope.child_id,
                subject_id=scope.subject_id,
                identity_key=key,
                normalized_name=f"synthetic-{index}",
                name=f"合成{index}",
                estimated_minutes=1,
            )
            db.add(point)
            db.flush()
            db.add(
                ReviewItem(
                    family_id=scope.family_id,
                    child_id=scope.child_id,
                    knowledge_item_id=point.id,
                    due_date=local_date(),
                    interval_days=1,
                )
            )
            expected[point.id] = key if index < 2 else None
        db.commit()
        args = (db, scope.family_id, scope.child_id)
        for observe in (False, True):
            plan = PlanningService.daily_review_selection(*args, include_observed=observe)
            page = PlanningService.daily_todo_page(*args, include_observed=observe)
            cards = [item for group in page["groups"] for item in group["items"]]
            for rows in (plan["all_items"], cards):
                assert {
                    item["knowledge_id"]: item["canonical_identity"] for item in rows
                } == expected


def test_evaluation_cannot_promote_unreviewed_inputs_or_partial_runs():
    from tools.evaluate_education import coverage, registered_assets

    assets = registered_assets()
    report = coverage(assets, [], [])
    assert report["inputs"] == 66
    assert len(report["missing_reviews"]) == 66
    assert report["missing_runs"] == 24
    assert report["status"] == "BLOCKED"


def _evaluation_trials():
    import json
    from hashlib import sha256
    from itertools import product

    from push_kids.material_analysis.contracts import EvaluationRow

    from tools.evaluate_education import Review

    assets = {"sample-a": "a" * 64, "sample-b": "b" * 64}
    ordered = sha256(json.dumps(list(assets.items()), separators=(",", ":")).encode()).hexdigest()
    reviews = [
        Review(
            asset_id=name,
            source_sha=sha,
            family_alias="family-x",
            split="regression",
            labeler_alias="human-1",
            reviewer_alias="human-2",
            frozen=True,
            gold_sha="c" * 64,
            split_sha="d" * 64,
        )
        for name, sha in assets.items()
    ]
    report_rows = [
        EvaluationRow(
            run_id=f"{a}-{s[0]}-{t}-{layer}",
            arm=a,
            skill=s,
            trial=t,
            layer=layer,
            asset_ids=list(assets),
            family_alias="family-x",
            stage="validated",
            stratum="math",
            source_sha=ordered,
            gold_sha="c" * 64,
            split_sha="d" * 64,
            manifest_sha="e" * 64,
            status="ok",
            tp=1,
            fp=0,
            fn=0,
            abstained=0,
            violations=0,
            attempts=1,
            input_tokens=500,
            output_tokens=100,
            duration_ms=12,
            cost_fen=7,
            issue=None,
        )
        for a, s, t, layer in product(
            ("baseline", "candidate"),
            ("identify-knowledge", "analyze-wrong-questions"),
            (1, 2, 3),
            ("fixed", "live"),
        )
    ]
    return assets, reviews, report_rows


def test_evaluation_separates_skills_versions_and_trials():
    import pytest

    from tools.evaluate_education import coverage

    assets, reviews, report_rows = _evaluation_trials()
    report = coverage(assets, reviews, report_rows, rate_sha="f" * 64)
    assert report["missing_runs"] == 0 and len(report["runs"]) == 24
    assert report["status"] == "PENDING_QUALITY_REVIEW"
    with pytest.raises(ValueError, match="source"):
        coverage(assets, reviews, [report_rows[0].model_copy(update={"source_sha": "a" * 64})])
    with pytest.raises(ValueError, match="source"):
        coverage(
            assets,
            reviews,
            [report_rows[0].model_copy(update={"asset_ids": list(reversed(assets))})],
        )
    with pytest.raises(ValueError, match="regression"):
        coverage(
            {"CN-PDF-1": "a" * 64},
            [reviews[0].model_copy(update={"asset_id": "CN-PDF-1", "split": "blind"})],
            [],
        )
    with pytest.raises(ValueError, match="unresolved"):
        coverage(assets, [reviews[0].model_copy(update={"family_alias": "UNRESOLVED"})], [])
    assert coverage(assets, reviews, report_rows)["status"] == "BLOCKED"
    assert coverage(assets, reviews, report_rows[1:], rate_sha="f" * 64)["status"] == "BLOCKED"
    with pytest.raises(ValueError):
        coverage(
            assets, [reviews[0], reviews[1].model_copy(update={"split": "blind"})], report_rows
        )
    with pytest.raises(ValueError):
        coverage(assets, reviews, report_rows + [report_rows[0]])
    for patch in ({"violations": 1}, {"cost_fen": 301}, {"duration_ms": 240001}):
        rows = [*report_rows[:-1], report_rows[-1].model_copy(update=patch)]
        assert coverage(assets, reviews, rows, rate_sha="f" * 64)["status"] == "FAIL"
    empty = [*report_rows[:-1], report_rows[-1].model_copy(update={"tp": 0})]
    report = coverage(assets, reviews, empty, rate_sha="f" * 64)
    assert report["status"] == "BLOCKED"
    assert any(stat["recall"] is None for stat in report["runs"])


def test_evaluation_requires_the_same_ordered_pages_in_all_three_trials():
    import json
    from hashlib import sha256

    from tools.evaluate_education import coverage

    assets, reviews, rows = _evaluation_trials()
    pages = list(reversed(assets))
    digest = sha256(json.dumps([(p, assets[p]) for p in pages], separators=(",", ":")).encode())
    swapped = rows[0].model_copy(update={"asset_ids": pages, "source_sha": digest.hexdigest()})
    report = coverage(assets, reviews, [swapped, *rows[1:]], rate_sha="f" * 64)
    assert report["missing_runs"] == 0
    assert report["status"] == "BLOCKED"


def test_evaluation_cannot_count_the_same_batch_twice_under_a_fresh_id():
    from tools.evaluate_education import coverage

    assets, reviews, rows = _evaluation_trials()
    extra = rows[0].model_copy(update={"run_id": "duplicate"})
    report = coverage(assets, reviews, [*rows, extra], rate_sha="f" * 64)
    assert report["status"] == "BLOCKED"
    assert sum(run["batches"] for run in report["runs"]) == 25


def test_evaluation_requires_matching_projections_without_double_charging():
    from tools.evaluate_education import coverage

    assets, reviews, rows = _evaluation_trials()
    raw = [r.model_copy(update={"stage": "raw"}) for r in rows]
    complete = coverage(assets, reviews, [*reversed(raw), *rows], rate_sha="f" * 64)
    assert complete["status"] == "PENDING_QUALITY_REVIEW"
    assert all(run["cost_fen"] == 7 and run["batches"] == 1 for run in complete["runs"])
    for patch in ({"stage": "other"}, {"stratum": "other"}):
        changed = [raw[0].model_copy(update=patch), *raw[1:], *rows]
        assert coverage(assets, reviews, changed, rate_sha="f" * 64)["status"] == "BLOCKED"
    assert coverage(assets, reviews, [*raw[1:], *rows], rate_sha="f" * 64)["status"] == "BLOCKED"


def test_evaluation_compares_the_two_arms_on_identical_ordered_batches():
    import json
    from hashlib import sha256

    from tools.evaluate_education import coverage

    assets, reviews, rows = _evaluation_trials()
    pages = list(reversed(assets))
    digest = sha256(json.dumps([(p, assets[p]) for p in pages], separators=(",", ":")).encode())
    swapped, split, different_stage = [], [], []
    for row in rows:
        if row.arm == "baseline":
            swapped.append(row)
            split.append(row)
            different_stage.append(row)
            continue
        swapped.append(
            row.model_copy(update={"asset_ids": pages, "source_sha": digest.hexdigest()})
        )
        different_stage.append(row.model_copy(update={"stage": "candidate_stage"}))
        for page in pages:
            split.append(
                row.model_copy(
                    update={
                        "run_id": f"{row.run_id}-{page}",
                        "asset_ids": [page],
                        "source_sha": assets[page],
                    }
                )
            )
    for changed in (swapped, split):
        assert coverage(assets, reviews, changed, rate_sha="f" * 64)["status"] == "BLOCKED"
    control = coverage(assets, reviews, different_stage, rate_sha="f" * 64)
    assert control["status"] == "PENDING_QUALITY_REVIEW"


def test_evaluation_unknown_cost_cannot_hide_a_known_budget_violation():
    import json
    from hashlib import sha256
    from itertools import permutations

    from tools.evaluate_education import coverage

    _, reviews, rows = _evaluation_trials()
    assets = {f"p{i}": sha256(str(i).encode()).hexdigest() for i in range(5)}
    gold = [
        reviews[0].model_copy(update={"asset_id": page, "source_sha": digest})
        for page, digest in assets.items()
    ]
    batches = []
    for i, pages in enumerate(permutations(assets)):
        ordered = json.dumps([(p, assets[p]) for p in pages], separators=(",", ":"))
        batches.append(
            rows[0].model_copy(
                update={
                    "run_id": f"batch-{i}",
                    "asset_ids": list(pages),
                    "source_sha": sha256(ordered.encode()).hexdigest(),
                    "cost_fen": 300,
                }
            )
        )
    unknown = batches[-1].model_copy(update={"cost_fen": None})
    second_projection = batches[0].model_copy(update={"stage": "raw"})
    at_limit = [*batches[:100], second_projection, unknown]
    assert coverage(assets, gold, at_limit, rate_sha="f" * 64)["status"] == "BLOCKED"
    report = coverage(assets, gold, [*at_limit, batches[100]], rate_sha="f" * 64)
    assert report["runs"][0]["cost_fen"] is None
    assert report["status"] == "FAIL"


def test_factory_education_closed_by_default(client, child, family_headers):
    base = f"/api/v1/children/{child['id']}/education"
    headers = family_headers | {"X-Client-Capabilities": "education-2, education-2.1"}
    result = client.get(base + "/capabilities", headers=headers)
    assert result.status_code == 200
    caps = result.json()["data"]
    assert caps["contract_revision"] == "EDU-CONTRACTS-03"
    assert not any(caps[k] for k in ("learning", "mistake", "writable", "auto_save", "assisted"))
    legacy = family_headers | {"X-Client-Capabilities": "education-2"}
    old_caps = client.get(base + "/capabilities", headers=legacy).json()["data"]
    assert "contract_revision" not in old_caps
    for path in ("/learning-batches", "/batches/id/confirm", "/batches/id/cancel"):
        rejected = client.post(base + path, headers=headers, json={})
        assert rejected.status_code == 409
        assert rejected.json()["error"]["code"] == "capability_unavailable"


def test_education_http_contract_and_cancellation(app, family_headers):
    import json
    from pathlib import Path

    from fastapi.testclient import TestClient
    from push_kids.bootstrap.education import EducationAccess
    from push_kids.material_analysis import service
    from push_kids.material_analysis.contracts import (
        ActorScope,
        Batch,
        BatchSnapshot,
        Capabilities,
        Capabilities03,
        Error,
        InputBinding,
    )
    from push_kids.persistence.models import AgentJob, LearningSubmission
    from push_kids.platform.time import utcnow

    app.state.education_access = EducationAccess(readable=True, allow_cancel=True)
    source = Path(__file__).parents[2] / "specs/evidence/education-20261212/EDU-00"
    original = json.loads((source / "EDU-CONTRACTS-02.openapi.json").read_bytes())
    expected = {
        (m, p, op["operationId"])
        for p, route in original["paths"].items()
        for m, op in route.items()
    }
    expected.add(
        (
            "get",
            "/api/v1/children/{child_id}/education/batches/{batch_id}/receipts",
            "listBatchReceipts",
        )
    )
    actual = {
        (m, p, op["operationId"])
        for p, route in app.openapi()["paths"].items()
        if "/education/" in p
        for m, op in route.items()
    }
    assert actual == expected
    with TestClient(app) as client:
        child = client.post(
            "/api/v1/children",
            headers=family_headers,
            json={
                "name": "合成",
                "grade": "小学二年级",
                "daily_budget_minutes": 15,
            },
        ).json()["id"]
        base = f"/api/v1/children/{child}/education"
        old = dict(family_headers, **{"X-Client-Capabilities": "education-2"})
        new = old | {"X-Client-Capabilities": "education-2, education-2.1"}

        def error(response, status, code):
            assert response.status_code == status, response.text
            body = Error.model_validate(response.json()).error
            assert body.code == code and body.retryable is False and body.request_id
            assert "sensitive" not in response.text

        cap = base + "/capabilities"
        error(client.get(cap, headers=family_headers), 409, "client_upgrade_required")
        error(client.get(cap + "?sensitive=1", headers=new), 422, "invalid_input")
        error(client.get(cap, headers=new | {"X-Family-ID": "other"}), 404, "not_found")
        assert not Capabilities.model_validate(client.get(cap, headers=old).json()["data"]).progress
        discovery = client.get(cap, headers=new)
        assert discovery.headers["cache-control"] == "no-store"
        current = Capabilities03.model_validate(discovery.json()["data"])
        assert (
            current.learning and current.writable and not current.auto_save and not current.assisted
        )
        profile = f"/api/v1/children/{child}"
        assert client.post(profile + "/archive", headers=family_headers).status_code == 200
        archived = client.get(cap, headers=new)
        assert archived.status_code == 200
        archived_caps = Capabilities03.model_validate(archived.json()["data"])
        assert archived_caps.learning and not archived_caps.writable
        error(client.get(cap, headers=new | {"X-Family-ID": "other"}), 404, "not_found")
        assert client.post(profile + "/restore", headers=family_headers).status_code == 200
        actor = ActorScope(
            family_id=family_headers["X-Family-ID"], child_id=child, actor_id="local"
        )
        with app.state.database.session_factory.begin() as db:
            sub = LearningSubmission(
                family_id=actor.family_id,
                child_id=child,
                intake_actor="local",
                input_text="合成",
                occurred_at=utcnow(),
                source="manual",
                state="queued",
            )
            db.add(sub)
            db.flush()
            batch_id = sub.id
            binding = InputBinding(
                actor=actor,
                batch_id=batch_id,
                revision=1,
                proposal_revision=0,
                kind="learning",
                authorization="manual_confirm",
                digest="a" * 64,
                occurred_at=sub.occurred_at,
                created_at=sub.created_at,
            )
            service.freeze_input(db, binding, [], text=sub.input_text)
            job = AgentJob(
                family_id=actor.family_id,
                submission_id=batch_id,
                state="running",
                attempts=1,
                lease_until=utcnow(),
            )
            sub.state = "analyzing"
            db.add(job)
            db.flush()
            job_id = job.id
        path = base + "/batches/" + batch_id
        error(client.get(path, headers=new | {"X-Family-ID": "other"}), 404, "not_found")
        Batch.model_validate(client.get(path, headers=old).json()["data"])
        snap = BatchSnapshot.model_validate(client.get(path, headers=new).json()["data"])
        assert snap.cancel_revision == 0
        receipts = path + "/receipts?revision=1"
        error(client.get(receipts, headers=old), 409, "capability_unavailable")
        response = client.get(receipts, headers=new)
        assert response.status_code == 200, response.text
        assert response.json()["data"]["items"] == []
        key = {"Idempotency-Key": "test-cancel"}
        cancel = path + "/cancel"
        data = {
            "expected_" + k: getattr(snap, k)
            for k in ("revision", "proposal_revision", "decision_revision", "cancel_revision")
        }
        error(
            client.post(cancel, headers=old | key, json={"expected_revision": 1}),
            409,
            "client_upgrade_required",
        )
        error(
            client.post(cancel, headers=new | key, json={"sensitive": "value"}),
            422,
            "invalid_input",
        )
        error(client.post(cancel, headers=new | key, content=b"x" * 65537), 413, "needs_split")
        with app.state.database.session_factory.begin() as db:
            service.bump_cancel(db, actor, batch_id, 1, expected_cancel_revision=0)
        error(client.post(cancel, headers=new | key, json=data), 409, "stale_revision")
        with app.state.database.session_factory() as db:
            assert db.get(AgentJob, job_id).state == "running"
        refreshed = BatchSnapshot.model_validate(client.get(path, headers=new).json()["data"])
        confirmed = data | {"expected_cancel_revision": refreshed.cancel_revision}
        response = client.post(cancel, headers=new | key, json=confirmed)
        assert response.status_code == 200, response.text
        assert Batch.model_validate(response.json()["data"]).phase == "cancelled"
        assert client.post(cancel, headers=new | key, json=confirmed).json() == response.json()
        error(client.post(cancel, headers=new | key, json=data), 409, "idempotency_conflict")
        with app.state.database.session_factory() as db:
            stopped = db.get(AgentJob, job_id)
            assert stopped.state == "cancelled" and stopped.lease_until is None
            assert db.get(LearningSubmission, batch_id).state == "cancelled"
        assert client.get("/health").status_code == 200


def _mixed_queue(app, child, family_headers, state):
    from push_kids.material_analysis import service
    from push_kids.material_analysis.contracts import ActorScope, InputBinding
    from push_kids.persistence.models import AgentJob, LearningSubmission, MediaObject
    from push_kids.platform.time import utcnow

    actor = ActorScope(
        family_id=family_headers["X-Family-ID"], child_id=child["id"], actor_id="local"
    )
    with app.state.database.session_factory.begin() as db:
        for name in ("education", "legacy"):
            sub = LearningSubmission(
                family_id=actor.family_id,
                child_id=actor.child_id,
                intake_actor="local",
                input_text="合成",
                occurred_at=utcnow(),
                source="manual",
                state="queued",
            )
            db.add(sub)
            db.flush()
            if name == "education":
                binding = InputBinding(
                    actor=actor,
                    batch_id=sub.id,
                    revision=1,
                    proposal_revision=0,
                    kind="learning",
                    authorization="manual_confirm",
                    digest="b" * 64,
                    occurred_at=sub.occurred_at,
                    created_at=sub.created_at,
                )
                service.freeze_input(db, binding, [], text=sub.input_text)
            sub.state = state
            if state == "cancelled":
                db.add(
                    MediaObject(
                        family_id=actor.family_id,
                        submission_id=sub.id,
                        storage_path=name,
                        uploader_subject_hmac="a" * 64,
                        idempotency_key=name,
                        state="claimed",
                        expires_at=utcnow(),
                    )
                )
            else:
                db.add(
                    AgentJob(family_id=actor.family_id, submission_id=sub.id, id=name, attempts=3)
                )


def test_legacy_media_cleanup_does_not_remove_education_sources(app, child, family_headers):
    from unittest.mock import Mock

    from push_kids.media.store import WeChatCloudMediaStore
    from push_kids.persistence.models import MediaObject
    from sqlalchemy import select

    _mixed_queue(app, child, family_headers, "cancelled")
    worker = app.state.worker
    worker.media_store = Mock(spec=WeChatCloudMediaStore)
    worker._cleanup_expired_media()
    worker.media_store.delete.assert_called_once_with("legacy")
    with app.state.database.session_factory() as db:
        assert dict(db.execute(select(MediaObject.storage_path, MediaObject.state)).all()) == {
            "legacy": "deleted",
            "education": "claimed",
        }


def test_legacy_worker_leaves_education_lease_unchanged(app, child, family_headers):
    from push_kids.persistence.models import AgentJob

    _mixed_queue(app, child, family_headers, "queued")
    assert app.state.worker.process_one()
    with app.state.database.session_factory() as db:
        assert db.get(AgentJob, "education").state == "queued"
        assert db.get(AgentJob, "legacy").state == "failed"
    assert not app.state.worker.process_one()


def test_learning_http_parent_commit_and_reopen(deletion_app, family_headers):
    from fastapi.testclient import TestClient
    from push_kids.bootstrap.education import EducationAccess
    from push_kids.learning.education_contracts import (
        LearnedEvidencePage,
        ReceiptRefPage,
        SaveReceipt,
    )
    from push_kids.persistence.models import LearningRecord, ReviewFeedback
    from sqlalchemy import func, select

    from tests.integration.test_education_confirmation import _confirm_body, _published

    app = deletion_app
    app.state.education_access = EducationAccess(readable=True, allow_confirmation=True)
    headers = family_headers | {"X-Client-Capabilities": "education-2, education-2.1"}
    with TestClient(app) as client:
        child = client.post(
            "/api/v1/children",
            headers=family_headers,
            json={"name": "合成", "grade": "小学二年级", "daily_budget_minutes": 15},
        ).json()
        base = f"/api/v1/children/{child['id']}/education"
        batch = base + "/batches/batch"
        with app.state.database.session_factory() as db:
            _, _, detail = _published(db, child)
            payload = _confirm_body(detail).model_dump(mode="json")
            assert db.scalar(select(func.count(LearningRecord.id))) == 0
        url = batch + "/confirm"
        key = {"Idempotency-Key": "manual-commit-01"}
        wrong = headers | key | {"X-Family-ID": "other-child"}
        assert client.post(url, headers=wrong, json=payload).status_code == 404
        assert (
            client.post(
                url, headers=headers | key, json=payload | {"confirmed_learned": False}
            ).status_code
            == 422
        )
        with app.state.database.session_factory() as db:
            assert db.scalar(select(func.count(LearningRecord.id))) == 0
        result = client.post(url, headers=headers | key, json=payload)
        assert result.status_code == 200, result.text
        receipt = SaveReceipt.model_validate(result.json()["data"])
        assert receipt.state == "committed"
        assert client.post(url, headers=headers | key, json=payload).json() == result.json()
        assert client.post(url, headers=wrong, json=payload).status_code == 404
        listing = client.get(batch + "/receipts?revision=1", headers=headers)
        refs = ReceiptRefPage.model_validate(listing.json()["data"])
        assert [r.operation_id for r in refs.items] == [receipt.operation_id]
        read = base + "/receipts/" + refs.items[0].operation_id
        assert client.get(read, headers=headers).json() == result.json()
        assert client.get(read, headers=wrong).status_code == 404
        evidence = base + "/occurrences/" + receipt.items[0].occurrence_id + "/sources"
        first = LearnedEvidencePage.model_validate(
            client.get(evidence, headers=headers, params={"limit": 1}).json()["data"]
        )
        second = LearnedEvidencePage.model_validate(
            client.get(
                evidence, headers=headers, params={"limit": 1, "cursor": first.next_cursor}
            ).json()["data"]
        )
        assert [(i.question_id, i.source_id) for i in first.items + second.items] == [
            ("q1", "s1"),
            ("q2", "s2"),
        ]
        assert second.next_cursor is None and first.snapshot == second.snapshot
        assert client.get(evidence, headers=wrong).status_code == 404
        with app.state.database.session_factory() as db:
            assert db.scalar(select(func.count(LearningRecord.id))) == 1
            assert db.scalar(select(func.count(ReviewItem.id))) == 1
            assert db.scalar(select(func.count(ReviewFeedback.id))) == 0


def test_http_cancel_finalizes_interrupted_receipt(deletion_app, family_headers, monkeypatch):
    import pytest
    from fastapi.testclient import TestClient
    from push_kids.bootstrap.education import EducationAccess
    from push_kids.learning import education_service, save_results
    from push_kids.learning.education_contracts import SaveReceipt
    from push_kids.persistence.models import LearningRecord, LearningSubmission
    from sqlalchemy import func, select

    from tests.integration.test_education_confirmation import _confirm_body, _published

    def interrupt(*args, **kwargs):
        raise RuntimeError("interrupted")

    app = deletion_app
    app.state.education_access = EducationAccess(readable=True, allow_cancel=True)
    headers = family_headers | {"X-Client-Capabilities": "education-2, education-2.1"}
    with TestClient(app) as client:
        child = client.post(
            "/api/v1/children",
            headers=headers,
            json={"name": "合成", "grade": "小学二年级", "daily_budget_minutes": 15},
        ).json()
        base = f"/api/v1/children/{child['id']}/education"
        batch = base + "/batches/batch"
        with app.state.database.session_factory() as db:
            ops, actor, detail = _published(db, child)
            db.get(LearningSubmission, "batch").intake_actor = "local"
            db.commit()
            with monkeypatch.context() as patch:
                patch.setattr(save_results, "save_education_slice", interrupt)
                with pytest.raises(RuntimeError, match="interrupted"):
                    education_service.confirm_learning(
                        db, ops, actor, "batch", "original-10", _confirm_body(detail)
                    )
        read = base + "/receipts/original-10"
        before = SaveReceipt.model_validate(client.get(read, headers=headers).json()["data"])
        assert before.remaining == 1 and before.items[0].state == "pending"
        snapshot = client.get(batch, headers=headers).json()["data"]
        body = {
            "expected_" + name: snapshot[name]
            for name in ("revision", "proposal_revision", "decision_revision", "cancel_revision")
        }
        key = headers | {"Idempotency-Key": "stop-original-10"}
        first = client.post(batch + "/cancel", headers=key, json=body)
        assert first.status_code == 200, first.text
        assert client.post(batch + "/cancel", headers=key, json=body).json() == first.json()
        listing = client.get(batch + "/receipts?revision=1", headers=headers).json()["data"]
        assert [r["operation_id"] for r in listing["items"]] == ["original-10"]
        after = SaveReceipt.model_validate(client.get(read, headers=headers).json()["data"])
        assert (after.state, after.remaining) == ("cancelled", 0)
        assert after.revision == before.revision + 1
        assert (after.items[0].state, after.items[0].issue) == ("rejected", "parent_decision")
        with app.state.database.session_factory() as db:
            assert db.scalar(select(func.count(LearningRecord.id))) == 0
            assert db.scalar(select(func.count(ReviewItem.id))) == 0


def test_mistake_http_correction_never_schedules(deletion_app, family_headers):
    from contextlib import contextmanager

    from fastapi.testclient import TestClient
    from push_kids.bootstrap.education import EducationAccess
    from push_kids.mistakes import sources
    from push_kids.mistakes.models import MistakeAttempt

    from tests.integration.test_education_mistakes import located, protected, published, uploaded

    app = deletion_app
    app.state.education_access = EducationAccess(readable=True, allow_attempt_actions=True)
    headers = family_headers | {"X-Client-Capabilities": "education-2, education-2.1"}
    with TestClient(app) as client:
        child = client.post(
            "/api/v1/children",
            headers=family_headers,
            json={"name": "合成", "grade": "小学二年级", "daily_budget_minutes": 15},
        ).json()
        with contextmanager(uploaded.__wrapped__)(app, client, child, family_headers) as upload:
            db, ctx, batch, entries = published.__wrapped__(located.__wrapped__(upload))
            cid = child["id"]
            aid = entries[0].attempt_id
            sibling = entries[2].attempt_id
            qid = db.get(MistakeAttempt, aid).question_id
            assert protected(db) == [0, 0, 0, 0]
            db.rollback()
            root = f"/api/v1/children/{cid}/education"
            detail = f"{root}/mistakes/{qid}/attempts/{aid}"
            url = detail + "/actions"
            data = {"action": "mark_corrected", "confirmed": True, "expected_revision": 1}
            key = headers | {"Idempotency-Key": "mark-attempt-01"}
            wrong = key | {"X-Family-ID": "other-family"}
            assert client.post(url, headers=wrong, json=data).status_code == 404
            assert client.get(detail, headers=headers).json()["data"]["corrected_at"] is None
            response = client.post(url, headers=key, json=data)
            assert response.status_code == 200
            assert response.json()["data"]["revision"] == 2
            assert client.post(url, headers=key, json=data).json() == response.json()
            assert client.get(detail, headers=headers).json()["data"]["corrected_at"]
            withdrawal = headers | {"Idempotency-Key": "withdraw-01"}
            data["action"] = "withdraw"
            assert client.post(url, headers=withdrawal, json=data).status_code == 409
            data["expected_revision"] = 2
            result = client.post(url, headers=withdrawal, json=data)
            assert result.status_code == 200 and result.json()["data"]["withdrawn"]
            assert client.post(url, headers=withdrawal, json=data).json() == result.json()
            assert client.get(detail, headers=headers).status_code == 404
            assert db.get(MistakeAttempt, sibling)
            assert len(sources.retained(db, ctx.family_id, cid, batch.batch_id)) == 2
            assert protected(db) == [0, 0, 0, 0]


def test_resolution_questions_include_only_direct_parent_sources(app, child, family_headers):
    from contextlib import contextmanager

    import pytest
    from push_kids.bootstrap.analysis_completion import resolution_questions
    from push_kids.material_analysis import service
    from push_kids.platform.errors import ConflictError, NotFoundError

    from tests.integration.test_material_analysis import material, node, publish

    with contextmanager(material.__wrapped__)(app, child, family_headers) as case:
        db, _, binding, adapter, params = case
        parent = node(adapter, 1)
        publish(db, binding, params, [parent])
        children = [node(adapter, i, parent) for i in range(2, 22)]
        publish(db, binding, dict(params, shard=2, fingerprint="c" * 64), children)
        keys = [q.question_id for q, _, _ in children]
        args = (db, binding)
        iid, decision, _ = service.get_evidence(
            db, binding.actor, binding.batch_id, binding.revision, keys
        )
        scope = dict(input_id=iid, decision_revision=decision)
        evidence, shared = resolution_questions(*args, question_ids=keys, **scope)
        assert set(evidence) == set(shared) == set(keys)
        allowed = [key for key in keys if evidence[key][0].subject_id == parent[0].subject_id]
        assert len(allowed) == 6
        for key in keys:
            assert shared[key] == (parent[1] if key in allowed else [])
            assert evidence[key][0].shared_source_ids == [parent[1][0].source_id]
        own = evidence[allowed[0]]
        assert set(own[0].shared_source_ids) == {parent[1][0].source_id}
        assert not set(own[0].shared_source_ids).intersection(r.source_id for r in own[1])
        one, refs = resolution_questions(*args, question_ids=allowed[:1], **scope)
        assert set(one) == {allowed[0]} and refs == {allowed[0]: parent[1]}
        with pytest.raises(ValueError):
            resolution_questions(*args, question_ids=[*keys, parent[0].question_id], **scope)
        with pytest.raises(NotFoundError):
            resolution_questions(*args, question_ids=["alien"], **scope)
        with pytest.raises(ConflictError):
            resolution_questions(*args, question_ids=keys, input_id="another", decision_revision=0)
        service.advance_decision(
            db,
            binding.actor,
            binding.batch_id,
            binding.revision,
            expected_decision_revision=decision,
        )
        with pytest.raises(ConflictError):
            resolution_questions(*args, question_ids=keys, **scope)


def test_target_plan_cannot_finish_a_staged_prefix(app, child):
    import pytest
    from push_kids.bootstrap.analysis_completion import (
        freeze_learning_targets,
        publish_learning_targets,
    )
    from push_kids.knowledge.curriculum_directory_contracts import ResolveRequest, ResolveResult
    from push_kids.knowledge.education_targets import stage_target
    from push_kids.material_analysis import service as material
    from push_kids.material_analysis.contracts import ActorScope, InputBinding
    from push_kids.material_analysis.models import MaterialInput
    from push_kids.persistence.models import LearningSubmission
    from push_kids.platform.errors import ConflictError

    from tests.integration.test_education_confirmation import _seal_auto_fixture
    from tests.integration.test_education_textbook_resolution import scope_for, seed

    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        actor = ActorScope(family_id=scope.family_id, child_id=scope.child_id, actor_id="local")
        args = seed(db, scope)
        db.get(MaterialInput, "input").authorization = "auto"
        db.get(LearningSubmission, "batch").intake_actor = "local"
        db.flush()
        _seal_auto_fixture(db, actor, args)
        sub, job = material.lock_batch(db, actor, "batch")
        binding = InputBinding(
            batch_id="batch",
            revision=1,
            actor=actor,
            proposal_revision=0,
            occurred_at=sub.occurred_at,
            created_at=sub.created_at,
            kind="learning",
            authorization="auto",
            digest="a" * 64,
        )
        lease = dict(job_id=job.id, attempt=job.attempts, lease=job.lease_until)
        first = args["target"]
        last = first.model_copy(update={"target_id": "tail"})
        one = args["result"]
        two = one.model_copy(update={"target_id": "tail"})
        requests = [
            ResolveRequest(batch_id="batch", revision=1, targets=[t], book=None)
            for t in (first, last)
        ]
        results = [ResolveResult(batch_id="batch", revision=1, items=[r]) for r in (one, two)]

        def freeze(targets, shards):
            return freeze_learning_targets(db, binding, **lease, generated=targets, requests=shards)

        with pytest.raises(ConflictError):
            freeze([], [])
        with pytest.raises(ConflictError):
            freeze([first, last], requests[:1])
        with pytest.raises(ConflictError):
            freeze([first, first], requests[:1] * 2)
        missing_q = first.model_copy(update={"question_ids": ["q1"]})
        with pytest.raises(ConflictError):
            freeze([missing_q], [requests[0].model_copy(update={"targets": [missing_q]})])
        plan = freeze([first, last], requests)
        stage_target(db, scope, **args)
        with pytest.raises(ConflictError):
            freeze([first], requests[:1])
        for invalid in (results, results[:1], results[::-1], results[:1] * 2):
            with pytest.raises(ConflictError):
                publish_learning_targets(db, plan, results=invalid)
        assert material.current_batch(db, actor, "batch")[1].proposal_revision == 0
        stage_target(db, scope, **dict(args, ordinal=2, target=last, result=two))
        wrong = two.model_copy(update={"question_ids": ["q1"]})
        with pytest.raises(ConflictError):
            publish_learning_targets(
                db, plan, results=[results[0], results[1].model_copy(update={"items": [wrong]})]
            )
        assert publish_learning_targets(db, plan, results=results) == "ready"
        manifest = ((1, scope.subject_id, "t"), (2, scope.subject_id, "tail"))
        assert material.get_authorization(db, actor, "batch", 1, target_manifest=manifest) == "auto"
        with pytest.raises(ConflictError):
            material.get_authorization(db, actor, "batch", 1, target_manifest=manifest[:1])
        with pytest.raises(ConflictError):
            publish_learning_targets(db, plan, results=results)


def test_explicit_zero_target_plan_requires_the_full_sealed_input(
    app, child, family_headers, monkeypatch
):
    from contextlib import contextmanager

    import pytest
    from push_kids.bootstrap import analysis_completion
    from push_kids.bootstrap.analysis_completion import (
        freeze_learning_targets,
        publish_learning_targets,
    )
    from push_kids.material_analysis import service
    from push_kids.platform.errors import ConflictError, NotFoundError

    from tests.integration.test_material_analysis import automatic, claim, material, publish

    with contextmanager(material.__wrapped__)(app, child, family_headers) as case:
        db, _, source, locator, params = case
        binding = automatic(db, source)
        notice = locator.locate(
            order=1,
            locator=None,
            statement=None,
            subject=None,
            status="no_learning_target",
            parent=None,
            fragments=[],
        )
        publish(db, binding, params, [notice])
        lease = claim(params)
        with pytest.raises(ConflictError):
            freeze_learning_targets(db, binding, **lease, generated=[], requests=[])
        assert service.seal_location(db, binding, **lease, fingerprints=[params["fingerprint"]])
        with pytest.raises(ConflictError):
            freeze_learning_targets(
                db, binding, **(lease | {"attempt": 2}), generated=[], requests=[]
            )

        def wrong_scope(*args, **kwargs):
            raise NotFoundError("scope mismatch")

        with monkeypatch.context() as patch:
            patch.setattr(analysis_completion, "read_target_manifest", wrong_scope)
            with pytest.raises(NotFoundError):
                freeze_learning_targets(db, binding, **lease, generated=[], requests=[])
        plan = freeze_learning_targets(db, binding, **lease, generated=[], requests=[])
        assert publish_learning_targets(db, plan, results=[]) == "partial"
        with pytest.raises(ConflictError):
            service.get_authorization(db, binding.actor, binding.batch_id, 1, target_manifest=())


def _durable_education_app(tmp_path, url):
    from push_kids.bootstrap.app import create_app
    from push_kids.platform.config import Settings

    return create_app(
        Settings(
            PUSH_KIDS_ENV="test",
            PUSH_KIDS_DATABASE_URL=url,
            PUSH_KIDS_MEDIA_ROOT=tmp_path / "media",
            PUSH_KIDS_AI_PROVIDER="test",
            PUSH_KIDS_RUN_WORKER=False,
            PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=False,
        )
    )


def test_missing_education_input_must_not_reclassify_a_queued_job(
    tmp_path, monkeypatch, family_headers
):
    from pathlib import Path

    import sqlalchemy as sa
    from alembic import command
    from alembic.config import Config
    from fastapi.testclient import TestClient
    from push_kids.persistence.models import AgentJob

    url = f"sqlite:///{tmp_path / 'mixed-queue.db'}"
    monkeypatch.setenv("PUSH_KIDS_DATABASE_URL", url)
    cfg = Config()
    cfg.set_main_option("script_location", str(Path(__file__).parents[2] / "apps/api/migrations"))
    command.upgrade(cfg, "head")
    app = _durable_education_app(tmp_path, url)
    with TestClient(app) as client:
        child = client.post(
            "/api/v1/children",
            headers=family_headers,
            json={"name": "合成", "grade": "小学二年级", "daily_budget_minutes": 15},
        ).json()
        _mixed_queue(app, child, family_headers, "queued")
        assert app.state.worker.process_one()
        assert not app.state.worker.process_one()
    restarted = _durable_education_app(tmp_path, url)
    database = restarted.state.database
    try:
        with database.engine.begin() as conn:
            conn.exec_driver_sql("DROP TABLE edu_inputs")
        with pytest.raises(RuntimeError, match="Education"), TestClient(restarted):
            pytest.fail("Broken schema must fail startup before worker scheduling")
        assert not sa.inspect(database.engine).has_table("edu_inputs")
        with database.session_factory() as db:
            assert db.info["education_schema_ready"] is None
            with pytest.raises(RuntimeError, match="schema"):
                db.get(AgentJob, "education")
        with database.engine.connect() as conn:
            assert dict(conn.execute(sa.select(AgentJob.id, AgentJob.state)).all()) == {
                "education": "queued",
                "legacy": "failed",
            }
    finally:
        database.engine.dispose()


@pytest.mark.parametrize("cap", ["education-2", "education-2, education-2.1"])
@pytest.mark.parametrize("operation", ["confirm", "cancel"])
def test_read_batch_cannot_mix_input_and_counts(
    deletion_app, tmp_path, family_headers, monkeypatch, cap, operation
):
    from fastapi.testclient import TestClient
    from push_kids.bootstrap import education
    from push_kids.persistence.models import LearningSubmission

    from tests.integration.test_education_confirmation import _confirm_body, _published

    app = deletion_app
    sqlite = app.state.database.engine.dialect.name == "sqlite"
    if sqlite:
        app = _durable_education_app(tmp_path, f"sqlite:///{tmp_path / 'wal.db'}")
    app.state.education_access = education.EducationAccess(
        readable=True, allow_confirmation=True, allow_cancel=True
    )
    with TestClient(app) as client, monkeypatch.context() as patch:
        database = app.state.database
        if sqlite:
            with database.engine.connect() as conn:
                assert conn.exec_driver_sql("PRAGMA journal_mode=WAL").scalar() == "wal"
        child = client.post(
            "/api/v1/children",
            headers=family_headers,
            json={
                "name": "合成",
                "grade": "小学二年级",
                "daily_budget_minutes": 15,
            },
        ).json()
        with database.session_factory() as db:
            _, _, detail = _published(db, child)
            db.get(LearningSubmission, "batch").intake_actor = "local"
            db.commit()
        path = f"/api/v1/children/{child['id']}/education/batches/batch"
        headers = family_headers | {"X-Client-Capabilities": cap}
        current = family_headers | {"X-Client-Capabilities": "education-2, education-2.1"}
        snapshot = client.get(path, headers=current).json()["data"]
        before = client.get(path, headers=headers).json()["data"]
        assert (before["phase"], before["remaining"]) == ("ready", 1)
        data = (
            _confirm_body(detail).model_dump(mode="json")
            if operation == "confirm"
            else {
                "expected_" + name: snapshot[name]
                for name in (
                    "revision",
                    "proposal_revision",
                    "decision_revision",
                    "cancel_revision",
                )
            }
        )
        counts = education.batch_counts
        writes = []

        def interleaved(db, scope, input_id):
            if not writes:
                writes.append("started")
                result = client.post(
                    path + "/" + operation,
                    json=data,
                    headers=current | {"Idempotency-Key": "snapshot-writer"},
                )
                writes.append(result.status_code)
            return counts(db, scope, input_id)

        patch.setattr(education, "batch_counts", interleaved)
        read = client.get(path, headers=headers)
        assert writes == ["started", 200]
        assert read.status_code == 200
        assert read.json()["data"] == before
        after = client.get(path, headers=current)
        if operation == "confirm":
            assert after.json()["data"]["phase"] == "committed"
            assert after.json()["data"]["remaining"] == 0
        else:
            assert after.status_code == 404


@pytest.mark.parametrize("state", ["queued", "cancelled"])
def test_schema_recheck_keeps_worker_isolation(app, child, family_headers, monkeypatch, state):
    from unittest.mock import Mock

    from push_kids.media.store import WeChatCloudMediaStore
    from push_kids.persistence.models import AgentJob, MediaObject
    from push_kids.platform import database as platform
    from sqlalchemy import select

    database = app.state.database
    worker = app.state.worker
    worker.media_store = Mock(spec=WeChatCloudMediaStore)
    _mixed_queue(app, child, family_headers, state)
    if state == "queued":
        assert worker.process_one()
    else:
        worker._cleanup_expired_media()
        worker.media_store.delete.reset_mock()
    retained = []
    check = platform._check_education_schema

    def interleaved(schema, *, expanded):
        if not retained:
            retained.append(database.session_factory())
            if state == "queued":
                worker.process_one()
            else:
                worker._cleanup_expired_media()
        check(schema, expanded=expanded)

    monkeypatch.setattr(platform, "_check_education_schema", interleaved)
    database.create_schema()
    with retained[0] as db:
        if state == "queued":
            assert db.get(AgentJob, "education").state == "queued"
        else:
            worker.media_store.delete.assert_not_called()
            assert (
                db.scalar(select(MediaObject.state).where(MediaObject.storage_path == "education"))
                == "claimed"
            )
        assert db.info["education_schema_ready"] is True


def test_schema_recheck_failure_revokes_open_and_future_sessions(
    app, child, family_headers, monkeypatch
):
    from push_kids.persistence.models import Child
    from push_kids.platform import database as platform
    from sqlalchemy import select

    database = app.state.database
    _mixed_queue(app, child, family_headers, "queued")

    def reject(*args, **kwargs):
        raise RuntimeError("simulated schema failure")

    with database.session_factory() as stale, database.session_factory() as idle:
        row = stale.get(Child, child["id"])
        with monkeypatch.context() as patch:
            patch.setattr(platform, "_check_education_schema", reject)
            with pytest.raises(RuntimeError, match="simulated"):
                database.create_schema()
        row.name = "must rollback"
        with pytest.raises(RuntimeError, match="schema"):
            stale.commit()
        stale.rollback()
        with pytest.raises(RuntimeError, match="schema"):
            app.state.worker.process_one()
        with pytest.raises(RuntimeError, match="schema"):
            app.state.deletion_worker.process_one()
        with database.session_factory() as unavailable:
            with pytest.raises(RuntimeError, match="schema"):
                unavailable.scalar(select(Child.id))
            database.create_schema()
            for session in (stale, idle, unavailable):
                with pytest.raises(RuntimeError, match="schema"):
                    session.scalar(select(Child.id))
        with database.session_factory() as current:
            assert current.get(Child, child["id"]).name == child["name"]
        assert app.state.worker.process_one()
        assert not app.state.worker.process_one()


def test_schema_recheck_before_external_delete(app, child, family_headers, monkeypatch):
    from unittest.mock import Mock

    from push_kids.data_management import worker as deletion
    from push_kids.media.store import WeChatCloudMediaStore
    from push_kids.platform import database as platform

    database = app.state.database
    worker = app.state.deletion_worker
    worker.media_store = Mock(spec=WeChatCloudMediaStore)

    def inventory(*args):
        with monkeypatch.context() as patch:

            def reject(*args, **kwargs):
                raise RuntimeError("simulated schema failure")

            patch.setattr(platform, "_check_education_schema", reject)
            with pytest.raises(RuntimeError, match="simulated"):
                database.create_schema()
        database.create_schema()
        return ["never-delete"], ["never-delete-path"]

    monkeypatch.setattr(deletion.MediaCleanup, "inventory", inventory)
    with pytest.raises(RuntimeError, match="schema"):
        worker._delete_media("child", family_headers["X-Family-ID"], child["id"])
    worker.media_store.delete.assert_not_called()
    worker.media_store.delete_path.assert_not_called()


def test_schema_recheck_before_each_expired_media_delete(app, child, family_headers, monkeypatch):
    from unittest.mock import Mock

    from push_kids.media.store import WeChatCloudMediaStore
    from push_kids.persistence.models import MediaObject
    from push_kids.platform import database as platform
    from push_kids.platform.time import utcnow
    from sqlalchemy import select

    database = app.state.database
    _mixed_queue(app, child, family_headers, "cancelled")
    with database.session_factory.begin() as db:
        old = db.scalar(select(MediaObject).where(MediaObject.storage_path == "legacy"))
        db.add(
            MediaObject(
                family_id=old.family_id,
                submission_id=old.submission_id,
                storage_path="second",
                uploader_subject_hmac="a" * 64,
                idempotency_key="second",
                state="claimed",
                expires_at=utcnow(),
            )
        )
    worker = app.state.worker
    worker.media_store = Mock(spec=WeChatCloudMediaStore)

    def fail_after_first(ref):
        assert ref in {"legacy", "second"}

        def reject(*args, **kwargs):
            raise RuntimeError("simulated schema failure")

        with monkeypatch.context() as patch:
            patch.setattr(platform, "_check_education_schema", reject)
            with pytest.raises(RuntimeError, match="simulated"):
                database.create_schema()

    worker.media_store.delete.side_effect = fail_after_first
    with pytest.raises(RuntimeError, match="schema"):
        worker._cleanup_expired_media()
    assert worker.media_store.delete.call_count == 1
    assert worker.media_store.delete.call_args.args[0] in {"legacy", "second"}
