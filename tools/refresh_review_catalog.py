"""Prepare, apply, inspect or restore a single scoped and approved catalog manifest."""

import argparse
import json
import os
import sys
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps/api/src"))

from push_kids.knowledge.catalog_refresh import (  # noqa: E402
    CatalogTarget,
    apply_catalog,
    catalog_baseline,
    rollback_catalog,
)
from push_kids.knowledge.historical_models import HistoricalReviewBatch  # noqa: E402
from push_kids.knowledge.historical_rebuild import manifest_digest  # noqa: E402
from push_kids.knowledge.maintenance import KnowledgeRepairConflict  # noqa: E402
from push_kids.persistence.models import (  # noqa: E402
    KnowledgeItem,
    ReviewFeedback,
    ReviewHistoryLink,
    ReviewItem,
)
from push_kids.platform.config import Settings  # noqa: E402
from push_kids.platform.database import Database  # noqa: E402

REVISION = "SPEC-20261206-THREE-SUBJECT-REFRESH-01"
PRIVATE_FILE_LIMIT = 1024 * 1024


def read_private(path: Path) -> dict:
    with path.open("rb") as stream:
        raw = stream.read(PRIVATE_FILE_LIMIT + 1)
    if len(raw) > PRIVATE_FILE_LIMIT:
        raise ValueError("catalog_input_limit")
    data = json.loads(raw)
    if not isinstance(data, dict) or data.get("revision") != REVISION:
        raise ValueError("catalog_spec_revision_mismatch")
    return data


def write_private(path: Path, payload: dict) -> None:
    handle = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(handle, "w") as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def verify_catalog(db, family: str, child: str, digest: str) -> dict:
    journal = db.scalar(
        select(HistoricalReviewBatch).where(
            HistoricalReviewBatch.family_id == family,
            HistoricalReviewBatch.child_id == child,
            HistoricalReviewBatch.id == digest,
        )
    )
    if journal is None:
        raise ValueError("catalog_batch_missing")
    saved = json.loads(journal.rollback_json)
    targets = set(saved["targets"].values())
    link_statement = select(func.count(ReviewHistoryLink.target_knowledge_id)).where(
        ReviewHistoryLink.family_id == family,
        ReviewHistoryLink.child_id == child,
        ReviewHistoryLink.target_knowledge_id.in_(targets),
    )
    feedback_statement = (
        select(func.count(ReviewFeedback.id))
        .join(ReviewItem, ReviewItem.id == ReviewFeedback.review_item_id)
        .where(
            ReviewFeedback.family_id == family,
            ReviewItem.family_id == family,
            ReviewItem.child_id == child,
        )
    )
    return {
        "status": journal.state,
        "catalog_targets_active": db.scalar(
            select(func.count(KnowledgeItem.id)).where(
                KnowledgeItem.family_id == family,
                KnowledgeItem.child_id == child,
                KnowledgeItem.id.in_(targets),
                KnowledgeItem.review_status == "normal",
            )
        ),
        "links": db.scalar(link_statement),
        "original_feedback_count": db.scalar(feedback_statement),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    prepare = commands.add_parser("prepare")
    prepare.add_argument("recipe", type=Path)
    prepare.add_argument("manifest", type=Path)
    for action in ("apply", "verify", "rollback"):
        command = commands.add_parser(action)
        command.add_argument("manifest", type=Path)
        command.add_argument("--digest", required=True)
    args = parser.parse_args()
    settings = Settings()
    database = Database(settings)
    if args.action in {"apply", "rollback"}:
        if database.engine.dialect.name == "mysql":
            database.verify_cloud_schema()
        elif database.engine.dialect.name != "sqlite":
            raise ValueError("unsupported_catalog_database")
    with database.session_factory.begin() as db:
        if args.action == "prepare":
            if database.engine.dialect.name == "mysql":
                db.execute(text("SET TRANSACTION READ ONLY"))
            manifest = read_private(args.recipe)
            family, child = manifest["family"], manifest["child"]
            for target in manifest["targets"]:
                CatalogTarget.model_validate(target)
            manifest["baseline"] = catalog_baseline(db, family, child)
            write_private(args.manifest, manifest)
            result = {"digest": manifest_digest(manifest), "targets": len(manifest["targets"])}
        else:
            manifest = read_private(args.manifest)
            if manifest_digest(manifest) != args.digest:
                raise ValueError("catalog_manifest_digest_mismatch")
            family, child = manifest["family"], manifest["child"]
            if args.action == "apply":
                result = apply_catalog(db, manifest, args.digest)
            elif args.action == "rollback":
                result = {"status": rollback_catalog(db, family, child, args.digest)}
            else:
                if database.engine.dialect.name == "mysql":
                    db.execute(text("SET TRANSACTION READ ONLY"))
                result = verify_catalog(db, family, child, args.digest)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except KnowledgeRepairConflict as error:
        sys.exit(str(error))
    except (SQLAlchemyError, ValidationError, OSError, ValueError, RuntimeError) as error:
        sys.exit(type(error).__name__)
