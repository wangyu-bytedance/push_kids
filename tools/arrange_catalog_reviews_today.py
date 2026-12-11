"""Run the approved three-item planning maintenance without exposing private data."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "apps/api/src")]

from push_kids.data_management.catalog_audit import CAP, audit, digest  # noqa: E402
from push_kids.persistence.models import Base  # noqa: E402
from push_kids.planning import catalog_today_arrangement  # noqa: E402
from sqlalchemy import select  # noqa: E402

from tools.reset_learning_catalog import database, private_read, private_write  # noqa: E402


def protected(db, prepared: dict) -> dict:
    """Retain all business facts except this operation's exact planning fields."""
    family, child = prepared["family"], prepared["child"]
    result = audit(db, family, child, [])
    targets = {item["review_id"] for item in prepared["targets"]}
    mutable = {
        "review_items",
        "daily_review_plans",
        "daily_review_plan_items",
        "review_queue_entries",
        "review_early_slots",
        "review_schedule_changes",
    }
    for name in mutable:
        table = Base.metadata.tables[name]
        condition = (table.c.family_id == family) & (table.c.child_id == child)
        if name == "daily_review_plan_items":
            condition &= table.c.id.not_in(prepared["added_item_ids"])
        elif name in {"review_queue_entries", "review_early_slots"}:
            condition &= table.c.review_item_id.not_in(targets)
        elif name == "review_schedule_changes":
            condition &= table.c.idempotency_key.not_in(prepared["audit_keys"])
        rows = [
            dict(row)
            for row in db.execute(select(table).where(condition).limit(CAP + 1)).mappings()
        ]
        if len(rows) > CAP:
            raise ValueError("catalog_today_protection_cap")
        for row in rows:
            if name == "review_items" and row["id"] in targets:
                for key in (
                    "due_date",
                    "queue_eligible_on",
                    "interval_days",
                    "state_version",
                    "updated_at",
                    "last_offered_on",
                ):
                    row.pop(key, None)
            elif name == "daily_review_plans" and row["id"] == prepared["plan_id"]:
                for key in (
                    "total_minutes",
                    "due_count",
                    "eligible_subject_count",
                    "covered_subject_count",
                    "earliest_due",
                    "evaluated_inventory_revision",
                    "state",
                    "updated_at",
                ):
                    row.pop(key, None)
        result["scope"][name] = {
            "count": len(rows),
            "sha256": digest(sorted(digest(row) for row in rows)),
        }
    return result


def check_protected(db, envelope: dict) -> None:
    if protected(db, envelope["planning"]) != envelope["protected"]:
        raise ValueError("catalog_today_protected_drift")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "dry-run", "apply", "verify", "rollback"))
    parser.add_argument("--source", type=Path)
    parser.add_argument("--prepared", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.resolve() == args.prepared.resolve() or (
        args.source and args.source.resolve() in {args.output.resolve(), args.prepared.resolve()}
    ):
        parser.error("source, prepared and output must be different paths")
    store = None
    committed = False
    try:
        store = database()
        store.verify_cloud_schema(verify_triggers=True)
        if args.mode == "prepare":
            if args.source is None or args.prepared.exists():
                raise ValueError("catalog_today_new_prepare_required")
            source = json.loads(private_read(args.source))
            with store.session_factory() as db:
                db.info["review_materials_enabled"] = True
                planning = catalog_today_arrangement.prepare(db, source)
                envelope: dict[str, Any] = {
                    "planning": planning,
                    "protected": protected(db, planning),
                }
                envelope["digest"] = digest(envelope)
                private_write(args.prepared, envelope)
            result = {"state": "prepared", "digest": envelope["digest"], "writes": 0}
        else:
            envelope = json.loads(private_read(args.prepared))
            expected = envelope.pop("digest")
            if digest(envelope) != expected:
                raise ValueError("catalog_today_envelope_digest")
            envelope["digest"] = expected
            if args.mode == "verify":
                with store.session_factory() as db:
                    db.info["review_materials_enabled"] = True
                    result = catalog_today_arrangement.verify(db, envelope["planning"])
                    check_protected(db, envelope)
            elif args.mode == "dry-run":
                with store.session_factory() as db:
                    db.info["review_materials_enabled"] = True
                    result = catalog_today_arrangement.apply(
                        db,
                        envelope["planning"],
                        protect=lambda session, _prepared: check_protected(session, envelope),
                    )
                    check_protected(db, envelope)
                    db.rollback()
                result = {**result, "state": "dry_run_rolled_back", "writes_committed": 0}
            else:
                with store.session_factory.begin() as db:
                    db.info["review_materials_enabled"] = True
                    if args.mode == "rollback":
                        result = catalog_today_arrangement.rollback(
                            db,
                            envelope["planning"],
                            protect=lambda session, _prepared: check_protected(session, envelope),
                        )
                    else:
                        result = catalog_today_arrangement.apply(
                            db,
                            envelope["planning"],
                            protect=lambda session, _prepared: check_protected(session, envelope),
                        )
                    check_protected(db, envelope)
                committed = True
                with store.session_factory() as db:
                    db.info["review_materials_enabled"] = True
                    verification = catalog_today_arrangement.verify(db, envelope["planning"])
                    check_protected(db, envelope)
                result = {**result, "verification": verification, "database_committed": True}
        private_write(args.output, result)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except Exception as error:
        code = str(error)
        if not re.fullmatch(r"catalog_today_[a-z_]+", code):
            code = "catalog_today_" + type(error).__name__.lower()
        result = {
            "state": "verification_pending" if committed else "failed",
            "database_committed": committed,
            "error": code,
            "operation": args.mode,
        }
        private_write(args.output, result)
        print(json.dumps(result))
        return 1
    finally:
        if store is not None:
            store.engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
