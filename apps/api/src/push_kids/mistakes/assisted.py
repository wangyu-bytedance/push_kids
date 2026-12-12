"""Bounded per-input decisions. Callers own scope locks and the transaction."""

import json
from collections import Counter

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from push_kids.agent_processing.mistake_extraction import AssistedItem, AssistedSheet
from push_kids.mistakes.domain import canonical, digest
from push_kids.mistakes.models import (
    MistakeAttempt,
    MistakeInput,
    MistakeQuestion,
    MistakeSource,
)
from push_kids.mistakes.ownership import bump
from push_kids.platform.errors import AppError, ConflictError, NotFoundError


class InvalidDecision(AppError):
    status_code = 422
    code = "invalid_range"


def public_entries(data: dict, can_decide: bool) -> list[dict]:
    fields = (
        "item_id",
        "number",
        "stem",
        "answer",
        "expected",
        "explanation",
        "reason",
        "verdict",
        "state",
        "question_id",
        "attempt_id",
        "basis",
    )
    return [
        {**{k: e.get(k) for k in fields}, "can_decide": can_decide and not e.get("deleted", False)}
        for e in data.get("entries", [])
    ]


def _persist(db: Session, row: MistakeInput, data: dict) -> None:
    encoded = canonical(data)
    if len(encoded.encode()) > 65536:
        raise InvalidDecision("分项结果超出限制，请缩小范围")
    row.result_json = encoded
    entries = data["entries"]
    unresolved = any(e["state"] in ("pending", "incomplete") for e in entries) or data.get("more")
    row.phase = ("partial" if data["items"] else "needs_material") if unresolved else "saved"


def _save(db: Session, row: MistakeInput, sub, owner, media, entry: dict, basis: str) -> None:
    from push_kids.mistakes.service import store_attempt

    assert row.revision
    q, attempt = store_attempt(
        db,
        owner,
        when=sub.occurred_at,
        stem=entry["stem"],
        answer=entry["answer"],
        reference=entry.get("reference_answer"),
        basis=basis,
        image_pages=tuple(entry["pages"]),
        input_id=str(row.id),
        item_key=entry["item_id"],
        revision=int(row.revision),
        mark=entry.get("mark"),
        diagram=entry.get("diagram"),
    )
    for page in entry["pages"]:
        db.add(
            MistakeSource(
                family_id=row.family_id,
                child_id=row.child_id,
                attempt_id=attempt.id,
                media_id=media[page - 1].id,
                submission_id=row.id,
                fragment_key=digest([page, None]),
                ordinal=page,
                region_json="null",
            )
        )
    entry.update(state="saved", question_id=q.id, attempt_id=attempt.id, basis=basis)


def complete(db: Session, row: MistakeInput, sub, owner, media, sheet: AssistedSheet) -> None:
    if not sheet.items:
        raise ConflictError("未识别到可核对的题目，请补图或明确选题")
    data = json.loads(str(row.result_json))
    entries = {e["number"]: e for e in data.get("entries", [])}
    retry_numbers = set(entries) if entries else None
    saved = data.get("items", {})
    counts = Counter(item.number for item in sheet.items)
    changed = False
    omitted = bool(data.get("more"))
    for item in sheet.items:
        if retry_numbers is not None and item.number not in retry_numbers:
            omitted = True
            continue
        previous = entries.get(item.number)
        if previous and previous["state"] in ("saved", "excluded"):
            continue
        if (
            previous
            and previous["state"] == "pending"
            and (
                previous.get("stem") != item.stem
                or previous.get("pages") != item.pages
                or (previous.get("answer") and previous["answer"] != item.answer)
            )
        ):
            continue
        if not previous and item.number in saved:
            continue
        if len(entries) >= 20 and item.number not in entries:
            continue
        valid = (
            counts[item.number] == 1
            and item.complete
            and bool(item.stem)
            and len(set(item.pages)) == len(item.pages)
            and min(item.pages) >= 1
            and max(item.pages) <= len(media)
        )
        verdict = item.verdict
        if not valid:
            verdict = "incomplete"
        elif (
            (item.mark and verdict != "marked_wrong")
            or (verdict == "marked_wrong" and not item.mark)
            or verdict in ("wrong", "correct")
            and (not item.answer or not item.expected or not item.explanation)
        ):
            verdict = "uncertain"
        entry = {
            **item.model_dump(),
            "verdict": verdict,
            "item_id": digest(item.number),
            "state": "incomplete" if verdict == "incomplete" else "pending",
            "question_id": None,
            "attempt_id": None,
            "basis": None,
            "rule_revision": "AI-MISTAKE-CHECK-ARCH-01",
        }
        candidate = {**entries, item.number: entry}
        # Reserve space for up to 20 question/attempt IDs and the items/pending index.
        if len(canonical(list(candidate.values())).encode()) > 60000:
            omitted = True
            continue
        if verdict in ("marked_wrong", "wrong"):
            _save(
                db,
                row,
                sub,
                owner,
                media,
                entry,
                "marked" if verdict == "marked_wrong" else "ai_checked",
            )
            saved[item.number] = entry["question_id"]
            changed = True
        elif verdict in ("correct", "marked_correct"):
            entry.update(
                state="excluded", basis="marked" if verdict == "marked_correct" else "ai_checked"
            )
        entries[item.number] = entry
    ordered = list(entries.values())
    _persist(
        db,
        row,
        {
            "items": saved,
            "entries": ordered,
            "pending": [e["number"] for e in ordered if e["state"] in ("pending", "incomplete")],
            "more": sheet.more
            or omitted
            or len({i.number for i in sheet.items} | set(entries)) > 20,
        },
    )
    if changed:
        bump(db, str(row.family_id), str(row.child_id))


def decide(db: Session, row: MistakeInput, sub, owner, media, item_id: str, decision: str) -> None:
    data = json.loads(str(row.result_json))
    entry = next((e for e in data.get("entries", []) if e["item_id"] == item_id), None)
    if entry is None or entry.get("deleted"):
        raise NotFoundError("待核题目不存在")
    if decision == "wrong":
        if entry["state"] == "incomplete" or not entry["pages"]:
            raise InvalidDecision("请先补充完整题图")
        item = AssistedItem.model_validate(
            {k: entry[k] for k in AssistedItem.model_fields if k in entry}
        )
        if (
            not item.complete
            or not item.stem
            or min(item.pages) < 1
            or max(item.pages) > len(media)
        ):
            raise InvalidDecision("请先补充完整题图")
        if entry["state"] != "saved":
            _save(db, row, sub, owner, media, entry, "parent_confirmed")
            data["items"][entry["number"]] = entry["question_id"]
            bump(db, str(row.family_id), str(row.child_id))
    elif entry["state"] == "saved":
        q = db.scalar(
            select(MistakeQuestion)
            .where(
                MistakeQuestion.family_id == row.family_id,
                MistakeQuestion.child_id == row.child_id,
                MistakeQuestion.id == entry["question_id"],
            )
            .with_for_update()
        )
        attempt = db.scalar(
            select(MistakeAttempt)
            .where(
                MistakeAttempt.family_id == row.family_id,
                MistakeAttempt.child_id == row.child_id,
                MistakeAttempt.id == entry["attempt_id"],
                MistakeAttempt.input_id == row.id,
                MistakeAttempt.question_id == entry["question_id"],
            )
            .with_for_update()
        )
        if not q or not attempt:
            raise ConflictError("错题已变化，请刷新后核对")
        db.execute(
            delete(MistakeAttempt).where(
                MistakeAttempt.id == attempt.id,
                MistakeAttempt.family_id == row.family_id,
                MistakeAttempt.child_id == row.child_id,
            )
        )
        db.flush()
        remaining = db.scalar(
            select(MistakeAttempt)
            .where(
                MistakeAttempt.family_id == row.family_id,
                MistakeAttempt.child_id == row.child_id,
                MistakeAttempt.question_id == q.id,
            )
            .order_by(MistakeAttempt.occurred_at.desc(), MistakeAttempt.id.desc())
            .limit(1)
        )
        if remaining:
            assert q.attempt_count and q.revision
            q.attempt_count -= 1
            q.latest_id, q.occurred_at = remaining.id, remaining.occurred_at
            q.revision += 1
        else:
            db.delete(q)
        data["items"].pop(entry["number"], None)
        entry.update(state="excluded", question_id=None, attempt_id=None, basis="parent_confirmed")
        bump(db, str(row.family_id), str(row.child_id))
    else:
        entry.update(state="excluded", basis="parent_confirmed")
    entry["parent_decision"] = decision
    data["pending"] = [
        e["number"] for e in data["entries"] if e["state"] in ("pending", "incomplete")
    ]
    _persist(db, row, data)
