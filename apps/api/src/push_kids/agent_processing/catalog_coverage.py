"""Closed coverage suspension for the explicitly fixed parent catalog."""

from datetime import datetime
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.persistence.models import KnowledgeCoverageJob, KnowledgeItem


def suspend_catalog_coverage(
    db: Session,
    family: str,
    child: str,
    knowledge_ids: set[str],
    *,
    reason: str,
    suspended_at: datetime,
) -> None:
    if len(knowledge_ids) > 1000 or reason not in {"catalog_reset_frozen", "parent_catalog_fixed"}:
        raise ValueError("catalog_coverage_scope")
    if suspended_at.tzinfo is None:
        raise ValueError("catalog_coverage_time")
    rows = list(
        db.scalars(
            select(KnowledgeItem)
            .where(
                KnowledgeItem.id.in_(knowledge_ids),
                KnowledgeItem.family_id == family,
                KnowledgeItem.child_id == child,
            )
            .limit(1001)
        )
    )
    if {row.id for row in rows} != knowledge_ids:
        raise ValueError("catalog_coverage_scope")
    jobs = list(
        db.scalars(
            select(KnowledgeCoverageJob)
            .where(
                KnowledgeCoverageJob.knowledge_item_id.in_(knowledge_ids),
            )
            .order_by(KnowledgeCoverageJob.id)
            .limit(1001)
            .with_for_update()
        )
    )
    if len(jobs) > 1000 or any(
        job.family_id != family or job.child_id != child or job.state == "running" for job in jobs
    ):
        raise ValueError("catalog_coverage_in_flight_or_foreign")
    existing = {job.knowledge_item_id for job in jobs}
    for job in jobs:
        if job.state == "queued":
            job.state = "cancelled"
            job.error_code = reason
            job.lease_token = None
    for knowledge in rows:
        if knowledge.id not in existing:
            db.add(
                KnowledgeCoverageJob(
                    id=str(
                        uuid5(
                            NAMESPACE_URL,
                            f"catalog-reset:{family}:{child}:{knowledge.id}:{suspended_at.isoformat()}",
                        )
                    ),
                    family_id=family,
                    child_id=child,
                    knowledge_item_id=knowledge.id,
                    state="cancelled",
                    error_code=reason,
                    available_at=suspended_at,
                )
            )
    db.flush()
