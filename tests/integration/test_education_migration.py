"""Rehearse Education expansion offline on disposable state with retained old inputs."""

from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from push_kids.platform.database import Base


def test_expand_preserves_legacy_and_refuses_live_reversal(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'education.db'}"
    monkeypatch.setenv("PUSH_KIDS_DATABASE_URL", url)
    cfg = Config()
    cfg.set_main_option("script_location", str(Path(__file__).parents[2] / "apps/api/migrations"))
    command.upgrade(cfg, "20261212_0035")
    engine = sa.create_engine(url)
    with engine.begin() as conn:
        conn.exec_driver_sql("PRAGMA foreign_keys=ON")
        conn.exec_driver_sql(
            "INSERT INTO children (id,family_id,name,daily_budget_minutes,active,deleting,"
            "created_at) VALUES ('c','f','synthetic',10,1,0,CURRENT_TIMESTAMP)"
        )
        conn.exec_driver_sql(
            "INSERT INTO learning_submissions(id,family_id,child_id,occurred_at,source,state,"
            "created_at,updated_at,intake_kind) VALUES ('b','f','c',CURRENT_TIMESTAMP,'manual',"
            "'queued',CURRENT_TIMESTAMP,CURRENT_TIMESTAMP,'mistake')"
        )
        conn.exec_driver_sql(
            "INSERT INTO mistake_inputs (id,subject_id,actor_id,expected_count,revision,phase,"
            "selection_json,result_json,family_id,child_id,created_at) VALUES "
            "('b','old','actor',1,1,'processing','{}','{}','f','c',CURRENT_TIMESTAMP)"
        )
    command.upgrade(cfg, "head")
    with engine.begin() as conn:
        tables = {t for t in sa.inspect(conn).get_table_names() if t.startswith("edu_")}
        assert tables and tables == {t for t in Base.metadata.tables if t.startswith("edu_")}
        assert conn.exec_driver_sql(
            "SELECT subject_id,contract_version FROM mistake_inputs"
        ).one() == ("old", None)
        assert not conn.exec_driver_sql("PRAGMA foreign_key_check").all()
    command.downgrade(cfg, "20261212_0035")
    assert "contract_version" not in {
        c["name"] for c in sa.inspect(engine).get_columns("mistake_inputs")
    }
    command.upgrade(cfg, "head")
    with engine.begin() as conn:
        conn.exec_driver_sql("UPDATE mistake_inputs SET contract_version='edu.2', subject_id=NULL")
    with pytest.raises(RuntimeError, match="Cannot discard"):
        command.downgrade(cfg, "20261212_0035")
    with engine.connect() as conn:
        assert (
            conn.exec_driver_sql("SELECT contract_version FROM mistake_inputs").scalar() == "edu.2"
        )
        assert sa.inspect(conn).has_table("edu_operations")
        assert (
            conn.exec_driver_sql("SELECT version_num FROM alembic_version").scalar()
            == "20261212_0037"
        )
        assert "cancel_revision" in {c["name"] for c in sa.inspect(conn).get_columns("edu_inputs")}
    engine.dispose()


def test_sqlite_detects_partial_education_schema(tmp_path):
    from push_kids.platform.config import Settings
    from push_kids.platform.database import Database

    database = Database(Settings(PUSH_KIDS_DATABASE_URL=f"sqlite:///{tmp_path / 'partial.db'}"))
    try:
        database.create_schema()
        with database.session_factory() as db:
            assert db.info["education_schema_ready"] is True
        with database.engine.begin() as conn:
            conn.exec_driver_sql("DROP INDEX ix_edu_operations_actor")
        with pytest.raises(RuntimeError, match="Education"):
            database.create_schema()
    finally:
        database.engine.dispose()


@pytest.mark.parametrize("name", ["absent.db", "missing/absent.db", "existing.db"])
def test_schema_recheck_preflight_never_creates_sqlite(tmp_path, monkeypatch, name):
    from push_kids.platform.config import Settings
    from push_kids.platform.database import Database

    monkeypatch.chdir(tmp_path)
    path = tmp_path / name
    if name == "existing.db":
        path.touch()
    database = Database(
        Settings(PUSH_KIDS_ENV="test", PUSH_KIDS_DATABASE_URL="sqlite:///./" + name)
    )
    try:
        with pytest.raises(RuntimeError, match="schema") as error:
            database.create_schema(verify_only=True)
        assert name not in str(error.value)
        assert not (tmp_path / "missing").exists()
        assert path.exists() == (name == "existing.db")
        if path.exists():
            assert path.stat().st_size == 0
    finally:
        database.engine.dispose()


@pytest.mark.parametrize("tool", ["empty", "knowledge", "review"])
def test_schema_recheck_existing_maintenance_preflight_is_read_only(tmp_path, monkeypatch, tool):
    import sys
    from types import SimpleNamespace

    from push_kids.platform.config import Settings
    from push_kids.platform.database import Database

    from tools import rebuild_historical_review_materials as review
    from tools import repair_empty_analysis_proposals as empty
    from tools import repair_historical_knowledge as knowledge

    url = f"sqlite:///{tmp_path / 'synthetic.db'}"
    fixture = Database(Settings(PUSH_KIDS_ENV="test", PUSH_KIDS_DATABASE_URL=url))
    fixture.create_schema()
    fixture.engine.dispose()
    active = Database(Settings(PUSH_KIDS_ENV="test", PUSH_KIDS_DATABASE_URL=url))
    statements = []

    def capture(conn, cursor, sql, *args):
        statements.append(sql.strip().split()[0].upper())

    sa.event.listen(active.engine, "before_cursor_execute", capture)
    monkeypatch.setattr(sys, "argv", ["synthetic-test"])
    called = []

    def observe(db):
        assert db.info["education_schema_ready"] is True
        assert db.scalar(sa.text("SELECT 1")) == 1
        called.append(True)

    if tool == "empty":
        monkeypatch.setattr(empty, "Settings", lambda: None)
        monkeypatch.setattr(empty, "Database", lambda _: active)
        monkeypatch.setattr(
            empty.LearningService,
            "repair_empty_pending_analysis",
            lambda db, **kwargs: observe(db) or [],
        )
        invoke = empty.main
    elif tool == "knowledge":
        monkeypatch.setattr(knowledge, "_database", lambda _: active)
        monkeypatch.setattr(knowledge, "_plan", lambda db: (observe(db) or [], 0))
        monkeypatch.setattr(knowledge, "_fact_counts", lambda db: {})
        invoke = knowledge.main
    else:
        monkeypatch.setenv("PUSH_KIDS_HISTORICAL_DATABASE_URL", url)
        monkeypatch.setattr(review, "Settings", lambda **kwargs: None)
        monkeypatch.setattr(review, "Database", lambda _: active)
        monkeypatch.setattr(review, "arguments", lambda: SimpleNamespace(action="scan"))

        def synthetic(args, database):
            with database.session_factory() as db:
                observe(db)
            return {}

        monkeypatch.setattr(review, "run", synthetic)
        invoke = review.main
    try:
        invoke()
        assert called == [True]
        assert set(statements) <= {"PRAGMA", "SELECT"}
        with active.engine.begin() as conn:
            conn.exec_driver_sql("DROP TABLE edu_operation_parts")
        statements.clear()
        with pytest.raises((RuntimeError, SystemExit)):
            invoke()
        assert called == [True] and set(statements) <= {"PRAGMA", "SELECT"}
        assert not sa.inspect(active.engine).has_table("edu_operation_parts")
    finally:
        active.engine.dispose()


def test_schema_recheck_exact_legacy_is_sticky_until_restart(deletion_app):
    from push_kids.mistakes.models import MistakeInput
    from push_kids.platform.config import Settings
    from push_kids.platform.database import Database

    original = deletion_app.state.database
    if original.engine.dialect.name != "mysql":
        pytest.skip("only MySQL supports runtime on verified 0035")
    cfg = Config()
    cfg.set_main_option("script_location", str(Path(__file__).parents[2] / "apps/api/migrations"))
    command.downgrade(cfg, "20261212_0035")
    database = Database(
        Settings(
            PUSH_KIDS_ENV="test",
            PUSH_KIDS_DATABASE_URL=original.engine.url.render_as_string(hide_password=False),
        )
    )
    try:
        database.verify_cloud_schema()
        with database.session_factory() as old:
            assert old.info["education_schema_ready"] is False
            database.verify_cloud_schema()
            statements = []

            def observe(conn, cursor, statement, *args):
                statements.append(statement.lower())

            sa.event.listen(database.engine, "before_cursor_execute", observe)
            try:
                assert old.scalar(sa.select(MistakeInput).limit(1)) is None
                old.commit()
                assert statements and all(
                    "edu_" not in s and "contract_version" not in s for s in statements
                )
            finally:
                sa.event.remove(database.engine, "before_cursor_execute", observe)
            command.upgrade(cfg, "head")
            with pytest.raises(RuntimeError, match="restart"):
                database.verify_cloud_schema()
            with pytest.raises(RuntimeError, match="schema"):
                old.scalar(sa.text("SELECT 1"))
        with database.session_factory() as new, pytest.raises(RuntimeError, match="schema"):
            new.scalar(sa.text("SELECT 1"))
        original.verify_cloud_schema()
        with original.session_factory() as current:
            assert current.info["education_schema_ready"] is True
            assert current.scalar(sa.text("SELECT 1")) == 1
    finally:
        database.engine.dispose()


def test_schema_recheck_first_verification_blocks_business_sessions(app):
    database = app.state.database
    with pytest.raises(RuntimeError, match="schema"):
        database.check_ready()
    with database.session_factory() as before:
        with pytest.raises(RuntimeError, match="schema"):
            before.scalar(sa.text("SELECT 1"))
        database.create_schema()
        with pytest.raises(RuntimeError, match="schema"):
            before.scalar(sa.text("SELECT 1"))
        with database.session_factory() as current:
            assert current.scalar(sa.text("SELECT 1")) == 1
        database.check_ready()


@pytest.mark.parametrize("value", [None, "NULL", "'NULL'", "'edu.2'", "''"])
def test_schema_recheck_default_of_legacy_input(deletion_app, family_headers, value):
    from fastapi.testclient import TestClient

    from tests.integration.test_mistake_notebook import command as headers
    from tests.integration.test_mistake_notebook import subject

    app = deletion_app
    database = app.state.database
    if database.engine.dialect.name == "sqlite":
        database.create_schema()
    with database.engine.begin() as conn:
        if value is not None:
            if conn.dialect.name == "sqlite":
                conn.exec_driver_sql("ALTER TABLE mistake_inputs DROP COLUMN contract_version")
                conn.exec_driver_sql(
                    "ALTER TABLE mistake_inputs ADD COLUMN contract_version VARCHAR(12) DEFAULT "
                    + value
                )
            else:
                conn.exec_driver_sql(
                    "ALTER TABLE mistake_inputs MODIFY contract_version VARCHAR(12) NULL DEFAULT "
                    + value
                )
    if value not in (None, "NULL"):
        with pytest.raises(RuntimeError, match="Education"):
            database.create_schema()
        with database.engine.connect() as conn:
            assert conn.exec_driver_sql("SELECT count(*) FROM mistake_inputs").scalar_one() == 0
        return
    with TestClient(app) as client:
        child = client.post(
            "/api/v1/children",
            headers=family_headers,
            json={"name": "合成", "grade": "小学二年级", "daily_budget_minutes": 15},
        ).json()
        path = f"/api/v1/children/{child['id']}/mistake-inputs"
        body = {
            "expected_media_count": 1,
            "subject_id": subject(client, family_headers, child["id"]),
            "occurred_at": "2026-01-02T09:00:00+08:00",
        }
        first = client.post(path, headers=headers(family_headers), json=body)
        second = client.post(path, headers=headers(family_headers), json=body)
        assert first.status_code == second.status_code == 201
        assert first.json()["id"] == second.json()["id"]
        with database.engine.connect() as conn:
            assert conn.exec_driver_sql("SELECT contract_version FROM mistake_inputs").all() == [
                (None,)
            ]


def test_schema_recheck_rejects_other_generated_defaults(app):
    database = app.state.database
    database.create_schema()
    with database.engine.begin() as conn:
        conn.exec_driver_sql("ALTER TABLE edu_operations DROP COLUMN revision")
        conn.exec_driver_sql(
            "ALTER TABLE edu_operations ADD COLUMN revision INTEGER NOT NULL DEFAULT 42"
        )
    with pytest.raises(RuntimeError, match="Education"):
        database.create_schema()
    with pytest.raises(RuntimeError, match="schema"):
        database.check_ready()


def test_mysql_education_type_and_key_drift_reject_readiness(deletion_app):
    database = deletion_app.state.database
    if database.engine.dialect.name != "mysql":
        pytest.skip("MySQL dialect checks require an isolated MySQL instance")
    database.verify_cloud_schema()
    with database.engine.begin() as conn:
        conn.exec_driver_sql("ALTER TABLE edu_operations MODIFY revision TEXT NOT NULL")
    with pytest.raises(RuntimeError, match="Education column mismatch"):
        database.verify_cloud_schema()
    assert not database.session_factory.kw["info"]["education_schema_ready"]
    with database.engine.begin() as conn:
        conn.exec_driver_sql("ALTER TABLE edu_operations MODIFY revision INTEGER NOT NULL")
        conn.exec_driver_sql("CREATE UNIQUE INDEX ux_bad ON edu_operations(family_id,child_id)")
    with pytest.raises(RuntimeError, match="Education unique key mismatch"):
        database.verify_cloud_schema()
    with database.engine.begin() as conn:
        conn.exec_driver_sql("DROP INDEX ux_bad ON edu_operations")
        conn.exec_driver_sql("DROP INDEX ix_edu_operations_actor ON edu_operations")
        conn.exec_driver_sql(
            "CREATE INDEX ix_edu_operations_actor ON edu_operations"
            "(family_id(8), child_id, actor_id, created_at, id)"
        )
    with pytest.raises(RuntimeError, match="Education index options mismatch"):
        database.verify_cloud_schema()


@pytest.mark.parametrize(
    "fault",
    ["missing_parts", "revision_text", "extra_unique", "partial", "unique", "wrong_pk", "desc"],
)
def test_versioned_education_drift_stops_before_database_writes(tmp_path, monkeypatch, fault):
    from push_kids.platform.config import Settings
    from push_kids.platform.database import Database

    url = f"sqlite:///{tmp_path / 'drift.db'}"
    monkeypatch.setenv("PUSH_KIDS_DATABASE_URL", url)
    cfg = Config()
    cfg.set_main_option("script_location", str(Path(__file__).parents[2] / "apps/api/migrations"))
    command.upgrade(cfg, "head")
    database = Database(Settings(PUSH_KIDS_DATABASE_URL=url))
    try:
        database.create_schema()
        with database.engine.begin() as conn:
            execute = conn.exec_driver_sql
            if fault == "missing_parts":
                execute("DROP TABLE edu_operation_parts")
            elif fault == "revision_text":
                execute("ALTER TABLE edu_operations DROP COLUMN revision")
                execute("ALTER TABLE edu_operations ADD revision TEXT NOT NULL")
            elif fault == "extra_unique":
                execute("CREATE UNIQUE INDEX ux_bad ON edu_operations(family_id,child_id)")
            elif fault == "wrong_pk":
                ddl = (
                    execute(
                        "SELECT sql FROM sqlite_master WHERE tbl_name='edu_operations' "
                        "AND sql IS NOT NULL ORDER BY type DESC"
                    )
                    .scalars()
                    .all()
                )
                assert "PRIMARY KEY (id)" in ddl[0]
                execute("DROP TABLE edu_operations")
                execute(ddl[0].replace("PRIMARY KEY (id)", "PRIMARY KEY (id,actor_id)"))
                for statement in ddl[1:]:
                    execute(statement)
            else:
                execute("DROP INDEX ix_edu_operations_actor")
                unique = "UNIQUE" if fault == "unique" else ""
                direction = " DESC" if fault == "desc" else ""
                condition = " WHERE revision=1" if fault == "partial" else ""
                execute(
                    f"CREATE {unique} INDEX ix_edu_operations_actor ON edu_operations"
                    f"(family_id,child_id,actor_id,created_at,id{direction}){condition}"
                )
        writes = []

        @sa.event.listens_for(database.engine, "before_cursor_execute")
        def capture(conn, cursor, statement, parameters, context, many):
            if statement.split()[0].upper() in {
                "CREATE",
                "ALTER",
                "DROP",
                "INSERT",
                "UPDATE",
                "DELETE",
                "REPLACE",
            }:
                writes.append(statement.split()[0])

        with pytest.raises(RuntimeError, match="Education"):
            database.create_schema()
        assert writes == []
        assert database.session_factory.kw["info"]["education_schema_ready"] is None
        if fault == "missing_parts":
            assert not sa.inspect(database.engine).has_table("edu_operation_parts")
    finally:
        database.engine.dispose()


def test_clock_upgrade_and_index(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'clock.db'}"
    monkeypatch.setenv("PUSH_KIDS_DATABASE_URL", url)
    cfg = Config()
    cfg.set_main_option("script_location", str(Path(__file__).parents[2] / "apps/api/migrations"))
    command.upgrade(cfg, "20261212_0036")
    engine = sa.create_engine(url)
    assert "cancel_revision" not in {
        c["name"] for c in sa.inspect(engine).get_columns("edu_inputs")
    }
    command.upgrade(cfg, "head")
    with engine.begin() as conn:
        assert "cancel_revision" in {c["name"] for c in sa.inspect(conn).get_columns("edu_inputs")}
        assert any(
            i["column_names"]
            == ["family_id", "child_id", "actor_id", "command", "resource_id", "created_at", "id"]
            for i in sa.inspect(conn).get_indexes("edu_operations")
        )
    engine.dispose()


@pytest.fixture(params=("sqlite", "mysql57"))
def deletion_app(request, app, tmp_path, monkeypatch):
    import os

    if request.param == "sqlite":
        yield app
        return
    from sqlalchemy.engine import make_url

    from tests.integration.test_supersession_mysql import app as isolated_app

    url = os.environ.get("PUSH_KIDS_TEST_MYSQL_URL")
    if not url:
        pytest.skip("isolated MySQL5.7 not configured")
    assert make_url(url).host in {"localhost", "127.0.0.1"}
    yield from isolated_app.__wrapped__(tmp_path, monkeypatch)


def test_frozen_deletion_cleans_only_owned_education_rows(deletion_app, monkeypatch):
    from fastapi.testclient import TestClient
    from push_kids.material_analysis import service
    from push_kids.material_analysis.contracts import ActorScope
    from push_kids.notifications.service import NotificationsService
    from push_kids.persistence.education_operations import Operations
    from push_kids.persistence.models import (
        Child,
        DeletionRequest,
        FamilyMember,
        LearningSubmission,
    )
    from push_kids.platform.time import utcnow

    from tests.integration.test_data_deletion import _actor, _child, _family

    app = deletion_app
    worker = app.state.deletion_worker
    sessions = app.state.database.session_factory

    def make_available(request_id):
        # MySQL 5.7 rounds a fractional DATETIME to the next second on insert.
        with sessions.begin() as db:
            request = db.get(DeletionRequest, request_id)
            assert request.state == "queued" and request.attempts == 0
            request.available_at = utcnow().replace(microsecond=0)

    def seed(family, child):
        with sessions.begin() as db:
            member = db.scalar(sa.select(FamilyMember.id).where(FamilyMember.family_id == family))
            actor = ActorScope(family_id=family, child_id=child, actor_id=member)
            sub = LearningSubmission(
                family_id=family,
                child_id=child,
                intake_actor=member,
                occurred_at=utcnow().replace(microsecond=0),
                source="manual",
                state="queued",
            )
            db.add(sub)
            db.flush()
            service.begin_upload(
                db, actor, sub.id, expected_media_count=1, authorization="manual_confirm"
            )
            registry = Operations({"startLearning"})
            record = registry.claim(
                db,
                **actor.model_dump(),
                command="startLearning",
                operation_id="upload-" + child,
                resource_id=sub.id,
                method="POST",
                path=f"/api/v1/children/{child}/education/learning-batches",
                payload={"upload": 1},
            )
            registry.advance(db, record, state="committed", response={"batch_id": sub.id})

    def remains(ids):
        with sessions() as db:
            for name in ("edu_operations", "edu_operation_parts", "edu_inputs"):
                table = Base.metadata.tables[name]
                assert set(db.scalars(sa.select(table.c.child_id))) == set(ids), name

    with TestClient(app) as client:
        manager = "education-manager"
        family = _family(client, manager, "合成家庭")["family"]["id"]
        other = _family(client, "education-other")["family"]["id"]
        a = _child(client, manager, "甲")["id"]
        b = _child(client, manager, "乙")["id"]
        c = _child(client, "education-other", "丙")["id"]
        seed(family, a)
        seed(family, b)
        seed(other, c)
        remains([a, b, c])
        accepted = client.post(
            f"/api/v1/children/{a}/deletion-requests",
            headers=_actor(manager, "delete-edu-1"),
            json={"confirmation_name": "甲"},
        )
        assert accepted.status_code == 202
        request_id = accepted.json()["id"]
        make_available(request_id)

        def interrupt(*args):
            raise sa.exc.SQLAlchemyError("synthetic failure after Education cleanup")

        with monkeypatch.context() as m:
            m.setattr(NotificationsService, "purge_data", interrupt)
            with pytest.raises(sa.exc.SQLAlchemyError, match="synthetic failure"):
                worker.process_one()
        remains([a, b, c])
        with sessions.begin() as db:
            request = db.get(DeletionRequest, request_id)
            assert request.state == "queued" and db.get(Child, a).deleting
            request.available_at = utcnow().replace(microsecond=0)
        assert worker.process_one()
        remains([b, c])
        accepted = client.post(
            "/api/v1/families/current/deletion-requests",
            headers=_actor(manager, "delete-edu-2"),
            json={"confirmation_name": "合成家庭"},
        )
        assert accepted.status_code == 202
        make_available(accepted.json()["id"])
        assert worker.process_one()
        remains([c])
        with sessions() as db:
            assert db.get(Child, a) is None and db.get(Child, b) is None
            assert db.get(Child, c).family_id == other


def test_readiness_rejects_drifted_clock_before_new_requests(tmp_path):
    from push_kids.platform.config import Settings
    from push_kids.platform.database import Database

    database = Database(Settings(PUSH_KIDS_DATABASE_URL=f"sqlite:///{tmp_path / 'bad-clock.db'}"))
    try:
        database.create_schema()
        with database.engine.begin() as conn:
            conn.exec_driver_sql("ALTER TABLE edu_inputs DROP COLUMN cancel_revision")
            conn.exec_driver_sql(
                "ALTER TABLE edu_inputs ADD cancel_revision TEXT NOT NULL DEFAULT 0"
            )
        with pytest.raises(RuntimeError, match="Education"):
            database.create_schema()
    finally:
        database.engine.dispose()
