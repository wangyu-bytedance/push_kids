from collections.abc import Generator
from datetime import time
from pathlib import Path
from uuid import uuid4

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from push_kids.children import curriculum_models  # noqa: F401 - ORM registration
from push_kids.footprints import (
    models as footprint_models,  # noqa: F401 - explicit ORM registration
)
from push_kids.knowledge import (
    historical_models,  # noqa: F401
    identity_models,  # noqa: F401
)
from push_kids.knowledge import learning_context as knowledge_context_models  # noqa: F401
from push_kids.knowledge import review_models as review_material_models  # noqa: F401
from push_kids.learning import intake_models  # noqa: F401
from push_kids.learning_suggestions import models as suggestion_models  # noqa: F401
from push_kids.mistakes import models as mistake_models  # noqa: F401
from push_kids.persistence import early_review_slots_v1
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


class Database:
    expected_cloud_revision = "20261212_0035"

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
        elif database_url.startswith("sqlite:///./"):
            Path(database_url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
        elif database_url.startswith("mysql"):
            connect_args.update({"connect_timeout": 10, "read_timeout": 15, "write_timeout": 15})
            engine_options.update(
                {"pool_pre_ping": True, "pool_recycle": 1200, "pool_size": 5, "max_overflow": 5}
            )
        self.engine = create_engine(database_url, connect_args=connect_args, **engine_options)
        if database_url.startswith("sqlite"):
            event.listen(self.engine, "connect", self._enable_sqlite_foreign_keys)
        self.session_factory = sessionmaker(
            bind=self.engine,
            expire_on_commit=False,
            class_=Session,
            info={
                "empty_day_early_review_enabled": settings.empty_day_early_review_enabled,
                "learning_suggestions_enabled": settings.learning_suggestions_enabled,
                "review_worksheets_enabled": (
                    settings.review_materials_enabled
                    or (settings.review_worksheets_enabled and not settings.is_cloud)
                ),
                "review_materials_enabled": settings.review_materials_enabled,
            },
        )

    @staticmethod
    def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
        finally:
            cursor.close()

    def create_schema(self) -> None:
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

    def verify_cloud_schema(self, *, verify_triggers: bool = False) -> None:
        """Validate runtime-visible structure; release accounts also verify trigger metadata.

        MySQL requires TRIGGER privilege to expose that metadata. CRUD-only app
        accounts must not gain DDL privileges just to pass startup/readiness.
        """
        if self.engine.dialect.name != "mysql":
            raise RuntimeError("云环境数据库必须是 MySQL")
        with self.engine.connect() as connection:
            revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
            if revision != self.expected_cloud_revision:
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

    def check_ready(self) -> None:
        with self.engine.connect() as connection:
            connection.execute(text("SELECT 1"))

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
