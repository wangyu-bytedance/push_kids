"""Content-free commit marker for the approved catalog replacement.

Reuses the existing batch receipt table without keeping old learning content or
adding schema. Only new IDs, counts, phase and the approved batch digest persist.
"""

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.knowledge.historical_models import HistoricalReviewBatch

KIND = "catalog-reset-receipt-v1"


def get_receipt(db: Session, family: str, child: str, batch_digest: str) -> dict | None:
    row = db.scalar(
        select(HistoricalReviewBatch).where(
            HistoricalReviewBatch.id == batch_digest,
            HistoricalReviewBatch.family_id == family,
            HistoricalReviewBatch.child_id == child,
        )
    )
    if row is None:
        return None
    if row.family_id != family or row.child_id != child:
        raise ValueError("catalog_receipt_scope")
    payload = json.loads(row.rollback_json)
    if payload.get("kind") != KIND or payload.get("digest") != batch_digest:
        raise ValueError("catalog_receipt_kind")
    return {**payload, "state": row.state}


def record_commit(
    db: Session,
    family: str,
    child: str,
    batch_digest: str,
    bindings: dict,
    confirmed_at: str,
    start_on: str,
) -> None:
    if get_receipt(db, family, child, batch_digest) is not None:
        raise ValueError("catalog_receipt_exists")
    db.add(
        HistoricalReviewBatch(
            id=batch_digest,
            family_id=family,
            child_id=child,
            state="pending_verify",
            rollback_json=json.dumps(
                {
                    "kind": KIND,
                    "digest": batch_digest,
                    "new_ids": bindings,
                    "confirmed_at": confirmed_at,
                    "start_on": start_on,
                },
                separators=(",", ":"),
            ),
        )
    )
    db.flush()


def mark_verified(db: Session, family: str, child: str, batch_digest: str) -> None:
    receipt = get_receipt(db, family, child, batch_digest)
    if receipt is None or receipt["state"] != "pending_verify":
        raise ValueError("catalog_receipt_not_pending")
    row = db.scalar(
        select(HistoricalReviewBatch).where(
            HistoricalReviewBatch.id == batch_digest,
            HistoricalReviewBatch.family_id == family,
            HistoricalReviewBatch.child_id == child,
        )
    )
    if row is None:
        raise ValueError("catalog_receipt_missing")
    row.state = "verified"
