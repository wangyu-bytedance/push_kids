"""Authorize a scoped source, then participate in learning's formal command."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.knowledge.catalog_contracts import ResolvedTarget
from push_kids.learning.mistake_commands import confirm_learning
from push_kids.mistakes.domain import digest
from push_kids.mistakes.models import MistakeAttempt, MistakeLearningLink
from push_kids.mistakes.ownership import bump, remember, replay, request_key, write_question
from push_kids.mistakes.queries import links
from push_kids.mistakes.schemas import Learn
from push_kids.platform.context import RequestContext
from push_kids.platform.errors import ConflictError, NotFoundError
from push_kids.platform.time import local_date


class NeedsClassification(ConflictError):
    code = "needs_classification"


def learn(db: Session, c: RequestContext, qid: str, key: str, body: Learn) -> dict:
    if not body.confirmed:
        raise ValueError("请确认已实际学习")
    q = write_question(db, c, qid)
    child = str(q.child_id)
    token = request_key(c, "learn", key)
    fingerprint = digest([qid, body.model_dump(mode="json")])
    receipt = replay(db, c.family_id, child, token, fingerprint)
    attempt = db.scalar(
        select(MistakeAttempt.id).where(
            MistakeAttempt.family_id == c.family_id,
            MistakeAttempt.child_id == child,
            MistakeAttempt.question_id == qid,
            MistakeAttempt.id == body.attempt_id,
        )
    )
    if not attempt:
        raise NotFoundError("作答记录不存在")
    if receipt:
        return {"learning_record_id": receipt.input_id}
    if q.revision != body.expected_revision:
        raise ConflictError("题目已更改，请重新核对")
    candidates = {str(link.concept_id): link for link in links(db, q)}
    chosen = set(body.concept_ids)
    if not candidates or not chosen.issubset(candidates):
        raise NeedsClassification("请先核对知识点归属")
    event = digest([local_date(body.occurred_at).isoformat(), sorted(chosen)])
    original = db.scalar(
        select(MistakeLearningLink.learning_commit_id)
        .where(
            MistakeLearningLink.family_id == c.family_id,
            MistakeLearningLink.child_id == child,
            MistakeLearningLink.attempt_id == attempt,
            MistakeLearningLink.event_key == event,
        )
        .with_for_update()
    )
    if original:
        ident = str(original)
    else:
        targets = [
            ResolvedTarget.model_validate_json(str(candidates[k].target_json))
            for k in sorted(chosen)
        ]
        ident = confirm_learning(
            db, c.family_id, child, str(q.subject_id), body.occurred_at, targets
        )
        db.add(
            MistakeLearningLink(
                family_id=c.family_id,
                child_id=child,
                attempt_id=attempt,
                learning_commit_id=ident,
                event_key=event,
            )
        )
        bump(db, c.family_id, child)
    remember(db, c, child, token, fingerprint, "learn", ident, {"id": ident}, qid=qid)
    db.commit()
    return {"learning_record_id": ident}
