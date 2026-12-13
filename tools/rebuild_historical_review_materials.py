#!/usr/bin/env python3
"""Preview or execute approved historical review batches. Reports contain private learning data."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from pydantic import TypeAdapter, ValidationError
from sqlalchemy.exc import SQLAlchemyError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api" / "src"))

from push_kids.knowledge.historical_evidence import probe_originals  # noqa: E402
from push_kids.knowledge.historical_rebuild import (  # noqa: E402
    HistoricalEdit,
    apply_manifest,
    build_manifest,
    manifest_digest,
    rollback_manifest,
    scan_history,
    scan_knowledge_evidence,
)
from push_kids.knowledge.maintenance import KnowledgeRepairConflict  # noqa: E402
from push_kids.media.store import build_media_store  # noqa: E402
from push_kids.platform.config import Settings  # noqa: E402
from push_kids.platform.database import Database  # noqa: E402

MAX_INPUT_BYTES = 256 * 1024


def read_json(path: Path):
    with path.open("rb") as stream:
        raw = stream.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError("input_limit_exceeded")
    return json.loads(raw)


def write_report(path: Path, value: dict) -> None:
    path = path.resolve()
    if path.is_relative_to(ROOT):
        raise ValueError("report_requires_private_directory_outside_repository")
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as output:
        json.dump(value, output, ensure_ascii=False, indent=2)
        output.write("\n")


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog=(
            "Use the runtime's PUSH_KIDS_HISTORICAL_DATABASE_URL. No local database is selected "
            "implicitly. Review private scan results before preparing a manifest. "
            "Repeat scan with its previous report until the next cursor is empty."
        ),
    )
    parser.add_argument("--family", required=True)
    parser.add_argument("--child", required=True)
    commands = parser.add_subparsers(dest="action", required=True)
    scan = commands.add_parser("scan", help="Inspect one page of retained knowledge")
    scan.add_argument("--output", required=True, type=Path)
    scan.add_argument("--previous", type=Path)
    scan.add_argument("--limit", type=int, default=40)
    evidence = commands.add_parser(
        "evidence", help="Inspect older confirmed evidence for a knowledge item"
    )
    evidence.add_argument("--knowledge", required=True)
    evidence.add_argument("--output", required=True, type=Path)
    evidence.add_argument("--previous", type=Path)
    evidence.add_argument("--check-originals", action="store_true")
    prepare = commands.add_parser("prepare", help="Validate changes and produce a private dry-run")
    prepare.add_argument("--edits", required=True, type=Path)
    prepare.add_argument("--output", required=True, type=Path)
    apply = commands.add_parser("apply", help="Apply exactly one approved manifest")
    apply.add_argument("--manifest", required=True, type=Path)
    apply.add_argument("--approved-digest", required=True)
    apply.add_argument("--backup-reference", required=True)
    rollback = commands.add_parser("rollback", help="Undo one applied batch by its original digest")
    rollback.add_argument("--approved-digest", required=True)
    return parser.parse_args()


def run(args: argparse.Namespace, database: Database) -> dict:
    if args.action in ("scan", "evidence"):
        previous = read_json(args.previous) if args.previous else None
        if previous is not None and not previous.get("next"):
            raise ValueError("previous_scan_has_no_next_page")
        with database.session_factory() as db:
            after = previous["next"] if previous else None
            if args.action == "scan":
                report = scan_history(db, args.family, args.child, after=after, limit=args.limit)
            else:
                report = scan_knowledge_evidence(
                    db, args.family, args.child, args.knowledge, after=after
                )
                if args.check_originals:
                    probe_originals(
                        db,
                        build_media_store(Settings()),
                        args.family,
                        args.child,
                        report["items"],
                    )
        write_report(args.output, report)
        return {"state": "scanned", "items": len(report["items"]), "next": bool(report["next"])}
    if args.action == "prepare":
        edits = TypeAdapter(list[HistoricalEdit]).validate_python(read_json(args.edits))
        with database.session_factory() as db:
            manifest = build_manifest(db, args.family, args.child, edits)
        write_report(args.output, manifest)
        return {
            "state": "prepared",
            "digest": manifest_digest(manifest),
            "changes": len(manifest["changes"]),
            "pending_items": len(manifest["pending"]),
            "pending_rules": sum(len(item["pending_rules"]) for item in manifest["changes"]),
        }
    with database.session_factory.begin() as db:
        if args.action == "apply":
            if not args.backup_reference.strip():
                raise ValueError("backup_reference_required")
            manifest = read_json(args.manifest)
            if (manifest.get("family_id"), manifest.get("child_id")) != (args.family, args.child):
                raise KnowledgeRepairConflict("manifest_scope_changed")
            state = apply_manifest(db, manifest, args.approved_digest)
        else:
            state = rollback_manifest(db, args.family, args.child, args.approved_digest)
    return {"state": state, "digest": args.approved_digest}


def main() -> None:
    args = arguments()
    database_url = os.environ.get("PUSH_KIDS_HISTORICAL_DATABASE_URL")
    if not database_url:
        raise SystemExit("historical_database_not_configured")
    try:
        database = Database(Settings(PUSH_KIDS_DATABASE_URL=database_url))
        database.create_schema(verify_only=True)
        print(json.dumps(run(args, database), sort_keys=True))
    except KnowledgeRepairConflict as exc:
        raise SystemExit(str(exc)) from None
    except (OSError, KeyError, TypeError, ValueError, ValidationError, SQLAlchemyError) as exc:
        # SQL errors and Pydantic errors may include raw values from the private reports.
        raise SystemExit(f"historical_rebuild_failed: {type(exc).__name__}") from None


if __name__ == "__main__":
    main()
