"""Scoped material locks, private media checks and input revision guards."""

import logging
from collections.abc import Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import CursorResult, and_, select, update
from sqlalchemy.orm import Session

from push_kids.material_analysis.contracts import (
    ActorScope,
    InputBinding,
    SourceSnapshot,
)
from push_kids.material_analysis.models import (
    MaterialInput,
    MaterialPage,
)
from push_kids.material_analysis.queries import MaterialReader, StaleRevision
from push_kids.persistence.models import (
    AgentJob,
    Child,
    Family,
    FamilyMember,
    LearningSubmission,
    MediaObject,
    SubmissionMedia,
    WeChatActorBinding,
)
from push_kids.platform.context import RequestContext
from push_kids.platform.database import begin_sqlite_write
from push_kids.platform.errors import ForbiddenError, NotFoundError
from push_kids.platform.time import utcnow


def scoped(table: Any, scope: ActorScope):
    return and_(table.family_id == scope.family_id, table.child_id == scope.child_id)


def lock_batch(
    db: Session, scope: ActorScope, batch: str, *, allow_cancelled_replay: bool = False
) -> tuple[LearningSubmission, AgentJob | None]:
    """Called on a fresh transaction or after request_context took the outer locks."""
    begin_sqlite_write(db)
    family = db.scalar(
        select(Family)
        .where(Family.id == scope.family_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if family and (family.status != "active" or family.id != scope.family_id):
        raise ForbiddenError("家庭不可写")
    if scope.actor_id != "local":
        member = db.execute(
            select(FamilyMember.id, FamilyMember.family_id, WeChatActorBinding.family_id)
            .join(WeChatActorBinding, FamilyMember.actor_binding_id == WeChatActorBinding.id)
            .where(
                FamilyMember.family_id == scope.family_id,
                FamilyMember.id == scope.actor_id,
                FamilyMember.status == "active",
                FamilyMember.role.in_(("manager", "editor")),
                WeChatActorBinding.family_id == scope.family_id,
                WeChatActorBinding.status == "active",
            )
            .with_for_update()
        ).one_or_none()
        if (
            not family
            or not member
            or tuple(member) != (scope.actor_id, scope.family_id, scope.family_id)
        ):
            raise ForbiddenError("材料操作授权已失效")
    child = db.scalar(
        select(Child)
        .where(Child.family_id == scope.family_id, Child.id == scope.child_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if (
        not child
        or child.deleting
        or (child.id, child.family_id) != (scope.child_id, scope.family_id)
    ):
        raise NotFoundError("档案不可用")
    job = db.scalar(
        select(AgentJob)
        .where(AgentJob.family_id == scope.family_id, AgentJob.submission_id == batch)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    sub = db.scalar(
        select(LearningSubmission)
        .where(scoped(LearningSubmission, scope), LearningSubmission.id == batch)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if (
        not sub
        or (sub.id, sub.family_id, sub.child_id) != (batch, scope.family_id, scope.child_id)
        or (sub.state == "cancelled" and not allow_cancelled_replay)
    ):
        raise NotFoundError("材料不可用")
    if sub.intake_kind == "mistake" and not child.active:
        raise ForbiddenError("归档档案不能写入错题")
    return sub, job


def active_input(db: Session, scope: ActorScope, batch: str) -> MaterialInput:
    current = db.scalar(
        select(MaterialInput)
        .where(
            scoped(MaterialInput, scope),
            MaterialInput.submission_id == batch,
            MaterialInput.active.is_(True),
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if not current or (current.submission_id, current.family_id, current.child_id) != (
        batch,
        scope.family_id,
        scope.child_id,
    ):
        raise NotFoundError("没有找到材料")
    return current


def _verify_media(
    db: Session, scope: ActorScope, batch: str, pages: Sequence[SourceSnapshot]
) -> None:
    m = SubmissionMedia
    rows = db.execute(
        select(m, MediaObject)
        .outerjoin(
            MediaObject,
            and_(
                MediaObject.id == m.media_object_id,
                MediaObject.family_id == scope.family_id,
                MediaObject.submission_id == batch,
            ),
        )
        .where(m.submission_id == batch)
        .order_by(m.sort_order, m.created_at, m.id)
        .limit(10)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).all()
    if len(rows) != len(pages) or len(rows) > 9:
        raise StaleRevision("材料数量有变化")
    for index, ((media, obj), snap) in enumerate(zip(rows, pages, strict=True), 1):
        if (snap.page.page_ordinal, snap.batch_id, snap.page.media_id) != (
            index,
            batch,
            media.id,
        ) or media.submission_id != batch:
            raise StaleRevision("材料顺序有变化")
        if media.media_object_id:
            if not obj or (
                obj.id,
                obj.family_id,
                obj.submission_id,
                obj.state,
                obj.storage_ref,
                obj.sha256,
            ) != (
                media.media_object_id,
                scope.family_id,
                batch,
                "claimed",
                media.path,
                snap.content_digest,
            ):
                raise StaleRevision("题图已变化")
        elif str(media.path).rsplit("/", 1)[-1].split(".")[0] != snap.content_digest:
            raise StaleRevision("题图已变化")


def _lease(
    db: Session, binding: InputBinding, job_id: str, attempt: int, lease: datetime
) -> MaterialInput:
    scope = binding.actor
    sub, job = lock_batch(db, scope, binding.batch_id)
    current = active_input(db, scope, binding.batch_id)
    if (
        not job
        or job.id != job_id
        or job.family_id != scope.family_id
        or job.submission_id != binding.batch_id
        or job.state != "running"
        or type(attempt) is not int
        or not 1 <= attempt <= 3
        or job.attempts != attempt
        or job.lease_until != lease
        or lease <= utcnow()
        or sub.state != "analyzing"
        or sub.intake_kind != binding.kind
        or sub.intake_actor != scope.actor_id
        or sub.occurred_at != binding.occurred_at
        or sub.created_at != binding.created_at
        or (binding.kind == "learning" and sub.input_text != current.text_snapshot)
        or current.actor_id != scope.actor_id
        or current.revision != binding.revision
        or current.digest != binding.digest
        or current.authorization != binding.authorization
        or current.proposal_revision != binding.proposal_revision
        or current.phase not in ("queued", "processing")
    ):
        raise StaleRevision("处理任务已失效")
    return current


def _pages(db: Session, scope: ActorScope, item: MaterialInput) -> list[MaterialPage]:
    rows = list(
        db.scalars(
            select(MaterialPage)
            .where(scoped(MaterialPage, scope), MaterialPage.input_id == item.id)
            .order_by(MaterialPage.ordinal)
            .limit(10)
        )
    )
    snapshots = [SourceSnapshot.model_validate_json(p.snapshot) for p in rows]
    if any(
        (p.media_id, p.ordinal, item.revision) != (s.page.media_id, s.page.page_ordinal, s.revision)
        for p, s in zip(rows, snapshots, strict=True)
    ):
        raise StaleRevision("材料快照已变化")
    _verify_media(db, scope, item.submission_id, snapshots)
    return rows


def _increment(db: Session, scope: ActorScope, item: MaterialInput, expected: int) -> int:
    if type(expected) is not int or expected < 0 or item.cancel_revision != expected:
        raise StaleRevision("取消范围已变化")
    if expected >= 2147483647:
        logging.getLogger(__name__).error("material_cancel_revision_exhausted")
        raise StaleRevision("取消版本已达上限")
    changed = db.execute(
        update(MaterialInput)
        .where(
            scoped(MaterialInput, scope),
            MaterialInput.id == item.id,
            MaterialInput.active.is_(True),
            MaterialInput.revision == item.revision,
            MaterialInput.cancel_revision == expected,
        )
        .values(cancel_revision=expected + 1)
        .execution_options(synchronize_session="evaluate")
    )
    if not isinstance(changed, CursorResult) or changed.rowcount != 1:
        raise StaleRevision("取消范围已变化")
    return expected + 1


def _read_input(
    db: Session,
    scope: ActorScope,
    batch_id: str,
    revision: int | None,
    *,
    lock: bool = False,
    historical_input_id: str | None = None,
) -> tuple[MaterialInput, LearningSubmission]:
    if lock:
        sub, _ = lock_batch(db, scope, batch_id)
        item = active_input(db, scope, batch_id)
        if (revision is not None and item.revision != revision) or item.phase in (
            "cancelled",
            "stale",
        ):
            raise StaleRevision("材料版本已变化")
        return item, sub
    authorize_reader(db, scope)
    context = RequestContext(
        scope.family_id, None, None, None, member_id=scope.actor_id, role="viewer"
    )
    reader = MaterialReader(
        db, context, scope.child_id, batch_id, revision, historical_input_id=historical_input_id
    )
    return reader.current, reader.submission


def authorize_reader(db: Session, scope: ActorScope) -> None:
    if scope.actor_id != "local":
        member = db.execute(
            select(FamilyMember.id, FamilyMember.family_id)
            .join(WeChatActorBinding, FamilyMember.actor_binding_id == WeChatActorBinding.id)
            .where(
                FamilyMember.family_id == scope.family_id,
                FamilyMember.id == scope.actor_id,
                FamilyMember.status == "active",
                WeChatActorBinding.family_id == scope.family_id,
                WeChatActorBinding.status == "active",
            )
        ).one_or_none()
        if not member or tuple(member) != (scope.actor_id, scope.family_id):
            raise ForbiddenError("材料读取授权已失效")
