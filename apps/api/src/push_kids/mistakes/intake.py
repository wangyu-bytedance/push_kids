"""Separate photo input, exact material receipts and scoped, atomic job completion."""

import json
import logging
from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session, undefer

from push_kids.agent_processing import mistake_jobs
from push_kids.agent_processing.mistake_extraction import (
    AssistedSheet,
    ExtractedItem,
    ExtractedSheet,
)
from push_kids.children.service import ChildrenService
from push_kids.learning import mistake_commands as inputs
from push_kids.learning.intake import require_author
from push_kids.mistakes import assisted
from push_kids.mistakes.domain import canonical, decisions_allowed, digest, material_key
from push_kids.mistakes.education_checks import (
    InvalidRange as InvalidRange,
)
from push_kids.mistakes.education_checks import (
    publish_checks as publish_checks,
)
from push_kids.mistakes.education_intake import (
    Snapshots as Snapshots,
)
from push_kids.mistakes.education_intake import (
    cancel_pending as cancel_pending,
)
from push_kids.mistakes.education_intake import (
    decide_education as decide_education,
)
from push_kids.mistakes.education_intake import (
    invalidate as invalidate,
)
from push_kids.mistakes.education_intake import (
    recognize_education as recognize_education,
)
from push_kids.mistakes.education_intake import (
    retry_mistake as retry_mistake,
)
from push_kids.mistakes.education_intake import (
    start_education as start_education,
)
from push_kids.mistakes.models import MistakeInput, MistakeSource
from push_kids.mistakes.ownership import bump, lock_scope, remember, replay, request_key
from push_kids.mistakes.review_queries import saved_items
from push_kids.mistakes.schemas import Decision, Draft, Selection
from push_kids.mistakes.service import (
    store_attempt,
    subject,
)
from push_kids.mistakes.sources import retire_cloud
from push_kids.persistence.models import LearningSubmission
from push_kids.platform.context import RequestContext
from push_kids.platform.database import begin_sqlite_write
from push_kids.platform.errors import (
    ClientUpgradeRequiredError,
    ConflictError,
    NotFoundError,
)


def lookup(db: Session, family: str, sid: str, lock: bool = False) -> MistakeInput:
    stmt = select(MistakeInput).where(MistakeInput.family_id == family, MistakeInput.id == sid)
    expanded = db.info.get("education_schema_ready") is True
    if expanded:
        stmt = stmt.options(undefer(MistakeInput.contract_version))
    if lock:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    row = db.scalar(stmt)
    if not row:
        raise NotFoundError("错题输入不存在")
    if (expanded and row.contract_version is not None) or not row.subject_id:
        raise ClientUpgradeRequiredError("请在新版错题核对入口处理此批材料")
    return row


def status(db: Session, c: RequestContext, sid: str) -> dict:
    row = lookup(db, c.family_id, sid)
    profile = ChildrenService.get_child(db, c.family_id, str(row.child_id))
    sub = inputs.read_input(db, c.family_id, sid)
    result = json.loads(str(row.result_json))
    entries = assisted.public_entries(
        result,
        c.role in ("manager", "editor")
        and row.actor_id == (c.member_id or "local")
        and decisions_allowed(str(row.phase), sub.state == "failed"),
    )
    saved = saved_items(db, c.family_id, str(row.child_id), sid, result)
    for item in saved:
        item["can_confirm_learning"] = bool(
            item["can_confirm_learning"] and profile.active and c.role in ("manager", "editor")
        )
    by_attempt = {x["attempt_id"]: x for x in saved if x.get("attempt_id")}
    for entry in entries:
        matching = by_attempt.get(entry.get("attempt_id"))
        if matching:
            entry.update(
                {k: matching[k] for k in ("revision", "review_state", "can_confirm_learning")}
            )
    response = {
        "id": sid,
        "child_id": row.child_id,
        "revision": row.revision,
        "phase": "failed" if sub.state == "failed" else row.phase,
        "media_ids": [m.id for m in inputs.input_media(db, sub)]
        if row.actor_id == (c.member_id or "local")
        else [],
        "saved_ids": list(result.get("items", {}).values()),
        "saved_items": saved,
        "pending": result.get("pending", []),
        "more": result.get("more", False),
        "entries": entries,
        "saved_count": len(result.get("items", {})),
        "pending_count": sum(e["state"] == "pending" for e in entries),
        "incomplete_count": sum(e["state"] == "incomplete" for e in entries),
        "excluded_count": sum(e["state"] == "excluded" for e in entries),
    }
    return _bounded_status(response)


def _bounded_status(response: dict) -> dict:
    """Keep the 64 KiB receipt budget; exact-attempt detail owns deferred scopes."""

    def size(value) -> int:
        return len(json.dumps(value, ensure_ascii=False, default=str).encode())

    for item in sorted(
        response["saved_items"], key=lambda x: size(x.get("links", [])), reverse=True
    ):
        if size(response) <= 64000:
            break
        if item.get("links"):
            item["link_count"] = len(item["links"])
            item["links"] = []
            item["scope_deferred"] = True
    if size(response) > 64000:
        # Saved entries have an authorized exact-attempt detail. Unresolved
        # parent-decision evidence must remain complete in the input receipt.
        for entry in response["entries"]:
            if entry.get("state") != "saved":
                continue
            for field in ("stem", "answer", "expected", "explanation"):
                value = entry.get(field)
                if isinstance(value, str) and len(value) > 300:
                    entry[field] = value[:300]
                    entry["display_truncated"] = True
    if size(response) > 65536:
        raise ConflictError("回执超出显示范围，请按原作答分别核对")
    return response


def start(db: Session, c: RequestContext, child: str, key: str, body: Draft) -> dict:
    lock_scope(db, c, child)
    token = request_key(c, "draft", key)
    fingerprint = digest(body.model_dump(mode="json"))
    old = replay(db, c.family_id, child, token, fingerprint)
    if old:
        return status(db, c, str(old.input_id))
    subject(db, c.family_id, child, body.subject_id)
    actor = c.member_id or "local"
    sid = inputs.create_input(db, c.family_id, child, body.occurred_at, actor)
    db.add(
        MistakeInput(
            family_id=c.family_id,
            child_id=child,
            id=sid,
            subject_id=body.subject_id,
            actor_id=actor,
            expected_count=body.expected_media_count,
        )
    )
    remember(db, c, child, token, fingerprint, "draft", sid, {})
    db.commit()
    return status(db, c, sid)


def _lock(db: Session, c: RequestContext, sid: str):
    begin_sqlite_write(db)
    initial = lookup(db, c.family_id, sid)
    lock_scope(db, c, str(initial.child_id))
    if initial.actor_id != (c.member_id or "local"):
        raise NotFoundError("错题输入不存在")
    job = mistake_jobs.job_for_input(db, c.family_id, sid)
    sub = inputs.read_input(db, c.family_id, sid, lock=True)
    row = lookup(db, c.family_id, sid, True)
    if row.child_id != sub.child_id or row.actor_id != sub.intake_actor:
        raise NotFoundError("错题输入不存在")
    return row, sub, job


def recognize(
    db: Session,
    c: RequestContext,
    sid: str,
    key: str,
    body: Selection,
    *,
    assisted_enabled: bool = False,
) -> dict:
    row, sub, job = _lock(db, c, sid)
    family, child = c.family_id, str(row.child_id)
    token = request_key(c, "extract", key)
    fingerprint = digest([sid, body.model_dump(mode="json")])
    old = replay(db, family, child, token, fingerprint)
    if old:
        return status(db, c, str(old.input_id))
    if body.mode == "assisted" and not assisted_enabled:
        raise ConflictError("AI核对暂未启用，请使用明确选题或手动录入")
    previous_mode = json.loads(str(row.selection_json)).get("mode")
    receipts = json.loads(str(row.result_json))
    if body.mode == "assisted" and previous_mode != "assisted" and receipts.get("items"):
        raise ConflictError("已有指定范围的收录，请只补充未处理的题目")
    if previous_mode == "assisted" and body.mode != "assisted":
        raise ConflictError("请从分项回执确认，补图或重新选题请新建输入")
    if row.revision != body.input_revision or (
        row.phase not in ("uploading", "needs_selection", "needs_material", "partial")
        and sub.state != "failed"
    ):
        raise ConflictError("输入已变化，请重新获取处理结果")
    media = inputs.input_media(db, sub)
    if len(media) != row.expected_count:
        raise ConflictError("请先上传所选全部题图")
    pages = {m.id: i for i, m in enumerate(media, 1)}
    if any(r.media_id not in pages for r in body.regions):
        raise InvalidRange("选区与当前题图不匹配")
    regions = [{"item": r.item, "page": pages[r.media_id], "box": r.box} for r in body.regions]
    if len({(r["page"], r["box"]) for r in regions}) != len(regions):
        raise InvalidRange("不能重复指定同一选区")
    scope = {
        "mode": body.mode,
        "numbers": sorted(body.numbers),
        "regions": sorted(regions, key=canonical),
        "checks": inputs.media_keys(db, sub, media),
    }
    exact = material_key(
        str(row.subject_id),
        sub.occurred_at,
        [scope, body.manual_question, body.manual_answer, body.manual_note],
        token if body.record_another_event else None,
    )
    prior = replay(db, family, child, exact, exact)
    target = sid
    if prior and prior.input_id != sid:
        target = str(prior.input_id)
        previous = lookup(db, family, target, True)
        previous_data = json.loads(str(previous.result_json))
        replaceable = previous.phase in ("cancelled", "needs_selection", "needs_material") or (
            inputs.read_input(db, family, target).state == "failed"
            and not previous_data.get("items")
        )
        if replaceable and not previous_data.get("entries"):
            prior.input_id = sid
            target = sid
        elif row.phase == "uploading":
            row.phase = "cancelled"
            inputs.set_input_state(db, sub, "cancelled")
    remember(db, c, child, token, fingerprint, "recognize", target, {}, revision=row.revision)
    if target == sid:
        if not prior:
            remember(db, c, child, exact, exact, "material", sid, {}, revision=row.revision)
        if body.mode == "assisted" and receipts.get("entries"):
            scope["retry_numbers"] = receipts.get("pending", [])
        row.selection_json = canonical(scope)
        row.phase = "processing"
        inputs.set_input_state(db, sub, "queued", row.selection_json)
        if body.mode == "manual":
            item = ExtractedItem(
                number="manual",
                pages=list(pages.values()),
                stem=body.manual_question or "题目见原图",
                diagram=None,
                answer=body.manual_answer,
                reference_answer=None,
                mark=None,
                complete=True,
            )
            complete(db, sub, ExtractedSheet(items=[item], more=False), note=body.manual_note)
        else:
            mistake_jobs.enqueue(db, family, sid, job)
    db.commit()
    return status(db, c, target)


def complete(
    db: Session, submission: LearningSubmission, sheet: ExtractedSheet, *, note: str | None = None
) -> None:
    family, child, sid = str(submission.family_id), str(submission.child_id), str(submission.id)
    row = lookup(db, family, sid, True)
    if (
        row.phase != "processing"
        or child != row.child_id
        or row.actor_id != submission.intake_actor
    ):
        raise ConflictError("输入已失效")
    ChildrenService.require_active_child(db, family, child)
    require_author(db, family, str(row.actor_id))
    owner = subject(db, family, child, str(row.subject_id))
    media = inputs.input_media(db, submission)
    scope = json.loads(str(row.selection_json))
    if inputs.media_keys(db, submission, media) != scope["checks"]:
        raise ConflictError("题图已变化")
    result = json.loads(str(row.result_json))
    saved = result.get("items", {})
    assert submission.occurred_at and row.revision
    mode = scope["mode"]
    if mode == "assisted":
        if not isinstance(sheet, AssistedSheet):
            raise ConflictError("核对结果不完整，请重试或明确选题")
        assisted.complete(db, row, submission, owner, media, sheet)
        row.revision += 1
        inputs.set_input_state(db, submission, "confirmed")
        return
    numbers = set(scope["numbers"]) | {r["item"] for r in scope["regions"]}
    pending = set(numbers).union(result.get("pending", []) if mode == "numbers" else [])
    counts = Counter(it.number for it in sheet.items)
    changed = False
    for item in sheet.items:
        n = item.number
        if numbers and n not in numbers or mode == "marked" and not item.mark:
            continue
        fragments = [r for r in scope["regions"] if r["item"] == n]
        pages = set(item.pages)
        if (
            counts[n] != 1
            or not item.complete
            or not item.stem
            or min(pages) < 1
            or max(pages) > len(media)
            or (fragments and pages != {r["page"] for r in fragments})
        ):
            pending.add(n)
            continue
        item_key = (
            ("region:" + digest([{k: v for k, v in f.items() if k != "item"} for f in fragments]))
            if fragments
            else n
        )
        if item_key not in saved:
            if len(saved) >= 20:
                pending.add(n)
                continue
            q, a = store_attempt(
                db,
                owner,
                when=submission.occurred_at,
                stem=item.stem,
                note=note,
                answer=item.answer or None,
                reference=item.reference_answer or None,
                basis=mode,
                image_pages=tuple(sorted(pages)) if mode != "manual" else (),
                mark=item.mark,
                diagram=item.diagram or None,
                input_id=sid,
                item_key=digest(item_key),
                revision=row.revision,
            )
            for i, part in enumerate(fragments or [{"page": p} for p in sorted(pages)]):
                db.add(
                    MistakeSource(
                        family_id=family,
                        child_id=child,
                        attempt_id=a.id,
                        media_id=media[part["page"] - 1].id,
                        submission_id=sid,
                        fragment_key=digest(part),
                        ordinal=i,
                        region_json=canonical(part.get("box")),
                    )
                )
            saved[item_key] = str(q.id)
            changed = True
        pending.discard(n)
    if changed:
        bump(db, family, child)
    row.result_json = canonical(
        {**result, "items": saved, "pending": sorted(pending), "more": sheet.more}
    )
    row.phase = (
        ("partial" if saved else "needs_material")
        if pending or sheet.more
        else ("saved" if saved else "needs_selection" if mode == "marked" else "needs_material")
    )
    row.revision += 1
    inputs.set_input_state(db, submission, "confirmed")


def decide(db: Session, c: RequestContext, sid: str, key: str, body: Decision) -> dict:
    row, sub, _ = _lock(db, c, sid)
    token = request_key(c, "decision", key)
    fingerprint = digest([sid, body.model_dump(mode="json")])
    if replay(db, c.family_id, str(row.child_id), token, fingerprint):
        return status(db, c, sid)
    if row.revision != body.expected_revision or not decisions_allowed(
        str(row.phase), sub.state == "failed"
    ):
        raise ConflictError("输入已变化，请重新获取处理结果")
    owner = subject(db, c.family_id, str(row.child_id), str(row.subject_id))
    correction = body.decision == "correct" and any(
        e["item_id"] == body.item_id and e["state"] == "saved"
        for e in json.loads(str(row.result_json)).get("entries", [])
    )
    assisted.decide(db, row, sub, owner, inputs.input_media(db, sub), body.item_id, body.decision)
    row.revision += 1
    inputs.set_input_state(db, sub, "confirmed")
    remember(
        db, c, str(row.child_id), token, fingerprint, "decision", sid, {}, revision=row.revision
    )
    db.commit()
    if correction:
        logging.getLogger(__name__).info("mistake_corrected count=1")
    return status(db, c, sid)


def cancel(db: Session, c: RequestContext, sid: str) -> dict:
    row, sub, job = _lock(db, c, sid)
    if row.phase not in ("saved", "cancelled"):
        if job:
            mistake_jobs.cancel(db, c.family_id, sid)
        data = json.loads(str(row.result_json))
        saved = data.get("items", {})
        row.phase = "saved" if saved else "cancelled"
        row.result_json = canonical(
            {
                "items": saved,
                "entries": [e for e in data.get("entries", []) if e["state"] == "saved"],
            }
        )
        row.selection_json = "{}"
        row.revision += 1
        inputs.set_input_state(db, sub, "confirmed" if saved else "cancelled")
        retire_cloud(db, c.family_id, str(row.child_id), sid)
        db.commit()
    return status(db, c, sid)
