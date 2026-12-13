"""Store the resolver's verified book for one exact input, without querying a directory."""

from typing import TypeVar

from pydantic import BaseModel, TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.material_analysis.access import _read_input, scoped
from push_kids.material_analysis.contracts import ActorScope, Digest, Issue
from push_kids.material_analysis.models import MaterialBook, MaterialInput
from push_kids.material_analysis.queries import StaleRevision
from push_kids.persistence.models import Subject
from push_kids.platform.errors import ForbiddenError, NotFoundError

_Book = TypeVar("_Book", bound=BaseModel)
_digest: TypeAdapter[str] = TypeAdapter(Digest)
_issue: TypeAdapter[Issue] = TypeAdapter(Issue)


def _binding(
    db: Session, scope: ActorScope, input_id: str, subject_id: str, *, write: bool
) -> tuple[MaterialBook | None, str]:
    source = db.execute(
        select(MaterialInput.id, MaterialInput.submission_id, MaterialInput.revision).where(
            scoped(MaterialInput, scope), MaterialInput.id == input_id
        )
    ).one_or_none()
    if not source or source.id != input_id:
        raise NotFoundError("材料不可用")
    item, _ = _read_input(db, scope, source.submission_id, source.revision, lock=write)
    if item.id != input_id:
        raise StaleRevision("教材绑定已变化")
    subject_stmt = select(Subject.id, Subject.family_id, Subject.child_id, Subject.name).where(
        scoped(Subject, scope),
        Subject.id == subject_id,
        Subject.active.is_(True),
        Subject.kind == "learning",
    )
    subject = db.execute(subject_stmt.with_for_update() if write else subject_stmt).one_or_none()
    if not subject or (subject.id, subject.family_id, subject.child_id) != (
        subject_id,
        scope.family_id,
        scope.child_id,
    ):
        raise NotFoundError("科目不可用")
    if write and (
        item.actor_id != scope.actor_id
        or item.proposal_revision
        or item.phase not in ("uploading", "queued", "processing")
    ):
        raise ForbiddenError("教材绑定已关闭")
    query = select(MaterialBook).where(
        scoped(MaterialBook, scope),
        MaterialBook.input_id == input_id,
        MaterialBook.subject_id == subject_id,
    )
    row = db.scalar(query.with_for_update() if write else query)
    if row and (row.input_id, row.subject_id) != (input_id, subject_id):
        raise StaleRevision("教材绑定不可用")
    return row, subject.name


def _checked(model: type[_Book], raw: str, subject_id: str, name: str) -> _Book:
    book = model.model_validate_json(raw, strict=True)
    fields = book.model_dump(mode="json")
    if fields.get("subject_id") != subject_id or fields.get("book", {}).get("subject") != name:
        raise ValueError("invalid_evidence")
    return book


def freeze_book(
    db: Session,
    scope: ActorScope,
    input_id: str,
    subject_id: str,
    *,
    model: type[_Book],
    snapshot: _Book | None,
    binding_digest: str,
    issue: Issue | None = None,
) -> None:
    row, name = _binding(db, scope, input_id, subject_id, write=True)
    _digest.validate_python(binding_digest, strict=True)
    raw = None
    if snapshot is None:
        _issue.validate_python(issue, strict=True)
    else:
        if issue is not None or not isinstance(snapshot, model):
            raise ValueError("invalid_evidence")
        raw = snapshot.model_dump_json()
        if len(raw.encode()) > 16384:
            raise ValueError("needs_split")
        _checked(model, raw, subject_id, name)
    if row:
        if (row.binding_digest, row.snapshot, row.issue) != (binding_digest, raw, issue):
            raise StaleRevision("不可替换已冻结教材")
        return
    db.add(
        MaterialBook(
            family_id=scope.family_id,
            child_id=scope.child_id,
            input_id=input_id,
            subject_id=subject_id,
            snapshot=raw,
            binding_digest=binding_digest,
            issue=issue,
        )
    )
    db.flush()


def read_book(
    db: Session, scope: ActorScope, input_id: str, subject_id: str, *, model: type[_Book]
) -> _Book | None:
    row, name = _binding(db, scope, input_id, subject_id, write=False)
    if not row or row.snapshot is None:
        return None
    return _checked(model, row.snapshot, subject_id, name)
