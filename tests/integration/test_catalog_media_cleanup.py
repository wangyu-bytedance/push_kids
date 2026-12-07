from datetime import timedelta

import pytest
from push_kids.footprints.catalog_references import has_catalog_storage_reference
from push_kids.footprints.models import FootprintImport, FootprintPhoto
from push_kids.media import catalog_cleanup
from push_kids.media.catalog_cleanup import (
    canonical_media_path,
    catalog_media_inventory,
    purge_catalog_media_rows,
)
from push_kids.persistence.models import LearningSubmission, MediaObject, SubmissionMedia
from push_kids.platform.time import utcnow
from sqlalchemy import func, select


def seed_media(db, family, child_id, *, path="learning/a.jpg", state="claimed", ref=True):
    submission = LearningSubmission(
        family_id=family, child_id=child_id, occurred_at=utcnow(), state="confirmed"
    )
    db.add(submission)
    db.flush()
    media = MediaObject(
        family_id=family,
        submission_id=submission.id,
        storage_path=path,
        storage_ref=f"cloud://test.bucket/{path}" if ref else None,
        uploader_subject_hmac="a" * 64,
        idempotency_key=submission.id,
        state=state,
        expires_at=utcnow() - timedelta(days=1),
    )
    db.add(media)
    db.flush()
    if ref:
        db.add(
            SubmissionMedia(
                submission_id=submission.id,
                media_object_id=media.id,
                path=media.storage_ref,
                content_type="image/jpeg",
                byte_size=1,
            )
        )
    db.flush()
    return submission, media


def test_inventory_and_purge_are_scoped_exact_and_transaction_neutral(app, child, family_headers):
    family = family_headers["X-Family-ID"]
    with app.state.database.session_factory.begin() as db:
        submission, _ = seed_media(db, family, child["id"])
        other, _ = seed_media(db, family, child["id"], path="learning/keep.jpg")
        sid, other_sid = submission.id, other.id
    with app.state.database.session_factory() as db:
        inventory = catalog_media_inventory(db, family, child["id"], [sid])
        assert inventory["submission_ids"] == [sid]
        assert len(inventory["objects"]) == 1
        assert inventory["objects"][0]["path"] == "learning/a.jpg"
        assert inventory["objects"][0]["refs"] == ["cloud://test.bucket/learning/a.jpg"]
        purge_catalog_media_rows(db, family, child["id"], [sid])
        assert db.scalar(select(func.count(MediaObject.id))) == 1
        assert db.scalar(select(MediaObject.submission_id)) == other_sid
        db.rollback()
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(MediaObject.id))) == 2


@pytest.mark.parametrize("state", ["ticketed", "uploading", "unknown"])
def test_expired_or_unknown_upload_is_not_revoked(app, child, family_headers, state):
    family = family_headers["X-Family-ID"]
    with app.state.database.session_factory.begin() as db:
        submission, _ = seed_media(db, family, child["id"], state=state, ref=False)
        sid = submission.id
    with (
        app.state.database.session_factory() as db,
        pytest.raises(ValueError, match="in_flight"),
    ):
        catalog_media_inventory(db, family, child["id"], [sid])


@pytest.mark.parametrize(
    "kind",
    [
        "submission",
        "object",
        "binding",
        "original_ref",
        "display_ref",
        "thumbnail_ref",
        "upload_path",
    ],
)
def test_inventory_rejects_global_shared_media(app, child, family_headers, kind):
    family = family_headers["X-Family-ID"]
    with app.state.database.session_factory.begin() as db:
        submission, media = seed_media(db, family, child["id"])
        sid = submission.id
        if kind in {"submission", "object", "binding"}:
            other, other_media = seed_media(db, family, child["id"], path="learning/other.jpg")
            if kind in {"submission", "binding"}:
                db.add(
                    SubmissionMedia(
                        submission_id=other.id,
                        path=media.storage_ref if kind == "submission" else other_media.storage_ref,
                        media_object_id=media.id if kind == "binding" else None,
                        content_type="image/jpeg",
                        byte_size=1,
                    )
                )
            else:
                other_media.storage_ref = "cloud://another.bucket/learning/a.jpg"
        else:
            imported = FootprintImport(
                family_id="other-family",
                child_id=child["id"],
                member_id="local",
                request_key="test",
                request_fingerprint="b" * 64,
                slot_count=1,
            )
            db.add(imported)
            db.flush()
            photo = FootprintPhoto(
                family_id="other-family",
                child_id=child["id"],
                import_id=imported.id,
                ordinal=0,
                upload_path="footprints/unrelated.jpg",
                ticket_expires_at=utcnow(),
            )
            setattr(photo, kind, "learning/a.jpg" if kind == "upload_path" else media.storage_ref)
            db.add(photo)
    with app.state.database.session_factory() as db:
        if kind in {"submission", "object", "binding"}:
            with pytest.raises(ValueError, match="shared"):
                catalog_media_inventory(db, family, child["id"], [sid])
            before = db.scalar(select(func.count(MediaObject.id)))
            with pytest.raises(ValueError, match="shared"):
                purge_catalog_media_rows(db, family, child["id"], [sid])
            assert db.scalar(select(func.count(MediaObject.id))) == before
        else:
            inventory = catalog_media_inventory(db, family, child["id"], [sid])
            assert has_catalog_storage_reference(
                db,
                [item["path"] for item in inventory["objects"]],
                [ref for item in inventory["objects"] for ref in item["refs"]],
            )
            assert db.scalar(select(func.count(MediaObject.id))) == 1


@pytest.mark.parametrize(
    "value", ["../a", "a/../b", "/absolute/a", "a//b", "a%2fb", "a?b", "a\\b", "cloud://bucket//a"]
)
def test_canonical_path_rejects_ambiguous_paths(value):
    with pytest.raises(ValueError):
        canonical_media_path(value)


def test_inventory_handles_unclaimed_path_without_ref_but_rejects_scope_drift(
    app, child, family_headers
):
    family = family_headers["X-Family-ID"]
    with app.state.database.session_factory.begin() as db:
        submission, _ = seed_media(db, family, child["id"], state="deleted", ref=False)
        sid = submission.id
    with app.state.database.session_factory() as db:
        inventory = catalog_media_inventory(db, family, child["id"], [sid])
        assert inventory["objects"][0]["path"] == "learning/a.jpg"
        assert inventory["objects"][0]["refs"] == []
        with pytest.raises(ValueError, match="scope"):
            catalog_media_inventory(db, "other-family", child["id"], [sid])
        with pytest.raises(ValueError):
            purge_catalog_media_rows(db, family, child["id"], [sid, "unknown"])
        assert db.scalar(select(func.count(MediaObject.id))) == 1


def test_inventory_caps_and_active_submission_fail_without_mutation(
    app, child, family_headers, monkeypatch
):
    family = family_headers["X-Family-ID"]
    with app.state.database.session_factory.begin() as db:
        first, _ = seed_media(db, family, child["id"])
        second, _ = seed_media(db, family, child["id"], path="learning/second.jpg")
        ids = [first.id, second.id]
    with app.state.database.session_factory() as db:
        with pytest.raises(ValueError, match="limit"):
            catalog_media_inventory(db, family, child["id"], [str(i) for i in range(501)])
        with pytest.raises(ValueError, match="limit"):
            has_catalog_storage_reference(db, ["x"] * 5001, [])
        monkeypatch.setattr(catalog_cleanup, "MEDIA_LIMIT", 1)
        with pytest.raises(ValueError, match="limit"):
            catalog_media_inventory(db, family, child["id"], ids)
        assert db.scalar(select(func.count(MediaObject.id))) == 2
        monkeypatch.setattr(catalog_cleanup, "MEDIA_LIMIT", 5000)
        db.get(LearningSubmission, ids[0]).state = "analyzing"
        with pytest.raises(ValueError, match="in_flight"):
            purge_catalog_media_rows(db, family, child["id"], ids)
        assert db.scalar(select(func.count(MediaObject.id))) == 2


def test_inventory_rejects_mismatched_path_and_mixed_resources(app, child, family_headers):
    family = family_headers["X-Family-ID"]
    with app.state.database.session_factory.begin() as db:
        first, first_media = seed_media(db, family, child["id"])
        second, second_media = seed_media(db, family, child["id"], path="learning/second.jpg")
        ids, media_ids = [first.id, second.id], [first_media.id, second_media.id]
    with app.state.database.session_factory() as db:
        db.get(MediaObject, media_ids[0]).storage_ref = "cloud://test.bucket/learning/wrong.jpg"
        with pytest.raises(ValueError, match="mismatch"):
            catalog_media_inventory(db, family, child["id"], ids)
        db.rollback()
        db.get(MediaObject, media_ids[1]).storage_ref = "cloud://other.bucket/learning/second.jpg"
        with pytest.raises(ValueError, match="resource_mismatch"):
            catalog_media_inventory(db, family, child["id"], ids)
        assert db.scalar(select(func.count(MediaObject.id))) == 2
