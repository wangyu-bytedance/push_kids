"""Public material transaction participants. Mutations use the caller’s transaction."""

from collections.abc import Callable, Sequence
from hashlib import sha256

from sqlalchemy import LargeBinary, and_, case, cast, delete, func, select
from sqlalchemy.orm import Session, aliased
from sqlalchemy.sql import SQLColumnExpression
from sqlalchemy.sql.selectable import Exists

from push_kids.material_analysis.access import (
    _increment,
    _read_input,
    _verify_media,
    authorize_reader,
)
from push_kids.material_analysis.access import active_input as active_input
from push_kids.material_analysis.access import lock_batch as lock_batch
from push_kids.material_analysis.access import scoped as scoped
from push_kids.material_analysis.books import freeze_book as freeze_book
from push_kids.material_analysis.books import read_book as read_book
from push_kids.material_analysis.contracts import (
    ActorScope,
    Batch,
    BatchSnapshot,
    Continuation,
    InputBinding,
    SourceRef,
    SourceSnapshot,
)
from push_kids.material_analysis.evidence import (
    QuestionEvidence,
)
from push_kids.material_analysis.execution import fail_shard as fail_shard
from push_kids.material_analysis.execution import finish_analysis as finish_analysis
from push_kids.material_analysis.execution import publish_shard as publish_shard
from push_kids.material_analysis.execution import queue_retry as queue_retry
from push_kids.material_analysis.execution import reserve_shard as reserve_shard
from push_kids.material_analysis.execution import resume_analysis as resume_analysis
from push_kids.material_analysis.location import independent_units as independent_units
from push_kids.material_analysis.location import require_location
from push_kids.material_analysis.location import seal_location as seal_location
from push_kids.material_analysis.models import (
    MaterialBook,
    MaterialField,
    MaterialInput,
    MaterialPage,
    MaterialQuestion,
    MaterialRun,
    MaterialSource,
)
from push_kids.material_analysis.nodes import load_context
from push_kids.material_analysis.queries import StaleRevision, encoded
from push_kids.material_analysis.target_completion import require_completion
from push_kids.persistence.models import (
    Child,
    Family,
    LearningSubmission,
)
from push_kids.platform.errors import DependencyError, ForbiddenError, NotFoundError
from push_kids.platform.time import utcnow


def purge_education(db: Session, family_id: str, child_id: str | None) -> None:
    """Existing deletion worker only, after it validates and locks the deletion request."""
    if db.info.get("education_schema_ready") is False:
        return
    if not family_id or child_id == "":
        raise ForbiddenError("清理范围无效")
    if child_id is None:
        locked = db.scalar(
            select(Family.id)
            .where(Family.id == family_id, Family.status == "deleting")
            .with_for_update()
        )
        if locked != family_id:
            raise ForbiddenError("家庭尚未冻结")
    else:
        child = db.execute(
            select(Child.family_id, Child.id)
            .where(Child.family_id == family_id, Child.id == child_id, Child.deleting.is_(True))
            .with_for_update()
        ).one_or_none()
        if not child or tuple(child) != (family_id, child_id):
            raise ForbiddenError("档案尚未冻结")
    # Keep the normal leading index, plus a byte-exact check for MySQL's folded collation.
    for table in (
        MaterialField,
        MaterialSource,
        MaterialRun,
        MaterialQuestion,
        MaterialBook,
        MaterialPage,
        MaterialInput,
    ):
        filters = [
            table.family_id == family_id,
            cast(table.family_id, LargeBinary) == family_id.encode(),
        ]
        if child_id is not None:
            filters.extend(
                [table.child_id == child_id, cast(table.child_id, LargeBinary) == child_id.encode()]
            )
        statement = delete(table).where(*filters).execution_options(synchronize_session=False)
        if table is MaterialQuestion:
            db.execute(statement.where(MaterialQuestion.parent_id.is_not(None)))
            statement = statement.where(MaterialQuestion.parent_id.is_(None))
        db.execute(statement)


def has_education_input(
    submission_id: str | SQLColumnExpression[str | None],
    family_id: str | SQLColumnExpression[str | None],
    child_id: str | SQLColumnExpression[str | None] | None = None,
) -> Exists:
    """For schema-ready legacy exclusion only. Keep cancelled and superseded media protected."""
    material = aliased(MaterialInput)
    query = select(material.id).where(
        material.submission_id == submission_id, material.family_id == family_id
    )
    if child_id is not None:
        query = query.where(material.child_id == child_id)
    return query.correlate_except(material).exists()


def _upload_digest(
    scope: ActorScope, sub: LearningSubmission, count: int, authorization: str
) -> str:
    return sha256(
        encoded(
            [
                "uploading",
                scope.model_dump(),
                sub.id,
                sub.intake_kind,
                count,
                authorization,
                sub.input_text,
            ]
        )
    ).hexdigest()


def _initial_input(db: Session, scope: ActorScope, batch_id: str) -> MaterialInput | None:
    return db.scalar(
        select(MaterialInput)
        .where(
            scoped(MaterialInput, scope),
            MaterialInput.submission_id == batch_id,
            MaterialInput.revision == 1,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )


def begin_upload(
    db: Session,
    scope: ActorScope,
    batch_id: str,
    *,
    expected_media_count: int,
    authorization: str | None = None,
) -> str:
    """No task is allowed while the upload placeholder is the active revision."""
    sub, job = lock_batch(db, scope, batch_id)
    if (
        type(expected_media_count) is not int
        or not 1 <= expected_media_count <= 9
        or sub.state != "queued"
        or not sub.occurred_at
        or sub.occurred_at > utcnow()
        or job
        or sub.intake_actor != scope.actor_id
        or (sub.intake_kind == "learning" and authorization not in ("manual_confirm", "auto"))
        or (
            sub.intake_kind == "mistake"
            and (authorization is not None or sub.input_text is not None)
        )
        or sub.intake_kind not in ("mistake", "learning")
        or sub.input_text
        and len(sub.input_text) > 4000
        or _initial_input(db, scope, batch_id) is not None
    ):
        raise StaleRevision("上传请求已失效")
    pending = authorization or "pending"
    row = MaterialInput(
        family_id=scope.family_id,
        child_id=scope.child_id,
        submission_id=batch_id,
        actor_id=scope.actor_id,
        revision=1,
        proposal_revision=0,
        decision_revision=0,
        authorization=pending,
        digest=_upload_digest(scope, sub, expected_media_count, pending),
        phase="uploading",
        text_snapshot=sub.input_text,
        active=True,
    )
    db.add(row)
    db.flush()
    return row.id


def freeze_input(
    db: Session, binding: InputBinding, pages: Sequence[SourceSnapshot], *, text: str | None
) -> str:
    """Freeze the completed upload under its original owner's authorised transaction."""
    scope = binding.actor
    sub, job = lock_batch(db, scope, binding.batch_id)
    if (
        job is not None
        or binding.revision != 1
        or binding.proposal_revision != 0
        or sub.state != "queued"
        or binding.occurred_at > utcnow()
        or sub.intake_kind != binding.kind
        or sub.intake_actor != scope.actor_id
        or sub.occurred_at != binding.occurred_at
        or sub.created_at != binding.created_at
        or (binding.kind == "mistake" and (text is not None or not pages))
        or (binding.kind == "learning" and text != sub.input_text)
        or not pages
        and not (text and text.strip())
        or text is not None
        and len(text) > 4000
        or any(
            p.revision != binding.revision
            or p.page.page_revision != binding.revision
            or p.transform_origin != "uploaded"
            or p.rotation
            or p.crop
            or p.mirror_before_rotation
            or p.page.width * p.page.height > 16_000_000
            for p in pages
        )
    ):
        raise StaleRevision("输入版本与材料不符")
    _verify_media(db, scope, binding.batch_id, pages)
    initial = _initial_input(db, scope, binding.batch_id)
    if pages:
        pending = binding.authorization if binding.kind == "learning" else "pending"
        if (
            not initial
            or not initial.active
            or initial.phase != "uploading"
            or initial.submission_id != binding.batch_id
            or initial.actor_id != scope.actor_id
            or initial.text_snapshot != text
            or initial.authorization != pending
            or initial.digest != _upload_digest(scope, sub, len(pages), pending)
        ):
            raise StaleRevision("上传计划与实际材料不一致")
        item = initial
        _increment(db, scope, item, item.cancel_revision)
        item.authorization = binding.authorization
        item.digest = binding.digest
        item.phase = "queued"
    else:
        if initial:
            raise StaleRevision("输入已登记")
        item = MaterialInput(
            family_id=scope.family_id,
            child_id=scope.child_id,
            submission_id=binding.batch_id,
            revision=1,
            proposal_revision=0,
            decision_revision=0,
            actor_id=scope.actor_id,
            authorization=binding.authorization,
            digest=binding.digest,
            phase="queued",
            text_snapshot=text,
            active=True,
        )
        db.add(item)
    db.flush()
    for snapshot in pages:
        db.add(
            MaterialPage(
                family_id=scope.family_id,
                child_id=scope.child_id,
                input_id=item.id,
                ordinal=snapshot.page.page_ordinal,
                media_id=snapshot.page.media_id,
                snapshot=snapshot.model_dump_json(),
            )
        )
    db.flush()
    return item.id


def get_evidence(
    db: Session,
    scope: ActorScope,
    batch_id: str,
    revision: int,
    question_ids: Sequence[str],
    *,
    lock: bool = False,
) -> tuple[str, int, dict[str, tuple[str, QuestionEvidence]]]:
    """For a current, server-authenticated actor, never a scope supplied by a client."""
    iid, decision, loaded, _ = get_context(db, scope, batch_id, revision, question_ids, lock=lock)
    return iid, decision, loaded


def get_context(
    db: Session,
    scope: ActorScope,
    batch_id: str,
    revision: int,
    question_ids: Sequence[str],
    *,
    lock: bool = False,
) -> tuple[str, int, dict[str, tuple[str, QuestionEvidence]], dict[str, list[SourceRef]]]:
    """Project direct-parent stems and diagrams separately, preserving their actual owner."""
    if not 1 <= len(question_ids) <= 20 or len(set(question_ids)) != len(question_ids):
        raise ValueError("invalid_input")
    item = _read_input(db, scope, batch_id, revision, lock=lock)[0]
    loaded, shared = load_context(db, scope, item, question_ids, limit=20)
    return item.id, item.decision_revision, loaded, shared


def advance_decision(
    db: Session, scope: ActorScope, batch_id: str, revision: int, *, expected_decision_revision: int
) -> int:
    """One decision transaction advances both clocks exactly once."""
    lock_batch(db, scope, batch_id)
    item = active_input(db, scope, batch_id)
    if (
        item.revision != revision
        or item.phase in ("cancelled", "stale")
        or item.decision_revision != expected_decision_revision
    ):
        raise StaleRevision("核对版本已变化")
    _increment(db, scope, item, item.cancel_revision)
    item.decision_revision += 1
    db.flush()
    return item.decision_revision


def bump_cancel(
    db: Session, scope: ActorScope, batch_id: str, revision: int, *, expected_cancel_revision: int
) -> int:
    """One call by the transaction owner, before changing the pending scope."""
    lock_batch(db, scope, batch_id)
    item = active_input(db, scope, batch_id)
    if item.revision != revision or item.phase in ("stale", "cancelled"):
        raise StaleRevision("材料已变化")
    return _increment(db, scope, item, expected_cancel_revision)


def get_authorization(
    db: Session,
    scope: ActorScope,
    batch_id: str,
    revision: int,
    *,
    target_manifest: tuple[tuple[int, str, str], ...] | None = None,
) -> str:
    item, sub = _read_input(db, scope, batch_id, revision, lock=True)
    if (
        sub.intake_kind != "learning"
        or item.actor_id != scope.actor_id
        or sub.intake_actor != scope.actor_id
    ):
        raise ForbiddenError("学习授权不可用")
    if item.phase not in ("ready", "partial") or item.continuation is not None or item.issue:
        raise StaleRevision("当前材料不支持自动保存")
    if item.authorization == "auto":
        if item.proposal_revision < 1 or db.scalar(
            select(MaterialRun.id)
            .where(
                scoped(MaterialRun, scope),
                MaterialRun.input_id == item.id,
                (MaterialRun.state != "succeeded") | MaterialRun.issue.is_not(None),
            )
            .limit(1)
            .with_for_update()
        ):
            raise StaleRevision("分析尚未完整完成")
        require_location(db, scope, item, lock=True)
        require_completion(db, scope, item, target_manifest)
    return item.authorization


def mark_learning_progress(
    db: Session,
    scope: ActorScope,
    batch_id: str,
    revision: int,
    *,
    remaining: int,
    expected_cancel_revision: int,
) -> int:
    if type(remaining) is not int or not 0 <= remaining <= 400:
        raise ValueError("invalid_input")
    item, sub = _read_input(db, scope, batch_id, revision, lock=True)
    if (
        sub.intake_kind != "learning"
        or item.phase not in ("ready", "partial")
        or item.proposal_revision < 1
    ):
        raise StaleRevision("学习提案已失效")
    version = _increment(db, scope, item, expected_cancel_revision)
    item.phase = "partial" if remaining or item.continuation or item.issue else "committed"
    db.flush()
    return version


def historical_evidence(
    db: Session,
    scope: ActorScope,
    batch_id: str,
    revision: int,
    *,
    input_id: str,
    question_id: str,
    question_row_id: str,
) -> QuestionEvidence:
    """05 checks the live attempt relationship first. No public arbitrary history route."""
    return historical_context(
        db,
        scope,
        batch_id,
        revision,
        input_id=input_id,
        question_id=question_id,
        question_row_id=question_row_id,
    )[0]


def historical_context(
    db: Session,
    scope: ActorScope,
    batch_id: str,
    revision: int,
    *,
    input_id: str,
    question_id: str,
    question_row_id: str,
) -> tuple[QuestionEvidence, list[SourceRef]]:
    """05 supplies the exact active attempt linkage. No parent answers or marks are returned."""
    item, _ = _read_input(db, scope, batch_id, revision, historical_input_id=input_id)
    loaded, shared = load_context(db, scope, item, [question_id], limit=1)
    row_id, node = loaded[question_id]
    if row_id != question_row_id:
        raise NotFoundError("历史题目不可用")
    return node, shared[question_id]


def source_owners(
    db: Session,
    scope: ActorScope,
    batch_id: str,
    revision: int,
    source_ids: Sequence[str],
    *,
    lock: bool = False,
) -> dict[str, tuple[str, str, int]]:
    if not 1 <= len(source_ids) <= 400 or len(set(source_ids)) != len(source_ids):
        raise ValueError("invalid_input")
    item, _ = _read_input(db, scope, batch_id, revision, lock=lock)
    s, q = MaterialSource, MaterialQuestion
    rows = db.execute(
        select(s.id, q.question_id, q.id, q.reading_order)
        .join(q, q.id == s.question_row_id)
        .where(scoped(s, scope), scoped(q, scope), q.input_id == item.id, s.id.in_(source_ids))
        .limit(len(source_ids) + 1)
    )
    result = {sid: (qid, pk, order) for sid, qid, pk, order in rows}
    if set(result) != set(source_ids):
        raise NotFoundError("题目来源不属于当前材料")
    return result


Counts = Callable[[Session, str], tuple[int, int]]


def _project(
    db: Session,
    scope: ActorScope,
    item: MaterialInput,
    sub: LearningSubmission,
    counts: Counts | None,
) -> Batch:
    q = MaterialQuestion
    child = aliased(q)
    parent = (
        select(child.id)
        .where(scoped(child, scope), child.input_id == item.id, child.parent_id == q.id)
        .correlate(q)
        .exists()
    )
    total, parents, units = db.execute(
        select(
            func.count(q.id),
            func.count(case((parent, 1))),
            func.count(case((and_(~parent, q.transcription_status != "no_learning_target"), 1))),
        ).where(scoped(q, scope), q.input_id == item.id)
    ).one()
    pages = []
    for row in db.scalars(
        select(MaterialPage)
        .where(scoped(MaterialPage, scope), MaterialPage.input_id == item.id)
        .order_by(MaterialPage.ordinal)
        .limit(10)
    ):
        snap = SourceSnapshot.model_validate_json(row.snapshot)
        if (row.ordinal, row.media_id, item.revision, sub.id) != (
            snap.page.page_ordinal,
            snap.page.media_id,
            snap.revision,
            snap.batch_id,
        ):
            raise StaleRevision("材料来源已变化")
        pages.append(snap.page)
    if sub.intake_kind == "learning" and item.proposal_revision and counts is None:
        raise DependencyError("候选统计未就绪")
    targets, remaining = counts(db, item.id) if counts and sub.intake_kind == "learning" else (0, 0)
    return Batch.model_validate(
        dict(
            batch_id=sub.id,
            revision=item.revision,
            intake_kind=sub.intake_kind,
            occurred_at=sub.occurred_at,
            created_at=sub.created_at,
            phase=item.phase,
            pages=pages,
            has_text=bool(item.text_snapshot),
            question_count=total,
            target_count=targets,
            remaining=remaining,
            issue=item.issue,
            continuation=Continuation.model_validate_json(item.continuation)
            if item.continuation
            else None,
            proposal_revision=item.proposal_revision,
            decision_revision=item.decision_revision,
            processed_units=units,
            shared_parent_count=parents,
        )
    )


def current_batch(
    db: Session,
    scope: ActorScope,
    batch_id: str,
    revision: int | None = None,
    *,
    lock: bool = False,
    counts: Counts | None = None,
) -> tuple[str, Batch]:
    item, sub = _read_input(db, scope, batch_id, revision, lock=lock)
    return item.id, _project(db, scope, item, sub, counts)


def batch_snapshot(
    db: Session,
    scope: ActorScope,
    batch_id: str,
    revision: int | None = None,
    *,
    lock: bool = False,
    counts: Counts | None = None,
) -> tuple[str, BatchSnapshot]:
    item, sub = _read_input(db, scope, batch_id, revision, lock=lock)
    projection = _project(db, scope, item, sub, counts)
    return item.id, BatchSnapshot.model_validate(
        dict(projection.model_dump(), cancel_revision=item.cancel_revision)
    )


def batch_receipt_scope(
    db: Session, scope: ActorScope, batch_id: str, revision: int
) -> tuple[str, int]:
    """Only the receipt index may use this clock. Terminal inputs do not regain draft access."""
    authorize_reader(db, scope)
    i, sub = MaterialInput, LearningSubmission
    row = db.execute(
        select(
            i.id,
            i.revision,
            i.cancel_revision,
            i.family_id,
            i.child_id,
            i.submission_id,
            sub.family_id,
            sub.child_id,
            sub.id,
            Child.id,
            Child.family_id,
            Family.id,
        )
        .select_from(i)
        .join(sub, i.submission_id == sub.id)
        .join(Child, i.child_id == Child.id)
        .outerjoin(Family, Family.id == i.family_id)
        .where(
            scoped(i, scope),
            scoped(sub, scope),
            i.submission_id == batch_id,
            i.active.is_(True),
            sub.intake_kind == "learning",
            Child.family_id == scope.family_id,
            Child.deleting.is_(False),
            (Family.id.is_(None) | (Family.status == "active")),
        )
        .limit(2)
    ).one_or_none()
    expected = (scope.family_id, scope.child_id, batch_id)
    if (
        not row
        or row[3:6] != expected
        or row[6:9] != expected
        or row[9:11] != (scope.child_id, scope.family_id)
        or row[11] not in (scope.family_id, None)
    ):
        raise NotFoundError("学习收据范围不可用")
    if type(revision) is not int or row.revision != revision:
        raise StaleRevision("学习版本已变化")
    return row.id, row.cancel_revision


def learning_history_sources(
    db: Session, scope: ActorScope, *, input_id: str, sources: Sequence[tuple[str, str]]
) -> dict[str, tuple[str, int, int]]:
    """04 validates the live occurrence chain. Return identifiers only, never child content."""
    if not 1 <= len(sources) <= 50:
        raise ValueError("invalid_input")
    authorize_reader(db, scope)
    s, q, i, sub = MaterialSource, MaterialQuestion, MaterialInput, LearningSubmission
    rows = db.execute(
        select(
            s.id,
            q.id,
            q.question_id,
            i.revision,
            s.ordinal,
            i.id,
            sub.id,
            i.submission_id,
            i.family_id,
            i.child_id,
            Child.family_id,
            Child.id,
            Family.id,
        )
        .select_from(s)
        .join(q, s.question_row_id == q.id)
        .join(i, q.input_id == i.id)
        .join(sub, i.submission_id == sub.id)
        .join(Child, i.child_id == Child.id)
        .outerjoin(Family, Family.id == i.family_id)
        .where(
            scoped(s, scope),
            scoped(q, scope),
            scoped(i, scope),
            scoped(sub, scope),
            Child.family_id == scope.family_id,
            Child.deleting.is_(False),
            (Family.id.is_(None) | (Family.status == "active")),
            sub.intake_kind == "learning",
            i.id == input_id,
            s.id.in_([sid for sid, _ in sources]),
        )
        .limit(len(sources) + 1)
    )
    result = {}
    expected = set(sources)
    for sid, pk, qid, rev, n, iid, batch, linked, family, child, cf, cid, fid in rows:
        if (
            (sid, pk) not in expected
            or batch != linked
            or iid != input_id
            or (family, child) != (scope.family_id, scope.child_id)
            or (cf, cid) != (family, child)
            or fid is not None
            and fid != family
        ):
            raise NotFoundError("已学来源无效")
        result[sid] = (qid, rev, n)
    if len(result) != len(expected):
        raise NotFoundError("已学来源无效")
    return result
