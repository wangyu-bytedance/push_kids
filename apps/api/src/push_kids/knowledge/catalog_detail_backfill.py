"""Closed transaction-neutral maintenance; private manifests must not enter logs."""

import copy
import hashlib
import json
from collections.abc import Callable
from datetime import date, datetime
from typing import NoReturn
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.knowledge.catalog_receipt import KIND as SOURCE_KIND
from push_kids.knowledge.historical_models import HistoricalReviewBatch
from push_kids.knowledge.review_material_contracts import ExamPoint, GeneratedQuestion, Rule
from push_kids.knowledge.review_materials import encode, point_key
from push_kids.knowledge.review_models import ReviewMaterial, ReviewQuestion
from push_kids.persistence.models import Child, Family, KnowledgeItem
from push_kids.platform.database import begin_sqlite_write
from push_kids.platform.errors import ConflictError

REVISION = "CATALOG-DETAILS-SPEC-01"
KIND = "catalog-details-receipt-v1"
MAX_TARGETS = 126
SelectionGuard = Callable[[Session, str, str, set[str]], None]


class QuestionPatch(GeneratedQuestion):
    model_config = ConfigDict(extra="forbid")
    id: str | None = Field(default=None, min_length=1, max_length=36)
    exam_point_id: str = Field(min_length=1, max_length=36)
    ordinal: int = Field(ge=1, le=2)


class Target(BaseModel):
    model_config = ConfigDict(extra="forbid")
    knowledge_id: str = Field(min_length=1, max_length=36)
    material_id: str = Field(min_length=1, max_length=36)
    exam_points: list[ExamPoint] = Field(min_length=1, max_length=12)
    questions: list[QuestionPatch] = Field(default_factory=list, max_length=24)
    gap_codes: list[str] = Field(default_factory=list, max_length=24)


def _reject(code: str) -> NoReturn:
    raise ConflictError("catalog_details_" + code)


def _digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()


def _snapshot(row) -> dict:
    return {
        column.name: value.isoformat() if isinstance(value, date | datetime) else value
        for column in row.__table__.columns
        for value in (getattr(row, column.name),)
    }


def _rows(db: Session, query, cap: int, lock: bool):
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    rows = list(db.scalars(query.limit(cap + 1)))
    if len(rows) > cap:
        _reject("cap")
    return rows


def _receipt(db: Session, context: dict, receipt_id: str, lock: bool):
    rows = _rows(
        db,
        select(HistoricalReviewBatch).where(
            HistoricalReviewBatch.id == receipt_id,
            HistoricalReviewBatch.family_id == context["family"],
            HistoricalReviewBatch.child_id == context["child"],
        ),
        1,
        lock,
    )
    return rows[0] if rows else None


def _scope(db: Session, context: dict, lock: bool) -> dict:
    family, child = context["family"], context["child"]
    families = _rows(db, select(Family).where(Family.id == family), 1, lock)
    children = _rows(db, select(Child).where(Child.family_id == family, Child.id == child), 1, lock)
    if not families or families[0].status != "active":
        _reject("family")
    if not children or not children[0].active or children[0].deleting:
        _reject("child")
    source = _receipt(db, context, context["source_digest"], lock)
    if source is None or source.state != "verified":
        _reject("source_receipt")
    payload = json.loads(source.rollback_json)
    if payload.get("kind") != SOURCE_KIND or payload.get("digest") != context["source_digest"]:
        _reject("source_receipt")
    bindings = payload.get("new_ids", {})
    original_ids = {item.get("knowledge_id") for item in bindings.values()}
    if None in original_ids or not 1 <= len(bindings) <= MAX_TARGETS:
        _reject("source_scope")
    knowledge = _rows(
        db,
        select(KnowledgeItem)
        .where(KnowledgeItem.family_id == family, KnowledgeItem.child_id == child)
        .order_by(KnowledgeItem.id),
        MAX_TARGETS,
        lock,
    )
    expected = context["expected_knowledge_ids"]
    if (
        not expected
        or len(expected) != len(set(expected))
        or {row.id for row in knowledge} != set(expected)
        or not set(expected) <= original_ids
        or any(row.review_status != "normal" for row in knowledge)
    ):
        _reject("scope")
    return {"source": _digest(payload), "knowledge": [_snapshot(row) for row in knowledge]}


def _current(db: Session, context: dict, lock: bool):
    family, child = context["family"], context["child"]
    materials = _rows(
        db,
        select(ReviewMaterial)
        .where(
            ReviewMaterial.family_id == family,
            ReviewMaterial.child_id == child,
            ReviewMaterial.knowledge_id.in_(context["expected_knowledge_ids"]),
        )
        .order_by(ReviewMaterial.id),
        MAX_TARGETS,
        lock,
    )
    if len(materials) != len(context["expected_knowledge_ids"]) or {
        row.knowledge_id for row in materials
    } != set(context["expected_knowledge_ids"]):
        _reject("material_scope")
    if any(
        row.status in {"queued", "running"} or row.lease_token or row.lease_until
        for row in materials
    ):
        _reject("active_job")
    questions = _rows(
        db,
        select(ReviewQuestion)
        .where(
            ReviewQuestion.family_id == family,
            ReviewQuestion.child_id == child,
            ReviewQuestion.material_id.in_([row.id for row in materials]),
        )
        .order_by(ReviewQuestion.id),
        MAX_TARGETS * 24,
        lock,
    )
    return materials, questions


def _state(materials, questions) -> dict:
    return {
        "materials": sorted([_snapshot(row) for row in materials], key=lambda row: row["id"]),
        "questions": sorted([_snapshot(row) for row in questions], key=lambda row: row["id"]),
    }


def _build_after(before: dict, targets: list[Target], insert_ids: dict | None = None) -> dict:
    after = copy.deepcopy(before)
    by_material = {row["id"]: row for row in after["materials"]}
    if {target.material_id for target in targets} != set(by_material) or len(targets) != len(
        by_material
    ):
        _reject("target_scope")
    for target in targets:
        row = by_material[target.material_id]
        if row["knowledge_id"] != target.knowledge_id:
            _reject("target_scope")
        rules = [Rule.model_validate(rule) for rule in json.loads(row["rules_json"])]
        rule_ids = {rule.id for rule in rules}
        old_points = {point["id"]: point for point in json.loads(row["exam_points_json"])}
        points = {point.id: point for point in target.exam_points}
        if len(points) != len(target.exam_points) or not set(old_points) <= points.keys():
            _reject("point_ids")
        for candidate in points.values():
            if not set(candidate.rule_ids) <= rule_ids or len(set(candidate.rule_ids)) != len(
                candidate.rule_ids
            ):
                _reject("point_rules")
            if (
                candidate.id in old_points
                and list(candidate.rule_ids) != old_points[candidate.id]["rule_ids"]
            ):
                _reject("changed_rule_ids")
        questions = [q for q in after["questions"] if q["material_id"] == row["id"]]
        by_id = {q["id"]: q for q in questions}
        patched: set[str] = set()
        for patch in target.questions:
            point = points.get(patch.exam_point_id)
            if point is None:
                _reject("question_point")
            if patch.id is not None:
                question = by_id.get(patch.id)
                if question is None or patch.id in patched:
                    _reject("question_id")
                if question["exam_point_id"] != point.id or question["ordinal"] != patch.ordinal:
                    _reject("question_identity")
                patched.add(patch.id)
            else:
                question = {
                    "id": (
                        insert_ids[(row["id"], point.id, patch.ordinal)]
                        if insert_ids is not None
                        else str(uuid4())
                    ),
                    "family_id": row["family_id"],
                    "child_id": row["child_id"],
                    "material_id": row["id"],
                    "knowledge_id": row["knowledge_id"],
                    "exam_point_id": point.id,
                    "ordinal": patch.ordinal,
                }
                questions.append(question)
                after["questions"].append(question)
            question.update(
                prompt=patch.prompt,
                answer=patch.answer,
                explanation=patch.explanation,
                exam_point_key=point_key(point),
                exam_point_label=point.label,
            )
        slots = [(q["exam_point_id"], q["ordinal"]) for q in questions]
        if len(slots) != len(set(slots)) or len(questions) > 24:
            _reject("question_slots")
        for question in questions:
            point = points.get(question["exam_point_id"])
            if point is None or question["ordinal"] not in (1, 2):
                _reject("question_point")
            GeneratedQuestion.model_validate(
                {key: question[key] for key in ("prompt", "answer", "explanation")}
            )
            if question["exam_point_label"] != point.label:
                _reject("question_label_requires_patch")
            if question["knowledge_id"] != row["knowledge_id"]:
                _reject("question_scope")
        covered = {
            point.id
            for point in points.values()
            if point.example.strip() and any(q["exam_point_id"] == point.id for q in questions)
        }
        if any(not gap.strip() or len(gap) > 300 for gap in target.gap_codes):
            _reject("gap_codes")
        ready = len(covered) == len(points) and not target.gap_codes
        row.update(
            exam_points_json=encode(target.exam_points),
            checked_points_json=json.dumps(sorted(covered)),
            points_prepared=True,
            revision=row["revision"] + 1,
            edit_version=row["edit_version"] + 1,
            status="ready" if ready else "needs_confirmation",
            error_code=None if ready else "catalog_detail_gaps",
        )
    after["questions"].sort(key=lambda row: row["id"])
    return after


def prepare(
    db: Session,
    family_id: str,
    child_id: str,
    source_digest: str,
    targets: list[dict],
    *,
    expected_knowledge_ids: list[str],
) -> dict:
    """Read-only preparation; no flush, insert, update or commit."""
    if db.new or db.dirty or db.deleted:
        _reject("dirty_session")
    if len(source_digest) != 64 or not 1 <= len(targets) <= MAX_TARGETS:
        _reject("input")
    parsed = [Target.model_validate(target) for target in targets]
    context = {
        "revision": REVISION,
        "family": family_id,
        "child": child_id,
        "source_digest": source_digest,
        "expected_knowledge_ids": sorted(expected_knowledge_ids),
    }
    scope = _scope(db, context, False)
    materials, questions = _current(db, context, False)
    before = _state(materials, questions)
    after = _build_after(before, parsed)
    manifest = {
        **context,
        "scope": scope,
        "before": before,
        "after": after,
        "targets": [target.model_dump(mode="json") for target in parsed],
    }
    return {**manifest, "digest": _digest(manifest)}


def _validate(manifest: dict) -> None:
    if manifest.get("revision") != REVISION or manifest.get("digest") != _digest(
        {key: value for key, value in manifest.items() if key != "digest"}
    ):
        _reject("manifest_digest")
    # The digest detects accidental edits; re-derive desired mutations as well so
    # even a re-sealed file cannot bypass the closed content-only write contract.
    old_ids = {row["id"] for row in manifest["before"]["questions"]}
    inserts = {
        (row["material_id"], row["exam_point_id"], row["ordinal"]): row["id"]
        for row in manifest["after"]["questions"]
        if row["id"] not in old_ids
    }
    try:
        derived = _build_after(
            manifest["before"], [Target.model_validate(row) for row in manifest["targets"]], inserts
        )
    except (KeyError, ValueError, TypeError):
        _reject("manifest_content")
    if derived != manifest["after"]:
        _reject("manifest_content")


def _checked(db: Session, manifest: dict, expected: dict, lock: bool):
    if _scope(db, manifest, lock) != manifest["scope"]:
        _reject("scope_drift")
    materials, questions = _current(db, manifest, lock)
    if _state(materials, questions) != expected:
        _reject("preimage_drift")
    return materials, questions


def _guard(db: Session, manifest: dict, before: dict, after: dict, guard: SelectionGuard | None):
    old = {q["id"]: q for q in before["questions"]}
    new = {q["id"]: q for q in after["questions"]}
    changed = {qid for qid, question in old.items() if new.get(qid) != question}
    if changed:
        if guard is None:
            _reject("selection_guard_required")
        guard(db, manifest["family"], manifest["child"], changed)


def _write(db: Session, materials, questions, desired: dict) -> None:
    for row in materials:
        values = next(value for value in desired["materials"] if value["id"] == row.id)
        for field in (
            "exam_points_json",
            "checked_points_json",
            "points_prepared",
            "revision",
            "edit_version",
            "status",
            "error_code",
        ):
            setattr(row, field, values[field])
    by_id = {row.id: row for row in questions}
    desired_by_id = {value["id"]: value for value in desired["questions"]}
    for qid, row in by_id.items():
        if qid not in desired_by_id:
            db.delete(row)
    for qid, values in desired_by_id.items():
        row = by_id.get(qid)
        if row is None:
            db.add(ReviewQuestion(**values))
        else:
            for field in ("exam_point_key", "exam_point_label", "prompt", "answer", "explanation"):
                setattr(row, field, values[field])
    db.flush()


def _batch(db: Session, manifest: dict, lock: bool):
    row = _receipt(db, manifest, manifest["digest"], lock)
    if row is not None and json.loads(row.rollback_json) != {
        "kind": KIND,
        "digest": manifest["digest"],
    }:
        _reject("receipt_kind")
    return row


def apply(db: Session, manifest: dict, *, selection_guard: SelectionGuard | None = None) -> dict:
    """Apply inside caller transaction; duplicate calls verify the full after-state."""
    _validate(manifest)
    begin_sqlite_write(db)
    if _scope(db, manifest, True) != manifest["scope"]:
        _reject("scope_drift")
    receipt = _batch(db, manifest, True)
    if receipt is not None:
        if receipt.state != "applied":
            _reject("receipt_state")
        _checked(db, manifest, manifest["after"], True)
        return {"state": "already_applied", "digest": manifest["digest"]}
    materials, questions = _checked(db, manifest, manifest["before"], True)
    _guard(db, manifest, manifest["before"], manifest["after"], selection_guard)
    _write(db, materials, questions, manifest["after"])
    db.add(
        HistoricalReviewBatch(
            id=manifest["digest"],
            family_id=manifest["family"],
            child_id=manifest["child"],
            state="applied",
            rollback_json=json.dumps({"kind": KIND, "digest": manifest["digest"]}),
        )
    )
    db.flush()
    _checked(db, manifest, manifest["after"], True)
    return {"state": "applied", "digest": manifest["digest"]}


def verify(db: Session, manifest: dict) -> dict:
    _validate(manifest)
    # Current reads also when the caller established an older MySQL RR snapshot.
    _scope(db, manifest, True)
    receipt = _batch(db, manifest, True)
    if receipt is None or receipt.state != "applied":
        _reject("receipt_state")
    _checked(db, manifest, manifest["after"], True)
    return {"state": "verified", "digest": manifest["digest"]}


def rollback(db: Session, manifest: dict, *, selection_guard: SelectionGuard | None = None) -> dict:
    """Restore only an unchanged after-state, keeping edit versions monotonic."""
    _validate(manifest)
    begin_sqlite_write(db)
    if _scope(db, manifest, True) != manifest["scope"]:
        _reject("scope_drift")
    receipt = _batch(db, manifest, True)
    restored = copy.deepcopy(manifest["before"])
    for row in restored["materials"]:
        row["revision"] += 2
        row["edit_version"] += 2
    if receipt is None or receipt.state not in {"applied", "rolled_back"}:
        _reject("receipt_state")
    if receipt.state == "rolled_back":
        _checked(db, manifest, restored, True)
        return {"state": "already_rolled_back", "digest": manifest["digest"]}
    materials, questions = _checked(db, manifest, manifest["after"], True)
    _guard(db, manifest, manifest["after"], restored, selection_guard)
    _write(db, materials, questions, restored)
    receipt.state = "rolled_back"
    db.flush()
    _checked(db, manifest, restored, True)
    return {"state": "rolled_back", "digest": manifest["digest"]}
