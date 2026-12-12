"""Real MySQL 5.7 reset gate; every case uses a newly migrated disposable DB."""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Event, get_ident

import pytest
from push_kids.agent_processing.worker import _lock_active_scope
from push_kids.data_management import catalog_reset
from push_kids.data_management.catalog_reset import CatalogReset
from push_kids.knowledge.historical_models import HistoricalReviewBatch
from push_kids.knowledge.review_materials import enqueue_historical
from push_kids.persistence import early_review_slots_v1, review_queue_v2
from push_kids.persistence.models import (
    AgentJob,
    Child,
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    LearningSubmission,
    ReviewFeedback,
    ReviewHistoryLink,
    ReviewItem,
    ReviewQueueEntry,
)
from push_kids.planning.catalog_history import create_catalog_review
from push_kids.platform.time import local_date, utcnow
from sqlalchemy import event, func, inspect, select, text
from sqlalchemy.exc import IntegrityError

from tests.integration import test_supersession_mysql as mysql_fixtures
from tests.integration.test_catalog_media_cleanup import seed_media
from tests.integration.test_catalog_reset import Storage, reset_input

app = mysql_fixtures.app
client = mysql_fixtures.client
family_headers = mysql_fixtures.family_headers

pytestmark = pytest.mark.skipif(
    not os.getenv("PUSH_KIDS_TEST_MYSQL_URL"), reason="isolated MySQL5.7 not configured"
)


def populated_input(application, headers, child):
    family, cid, targets, blueprint = reset_input(application, headers, child)
    with application.state.database.session_factory.begin() as db:
        submission = db.scalar(select(LearningSubmission))
        submission.state = "failed"
        job = AgentJob(family_id=family, submission_id=submission.id, state="failed")
        db.add(job)
        record = LearningRecord(
            family_id=family,
            child_id=cid,
            subject_id=targets[0]["subject_id"],
            submission_id=submission.id,
            occurred_at=utcnow(),
            summary="synthetic old registration",
            source="manual",
        )
        db.add(record)
        db.flush()
        knowledge, reviews = [], []
        for index in range(2):
            item = KnowledgeItem(
                family_id=family,
                child_id=cid,
                subject_id=targets[0]["subject_id"],
                name=f"synthetic old {index}",
                normalized_name=f"syntheticold{index}",
            )
            db.add(item)
            db.flush()
            db.add(
                KnowledgeOccurrence(
                    family_id=family,
                    knowledge_item_id=item.id,
                    learning_record_id=record.id,
                    occurred_at=utcnow(),
                )
            )
            review = create_catalog_review(
                db, item, local_date(), source_submission_id=submission.id
            )
            review.step, review.review_count = 2, 7
            review.last_reviewed_on = local_date() - timedelta(days=8)
            review.due_date = local_date() + timedelta(days=2)
            review.queue_eligible_on = review.due_date
            enqueue_historical(db, item, ["synthetic approved rule"], "old-test")
            db.flush()
            db.add(ReviewFeedback(family_id=family, review_item_id=review.id, action="remembered"))
            knowledge.append(item.id)
            reviews.append(review.id)
        db.add(
            ReviewHistoryLink(
                family_id=family,
                child_id=cid,
                target_knowledge_id=knowledge[1],
                source_review_id=reviews[0],
                related_scope="synthetic related scope",
            )
        )
        db.add(
            HistoricalReviewBatch(
                id="b" * 64,
                family_id=family,
                child_id=cid,
                state="applied",
                rollback_json='{"synthetic":"old state"}',
            )
        )
        media_submission, _ = seed_media(db, family, cid)
        old = {
            "submission": submission.id,
            "media_submission": media_submission.id,
            "knowledge": knowledge,
            "reviews": reviews,
            "record": record.id,
            "job": job.id,
        }
    return family, cid, targets, blueprint, old


def test_mysql_reset_schema_has_real_foreign_keys_and_projection_triggers(app):
    database = app.state.database
    with database.engine.connect() as db:
        assert str(db.scalar(text("SELECT VERSION()"))).startswith("5.7.")
        assert (
            db.scalar(text("SELECT version_num FROM alembic_version"))
            == database.expected_cloud_revision
        )
        assert db.scalar(text("SELECT @@foreign_key_checks")) == 1
        triggers = set(
            db.scalars(
                text(
                    "SELECT TRIGGER_NAME FROM information_schema.TRIGGERS "
                    "WHERE TRIGGER_SCHEMA=DATABASE()"
                )
            )
        )
        expected = {name for name, _ in review_queue_v2.trigger_statements("mysql")}
        expected |= {name for name, _ in early_review_slots_v1.trigger_statements("mysql")}
        assert expected <= triggers
        assert {
            fk["referred_table"] for fk in inspect(db).get_foreign_keys("review_history_links")
        } == {
            "knowledge_items",
            "review_items",
        }
    with database.session_factory() as db:
        db.add(
            ReviewHistoryLink(
                target_knowledge_id="missing",
                source_review_id="missing",
                family_id="synthetic",
                child_id="missing",
                related_scope="synthetic",
            )
        )
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()


def test_mysql_full_apply_clears_fk_graph_and_keeps_projection_consistent(
    app, child, family_headers
):
    family, cid, targets, blueprint, old = populated_input(app, family_headers, child)
    reset = CatalogReset(app.state.database.session_factory)
    manifest = reset.prepare(family, cid, targets, blueprint)
    reset.freeze(manifest)
    storage = Storage()
    assert reset.apply(manifest, storage)["state"] == "verified"
    with app.state.database.session_factory() as db:
        for model, expected in (
            (KnowledgeItem, 126),
            (ReviewItem, 126),
            (LearningRecord, 3),
            (LearningSubmission, 3),
            (KnowledgeOccurrence, 126),
            (ReviewQueueEntry, 126),
            (ReviewFeedback, 0),
            (AgentJob, 0),
            (ReviewHistoryLink, 0),
            (HistoricalReviewBatch, 1),
        ):
            assert db.scalar(select(func.count()).select_from(model)) == expected
        assert db.get(LearningSubmission, old["submission"]) is None
        assert db.get(LearningSubmission, old["media_submission"]) is None
        assert db.get(HistoricalReviewBatch, "b" * 64) is None
        receipt = db.get(HistoricalReviewBatch, manifest["digest"])
        assert receipt.state == "verified"
        payload = json.loads(receipt.rollback_json)
        assert payload["kind"] == "catalog-reset-receipt-v1"
        assert len(payload["new_ids"]) == 126
        assert all(
            value not in receipt.rollback_json for value in old["knowledge"] + old["reviews"]
        )
        assert not db.get(Child, cid).deleting
        assert (
            db.scalar(
                select(func.count())
                .select_from(ReviewQueueEntry)
                .where(ReviewQueueEntry.available.is_(True))
            )
            == 126
        )
    assert reset.apply(manifest, storage)["state"] == "already_applied"
    assert storage.calls == 1


def test_mysql_import_failure_rolls_back_deleted_graph_and_keeps_frozen(
    app, child, family_headers, monkeypatch
):
    family, cid, targets, blueprint, old = populated_input(app, family_headers, child)
    reset = CatalogReset(app.state.database.session_factory)
    manifest = reset.prepare(family, cid, targets, blueprint)
    reset.freeze(manifest)
    original = catalog_reset.import_confirmed_catalog

    def fail_after_import(*args, **kwargs):
        original(*args, **kwargs)
        raise RuntimeError("synthetic_import_failure")

    monkeypatch.setattr(catalog_reset, "import_confirmed_catalog", fail_after_import)
    with pytest.raises(RuntimeError, match="synthetic_import_failure"):
        reset.apply(manifest, Storage())
    with app.state.database.session_factory() as db:
        assert db.get(Child, cid).deleting
        assert db.get(LearningSubmission, old["submission"]) is not None
        assert db.get(AgentJob, old["job"]) is not None
        assert db.scalar(select(func.count()).select_from(KnowledgeItem)) == 2
        assert db.scalar(select(func.count()).select_from(ReviewFeedback)) == 2
        assert db.scalar(select(func.count()).select_from(ReviewHistoryLink)) == 1
        assert db.scalar(select(func.count()).select_from(HistoricalReviewBatch)) == 1
        assert db.scalar(select(func.count()).select_from(ReviewQueueEntry)) == 2
    monkeypatch.setattr(catalog_reset, "import_confirmed_catalog", original)
    assert reset.apply(manifest, Storage())["state"] == "verified"


def test_mysql_postcommit_verification_failure_preserves_frozen_receipt_and_retries(
    app, child, family_headers
):
    family, cid, targets, blueprint, old = populated_input(app, family_headers, child)
    reset = CatalogReset(app.state.database.session_factory)
    manifest = reset.prepare(family, cid, targets, blueprint)
    reset.freeze(manifest)

    class VerificationFailure(Storage):
        def verify_absent(self, inventory):
            raise RuntimeError("synthetic_postcommit_verification_failure")

    failing = VerificationFailure()
    with pytest.raises(RuntimeError, match="synthetic_postcommit_verification_failure"):
        reset.apply(manifest, failing)
    assert failing.calls == 1
    with app.state.database.session_factory() as db:
        assert db.get(Child, cid).deleting
        assert db.get(LearningSubmission, old["submission"]) is None
        assert db.scalar(select(func.count()).select_from(KnowledgeItem)) == 126
        assert db.get(HistoricalReviewBatch, manifest["digest"]).state == "pending_verify"
    retrying = Storage()
    assert reset.apply(manifest, retrying)["state"] == "verified"
    assert retrying.calls == 0
    with app.state.database.session_factory() as db:
        assert not db.get(Child, cid).deleting
        assert db.get(HistoricalReviewBatch, manifest["digest"]).state == "verified"


def test_mysql_locked_reset_blocks_old_api_and_worker_then_prevents_resurrection(
    app, client, child, family_headers
):
    family, cid, targets, blueprint, old = populated_input(app, family_headers, child)
    reset = CatalogReset(app.state.database.session_factory)
    manifest = reset.prepare(family, cid, targets, blueprint)
    reset.freeze(manifest)
    held, release = Event(), Event()
    started = {"api": Event(), "worker": Event()}
    returned = {"api": Event(), "worker": Event()}
    worker_thread = []

    def lock_query(statement):
        if "FOR UPDATE" not in statement:
            return None
        if "FROM families" in statement:
            return "worker" if get_ident() in worker_thread else "api"
        return None

    def before_query(_conn, _cursor, statement, _params, _context, _many):
        key = lock_query(statement)
        if held.is_set() and not release.is_set() and key:
            started[key].set()

    def after_query(_conn, _cursor, statement, _params, _context, _many):
        key = lock_query(statement)
        if held.is_set() and not release.is_set() and key and started[key].is_set():
            returned[key].set()

    class PausedStorage(Storage):
        def delete_and_verify(self, inventory):
            held.set()
            assert release.wait(timeout=15), "test did not release storage barrier"
            return super().delete_and_verify(inventory)

    def late_worker_writeback():
        # Replay the real worker's post-provider guard and locked lease reload.
        # A terminal old job models an expired worker; maintenance deliberately
        # refuses live/queued jobs before reaching the storage barrier.
        worker_thread.append(get_ident())
        with app.state.database.session_factory() as db:
            scope_active = _lock_active_scope(db, family, cid)
            job = db.scalar(select(AgentJob).where(AgentJob.id == old["job"]).with_for_update())
            if not scope_active or job is None or job.state != "running":
                return False
            raise AssertionError("late old worker must not regain a writeback lease")

    engine = app.state.database.engine
    event.listen(engine, "before_cursor_execute", before_query)
    event.listen(engine, "after_cursor_execute", after_query)
    with ThreadPoolExecutor(max_workers=3) as pool:
        applying = pool.submit(reset.apply, manifest, PausedStorage())
        assert held.wait(timeout=10)
        retrying = pool.submit(
            client.post,
            f"/api/v1/submissions/{old['submission']}/retry",
            headers=family_headers,
        )
        working = pool.submit(late_worker_writeback)
        try:
            assert started["api"].wait(timeout=5), "retry must issue its real Family lock"
            assert started["worker"].wait(timeout=5), "late worker must issue its real Family lock"
            assert not any(flag.is_set() for flag in returned.values())
            assert not retrying.done() and not working.done()
        finally:
            release.set()
            event.remove(engine, "before_cursor_execute", before_query)
            event.remove(engine, "after_cursor_execute", after_query)
        assert applying.result(timeout=20)["state"] == "verified"
        assert retrying.result(timeout=10).status_code in {404, 409}
        assert working.result(timeout=10) is False
    assert (
        client.post(
            f"/api/v1/submissions/{old['submission']}/retry", headers=family_headers
        ).status_code
        == 404
    )
    with app.state.database.session_factory() as db:
        assert db.get(AgentJob, old["job"]) is None
        assert db.get(LearningSubmission, old["submission"]) is None
        assert db.scalar(select(func.count()).select_from(LearningSubmission)) == 3
        assert db.scalar(select(func.count()).select_from(KnowledgeItem)) == 126


def test_mysql_expired_frozen_reconfirmation_preserves_old_graph_until_apply(
    app, child, family_headers, monkeypatch
):
    family, cid, targets, blueprint, old = populated_input(app, family_headers, child)
    reset = CatalogReset(app.state.database.session_factory)
    manifest = reset.prepare(family, cid, targets, blueprint)
    reset.freeze(manifest)
    later = utcnow() + timedelta(days=1)
    monkeypatch.setattr(catalog_reset, "utcnow", lambda: later)
    with pytest.raises(ValueError, match="confirmation_expired"):
        reset.apply(manifest, Storage())
    refreshed = reset.reconfirm(manifest)
    assert refreshed["digest"] != manifest["digest"]
    assert refreshed["supersedes_digest"] == manifest["digest"]
    assert refreshed["confirmed_at"] == later.isoformat()
    assert refreshed["start_on"] == (local_date(later) + timedelta(days=1)).isoformat()
    for key in ("targets", "blueprint", "submissions", "knowledge", "media", "baseline"):
        assert refreshed[key] == manifest[key]
    with app.state.database.session_factory() as db:
        assert db.get(Child, cid).deleting
        assert db.get(LearningSubmission, old["submission"]) is not None
        assert db.scalar(select(func.count()).select_from(KnowledgeItem)) == 2
        assert db.scalar(select(func.count()).select_from(ReviewFeedback)) == 2
        assert db.scalar(select(func.count()).select_from(ReviewHistoryLink)) == 1
        assert db.scalar(select(func.count()).select_from(HistoricalReviewBatch)) == 1
        assert db.get(HistoricalReviewBatch, refreshed["digest"]) is None
    assert reset.apply(refreshed, Storage())["state"] == "verified"
    with pytest.raises(ValueError, match="committed_retry_original"):
        reset.reconfirm(refreshed)
    with app.state.database.session_factory() as db:
        assert not db.get(Child, cid).deleting
        assert db.get(LearningSubmission, old["submission"]) is None
        assert db.scalar(select(func.count()).select_from(KnowledgeItem)) == 126


def test_mysql_real_background_workers_preserve_frozen_old_and_new_catalog(
    app, child, family_headers
):
    from push_kids.agent_processing.coverage_worker import CoverageWorker
    from push_kids.agent_processing.review_material_worker import ReviewMaterialWorker
    from push_kids.knowledge.catalog_materials import HOLD_UNTIL
    from push_kids.knowledge.review_models import ReviewMaterial
    from push_kids.persistence.models import KnowledgeCoverageJob, KnowledgeCoverageScan

    family, cid, targets, blueprint, old = populated_input(app, family_headers, child)
    with app.state.database.session_factory.begin() as db:
        db.add(
            KnowledgeCoverageJob(
                family_id=family,
                child_id=cid,
                knowledge_item_id=old["knowledge"][0],
                state="queued",
            )
        )
    with app.state.database.session_factory() as db:
        baseline = catalog_reset.audit(db, family, cid, [])
    reset = CatalogReset(app.state.database.session_factory)
    manifest = reset.prepare(family, cid, targets, blueprint)
    assert manifest["baseline"] == baseline
    with app.state.database.session_factory() as db:
        assert catalog_reset.audit(db, family, cid, []) == baseline
        assert not db.get(Child, cid).deleting
        jobs = list(db.scalars(select(KnowledgeCoverageJob)))
        assert len(jobs) == 1 and jobs[0].state == "queued"
        assert jobs[0].knowledge_item_id == old["knowledge"][0]
    reset.freeze(manifest)
    with app.state.database.session_factory() as db:
        assert db.get(Child, cid).deleting
        jobs = list(db.scalars(select(KnowledgeCoverageJob)))
        assert {job.knowledge_item_id for job in jobs} == set(old["knowledge"])
        assert {job.state for job in jobs} == {"cancelled"}
        assert {job.error_code for job in jobs} == {"catalog_reset_frozen"}
        assert catalog_reset.audit(db, family, cid, []) == manifest["frozen_baseline"]

    class NoInference:
        coverage_enabled = True

        def generate_stage(self, *args, **kwargs):
            pytest.fail("fixed parent catalog must never invoke coverage inference")

    coverage_worker = CoverageWorker(app.state.database, NoInference())
    assert coverage_worker.process_one() is False
    with app.state.database.session_factory() as db:
        assert catalog_reset.audit(db, family, cid, []) == manifest["frozen_baseline"]
    material_worker = object.__new__(ReviewMaterialWorker)
    material_worker.db = app.state.database

    class ConcurrentWorkers(Storage):
        def verify_absent(self, inventory):
            assert material_worker._claim() == (False, None)
            for _ in range(8):
                assert coverage_worker.process_one() is False
            with app.state.database.session_factory() as db:
                assert db.get(Child, cid).deleting
                assert (
                    db.scalar(
                        select(func.count())
                        .select_from(ReviewMaterial)
                        .where(
                            ReviewMaterial.available_at == HOLD_UNTIL,
                            ReviewMaterial.status == "queued",
                        )
                    )
                    == 126
                )
                jobs = list(db.scalars(select(KnowledgeCoverageJob)))
                assert len(jobs) == 126
                assert {job.state for job in jobs} == {"cancelled"}
                assert {job.error_code for job in jobs} == {"parent_catalog_fixed"}
            return super().verify_absent(inventory)

    assert reset.apply(manifest, ConcurrentWorkers())["state"] == "verified"
    with app.state.database.session_factory() as db:
        assert not db.get(Child, cid).deleting
        assert db.get(KnowledgeCoverageScan, "inventory").after_id
        assert (
            db.scalar(
                select(func.count())
                .select_from(ReviewMaterial)
                .where(ReviewMaterial.available_at <= utcnow(), ReviewMaterial.status == "queued")
            )
            == 126
        )
    claimed, work = material_worker._claim()
    assert claimed and work is not None
