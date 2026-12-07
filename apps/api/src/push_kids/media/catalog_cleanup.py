"""Bounded, transaction-neutral media inventory for the approved clean rebuild."""

import re
from datetime import timedelta

from sqlalchemy import ColumnElement, or_, select
from sqlalchemy.orm import Session

from push_kids.media.cleanup import MediaCleanup
from push_kids.persistence.models import LearningSubmission, MediaObject, SubmissionMedia
from push_kids.platform.time import utcnow

SUBMISSION_LIMIT = 500
MEDIA_LIMIT = 5000


def canonical_media_path(value: str) -> str:
    """Extract an unambiguous object key, without resolving or changing its bytes.

    Cloud resource identity remains in the returned inventory's refs and must
    also be verified by the configured storage adapter before any remote I/O.
    """
    if not isinstance(value, str) or not value or len(value) > 700:
        raise ValueError("catalog_media_path_invalid")
    path = value
    if value.startswith("cloud://"):
        resource, separator, path = value.removeprefix("cloud://").partition("/")
        if (
            not separator
            or resource in {".", ".."}
            or not re.fullmatch(r"[A-Za-z0-9._-]+", resource)
        ):
            raise ValueError("catalog_media_resource_invalid")
    if (
        len(path) > 500
        or not re.fullmatch(r"[A-Za-z0-9._/-]+", path)
        or any(part in {"", ".", ".."} for part in path.split("/"))
    ):
        raise ValueError("catalog_media_path_invalid")
    return path


def _scoped_submissions(db: Session, family: str, child: str, ids: list[str]) -> list[str]:
    if not isinstance(ids, list) or not 0 <= len(ids) <= SUBMISSION_LIMIT:
        raise ValueError("catalog_media_submission_limit")
    if any(not isinstance(sid, str) or not 1 <= len(sid) <= 36 for sid in ids):
        raise ValueError("catalog_media_submission_invalid")
    if len(set(ids)) != len(ids):
        raise ValueError("catalog_media_submission_duplicate")
    rows = list(
        db.execute(
            select(LearningSubmission.id, LearningSubmission.state)
            .where(
                LearningSubmission.family_id == family,
                LearningSubmission.child_id == child,
                LearningSubmission.id.in_(ids),
            )
            .limit(SUBMISSION_LIMIT + 1)
        )
    )
    if {row.id for row in rows} != set(ids):
        raise ValueError("catalog_media_submission_scope_mismatch")
    if any(
        row.state not in {"confirmed", "failed", "cancelled", "pending_confirmation"}
        for row in rows
    ):
        raise ValueError("catalog_media_submission_in_flight")
    return sorted(ids)


def _bounded(db: Session, query) -> list:
    rows = list(db.scalars(query.limit(MEDIA_LIMIT + 1)))
    if len(rows) > MEDIA_LIMIT:
        raise ValueError("catalog_media_inventory_limit")
    return rows


def _shared_learning_reference(db: Session, ids: list[str], paths: list[str]):
    for model, columns in (
        (SubmissionMedia, (SubmissionMedia.path,)),
        (MediaObject, (MediaObject.storage_path, MediaObject.storage_ref)),
    ):
        for offset in range(0, len(paths), 50):
            batch = paths[offset : offset + 50]
            matches: list[ColumnElement[bool]] = [column.in_(batch) for column in columns]
            matches.extend(
                column.endswith("/" + path, autoescape=True) for column in columns for path in batch
            )
            if db.scalar(
                select(model.id).where(model.submission_id.not_in(ids), or_(*matches)).limit(1)
            ):
                raise ValueError("catalog_media_shared_reference")


def catalog_media_inventory(
    db: Session,
    family_id: str,
    child_id: str,
    submission_ids: list[str],
    *,
    allow_abandoned: bool = False,
) -> dict:
    """Return exact storage keys after global learning-reference and state checks.

    Never interprets expiry as ticket revocation. The caller keeps its scope
    locks through deletion, checks the configured cloud resource, quiesces
    workers, calls the footprint owner's global protected-reference guard and
    verifies remote deletion. No storage calls or commits occur.
    """
    ids = _scoped_submissions(db, family_id, child_id, submission_ids)
    attached = _bounded(db, select(SubmissionMedia).where(SubmissionMedia.submission_id.in_(ids)))
    objects = _bounded(db, select(MediaObject).where(MediaObject.submission_id.in_(ids)))
    if any(item.family_id != family_id for item in objects):
        raise ValueError("catalog_media_object_scope_mismatch")
    abandoned = set()
    cutoff = utcnow() - timedelta(days=1)
    for item in objects:
        if item.state in {"claimed", "deleted"}:
            continue
        submission = db.get(LearningSubmission, item.submission_id)
        if (
            not allow_abandoned
            or item.state != "ticketed"
            or submission is None
            or submission.state not in {"confirmed", "cancelled", "failed"}
            or item.storage_ref
            or item.expires_at >= cutoff
            or item.updated_at >= cutoff
            or submission.updated_at is None
            or submission.updated_at >= cutoff
        ):
            raise ValueError("catalog_media_object_in_flight")
        # Expiry is not COS revocation. The caller must additionally obtain two
        # stable official HEAD observations before deleting this allocated key.
        abandoned.add(str(item.id))
    object_ids = {str(item.id) for item in objects}
    if any(item.media_object_id and item.media_object_id not in object_ids for item in attached):
        raise ValueError("catalog_media_shared_object_binding")
    if db.scalar(
        select(SubmissionMedia.id)
        .where(
            SubmissionMedia.submission_id.not_in(ids),
            SubmissionMedia.media_object_id.in_(object_ids),
        )
        .limit(1)
    ):
        raise ValueError("catalog_media_shared_object_binding")
    inventory: dict[str, dict] = {}

    def entry(path):
        return inventory.setdefault(
            path,
            {
                "path": path,
                "refs": set(),
                "media_object_ids": set(),
                "submission_media_ids": set(),
                "states": set(),
            },
        )

    resources = set()

    def reference(value):
        path = canonical_media_path(value)
        if value.startswith("cloud://"):
            resources.add(value.removeprefix("cloud://").partition("/")[0])
        return path

    for item in objects:
        path = reference(str(item.storage_path))
        current = entry(path)
        current["media_object_ids"].add(str(item.id))
        current["states"].add(str(item.state))
        if str(item.id) in abandoned:
            current["abandoned_upload"] = True
        if item.storage_ref:
            if reference(str(item.storage_ref)) != path:
                raise ValueError("catalog_media_path_ref_mismatch")
            current["refs"].add(str(item.storage_ref))
    for item in attached:
        current = entry(reference(str(item.path)))
        current["refs"].add(str(item.path))
        current["submission_media_ids"].add(str(item.id))
    if len(resources) > 1:
        raise ValueError("catalog_media_resource_mismatch")
    if len(inventory) > MEDIA_LIMIT:
        raise ValueError("catalog_media_inventory_limit")
    paths = sorted(inventory)
    _shared_learning_reference(db, ids, paths)
    return {
        "submission_ids": ids,
        "objects": [
            {key: sorted(value) if isinstance(value, set) else value for key, value in item.items()}
            for _, item in sorted(inventory.items())
        ],
    }


def purge_catalog_media_rows(
    db: Session,
    family_id: str,
    child_id: str,
    submission_ids: list[str],
    *,
    allow_abandoned: bool = False,
) -> None:
    """Purge only the revalidated fixed scope, under the caller's transaction."""
    catalog_media_inventory(
        db, family_id, child_id, submission_ids, allow_abandoned=allow_abandoned
    )
    MediaCleanup.purge_rows(db, submission_ids)
