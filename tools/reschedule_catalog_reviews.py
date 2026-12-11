"""Approved one-time catalog date change; credentials and private data stay local."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "apps/api/src")]

from push_kids.data_management.catalog_audit import audit, digest  # noqa: E402
from push_kids.planning import catalog_reschedule  # noqa: E402

from tools.reset_learning_catalog import database, private_read, private_write  # noqa: E402


def protected(db, prepared: dict) -> dict:
    return audit(db, prepared["family"], prepared["child"], [])["protected"]


def check_protected(db, envelope: dict) -> None:
    if protected(db, envelope["planning"]) != envelope["protected"]:
        raise ValueError("catalog_reschedule_protected_drift")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "dry-run", "apply", "verify"))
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
                raise ValueError("catalog_reschedule_new_prepare_required")
            source = json.loads(private_read(args.source))
            with store.session_factory() as db:
                planning = catalog_reschedule.prepare(db, source)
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
                raise ValueError("catalog_reschedule_envelope_digest")
            envelope["digest"] = expected
            if args.mode == "verify":
                with store.session_factory() as db:
                    result = catalog_reschedule.verify(db, envelope["planning"])
                    check_protected(db, envelope)
            elif args.mode == "dry-run":
                with store.session_factory() as db:
                    check_protected(db, envelope)
                    result = catalog_reschedule.apply(db, envelope["planning"])
                    check_protected(db, envelope)
                    db.rollback()
                result = {**result, "state": "dry_run_rolled_back", "writes_committed": 0}
            else:
                with store.session_factory.begin() as db:
                    check_protected(db, envelope)
                    result = catalog_reschedule.apply(db, envelope["planning"])
                    check_protected(db, envelope)
                committed = True
                with store.session_factory() as db:
                    verification = catalog_reschedule.verify(db, envelope["planning"])
                    check_protected(db, envelope)
                result = {**result, "verification": verification, "database_committed": True}
        private_write(args.output, result)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except Exception as error:
        code = str(error)
        if not re.fullmatch(r"catalog_reschedule_[a-z_]+", code):
            code = "catalog_reschedule_" + type(error).__name__.lower()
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
