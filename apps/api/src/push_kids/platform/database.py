from collections.abc import Generator
from datetime import time
from pathlib import Path
from threading import Lock
from uuid import uuid4

from sqlalchemy import Table, UniqueConstraint, create_engine, event, inspect, text
from sqlalchemy.engine import Connection, Inspector
from sqlalchemy.engine.interfaces import ReflectedColumn
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import ORMExecuteState, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from push_kids.children import curriculum_models  # noqa: F401 - ORM registration
from push_kids.curriculum_progress import models as progress_models  # noqa: F401
from push_kids.footprints import (
    models as footprint_models,  # noqa: F401 - explicit ORM registration
)
from push_kids.knowledge import (  # noqa: F401
    content_models,
    education_targets,
    historical_models,  # noqa: F401
    identity_models,  # noqa: F401
)
from push_kids.knowledge import learning_context as knowledge_context_models  # noqa: F401
from push_kids.knowledge import review_models as review_material_models  # noqa: F401
from push_kids.learning import education_models as learning_education_models  # noqa: F401
from push_kids.learning import intake_models  # noqa: F401
from push_kids.learning_suggestions import models as suggestion_models  # noqa: F401
from push_kids.material_analysis import models as material_models  # noqa: F401
from push_kids.mistakes import education_models as mistake_education_models  # noqa: F401
from push_kids.mistakes import models as mistake_models  # noqa: F401
from push_kids.persistence import (
    early_review_slots_v1,
    education_operations,  # noqa: F401
)
from push_kids.persistence.canonical_schema_v1 import replace_legacy_name_constraint
from push_kids.persistence.models import Base
from push_kids.persistence.review_queue_v1 import uninstall as uninstall_review_queue_v1
from push_kids.persistence.review_queue_v2 import install as install_review_queue
from push_kids.platform.config import Settings
from push_kids.review_worksheets import models as worksheet_models  # noqa: F401


def begin_sqlite_write(db: Session) -> None:
    """Serialize a new local write transaction before its first snapshot read."""
    if db.get_bind().dialect.name == "sqlite" and not db.in_transaction():
        db.connection().exec_driver_sql("BEGIN IMMEDIATE")


def _education_type_matches(schema: Inspector, expected, actual) -> bool:
    dialect = schema.bind.dialect
    declared = expected.compile(dialect=dialect)
    reflected = actual.compile(dialect=dialect)
    if dialect.name == "mysql":
        # MySQL 5.7 reports display widths and maps BOOL to TINYINT(1).
        if declared == "BOOL":
            return reflected == "TINYINT(1)"
        if declared == "INTEGER":
            return reflected in {"INTEGER", "INTEGER(11)"}
        # The frozen 0036 DDL uses table-default CHAR(64) for progress
        # digests. Only the VARCHAR(100) operation key specifies ascii_bin.
        if declared == "CHAR(64) CHARACTER SET ascii COLLATE ascii_bin":
            return reflected == "CHAR(64)"
    return declared == reflected


def _check_education_keys(schema: Inspector, table: Table) -> None:
    primary = schema.get_pk_constraint(table.name)["constrained_columns"]
    if tuple(primary) != tuple(table.primary_key.columns.keys()):
        raise RuntimeError(f"Education primary key mismatch: {table.name}")
    expected = {
        tuple(key.columns.keys()) for key in table.constraints if isinstance(key, UniqueConstraint)
    }
    keys: set[tuple[str | None, ...]] = {
        tuple(key["column_names"]) for key in schema.get_unique_constraints(table.name)
    }
    indexes = {i["name"]: i for i in schema.get_indexes(table.name)}
    # SQLite reports unique indexes separately. MySQL also reports its unique
    # constraints as indexes. An unexpected uniqueness rule can reject legal writes.
    keys.update(tuple(i["column_names"]) for i in indexes.values() if i["unique"])
    if keys != expected:
        raise RuntimeError(f"Education unique key mismatch: {table.name}")
    for index in table.indexes:
        found = indexes.get(index.name)
        if (
            found is None
            or tuple(found["column_names"]) != tuple(index.columns.keys())
            or bool(found["unique"]) != bool(index.unique)
        ):
            raise RuntimeError(f"Education index mismatch: {table.name}")
    for idx in indexes.values():
        options = idx.get("dialect_options", {})
        if idx.get("column_sorting") or options.get("mysql_length") or options.get("mysql_prefix"):
            raise RuntimeError(f"Education index options mismatch: {table.name}")
    if schema.bind.dialect.name == "sqlite":
        # Reflection skips expression indexes and omits direction and collation.
        if not isinstance(schema.bind, Connection):
            raise RuntimeError("Education inspection requires one connection")
        invalid = schema.bind.execute(
            text("""SELECT 1 FROM pragma_index_list(:name) i
                JOIN pragma_index_xinfo(i.name) x ON x.key=1
                WHERE i.partial OR x.cid<0 OR x.desc OR x.coll!='BINARY' LIMIT 1"""),
            {"name": table.name},
        ).first()
        if invalid:
            raise RuntimeError(f"Education index options mismatch: {table.name}")


def _education_default_matches(table: str, column: ReflectedColumn) -> bool:
    # Compare the frozen DDL, not ORM client defaults or FetchedValue. Never
    # evaluate reflected expressions. In particular 'NULL' is a string.
    if column.get("computed") or column.get("identity"):
        return False
    value = column.get("default")
    if (table, column["name"]) == ("edu_inputs", "cancel_revision"):
        return str(value).strip() in {"0", "'0'"}
    return value is None or (column["nullable"] and str(value).strip().upper() == "NULL")


def _check_education_schema(schema: Inspector, *, expanded: bool) -> None:
    """Never infer new write support from a head number or a partially applied DDL."""
    present = {name for name in schema.get_table_names() if name.startswith("edu_")}
    tables = [t for t in Base.metadata.tables.values() if t.name.startswith("edu_")]
    if not schema.has_table("mistake_inputs"):
        raise RuntimeError("Education input table missing")
    hint = {c["name"]: c for c in schema.get_columns("mistake_inputs")}
    if "subject_id" not in hint:
        raise RuntimeError("Education input subject missing")
    if not _education_default_matches("mistake_inputs", hint["subject_id"]):
        raise RuntimeError("Education input subject default mismatch")
    if not expanded:
        if present or "contract_version" in hint or hint["subject_id"]["nullable"]:
            raise RuntimeError("Education expansion is incomplete")
        return
    if (
        present != {t.name for t in tables}
        or "contract_version" not in hint
        or not hint["contract_version"]["nullable"]
        or not _education_default_matches("mistake_inputs", hint["contract_version"])
        or any(
            not _education_type_matches(
                schema, Base.metadata.tables["mistake_inputs"].c[name].type, hint[name]["type"]
            )
            for name in ("contract_version", "subject_id")
        )
        or not hint["subject_id"]["nullable"]
    ):
        raise RuntimeError("Education schema is incomplete")
    for table in tables:
        columns = {c["name"]: c for c in schema.get_columns(table.name)}
        if set(columns) != set(table.columns.keys()) or any(
            columns[c.name]["nullable"] != c.nullable
            or not _education_type_matches(schema, c.type, columns[c.name]["type"])
            or not _education_default_matches(table.name, columns[c.name])
            for c in table.columns
        ):
            raise RuntimeError(f"Education column mismatch: {table.name}")
        _check_education_keys(schema, table)
        fks = {
            (
                tuple(f["constrained_columns"]),
                f["referred_table"],
                tuple(f["referred_columns"]),
                f.get("options", {}).get("ondelete", "RESTRICT"),
            )
            for f in schema.get_foreign_keys(table.name)
        }
        expected_fks = {
            (
                tuple(k.column_keys),
                k.referred_table.name,
                tuple(e.column.name for e in k.elements),
                k.ondelete or "RESTRICT",
            )
            for k in table.foreign_key_constraints
        }
        if fks != expected_fks:
            raise RuntimeError(f"Education foreign key mismatch: {table.name}")
    if schema.bind.dialect.name == "mysql":
        operation_id = next(
            c for c in schema.get_columns("edu_operations") if c["name"] == "operation_id"
        )
        if getattr(operation_id["type"], "collation", None) != "ascii_bin":
            raise RuntimeError("Education operation keys must be case-sensitive")


class Database:
    expected_cloud_revision = "20261212_0037"

    _local_read_indexes = {
        "ix_learning_submissions_family_child_state_created_id",
        "ix_learning_submissions_family_child_state_occurred_id",
        "ix_learning_records_family_child_occurred_submission",
        "ix_knowledge_items_family_child_created_id",
        "ix_knowledge_occurrences_family_occurred_knowledge",
        "ix_knowledge_occurrences_family_record_knowledge",
        "ix_review_items_family_child_active_due_last_id",
        "ix_review_feedback_family_review_occurred",
        "ix_knowledge_search_terms_scope_term_item",
        "ix_daily_review_plans_family_child_date",
        "ix_daily_plan_items_plan_ordinal",
        "ix_daily_plan_items_review_plan",
        "ix_activity_records_family_child_occurred_id",
    }

    def __init__(self, settings: Settings) -> None:
        database_url = settings.resolved_database_url
        connect_args: dict[str, object] = (
            {"check_same_thread": False} if database_url.startswith("sqlite") else {}
        )
        engine_options: dict[str, object] = {}
        if database_url == "sqlite:///:memory:":
            engine_options["poolclass"] = StaticPool
        elif database_url.startswith("mysql"):
            connect_args.update({"connect_timeout": 10, "read_timeout": 15, "write_timeout": 15})
            engine_options.update(
                {"pool_pre_ping": True, "pool_recycle": 1200, "pool_size": 5, "max_overflow": 5}
            )
        self.engine = create_engine(database_url, connect_args=connect_args, **engine_options)
        self._existing_only = False
        if database_url.startswith("sqlite"):
            event.listen(self.engine, "do_connect", self._sqlite_connect_options)
            event.listen(self.engine, "connect", self._enable_sqlite_foreign_keys)
        self._schema_check = Lock()
        self._verified_mode: bool | None = None
        self._schema_generation: object | None = None
        self.session_factory = sessionmaker(
            bind=self.engine,
            expire_on_commit=False,
            class_=Session,
            info={
                "education_schema_ready": None,
                "empty_day_early_review_enabled": settings.empty_day_early_review_enabled,
                "learning_suggestions_enabled": settings.learning_suggestions_enabled,
                "review_worksheets_enabled": (
                    settings.review_materials_enabled
                    or (settings.review_worksheets_enabled and not settings.is_cloud)
                ),
                "review_materials_enabled": settings.review_materials_enabled,
            },
        )
        # Only this factory's sessions participate. A session opened before a
        # failed check cannot resume, even if the next check succeeds.
        event.listen(self.session_factory, "after_begin", self.require_current_schema)
        event.listen(self.session_factory, "do_orm_execute", self._check_statement)
        event.listen(self.session_factory, "before_flush", self.require_current_schema)
        event.listen(self.session_factory, "before_commit", self.require_current_schema)

    def require_current_schema(self, db: Session, *_args: object) -> None:
        generation = self._schema_generation
        if generation is None or db.info.get("_schema_generation") is not generation:
            raise RuntimeError("Database schema not verified for this session")

    def _check_statement(self, state: ORMExecuteState) -> None:
        self.require_current_schema(state.session)

    def _sqlite_connect_options(self, dialect, record, args, options) -> None:
        # Maintenance may later perform an expressly requested write, but
        # opening its connection must never create a database or directory.
        if self._existing_only:
            if options.get("uri") or args[0] == ":memory:":
                raise RuntimeError("Existing SQLite schema required")
            args[0] = Path(args[0]).absolute().as_uri() + "?mode=rw"
            options["uri"] = True
        elif (self.engine.url.database or "").startswith("./"):
            Path(args[0]).parent.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
        finally:
            cursor.close()

    def create_schema(self, *, verify_only: bool = False) -> None:
        if self.engine.dialect.name == "mysql":
            # MySQL always uses explicit migrations, including local rehearsals.
            try:
                self.verify_cloud_schema()
            except (RuntimeError, SQLAlchemyError):
                if verify_only:
                    raise RuntimeError("Existing MySQL schema verification failed") from None
                raise
            return
        with self._schema_check:
            self._existing_only = self._existing_only or verify_only
            try:
                self._create_local_schema()
                self._publish_schema(True)
            except Exception:
                self._invalidate_schema()
                if self._existing_only:
                    raise RuntimeError("Existing SQLite schema verification failed") from None
                raise

    def _create_local_schema(self) -> None:
        if self.engine.dialect.name == "sqlite":
            schema = inspect(self.engine)
            versions: list[str] = []
            if schema.has_table("alembic_version"):
                with self.engine.connect() as connection:
                    versions = list(
                        connection.scalars(text("SELECT version_num FROM alembic_version"))
                    )
                if versions and versions != [self.expected_cloud_revision]:
                    raise RuntimeError("Versioned SQLite database requires explicit migration")
            has_hint = schema.has_table("mistake_inputs")
            input_columns = (
                {c["name"] for c in schema.get_columns("mistake_inputs")} if has_hint else set()
            )
            if (
                versions
                or self._existing_only
                or self._verified_mode is not None
                or "contract_version" in input_columns
                or any(name.startswith("edu_") for name in schema.get_table_names())
            ):
                # Never recreate a missing ownership table and expose its jobs to
                # the old worker. Validate before local repairs or create_all.
                with self.engine.connect() as connection:
                    _check_education_schema(inspect(connection), expanded=True)
                if versions or self._existing_only or self._verified_mode is not None:
                    return
            elif has_hint:
                self._expand_local_mistake_input()
        Base.metadata.create_all(self.engine)
        self._upgrade_local_sqlite()
        if self.engine.dialect.name == "sqlite":
            additions = {
                "learning_submissions": {
                    "intake_kind": "VARCHAR(16) NOT NULL DEFAULT 'learning'",
                    "intake_actor": "VARCHAR(36)",
                },
                "knowledge_items": {
                    "identity_key": "VARCHAR(120) NOT NULL DEFAULT ''",
                    "observed_scope_revision": "INTEGER NOT NULL DEFAULT 0",
                    "review_status": "VARCHAR(20) NOT NULL DEFAULT 'normal'",
                    "superseded_by_knowledge_id": (
                        "VARCHAR(36) REFERENCES knowledge_items(id) ON DELETE SET NULL"
                    ),
                    "superseded_at": "DATETIME",
                    "supersession_policy_revision": "VARCHAR(50)",
                },
                "children": {
                    "review_queue_resumed_on": "DATE",
                    "grade_confirmed_school_year": "INTEGER",
                    "grade_revision": "INTEGER NOT NULL DEFAULT 0",
                    "curriculum_revision": "INTEGER NOT NULL DEFAULT 0",
                },
                "subjects": {"review_queue_resumed_on": "DATE"},
                "review_items": {"queue_eligible_on": "DATE", "last_offered_on": "DATE"},
                "daily_review_plans": {
                    "eligible_subject_count": "INTEGER",
                    "covered_subject_count": "INTEGER",
                    "materialization_state": "VARCHAR(20) NOT NULL DEFAULT 'legacy_fixed'",
                    "evaluated_inventory_revision": "INTEGER",
                },
                "daily_review_plan_items": {
                    "selection_kind": "VARCHAR(8) NOT NULL DEFAULT 'due'",
                    "original_due_date": "DATE",
                    "selected_review_version": "INTEGER",
                },
            }
            with self.engine.begin() as connection:
                for table, fields in additions.items():
                    existing = {c["name"] for c in inspect(connection).get_columns(table)}
                    for name, kind in fields.items():
                        if name not in existing:
                            connection.execute(
                                text(f"ALTER TABLE {table} ADD COLUMN {name} {kind}")
                            )
                            if name == "queue_eligible_on":
                                connection.execute(
                                    text(
                                        "UPDATE review_items SET queue_eligible_on = "
                                        "MAX(due_date, DATE('now', '+8 hours'))"
                                    )
                                )
            columns = {item["name"] for item in inspect(self.engine).get_columns("children")}
            with self.engine.begin() as connection:
                connection.execute(
                    text(
                        "UPDATE knowledge_items SET identity_key = 'legacy:' || id "
                        "WHERE identity_key IS NULL OR identity_key = ''"
                    )
                )
                constraints = inspect(connection).get_unique_constraints("knowledge_items")
                if not any(c["name"] == "uq_knowledge_canonical_identity" for c in constraints):
                    connection.execute(
                        text(
                            "CREATE UNIQUE INDEX IF NOT EXISTS uq_knowledge_canonical_identity "
                            "ON knowledge_items(family_id,child_id,subject_id,identity_key)"
                        )
                    )
            replace_legacy_name_constraint(self.engine)
            if "review_inventory_revision" not in columns:
                with self.engine.begin() as connection:
                    connection.execute(
                        text(
                            "ALTER TABLE children ADD COLUMN review_inventory_revision "
                            "INTEGER DEFAULT 0 NOT NULL"
                        )
                    )
            for index in Base.metadata.tables["review_items"].indexes:
                if index.name in {
                    "ix_review_scope_count_knowledge",
                    "ix_review_scope_offered_knowledge",
                }:
                    index.create(self.engine, checkfirst=True)
            for index in Base.metadata.tables["children"].indexes:
                if index.name == "ix_children_family_active_deleting_created_id":
                    index.create(self.engine, checkfirst=True)
            for index in Base.metadata.tables["knowledge_items"].indexes:
                if index.name in {
                    "ix_knowledge_scope_minutes_id",
                    "ix_knowledge_status",
                    "ix_knowledge_discovery",
                    "ix_knowledge_covering",
                }:
                    index.create(self.engine, checkfirst=True)
            with self.engine.begin() as connection:
                uninstall_review_queue_v1(connection)
                install_review_queue(connection)
                connection.execute(text("DELETE FROM review_early_slots"))
                early_review_slots_v1.install(connection)
                connection.execute(
                    text("""INSERT INTO knowledge_input_clocks
                    (family_id,child_id,observed_since,last_new_confirmed_on,input_revision)
                    SELECT c.family_id,c.id,DATE('now','+8 hours'),
                    (SELECT MAX(DATE(k.created_at,'+8 hours')) FROM knowledge_items k
                    WHERE k.family_id=c.family_id AND k.child_id=c.id),0 FROM children c
                    WHERE NOT EXISTS (SELECT 1 FROM knowledge_input_clocks x
                    WHERE x.family_id=c.family_id AND x.child_id=c.id)""")
                )

        with self.engine.connect() as connection:
            _check_education_schema(inspect(connection), expanded=True)

    def _expand_local_mistake_input(self) -> None:
        """Only for unversioned local schemas, retaining all prior mistake input columns."""
        from alembic.migration import MigrationContext
        from alembic.operations import Operations
        from sqlalchemy import Column, String

        with self.engine.begin() as connection:
            operations = Operations(MigrationContext.configure(connection))
            with operations.batch_alter_table("mistake_inputs") as batch:
                batch.add_column(Column("contract_version", String(12), nullable=True))
                batch.alter_column("subject_id", existing_type=String(36), nullable=True)

    def _invalidate_schema(self) -> None:
        self._schema_generation = None
        self.session_factory.configure(
            info={
                **self.session_factory.kw["info"],
                "education_schema_ready": None,
                "_schema_generation": None,
            }
        )

    def _publish_schema(self, expanded: bool) -> None:
        if self._verified_mode is not None and self._verified_mode != expanded:
            raise RuntimeError("Database schema revision changed; restart required")
        if self._schema_generation is not None:
            return
        self._verified_mode = expanded
        self._schema_generation = object()
        self.session_factory.configure(
            info={
                **self.session_factory.kw["info"],
                "education_schema_ready": expanded,
                "_schema_generation": self._schema_generation,
            }
        )

    def verify_cloud_schema(self, *, verify_triggers: bool = False) -> None:
        """Validate runtime-visible structure; release accounts also verify trigger metadata.

        MySQL requires TRIGGER privilege to expose that metadata. CRUD-only app
        accounts must not gain DDL privileges just to pass startup/readiness.
        """
        with self._schema_check:
            try:
                expanded = self._inspect_cloud_schema(verify_triggers=verify_triggers)
                self._publish_schema(expanded)
            except Exception:
                self._invalidate_schema()
                raise

    def _inspect_cloud_schema(self, *, verify_triggers: bool) -> bool:
        if self.engine.dialect.name != "mysql":
            raise RuntimeError("云环境数据库必须是 MySQL")
        with self.engine.connect() as connection:
            versions = connection.scalars(text("SELECT version_num FROM alembic_version")).all()
            expanded = versions == [self.expected_cloud_revision]
            if not expanded and (verify_triggers or versions != ["20261212_0035"]):
                raise RuntimeError("数据库 Schema 未迁移到当前版本")
            schema = inspect(connection)
            required = {
                "children": {"curriculum_revision"},
                "knowledge_items": {"identity_key", "observed_scope_revision"},
                "curriculum_preferences": {"family_id", "child_id", "subject_id"},
                "curriculum_preference_requests": {"payload_digest", "response_json"},
                "knowledge_concept_definitions": {"scope_key", "definition_signature"},
                "knowledge_concept_aliases": {"concept_id", "alias_signature"},
                "knowledge_exam_point_definitions": {"concept_id", "point_code"},
                "knowledge_observed_points": {"family_id", "child_id", "knowledge_id", "point_id"},
                "knowledge_observed_evidence": {"occurrence_id", "point_id", "fragment_key"},
                "knowledge_legacy_exam_point_links": {"legacy_material_id", "point_id"},
                "learning_submissions": {"intake_kind", "intake_actor"},
                "mistake_inventories": {"family_id", "child_id", "version"},
                "mistake_questions": {"question_key", "latest_id", "occurred_at", "revision"},
                "mistake_attempts": {
                    "question_id",
                    "input_id",
                    "input_revision",
                    "source_item_key",
                },
                "mistake_sources": {"attempt_id", "media_id", "fragment_key", "region_json"},
                "mistake_inputs": {"subject_id", "actor_id", "phase", "revision", "result_json"},
                "mistake_knowledge_links": {"question_id", "concept_id", "point_id", "target_json"},
                "mistake_save_receipts": {"commit_key", "input_id", "payload_digest"},
                "mistake_learning_links": {"attempt_id", "learning_commit_id", "event_key"},
                "learning_intents": {"save_mode", "input_revision", "material_key"},
                "learning_edited_drafts": {
                    "family_id",
                    "child_id",
                    "submission_id",
                    "actor_id",
                    "source_version",
                    "revision",
                    "content_json",
                    "created_at",
                    "updated_at",
                },
                "learning_intake_requests": {"request_key", "fingerprint"},
                "learning_resolution_slots": {"input_revision", "slot_key", "state"},
                "learning_commit_receipts": {"payload_digest", "result_json"},
                "activity_schedules": {"workday_only"},
                "calendar_events": {"workday_only"},
                "review_early_slots": {"slot_on", "priority_key"},
                "daily_review_plans": {"materialization_state", "evaluated_inventory_revision"},
                "daily_review_plan_items": {
                    "selection_kind",
                    "original_due_date",
                    "selected_review_version",
                },
                "knowledge_input_clocks": {"observed_since", "input_revision"},
                "learning_suggestion_states": {"pending_task_id", "version"},
                "learning_suggestions": {"validated_content_json", "expires_at"},
                "learning_suggestion_prompt_days": {"prompt_on", "consumed_at"},
                "learning_suggestion_jobs": {"lease_token", "bounded_context_json"},
                "study_tasks": {"suggestion_id", "state"},
                "study_task_record_intents": {"recovery_after", "mode"},
                "study_task_records": {"confirmed_at", "created_at"},
                "review_worksheets": {
                    "family_id",
                    "child_id",
                    "plan_id",
                    "plan_date",
                    "state",
                    "lease_token",
                },
                "review_worksheet_questions": {"worksheet_id", "plan_item_id", "ordinal"},
                "review_history_links": {
                    "family_id",
                    "child_id",
                    "target_knowledge_id",
                    "source_review_id",
                    "related_scope",
                },
                "knowledge_review_materials": {
                    "knowledge_id",
                    "submission_id",
                    "revision",
                    "lease_token",
                    "exam_points_json",
                },
                "knowledge_review_questions": {
                    "material_id",
                    "knowledge_id",
                    "exam_point_id",
                    "ordinal",
                },
                "review_worksheet_bank_picks": {"plan_item_id", "question_id", "plan_date"},
                "historical_review_batches": {"family_id", "state", "rollback_json"},
            }
            tables = set(schema.get_table_names())
            for table, fields in required.items():
                if table not in tables or not fields <= {
                    c["name"] for c in schema.get_columns(table)
                }:
                    raise RuntimeError("数据库 Schema 结构不完整")
            if verify_triggers:
                triggers = set(
                    connection.execute(
                        text(
                            "SELECT TRIGGER_NAME FROM information_schema.TRIGGERS "
                            "WHERE TRIGGER_SCHEMA=DATABASE()"
                        )
                    ).scalars()
                )
                if (
                    not {name for name, _ in early_review_slots_v1.trigger_statements("mysql")}
                    <= triggers
                ):
                    raise RuntimeError("数据库提前复习投影触发器不完整")
            for table, names in {
                "knowledge_items": {
                    "uq_knowledge_canonical_identity",
                    "ix_knowledge_legacy_lookup",
                },
                "curriculum_preferences": {"uq_curriculum_scope_subject"},
                "curriculum_preference_requests": {"uq_curriculum_request"},
                "knowledge_concept_definitions": {
                    "uq_kconcept_signature",
                    "uq_kconcept_code",
                    "ix_kconcept_scope_name",
                },
                "knowledge_concept_aliases": {"ix_kalias_scope_subject"},
                "knowledge_exam_point_definitions": {"ix_kpoint_concept"},
                "knowledge_observed_points": {"ix_kobserved_scope"},
                "knowledge_observed_evidence": {"ix_kevidence_scope"},
                "mistake_inventories": {"uq_mistake_inventory"},
                "mistake_questions": {
                    "uq_mistake_key",
                    "ix_mistake_day",
                    "ix_mistake_subject",
                    "ix_mistake_state",
                    "ix_mistake_similar",
                },
                "mistake_attempts": {"uq_mistake_occurrence", "ix_mistake_attempt_page"},
                "mistake_inputs": {"ix_mistake_input_scope"},
                "mistake_sources": {
                    "uq_mistake_fragment",
                    "ix_mistake_source",
                    "ix_mistake_references",
                },
                "mistake_knowledge_links": {"uq_mistake_point", "ix_mistake_concept"},
                "mistake_save_receipts": {
                    "uq_mistake_commit",
                    "ix_mistake_receipt_input",
                    "ix_mistake_receipt_question",
                },
                "mistake_learning_links": {"uq_mistake_learning", "uq_mistake_learning_event"},
                "learning_intents": {"uq_intake_material", "ix_intake_child_created"},
                "knowledge_occurrences": {"ix_knowledge_occurrences_family_record_knowledge"},
                "learning_edited_drafts": {"uq_edited_draft_scope"},
                "learning_intake_requests": {"uq_intake_request"},
                "learning_resolution_slots": {"uq_intake_slot", "ix_intake_slot_page"},
                "learning_commit_receipts": {"uq_learning_segment", "ix_learning_receipt_page"},
                "review_early_slots": {
                    "ix_early_slots_subject",
                    "ix_early_slots_pool",
                    "ix_early_slots_first",
                },
                "learning_suggestion_jobs": {"ix_suggestion_job_claim", "ix_suggestion_job_quota"},
                "study_task_record_intents": {"ix_study_intent_recovery"},
                "review_worksheets": {
                    "ix_worksheet_claim",
                    "ix_worksheet_lease",
                    "ix_worksheet_expiry",
                },
                "review_worksheet_questions": {"ix_worksheet_questions_scope"},
                "knowledge_review_materials": {
                    "ix_kreview_knowledge",
                    "ix_kreview_submission",
                    "ix_kreview_claim",
                    "ix_kreview_lease",
                },
                "knowledge_review_questions": {
                    "ix_kquestion_material",
                    "ix_kquestion_topic",
                    "ix_kquestion_topic_label",
                },
                "review_worksheet_bank_picks": {"ix_bank_picks_history", "ix_bank_picks_expiry"},
            }.items():
                if not names <= {i["name"] for i in schema.get_indexes(table)}:
                    raise RuntimeError("数据库索引不完整")
            if any(
                item["name"] == "uq_knowledge_identity"
                for item in schema.get_unique_constraints("knowledge_items")
            ):
                raise RuntimeError("数据库仍保留冲突的旧知识名称唯一约束")
            _check_education_schema(schema, expanded=expanded)
            return expanded

    def check_ready(self) -> None:
        with self._schema_check:
            # SQLite has no second schema verification in /health/ready.
            # A successful ping cannot restore a revoked generation.
            if self.engine.dialect.name == "sqlite" and self._schema_generation is None:
                raise RuntimeError("Database schema not verified")
            try:
                with self.engine.connect() as connection:
                    connection.execute(text("SELECT 1"))
            except Exception:
                self._invalidate_schema()
                raise

    def _upgrade_local_sqlite(self) -> None:
        """Apply the small pre-release SQLite evolution without hiding production migrations."""
        if self.engine.dialect.name != "sqlite":
            return
        columns = {item["name"] for item in inspect(self.engine).get_columns("activity_schedules")}
        statements = {
            "workday_only": (
                "ALTER TABLE activity_schedules ADD COLUMN workday_only BOOLEAN DEFAULT 0 NOT NULL"
            ),
            "start_time": "ALTER TABLE activity_schedules ADD COLUMN start_time TIME",
            "end_time": "ALTER TABLE activity_schedules ADD COLUMN end_time TIME",
            "created_at": (
                "ALTER TABLE activity_schedules ADD COLUMN created_at DATETIME "
                "DEFAULT CURRENT_TIMESTAMP"
            ),
            "updated_at": (
                "ALTER TABLE activity_schedules ADD COLUMN updated_at DATETIME "
                "DEFAULT CURRENT_TIMESTAMP"
            ),
        }
        with self.engine.begin() as connection:
            for name, statement in statements.items():
                if name not in columns:
                    connection.execute(text(statement))
            event_columns = {c["name"] for c in inspect(connection).get_columns("calendar_events")}
            if "workday_only" not in event_columns:
                connection.execute(
                    text(
                        "ALTER TABLE calendar_events ADD COLUMN "
                        "workday_only BOOLEAN DEFAULT 0 NOT NULL"
                    )
                )
        subject_columns = {item["name"] for item in inspect(self.engine).get_columns("subjects")}
        if "active" not in subject_columns:
            with self.engine.begin() as connection:
                connection.execute(
                    text("ALTER TABLE subjects ADD COLUMN active BOOLEAN DEFAULT 1 NOT NULL")
                )
        child_columns = {item["name"] for item in inspect(self.engine).get_columns("children")}
        if "active" not in child_columns:
            # An existing local database predates archiving, so its children are all in use.
            with self.engine.begin() as connection:
                connection.execute(
                    text("ALTER TABLE children ADD COLUMN active BOOLEAN DEFAULT 1 NOT NULL")
                )
        if "deleting" not in child_columns:
            with self.engine.begin() as connection:
                connection.execute(
                    text("ALTER TABLE children ADD COLUMN deleting BOOLEAN DEFAULT 0 NOT NULL")
                )
        self._upgrade_local_family_invite_codes()
        self._upgrade_local_review_projection()
        self._backfill_local_weekday_slots()
        for table in Base.metadata.tables.values():
            for index in table.indexes:
                if index.name in self._local_read_indexes:
                    index.create(bind=self.engine, checkfirst=True)

    def _upgrade_local_family_invite_codes(self) -> None:
        columns = {item["name"] for item in inspect(self.engine).get_columns("family_invites")}
        with self.engine.begin() as connection:
            if "active_code_hash" not in columns:
                connection.execute(
                    text("ALTER TABLE family_invites ADD COLUMN active_code_hash VARCHAR(64)")
                )
            if "code_nonce" not in columns:
                connection.execute(
                    text(
                        "ALTER TABLE family_invites ADD COLUMN code_nonce "
                        "INTEGER DEFAULT 0 NOT NULL"
                    )
                )
            connection.execute(
                text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS ux_family_invites_active_code_hash "
                    "ON family_invites (active_code_hash)"
                )
            )

    def _upgrade_local_review_projection(self) -> None:
        review_columns = {item["name"] for item in inspect(self.engine).get_columns("review_items")}
        review_statements = {
            "last_reviewed_on": "ALTER TABLE review_items ADD COLUMN last_reviewed_on DATE",
            "review_count": (
                "ALTER TABLE review_items ADD COLUMN review_count INTEGER DEFAULT 0 NOT NULL"
            ),
            "interval_days": (
                "ALTER TABLE review_items ADD COLUMN interval_days INTEGER DEFAULT 1 NOT NULL"
            ),
            "heat_milli": (
                "ALTER TABLE review_items ADD COLUMN heat_milli INTEGER DEFAULT 0 NOT NULL"
            ),
            "lapse_count": (
                "ALTER TABLE review_items ADD COLUMN lapse_count INTEGER DEFAULT 0 NOT NULL"
            ),
            "policy_revision": (
                "ALTER TABLE review_items ADD COLUMN policy_revision VARCHAR(40) "
                "DEFAULT 'fixed_v1' NOT NULL"
            ),
            "state_version": (
                "ALTER TABLE review_items ADD COLUMN state_version INTEGER DEFAULT 0 NOT NULL"
            ),
        }
        feedback_columns = {
            item["name"] for item in inspect(self.engine).get_columns("review_feedback")
        }
        feedback_statements = {
            "reviewed_on": "ALTER TABLE review_feedback ADD COLUMN reviewed_on DATE",
            "source": (
                "ALTER TABLE review_feedback ADD COLUMN source VARCHAR(20) "
                "DEFAULT 'manual' NOT NULL"
            ),
            "policy_revision": (
                "ALTER TABLE review_feedback ADD COLUMN policy_revision VARCHAR(40) "
                "DEFAULT 'fixed_v1' NOT NULL"
            ),
            "before_step": "ALTER TABLE review_feedback ADD COLUMN before_step INTEGER",
            "after_step": "ALTER TABLE review_feedback ADD COLUMN after_step INTEGER",
            "before_interval_days": (
                "ALTER TABLE review_feedback ADD COLUMN before_interval_days INTEGER"
            ),
            "after_interval_days": (
                "ALTER TABLE review_feedback ADD COLUMN after_interval_days INTEGER"
            ),
            "before_due_date": "ALTER TABLE review_feedback ADD COLUMN before_due_date DATE",
            "after_due_date": "ALTER TABLE review_feedback ADD COLUMN after_due_date DATE",
        }
        with self.engine.begin() as connection:
            for name, statement in review_statements.items():
                if name not in review_columns:
                    connection.execute(text(statement))
            for name, statement in feedback_statements.items():
                if name not in feedback_columns:
                    connection.execute(text(statement))
            connection.execute(
                text(
                    "UPDATE review_feedback SET reviewed_on = CASE "
                    "WHEN action = 'defer' THEN NULL ELSE DATE(occurred_at) END"
                )
            )
            connection.execute(
                text(
                    "UPDATE review_items SET review_count = (SELECT COUNT(*) "
                    "FROM review_feedback WHERE review_feedback.review_item_id = review_items.id "
                    "AND review_feedback.reviewed_on IS NOT NULL), "
                    "last_reviewed_on = (SELECT MAX(reviewed_on) FROM review_feedback "
                    "WHERE review_feedback.review_item_id = review_items.id)"
                )
            )

    @staticmethod
    def _legacy_days(raw: str | None, parent_id: str) -> list[int]:
        try:
            days = [int(value) for value in (raw or "").split(",") if value != ""]
        except ValueError as exc:
            raise RuntimeError(f"invalid legacy weekdays for parent {parent_id}") from exc
        if len(days) != len(set(days)) or any(day < 0 or day > 6 for day in days):
            raise RuntimeError(f"invalid legacy weekdays for parent {parent_id}")
        return sorted(days)

    @staticmethod
    def _legacy_range(start, end, parent_id: str) -> tuple[time, time]:
        try:
            start_value = start if isinstance(start, time) else time.fromisoformat(str(start))
            end_value = end if isinstance(end, time) else time.fromisoformat(str(end))
        except (TypeError, ValueError) as exc:
            raise RuntimeError(f"invalid legacy time range for parent {parent_id}") from exc
        if end_value <= start_value:
            raise RuntimeError(f"invalid legacy time range for parent {parent_id}")
        return start_value, end_value

    def _backfill_local_weekday_slots(self) -> None:
        with self.engine.begin() as connection:
            activity_rows = connection.execute(
                text(
                    "SELECT id, family_id, child_id, weekdays, start_time, end_time "
                    "FROM activity_schedules AS parent "
                    "WHERE parent.workday_only = 0 AND NOT EXISTS "
                    "(SELECT 1 FROM activity_schedule_slots AS slot "
                    "WHERE slot.schedule_id = parent.id)"
                )
            ).mappings()
            activity_values: list[dict[str, object]] = []
            for row in activity_rows:
                days = self._legacy_days(row["weekdays"], row["id"])
                if not days:
                    if row["start_time"] is not None or row["end_time"] is not None:
                        raise RuntimeError(f"invalid flexible activity parent {row['id']}")
                    continue
                start, end = self._legacy_range(row["start_time"], row["end_time"], row["id"])
                activity_values.extend(
                    {
                        "id": str(uuid4()),
                        "family_id": row["family_id"],
                        "child_id": row["child_id"],
                        "parent_id": row["id"],
                        "weekday": day,
                        "start_time": start.isoformat(),
                        "end_time": end.isoformat(),
                    }
                    for day in days
                )
            if activity_values:
                connection.execute(
                    text(
                        "INSERT INTO activity_schedule_slots "
                        "(id, family_id, child_id, schedule_id, weekday, start_time, end_time) "
                        "VALUES (:id, :family_id, :child_id, :parent_id, :weekday, "
                        ":start_time, :end_time)"
                    ),
                    activity_values,
                )

            travel_rows = connection.execute(
                text(
                    "SELECT id, family_id, child_id, weekdays, start_time, end_time "
                    "FROM travel_arrangements AS parent "
                    "WHERE NOT EXISTS (SELECT 1 FROM travel_arrangement_slots AS slot "
                    "WHERE slot.arrangement_id = parent.id)"
                )
            ).mappings()
            travel_values: list[dict[str, object]] = []
            for row in travel_rows:
                days = self._legacy_days(row["weekdays"], row["id"])
                if not days:
                    raise RuntimeError(f"invalid empty travel parent {row['id']}")
                start, end = self._legacy_range(row["start_time"], row["end_time"], row["id"])
                travel_values.extend(
                    {
                        "id": str(uuid4()),
                        "family_id": row["family_id"],
                        "child_id": row["child_id"],
                        "parent_id": row["id"],
                        "weekday": day,
                        "start_time": start.isoformat(),
                        "end_time": end.isoformat(),
                    }
                    for day in days
                )
            if travel_values:
                connection.execute(
                    text(
                        "INSERT INTO travel_arrangement_slots "
                        "(id, family_id, child_id, arrangement_id, weekday, start_time, end_time) "
                        "VALUES (:id, :family_id, :child_id, :parent_id, :weekday, "
                        ":start_time, :end_time)"
                    ),
                    travel_values,
                )

    def session(self) -> Generator[Session, None, None]:
        db = self.session_factory()
        try:
            yield db
        finally:
            db.close()
