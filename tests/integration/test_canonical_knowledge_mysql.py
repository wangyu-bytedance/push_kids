"""Canonical migration and textbook context on an isolated real MySQL 5.7 server."""

import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from time import monotonic, sleep
from uuid import uuid4

import pytest
from alembic import command
from push_kids.children.curriculum_models import CurriculumPreference
from push_kids.persistence.models import KnowledgeItem
from push_kids.platform.database import Database
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.engine import make_url

from tests.integration import test_canonical_deletion as private_deletion
from tests.integration.test_automatic_intake import (
    test_explicit_intent_only as automatic_intent_case,
)
from tests.integration.test_automatic_intake import (
    test_receipt_replay_and_occurrence as automatic_replay_case,
)
from tests.integration.test_canonical_deletion import (
    test_child_deletion_minimizes_only_attributed_unshared_private_catalog as child_deletion_case,
)
from tests.integration.test_canonical_knowledge_migration import (
    CURRENT,
    PREVIOUS,
    _existing_history,
    _existing_knowledge,
)
from tests.integration.test_canonical_knowledge_migration import (
    test_distinct_canonical_meanings_can_share_a_display_name as same_name_case,
)
from tests.integration.test_curriculum_preferences import (
    _subject,
)
from tests.integration.test_curriculum_preferences import (
    test_curriculum_preferences_versioned_partial_update_and_replay as preference_case,
)
from tests.integration.test_notification_migration import _config, _seed
from tests.integration.test_supersession_mysql import app as mysql_app

pytestmark = pytest.mark.skipif(
    not os.getenv("PUSH_KIDS_TEST_MYSQL_URL"), reason="isolated MySQL5.7 not configured"
)


@pytest.fixture
def app(tmp_path, monkeypatch):
    yield from mysql_app.__wrapped__(tmp_path, monkeypatch)


def test_mysql_canonical_schema_and_textbook_replay(app, client, child, family_headers):
    preference_case(app, client, child, family_headers)
    with app.state.database.engine.connect() as db:
        assert str(db.scalar(text("SELECT VERSION()"))).startswith("5.7.")
        assert (
            db.scalar(text("SELECT version_num FROM alembic_version"))
            == Database.expected_cloud_revision
        )
        schema = inspect(db)
        identity = next(
            col for col in schema.get_columns("knowledge_items") if col["name"] == "identity_key"
        )
        assert not identity["nullable"]
        assert "uq_knowledge_canonical_identity" in {
            item["name"] for item in schema.get_unique_constraints("knowledge_items")
        }
    app.state.database.verify_cloud_schema(verify_triggers=True)


def test_mysql_concurrent_textbook_version_has_one_winner(app, client, child, family_headers):
    subject = _subject(app, child)
    url = f"/api/v1/children/{child['id']}/curriculum-preferences"
    barrier = Barrier(2)

    def save(edition):
        barrier.wait(timeout=10)
        response = client.put(
            url,
            headers={**family_headers, "Idempotency-Key": f"edition-{edition}"},
            json={"subject_id": subject, "expected_revision": 0, "edition": edition},
        )
        return response.status_code

    with ThreadPoolExecutor(max_workers=2) as workers:
        assert sorted(workers.map(save, ["2024", "2025"])) == [200, 409]
    saved = client.get(url, headers=family_headers).json()
    assert saved["revision"] == 1
    with app.state.database.session_factory() as db:
        assert len(list(db.scalars(select(CurriculumPreference)))) == 1


def test_mysql_private_candidate_lookup_at_scale(app, child):
    from tests.integration.test_knowledge_catalog import (
        test_private_candidate_lookup_at_fifty_thousand_rows,
    )

    test_private_candidate_lookup_at_fifty_thousand_rows(app, child)


def test_mysql_identity_lookup_uses_scope_unique_index(app, child, family_headers):
    subject = _subject(app, child)
    family = family_headers["X-Family-ID"]
    with app.state.database.session_factory() as db:
        row = KnowledgeItem(
            family_id=family,
            child_id=child["id"],
            subject_id=subject,
            name="测试知识",
            normalized_name="测试知识",
            identity_key="cn:fixture",
        )
        db.add(row)
        # A one-row table makes all tenant-leading indexes equally selective.
        # Keep EXPLAIN honest by exercising a populated, single-child catalogue.
        for start in range(0, 50000, 500):
            db.execute(
                KnowledgeItem.__table__.insert(),
                [
                    dict(
                        id=f"fixture-{i}",
                        family_id=family,
                        child_id=child["id"],
                        subject_id=subject,
                        name=f"概念{i}",
                        normalized_name=f"概念{i}",
                        identity_key=f"legacy:fixture-{i}",
                    )
                    for i in range(start, start + 500)
                ],
            )
        db.commit()
        assert row.identity_key == "cn:fixture"
        plan = (
            db.execute(
                text(
                    "EXPLAIN SELECT id FROM knowledge_items WHERE family_id=:family "
                    "AND child_id=:child AND subject_id=:subject AND identity_key=:identity"
                ),
                {
                    "family": family,
                    "child": child["id"],
                    "subject": subject,
                    "identity": "cn:fixture",
                },
            )
            .mappings()
            .one()
        )
        assert plan["key"] == "uq_knowledge_canonical_identity"
        assert plan["type"] == "const"
        lookup = (
            db.execute(
                text(
                    "EXPLAIN SELECT id FROM knowledge_items WHERE family_id=:family "
                    "AND child_id=:child AND subject_id=:subject AND normalized_name='测试知识' "
                    "AND category='知识点'"
                ),
                {"family": family, "child": child["id"], "subject": subject},
            )
            .mappings()
            .one()
        )
        assert lookup["key"] == "ix_knowledge_legacy_lookup"


@pytest.fixture
def migration_engine(monkeypatch):
    # Start at the historical version. A later, unrelated migration may forbid
    # downgrade, and a newer table layout cannot represent this fixture.
    root = make_url(os.environ["PUSH_KIDS_TEST_MYSQL_URL"])
    name = "intake_migration_" + uuid4().hex[:12]
    server = create_engine(root.set(database=None))
    with server.begin() as db:
        db.exec_driver_sql(f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4")
    url = root.set(database=name)
    engine = create_engine(url)
    try:
        monkeypatch.setenv("PUSH_KIDS_DATABASE_URL", url.render_as_string(hide_password=False))
        yield engine
    finally:
        engine.dispose()
        with server.begin() as db:
            db.exec_driver_sql(f"DROP DATABASE `{name}`")
        server.dispose()


def test_mysql_existing_schema_upgrade_preserves_data_and_triggers(migration_engine):
    engine = migration_engine
    url = engine.url.render_as_string(hide_password=False)
    config = _config(url.replace("%", "%%"))
    command.upgrade(config, PREVIOUS)
    _seed(url)
    with engine.begin() as db:
        _existing_knowledge(db)
        _existing_history(db)
        before = set(db.execute(text("SHOW TRIGGERS")).tuples())
        historical = _mysql_history_snapshot(db)
    command.upgrade(config, CURRENT)
    with engine.connect() as db:
        assert db.scalar(text("SELECT version_num FROM alembic_version")) == CURRENT
        assert db.execute(
            text("SELECT id,name,identity_key,observed_scope_revision FROM knowledge_items")
        ).one() == ("existing", "分合", "legacy:existing", 0)
        assert set(db.execute(text("SHOW TRIGGERS")).tuples()) == before
        assert _mysql_history_snapshot(db) == historical
        constraints = {
            item["name"] for item in inspect(db).get_unique_constraints("knowledge_items")
        }
        assert "uq_knowledge_identity" not in constraints
    # No new facts in this isolated case. Verify 0032's rollback without
    # attempting a downgrade of any later revision.
    command.downgrade(config, PREVIOUS)
    with engine.connect() as db:
        assert _mysql_history_snapshot(db) == historical
        assert "identity_key" not in {c["name"] for c in inspect(db).get_columns("knowledge_items")}
    command.upgrade(config, "head")
    with engine.connect() as db:
        assert (
            db.scalar(text("SELECT version_num FROM alembic_version"))
            == Database.expected_cloud_revision
        )
        assert db.scalar(text("SELECT identity_key FROM knowledge_items")) == "legacy:existing"


def _mysql_history_snapshot(db):
    return {
        table: db.exec_driver_sql(f"SELECT * FROM {table}").all()
        for table in (
            "learning_submissions",
            "learning_records",
            "knowledge_occurrences",
            "review_items",
            "migration_sentinel",
        )
    }


def test_mysql_same_name_different_private_meanings(app, child):
    same_name_case(app, child)


def test_mysql_private_word_senses_via_api(app, client, child, family_headers):
    from tests.integration.test_intake_guards import (
        test_private_word_meanings_share_title_but_not_identity,
    )

    test_private_word_meanings_share_title_but_not_identity(client, app, family_headers, child)


def test_mysql_automatic_intent_guard(app, client, child, family_headers):
    automatic_intent_case(client, app, family_headers, child)


def _poll_due_job(worker, monkeypatch):
    # MySQL DATETIME rounds to second precision; a just-created queue row may
    # become eligible at the next second. Exercise the real lease/save path.
    process = worker.process_one

    def eligible_job():
        deadline = monotonic() + 3
        while True:
            if process():
                return True
            if monotonic() >= deadline:
                return False
            sleep(0.1)

    monkeypatch.setattr(worker, "process_one", eligible_job)


def test_mysql_automatic_receipt_replay(app, client, child, family_headers, monkeypatch):
    _poll_due_job(app.state.worker, monkeypatch)
    automatic_replay_case(client, app, family_headers, child)


def test_mysql_private_child_catalog_deletion(app, client, monkeypatch):
    _poll_due_job(app.state.deletion_worker, monkeypatch)
    child_deletion_case(app, client)


def test_mysql_private_family_catalog_deletion(app, client, monkeypatch):
    _poll_due_job(app.state.deletion_worker, monkeypatch)
    private_deletion.test_family_deletion_removes_all_private_catalog_preserves_other_family_and_public(
        app, client
    )
