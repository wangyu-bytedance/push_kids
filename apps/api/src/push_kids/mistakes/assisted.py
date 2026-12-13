"""Bounded per-input decisions. Callers own scope locks and the transaction."""

import json
from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.agent_processing.mistake_extraction import AssistedItem, AssistedSheet
from push_kids.material_analysis.contracts import InputBinding, Issue, QuestionDetail
from push_kids.material_analysis.evidence import QuestionEvidence
from push_kids.mistakes.domain import canonical, digest
from push_kids.mistakes.education_contracts import FirstError, Outcome, Verdict
from push_kids.mistakes.models import (
    MistakeAttempt,
    MistakeInput,
    MistakeQuestion,
    MistakeSource,
)
from push_kids.mistakes.ownership import bump
from push_kids.mistakes.service import lock_survivor, store_attempt, withdraw_attempt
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
            .execution_options(populate_existing=True)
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
            .execution_options(populate_existing=True)
        )
        if (
            not q
            or not attempt
            or (q.family_id, q.child_id, q.id, attempt.id, attempt.input_id)
            != (row.family_id, row.child_id, entry["question_id"], entry["attempt_id"], row.id)
        ):
            raise ConflictError("错题已变化，请刷新后核对")
        withdraw_attempt(db, q, attempt, survivor=lock_survivor(db, q, attempt))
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


def disposition(
    batch: InputBinding,
    node: QuestionEvidence,
    checked: AssistedItem | None,
    *,
    assisted_enabled: bool = False,
    process: Verdict = "not_checked",
    first_error: FirstError | None = None,
    ambiguous: bool = False,
) -> tuple[Outcome, Issue | None]:
    """Reduce only the authorized material unit, before assigning any formal IDs."""
    question, refs, fields = node
    if batch.kind != "mistake" or (batch.authorization == "assisted" and not assisted_enabled):
        raise ValueError("capability_unavailable")
    if (question.batch_id, question.revision) != (batch.batch_id, batch.revision):
        raise ValueError("stale_revision")
    if ambiguous:
        return "needs_review", "ambiguous"
    if question.transcription_status == "missing_material" or not question.statement:
        return "missing_material", "missing_material"
    if not question.subject_id:
        return "needs_review", (
            "missing_subject"
            if question.subject_resolution in ("missing", "unconfigured")
            else "subject_ambiguous"
        )
    if question.transcription_status != "readable" or question.issue:
        return "needs_review", question.issue or "unreadable"
    if not checked:
        return "needs_review", "invalid_evidence"
    if checked.verdict == "incomplete":
        return "missing_material", "missing_material"
    values = {f.role: f for f in fields}
    answer = values.get("student_answer")
    working = values.get("working")
    if (process != "not_checked" or first_error is not None) and (
        batch.authorization != "assisted"
        or not working
        or working.author != "material"
        or working.value.status != "present"
        or not working.source_ids
        or process not in ("correct", "incorrect", "uncertain")
    ):
        return "needs_review", "invalid_evidence"
    if checked.stem != question.statement or (
        answer and (checked.answer or None) != (answer.value.text or None)
    ):
        return "needs_review", "invalid_evidence"
    if batch.authorization == "parent_designated":
        return "saved", "parent_decision"
    if not answer or answer.value.status in ("uncertain", "legacy_unknown"):
        return "needs_review", "answer_uncertain"
    if answer.value.status == "not_present":
        return "needs_review", "unanswered"
    mark = values.get("teacher_annotation")
    if not mark or mark.value.status != "not_present":
        if process != "not_checked" or first_error:
            return "needs_review", "teacher_conflict"
        if mark and mark.author == "material" and mark.value.status == "present":
            if checked.verdict == "marked_wrong" and checked.mark == mark.value.text:
                return "saved", "incorrect"
            if checked.verdict == "marked_correct" and mark.value.text in (
                "√",
                "✓",
                "✔",
                "对",
                "正确",
            ):
                return "excluded", "verified_correct"
        return "needs_review", "conflicting_marks"
    if batch.authorization != "assisted":
        return "needs_review", "unmarked"
    if checked.reason == "unavailable":
        return "needs_review", "service_failure"
    if first_error is not None and (
        process != "incorrect"
        or not working
        or working.author != "material"
        or first_error.question_id != question.question_id
        or first_error.source_id not in working.source_ids
        or first_error.quote not in (working.value.text or "")
        or not any(
            ref.question_id == question.question_id
            and ref.role == "working"
            and ref.source_id == first_error.source_id
            and first_error.quote in (ref.quote or "")
            for ref in refs
        )
    ):
        return "needs_review", "invalid_evidence"
    if checked.verdict == "correct" and process == "incorrect":
        return "needs_review", "process_conflict"
    if not checked.expected or not checked.explanation or checked.mark:
        return "needs_review", "uncertain"
    if checked.verdict == "wrong":
        return "saved", "incorrect"
    if checked.verdict == "correct":
        return "excluded", "verified_correct"
    return "needs_review", "uncertain"


def inherited_error(
    current: QuestionDetail, previous: QuestionDetail, first: FirstError | None
) -> bool:
    """Only a known earlier first error on the same parent and subject may be carried."""
    return bool(
        first
        and first.question_id == previous.question_id
        and current.parent_question_id
        and current.question_id != previous.question_id
        and current.subject_id
        and current.reading_order > previous.reading_order
        and (current.batch_id, current.revision, current.parent_question_id, current.subject_id)
        == (previous.batch_id, previous.revision, previous.parent_question_id, previous.subject_id)
    )
