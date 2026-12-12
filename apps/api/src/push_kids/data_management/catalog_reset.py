"""Closed, transaction-owning use case for approved SPEC-CLEAN-REBUILD-02.

This is a maintenance entry point, never a public API or a child deletion job.
External deletion cannot roll back: failures leave the separately frozen child
frozen. The caller persists the prepared manifest and phase receipts privately.
"""

from datetime import date, datetime, timedelta
from typing import Protocol

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from push_kids.agent_processing.catalog_coverage import suspend_catalog_coverage
from push_kids.data_management.catalog_audit import audit, digest
from push_kids.footprints.catalog_references import has_catalog_storage_reference
from push_kids.knowledge.catalog_cleanup import (
    preflight_catalog_cleanup as knowledge_preflight,
)
from push_kids.knowledge.catalog_cleanup import (
    purge_catalog_cleanup as knowledge_purge,
)
from push_kids.knowledge.catalog_materials import activate_catalog_materials
from push_kids.knowledge.catalog_receipt import get_receipt, mark_verified, record_commit
from push_kids.knowledge.review_models import ReviewMaterial
from push_kids.learning.catalog_import import import_confirmed_catalog
from push_kids.learning.service import LearningService
from push_kids.learning_suggestions.models import SuggestionJob
from push_kids.learning_suggestions.service import purge_data as purge_suggestions
from push_kids.media.catalog_cleanup import catalog_media_inventory, purge_catalog_media_rows
from push_kids.notifications.catalog_cleanup import (
    preflight_catalog_cleanup as notification_preflight,
)
from push_kids.notifications.catalog_cleanup import (
    purge_catalog_cleanup as notification_purge,
)
from push_kids.persistence.models import (
    AgentJob,
    Child,
    DeletionRequest,
    Family,
    KnowledgeCoverageJob,
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    LearningSubmission,
    MediaObject,
    ReviewFeedback,
    ReviewItem,
    SubmissionMedia,
)
from push_kids.planning.catalog_release import first_review_dates
from push_kids.planning.catalog_reset import (
    preflight_catalog_learning,
    purge_catalog_learning,
    seed_catalog_reviews,
)
from push_kids.platform.time import local_date, utcnow
from push_kids.review_worksheets.models import ReviewWorksheet
from push_kids.review_worksheets.service import purge_data as purge_worksheets

REVISION = "SPEC-20261207-CLEAN-REBUILD-02"
SUBMISSION_CAP = 500


class CatalogStorage(Protocol):
    def delete_and_verify(self, inventory: dict) -> dict: ...
    def verify_absent(self, inventory: dict) -> dict: ...


def _bounded_ids(db, model, family, child):
    if model is LearningSubmission and db.scalar(
        select(model.id)
        .where(model.family_id == family, model.child_id == child, model.intake_kind != "learning")
        .limit(1)
    ):
        raise ValueError("catalog_protected_mistake_input")
    rows = list(
        db.scalars(
            select(model.id)
            .where(model.family_id == family, model.child_id == child)
            .order_by(model.id)
            .limit(1001)
        )
    )
    if len(rows) > (SUBMISSION_CAP if model is LearningSubmission else 1000):
        raise ValueError("catalog_scope_cap")
    return rows


def _lock(db: Session, family: str, child: str, submissions: list[str]) -> Child:
    owner = db.scalar(select(Family).where(Family.id == family).with_for_update())
    profile = db.scalar(
        select(Child)
        .where(Child.family_id == family, Child.id == child)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if owner is None or owner.status != "active" or profile is None or not profile.active:
        raise ValueError("catalog_scope_inactive")
    if profile.daily_budget_minutes != 30:
        raise ValueError("catalog_budget_changed")
    for model, condition in (
        (AgentJob, AgentJob.submission_id.in_(submissions)),
        (LearningSubmission, LearningSubmission.id.in_(submissions)),
        (MediaObject, MediaObject.submission_id.in_(submissions)),
        (SubmissionMedia, SubmissionMedia.submission_id.in_(submissions)),
    ):
        cap = 5000 if model in (MediaObject, SubmissionMedia) else 500
        locked = list(
            db.scalars(
                select(model).where(condition).order_by(model.id).limit(cap + 1).with_for_update()
            )
        )
        if len(locked) > cap:
            raise ValueError("catalog_lock_scope_cap")
    return profile


def _quiescent(db: Session, family: str, child: str, submissions: list[str]) -> None:
    now = utcnow()
    if db.scalar(
        select(DeletionRequest.id)
        .where(DeletionRequest.family_id == family, DeletionRequest.state != "succeeded")
        .limit(1)
    ):
        raise ValueError("catalog_deletion_in_progress")
    for model, conditions, state_name in (
        (AgentJob, [AgentJob.submission_id.in_(submissions)], "state"),
        (
            ReviewMaterial,
            [ReviewMaterial.family_id == family, ReviewMaterial.child_id == child],
            "status",
        ),
        (
            ReviewWorksheet,
            [ReviewWorksheet.family_id == family, ReviewWorksheet.child_id == child],
            "state",
        ),
        (
            SuggestionJob,
            [SuggestionJob.family_id == family, SuggestionJob.child_id == child],
            "state",
        ),
    ):
        if db.scalar(
            select(model.id)
            .where(
                *conditions,
                or_(
                    getattr(model, state_name).in_(["processing", "running", "sending"]),
                    model.lease_until > now,
                ),
            )
            .limit(1)
        ):
            raise ValueError("catalog_worker_in_flight")
    if db.scalar(
        select(KnowledgeCoverageJob.id)
        .where(
            KnowledgeCoverageJob.family_id == family,
            KnowledgeCoverageJob.child_id == child,
            KnowledgeCoverageJob.state.in_(["processing", "running"]),
        )
        .limit(1)
    ):
        raise ValueError("catalog_coverage_in_flight")
    if db.scalar(
        select(AgentJob.id)
        .where(AgentJob.submission_id.in_(submissions), AgentJob.state == "queued")
        .limit(1)
    ):
        raise ValueError("catalog_analysis_queued")


def _seal(manifest: dict) -> None:
    if manifest.get("revision") != REVISION or manifest.get("digest") != digest(
        {key: value for key, value in manifest.items() if key != "digest"}
    ):
        raise ValueError("catalog_manifest_digest")
    first_review_dates(manifest["blueprint"], date.fromisoformat(manifest["start_on"]))


class CatalogReset:
    def __init__(self, session_factory):
        self.sessions = session_factory

    def prepare(
        self,
        family: str,
        child: str,
        targets: list[dict],
        blueprint: list[dict],
        start_on: date | None = None,
    ) -> dict:
        confirmed_at = utcnow()
        start_on = start_on or local_date(confirmed_at) + timedelta(days=1)
        dates = first_review_dates(blueprint, start_on)
        if set(dates) != {item["code"] for item in targets}:
            raise ValueError("catalog_blueprint_identity")
        with self.sessions() as db:
            submissions = _bounded_ids(db, LearningSubmission, family, child)
            profile = _lock(db, family, child, submissions)
            if profile.deleting:
                raise ValueError("catalog_already_frozen")
            _quiescent(db, family, child, submissions)
            preflight_catalog_learning(db, family, child)
            knowledge_preflight(db, family, child)
            notification_ids = notification_preflight(db, family, child)
            media = catalog_media_inventory(db, family, child, submissions, allow_abandoned=True)
            self._protect_album(db, media)
            baseline = audit(db, family, child, notification_ids)
            manifest = {
                "revision": REVISION,
                "family": family,
                "child": child,
                "targets": targets,
                "blueprint": blueprint,
                "start_on": start_on.isoformat(),
                "confirmed_at": confirmed_at.isoformat(),
                "submissions": submissions,
                "knowledge": _bounded_ids(db, KnowledgeItem, family, child),
                "reviews": _bounded_ids(db, ReviewItem, family, child),
                "records": _bounded_ids(db, LearningRecord, family, child),
                "notification_ids": notification_ids,
                "media": media,
                "baseline": baseline,
            }
            # Exercise all SQL/FK/identity guards before any irreversible storage
            # operation. The savepoint and outer read transaction both roll back.
            savepoint = db.begin_nested()
            try:
                profile.deleting = True
                db.flush()
                suspend_catalog_coverage(
                    db,
                    family,
                    child,
                    set(manifest["knowledge"]),
                    reason="catalog_reset_frozen",
                    suspended_at=confirmed_at,
                )
                manifest["frozen_baseline"] = audit(db, family, child, notification_ids)
                manifest["digest"] = digest(manifest)
                self._rebuild(db, manifest)
            finally:
                savepoint.rollback()
            return manifest

    def _baseline(self, db, manifest):
        f, c = manifest["family"], manifest["child"]
        if _bounded_ids(db, LearningSubmission, f, c) != manifest["submissions"]:
            raise ValueError("catalog_baseline_drift")
        _quiescent(db, f, c, manifest["submissions"])
        preflight_catalog_learning(db, f, c)
        knowledge_preflight(db, f, c)
        if notification_preflight(db, f, c) != manifest["notification_ids"]:
            raise ValueError("catalog_notification_drift")
        current = audit(db, f, c, manifest["notification_ids"])
        frozen = db.get(Child, c).deleting
        baseline = manifest["frozen_baseline"] if frozen else manifest["baseline"]
        expected = {"scope": dict(baseline["scope"]), "protected": baseline["protected"]}
        if frozen:
            # MySQL/SQLite triggers make this child's derived queue unavailable
            # and remove early slots on freeze. Authoritative reviews, overrides,
            # knowledge and every protected child's projection remain audited.
            for name in ("review_queue_entries", "review_early_slots"):
                current["scope"].pop(name, None)
                expected["scope"].pop(name, None)
        if current != expected:
            raise ValueError("catalog_baseline_drift")
        if (
            catalog_media_inventory(db, f, c, manifest["submissions"], allow_abandoned=True)
            != manifest["media"]
        ):
            raise ValueError("catalog_media_drift")
        self._protect_album(db, manifest["media"])

    @staticmethod
    def _protect_album(db, media):
        if has_catalog_storage_reference(
            db,
            [row["path"] for row in media["objects"]],
            [ref for row in media["objects"] for ref in row["refs"]],
        ):
            raise ValueError("catalog_media_shared_with_album")

    def freeze(self, manifest: dict) -> None:
        _seal(manifest)
        self._fresh_confirmation(manifest)
        with self.sessions.begin() as db:
            profile = _lock(db, manifest["family"], manifest["child"], manifest["submissions"])
            self._baseline(db, manifest)
            profile.deleting = True
            db.flush()
            suspend_catalog_coverage(
                db,
                manifest["family"],
                manifest["child"],
                set(manifest["knowledge"]),
                reason="catalog_reset_frozen",
                suspended_at=datetime.fromisoformat(manifest["confirmed_at"]),
            )
            self._baseline(db, manifest)

    def reconfirm(self, manifest: dict) -> dict:
        """Refresh only time/T0 after an uncommitted frozen attempt expires.

        Keep the old signed inventory and content intact. Already committed
        operations must resume verification with their original receipt instead.
        """
        _seal(manifest)
        f, c = manifest["family"], manifest["child"]
        with self.sessions() as db:
            profile = _lock(db, f, c, manifest["submissions"])
            if get_receipt(db, f, c, manifest["digest"]) is not None:
                raise ValueError("catalog_committed_retry_original_manifest")
            if not profile.deleting:
                raise ValueError("catalog_reconfirmation_requires_frozen")
            self._baseline(db, manifest)
            now = utcnow()
            refreshed = {key: value for key, value in manifest.items() if key != "digest"}
            refreshed["supersedes_digest"] = manifest["digest"]
            refreshed["confirmed_at"] = now.isoformat()
            refreshed["start_on"] = max(
                date.fromisoformat(manifest["start_on"]), local_date(now) + timedelta(days=1)
            ).isoformat()
            refreshed["digest"] = digest(refreshed)
            checkpoint = db.begin_nested()
            try:
                self._rebuild(db, refreshed)
            finally:
                checkpoint.rollback()
            return refreshed

    def _rebuild(self, db, manifest):
        f, c = manifest["family"], manifest["child"]
        purge_suggestions(db, f, c)
        purge_worksheets(db, f, c)
        notification_purge(db, f, c)
        knowledge_purge(db, f, c)
        purge_catalog_learning(db, f, c)
        purge_catalog_media_rows(db, f, c, manifest["submissions"], allow_abandoned=True)
        LearningService.purge_data(db, f, c)
        db.flush()
        db.expire_all()
        confirmed_at = datetime.fromisoformat(manifest["confirmed_at"])
        bindings = import_confirmed_catalog(
            db, f, c, manifest["targets"], confirmed_at, manifest["digest"]
        )
        dates = first_review_dates(manifest["blueprint"], date.fromisoformat(manifest["start_on"]))
        seed_catalog_reviews(
            db,
            f,
            c,
            {code: value["review_id"] for code, value in bindings.items()},
            dates,
            local_date(confirmed_at),
        )
        self._assert(db, manifest, bindings)
        if audit(db, f, c, [])["protected"] != manifest["baseline"]["protected"]:
            raise ValueError("catalog_preservation_mismatch")
        record_commit(
            db, f, c, manifest["digest"], bindings, manifest["confirmed_at"], manifest["start_on"]
        )
        return bindings

    def _assert(self, db, manifest, bindings):
        f, c = manifest["family"], manifest["child"]
        for model, count in (
            (KnowledgeItem, 126),
            (ReviewItem, 126),
            (LearningRecord, 3),
            (LearningSubmission, 3),
        ):
            if (
                db.scalar(
                    select(func.count())
                    .select_from(model)
                    .where(model.family_id == f, model.child_id == c)
                )
                != count
            ):
                raise ValueError("catalog_rebuild_count")
        for model, key in (
            (KnowledgeItem, "knowledge"),
            (ReviewItem, "reviews"),
            (LearningRecord, "records"),
            (LearningSubmission, "submissions"),
        ):
            if db.scalar(select(model.id).where(model.id.in_(manifest[key])).limit(1)):
                raise ValueError("catalog_old_identity_survived")
        reviews = list(
            db.scalars(
                select(ReviewItem)
                .where(ReviewItem.family_id == f, ReviewItem.child_id == c)
                .limit(127)
            )
        )
        if len(bindings) != 126 or any(
            row.review_count or row.step or row.last_reviewed_on for row in reviews
        ):
            raise ValueError("catalog_rebuild_progress")
        count = db.scalar(
            select(func.count())
            .select_from(KnowledgeOccurrence)
            .join(KnowledgeItem, KnowledgeItem.id == KnowledgeOccurrence.knowledge_item_id)
            .where(KnowledgeItem.family_id == f, KnowledgeItem.child_id == c)
        )
        feedback = db.scalar(
            select(func.count())
            .select_from(ReviewFeedback)
            .join(ReviewItem, ReviewItem.id == ReviewFeedback.review_item_id)
            .where(ReviewItem.family_id == f, ReviewItem.child_id == c)
        )
        if count != 126 or feedback:
            raise ValueError("catalog_rebuild_history")

    def apply(self, manifest: dict, storage: CatalogStorage) -> dict:
        _seal(manifest)
        f, c = manifest["family"], manifest["child"]
        with self.sessions.begin() as db:
            profile = _lock(db, f, c, manifest["submissions"])
            receipt = get_receipt(db, f, c, manifest["digest"])
            if receipt and receipt["state"] == "verified":
                if profile.deleting:
                    raise ValueError("catalog_verified_but_frozen")
                storage.verify_absent(manifest["media"])
                return {"state": "already_applied", "digest": manifest["digest"]}
            if not profile.deleting:
                raise ValueError("catalog_freeze_required")
            if receipt is None:
                self._fresh_confirmation(manifest)
                self._baseline(db, manifest)
                # Locks cover exact recheck, remote deletion, rebuild and commit.
                storage.delete_and_verify(manifest["media"])
                self._rebuild(db, manifest)
            elif receipt["state"] != "pending_verify":
                raise ValueError("catalog_receipt_state")
        # A fresh storage read after the SQL commit catches delayed uploads.
        storage.verify_absent(manifest["media"])
        with self.sessions.begin() as db:
            profile = _lock(db, f, c, [])
            receipt = get_receipt(db, f, c, manifest["digest"])
            if receipt is None or not profile.deleting:
                raise ValueError("catalog_pending_verification_required")
            self._assert(db, manifest, receipt["new_ids"])
            if audit(db, f, c, [])["protected"] != manifest["baseline"]["protected"]:
                raise ValueError("catalog_postcommit_preservation_mismatch")
            mark_verified(db, f, c, manifest["digest"])
            activate_catalog_materials(
                db,
                f,
                c,
                manifest["digest"],
                {item["knowledge_id"] for item in receipt["new_ids"].values()},
            )
            profile.deleting = False
        return {
            "state": "verified",
            "digest": manifest["digest"],
            "knowledge": 126,
            "records": 3,
            "occurrences": 126,
            "reviews": 126,
            "start_on": manifest["start_on"],
            "confirmed_at": manifest["confirmed_at"],
        }

    @staticmethod
    def _fresh_confirmation(manifest):
        confirmed_at = datetime.fromisoformat(manifest["confirmed_at"])
        if (
            local_date(confirmed_at) != local_date(utcnow())
            or utcnow() - confirmed_at > timedelta(hours=2)
            or date.fromisoformat(manifest["start_on"]) <= local_date(utcnow())
        ):
            raise ValueError("catalog_confirmation_expired_reprepare_required")
