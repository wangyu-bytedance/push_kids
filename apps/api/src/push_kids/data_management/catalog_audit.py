"""Bounded, content-free receipts for the single approved catalog replacement.

Only hashes and counts leave this module. The global preservation audit has an
explicit maintenance cap; it never writes another domain's tables.
"""

import hashlib
import json

from sqlalchemy import false, func, not_, or_, select
from sqlalchemy.orm import Session

from push_kids.persistence.models import Base

CAP = 20000
TOTAL_CAP = 100000
LEARNING_TABLES = frozenset(
    [
        "agent_jobs",
        "analysis_stage_results",
        "daily_review_plan_items",
        "daily_review_plans",
        "historical_review_batches",
        "knowledge_coverage_jobs",
        "knowledge_coverage_scan",
        "knowledge_input_clocks",
        "knowledge_items",
        "knowledge_occurrences",
        "knowledge_review_materials",
        "knowledge_review_questions",
        "knowledge_search_terms",
        "learning_records",
        "learning_submissions",
        "learning_suggestion_jobs",
        "learning_suggestion_prompt_days",
        "learning_suggestion_states",
        "learning_suggestions",
        "media_objects",
        "review_early_slots",
        "review_feedback",
        "review_feedback_batch_requests",
        "review_feedback_requests",
        "review_history_links",
        "review_items",
        "review_member_completion_receipts",
        "review_queue_entries",
        "review_schedule_changes",
        "review_schedule_overrides",
        "review_worksheet_bank_picks",
        "review_worksheet_questions",
        "review_worksheets",
        "study_task_record_intents",
        "study_task_records",
        "study_tasks",
        "submission_media",
        "submission_requests",
        "notification_deliveries",
        "notification_delivery_children",
    ]
)


def digest(value) -> str:
    return hashlib.sha256(
        json.dumps(
            value, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":")
        ).encode()
    ).hexdigest()


def _rows(db: Session, table, condition):
    count = db.scalar(select(func.count()).select_from(table).where(condition)) or 0
    if count > CAP:
        raise ValueError("catalog_audit_cap")
    return [dict(row) for row in db.execute(select(table).where(condition).limit(CAP)).mappings()]


def _conditions(family: str, child: str, scoped, notification_ids):
    conditions = {}
    for name in LEARNING_TABLES:
        table = Base.metadata.tables[name]
        parts = []
        if "child_id" in table.c and name != "notification_delivery_children":
            part = table.c.child_id == child
            if "family_id" in table.c:
                part &= table.c.family_id == family
            parts.append(part)
        if name == "notification_deliveries":
            parts.append(table.c.id.in_(notification_ids))
        for column in table.c:
            for key in column.foreign_keys:
                parent = key.column
                if parent.table.name in scoped:
                    values = {row[parent.name] for row in scoped[parent.table.name]}
                    if values:
                        parts.append(column.in_(values))
        conditions[name] = or_(*parts) if parts else false()
    return conditions


def audit(db: Session, family: str, child: str, notification_ids: list[str]) -> dict:
    scoped: dict[str, list[dict]] = {}
    for _ in range(8):
        conditions = _conditions(family, child, scoped, notification_ids)
        current = {
            name: _rows(db, Base.metadata.tables[name], condition)
            for name, condition in conditions.items()
        }
        for rows in current.values():
            for row in rows:
                if ("family_id" in row and row["family_id"] != family) or (
                    "child_id" in row and row["child_id"] != child
                ):
                    raise ValueError("catalog_cross_scope_dependency")
        if digest(current) == digest(scoped):
            scoped = current
            break
        scoped = current
    else:
        raise ValueError("catalog_audit_reference_depth")
    protected = {}
    total = 0
    for name, table in Base.metadata.tables.items():
        if name == "knowledge_coverage_scan":
            # This global, monotonic discovery cursor is runtime-owned metadata,
            # not a child's learning fact. Maintenance never writes it. Existing
            # jobs and all other families' business rows remain protected.
            protected[name] = "runtime_owned_monotonic_discovery_cursor"
            continue
        rows = _rows(
            db, table, not_(func.coalesce(conditions[name], False)) if name in conditions else True
        )
        if name == "children":
            for row in rows:
                if row["id"] == child and row["family_id"] == family:
                    for field in (
                        "deleting",
                        "review_inventory_revision",
                        "review_queue_resumed_on",
                    ):
                        row.pop(field, None)
        total += len(rows)
        if total > TOTAL_CAP:
            raise ValueError("catalog_audit_total_cap")
        protected[name] = digest(sorted(digest(row) for row in rows))
    return {
        "scope": {
            name: {"count": len(rows), "sha256": digest(sorted(digest(row) for row in rows))}
            for name, rows in scoped.items()
        },
        "protected": protected,
    }
