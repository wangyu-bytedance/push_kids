from pathlib import Path

import pytest
from alembic import command
from push_kids.persistence.models import (
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    ReviewItem,
)
from push_kids.platform.config import Settings
from push_kids.platform.database import Database
from push_kids.platform.time import utcnow
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from tests.integration.test_notification_migration import _config, _seed

PREVIOUS = "20261206_0031"
CURRENT = "20261212_0032"
NEW_TABLES = {
    "curriculum_preferences",
    "curriculum_preference_requests",
    "knowledge_concept_definitions",
    "knowledge_concept_aliases",
    "knowledge_exam_point_definitions",
    "knowledge_observed_points",
    "knowledge_observed_evidence",
    "knowledge_legacy_exam_point_links",
    "learning_intents",
    "learning_intake_requests",
    "learning_resolution_slots",
    "learning_commit_receipts",
}


def _existing_knowledge(connection):
    connection.execute(
        text("""
        INSERT INTO subjects(id,family_id,child_id,name,kind,color,active,is_custom,created_at)
        VALUES ('math','family-1','child-1','数学','learning','#39847A',1,0,CURRENT_TIMESTAMP)
    """)
    )
    connection.execute(
        text("""
        INSERT INTO knowledge_items
        (id,family_id,child_id,subject_id,name,normalized_name,category,review_method,
         estimated_minutes,created_at)
        VALUES ('existing','family-1','child-1','math','分合','分合','concept',
                '口头回顾',5,CURRENT_TIMESTAMP)
    """)
    )


@pytest.mark.parametrize("existing", [False, True])
def test_canonical_migration_preserves_old_identity_and_adds_nonnull_unique(
    tmp_path: Path, monkeypatch, existing
):
    url = f"sqlite:///{tmp_path / 'canonical.db'}"
    monkeypatch.setenv("PUSH_KIDS_DATABASE_URL", url)
    config = _config(url)
    command.upgrade(config, PREVIOUS)
    engine = create_engine(url)
    assert "identity_key" not in {c["name"] for c in inspect(engine).get_columns("knowledge_items")}
    if existing:
        _seed(url)
        with engine.begin() as connection:
            _existing_knowledge(connection)
    command.upgrade(config, CURRENT)
    inspector = inspect(engine)
    assert set(inspector.get_table_names()) >= NEW_TABLES
    identity = next(
        c for c in inspector.get_columns("knowledge_items") if c["name"] == "identity_key"
    )
    assert identity["nullable"] is False
    constraints = {c["name"] for c in inspector.get_unique_constraints("knowledge_items")}
    assert "uq_knowledge_canonical_identity" in constraints
    assert "uq_knowledge_identity" not in constraints
    lookup = next(
        i
        for i in inspector.get_indexes("knowledge_items")
        if i["name"] == "ix_knowledge_legacy_lookup"
    )
    assert not lookup["unique"]
    if existing:
        with engine.connect() as connection:
            assert connection.execute(
                text("SELECT id,name,identity_key FROM knowledge_items")
            ).one() == ("existing", "分合", "legacy:existing")
        with Session(engine) as db:
            db.add(
                KnowledgeItem(
                    id="new-legacy",
                    family_id="family-1",
                    child_id="child-1",
                    subject_id="math",
                    name="加法",
                    normalized_name="加法",
                    category="concept",
                    estimated_minutes=5,
                )
            )
            db.commit()
            assert db.get(KnowledgeItem, "new-legacy").identity_key == "legacy:new-legacy"
    command.downgrade(config, PREVIOUS)
    assert not NEW_TABLES & set(inspect(engine).get_table_names())
    assert "identity_key" not in {c["name"] for c in inspect(engine).get_columns("knowledge_items")}
    command.upgrade(config, CURRENT)
    engine.dispose()


def test_canonical_migration_refuses_discarding_formal_identity(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'canonical-used.db'}"
    monkeypatch.setenv("PUSH_KIDS_DATABASE_URL", url)
    config = _config(url)
    command.upgrade(config, PREVIOUS)
    _seed(url)
    engine = create_engine(url)
    with engine.begin() as connection:
        _existing_knowledge(connection)
    command.upgrade(config, CURRENT)
    with engine.begin() as connection:
        connection.execute(text("UPDATE knowledge_items SET identity_key='cn:confirmed'"))
    with pytest.raises(RuntimeError, match="Cannot remove canonical"):
        command.downgrade(config, PREVIOUS)
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT identity_key FROM knowledge_items")) == "cn:confirmed"
    engine.dispose()


def _start_historical_fixture(path: Path, versioned: bool) -> Database:
    url = f"sqlite:///{path}"
    database = Database(Settings(PUSH_KIDS_DATABASE_URL=url))
    if versioned:
        # Compare the entire old database, including history, triggers and constraints.
        before = path.read_bytes()
        with pytest.raises(RuntimeError, match="explicit migration"):
            database.create_schema()
        database.engine.dispose()
        assert path.read_bytes() == before
        command.upgrade(_config(url), CURRENT)
        command.upgrade(_config(url), "head")
    else:
        # Only this independent synthetic fixture models a pre-Alembic local file.
        with database.engine.begin() as connection:
            connection.exec_driver_sql("DROP TABLE alembic_version")
    database.create_schema()
    database.create_schema()
    if versioned:
        with database.engine.connect() as connection:
            assert (
                connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one()
                == Database.expected_cloud_revision
            )
    return database


@pytest.mark.parametrize("versioned", [True, False])
def test_old_local_database_upgrades_identity_once(tmp_path, monkeypatch, versioned):
    path = tmp_path / "local-old.db"
    url = f"sqlite:///{path}"
    monkeypatch.setenv("PUSH_KIDS_DATABASE_URL", url)
    command.upgrade(_config(url), PREVIOUS)
    _seed(url)
    engine = create_engine(url)
    with engine.begin() as connection:
        _existing_knowledge(connection)
    engine.dispose()
    database = _start_historical_fixture(path, versioned)
    with database.engine.connect() as connection:
        assert (
            connection.scalar(text("SELECT identity_key FROM knowledge_items")) == "legacy:existing"
        )
        assert connection.scalar(text("SELECT curriculum_revision FROM children")) == 0
    database.engine.dispose()


def test_distinct_canonical_meanings_can_share_a_display_name(app, child):
    from push_kids.knowledge.catalog_contracts import EvidenceFragment, IdentityTarget
    from push_kids.knowledge.catalog_repository import register_private_definition

    from tests.integration.test_knowledge_catalog import catalogue_scope

    with app.state.database.session_factory() as db:
        scope = catalogue_scope(db, child["id"], subject_name="英语")
        identities = []
        for boundary in ("金融机构", "河流岸边"):
            target = IdentityTarget(
                kind="concept",
                structured_identity={"concept_code": "bank", "boundary": boundary},
                evidence=(EvidenceFragment(key=boundary, source="parent_text", detail=boundary),),
            )
            resolved = register_private_definition(
                db, scope, target, name="bank", confirmed=True, independent_from=boundary
            )
            identities.append(resolved.identity_key)
            db.add(
                KnowledgeItem(
                    family_id=scope.family_id,
                    child_id=scope.child_id,
                    subject_id=scope.subject_id,
                    name="bank",
                    normalized_name="bank",
                    category="concept",
                    identity_key=resolved.identity_key,
                )
            )
            db.flush()
        assert len(set(identities)) == 2
        db.commit()
        assert (
            db.execute(text("SELECT COUNT(*) FROM knowledge_items WHERE name='bank'")).scalar() == 2
        )
        db.add(
            KnowledgeItem(
                family_id=scope.family_id,
                child_id=scope.child_id,
                subject_id=scope.subject_id,
                name="another spelling",
                normalized_name="another spelling",
                category="concept",
                identity_key=identities[0],
            )
        )
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()


def _existing_history(connection):
    now = utcnow()
    # Historical databases predate new routing columns. ORM defaults from a
    # newer head must never get sent to a 0031 fixture.
    submission_id = "history-submission"
    connection.execute(
        text(
            "INSERT INTO learning_submissions "
            "(id,family_id,child_id,occurred_at,source,state,created_at,updated_at) "
            "VALUES (:id,'family-1','child-1',:now,'manual','confirmed',:now,:now)"
        ),
        {"id": submission_id, "now": now},
    )
    with Session(bind=connection) as db:
        record = LearningRecord(
            id="history-record",
            family_id="family-1",
            child_id="child-1",
            subject_id="math",
            submission_id=submission_id,
            occurred_at=now,
            summary="历史内容",
            source="manual",
        )
        db.add(record)
        db.flush()
        db.add(
            KnowledgeOccurrence(
                id="history-occurrence",
                family_id="family-1",
                knowledge_item_id="existing",
                learning_record_id=record.id,
                occurred_at=now,
            )
        )
        db.add(
            ReviewItem(
                id="history-review",
                family_id="family-1",
                child_id="child-1",
                knowledge_item_id="existing",
                source_submission_id=submission_id,
                due_date=now.date(),
            )
        )
        db.flush()
    connection.exec_driver_sql(
        "CREATE TABLE migration_sentinel (id INTEGER PRIMARY KEY, knowledge_id VARCHAR(36), "
        "payload TEXT NOT NULL, FOREIGN KEY(knowledge_id) REFERENCES knowledge_items(id) "
        "ON DELETE CASCADE)"
    )
    connection.exec_driver_sql("INSERT INTO migration_sentinel VALUES(1,'existing','keep me')")
    connection.exec_driver_sql("CREATE TABLE migration_audit (knowledge_id VARCHAR(36),name TEXT)")
    if connection.dialect.name == "mysql":
        connection.exec_driver_sql(
            "CREATE TRIGGER migration_knowledge_audit AFTER UPDATE ON knowledge_items "
            "FOR EACH ROW INSERT INTO migration_audit VALUES(NEW.id,NEW.name)"
        )
    else:
        connection.exec_driver_sql(
            "CREATE TRIGGER migration_knowledge_audit AFTER UPDATE OF name ON knowledge_items "
            "BEGIN INSERT INTO migration_audit VALUES(NEW.id,NEW.name); END"
        )


@pytest.mark.parametrize("startup,versioned", [(False, True), (True, True), (True, False)])
def test_original_sqlite_upgrade_preserves_triggers_foreign_keys_and_history(
    tmp_path, monkeypatch, startup, versioned
):
    path = tmp_path / "historical.db"
    url = f"sqlite:///{path}"
    monkeypatch.setenv("PUSH_KIDS_DATABASE_URL", url)
    config = _config(url)
    command.upgrade(config, PREVIOUS)
    _seed(url)
    engine = create_engine(url)
    historical = (
        "learning_submissions",
        "learning_records",
        "knowledge_occurrences",
        "review_items",
        "migration_sentinel",
    )
    with engine.begin() as connection:
        _existing_knowledge(connection)
        _existing_history(connection)
        original_columns = {
            table: ",".join(col["name"] for col in inspect(connection).get_columns(table))
            for table in historical
        }

        def historical_values(db):
            return {
                table: db.exec_driver_sql(f"SELECT {columns} FROM {table}").all()
                for table, columns in original_columns.items()
            }

        before = historical_values(connection)
        triggers = dict(
            connection.exec_driver_sql(
                "SELECT name,sql FROM sqlite_master WHERE type='trigger'"
            ).all()
        )
        foreign_keys = inspect(connection).get_foreign_keys("knowledge_items")
    engine.dispose()
    if startup:
        database = _start_historical_fixture(path, versioned)
        engine = database.engine
    else:
        command.upgrade(config, CURRENT)
        engine = Database(Settings(PUSH_KIDS_DATABASE_URL=url)).engine
    with engine.begin() as connection:
        assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
        assert not connection.exec_driver_sql("PRAGMA foreign_key_check").all()
        assert historical_values(connection) == before
        after = dict(
            connection.exec_driver_sql(
                "SELECT name,sql FROM sqlite_master WHERE type='trigger'"
            ).all()
        )
        assert triggers.keys() <= after.keys()
        assert after["migration_knowledge_audit"] == triggers["migration_knowledge_audit"]
        if not startup:
            assert after == triggers

        # SQLite reflection can reorder unnamed constraints after a table rebuild.
        def foreign_key_order(item):
            return (item["constrained_columns"], item["referred_table"])

        assert sorted(
            inspect(connection).get_foreign_keys("knowledge_items"), key=foreign_key_order
        ) == sorted(foreign_keys, key=foreign_key_order)
        connection.execute(
            text("UPDATE knowledge_items SET name='历史名称保留' WHERE id='existing'")
        )
        assert connection.exec_driver_sql("SELECT * FROM migration_audit").one() == (
            "existing",
            "历史名称保留",
        )
        for identity in ("cn:financial", "cn:river"):
            connection.execute(
                text(
                    "INSERT INTO knowledge_items(id,family_id,child_id,subject_id,name,"
                    "normalized_name,category,review_method,estimated_minutes,created_at,"
                    "identity_key) VALUES(:identity,'family-1',"
                    "'child-1','math','bank','bank','concept','口头回顾',5,CURRENT_TIMESTAMP,:identity)"
                ),
                {"identity": identity},
            )
        # SQLite uses an autoindex for table-owned UNIQUE constraints.
        canonical_index = next(
            name
            for _, name, unique, *_ in connection.exec_driver_sql(
                "PRAGMA index_list(knowledge_items)"
            )
            if unique
            and [row[2] for row in connection.exec_driver_sql(f'PRAGMA index_info("{name}")')]
            == ["family_id", "child_id", "subject_id", "identity_key"]
        )
        for predicate, index in (
            ("identity_key='cn:financial'", canonical_index),
            ("normalized_name='bank' AND category='concept'", "ix_knowledge_legacy_lookup"),
        ):
            plan = connection.exec_driver_sql(
                "EXPLAIN QUERY PLAN SELECT id FROM knowledge_items WHERE family_id='family-1' "
                "AND child_id='child-1' AND subject_id='math' AND " + predicate
            ).all()
            assert index in str(plan)
    with engine.begin() as connection, pytest.raises(IntegrityError):
        connection.exec_driver_sql("UPDATE knowledge_occurrences SET knowledge_item_id='absent'")
    engine.dispose()
