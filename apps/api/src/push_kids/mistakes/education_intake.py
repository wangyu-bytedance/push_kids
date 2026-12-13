"""Versioned mistake input lifecycle, authorized decisions and transaction receipts."""

import json
from collections.abc import Callable, Sequence
from datetime import UTC
from typing import Literal

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, undefer

from push_kids.agent_processing import mistake_jobs
from push_kids.learning import mistake_commands as inputs
from push_kids.material_analysis import service as material
from push_kids.material_analysis.contracts import (
    ActorScope,
    Batch,
    InputBinding,
    Retry,
    SourceSnapshot,
)
from push_kids.material_analysis.queries import StaleRevision
from push_kids.mistakes import queries
from push_kids.mistakes.domain import canonical, material_key
from push_kids.mistakes.education_checks import InvalidRange, _save_observation
from push_kids.mistakes.education_contracts import (
    Decide,
    MistakeEntry,
    MistakeStart,
    Observation,
    Recognize,
)
from push_kids.mistakes.education_models import EducationMistakeEntry as Entry
from push_kids.mistakes.models import MistakeInput
from push_kids.mistakes.ownership import bump, lock_scope, remember, replay
from push_kids.mistakes.service import (
    JobBusy,
    Registry,
    Unavailable,
    claim_operation,
    require_schema,
    subject,
)
from push_kids.platform.context import RequestContext
from push_kids.platform.errors import (
    NotFoundError,
)


def start_education(
    db: Session, c: RequestContext, child: str, key: str, body: MistakeStart, registry: Registry
) -> Batch:
    require_schema(db)
    lock_scope(db, c, child)
    when = body.occurred_at.astimezone(UTC)
    payload = body.model_copy(update={"occurred_at": when}).model_dump(mode="json")
    operation = claim_operation(
        db, c, child, key, registry, "startMistake", child, "mistake-batches", payload
    )
    actor = c.member_id or "local"
    if operation.replayed:
        result = Batch.model_validate(operation.response)
        prior = inputs.read_input(db, c.family_id, result.batch_id, lock=True)
        if (prior.id, prior.family_id, prior.child_id, prior.intake_actor) != (
            result.batch_id,
            c.family_id,
            child,
            actor,
        ) or prior.state == "cancelled":
            raise NotFoundError("错题输入不存在")
        db.commit()
        return result
    if body.subject_hint_id:
        owner = subject(db, c.family_id, child, body.subject_hint_id)
        if (owner.id, owner.family_id, owner.child_id) != (
            body.subject_hint_id,
            c.family_id,
            child,
        ):
            raise NotFoundError("学习科目不存在")
    sid = inputs.create_input(db, c.family_id, child, when, actor)
    sub = inputs.read_input(db, c.family_id, sid)
    input_id = material.begin_upload(
        db,
        ActorScope(family_id=c.family_id, child_id=child, actor_id=actor),
        sid,
        expected_media_count=body.expected_media_count,
    )
    db.add(
        MistakeInput(
            family_id=c.family_id,
            child_id=child,
            id=sid,
            subject_id=body.subject_hint_id,
            contract_version="edu.2",
            result_json=canonical({"input_id": input_id}),
            actor_id=actor,
            expected_count=body.expected_media_count,
        )
    )
    assert sub.created_at is not None
    result = Batch(
        batch_id=sid,
        revision=1,
        intake_kind="mistake",
        occurred_at=when,
        created_at=sub.created_at,
        phase="uploading",
        pages=[],
        has_text=False,
        question_count=0,
        target_count=0,
        remaining=0,
        issue=None,
        continuation=None,
        proposal_revision=0,
        decision_revision=0,
        processed_units=0,
        shared_parent_count=0,
    )
    registry.advance(
        db, operation, state="committed", response=result.model_dump(mode="json"), status=201
    )
    db.commit()
    return result


Snapshots = Callable[[Session, ActorScope, str, int], Sequence[SourceSnapshot]]


def _locked_input(db: Session, c: RequestContext, child: str, sid: str):
    require_schema(db)
    lock_scope(db, c, child)
    actor = ActorScope(family_id=c.family_id, child_id=child, actor_id=c.member_id or "local")
    sub, job = material.lock_batch(db, actor, sid)
    row = db.scalar(
        select(MistakeInput)
        .options(undefer(MistakeInput.contract_version))
        .where(
            MistakeInput.family_id == c.family_id,
            MistakeInput.child_id == child,
            MistakeInput.id == sid,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if not row or (
        row.family_id,
        row.child_id,
        row.id,
        row.actor_id,
        row.contract_version,
        sub.intake_kind,
        sub.intake_actor,
    ) != (c.family_id, child, sid, actor.actor_id, "edu.2", "mistake", actor.actor_id):
        raise NotFoundError("错题输入不存在")
    return actor, row, sub, job


def recognize_education(
    db: Session,
    c: RequestContext,
    child: str,
    sid: str,
    key: str,
    body: Recognize,
    registry: Registry,
    *,
    snapshots: Snapshots | None = None,
    assisted_enabled: bool = False,
) -> Batch:
    actor, row, sub, job = _locked_input(db, c, child, sid)
    payload = body.model_dump(mode="json")
    for name in ("numbers", "regions"):
        payload[name].sort(key=canonical)
        if len({canonical(item) for item in payload[name]}) != len(payload[name]):
            raise InvalidRange("请勿重复指定范围")
    op = claim_operation(
        db, c, child, key, registry, "recognizeMistakes", sid, f"batches/{sid}/recognize", payload
    )
    if op.replayed:
        result = Batch.model_validate(op.response)
        db.commit()
        return result
    if snapshots is None or (body.mode == "assisted" and not assisted_enabled):
        raise Unavailable("当前核对方式暂不可用")
    if (
        row.revision != body.expected_revision
        or row.phase != "uploading"
        or job
        or sub.state != "queued"
    ):
        raise StaleRevision("请重新核对当前批次")
    pages = list(snapshots(db, actor, sid, body.expected_revision))
    by_id = {p.page.media_id: p.page for p in pages}
    if not 1 <= len(pages) <= 9 or len(by_id) != len(pages) or len(pages) != row.expected_count:
        raise StaleRevision("请先上传所选全部题图")
    if any(n.media_id not in by_id for n in body.numbers) or any(
        r.media_id not in by_id or by_id[r.media_id].transform_version != r.transform_version
        for r in body.regions
    ):
        raise NotFoundError("题图范围不存在")
    authorization: Literal["assisted", "teacher_marked", "parent_designated"] = (
        "assisted"
        if body.mode == "assisted"
        else ("teacher_marked" if body.mode == "marked" else "parent_designated")
    )
    selection = [
        {**item, "media_id": by_id[item["media_id"]].page_ordinal}
        for item in payload["numbers"] + payload["regions"]
    ]
    pixels = [snap.decoded_digest for snap in pages]
    scope_digest = material_key(
        body.mode,
        sub.occurred_at,
        [pixels, sorted(selection, key=canonical)],
        sid if body.record_another_event else None,
    )
    prior = replay(db, c.family_id, child, scope_digest, scope_digest)
    if prior:
        raise StaleRevision("此范围已提交，请查看原批次或明确另记一次")
    binding = InputBinding(
        actor=actor,
        kind="mistake",
        authorization=authorization,
        batch_id=sid,
        revision=body.expected_revision,
        proposal_revision=0,
        occurred_at=sub.occurred_at,
        created_at=sub.created_at,
        digest=scope_digest,
    )
    input_id = material.freeze_input(db, binding, pages, text=None)
    if input_id != json.loads(str(row.result_json)).get("input_id"):
        raise StaleRevision("上传批次已变化")
    row.phase = "processing"
    row.selection_json = canonical(payload)
    row.result_json = canonical(
        {
            "input_id": input_id,
            "retained_ids": list(by_id),
            "pixels": pixels,
            "checks": [p.content_digest for p in pages],
        }
    )
    inputs.set_input_state(
        db,
        sub,
        "queued",
        canonical({"contract_version": "edu.2", "selection_digest": scope_digest}),
    )
    mistake_jobs.enqueue(db, c.family_id, sid, job)
    remember(db, c, child, scope_digest, scope_digest, "edu_recognize", sid, {})
    result = Batch(
        batch_id=sid,
        revision=body.expected_revision,
        intake_kind="mistake",
        occurred_at=sub.occurred_at,
        created_at=sub.created_at,
        phase="queued",
        pages=[p.page for p in pages],
        has_text=False,
        question_count=0,
        target_count=0,
        remaining=0,
        issue=None,
        continuation=None,
        proposal_revision=0,
        decision_revision=0,
        processed_units=0,
        shared_parent_count=0,
    )
    registry.advance(db, op, state="committed", response=result.model_dump(mode="json"), status=202)
    db.commit()
    return result


def decide_education(
    db: Session,
    c: RequestContext,
    child: str,
    sid: str,
    item_id: str,
    key: str,
    body: Decide,
    registry: Registry,
) -> MistakeEntry:
    scope, row, sub, job = _locked_input(db, c, child, sid)
    input_id, version, loaded, shared = material.get_context(
        db, scope, sid, body.expected_input_revision, [body.question_id], lock=True
    )
    physical, node = loaded[body.question_id]
    e = db.scalar(
        select(Entry)
        .where(
            Entry.family_id == c.family_id,
            Entry.child_id == child,
            Entry.id == item_id,
            Entry.input_id == input_id,
            Entry.question_row_id == physical,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if not e or (e.family_id, e.child_id, e.id, e.input_id, e.question_row_id) != (
        c.family_id,
        child,
        item_id,
        input_id,
        physical,
    ):
        raise NotFoundError("核对项不存在")
    op = claim_operation(
        db,
        c,
        child,
        key,
        registry,
        "decideMistake",
        item_id,
        f"batches/{sid}/mistake-results/{item_id}/decisions",
        body.model_dump(mode="json"),
    )
    if op.replayed:
        prior = MistakeEntry.model_validate(op.response)
        if prior.attempt_id != e.attempt_id:
            raise NotFoundError("原作答已失效")
        db.commit()
        return prior
    if job and job.state in ("running", "queued"):
        raise JobBusy("题目正在核对")
    obs = Observation.model_validate_json(e.observation)
    wrong = body.decision == "wrong"
    restore = (
        wrong and e.outcome == "excluded" and obs.issue in ("verified_correct", "parent_decision")
    )
    if (
        version != body.expected_revision
        or (e.outcome != "needs_review" and not restore)
        or e.attempt_id
        or (obs.question_id, obs.item_id, obs.outcome, obs.batch_id, obs.revision)
        != (body.question_id, item_id, e.outcome, sid, body.expected_input_revision)
    ):
        raise StaleRevision("核对项已变化")
    if wrong and (not node[0].statement or not node[1]):
        raise InvalidRange("请先补充完整题图")
    if body.subject_id:
        owner = subject(db, c.family_id, child, body.subject_id)
        if (owner.id, owner.family_id, owner.child_id) != (body.subject_id, c.family_id, child):
            raise NotFoundError("学习科目不存在")
        e.subject_id = body.subject_id
    e.decision_revision = material.advance_decision(
        db, scope, sid, body.expected_input_revision, expected_decision_revision=version
    )
    e.outcome = "saved" if wrong else "excluded"
    values = {
        **obs.model_dump(),
        "subject_id": e.subject_id,
        "outcome": e.outcome,
        "issue": "parent_decision",
        "subject_resolution": "parent" if body.subject_id else obs.subject_resolution,
        "decision_revision": e.decision_revision,
        "scope_deferred": wrong,
    }
    if wrong:
        current = material.active_input(db, scope, sid)
        result = _save_observation(
            db,
            row,
            sub,
            e,
            node,
            values,
            current.digest,
            "parent_confirmed",
            shared[body.question_id],
        )
    else:
        result = Observation.model_validate(values)
        e.observation = result.model_dump_json()
    response = queries.entry_summary(result)
    bump(db, c.family_id, child)
    registry.advance(db, op, state="committed", response=response.model_dump(mode="json"))
    db.commit()
    return response


def _remove_pending(
    db: Session, scope: ActorScope, sid: str, revision: int, *, replacement: str | None
) -> None:
    require_schema(db)
    row = db.scalar(
        select(MistakeInput)
        .where(
            MistakeInput.id == sid,
            MistakeInput.family_id == scope.family_id,
            MistakeInput.child_id == scope.child_id,
            MistakeInput.contract_version == "edu.2",
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if not row or (row.id, row.family_id, row.child_id, row.actor_id, row.revision) != (
        sid,
        scope.family_id,
        scope.child_id,
        scope.actor_id,
        revision,
    ):
        raise StaleRevision("错题输入已变化")
    frozen = json.loads(str(row.result_json))
    old_id = frozen["input_id"]
    base = (
        Entry.family_id == scope.family_id,
        Entry.child_id == scope.child_id,
        Entry.input_id == old_id,
    )
    if replacement:
        # A new input cannot grant permission to publish previously settled questions again.
        closed = list(
            db.scalars(
                select(Entry.observation)
                .where(*base, Entry.outcome.in_(("saved", "excluded")))
                .limit(101)
            )
        )
        frozen["closed"] = sorted(
            set(frozen.get("closed", []))
            | {q for value in closed if (q := Observation.model_validate_json(value).question_id)}
        )
        frozen["input_id"] = replacement
        row.result_json = canonical(frozen)
        row.revision = revision + 1
        row.phase = "processing"
    else:
        row.phase = "cancelled"
    db.execute(
        delete(Entry).where(
            *base,
            Entry.attempt_id.is_(None),
            Entry.outcome.in_(("needs_review", "missing_material")),
        )
    )
    db.flush()


def cancel_pending(db: Session, scope: ActorScope, batch_id: str, revision: int) -> None:
    """Called after the material owner has locked and CAS-checked the visible snapshot."""
    current = material.active_input(db, scope, batch_id)
    if current.revision != revision or current.actor_id != scope.actor_id:
        raise StaleRevision("材料已变化")
    _remove_pending(db, scope, batch_id, revision, replacement=None)


def invalidate(
    db: Session, scope: ActorScope, batch_id: str, old_revision: int, new_revision: int
) -> None:
    current = material.active_input(db, scope, batch_id)
    if (
        current.revision != new_revision
        or current.actor_id != scope.actor_id
        or new_revision != old_revision + 1
    ):
        raise StaleRevision("材料已变化")
    _remove_pending(db, scope, batch_id, old_revision, replacement=current.id)


def retry_mistake(
    db: Session,
    scope: ActorScope,
    batch_id: str,
    operation_id: str,
    body: Retry,
    *,
    registry: Registry,
    enqueue: Callable[[Session, ActorScope, str, int, list[str]], None] | None,
    assisted_enabled: bool = False,
) -> Batch:
    """The shared retry transport has authenticated the actor. Recheck under scope locks."""
    require_schema(db)
    sub, _ = material.lock_batch(db, scope, batch_id)
    current = material.active_input(db, scope, batch_id)
    row = db.scalar(
        select(MistakeInput)
        .where(
            MistakeInput.id == batch_id,
            MistakeInput.family_id == scope.family_id,
            MistakeInput.child_id == scope.child_id,
            MistakeInput.contract_version == "edu.2",
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if not row or (
        row.id,
        row.family_id,
        row.child_id,
        row.actor_id,
        sub.intake_kind,
        sub.intake_actor,
        current.actor_id,
    ) != (
        batch_id,
        scope.family_id,
        scope.child_id,
        scope.actor_id,
        "mistake",
        scope.actor_id,
        scope.actor_id,
    ):
        raise NotFoundError("错题输入不存在")
    op = registry.claim(
        db,
        **scope.model_dump(),
        operation_id=operation_id,
        command="retryPending",
        resource_id=batch_id,
        method="POST",
        path=f"/api/v1/children/{scope.child_id}/education/batches/{batch_id}/retry",
        payload=dict(
            expected_revision=body.expected_revision, question_ids=sorted(body.question_ids)
        ),
    )
    if op.replayed:
        response = Batch.model_validate(op.response)
        db.commit()
        return response
    if enqueue is None or (current.authorization == "assisted" and not assisted_enabled):
        raise Unavailable("当前不能重试核对")
    if current.revision != row.revision or row.phase == "cancelled":
        raise StaleRevision("材料已变化")
    candidates = db.scalars(
        select(Entry.observation)
        .where(
            Entry.family_id == scope.family_id,
            Entry.child_id == scope.child_id,
            Entry.input_id == current.id,
            Entry.outcome == "needs_review",
            Entry.attempt_id.is_(None),
        )
        .order_by(Entry.id)
        .limit(101)
        .with_for_update()
    )
    unresolved = [Observation.model_validate_json(v) for v in candidates]
    eligible = [
        v.question_id
        for v in unresolved
        if v.question_id and v.issue in ("service_failure", "provider_timeout", "invalid_result")
    ]
    material.queue_retry(
        db,
        scope,
        batch_id,
        body,
        expected_cancel_revision=current.cancel_revision,
        eligible_question_ids=eligible,
    )
    selected = sorted(body.question_ids or eligible)
    row.phase = "processing"
    frozen = json.loads(str(row.result_json))
    frozen["retry"] = selected
    row.result_json = canonical(frozen)
    inputs.set_input_state(
        db,
        sub,
        "queued",
        canonical({"contract_version": "edu.2", "selection_digest": current.digest}),
    )
    enqueue(db, scope, batch_id, current.revision, selected)
    _, response = material.current_batch(db, scope, batch_id, current.revision, lock=True)
    registry.advance(
        db, op, state="committed", response=response.model_dump(mode="json"), status=202
    )
    db.commit()
    return response
