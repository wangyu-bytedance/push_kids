"""Apply one bounded, reversible catalog refresh prepared from a parent-approved manifest."""

import json
from datetime import datetime
from hashlib import sha256
from typing import Annotated
from uuid import NAMESPACE_URL, uuid5

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, func, select, tuple_
from sqlalchemy.orm import Session

from push_kids.agent_processing.history_search import add_search_terms
from push_kids.children.service import ChildrenService
from push_kids.knowledge.historical_models import HistoricalReviewBatch
from push_kids.knowledge.historical_rebuild import (
    _child,
    _journal,
    _knowledge_state,
    _rename,
    _review_state,
    manifest_digest,
)
from push_kids.knowledge.learning_context import invalidate_input
from push_kids.knowledge.maintenance import KnowledgeRepairConflict
from push_kids.knowledge.normalization import normalize_knowledge_name
from push_kids.knowledge.review_materials import enqueue_historical, revert_historical
from push_kids.knowledge.review_models import ReviewMaterial
from push_kids.persistence.models import (
    DailyReviewPlan,
    DailyReviewPlanItem,
    KnowledgeItem,
    KnowledgeOccurrence,
    KnowledgeSearchTerm,
    LearningRecord,
    LearningSubmission,
    ReviewFeedback,
    ReviewHistoryLink,
    ReviewItem,
    ReviewScheduleOverride,
    Subject,
    SubmissionMedia,
)
from push_kids.planning.catalog_history import (
    create_catalog_review,
    link_related_review,
    restore_catalog_slots,
)
from push_kids.planning.queue_projection import projection_drift, rebuild_projection
from push_kids.planning.scheduling import refresh_future_due_stats, withdraw_pending
from push_kids.planning.supersession import PendingPlanSlot, pending_supersession_slots
from push_kids.platform.time import local_date, utcnow
from push_kids.review_worksheets.models import ReviewWorksheet

CATALOG_LIMIT = 500
INTAKE_LIMIT = 150
POLICY = "parent_catalog_refresh_v1"
Identifier = Annotated[str, Field(min_length=1, max_length=36)]
Rule = Annotated[str, Field(min_length=1, max_length=300)]
RelatedScope = Annotated[str, Field(min_length=1, max_length=240)]


class OriginalImage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_id: Identifier
    index: int = Field(strict=True, ge=1, le=9)


class CatalogTarget(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    code: str = Field(pattern=r"^[AB][0-9]{2}$")
    name: str = Field(min_length=1, max_length=120)
    subject_id: Identifier
    rules: list[Rule] = Field(max_length=8)
    keep: Identifier | None = None
    related: dict[Identifier, RelatedScope] = Field(default_factory=dict, max_length=32)
    record_sources: dict[Identifier, Identifier] = Field(default_factory=dict, max_length=12)
    image: OriginalImage | None = None


def _bounded(db: Session, query, limit: int = CATALOG_LIMIT) -> list:
    rows = list(db.scalars(query.limit(limit + 1)))
    if len(rows) > limit:
        raise KnowledgeRepairConflict("catalog_scope_limit")
    return rows


def _inventory(db: Session, family: str, child: str) -> tuple[dict, dict, list]:
    k, r, p, item = KnowledgeItem, ReviewItem, DailyReviewPlan, DailyReviewPlanItem
    topics = _bounded(
        db, select(k).where(k.family_id == family, k.child_id == child).order_by(k.id)
    )
    reviews = _bounded(
        db, select(r).where(r.family_id == family, r.child_id == child).order_by(r.id)
    )
    pending = _bounded(
        db,
        select(item)
        .join(p, p.id == item.plan_id)
        .where(
            p.family_id == family,
            p.child_id == child,
            item.family_id == family,
            item.child_id == child,
            p.plan_date >= local_date(),
            item.state == "pending",
        )
        .order_by(item.id),
    )
    return {str(k.id): k for k in topics}, {str(r.knowledge_item_id): r for r in reviews}, pending


def _baseline(db: Session, family: str, child: str, inventory: tuple) -> str:
    topics, reviews, pending = inventory
    events = (
        db.execute(
            select(ReviewFeedback.review_item_id, func.count(ReviewFeedback.id))
            .join(ReviewItem, ReviewItem.id == ReviewFeedback.review_item_id)
            .where(
                ReviewFeedback.family_id == family,
                ReviewItem.family_id == family,
                ReviewItem.child_id == child,
            )
            .group_by(ReviewFeedback.review_item_id)
            .order_by(ReviewFeedback.review_item_id)
            .limit(CATALOG_LIMIT + 1)
        )
        .tuples()
        .all()
    )
    return manifest_digest(
        {
            "day": local_date().isoformat(),
            "knowledge": [
                [
                    *(_knowledge_state(k).values()),
                    sha256((k.evidence_json or "").encode()).hexdigest(),
                ]
                for k in topics.values()
            ],
            "reviews": [_review_state(r) for r in reviews.values()],
            "feedback_counts": [tuple(row) for row in events],
            "pending": [(i.id, i.plan_id, i.review_item_id, i.estimated_minutes) for i in pending],
        }
    )


def catalog_baseline(db: Session, family: str, child: str) -> str:
    _child(db, family, child)
    return _baseline(db, family, child, _inventory(db, family, child))


def _check_targets(
    db: Session,
    family: str,
    child: str,
    targets: list[CatalogTarget],
    retired: set[str],
    topics: dict,
    reviews: dict,
) -> None:
    subjects = set(
        db.scalars(
            select(Subject.id)
            .where(
                Subject.family_id == family,
                Subject.child_id == child,
                Subject.kind == "learning",
                Subject.active.is_(True),
                Subject.id.in_({t.subject_id for t in targets}),
            )
            .limit(INTAKE_LIMIT + 1)
        )
    )
    keep_ids = [target.keep for target in targets if target.keep]
    if len(set(keep_ids)) != len(keep_ids) or retired.intersection(keep_ids):
        raise KnowledgeRepairConflict("catalog_multiple_dispositions")
    active = {kid for kid, row in topics.items() if row.review_status == "normal"}
    if not retired.issubset(active & reviews.keys()):
        raise KnowledgeRepairConflict("catalog_retirement_scope")
    reserved = db.scalar(
        select(ReviewScheduleOverride.review_item_id)
        .where(
            ReviewScheduleOverride.family_id == family,
            ReviewScheduleOverride.child_id == child,
            ReviewScheduleOverride.review_item_id.in_([reviews[kid].id for kid in retired]),
        )
        .limit(1)
    )
    leases = db.scalar(
        select(ReviewMaterial.id)
        .where(
            ReviewMaterial.family_id == family,
            ReviewMaterial.child_id == child,
            ReviewMaterial.lease_until > utcnow(),
        )
        .limit(1)
    )
    worksheet_lease = db.scalar(
        select(ReviewWorksheet.id)
        .where(
            ReviewWorksheet.family_id == family,
            ReviewWorksheet.child_id == child,
            ReviewWorksheet.lease_until > utcnow(),
        )
        .limit(1)
    )
    if reserved or leases or worksheet_lease:
        raise KnowledgeRepairConflict("catalog_pending_parent_reservation_or_lease")
    occupied = {
        (str(row.subject_id), str(row.normalized_name), str(row.category)): kid
        for kid, row in topics.items()
    }
    identities: set[tuple[str, str, str]] = set()
    for target in targets:
        if target.subject_id not in subjects:
            raise KnowledgeRepairConflict("catalog_subject_scope")
        references = {*target.related, *target.record_sources.values()}
        if target.keep:
            references.add(target.keep)
            if target.keep not in active or target.keep in target.related:
                raise KnowledgeRepairConflict("catalog_invalid_retained_identity")
        if target.image and (target.keep or target.image.record_id not in target.record_sources):
            raise KnowledgeRepairConflict("catalog_image_source_missing")
        if any(
            kid not in reviews or kid not in topics or topics[kid].subject_id != target.subject_id
            for kid in references
        ):
            raise KnowledgeRepairConflict("catalog_source_scope")
        current = topics.get(target.keep)
        normalized = normalize_knowledge_name(target.name)
        identity = (target.subject_id, normalized, str(current.category) if current else "知识点")
        occupied_id = occupied.get(identity)
        if (
            not normalized
            or len(normalized) > 140
            or identity in identities
            or (occupied_id and occupied_id != target.keep and occupied_id not in retired)
        ):
            raise KnowledgeRepairConflict("catalog_identity_collision")
        identities.add(identity)


def _add_confirmed_occurrences(
    db: Session, target: KnowledgeItem, sources: dict[str, str]
) -> list[str]:
    if not sources:
        return []
    occurrence, record, submission = KnowledgeOccurrence, LearningRecord, LearningSubmission
    pairs = db.execute(
        select(occurrence.knowledge_item_id, record)
        .join(record, record.id == occurrence.learning_record_id)
        .join(submission, submission.id == record.submission_id)
        .where(
            occurrence.family_id == target.family_id,
            occurrence.knowledge_item_id.in_(sources.values()),
            record.id.in_(sources.keys()),
            record.family_id == target.family_id,
            record.child_id == target.child_id,
            record.subject_id == target.subject_id,
            submission.family_id == target.family_id,
            submission.child_id == target.child_id,
            submission.state == "confirmed",
        )
        .distinct()
        .limit(145)
    ).all()
    if any(
        not any(rec.id == pk and old == kid for old, rec in pairs) for pk, kid in sources.items()
    ):
        raise KnowledgeRepairConflict("catalog_unconfirmed_occurrence")
    existing = set(
        db.scalars(
            select(occurrence.learning_record_id)
            .where(
                occurrence.family_id == target.family_id,
                occurrence.knowledge_item_id == target.id,
                occurrence.learning_record_id.in_(sources.keys()),
            )
            .limit(13)
        )
    )
    added = {}
    for old, rec in pairs:
        if sources.get(rec.id) == old and rec.id not in existing and rec.id not in added:
            row = occurrence(
                family_id=target.family_id,
                knowledge_item_id=target.id,
                learning_record_id=rec.id,
                occurred_at=rec.occurred_at,
            )
            db.add(row)
            added[rec.id] = row
    db.flush()
    return [str(row.id) for row in added.values()]


def _refresh_plans(db: Session, family: str, child: str) -> None:
    rebuild_projection(db, family, child)
    refresh_future_due_stats(db, family, child, local_date())
    ChildrenService.invalidate_review_inventory(db, family, child)
    invalidate_input(db, family, child)


def _confirmed_image(
    db: Session, knowledge: KnowledgeItem, image: OriginalImage, old_review: ReviewItem
) -> str:
    record = db.get(LearningRecord, image.record_id)
    if record is None or record.submission_id != old_review.source_submission_id:
        raise KnowledgeRepairConflict("catalog_image_original_submission_mismatch")
    submission = db.get(LearningSubmission, record.submission_id)
    if submission is None or not submission.proposal_json:
        raise KnowledgeRepairConflict("catalog_image_evidence_missing")
    try:
        proposal = json.loads(submission.proposal_json)
    except ValueError:
        raise KnowledgeRepairConflict("catalog_image_evidence_missing") from None
    subject_name = db.scalar(
        select(Subject.name).where(
            Subject.id == knowledge.subject_id,
            Subject.family_id == knowledge.family_id,
            Subject.child_id == knowledge.child_id,
        )
    )
    points = proposal.get("knowledge_points") if isinstance(proposal, dict) else None
    matching = [
        point
        for point in (points if isinstance(points, list) else [])
        if isinstance(point, dict)
        and point.get("name") == knowledge.name
        and (point.get("subject_name") or proposal.get("subject_name")) == subject_name
    ]
    entries = matching[0].get("direct_evidence") if len(matching) == 1 else None
    images = [
        entry
        for entry in (entries if isinstance(entries, list) else [])
        if isinstance(entry, dict)
        and entry.get("source") == "image"
        and type(entry.get("image_index")) is int
        and entry["image_index"] == image.index
        and isinstance(entry.get("detail"), str)
        and entry["detail"].strip()
    ]
    media = db.scalar(
        select(SubmissionMedia.id)
        .where(SubmissionMedia.submission_id == submission.id)
        .order_by(SubmissionMedia.sort_order, SubmissionMedia.id)
        .offset(image.index - 1)
        .limit(1)
    )
    if not media or len(images) != 1:
        raise KnowledgeRepairConflict("catalog_image_evidence_missing")
    knowledge.evidence_json = json.dumps(
        [{"source": "image", "detail": images[0]["detail"], "image_index": image.index}],
        ensure_ascii=False,
    )
    return str(submission.id)


def apply_catalog(db: Session, manifest: dict, digest: str) -> dict:
    if not digest or manifest_digest(manifest) != digest:
        raise KnowledgeRepairConflict("catalog_manifest_digest_changed")
    family, child = manifest["family"], manifest["child"]
    if not _child(db, family, child, lock=True).active:
        raise KnowledgeRepairConflict("catalog_child_inactive")
    journal = _journal(db, family, child, digest)
    if journal is not None:
        return {"status": "already_" + str(journal.state)}
    if not 1 <= len(manifest["targets"]) <= INTAKE_LIMIT or len(manifest["retire"]) > CATALOG_LIMIT:
        raise KnowledgeRepairConflict("catalog_manifest_limit")
    targets = [CatalogTarget.model_validate(data) for data in manifest["targets"]]
    if len({t.code for t in targets}) != len(targets):
        raise KnowledgeRepairConflict("catalog_duplicate_target")
    retired = set(manifest["retire"])
    inventory = _inventory(db, family, child)
    topics, reviews, pending = inventory
    if _baseline(db, family, child, inventory) != manifest["baseline"]:
        raise KnowledgeRepairConflict("catalog_baseline_changed")
    _check_targets(db, family, child, targets, retired, topics, reviews)
    changed = retired | {t.keep for t in targets if t.keep}
    before = [_knowledge_state(topics[kid]) for kid in sorted(changed)]
    pending_ids = {i.review_item_id for i in pending}
    plan_slots = {
        str(reviews[kid].id): pending_supersession_slots(
            db,
            family,
            child,
            str(reviews[kid].id),
            limit=121,
        )
        for kid in retired
        if reviews[kid].id in pending_ids
    }
    if sum(map(len, plan_slots.values())) > 120:
        raise KnowledgeRepairConflict("catalog_plan_recovery_limit")
    needed = {
        (
            t.subject_id,
            normalize_knowledge_name(t.name),
            str(topics[t.keep].category) if t.keep else "知识点",
        )
        for t in targets
    }
    for kid in sorted(retired):
        row, review = topics[kid], reviews[kid]
        row.review_status = "superseded"
        row.superseded_at = utcnow()
        row.superseded_by_knowledge_id = None
        row.supersession_policy_revision = POLICY
        if (row.subject_id, row.normalized_name, row.category) in needed:
            _rename(db, row, str(row.name), f"~historical:{kid}", str(row.category))
        review.state_version += 1
        if review.id in pending_ids:
            withdraw_pending(db, family, child, str(review.id), local_date())
    db.flush()
    output: dict[str, str] = {}
    occurrence_ids: list[str] = []
    new_ids: list[str] = []
    linked: list[tuple[str, str]] = []
    for target in targets:
        if target.keep:
            knowledge = topics[target.keep]
            if knowledge.name != target.name:
                _rename(
                    db,
                    knowledge,
                    target.name,
                    normalize_knowledge_name(target.name),
                    str(knowledge.category),
                )
        else:
            knowledge = KnowledgeItem(
                id=str(uuid5(NAMESPACE_URL, digest + ":" + target.code)),
                family_id=family,
                child_id=child,
                subject_id=target.subject_id,
                name=target.name,
                normalized_name=normalize_knowledge_name(target.name),
            )
            db.add(knowledge)
            db.flush()
            add_search_terms(db, knowledge)
            new_ids.append(str(knowledge.id))
        output[target.code] = str(knowledge.id)
        for kid, scope in target.related.items():
            link_related_review(db, knowledge, topics[kid], reviews[kid], scope)
            linked.append((str(knowledge.id), str(reviews[kid].id)))
        occurrence_ids.extend(_add_confirmed_occurrences(db, knowledge, target.record_sources))
        if not target.keep and target.rules:
            submission_id = None
            if target.image:
                origin = reviews[target.record_sources[target.image.record_id]]
                submission_id = _confirmed_image(db, knowledge, target.image, origin)
            create_catalog_review(db, knowledge, local_date(), source_submission_id=submission_id)
        if not target.keep:
            enqueue_historical(db, knowledge, target.rules, digest)
    db.flush()
    _refresh_plans(db, family, child)
    # Re-read before hashing so MySQL's stored date precision is used on every row.
    db.expire_all()
    recovery = {
        "kind": POLICY,
        "before": before,
        "links": linked,
        "targets": output,
        "new": new_ids,
        "plan_slots": plan_slots,
        "occurrences": occurrence_ids,
        "post_baseline": _baseline(db, family, child, _inventory(db, family, child)),
    }
    db.add(
        HistoricalReviewBatch(
            id=digest,
            family_id=family,
            child_id=child,
            state="applied",
            rollback_json=json.dumps(recovery, ensure_ascii=False),
        )
    )
    db.flush()
    if projection_drift(db, family, child):
        raise KnowledgeRepairConflict("catalog_queue_projection_drift")
    return {
        "status": "applied",
        "targets": len(output),
        "created": len(new_ids),
        "retired": len(retired),
        "links": len(linked),
        "removed_slots": sum(map(len, plan_slots.values())),
    }


def rollback_catalog(db: Session, family: str, child: str, digest: str) -> str:
    _child(db, family, child, lock=True)
    journal = _journal(db, family, child, digest)
    if journal is None:
        raise KnowledgeRepairConflict("catalog_batch_missing")
    saved = json.loads(journal.rollback_json)
    if not isinstance(saved, dict) or saved.get("kind") != POLICY:
        raise KnowledgeRepairConflict("catalog_batch_kind")
    if journal.state == "rolled_back":
        return "already_rolled_back"
    inventory = _inventory(db, family, child)
    topics, reviews, _ = inventory
    if _baseline(db, family, child, inventory) != saved["post_baseline"]:
        raise KnowledgeRepairConflict("catalog_rollback_baseline_changed")
    new = set(saved["new"])
    review_ids = [reviews[kid].id for kid in new if kid in reviews]
    if db.scalar(
        select(DailyReviewPlanItem.id)
        .where(
            DailyReviewPlanItem.family_id == family,
            DailyReviewPlanItem.child_id == child,
            DailyReviewPlanItem.review_item_id.in_(review_ids),
        )
        .limit(1)
    ):
        raise KnowledgeRepairConflict("catalog_rollback_new_plan_exists")
    target_ids = list(saved["targets"].values())
    for kid in target_ids:
        revert_historical(db, family, kid, digest)
    db.execute(
        delete(ReviewHistoryLink).where(
            ReviewHistoryLink.family_id == family,
            ReviewHistoryLink.child_id == child,
            tuple_(ReviewHistoryLink.target_knowledge_id, ReviewHistoryLink.source_review_id).in_(
                [tuple(pair) for pair in saved["links"]]
            ),
        )
    )
    db.execute(
        delete(KnowledgeOccurrence).where(
            KnowledgeOccurrence.family_id == family,
            KnowledgeOccurrence.id.in_(saved["occurrences"]),
        )
    )
    db.execute(
        delete(KnowledgeSearchTerm).where(
            KnowledgeSearchTerm.family_id == family,
            KnowledgeSearchTerm.child_id == child,
            KnowledgeSearchTerm.knowledge_item_id.in_(new),
        )
    )
    for kid in new:
        if kid in reviews:
            db.delete(reviews[kid])
    db.flush()
    for kid in new:
        db.delete(topics[kid])
    db.flush()
    for state in saved["before"]:
        kid = state["id"]
        row = topics[kid]
        if (row.name, row.normalized_name, row.category) != (
            state["name"],
            state["normalized_name"],
            state["category"],
        ):
            _rename(db, row, state["name"], state["normalized_name"], state["category"])
        row.review_status = state["status"]
        row.superseded_at = (
            datetime.fromisoformat(state["superseded_at"]) if state["superseded_at"] else None
        )
        row.superseded_by_knowledge_id = state["superseded_by"]
        row.supersession_policy_revision = state["policy"]
    db.flush()
    slots: dict[str, list[PendingPlanSlot]] = saved["plan_slots"]
    if slots:
        versions = {
            str(review.id): int(review.state_version)
            for review in reviews.values()
            if review.id in slots
        }
        restore_catalog_slots(db, family, child, slots, versions)
    _refresh_plans(db, family, child)
    journal.state = "rolled_back"
    db.flush()
    return "rolled_back"
