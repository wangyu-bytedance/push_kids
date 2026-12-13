"""Public catalogue options never write preferences and private data never leaves scope."""

from datetime import date

import httpx
import pytest
from push_kids.children import curriculum_preferences
from push_kids.children.curriculum_models import CurriculumPreference, CurriculumPreferenceRequest
from push_kids.children.curriculum_preferences import (
    CurriculumPreferences,
    CurriculumPreferenceUpdate,
)
from push_kids.persistence.models import Child
from push_kids.platform.context import RequestContext, request_context
from sqlalchemy import func, select

from tests.integration.test_curriculum_preferences import _subject


def install_catalogue(app, monkeypatch, *, volumes=("上册", "下册"), revision="public-v1"):
    calls = []

    def handler(request):
        calls.append(request)
        grade = int(request.url.params["grade"])
        subject = request.url.params["subject"]
        rows = [
            {
                "edition_id": f"edition-{i}",
                "edition_name": "人教版",
                "stage": "primary",
                "subject": subject,
                "grade": grade,
                "resource_type": "student_textbook",
                "volume": volume,
            }
            for i, volume in enumerate(volumes)
        ]
        return httpx.Response(
            200,
            json={
                "data": rows,
                "meta": {"total": len(rows), "data_version": revision, "limit": 101, "offset": 0},
            },
        )

    monkeypatch.setattr(app.state.curriculum_catalog, "_transport", httpx.MockTransport(handler))
    return calls


def urls(child):
    root = f"/api/v1/children/{child['id']}"
    return root + "/curriculum-options", root + "/curriculum-preferences"


def choose(client, headers, option_url, subject):
    response = client.get(option_url, headers=headers, params={"subject_id": subject})
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == "ok" and result["source"] == "kebiao"
    return {
        "subject_id": subject,
        "expected_revision": 0,
        "catalog_option_id": result["items"][0]["option_id"],
        "catalog_revision": result["source_revision"],
    }


def test_preferences_expose_term_without_rewriting_stored_volume(
    app, client, child, family_headers
):
    subject = _subject(app, child)
    url = f"/api/v1/children/{child['id']}/curriculum-preferences"
    saved = client.put(
        url,
        headers={**family_headers, "Idempotency-Key": "stored-upper"},
        json={"subject_id": subject, "expected_revision": 0, "volume": "上册"},
    )
    assert saved.status_code == 200
    result = client.get(url, headers=family_headers)
    assert result.status_code == 200
    data = result.json()
    assert data["academic_context"]["policy_revision"] == "shanghai-term-20261212-01"
    assert data["items"][0]["volume"] == "上册"
    assert data["effective_items"][0]["volume"] is None
    assert data["revision"] == 1


def test_custom_subject_options_are_explicitly_unsupported(app, client, child, family_headers):
    subject = _subject(app, child, name="书法")
    response = client.get(
        f"/api/v1/children/{child['id']}/curriculum-options",
        headers=family_headers,
        params={"subject_id": subject},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "unsupported"
    assert response.json()["items"] == []


def test_options_are_requested_on_demand_and_catalogue_save_maps_only_one_subject(
    app, client, child, family_headers, monkeypatch
):
    calls = install_catalogue(app, monkeypatch)
    subject = _subject(app, child)
    other = _subject(app, child, name="英语")
    option_url, preference_url = urls(child)
    before = client.get(preference_url, headers=family_headers).json()
    assert calls == [] and before["revision"] == 0
    old = {
        "subject_id": subject,
        "expected_revision": 0,
        "publisher": "旧版本",
        "grade": "旧年级",
        "volume": "下册",
        "term": "旧学期",
    }
    assert (
        client.put(
            preference_url, headers={**family_headers, "Idempotency-Key": "old"}, json=old
        ).status_code
        == 200
    )
    assert (
        client.put(
            preference_url,
            headers={**family_headers, "Idempotency-Key": "other"},
            json={"subject_id": other, "expected_revision": 1, "publisher": "其他版本"},
        ).status_code
        == 200
    )
    body = choose(client, family_headers, option_url, subject)
    body["expected_revision"] = 2
    assert len(calls) == 1
    assert client.get(preference_url, headers=family_headers).json()["revision"] == 2
    saved = client.put(
        preference_url, headers={**family_headers, "Idempotency-Key": "catalogue-save"}, json=body
    )
    assert saved.status_code == 200, saved.text
    result = saved.json()
    assert result["revision"] == 3
    stored = next(item for item in result["items"] if item["subject_id"] == subject)
    assert stored == {
        "subject_id": subject,
        "publisher": "人教版",
        "edition": None,
        "starting_grade": None,
        "grade": None,
        "volume": None,
        "term": None,
        "match_status": "unverified",
    }
    assert (
        next(item for item in result["items"] if item["subject_id"] == other)["publisher"]
        == "其他版本"
    )
    effective = next(item for item in result["effective_items"] if item["subject_id"] == subject)
    assert effective["volume"] == "上册" and effective["status"] == "ready"
    assert len(calls) == 1
    # Read-only derivation at a later date neither changes legacy text nor advances revision.
    monkeypatch.setattr(curriculum_preferences, "local_date", lambda: date(2027, 2, 1))
    lower = client.get(preference_url, headers=family_headers).json()
    assert lower["revision"] == 3 and lower["items"] == result["items"]
    assert (
        next(item for item in lower["effective_items"] if item["subject_id"] == subject)["volume"]
        == "下册"
    )
    assert lower["academic_context"]["term"] == "下学期" and len(calls) == 1


def test_catalogue_idempotent_replay_survives_cache_expiry_and_source_outage(
    app, client, child, family_headers, monkeypatch
):
    calls = install_catalogue(app, monkeypatch)
    subject = _subject(app, child)
    option_url, preference_url = urls(child)
    body = choose(client, family_headers, option_url, subject)
    headers = {**family_headers, "Idempotency-Key": "catalogue-replay"}
    first = client.put(preference_url, headers=headers, json=body)
    assert first.status_code == 200, first.text
    source = app.state.curriculum_catalog
    source._cache.clear()

    def unavailable(request):
        calls.append(request)
        return httpx.Response(503)

    monkeypatch.setattr(source, "_transport", httpx.MockTransport(unavailable))
    assert client.put(preference_url, headers=headers, json=body).json() == first.json()
    assert len(calls) == 1
    fresh = {**body, "expected_revision": 1}
    failed = client.put(
        preference_url, headers={**family_headers, "Idempotency-Key": "fresh"}, json=fresh
    )
    assert failed.status_code == 503 and failed.json()["error"]["code"] == "catalog_unavailable"
    assert len(calls) == 2
    current = client.get(preference_url, headers=family_headers).json()
    assert current["revision"] == 1 and current["items"] == first.json()["items"]
    assert current["effective_items"][0]["volume"] is None


def test_cache_miss_refetches_stable_identity_and_rejects_stale_revision_without_writes(
    app, client, child, family_headers, monkeypatch
):
    calls = install_catalogue(app, monkeypatch)
    subject = _subject(app, child)
    option_url, preference_url = urls(child)
    body = choose(client, family_headers, option_url, subject)
    app.state.curriculum_catalog._cache.clear()
    # A different process cache can resolve the same canonical option identity.
    saved = client.put(
        preference_url, headers={**family_headers, "Idempotency-Key": "cache-miss"}, json=body
    )
    assert saved.status_code == 200 and len(calls) == 2
    app.state.curriculum_catalog._cache.clear()
    install_catalogue(app, monkeypatch, revision="public-v2")
    rejected = client.put(
        preference_url,
        headers={**family_headers, "Idempotency-Key": "stale"},
        json={**body, "expected_revision": 1},
    )
    assert rejected.status_code == 409
    assert client.get(preference_url, headers=family_headers).json()["revision"] == 1
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(CurriculumPreferenceRequest.id))) == 1


@pytest.mark.parametrize(
    "volumes,expected", [(("全一册",), "全一册"), (("上册",), None), ((None,), None)]
)
def test_whole_book_one_sided_and_unknown_volume_options(
    app, client, child, family_headers, monkeypatch, volumes, expected
):
    install_catalogue(app, monkeypatch, volumes=volumes)
    subject = _subject(app, child)
    option_url, preference_url = urls(child)
    body = choose(client, family_headers, option_url, subject)
    response = client.put(
        preference_url, headers={**family_headers, "Idempotency-Key": "volume-shape"}, json=body
    )
    assert response.status_code == 200
    assert response.json()["effective_items"][0]["volume"] == expected


def test_scope_role_pending_grade_archive_freeze_and_invalid_credentials_are_no_write(
    app, client, child, family_headers, monkeypatch
):
    calls = install_catalogue(app, monkeypatch)
    subject = _subject(app, child)
    option_url, preference_url = urls(child)
    body = choose(client, family_headers, option_url, subject)
    for invalid in ({**body, "catalog_revision": None}, {**body, "volume": "上册"}):
        assert (
            client.put(
                preference_url,
                headers={**family_headers, "Idempotency-Key": "bad-input"},
                json=invalid,
            ).status_code
            == 422
        )
    assert (
        client.get(
            option_url, headers={"X-Family-ID": "another-family"}, params={"subject_id": subject}
        ).status_code
        == 404
    )
    assert (
        client.get(
            option_url, headers=family_headers, params={"subject_id": "foreign-subject"}
        ).status_code
        == 404
    )
    app.dependency_overrides[request_context] = lambda: RequestContext(
        "family-test-a", None, None, None, role="viewer"
    )
    try:
        assert client.get(option_url, params={"subject_id": subject}).status_code == 200
        assert (
            client.put(preference_url, headers={"Idempotency-Key": "viewer"}, json=body).status_code
            == 403
        )
    finally:
        del app.dependency_overrides[request_context]
    with app.state.database.session_factory() as db:
        profile = db.get(Child, child["id"])
        profile.grade_confirmed_school_year = 2025
        db.commit()
    pending = client.get(option_url, headers=family_headers, params={"subject_id": subject})
    assert pending.json()["status"] == "grade_pending" and len(calls) == 1
    with app.state.database.session_factory() as db:
        profile = db.get(Child, child["id"])
        profile.grade_confirmed_school_year = 2026
        profile.active = False
        db.commit()
    assert (
        client.get(option_url, headers=family_headers, params={"subject_id": subject}).status_code
        == 200
    )
    assert (
        client.put(
            preference_url, headers={**family_headers, "Idempotency-Key": "archived"}, json=body
        ).status_code
        == 409
    )
    with app.state.database.session_factory() as db:
        profile = db.get(Child, child["id"])
        profile.deleting = True
        db.commit()
    assert (
        client.get(option_url, headers=family_headers, params={"subject_id": subject}).status_code
        == 409
    )
    assert client.get(preference_url, headers=family_headers).status_code == 409
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(CurriculumPreference.id))) == 0
        assert db.scalar(select(func.count(CurriculumPreferenceRequest.id))) == 0


def test_preferences_domain_cap_and_tenant_indexes_keep_read_work_constant(
    app, client, child, family_headers
):
    from uuid import uuid4

    from push_kids.persistence.models import Subject
    from sqlalchemy import event, text

    engine, factory = app.state.database.engine, app.state.database.session_factory
    with factory() as db:
        # Fixed local domain maximum against a growing unrelated tenant inventory.
        for index in range(20):
            sid = uuid4().hex
            db.add(
                Subject(
                    id=sid, family_id="family-test-a", child_id=child["id"], name=f"科目{index}"
                )
            )
            db.flush()
            db.add(
                CurriculumPreference(
                    family_id="family-test-a", child_id=child["id"], subject_id=sid
                )
            )
        for index in range(250):
            cid = uuid4().hex
            db.add(Child(id=cid, family_id="other-scale-family", name=f"合成档案{index}"))
            db.flush()
            subjects = [
                dict(
                    id=uuid4().hex,
                    family_id="other-scale-family",
                    child_id=cid,
                    name=f"合成科目{number}",
                )
                for number in range(20)
            ]
            db.execute(Subject.__table__.insert(), subjects)
            db.execute(
                CurriculumPreference.__table__.insert(),
                [
                    dict(family_id="other-scale-family", child_id=cid, subject_id=subject["id"])
                    for subject in subjects
                ],
            )
        db.commit()
    statements = []

    def capture(_conn, _cursor, statement, _params, _context, _many):
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", capture)
    try:
        response = client.get(urls(child)[1], headers=family_headers)
    finally:
        event.remove(engine, "before_cursor_execute", capture)
    assert response.status_code == 200
    result = response.json()
    assert len(result["items"]) == len(result["effective_items"]) == 20
    assert len(response.content) < 64 * 1024
    assert len(statements) == 4  # child, bounded preferences, revision, one subject-name projection
    assert all("LIMIT" in sql.upper() for sql in (statements[1], statements[3]))
    with engine.connect() as connection:
        plan = connection.execute(
            text(
                "EXPLAIN QUERY PLAN SELECT * FROM curriculum_preferences WHERE family_id=:family "
                "AND child_id=:child ORDER BY subject_id,id LIMIT 21"
            ),
            {"family": "family-test-a", "child": child["id"]},
        ).all()
        # SQLite may prefer the equivalent tenant-leading UNIQUE autoindex.
        assert any(
            "SEARCH curriculum_preferences USING INDEX" in str(row)
            and "family_id=? AND child_id=?" in str(row)
            for row in plan
        )
        assert not any("TEMP B-TREE" in str(row) for row in plan)
        request_plan = connection.execute(
            text(
                "EXPLAIN QUERY PLAN SELECT * FROM curriculum_preference_requests "
                "WHERE family_id=:family AND child_id=:child AND key_hash=:key"
            ),
            {"family": "family-test-a", "child": child["id"], "key": "0" * 64},
        ).all()
        assert any("family_id=? AND child_id=? AND key_hash=?" in str(row) for row in request_plan)


def test_catalogue_io_is_outside_transactions_and_late_archive_rejects_the_write(
    app, client, child, family_headers, monkeypatch
):
    install_catalogue(app, monkeypatch)
    subject = _subject(app, child)
    option_url, _ = urls(child)
    body = choose(client, family_headers, option_url, subject)
    source = app.state.curriculum_catalog
    read = source.read
    with app.state.database.session_factory() as db:

        def read_without_transaction(subject_name, grade):
            assert not db.in_transaction()
            result = read(subject_name, grade)
            with app.state.database.session_factory() as other:
                other.get(Child, child["id"]).active = False
                other.commit()
            return result

        monkeypatch.setattr(source, "read", read_without_transaction)
        from push_kids.platform.errors import ConflictError

        with pytest.raises(ConflictError):
            CurriculumPreferences.update(
                db,
                RequestContext("family-test-a", None, None, None),
                child["id"],
                CurriculumPreferenceUpdate.model_validate(body),
                "late-archive",
            )
        db.rollback()
        assert db.scalar(select(func.count(CurriculumPreference.id))) == 0


@pytest.mark.parametrize("revocation", ["role", "member", "binding", "identity", "family"])
def test_revoked_authorization_during_catalogue_io_never_writes(
    app, client, child, family_headers, monkeypatch, revocation
):
    from push_kids.persistence.models import Family, FamilyMember, WeChatActorBinding
    from push_kids.platform.errors import ForbiddenError

    install_catalogue(app, monkeypatch)
    subject = _subject(app, child)
    option_url, _ = urls(child)
    body = choose(client, family_headers, option_url, subject)
    with app.state.database.session_factory() as db:
        db.add(Family(id="family-test-a", display_name="合成家庭"))
        db.flush()
        db.add(
            WeChatActorBinding(
                id="catalog-actor",
                app_id="local-debug",
                subject_hmac="public-test-hmac",
                family_id="family-test-a",
            )
        )
        db.flush()
        db.add(
            FamilyMember(
                id="catalog-member",
                family_id="family-test-a",
                actor_binding_id="catalog-actor",
                active_actor_binding_id="catalog-actor",
                role="editor",
                relationship_label="家长",
            )
        )
        db.commit()
    context = RequestContext(
        "family-test-a",
        "public-test-hmac",
        "local-debug",
        None,
        actor_binding_id="catalog-actor",
        member_id="catalog-member",
        role="editor",
    )
    original = app.state.curriculum_catalog.read
    with app.state.database.session_factory() as db:

        def fetch_then_revoke(name, grade):
            assert not db.in_transaction()
            result = original(name, grade)
            with app.state.database.session_factory() as other:
                if revocation == "role":
                    other.get(FamilyMember, "catalog-member").role = "viewer"
                elif revocation == "member":
                    other.get(FamilyMember, "catalog-member").status = "removed"
                elif revocation == "binding":
                    other.get(WeChatActorBinding, "catalog-actor").status = "disabled"
                elif revocation == "identity":
                    other.get(WeChatActorBinding, "catalog-actor").subject_hmac = "changed-hmac"
                else:
                    other.get(Family, "family-test-a").status = "deleting"
                other.commit()
            return result

        monkeypatch.setattr(app.state.curriculum_catalog, "read", fetch_then_revoke)
        with pytest.raises(ForbiddenError):
            CurriculumPreferences.update(
                db,
                context,
                child["id"],
                CurriculumPreferenceUpdate.model_validate(body),
                "revoked-during-fetch",
            )
        db.rollback()
        assert db.scalar(select(func.count(CurriculumPreference.id))) == 0
        assert db.scalar(select(func.count(CurriculumPreferenceRequest.id))) == 0


def test_concurrent_catalogue_puts_replay_one_receipt_and_stale_writers_cannot_overwrite(
    tmp_path, monkeypatch
):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from fastapi.testclient import TestClient
    from push_kids.bootstrap.app import create_app
    from push_kids.platform.config import Settings

    app = create_app(
        Settings(
            PUSH_KIDS_ENV="test",
            PUSH_KIDS_DATABASE_URL=f"sqlite:///{tmp_path / 'catalogue-race.sqlite'}",
            PUSH_KIDS_MEDIA_ROOT=tmp_path / "media",
            PUSH_KIDS_AI_PROVIDER="test",
            PUSH_KIDS_RUN_WORKER=False,
            PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=False,
        )
    )
    headers = {"X-Family-ID": "catalogue-race-family"}
    with TestClient(app) as client:
        child = client.post(
            "/api/v1/children", headers=headers, json={"name": "合成档案", "grade": "小学二年级"}
        ).json()
        sid = client.post(
            "/api/v1/subjects", headers=headers, json={"child_id": child["id"], "name": "数学"}
        ).json()["id"]
        install_catalogue(app, monkeypatch)
        option_url, preference_url = urls(child)
        body = choose(client, headers, option_url, sid)
        original = app.state.curriculum_catalog.read
        barrier = Barrier(2)

        def coordinated_read(subject, grade):
            result = original(subject, grade)
            barrier.wait(timeout=10)
            return result

        monkeypatch.setattr(app.state.curriculum_catalog, "read", coordinated_read)

        def save(key, revision):
            return client.put(
                preference_url,
                headers={**headers, "Idempotency-Key": key},
                json={**body, "expected_revision": revision},
            )

        with ThreadPoolExecutor(max_workers=2) as executor:
            replayed = list(executor.map(lambda _: save("same-key", 0), range(2)))
        assert [r.status_code for r in replayed] == [200, 200]
        assert replayed[0].json() == replayed[1].json()
        barrier.reset()
        with ThreadPoolExecutor(max_workers=2) as executor:
            competing = list(executor.map(lambda key: save(key, 1), ["first-key", "second-key"]))
        assert sorted(r.status_code for r in competing) == [200, 409]
        with app.state.database.session_factory() as db:
            assert db.scalar(select(func.count(CurriculumPreference.id))) == 1
            assert db.scalar(select(func.count(CurriculumPreferenceRequest.id))) == 2
            assert db.scalar(select(Child.curriculum_revision).where(Child.id == child["id"])) == 2
