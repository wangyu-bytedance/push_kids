"""Apply a sealed, parent-authorized catalog-content proposal without replanning."""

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
from push_kids.knowledge import catalog_detail_backfill  # noqa: E402
from push_kids.persistence.models import Base  # noqa: E402
from push_kids.review_worksheets.catalog_details import guard_selected_questions  # noqa: E402
from sqlalchemy import select  # noqa: E402

from tools.reset_learning_catalog import database, private_read, private_write  # noqa: E402


def protected(db, manifest: dict) -> dict:
    """Protect the complete database except this batch's authored content/receipt."""
    family, child = manifest["family"], manifest["child"]
    result = audit(db, family, child, [])
    mutable = {
        "knowledge_review_materials",
        "knowledge_review_questions",
        "historical_review_batches",
    }
    result["scope"] = {k: v for k, v in result["scope"].items() if k not in mutable}
    material_ids = [t["material_id"] for t in manifest["targets"]]
    for name in mutable:
        table = Base.metadata.tables[name]
        condition = (table.c.family_id == family) & (table.c.child_id == child)
        if name == "knowledge_review_materials":
            condition &= table.c.id.not_in(material_ids)
        elif name == "knowledge_review_questions":
            condition &= table.c.material_id.not_in(material_ids)
        else:
            condition &= table.c.id != manifest["digest"]
        rows = list(db.execute(select(table).where(condition).limit(CAP + 1)).mappings())
        if len(rows) > CAP:
            raise ValueError("catalog_detail_protection_cap")
        result["scope"][name] = {
            "count": len(rows),
            "sha256": digest(sorted(digest(dict(r)) for r in rows)),
        }
    return result


def check_protected(db, envelope: dict) -> None:
    if protected(db, envelope["content"]) != envelope["protected"]:
        raise ValueError("catalog_detail_protected_drift")


def check_source_preimage(content: dict, source: dict) -> None:
    """Do not silently rebase an editorial proposal over a newer parent edit."""
    expected = source["expected_content"]
    if set(expected) != {m["id"] for m in content["before"]["materials"]}:
        raise ValueError("catalog_detail_source_scope")
    for material in content["before"]["materials"]:
        old = expected[material["id"]]
        if (
            any(material[k] != old[k] for k in ("revision", "edit_version", "status"))
            or json.loads(material["rules_json"]) != old["rules"]
            or json.loads(material["exam_points_json"]) != old["points"]
        ):
            raise ValueError("catalog_detail_source_preimage")
        actual = {
            q["id"]: (
                q["ordinal"],
                q["exam_point_id"],
                q["exam_point_label"],
                q["prompt"],
                q["answer"],
                q["explanation"],
            )
            for q in content["before"]["questions"]
            if q["material_id"] == material["id"]
        }
        previous = {
            q["id"]: (
                q["ordinal"],
                q["point_id"],
                q["point"],
                q["prompt"],
                q["answer"],
                q["explanation"],
            )
            for q in old["questions"]
        }
        if actual != previous:
            raise ValueError("catalog_detail_source_preimage")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "dry-run", "apply", "verify", "rollback"))
    parser.add_argument("--source", type=Path)
    parser.add_argument("--prepared", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    paths = [args.prepared.resolve(), args.output.resolve()]
    if args.source:
        paths.append(args.source.resolve())
    if len(set(paths)) != len(paths):
        parser.error("source, prepared and output must be different paths")
    store = None
    committed = False
    try:
        store = database()
        store.verify_cloud_schema(verify_triggers=True)
        if args.mode == "prepare":
            if args.source is None or args.prepared.exists():
                raise ValueError("catalog_detail_new_prepare_required")
            source = json.loads(private_read(args.source))
            with store.session_factory() as db:
                content = catalog_detail_backfill.prepare(
                    db,
                    source["family"],
                    source["child"],
                    source["source_digest"],
                    source["targets"],
                    expected_knowledge_ids=source["expected_knowledge_ids"],
                )
                check_source_preimage(content, source)
                envelope: dict[str, Any] = {
                    "content": content,
                    "protected": protected(db, content),
                    "content_source_digest": source["content_source_digest"],
                }
                envelope["digest"] = digest(envelope)
                private_write(args.prepared, envelope)
            result = {"state": "prepared", "digest": envelope["digest"], "writes": 0}
        else:
            envelope = json.loads(private_read(args.prepared))
            expected = envelope.pop("digest")
            if digest(envelope) != expected:
                raise ValueError("catalog_detail_envelope_digest")
            envelope["digest"] = expected
            if args.mode == "verify":
                with store.session_factory() as db:
                    result = catalog_detail_backfill.verify(db, envelope["content"])
                    check_protected(db, envelope)
            else:
                with store.session_factory() as db:
                    check_protected(db, envelope)
                    operation = (
                        catalog_detail_backfill.rollback
                        if args.mode == "rollback"
                        else catalog_detail_backfill.apply
                    )
                    result = operation(
                        db, envelope["content"], selection_guard=guard_selected_questions
                    )
                    check_protected(db, envelope)
                    if args.mode == "dry-run":
                        db.rollback()
                    else:
                        db.commit()
                        committed = True
                if args.mode == "dry-run":
                    result = {**result, "state": "dry_run_rolled_back", "writes_committed": 0}
                elif args.mode != "rollback":
                    with store.session_factory() as db:
                        verification = catalog_detail_backfill.verify(db, envelope["content"])
                        check_protected(db, envelope)
                    result = {**result, "verification": verification, "database_committed": True}
                else:
                    result = {**result, "database_committed": True}
        private_write(args.output, result)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except Exception as error:
        code = str(error)
        if not re.fullmatch(r"catalog_details?_[a-z_]+", code):
            code = "catalog_detail_" + type(error).__name__.lower()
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
