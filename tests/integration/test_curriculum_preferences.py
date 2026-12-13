from push_kids.persistence.models import Child, Subject
from sqlalchemy import select


def _subject(app, child, family="family-test-a", name="数学", kind="learning"):
    with app.state.database.session_factory() as db:
        row = Subject(family_id=family, child_id=child["id"], name=name, kind=kind)
        db.add(row)
        db.commit()
        return str(row.id)


def test_curriculum_preferences_versioned_partial_update_and_replay(
    app, client, child, family_headers
):
    subject = _subject(app, child)
    url = f"/api/v1/children/{child['id']}/curriculum-preferences"
    empty = client.get(url, headers=family_headers)
    assert empty.status_code == 200
    assert empty.json()["revision"] == 0
    assert empty.json()["items"] == []
    assert empty.json()["total_count"] == 0
    assert empty.json()["effective_items"] == []
    assert empty.json()["academic_context"]["as_of"]
    body = {
        "subject_id": subject,
        "expected_revision": 0,
        "publisher": "人教版",
        "edition": "2024修订",
        "grade": "小学二年级",
        "volume": "上册",
    }
    headers = {**family_headers, "Idempotency-Key": "curriculum-first"}
    first = client.put(url, headers=headers, json=body)
    assert first.status_code == 200, first.text
    saved = first.json()
    assert saved["revision"] == 1
    assert saved["items"][0]["publisher"] == "人教版"
    assert saved["items"][0]["match_status"] == "unverified"
    assert client.put(url, headers=headers, json=body).json() == saved
    conflict = client.put(url, headers=headers, json={**body, "edition": "2022"})
    assert conflict.status_code == 409
    patch = {"subject_id": subject, "expected_revision": 1, "edition": None}
    second = client.put(
        url, headers={**family_headers, "Idempotency-Key": "curriculum-second"}, json=patch
    )
    assert second.status_code == 200, second.text
    assert second.json()["revision"] == 2
    item = second.json()["items"][0]
    assert item["publisher"] == "人教版"
    assert item["edition"] is None
    assert client.put(url, headers=headers, json=body).json() == saved
    assert client.get(url, headers=family_headers).json() == second.json()


def test_curriculum_preferences_reject_stale_scope_archive_and_activity(
    app, client, child, family_headers
):
    subject = _subject(app, child)
    activity = _subject(app, child, name="游泳", kind="activity")
    url = f"/api/v1/children/{child['id']}/curriculum-preferences"
    headers = {**family_headers, "Idempotency-Key": "curriculum-test"}
    body = {"subject_id": subject, "expected_revision": 1, "publisher": "其他"}
    assert client.put(url, headers=headers, json=body).status_code == 409
    assert (
        client.put(
            url, headers=headers, json={**body, "expected_revision": 0, "subject_id": activity}
        ).status_code
        == 422
    )
    assert client.get(url, headers={"X-Family-ID": "family-other"}).status_code == 404
    assert (
        client.put(
            url,
            headers={"X-Family-ID": "family-other", "Idempotency-Key": "other"},
            json={**body, "expected_revision": 0},
        ).status_code
        == 404
    )
    with app.state.database.session_factory() as db:
        profile = db.scalar(select(Child).where(Child.id == child["id"]))
        profile.active = False
        db.commit()
    assert client.get(url, headers=family_headers).status_code == 200
    assert (
        client.put(url, headers=headers, json={**body, "expected_revision": 0}).status_code == 409
    )


def test_curriculum_preferences_input_and_snapshot_do_not_mutate(
    app, client, child, family_headers
):
    subject = _subject(app, child)
    url = f"/api/v1/children/{child['id']}/curriculum-preferences"
    headers = {**family_headers, "Idempotency-Key": "curriculum-validation"}
    body = {"subject_id": subject, "expected_revision": 0}
    for invalid in ({**body, "publisher": " "}, {**body, "unknown": "x"}, {"items": []}):
        assert client.put(url, headers=headers, json=invalid).status_code == 422
    from push_kids.children.curriculum_preferences import CurriculumPreferences

    with app.state.database.session_factory() as db:
        snapshot = CurriculumPreferences.snapshot(db, "family-test-a", child["id"])
        assert snapshot.revision == 0
        assert not db.new and not db.dirty


def test_curriculum_preferences_enforce_write_role_and_domain_cap(
    app, client, child, family_headers
):
    import pytest
    from push_kids.children.curriculum_models import CurriculumPreference
    from push_kids.children.curriculum_preferences import (
        CurriculumPreferences,
        CurriculumPreferenceUpdate,
    )
    from push_kids.platform.context import RequestContext
    from push_kids.platform.errors import ForbiddenError

    subject = _subject(app, child)
    with app.state.database.session_factory() as db:
        with pytest.raises(ForbiddenError):
            CurriculumPreferences.update(
                db,
                RequestContext("family-test-a", None, None, None, role="viewer"),
                child["id"],
                CurriculumPreferenceUpdate(subject_id=subject, expected_revision=0),
                "viewer-key",
            )
        assert not db.new and not db.dirty
    for index in range(20):
        sid = _subject(app, child, name=f"科目{index}")
        with app.state.database.session_factory() as db:
            db.add(
                CurriculumPreference(
                    family_id="family-test-a",
                    child_id=child["id"],
                    subject_id=sid,
                )
            )
            db.commit()
    url = f"/api/v1/children/{child['id']}/curriculum-preferences"
    result = client.get(url, headers=family_headers)
    assert result.status_code == 200
    assert result.json()["total_count"] == 20
    assert len(result.content) < 256 * 1024
    rejected = client.put(
        url,
        headers={**family_headers, "Idempotency-Key": "excess"},
        json={"subject_id": subject, "expected_revision": 0, "publisher": "其他"},
    )
    assert rejected.status_code == 409
    assert client.get(url, headers=family_headers).json() == result.json()
