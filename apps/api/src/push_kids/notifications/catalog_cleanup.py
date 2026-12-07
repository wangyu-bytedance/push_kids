"""Narrow review-digest cleanup; activity reminders and member settings survive."""

from sqlalchemy import case, delete, func, select
from sqlalchemy.orm import Session

from push_kids.persistence.models import (
    Child,
    NotificationDelivery,
    NotificationDeliveryChild,
    NotificationType,
)
from push_kids.platform.errors import ConflictError, NotFoundError
from push_kids.platform.time import utcnow

_DIGEST_CAP = 1000


def preflight_catalog_cleanup(db: Session, family_id: str, child_id: str) -> list[str]:
    """Return exact disposable digest IDs or reject ambiguous/leased ownership.

    Legacy unscoped family digests cannot prove exclusion of the target child, so
    maintenance must stop for explicit reconciliation. Mixed-child digests are
    rejected rather than deleting a sibling's learning notification.
    """
    child = db.scalar(select(Child.id).where(Child.family_id == family_id, Child.id == child_id))
    if child is None:
        raise NotFoundError("child_not_found")
    foreign = db.scalar(
        select(NotificationDelivery.id)
        .join(
            NotificationDeliveryChild,
            NotificationDeliveryChild.delivery_id == NotificationDelivery.id,
        )
        .where(
            NotificationDeliveryChild.child_id == child_id,
            NotificationDelivery.type == NotificationType.review_digest.value,
            NotificationDelivery.family_id != family_id,
        )
        .limit(1)
    )
    if foreign is not None:
        raise ConflictError("catalog_notification_cross_scope_reference")
    # Aggregate ownership in SQL: no payloads or unbounded child lists are read.
    rows = list(
        db.execute(
            select(
                NotificationDelivery.id,
                NotificationDelivery.state,
                NotificationDelivery.lease_until,
                func.count(NotificationDeliveryChild.id),
                func.sum(case((NotificationDeliveryChild.child_id == child_id, 1), else_=0)),
            )
            .outerjoin(
                NotificationDeliveryChild,
                NotificationDeliveryChild.delivery_id == NotificationDelivery.id,
            )
            .where(
                NotificationDelivery.family_id == family_id,
                NotificationDelivery.type == NotificationType.review_digest.value,
            )
            .group_by(
                NotificationDelivery.id,
                NotificationDelivery.state,
                NotificationDelivery.lease_until,
            )
            .order_by(NotificationDelivery.id)
            .limit(_DIGEST_CAP + 1)
        )
    )
    if len(rows) > _DIGEST_CAP:
        raise ConflictError("catalog_notification_scope_limit")
    target: list[str] = []
    now = utcnow()
    for delivery_id, state, lease_until, scope_count, target_count in rows:
        if scope_count == 0:
            raise ConflictError("catalog_notification_unscoped_digest")
        if not target_count:
            continue
        if scope_count != 1:
            raise ConflictError("catalog_notification_mixed_digest")
        if state == "sending" and lease_until is not None and lease_until > now:
            raise ConflictError("catalog_notification_active_lease")
        target.append(delivery_id)
    return target


def purge_catalog_cleanup(db: Session, family_id: str, child_id: str) -> None:
    """Delete only exact target-child review digests within the caller transaction."""
    child = db.scalar(
        select(Child)
        .where(
            Child.family_id == family_id,
            Child.id == child_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if child is None:
        raise NotFoundError("child_not_found")
    if not child.active or not child.deleting:
        raise ConflictError("catalog_maintenance_required")
    delivery_ids = preflight_catalog_cleanup(db, family_id, child_id)
    if not delivery_ids:
        return
    db.execute(
        delete(NotificationDeliveryChild).where(
            NotificationDeliveryChild.delivery_id.in_(delivery_ids),
        )
    )
    db.execute(
        delete(NotificationDelivery).where(
            NotificationDelivery.family_id == family_id,
            NotificationDelivery.id.in_(delivery_ids),
            NotificationDelivery.type == NotificationType.review_digest.value,
        )
    )
