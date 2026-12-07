"""Keep a frozen catalog's new work unclaimable until verified unfreeze."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.knowledge.review_materials import queue_now
from push_kids.knowledge.review_models import ReviewMaterial

HOLD_UNTIL = datetime(9999, 1, 1, tzinfo=UTC)


def hold_catalog_material(material: ReviewMaterial) -> None:
    if material.status != "queued" or material.attempts:
        raise ValueError("catalog_material_not_fresh")
    material.available_at = HOLD_UNTIL


def activate_catalog_materials(
    db: Session, family: str, child: str, batch_digest: str, knowledge_ids: set[str]
) -> None:
    rows = list(
        db.scalars(
            select(ReviewMaterial)
            .where(
                ReviewMaterial.family_id == family,
                ReviewMaterial.child_id == child,
                ReviewMaterial.knowledge_id.in_(knowledge_ids),
            )
            .limit(127)
            .with_for_update()
        )
    )
    if len(knowledge_ids) != 126 or len(rows) != 126:
        raise ValueError("catalog_material_activation_scope")
    if any(
        row.source_key != f"h:{row.knowledge_id}:catalog-reset:{batch_digest}"
        or row.status != "queued"
        or row.available_at != HOLD_UNTIL
        or row.attempts
        or row.lease_token
        or row.lease_until
        for row in rows
    ):
        raise ValueError("catalog_material_activation_state")
    now = queue_now()
    for row in rows:
        row.available_at = now
    db.flush()
