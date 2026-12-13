"""Only synthetic identities and temporary databases. No external model or key service."""

import hashlib
import json
from datetime import UTC, datetime, timedelta

import pytest
from push_kids.platform.config import Settings

NOW = datetime(2026, 12, 12, tzinfo=UTC)


def configured(active="v1", retain=True):
    keys = {"v2": "b" * 64}
    if retain:
        keys["v1"] = "a" * 64
    return Settings(
        _env_file=None,
        PUSH_KIDS_EDUCATION_SELECTION_KEYS=json.dumps({"active": active, "keys": keys}),
    )


def test_selection_key_configuration_fails_closed():
    for invalid in (
        "{}",
        '{"active":"v1","keys":{"v1":"weak"}}',
        '{"active":"v1","keys":{"v1":"x","v1":"y"}}',
    ):
        with pytest.raises(ValueError):
            Settings(_env_file=None, PUSH_KIDS_EDUCATION_SELECTION_KEYS=invalid)
    assert "a" * 64 not in repr(configured())


def test_selection_expiry_binding_and_rebuild_after_rotation():
    from push_kids.bootstrap.education_selection import SelectionSigner

    signer = SelectionSigner(configured())
    data = dict(
        key_version=signer.active_version,
        selection_id="s1",
        family_id="family",
        child_id="child",
        actor_id="parent",
        progress_revision=1,
        coverage_revision=0,
        selection_revision=1,
        range_digest=hashlib.sha256(b"scope").hexdigest(),
        now=NOW,
        expires_at=NOW + timedelta(minutes=15),
    )
    token = signer.sign(**data)
    assert len(token) == 43 and signer.verify(token, **data)
    rotating = SelectionSigner(configured("v2"))
    assert rotating.sign(**(data | {"now": NOW + timedelta(seconds=10)})) == token
    for key, value in (
        ("selection_id", "s2"),
        ("family_id", "other"),
        ("child_id", "other"),
        ("actor_id", "other"),
        ("coverage_revision", 1),
        ("progress_revision", 2),
        ("selection_revision", 2),
        ("key_version", "v2"),
        ("range_digest", "1" * 64),
        ("expires_at", NOW + timedelta(minutes=14)),
        ("now", NOW + timedelta(minutes=15)),
    ):
        assert not rotating.verify(token, **(data | {key: value}))
    with pytest.raises(RuntimeError):
        SelectionSigner(configured("v2", retain=False)).sign(**data)
    with pytest.raises(RuntimeError):
        SelectionSigner(Settings(_env_file=None)).sign(**data)
    for expires in (NOW, NOW.replace(tzinfo=None), NOW + timedelta(seconds=901)):
        with pytest.raises(ValueError):
            signer.sign(**(data | {"expires_at": expires}))


@pytest.fixture(params=["sqlite", "mysql57"])
def operation_db(request, tmp_path, monkeypatch):
    import os

    from push_kids.persistence.models import Child
    from push_kids.platform.database import Database
    from sqlalchemy.engine import make_url

    if request.param == "mysql57":
        url = os.getenv("PUSH_KIDS_TEST_MYSQL_URL")
        if not url:
            pytest.skip("isolated MySQL5.7 not configured")
        assert make_url(url).host in {"localhost", "127.0.0.1"}
        from tests.integration.test_supersession_mysql import app as mysql_app

        instance = mysql_app.__wrapped__(tmp_path, monkeypatch)
        database = next(instance).state.database
    else:
        database = Database(Settings(PUSH_KIDS_DATABASE_URL=f"sqlite:///{tmp_path / 'ops.db'}"))
        database.create_schema()
    try:
        with database.session_factory.begin() as db:
            for child, family in (("child", "home"), ("second", "home"), ("third", "other")):
                db.add(Child(id=child, family_id=family, name="合成", daily_budget_minutes=10))
        yield database
    finally:
        if request.param == "mysql57":
            next(instance, None)
        else:
            database.engine.dispose()


def request_data(**changes):
    return (
        dict(
            family_id="home",
            child_id="child",
            actor_id="one",
            operation_id="requestA",
            command="confirmLearning",
            resource_id="batch",
            method="POST",
            path="/api/v1/children/child/education/batches/batch/confirm",
            payload={"confirmed_learned": True, "selection_token": "Z" * 43},
        )
        | changes
    )


def test_replay_is_tenant_bound_and_preserves_utf8(operation_db):
    from push_kids.persistence.education_operations import Operations
    from push_kids.platform.errors import ConflictError
    from sqlalchemy import text

    registry = Operations({"confirmLearning", "continueSaving"})
    payload = {"message": "示" * 21000}
    with operation_db.session_factory.begin() as db:
        first = registry.claim(db, **request_data())
        assert not first.replayed
        done = registry.advance(db, first, state="committed", response=payload)
        assert done.revision == 2
    with operation_db.session_factory.begin() as db:
        replay = registry.claim(db, **request_data())
        assert replay.row_id == done.row_id and replay.replayed
        assert replay.response == payload
        restored = registry.request_payload(db, replay)
        assert restored["confirmed_learned"] is True
        assert len(restored["token_digest"]) == 64 and "selection_token" not in restored
        db.execute(text("UPDATE edu_operation_parts SET fragment='{}' WHERE role='request'"))
        with pytest.raises(RuntimeError, match="request"):
            registry.request_payload(db, replay)
        raw = db.scalars(text("SELECT fragment FROM edu_operation_parts")).all()
        assert all(len(s.encode()) <= 32768 and "Z" * 43 not in s for s in raw)
        for patch in (
            {"actor_id": "two"},
            {"child_id": "second"},
            {"payload": {}},
            {"command": "continueSaving"},
            {"resource_id": "other"},
        ):
            with pytest.raises(ConflictError):
                registry.claim(db, **request_data(**patch))
        assert not registry.claim(db, **request_data(operation_id="requesta")).replayed
        other = request_data(
            family_id="other",
            child_id="third",
            path="/api/v1/children/third/education/batches/batch/confirm",
        )
        assert not registry.claim(db, **other).replayed
        with pytest.raises(ConflictError):
            registry.advance(db, first, state="partial", response={})
        with pytest.raises(ConflictError):
            registry.advance(db, replay, state="partial", response={})


def test_partial_rollback_and_resume(operation_db):
    from push_kids.persistence.education_operations import Operations

    registry = Operations({"confirmLearning"})
    with operation_db.session_factory.begin() as db:
        first = registry.claim(db, **request_data())
        registry.advance(db, first, state="partial", response={"accepted": 20})
    with pytest.raises(RuntimeError), operation_db.session_factory.begin() as db:
        again = registry.claim(db, **request_data())
        registry.advance(db, again, state="committed", response={"accepted": 40})
        raise RuntimeError("simulated interruption")
    with operation_db.session_factory.begin() as db:
        replay = registry.claim(db, **request_data())
        assert replay.next_chunk == 2 and replay.response == {"accepted": 20}
        assert registry.advance(db, replay, state="committed", response={}).revision == 3
        with pytest.raises(ValueError):
            registry.claim(db, **request_data(command="confirmBackfill"))
        with pytest.raises(ValueError):
            registry.claim(db, **request_data(payload={"large": "示" * 24000}))


def test_racing_first_claim_is_unique(operation_db):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from push_kids.persistence.education_operations import Operations
    from push_kids.platform.database import begin_sqlite_write

    barrier = Barrier(2)
    registry = Operations({"confirmLearning"})

    def run(_):
        with operation_db.session_factory() as db:
            barrier.wait(10)
            begin_sqlite_write(db)
            claim = registry.claim(db, **request_data())
            if not claim.replayed:
                registry.advance(db, claim, state="committed", response={"accepted": 1})
            db.commit()
            return claim.replayed

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(run, range(2))) == [False, True]


def test_scoped_receipt_discovery_uses_a_single_seek(operation_db):
    from push_kids.persistence.education_operations import Operations
    from sqlalchemy import event, text

    registry = Operations({"confirmLearning", "continueSaving"})
    scope = dict(family_id="home", child_id="child", actor_id="one", batch_id="batch")
    with operation_db.session_factory.begin() as db:
        for number in range(51):
            c = registry.claim(db, **request_data(operation_id=f"operation-{number}"))
            registry.advance(db, c, state="committed", response={"items": [number]})
        for index, extra in enumerate(
            ({"actor_id": "other"}, {"command": "continueSaving"}, {"resource_id": "different"})
        ):
            c = registry.claim(db, **request_data(operation_id=f"excluded-{index}", **extra))
            registry.advance(db, c, state="partial", response={"items": []})
        registry.claim(db, **request_data(operation_id="pending-only"))
        db.execute(text("UPDATE edu_operations SET created_at='2026-12-12 00:00:00.000000'"))
    statements = []

    def capture(_conn, _cursor, sql, *_args):
        statements.append(sql)

    event.listen(operation_db.engine, "before_cursor_execute", capture)
    try:
        with operation_db.session_factory() as db:
            roots = registry.page_roots(db, **scope, limit=50)
            assert len(roots) == 51
            anchor = roots[49]
            selected = [roots[0].row_id, roots[-1].row_id]
            statements.clear()
            assert registry.page_roots(db, **scope, limit=50, row_ids=selected) == [
                roots[0],
                roots[-1],
            ]
            assert len(statements) == 1 and " IN (" in statements[0]
            for invalid in ([], selected * 2, [r.row_id for r in roots], ["bad id"]):
                with pytest.raises(ValueError):
                    registry.page_roots(db, **scope, limit=50, row_ids=invalid)
            with pytest.raises(ValueError):
                registry.page_roots(
                    db,
                    **scope,
                    limit=50,
                    row_ids=selected,
                    before=(anchor.created_at, anchor.row_id),
                )
            for key in (
                "missing",
                *db.scalars(
                    text("SELECT id FROM edu_operations WHERE operation_id NOT LIKE 'operation-%'")
                ),
            ):
                with pytest.raises(ValueError, match="anchor"):
                    registry.page_roots(db, **scope, limit=50, before=(anchor.created_at, key))
                assert registry.page_roots(db, **scope, limit=50, row_ids=[key]) == []
            statements.clear()
            last = registry.page_roots(
                db, **scope, limit=50, before=(anchor.created_at, anchor.row_id)
            )
            assert last == roots[50:]
            assert all(r.operation_id.startswith("operation-") for r in roots)
        assert len(statements) == 2
        assert all("edu_operation_parts" not in sql for sql in statements)
    finally:
        event.remove(operation_db.engine, "before_cursor_execute", capture)


def test_receipt_plans_do_not_scan_other_batches(operation_db):
    from push_kids.persistence.education_operations import Operations
    from push_kids.platform.database import Base
    from push_kids.platform.time import utcnow
    from sqlalchemy import event

    registry = Operations({"confirmLearning"})
    table = Base.metadata.tables["edu_operations"]
    values = dict(
        family_id="home",
        child_id="child",
        actor_id="one",
        command="confirmLearning",
        digest="a" * 64,
        request_digest="b" * 64,
        state="committed",
        revision=2,
        next_chunk=2,
        response_status=200,
        created_at=utcnow(),
    )
    scope = dict(family_id="home", child_id="child", actor_id="one", batch_id="batch", limit=20)
    queries = []

    def capture(_connection, _cursor, sql, params, *_):
        if sql.lstrip().startswith("SELECT"):
            queries.append((sql, params))

    size = 0
    for total in (1, 100, 10000, 50000):
        with operation_db.session_factory.begin() as db:
            while size < total:
                end = min(total, size + 1000)
                db.execute(
                    table.insert(),
                    [
                        values
                        | dict(
                            id=f"op-{i:06}",
                            operation_id=f"receipt-{i:06}",
                            resource_id="batch" if i < 51 or i % 100 == 0 else f"other-{i % 100}",
                        )
                        for i in range(size, end)
                    ],
                )
                size = end
        with operation_db.session_factory() as db:
            queries.clear()
            event.listen(operation_db.engine, "before_cursor_execute", capture)
            try:
                rows = registry.page_roots(db, **scope)
                assert len(rows) == min(total, 21)
                if total >= 100:
                    anchor = rows[19]
                    resumed = registry.page_roots(
                        db, **scope, before=(anchor.created_at, anchor.row_id)
                    )
                    assert resumed[0] == rows[20] and len(resumed) == 21
            finally:
                event.remove(operation_db.engine, "before_cursor_execute", capture)
            assert len(queries) == (1 if total == 1 else 3)
            conn = db.connection()
            for sql, params in (queries[0], queries[-1]):
                if conn.dialect.name == "sqlite":
                    plan = conn.exec_driver_sql("EXPLAIN QUERY PLAN " + sql, params).all()
                    detail = " ".join(str(row[-1]) for row in plan)
                    assert (
                        "ix_edu_operations_batch_actor" in detail and "TEMP B-TREE" not in detail
                    ), detail
                else:
                    explain = conn.exec_driver_sql("EXPLAIN " + sql, params).mappings().one()
                    if total >= 10000:
                        assert explain["key"] == "ix_edu_operations_batch_actor", explain["key"]
                        assert "filesort" not in (explain["Extra"] or "").lower()


def test_selection_scope_only_for_original_committed_selection(operation_db):
    from push_kids.persistence.education_operations import Operations
    from push_kids.platform.errors import NotFoundError
    from sqlalchemy import text

    registry = Operations({"selectBackfill"})
    scope = {"mode": "all_except", "excluded_candidate_ids": ["c2"]}
    data = request_data(
        command="selectBackfill",
        resource_id="progress",
        path="/api/v1/children/child/education/progress/progress/selections",
        payload={"expected_revision": 1, "scope": scope},
    )
    with operation_db.session_factory.begin() as db:
        op = registry.claim(db, **data)
        binding = dict(
            family_id="home",
            child_id="child",
            actor_id="one",
            resource_id="progress",
            operation_row_id=op.row_id,
            selection_id="choice",
        )
        with pytest.raises(NotFoundError):
            registry.selection_scope(db, **binding)
        registry.advance(
            db, op, state="committed", status=201, response={"selection_id": "choice", "count": 12}
        )
        assert registry.selection_scope(db, **binding) == scope
        for key, value in binding.items():
            with pytest.raises(NotFoundError):
                registry.selection_scope(db, **(binding | {key: value.upper()}))
        with pytest.raises(NotFoundError):
            Operations({"confirmBackfill"}).selection_scope(db, **binding)
        db.execute(
            text("UPDATE edu_operations SET request_digest=:bad WHERE id=:rid"),
            {"bad": "0" * 64, "rid": op.row_id},
        )
        with pytest.raises(RuntimeError, match="request digest"):
            registry.selection_scope(db, **binding)
