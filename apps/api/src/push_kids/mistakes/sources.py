"""Private source capabilities and owner cleanup. Never expose storage paths."""

import json

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from push_kids.children.service import ChildrenService
from push_kids.learning import mistake_commands as inputs
from push_kids.media.store import LocalMediaStore, MediaStore
from push_kids.mistakes.domain import canonical
from push_kids.mistakes.education_models import (
    EducationAttemptDetail,
    EducationAttemptSource,
    EducationMistakeEntry,
)
from push_kids.mistakes.models import (
    MistakeAttempt,
    MistakeInput,
    MistakeInventory,
    MistakeQuestion,
    MistakeSaveReceipt,
    MistakeSource,
)
from push_kids.persistence.models import Child, Family
from push_kids.platform.errors import ConflictError, NotFoundError


def media(db: Session, family: str, child: str, source_id: str):
    ChildrenService.get_child(db, family, child)
    source = db.scalar(
        select(MistakeSource).where(
            MistakeSource.family_id == family,
            MistakeSource.child_id == child,
            MistakeSource.id == source_id,
        )
    )
    if source:
        sub = inputs.read_input(db, family, str(source.submission_id))
        if sub.child_id == child and sub.state != "cancelled":
            for item in inputs.input_media(db, sub):
                if item.id == source.media_id:
                    return item
    raise NotFoundError("题图不存在")


def retained(db: Session, family: str, child: str, sid: str) -> set[str]:
    raw = db.scalar(
        select(MistakeInput.result_json).where(
            MistakeInput.family_id == family, MistakeInput.child_id == child, MistakeInput.id == sid
        )
    )
    reserved = set(json.loads(str(raw)).get("retained_ids", [])) if raw else set()
    return reserved.union(
        str(value)
        for value in db.scalars(
            select(MistakeSource.media_id)
            .where(
                MistakeSource.family_id == family,
                MistakeSource.child_id == child,
                MistakeSource.submission_id == sid,
            )
            .distinct()
            .limit(9)
        )
    )


def retire_cloud(db: Session, family: str, child: str, sid: str) -> None:
    sub = inputs.read_input(db, family, sid, lock=True)
    inputs.retire_media(db, sub, retained(db, family, child, sid), local=False)


def clear_local(db: Session, store: MediaStore, family: str, sid: str) -> None:
    if not isinstance(store, LocalMediaStore):
        return
    sub = inputs.read_input(db, family, sid, lock=True)
    phase = db.scalar(
        select(MistakeInput.phase).where(MistakeInput.family_id == family, MistakeInput.id == sid)
    )
    if phase not in ("saved", "cancelled", "partial", "needs_material"):
        return
    if phase in ("partial", "needs_material"):
        raw = db.scalar(
            select(MistakeInput.result_json).where(
                MistakeInput.family_id == family, MistakeInput.id == sid
            )
        )
        if "retained_ids" not in json.loads(str(raw)):
            return
    keep = retained(db, family, str(sub.child_id), sid)
    rows = inputs.input_media(db, sub)
    paths = {item.path for item in rows if item.id in keep}
    for item in rows:
        if item.path not in paths:
            store.delete(str(item.path))
    inputs.retire_media(db, sub, keep, local=True)
    db.commit()


def detach(db: Session, family: str, child: str, qid: str) -> str | None:
    # Only the original attempt can attach a sheet. Later attempts are manual.
    row = db.scalar(
        select(MistakeInput)
        .join(MistakeAttempt, MistakeAttempt.input_id == MistakeInput.id)
        .where(
            MistakeInput.family_id == family,
            MistakeInput.child_id == child,
            MistakeAttempt.family_id == family,
            MistakeAttempt.child_id == child,
            MistakeAttempt.question_id == qid,
        )
        .limit(1)
        .with_for_update()
    )
    if not row:
        return None
    data = json.loads(str(row.result_json))
    data["items"] = {k: v for k, v in data.get("items", {}).items() if v != qid}
    sub = inputs.read_input(db, family, str(row.id), lock=True)
    assisted = bool(data.get("entries"))
    # A tombstone blocks retry/parent-decision resurrection without retaining text or answers.
    data["entries"] = [
        {"number": e["number"], "item_id": e["item_id"], "state": "excluded", "deleted": True}
        if e.get("question_id") == qid
        else e
        for e in data.get("entries", [])
    ]
    if assisted:
        # Compact page ordinals together with the media being retained. A receipt can
        # own pending and excluded evidence before a MistakeSource exists.
        media = inputs.input_media(db, sub)
        keep = sorted(
            {p for e in data["entries"] for p in e.get("pages", []) if 1 <= p <= len(media)}
        )
        mapping = {p: i for i, p in enumerate(keep, 1)}
        for entry in data["entries"]:
            if not entry.get("deleted"):
                entry["pages"] = [mapping[p] for p in entry["pages"] if p in mapping]
        data["retained_ids"] = [str(media[p - 1].id) for p in keep]
        row.expected_count = len(keep)
    else:
        data["pending"] = []
        data["more"] = False
        row.selection_json = "{}"
    row.result_json = canonical(data)
    assert row.revision
    row.revision += 1
    # Revoke any outstanding supplement before a late worker could re-create a question.
    from push_kids.agent_processing.mistake_jobs import cancel

    sid = str(row.id)
    if row.phase == "processing":
        cancel(db, family, sid)
    remaining = any(not e.get("deleted") for e in data["entries"])
    if assisted and remaining and data.get("pending"):
        row.phase = "partial" if data["items"] else "needs_material"
    else:
        row.phase = "saved" if data["items"] or remaining else "cancelled"
    inputs.set_input_state(db, sub, "cancelled" if row.phase == "cancelled" else "confirmed")
    return sid


def purge_education(db: Session, family_id: str, child_id: str | None) -> None:
    """Delete only dependent education rows under the deletion worker's frozen locks."""
    if db.info.get("education_schema_ready") is not True:
        return
    if not family_id or child_id == "":
        raise ConflictError("清理范围无效")
    if child_id is None:
        frozen = (
            db.scalar(
                select(Family.id)
                .where(Family.id == family_id, Family.status == "deleting")
                .with_for_update()
            )
            == family_id
        )
    else:
        frozen = db.execute(
            select(Child.family_id, Child.id)
            .where(Child.family_id == family_id, Child.id == child_id, Child.deleting.is_(True))
            .with_for_update()
        ).one_or_none() == (family_id, child_id)
    if not frozen:
        raise ConflictError("清理范围尚未冻结")
    for model in (EducationAttemptSource, EducationAttemptDetail, EducationMistakeEntry):
        stmt = delete(model).where(model.family_id == family_id)
        if child_id is not None:
            stmt = stmt.where(model.child_id == child_id)
        db.execute(stmt)


def purge_data(db: Session, family: str, child: str | None) -> bool:
    for model in (MistakeSaveReceipt, MistakeQuestion, MistakeInventory, MistakeInput):
        stmt = delete(model).where(model.family_id == family)
        if child:
            stmt = stmt.where(model.child_id == child)
        db.execute(stmt)
    return bool(
        child
        and db.scalar(
            select(MistakeQuestion.id).where(MistakeQuestion.family_id == family).limit(1)
        )
    )
