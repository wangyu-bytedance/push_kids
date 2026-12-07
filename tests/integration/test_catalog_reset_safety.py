from datetime import timedelta

import pytest
from push_kids.data_management.catalog_audit import audit, digest
from push_kids.data_management.catalog_reset import CatalogReset
from push_kids.knowledge.catalog_receipt import get_receipt
from push_kids.media.catalog_cleanup import catalog_media_inventory
from push_kids.persistence.models import (
    Child,
    KnowledgeItem,
    LearningSubmission,
    ReviewItem,
    Subject,
)
from push_kids.platform.time import utcnow
from sqlalchemy import func, select

from tests.integration.test_catalog_media_cleanup import seed_media
from tests.integration.test_catalog_reset import Storage, reset_input


def test_postcommit_failure_stays_frozen_and_retry_never_rebuilds(app, child, family_headers):
    family, cid, targets, blueprint = reset_input(app, family_headers, child)
    reset = CatalogReset(app.state.database.session_factory)
    manifest = reset.prepare(family, cid, targets, blueprint)
    reset.freeze(manifest)

    class LateUpload(Storage):
        def verify_absent(self, inventory):
            raise RuntimeError("late_upload")

    with pytest.raises(RuntimeError, match="late_upload"):
        reset.apply(manifest, LateUpload())
    with app.state.database.session_factory() as db:
        assert db.get(Child, cid).deleting
        marker = get_receipt(db, family, cid, manifest["digest"])
        assert marker["state"] == "pending_verify"
        ids = set(db.scalars(select(KnowledgeItem.id)))
        assert len(ids) == 126
        assert db.scalar(select(func.count(LearningSubmission.id))) == 3
    retry_storage = Storage()
    assert reset.apply(manifest, retry_storage)["state"] == "verified"
    assert retry_storage.calls == 0
    with app.state.database.session_factory() as db:
        assert set(db.scalars(select(KnowledgeItem.id))) == ids
        assert not db.get(Child, cid).deleting


def test_verified_repeat_preserves_parent_progress(app, child, family_headers):
    family, cid, targets, blueprint = reset_input(app, family_headers, child)
    reset = CatalogReset(app.state.database.session_factory)
    manifest = reset.prepare(family, cid, targets, blueprint)
    reset.freeze(manifest)
    reset.apply(manifest, Storage())
    with app.state.database.session_factory.begin() as db:
        item = db.scalar(select(ReviewItem))
        item.review_count = 2
        item.step = 1
        review_id = item.id
    assert reset.apply(manifest, Storage())["state"] == "already_applied"
    with app.state.database.session_factory() as db:
        assert db.get(ReviewItem, review_id).review_count == 2
        assert db.get(ReviewItem, review_id).step == 1


def test_expired_confirmation_rejected_before_freeze(app, child, family_headers):
    family, cid, targets, blueprint = reset_input(app, family_headers, child)
    reset = CatalogReset(app.state.database.session_factory)
    manifest = reset.prepare(family, cid, targets, blueprint)
    from datetime import datetime

    manifest["confirmed_at"] = (
        datetime.fromisoformat(manifest["confirmed_at"]) - timedelta(days=1)
    ).isoformat()
    manifest["digest"] = digest({key: value for key, value in manifest.items() if key != "digest"})
    with pytest.raises(ValueError, match="confirmation_expired"):
        reset.freeze(manifest)
    with app.state.database.session_factory() as db:
        assert not db.get(Child, cid).deleting


def _other_knowledge(db, family):
    other = Child(family_id=family, name="其他孩子")
    db.add(other)
    db.flush()
    subject = Subject(family_id=family, child_id=other.id, name="语文", kind="learning")
    db.add(subject)
    db.flush()
    item = KnowledgeItem(
        family_id=family,
        child_id=other.id,
        subject_id=subject.id,
        name="应保持",
        normalized_name="应保持",
    )
    db.add(item)
    db.flush()
    return item


def test_null_foreign_keys_do_not_escape_protected_audit(app, child, family_headers):
    family, cid, _, _ = reset_input(app, family_headers, child)
    with app.state.database.session_factory.begin() as db:
        item = _other_knowledge(db, family)
        before = audit(db, family, cid, [])
        item.name = "受保护的变化"
        db.flush()
        after = audit(db, family, cid, [])
        assert before["protected"]["knowledge_items"] != after["protected"]["knowledge_items"]


def test_cross_child_fk_closure_is_not_delete_authorization(app, child, family_headers):
    family, cid, targets, _ = reset_input(app, family_headers, child)
    with app.state.database.session_factory.begin() as db:
        target = KnowledgeItem(
            family_id=family,
            child_id=cid,
            subject_id=targets[0]["subject_id"],
            name="旧目标",
            normalized_name="旧目标",
        )
        db.add(target)
        db.flush()
        other = _other_knowledge(db, family)
        other.superseded_by_knowledge_id = target.id
        db.flush()
        with pytest.raises(ValueError, match="cross_scope_dependency"):
            audit(db, family, cid, [])


@pytest.mark.parametrize(
    "kind", ["old_confirmed", "old_failed", "old_cancelled", "live", "recent", "pending"]
)
def test_abandoned_upload_requires_long_terminal_proof(app, child, family_headers, kind):
    family, cid = family_headers["X-Family-ID"], child["id"]
    with app.state.database.session_factory.begin() as db:
        sub, media = seed_media(db, family, cid, state="ticketed", ref=False)
        old = utcnow() - timedelta(days=49)
        sub.state = {
            "old_failed": "failed",
            "old_cancelled": "cancelled",
            "pending": "pending_confirmation",
        }.get(kind, "confirmed")
        sub.updated_at = old
        media.created_at = old
        media.updated_at = utcnow() if kind == "recent" else old
        media.expires_at = utcnow() + timedelta(hours=1) if kind == "live" else old
        db.flush()
        if kind.startswith("old_"):
            inventory = catalog_media_inventory(db, family, cid, [sub.id], allow_abandoned=True)
            assert inventory["objects"][0]["states"] == ["ticketed"]
            assert inventory["objects"][0]["abandoned_upload"] is True
            assert media.state == "ticketed"
        else:
            with pytest.raises(ValueError, match="in_flight"):
                catalog_media_inventory(db, family, cid, [sub.id], allow_abandoned=True)


def test_expired_frozen_attempt_can_reconfirm_without_unlock_or_content_change(
    app,
    child,
    family_headers,
    monkeypatch,
):
    from push_kids.data_management import catalog_reset

    family, cid, targets, blueprint = reset_input(app, family_headers, child)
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
    for key in ("targets", "blueprint", "submissions", "knowledge", "media", "baseline"):
        assert refreshed[key] == manifest[key]
    with app.state.database.session_factory() as db:
        assert db.get(Child, cid).deleting
        assert db.scalar(select(func.count(KnowledgeItem.id))) == 0
    assert reset.apply(refreshed, Storage())["state"] == "verified"


def test_committed_batch_cannot_reconfirm_and_purge_new_records(app, child, family_headers):
    family, cid, targets, blueprint = reset_input(app, family_headers, child)
    reset = CatalogReset(app.state.database.session_factory)
    manifest = reset.prepare(family, cid, targets, blueprint)
    reset.freeze(manifest)
    reset.apply(manifest, Storage())
    with pytest.raises(ValueError, match="committed_retry_original"):
        reset.reconfirm(manifest)
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(KnowledgeItem.id))) == 126


def test_real_background_claims_cannot_cancel_frozen_new_work(app, child, family_headers):
    from push_kids.agent_processing.coverage_worker import CoverageWorker
    from push_kids.agent_processing.review_material_worker import ReviewMaterialWorker
    from push_kids.knowledge.catalog_materials import HOLD_UNTIL
    from push_kids.knowledge.review_models import ReviewMaterial
    from push_kids.persistence.models import KnowledgeCoverageJob, KnowledgeCoverageScan

    family, cid, targets, blueprint = reset_input(app, family_headers, child)
    reset = CatalogReset(app.state.database.session_factory)
    manifest = reset.prepare(family, cid, targets, blueprint)
    reset.freeze(manifest)
    material_worker = object.__new__(ReviewMaterialWorker)
    material_worker.db = app.state.database

    class NoInference:
        coverage_enabled = True

        def generate_stage(self, *args, **kwargs):
            pytest.fail("fixed parent catalog must never invoke coverage inference")

    coverage_worker = CoverageWorker(app.state.database, NoInference())

    class ConcurrentWorkers(Storage):
        def verify_absent(self, inventory):
            assert material_worker._claim() == (False, None)
            for _ in range(8):
                assert coverage_worker.process_one() is False
            with app.state.database.session_factory() as db:
                assert db.get(Child, cid).deleting
                assert (
                    db.scalar(
                        select(func.count(ReviewMaterial.id)).where(
                            ReviewMaterial.available_at == HOLD_UNTIL,
                            ReviewMaterial.status == "queued",
                        )
                    )
                    == 126
                )
            return super().verify_absent(inventory)

    assert reset.apply(manifest, ConcurrentWorkers())["state"] == "verified"
    with app.state.database.session_factory() as db:
        jobs = list(db.scalars(select(KnowledgeCoverageJob)))
        assert len(jobs) == 126
        assert {job.state for job in jobs} == {"cancelled"}
        assert {job.error_code for job in jobs} == {"parent_catalog_fixed"}
        assert db.get(KnowledgeCoverageScan, "inventory").after_id
        assert (
            db.scalar(
                select(func.count(ReviewMaterial.id)).where(
                    ReviewMaterial.available_at <= utcnow(), ReviewMaterial.status == "queued"
                )
            )
            == 126
        )
    claimed, work = material_worker._claim()
    assert claimed and work is not None
