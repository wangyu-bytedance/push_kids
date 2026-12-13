"""Copy-on-write corrections. Keep old evidence and revoke implicit downstream writes."""

from collections.abc import Callable
from hashlib import sha256
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.material_analysis import contracts as c
from push_kids.material_analysis.access import (
    _pages,
    active_input,
    lock_batch,
    scoped,
)
from push_kids.material_analysis.evidence import QuestionEvidence, parent_sources
from push_kids.material_analysis.models import MaterialBook, MaterialInput, MaterialPage
from push_kids.material_analysis.nodes import insert_nodes, load_nodes
from push_kids.material_analysis.queries import NeedsSplit, StaleRevision, encoded
from push_kids.persistence.models import new_id
from push_kids.platform.context import RequestContext, revalidate_write_context
from push_kids.platform.errors import ConflictError, ForbiddenError, NotFoundError


class _Receipt(Protocol):
    @property
    def replayed(self) -> bool: ...
    @property
    def response(self) -> dict | None: ...


class Registry(Protocol):
    def claim(
        self,
        db: Session,
        *,
        family_id: str,
        child_id: str,
        actor_id: str,
        operation_id: str,
        command: str,
        resource_id: str,
        method: str,
        path: str,
        payload: dict,
    ) -> _Receipt: ...
    def advance(
        self, db: Session, receipt: Any, *, state: str, response: dict, status: int = 200
    ) -> _Receipt: ...


Invalidate = Callable[[Session, c.ActorScope, str, int, int], None]


class CancelLearning(Protocol):
    """Invalidate drafts and interrupted confirmations for this verified batch only."""

    def __call__(
        self,
        db: Session,
        scope: c.ActorScope,
        input_id: str,
        proposal_revision: int,
        /,
        *,
        batch_id: str,
    ) -> None: ...


class Unavailable(ConflictError):
    code = "capability_unavailable"


class SelectionConflict(ConflictError):
    code = "selection_conflict"


def _parent_note(qid: str, text: str) -> c.ParentRef:
    return c.ParentRef(
        source_id=new_id(),
        question_id=qid,
        role="parent_edit",
        coordinate_space="parent_text",
        quote=text.strip()[:300],
        region=[],
        media_id=None,
        page_ordinal=None,
        transform_version=None,
    )


def _split(node: QuestionEvidence, change: c.Split) -> list[QuestionEvidence]:
    q, refs, fields = node
    selected = [s for part in change.parts for s in part.source_ids]
    if len(selected) != len(refs) or set(selected) != {r.source_id for r in refs}:
        raise SelectionConflict("拆分须完整分配本题来源")
    parts = []
    for part in change.parts:
        ids = set(part.source_ids)
        part_refs = [r for r in refs if r.source_id in ids]
        values = [f for f in fields if f.source_ids and set(f.source_ids) <= ids]
        qid = new_id()
        part_refs.append(_parent_note(qid, part.statement))
        detail = q.model_copy(
            update={
                "question_id": qid,
                "display_locator": part.display_locator,
                "statement": part.statement,
            }
        )
        parts.append((detail, part_refs, values))
    if sum(len(n[2]) for n in parts) != len(fields):
        raise SelectionConflict("请先核对跨小问的作答归属")
    return parts


def _join(nodes: list[QuestionEvidence]) -> QuestionEvidence:
    if len({n[0].parent_question_id for n in nodes}) != 1:
        raise SelectionConflict("不能跨父题合并")
    q = nodes[0][0]
    text = "\n".join(n[0].statement for n in nodes if n[0].statement)
    if len(text) > 8000:
        raise NeedsSplit("题干超出上限")
    values = [f for n in nodes for f in n[2]]
    if len({v.role for v in values}) != len(values):
        raise SelectionConflict("请先核对重复的作答角色")
    q = q.model_copy(update={"question_id": new_id(), "statement": text or None})
    if len({n[0].subject_id for n in nodes}) > 1:
        q = q.model_copy(
            update={
                "subject_id": None,
                "subject_resolution": "ambiguous",
                "issue": "subject_ambiguous",
            }
        )
    if any(n[0].transcription_status != "readable" for n in nodes):
        q = q.model_copy(update={"transcription_status": "partial", "issue": "missing_material"})
    return q, [r for n in nodes for r in n[1]], values


def _changed(
    nodes: list[QuestionEvidence], key: str, edit: c.QuestionEdit
) -> list[QuestionEvidence]:
    by_id = {n[0].question_id: n for n in nodes}
    if key not in by_id:
        raise NotFoundError("题目不存在")
    q, refs, fields = by_id[key]
    op = edit.change
    if isinstance(op, (c.Join, c.Split)):
        selected = {key}
        if isinstance(op, c.Join):
            if key in op.other_question_ids or not set(op.other_question_ids) <= by_id.keys():
                raise SelectionConflict("合并范围已失效")
            selected.update(op.other_question_ids)
        if any(n[0].parent_question_id in selected for n in nodes):
            raise SelectionConflict("请先重新分配下属小问")
        members = [n for n in nodes if n[0].question_id in selected]
        parts = _split(by_id[key], op) if isinstance(op, c.Split) else [_join(members)]
        return [
            m
            for n in nodes
            for m in (parts if n is members[0] else [] if n[0].question_id in selected else [n])
        ]
    if isinstance(op, c.Reparent):
        parent = by_id.get(op.parent_question_id) if op.parent_question_id else None
        if op.parent_question_id and (
            not parent
            or parent[0].parent_question_id
            or parent[0].reading_order >= q.reading_order
            or any(n[0].parent_question_id == key for n in nodes)
        ):
            raise SelectionConflict("小问须关联同批在前的父题")
        q = q.model_copy(update={"parent_question_id": op.parent_question_id})
    elif isinstance(op, c.AssignSubject):
        q = q.model_copy(
            update={
                "subject_id": op.subject_id,
                "subject_resolution": "parent",
                "issue": None if q.issue in ("missing_subject", "subject_ambiguous") else q.issue,
            }
        )
    elif isinstance(op, c.CorrectStatement):
        refs = [*refs, _parent_note(key, op.statement)]
        q = q.model_copy(update={"statement": op.statement})
    else:
        value = op.field
        if not set(value.source_ids) <= {r.source_id for r in refs}:
            raise SelectionConflict("只能引用当前题目来源")
        own = []
        if value.value.text:
            note = _parent_note(key, value.value.text)
            refs = [*refs, note]
            own = [note.source_id]
        fields = [f for f in fields if f.role != value.role] + [
            value.model_copy(update={"source_ids": own})
        ]
    return [(q, refs, fields) if n[0].question_id == key else n for n in nodes]


def revise(
    nodes: list[QuestionEvidence], question_id: str, edit: c.QuestionEdit
) -> list[QuestionEvidence]:
    changed = _changed(nodes, question_id, edit)
    if len(changed) > 100:
        raise NeedsSplit("题数超出上限")
    result: dict[str, QuestionEvidence] = {}
    for order, (q, refs, fields) in enumerate(changed, 1):
        if len(refs) > 20:
            raise NeedsSplit("来源超出上限")
        mapping = {r.source_id: new_id() for r in refs}
        refs = [
            r.model_copy(update={"source_id": mapping[r.source_id], "question_id": q.question_id})
            for r in refs
        ]
        fields = [
            f.model_copy(update={"source_ids": [mapping[s] for s in f.source_ids]}) for f in fields
        ]
        shared = parent_sources(result.get(q.parent_question_id) if q.parent_question_id else None)
        updated = c.QuestionDetail.model_validate(
            dict(
                q.model_dump(),
                revision=edit.expected_revision + 1,
                proposal_revision=0,
                reading_order=order,
                source_count=len(refs),
                shared_source_ids=shared,
                summary=(q.statement or "")[:300].strip() or None,
                field_roles=[f.role for f in fields],
            )
        )
        result[q.question_id] = (updated, refs, fields)
    return list(result.values())


def edit_question(
    db: Session,
    context: RequestContext,
    child_id: str,
    batch_id: str,
    question_id: str,
    operation_id: str,
    edit: c.QuestionEdit,
    *,
    registry: Registry,
    invalidate: Invalidate,
    cancel_learning: CancelLearning | None,
) -> c.Batch:
    """Commit a new snapshot with the downstream invalidation and operation receipt."""
    revalidate_write_context(db, context)
    scope = c.ActorScope(
        family_id=context.family_id, child_id=child_id, actor_id=context.member_id or "local"
    )
    sub, job = lock_batch(db, scope, batch_id)
    old = active_input(db, scope, batch_id)
    if old.actor_id != scope.actor_id:
        raise ForbiddenError("请由发起人核对材料")
    path = f"/api/v1/children/{child_id}/education/batches/{batch_id}/questions/{question_id}"
    payload = edit.model_dump(mode="json")
    if isinstance(edit.change, c.Join):
        payload["change"]["other_question_ids"].sort()
    if isinstance(edit.change, c.Split):
        for part in payload["change"]["parts"]:
            part["source_ids"].sort()
    if isinstance(edit.change, c.CorrectField):
        payload["change"]["field"]["source_ids"].sort()
    receipt = registry.claim(
        db,
        **scope.model_dump(),
        operation_id=operation_id,
        command="editQuestion",
        resource_id=question_id,
        method="PATCH",
        path=path,
        payload=payload,
    )
    if receipt.replayed:
        if not receipt.response or old.phase in ("cancelled", "stale"):
            raise StaleRevision("操作已失效")
        return c.Batch.model_validate(receipt.response)
    if (
        old.revision != edit.expected_revision
        or old.phase not in ("ready", "partial")
        or (job and job.state in ("running", "queued"))
    ):
        raise StaleRevision("材料版本已变化")
    if old.continuation:
        raise SelectionConflict("请先核对未处理的材料范围")
    previous = load_nodes(db, scope, old, None, limit=100)
    nodes = revise([v[1] for v in previous.values()], question_id, edit)
    pages = _pages(db, scope, old)
    if sub.intake_kind == "learning":
        if cancel_learning is None:
            raise Unavailable("暂时无法替换学习稿")
        cancel_learning(db, scope, old.id, old.proposal_revision, batch_id=old.submission_id)
    revision = old.revision + 1
    current = MaterialInput(
        family_id=scope.family_id,
        child_id=scope.child_id,
        submission_id=batch_id,
        revision=revision,
        proposal_revision=0,
        decision_revision=0,
        actor_id=scope.actor_id,
        authorization="manual_confirm" if sub.intake_kind == "learning" else old.authorization,
        digest=sha256(encoded([old.digest, revision, question_id, payload])).hexdigest(),
        phase="queued",
        text_snapshot=old.text_snapshot,
        active=True,
    )
    old.phase = "stale"
    old.active = False
    db.add(current)
    db.flush()
    new_pages = []
    for page in pages:
        snapshot = c.SourceSnapshot.model_validate_json(page.snapshot).model_copy(
            update={"revision": revision}
        )
        new_pages.append(
            MaterialPage(
                family_id=scope.family_id,
                child_id=scope.child_id,
                input_id=current.id,
                media_id=page.media_id,
                ordinal=page.ordinal,
                snapshot=snapshot.model_dump_json(),
            )
        )
    db.add_all(new_pages)
    books = list(
        db.scalars(
            select(MaterialBook)
            .where(scoped(MaterialBook, scope), MaterialBook.input_id == old.id)
            .limit(34)
        )
    )
    if len(books) > 33:
        raise NeedsSplit("教材范围超限")
    for book in books:
        db.add(
            MaterialBook(
                family_id=scope.family_id,
                child_id=scope.child_id,
                input_id=current.id,
                subject_id=book.subject_id,
                snapshot=book.snapshot,
                binding_digest=book.binding_digest,
                issue=book.issue,
            )
        )
    db.flush()
    insert_nodes(db, scope, current, new_pages, nodes, parent_edits=True)
    invalidate(db, scope, batch_id, old.revision, revision)
    parents = {q.parent_question_id for q, _, _ in nodes if q.parent_question_id}
    units = sum(
        q.question_id not in parents and q.transcription_status != "no_learning_target"
        for q, _, _ in nodes
    )
    result = c.Batch.model_validate(
        dict(
            batch_id=batch_id,
            revision=revision,
            intake_kind=sub.intake_kind,
            occurred_at=sub.occurred_at,
            created_at=sub.created_at,
            phase=current.phase,
            pages=[c.SourceSnapshot.model_validate_json(p.snapshot).page for p in new_pages],
            has_text=bool(old.text_snapshot),
            question_count=len(nodes),
            target_count=0,
            remaining=0,
            issue=None,
            continuation=None,
            proposal_revision=0,
            decision_revision=0,
            processed_units=units,
            shared_parent_count=len(parents),
        )
    )
    registry.advance(db, receipt, state="committed", response=result.model_dump(mode="json"))
    db.commit()
    return result
