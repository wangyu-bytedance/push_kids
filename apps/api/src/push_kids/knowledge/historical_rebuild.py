"""Plan and apply exact, bounded batches of confirmed historical review material."""

import json
from datetime import datetime
from hashlib import sha256
from sqlite3 import Connection
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, or_, select, text
from sqlalchemy.orm import Session

from push_kids.agent_processing.history_search import add_search_terms
from push_kids.children.service import ChildrenService
from push_kids.families.service import FamilyService
from push_kids.knowledge.historical_evidence import (
    EVIDENCE_LIMIT,
    confirmed_history_evidence,
    evidence_text,
)
from push_kids.knowledge.historical_models import HistoricalReviewBatch
from push_kids.knowledge.maintenance import KnowledgeRepairConflict
from push_kids.knowledge.normalization import normalize_knowledge_name
from push_kids.knowledge.supersession import supersede
from push_kids.persistence.models import (
    Child,
    KnowledgeItem,
    KnowledgeSearchTerm,
    ReviewItem,
    ReviewScheduleOverride,
    Subject,
)
from push_kids.planning.supersession import (
    PendingPlanSlot,
    SupersessionRecoveryConflict,
    pending_supersession_slots,
    reconcile_superseded,
    restore_supersession_slots,
)
from push_kids.platform.errors import ConflictError

REVISION = "FEAT-001-FEAT-014-KNOWLEDGE-EXAM-QUESTIONS-R3"
SCAN_LIMIT = 40
CHANGE_LIMIT = 6
MEMBER_LIMIT = 8
PLAN_LIMIT = 16
Identity = Annotated[str, Field(min_length=1, max_length=36)]
Rule = Annotated[str, Field(min_length=1, max_length=200)]


class HistoricalEdit(BaseModel):
    """One editor-reviewed identity proposal, with exact claims bound to record IDs."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    knowledge_ids: list[Identity] = Field(min_length=1, max_length=MEMBER_LIMIT)
    name: str = Field(min_length=1, max_length=120)
    category: str = Field(min_length=1, max_length=50)
    rules: list[Rule] = Field(max_length=8)
    confirmed_record_ids: list[Identity] = Field(min_length=1, max_length=EVIDENCE_LIMIT)
    equivalence_basis: str = Field(default="", max_length=500)


class HistoricalEvidencePending(KnowledgeRepairConflict):
    """The proposal requires a further evidence or parent-scope decision."""


def manifest_digest(manifest: dict) -> str:
    data = json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(data.encode()).hexdigest()


def _child(db: Session, family: str, child: str, *, lock: bool = False) -> Child:
    query = select(Child).where(Child.family_id == family, Child.id == child)
    if lock:
        # A SQLite read transaction cannot be promoted reliably after a concurrent commit.
        if db.get_bind().dialect.name == "sqlite":
            driver = db.connection().connection.driver_connection
            if isinstance(driver, Connection) and not driver.in_transaction:
                db.execute(text("BEGIN IMMEDIATE"))
        try:
            FamilyService.lock_active_data_scope(db, family)
        except ConflictError as exc:
            raise KnowledgeRepairConflict("family_state_changed") from exc
        query = query.with_for_update().execution_options(populate_existing=True)
    elif not db.scalar(select(FamilyService.data_scope_available(family))):
        raise KnowledgeRepairConflict("family_state_changed")
    row = db.scalar(query)
    if row is None or row.deleting:
        raise KnowledgeRepairConflict("child_state_changed")
    return row


def _knowledge_state(row: KnowledgeItem) -> dict:
    assert row.created_at is not None
    return {
        "id": row.id,
        "subject_id": row.subject_id,
        "created_at": row.created_at.isoformat(),
        "name": row.name,
        "normalized_name": row.normalized_name,
        "category": row.category,
        "status": row.review_status,
        "superseded_by": row.superseded_by_knowledge_id,
        "superseded_at": row.superseded_at.isoformat() if row.superseded_at else None,
        "policy": row.supersession_policy_revision,
    }


def _review_state(row: ReviewItem | None) -> dict | None:
    if row is None:
        return None
    assert row.due_date is not None
    return {
        "id": row.id,
        "step": row.step,
        "due_date": row.due_date.isoformat(),
        "review_count": row.review_count,
        "last_reviewed_on": row.last_reviewed_on.isoformat() if row.last_reviewed_on else None,
        "version": row.state_version,
        "active": row.active,
    }


def _reviews(db: Session, family: str, child: str, ids: list[str]) -> dict[str, ReviewItem]:
    return {
        str(row.knowledge_item_id): row
        for row in db.scalars(
            select(ReviewItem)
            .where(
                ReviewItem.family_id == family,
                ReviewItem.child_id == child,
                ReviewItem.knowledge_item_id.in_(ids),
            )
            .execution_options(populate_existing=True)
        )
    }


def scan_history(
    db: Session,
    family: str,
    child: str,
    *,
    after: dict | None = None,
    limit: int = SCAN_LIMIT,
) -> dict:
    profile = _child(db, family, child)
    if not 1 <= limit <= SCAN_LIMIT:
        raise ValueError("invalid_scan_limit")
    ceiling: datetime | None
    ceiling_id: str | None
    query = (
        select(KnowledgeItem, Subject.name)
        .join(Subject, Subject.id == KnowledgeItem.subject_id)
        .where(
            KnowledgeItem.family_id == family,
            KnowledgeItem.child_id == child,
            Subject.family_id == family,
            Subject.child_id == child,
        )
    )
    if after is not None:
        if after.get("family_id") != family or after.get("child_id") != child:
            raise KnowledgeRepairConflict("cursor_scope_changed")
        ceiling = datetime.fromisoformat(after["ceiling"])
        ceiling_id = after["ceiling_id"]
        created = datetime.fromisoformat(after["created_at"])
        query = query.where(
            or_(
                KnowledgeItem.created_at > created,
                (KnowledgeItem.created_at == created) & (KnowledgeItem.id > after["id"]),
            )
        )
    else:
        last_key = db.execute(
            query.with_only_columns(KnowledgeItem.created_at, KnowledgeItem.id)
            .order_by(KnowledgeItem.created_at.desc(), KnowledgeItem.id.desc())
            .limit(1)
        ).one_or_none()
        ceiling, ceiling_id = last_key if last_key is not None else (None, None)
    # Use the stored key, since MySQL may round timestamp precision at insert time.
    if ceiling is not None:
        rows = db.execute(
            query.where(
                or_(
                    KnowledgeItem.created_at < ceiling,
                    (KnowledgeItem.created_at == ceiling) & (KnowledgeItem.id <= ceiling_id),
                )
            )
            .order_by(KnowledgeItem.created_at, KnowledgeItem.id)
            .limit(limit + 1)
        ).all()
    else:
        rows = []
    items = []
    reviews = _reviews(db, family, child, [str(k.id) for k, _ in rows[:limit]])
    for knowledge, subject in rows[:limit]:
        entry = _knowledge_state(knowledge)
        evidence = confirmed_history_evidence(db, family, child, [str(knowledge.id)])
        entry.update(
            subject=subject,
            review=_review_state(reviews.get(str(knowledge.id))),
            evidence=evidence[:EVIDENCE_LIMIT],
            more_evidence=len(evidence) > EVIDENCE_LIMIT,
            status="pending"
            if not any(evidence_text(row) for row in evidence)
            else ("alias" if knowledge.review_status == "superseded" else "reviewable"),
        )
        items.append(entry)
    cursor = None
    if len(rows) > limit:
        assert ceiling is not None
        last = items[-1]
        cursor = dict(
            family_id=family,
            child_id=child,
            id=last["id"],
            created_at=last["created_at"],
            ceiling=ceiling.isoformat(),
            ceiling_id=ceiling_id,
        )
    return {
        "revision": REVISION,
        "family_id": family,
        "child_id": child,
        "archived": not profile.active,
        "items": items,
        "next": cursor,
    }


def scan_knowledge_evidence(
    db: Session, family: str, child: str, knowledge: str, *, after: dict | None = None
) -> dict:
    """Follow older confirmed source links without relying on the inventory's evidence sample."""
    _child(db, family, child)
    _members(db, family, child, [knowledge])
    scope = {"family_id": family, "child_id": child, "knowledge_id": knowledge}
    position = None
    if after is not None:
        if any(after.get(key) != value for key, value in scope.items()):
            raise KnowledgeRepairConflict("cursor_scope_changed")
        position = (datetime.fromisoformat(after["occurred_at"]), after["record_id"])
    entries = confirmed_history_evidence(db, family, child, [knowledge], after=position)
    page = entries[:EVIDENCE_LIMIT]
    cursor = None
    if len(entries) > EVIDENCE_LIMIT:
        cursor = scope | {
            "occurred_at": page[-1]["occurred_at"],
            "record_id": page[-1]["record_id"],
        }
    return scope | {"revision": REVISION, "items": page, "next": cursor}


def _members(db: Session, family: str, child: str, ids: list[str]) -> list[KnowledgeItem]:
    rows = list(
        db.scalars(
            select(KnowledgeItem)
            .join(Subject, Subject.id == KnowledgeItem.subject_id)
            .where(
                KnowledgeItem.id.in_(ids),
                KnowledgeItem.family_id == family,
                KnowledgeItem.child_id == child,
                Subject.family_id == family,
                Subject.child_id == child,
                Subject.kind == "learning",
            )
            .order_by(KnowledgeItem.created_at, KnowledgeItem.id)
            .execution_options(populate_existing=True)
        )
    )
    if len(rows) != len(ids) or len({row.subject_id for row in rows}) != 1:
        raise KnowledgeRepairConflict("knowledge_scope_changed")
    return rows


def _attached_aliases(
    db: Session, family: str, child: str, rows: list[KnowledgeItem]
) -> list[KnowledgeItem]:
    claimed = {str(row.id) for row in rows}
    frontier = list(claimed)
    aliases: list[KnowledgeItem] = []
    while frontier:
        found = list(
            db.scalars(
                select(KnowledgeItem)
                .where(
                    KnowledgeItem.family_id == family,
                    KnowledgeItem.child_id == child,
                    KnowledgeItem.subject_id == rows[0].subject_id,
                    KnowledgeItem.superseded_by_knowledge_id.in_(frontier),
                )
                .order_by(KnowledgeItem.id)
                .limit(MEMBER_LIMIT - len(aliases) + 1)
                .execution_options(populate_existing=True)
            )
        )
        if len(aliases) + len(found) > MEMBER_LIMIT:
            raise KnowledgeRepairConflict("too_many_attached_aliases")
        frontier = [str(alias.id) for alias in found]
        if claimed.intersection(frontier) or any(
            alias.review_status != "superseded" for alias in found
        ):
            raise KnowledgeRepairConflict("invalid_alias_chain")
        claimed.update(frontier)
        aliases.extend(found)
    return aliases


def _term_is_confirmed(rule: str, confirmed_text: str) -> bool:
    # Exact confirmed language only. A reviewer can leave a paraphrase pending for a parent.
    return rule == confirmed_text or any(
        fragment.strip() == rule for fragment in confirmed_text.splitlines()
    )


def _approved_change(db: Session, family: str, child: str, edit: HistoricalEdit) -> dict:
    members = _members(db, family, child, edit.knowledge_ids)
    if any(row.review_status != "normal" for row in members):
        raise KnowledgeRepairConflict("source_already_superseded")
    canonical, *merged = members
    aliases = _attached_aliases(db, family, child, members)
    ids = [str(row.id) for row in (*members, *aliases)]
    evidence = confirmed_history_evidence(
        db, family, child, ids, record_ids=edit.confirmed_record_ids
    )
    evidence = evidence[:EVIDENCE_LIMIT]
    confirmed = [record for record in evidence if evidence_text(record)]
    present = {record["record_id"] for record in confirmed}
    if set(edit.confirmed_record_ids) - present:
        raise HistoricalEvidencePending("evidence_not_confirmed_or_ambiguous")
    rules = list(dict.fromkeys(edit.rules))
    supported = [
        rule
        for rule in rules
        if any(_term_is_confirmed(rule, text) for rec in confirmed for text in evidence_text(rec))
    ]
    normal_ids = {str(row.id) for row in members}
    if merged:
        per_member = {
            kid: {
                text
                for rec in confirmed
                if rec["knowledge_id"] == kid
                for text in evidence_text(rec)
            }
            for kid in normal_ids
        }
        if not all(per_member.values()) or (
            not set.intersection(*per_member.values()) and not edit.equivalence_basis
        ):
            raise HistoricalEvidencePending("equivalence_evidence_required")
    normalized = normalize_knowledge_name(edit.name)
    if not normalized:
        raise KnowledgeRepairConflict("target_name_invalid")
    existing_identity = db.scalar(
        select(KnowledgeItem.id).where(
            KnowledgeItem.family_id == family,
            KnowledgeItem.child_id == child,
            KnowledgeItem.subject_id == canonical.subject_id,
            KnowledgeItem.normalized_name == normalized,
            KnowledgeItem.category == edit.category,
            KnowledgeItem.id.not_in(ids),
        )
    )
    if existing_identity is not None:
        raise HistoricalEvidencePending("target_identity_exists")
    reviews = _reviews(db, family, child, ids)
    plan_slots = {}
    for row in merged:
        review = reviews.get(str(row.id))
        if review is None:
            continue
        reserved = db.scalar(
            select(ReviewScheduleOverride.review_item_id).where(
                ReviewScheduleOverride.family_id == family,
                ReviewScheduleOverride.child_id == child,
                ReviewScheduleOverride.review_item_id == review.id,
            )
        )
        if reserved:
            raise HistoricalEvidencePending("pending_parent_reservation")
        try:
            slots = pending_supersession_slots(
                db, family, child, str(review.id), limit=PLAN_LIMIT + 1
            )
        except SupersessionRecoveryConflict as exc:
            raise HistoricalEvidencePending(str(exc)) from exc
        if len(slots) > PLAN_LIMIT:
            raise HistoricalEvidencePending("too_many_pending_plan_slots")
        plan_slots[str(row.id)] = slots
    return {
        "edit": edit.model_dump(),
        "target_id": canonical.id,
        "target_normalized_name": normalized,
        "merged_ids": [row.id for row in merged],
        "attached_alias_ids": [row.id for row in aliases],
        "old": [_knowledge_state(row) for row in (*members, *aliases)],
        "reviews": {kid: _review_state(reviews.get(kid)) for kid in ids},
        "plan_slots": plan_slots,
        "evidence": evidence,
        "evidence_digest": manifest_digest({"evidence": evidence}),
        "rules": supported,
        "pending_rules": [rule for rule in rules if rule not in supported],
    }


def build_manifest(db: Session, family: str, child: str, edits: list[HistoricalEdit]) -> dict:
    profile = _child(db, family, child)
    if not 1 <= len(edits) <= CHANGE_LIMIT:
        raise ValueError("invalid_edit_limit")
    changes = []
    pending = []
    for edit in edits:
        try:
            changes.append(_approved_change(db, family, child, edit))
        except HistoricalEvidencePending as exc:
            pending.append({"edit": edit.model_dump(), "reason": str(exc)})
    all_ids = [row["id"] for change in changes for row in change["old"]]
    targets = [
        (
            change["old"][0]["subject_id"],
            change["target_normalized_name"],
            change["edit"]["category"],
        )
        for change in changes
    ]
    if len(all_ids) != len(set(all_ids)) or len(targets) != len(set(targets)):
        raise KnowledgeRepairConflict("overlapping_edits")
    return {
        "revision": REVISION,
        "family_id": family,
        "child_id": child,
        "archived": not profile.active,
        "edits": [edit.model_dump() for edit in edits],
        "changes": changes,
        "pending": pending,
    }


def _rename(db: Session, row: KnowledgeItem, name: str, normalized: str, category: str) -> None:
    db.execute(
        delete(KnowledgeSearchTerm).where(
            KnowledgeSearchTerm.family_id == row.family_id,
            KnowledgeSearchTerm.child_id == row.child_id,
            KnowledgeSearchTerm.subject_id == row.subject_id,
            KnowledgeSearchTerm.knowledge_item_id == row.id,
        )
    )
    row.name, row.normalized_name, row.category = name, normalized, category
    db.flush()
    add_search_terms(db, row)


def _apply_change(db: Session, family: str, child: str, change: dict, source: str) -> dict:
    from push_kids.knowledge.review_materials import enqueue_historical

    rows = _members(db, family, child, [entry["id"] for entry in change["old"]])
    by_id = {str(row.id): row for row in rows}
    target = by_id[change["target_id"]]
    for kid in change["merged_ids"]:
        if not supersede(db, family, child, kid, str(target.id)):
            raise KnowledgeRepairConflict("supersession_rejected")
        reconcile_superseded(db, family, child, kid)
    for kid in change["attached_alias_ids"]:
        by_id[kid].superseded_by_knowledge_id = target.id
    for row in rows:
        if (
            row.id != target.id
            and row.normalized_name == change["target_normalized_name"]
            and row.category == change["edit"]["category"]
        ):
            # Free the canonical identity without deleting the retired entry or its original name.
            _rename(db, row, str(row.name), f"~historical:{row.id}", str(row.category))
    _rename(
        db,
        target,
        change["edit"]["name"],
        change["target_normalized_name"],
        change["edit"]["category"],
    )
    enqueue_historical(db, target, change["rules"], source)
    ChildrenService.invalidate_review_inventory(db, family, child)
    db.flush()
    for row in rows:
        # MySQL's timestamp column precision can differ from the in-memory assigned value.
        db.refresh(row)
    reviews = _reviews(db, family, child, list(by_id))
    return {
        "old": change["old"],
        "post": [_knowledge_state(row) for row in rows],
        "post_reviews": {kid: _review_state(reviews.get(kid)) for kid in change["merged_ids"]},
        "target_id": target.id,
        "plan_slots": change["plan_slots"],
    }


def _journal(db: Session, family: str, child: str, digest: str) -> HistoricalReviewBatch | None:
    return db.scalar(
        select(HistoricalReviewBatch)
        .where(
            HistoricalReviewBatch.id == digest,
            HistoricalReviewBatch.family_id == family,
            HistoricalReviewBatch.child_id == child,
        )
        .with_for_update()
    )


def apply_manifest(db: Session, manifest: dict, approved_digest: str) -> str:
    """Recheck the approved bounds under the child lock and write one atomic batch."""
    if manifest_digest(manifest) != approved_digest or manifest.get("revision") != REVISION:
        raise KnowledgeRepairConflict("manifest_digest_changed")
    family, child = manifest["family_id"], manifest["child_id"]
    _child(db, family, child, lock=True)
    journal = _journal(db, family, child, approved_digest)
    if journal is not None:
        return "already_applied" if journal.state == "applied" else "already_rolled_back"
    if not 1 <= len(manifest["edits"]) <= CHANGE_LIMIT:
        raise ValueError("invalid_edit_limit")
    edits = [HistoricalEdit.model_validate(edit) for edit in manifest["edits"]]
    if build_manifest(db, family, child, edits) != manifest:
        raise KnowledgeRepairConflict("manifest_baseline_changed")
    if not manifest["changes"]:
        return "nothing_to_apply"
    results = [
        _apply_change(db, family, child, change, approved_digest) for change in manifest["changes"]
    ]
    db.add(
        HistoricalReviewBatch(
            id=approved_digest,
            family_id=family,
            child_id=child,
            state="applied",
            rollback_json=json.dumps(results, ensure_ascii=False),
        )
    )
    db.flush()
    return "applied"


def _rollback_change(
    db: Session, family: str, child: str, saved: dict, source: str
) -> dict[str, list[PendingPlanSlot]]:
    from push_kids.knowledge.review_materials import revert_historical

    rows = _members(db, family, child, [entry["id"] for entry in saved["old"]])
    by_id = {str(row.id): row for row in rows}
    reviews = _reviews(db, family, child, list(by_id))
    if [_knowledge_state(row) for row in rows] != saved["post"] or any(
        _review_state(reviews.get(kid)) != state for kid, state in saved["post_reviews"].items()
    ):
        raise KnowledgeRepairConflict("rollback_baseline_changed")
    revert_historical(db, family, saved["target_id"], source)
    for before in saved["old"]:
        row = by_id[before["id"]]
        if (row.name, row.normalized_name, row.category) != (
            before["name"],
            before["normalized_name"],
            before["category"],
        ):
            _rename(db, row, before["name"], before["normalized_name"], before["category"])
        row.review_status = before["status"]
        row.superseded_by_knowledge_id = before["superseded_by"]
        row.superseded_at = (
            datetime.fromisoformat(before["superseded_at"]) if before["superseded_at"] else None
        )
        row.supersession_policy_revision = before["policy"]
    db.flush()
    by_review = {}
    for kid, slots in saved["plan_slots"].items():
        review = reviews[kid]
        review.state_version = int(review.state_version or 0) + 1
        by_review[str(review.id)] = slots
    ChildrenService.invalidate_review_inventory(db, family, child)
    return by_review


def rollback_manifest(db: Session, family: str, child: str, approved_digest: str) -> str:
    _child(db, family, child, lock=True)
    journal = _journal(db, family, child, approved_digest)
    if journal is None:
        raise KnowledgeRepairConflict("unknown_approved_batch")
    if journal.state == "rolled_back":
        return "already_rolled_back"
    slots: dict[str, list[PendingPlanSlot]] = {}
    for saved in reversed(json.loads(str(journal.rollback_json))):
        slots.update(_rollback_change(db, family, child, saved, approved_digest))
    if slots:
        try:
            restore_supersession_slots(db, family, child, slots)
        except SupersessionRecoveryConflict as exc:
            raise KnowledgeRepairConflict(str(exc)) from exc
    journal.state = "rolled_back"
    db.flush()
    return "rolled_back"
