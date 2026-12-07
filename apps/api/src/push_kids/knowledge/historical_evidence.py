"""Bounded, family-scoped evidence from confirmed occurrences for historical review."""

import json
from datetime import datetime

from PIL import Image
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, aliased

from push_kids.knowledge.normalization import normalize_knowledge_name
from push_kids.media.store import MediaStore
from push_kids.persistence.models import (
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    LearningSubmission,
    Subject,
    SubmissionMedia,
)

EVIDENCE_LIMIT = 12


def _point_evidence(payload: str | None, topic: str, subject: str) -> list[str]:
    if not payload or len(payload.encode()) > 96 * 1024:
        return []
    try:
        proposal = json.loads(payload)
    except (TypeError, ValueError):
        return []
    points = proposal.get("knowledge_points") if isinstance(proposal, dict) else None
    if not isinstance(points, list) or len(points) > 20:
        return []
    expected = (normalize_knowledge_name(topic), normalize_knowledge_name(subject))
    matches = []
    for point in points:
        if not isinstance(point, dict):
            continue
        name, point_subject = (
            point.get("name"),
            point.get("subject_name") or proposal.get("subject_name"),
        )
        if (
            isinstance(name, str)
            and isinstance(point_subject, str)
            and (normalize_knowledge_name(name), normalize_knowledge_name(point_subject))
            == expected
        ):
            matches.append(point)
    if len(matches) != 1 or not isinstance(matches[0].get("direct_evidence"), list):
        return []
    return list(
        dict.fromkeys(
            item["detail"].strip()[:200]
            for item in matches[0]["direct_evidence"][:EVIDENCE_LIMIT]
            if isinstance(item, dict)
            and item.get("source") in ("image", "parent_text")
            and isinstance(item.get("detail"), str)
            and item["detail"].strip()
        )
    )


def evidence_text(record: dict) -> tuple[str, ...]:
    return tuple(
        dict.fromkeys(
            text
            for text in (record["confirmed_text"], record["parent_text"], *record["point_evidence"])
            if text
        )
    )


def probe_originals(
    db: Session, store: MediaStore, family: str, child: str, reports: list[dict]
) -> None:
    """Check originals referenced by this evidence page without disclosing storage paths."""
    pending = {row["submission_id"] for row in reports if row["media_status"] == "reference_only"}
    if not pending:
        return
    rows = db.execute(
        select(LearningSubmission.id, SubmissionMedia.path)
        .join(LearningSubmission, LearningSubmission.id == SubmissionMedia.submission_id)
        .where(
            LearningSubmission.id.in_(pending),
            LearningSubmission.family_id == family,
            LearningSubmission.child_id == child,
            LearningSubmission.state == "confirmed",
        )
        .order_by(SubmissionMedia.submission_id, SubmissionMedia.sort_order, SubmissionMedia.id)
        .limit(EVIDENCE_LIMIT * 9 + 1)
    ).all()
    if len(rows) > EVIDENCE_LIMIT * 9:
        return
    counts: dict[str, list[int]] = {identity: [0, 0] for identity in pending}
    for submission_id, storage_ref in rows:
        counts[submission_id][0] += 1
        try:
            with store.materialize(storage_ref) as path, Image.open(path) as image:
                image.verify()
        except Exception:
            # PII and storage references must stay out of the report and logs.
            continue
        counts[submission_id][1] += 1
    for row in reports:
        if row["submission_id"] in counts:
            total, readable = counts[row["submission_id"]]
            row["media_status"] = (
                "readable"
                if total and total == readable
                else "partially_readable"
                if readable
                else "unavailable"
            )


def confirmed_history_evidence(
    db: Session,
    family: str,
    child: str,
    ids: list[str],
    *,
    record_ids: list[str] | None = None,
    after: tuple[datetime, str] | None = None,
) -> list[dict]:
    sibling = aliased(KnowledgeOccurrence)
    single_occurrence = (
        select(func.count(sibling.id))
        .where(sibling.family_id == family, sibling.learning_record_id == LearningRecord.id)
        .correlate(LearningRecord)
        .scalar_subquery()
        == 1
    )
    has_media_reference = (
        select(SubmissionMedia.id)
        .where(SubmissionMedia.submission_id == LearningSubmission.id)
        .exists()
    )
    single_record = (
        select(func.count(LearningRecord.id))
        .where(
            LearningRecord.family_id == family,
            LearningRecord.child_id == child,
            LearningRecord.submission_id == LearningSubmission.id,
        )
        .correlate(LearningSubmission)
        .scalar_subquery()
        == 1
    )
    statement = (
        select(
            KnowledgeOccurrence.knowledge_item_id,
            LearningRecord.id,
            LearningRecord.submission_id,
            LearningRecord.source,
            LearningRecord.summary,
            LearningRecord.occurred_at,
            single_occurrence,
            has_media_reference,
            single_record,
            func.substr(LearningSubmission.input_text, 1, 500),
            LearningSubmission.source,
            KnowledgeItem.name,
            Subject.name,
        )
        .join(LearningRecord, LearningRecord.id == KnowledgeOccurrence.learning_record_id)
        .join(LearningSubmission, LearningSubmission.id == LearningRecord.submission_id)
        .join(KnowledgeItem, KnowledgeItem.id == KnowledgeOccurrence.knowledge_item_id)
        .join(
            Subject,
            (Subject.id == KnowledgeItem.subject_id)
            & (Subject.family_id == family)
            & (Subject.child_id == child),
        )
        .where(
            KnowledgeOccurrence.family_id == family,
            KnowledgeOccurrence.knowledge_item_id.in_(ids),
            LearningRecord.family_id == family,
            LearningRecord.child_id == child,
            LearningRecord.subject_id == KnowledgeItem.subject_id,
            LearningSubmission.family_id == family,
            LearningSubmission.child_id == child,
            LearningSubmission.state == "confirmed",
            KnowledgeItem.family_id == family,
            KnowledgeItem.child_id == child,
        )
        .distinct()
        .order_by(
            LearningRecord.occurred_at.desc(),
            LearningRecord.id,
            KnowledgeOccurrence.knowledge_item_id,
        )
        .limit(EVIDENCE_LIMIT + 1)
    )
    if record_ids is not None:
        statement = statement.where(LearningRecord.id.in_(record_ids))
    if after is not None:
        happened, record_id = after
        statement = statement.where(
            or_(
                LearningRecord.occurred_at < happened,
                (LearningRecord.occurred_at == happened) & (LearningRecord.id > record_id),
            )
        )
    rows = db.execute(statement).all()
    if not rows:
        return []
    proposals = dict(
        db.execute(
            select(LearningSubmission.id, LearningSubmission.proposal_json).where(
                LearningSubmission.family_id == family,
                LearningSubmission.child_id == child,
                LearningSubmission.state == "confirmed",
                LearningSubmission.id.in_({row[2] for row in rows}),
            )
        )
        .tuples()
        .all()
    )
    return [
        {
            "knowledge_id": kid,
            "record_id": rid,
            "submission_id": sid,
            "source": source,
            "occurred_at": occurred_at.isoformat(),
            # A multi-knowledge summary does not establish which individual facts were confirmed.
            "confirmed_text": summary.strip() if unique else "",
            "parent_text": (
                (parent_text or "").strip()
                if unique and isolated_record and submission_source == "manual"
                else ""
            ),
            "point_evidence": _point_evidence(proposals.get(sid), topic, subject),
            # A retained reference alone cannot establish readability of its image.
            "media_status": (
                "reference_only"
                if has_media
                else "unavailable"
                if submission_source != "manual" and source not in ("manual", "人工录入")
                else "none"
            ),
        }
        for (
            kid,
            rid,
            sid,
            source,
            summary,
            occurred_at,
            unique,
            has_media,
            isolated_record,
            parent_text,
            submission_source,
            topic,
            subject,
        ) in rows
    ]
