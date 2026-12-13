"""Evidence-bound publication and storage of a verified mistake shard."""

import json
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.agent_processing.mistake_evidence import Comparisons, Reading, Solutions
from push_kids.agent_processing.mistake_extraction import (
    AssistedSheet,
    prepare_question_checks,
)
from push_kids.agent_processing.mistake_verification import verify
from push_kids.learning import mistake_commands as inputs
from push_kids.material_analysis import service as material
from push_kids.material_analysis.contracts import (
    ImageRef,
    InputBinding,
    QuestionKey,
    SourceRef,
    StageBinding,
)
from push_kids.material_analysis.evidence import QuestionEvidence
from push_kids.material_analysis.queries import StaleRevision
from push_kids.mistakes import assisted
from push_kids.mistakes.domain import digest
from push_kids.mistakes.education_contracts import (
    FirstError,
    NumberSelection,
    Observation,
    Recognize,
    RegionSelection,
    Verdict,
)
from push_kids.mistakes.education_models import EducationAttemptDetail as Detail
from push_kids.mistakes.education_models import EducationAttemptSource
from push_kids.mistakes.education_models import EducationMistakeEntry as Entry
from push_kids.mistakes.models import MistakeInput, MistakeSource
from push_kids.mistakes.ownership import bump
from push_kids.mistakes.service import (
    Unavailable,
    require_schema,
    store_attempt,
    subject,
)
from push_kids.persistence.models import LearningSubmission, Subject, new_id
from push_kids.platform.errors import (
    AppError,
    NotFoundError,
)
from push_kids.platform.time import utcnow


class InvalidRange(AppError):
    status_code = 422
    code = "invalid_range"


def _duplicate_image(
    db: Session, entry: Entry, event: str, fingerprint: str, media_ids: set[str]
) -> str | None:
    """Under the input lock, distinguish a re-encoded page from another unit on the same page."""
    return db.scalar(
        select(Detail.attempt_id)
        .join(Entry, Entry.id == Detail.entry_id)
        .join(MistakeSource, MistakeSource.attempt_id == Detail.attempt_id)
        .where(
            Detail.family_id == entry.family_id,
            Detail.child_id == entry.child_id,
            Detail.subject_id == entry.subject_id,
            Detail.evidence_digest == fingerprint,
            Detail.event_id == event,
            Entry.family_id == entry.family_id,
            Entry.child_id == entry.child_id,
            Entry.input_id == entry.input_id,
            Entry.attempt_id == Detail.attempt_id,
            Entry.outcome == "saved",
            MistakeSource.family_id == entry.family_id,
            MistakeSource.child_id == entry.child_id,
            MistakeSource.submission_id == event,
            MistakeSource.media_id.not_in(media_ids),
        )
        .order_by(Entry.reading_order, Entry.id)
        .limit(1)
        .with_for_update()
    )


def _retain_pages(
    db: Session,
    entry: Entry,
    event: str,
    attempt_id: str,
    images: list[ImageRef],
    *,
    existing: bool,
) -> None:
    prior = (
        set(
            db.scalars(
                select(MistakeSource.media_id)
                .where(
                    MistakeSource.family_id == entry.family_id,
                    MistakeSource.child_id == entry.child_id,
                    MistakeSource.submission_id == event,
                    MistakeSource.attempt_id == attempt_id,
                )
                .limit(9)
            )
        )
        if existing
        else set()
    )
    for ordinal, media_id in sorted({(r.page_ordinal, r.media_id) for r in images}):
        if media_id in prior:
            continue
        db.add(
            MistakeSource(
                family_id=entry.family_id,
                child_id=entry.child_id,
                attempt_id=attempt_id,
                media_id=media_id,
                submission_id=event,
                fragment_key=digest([ordinal, None]),
                ordinal=ordinal,
                region_json="null",
            )
        )


def _save_observation(
    db: Session,
    row: MistakeInput,
    sub: LearningSubmission,
    entry: Entry,
    node: QuestionEvidence,
    values: dict,
    scope_digest: str,
    basis: str,
    shared: list[SourceRef],
) -> Observation:
    question, refs, fields = node
    if not entry.subject_id or not question.statement:
        raise InvalidRange("请先核实题目与科目")
    owner = subject(db, entry.family_id, entry.child_id, entry.subject_id)
    if (owner.family_id, owner.child_id, owner.id) != (
        entry.family_id,
        entry.child_id,
        entry.subject_id,
    ):
        raise NotFoundError("学习科目不存在")
    frozen = json.loads(str(row.result_json))
    pages = frozen["retained_ids"]
    if [r.source_id for r in shared] != question.shared_source_ids:
        raise StaleRevision("共享题面已变化")
    images = [r for r in refs + shared if isinstance(r, ImageRef)]
    if not images or any(
        r.page_ordinal > len(pages) or pages[r.page_ordinal - 1] != r.media_id for r in images
    ):
        raise StaleRevision("题图已变化")

    # Locator IDs establish ownership, but change across copies of the same decoded page.
    # Keep parent and child facts separate so that either physical region can distinguish units.
    def physical(ref: SourceRef) -> str:
        own = ref.question_id == question.question_id
        if isinstance(ref, ImageRef):
            position = frozen["pixels"][ref.page_ordinal - 1]
            return digest([own, position, ref.role, ref.region, ref.quote])
        return digest([own, ref.model_dump(exclude={"question_id", "source_id"})])

    evidence_digest = digest(
        [
            sorted(physical(r) for r in shared) if shared else None,
            question.statement,
            sorted(digest([f.role, f.author, f.value.model_dump()]) for f in fields),
            sorted(physical(r) for r in refs),
        ]
    )
    prior = (
        _duplicate_image(db, entry, str(row.id), evidence_digest, {r.media_id for r in images})
        if len(set(frozen["pixels"])) < len(pages)
        else None
    )
    if prior:
        _retain_pages(db, entry, str(row.id), prior, images, existing=True)
        duplicate = Observation.model_validate(
            {**values, "outcome": "excluded", "issue": "duplicate_event", "scope_deferred": False}
        )
        entry.outcome = duplicate.outcome
        entry.observation = duplicate.model_dump_json()
        db.add(entry)
        db.flush()
        return duplicate
    observed = {
        f.role: f.value.text
        for f in fields
        if f.author == "material" and f.value.status == "present"
    }
    mark = observed.get("teacher_annotation")
    assert sub.occurred_at is not None
    q, attempt = store_attempt(
        db,
        owner,
        when=sub.occurred_at,
        stem=question.statement,
        answer=observed.get("student_answer"),
        reference=observed.get("reference_answer"),
        mark=mark if mark and len(mark) <= 120 else None,
        basis=basis,
        image_pages=tuple(sorted({r.page_ordinal for r in images})),
        input_id=str(row.id),
        revision=question.revision,
        item_key=digest([question.question_id, scope_digest]),
    )
    entry.attempt_id = str(attempt.id)
    assert q.revision is not None and attempt.id is not None
    observed_result = Observation.model_validate(
        {
            **values,
            "mistake_id": str(q.id),
            "attempt_id": entry.attempt_id,
            "attempt_revision": 1,
            "review_state": "recorded",
            "question_revision": int(q.revision),
        }
    )
    entry.observation = observed_result.model_dump_json()
    db.add(entry)
    db.flush()
    db.add(
        Detail(
            family_id=entry.family_id,
            child_id=entry.child_id,
            attempt_id=str(attempt.id),
            entry_id=entry.id,
            event_id=str(row.id),
            evidence_digest=evidence_digest,
            subject_id=entry.subject_id,
            revision=1,
            snapshot=entry.observation,
        )
    )
    for i, source in enumerate([r.source_id for r in refs] + question.shared_source_ids, 1):
        db.add(
            EducationAttemptSource(
                family_id=entry.family_id,
                child_id=entry.child_id,
                attempt_id=attempt.id,
                source_id=source,
                ordinal=i,
            )
        )
    _retain_pages(db, entry, str(row.id), str(attempt.id), images, existing=False)
    db.flush()
    return observed_result


def _ambiguous(
    selection: Recognize,
    units: dict[str, tuple[str | None, list[ImageRef]]],
    requested: set[str],
) -> set[str]:
    """Resolve each designation against the sealed input, never against just one shard."""
    if selection.mode not in ("numbers", "regions"):
        return set()
    selected: set[str] = set()
    ambiguous: set[str] = set()
    targets: list[NumberSelection | RegionSelection] = [*selection.numbers, *selection.regions]
    for target in targets:
        matches = {
            qid
            for qid, (locator, refs) in units.items()
            if any(
                ref.media_id == target.media_id
                and (
                    target.number == locator
                    if isinstance(target, NumberSelection)
                    else target.transform_version == ref.transform_version
                    and target.region == ref.region
                )
                for ref in refs
            )
        }
        selected.update(matches)
        if len(matches) > 1:
            ambiguous.update(matches)
    if not requested <= selected:
        raise StaleRevision("题目不在指定范围")
    return ambiguous


def publish_checks(
    db: Session,
    batch: InputBinding,
    stage: StageBinding,
    reads: list[tuple[QuestionKey, Reading]],
    *,
    job_id: str,
    attempt: int,
    lease: datetime,
    assisted_enabled: bool = False,
    solutions: Solutions | None = None,
    comparisons: Comparisons | None = None,
    processes: dict[str, tuple[Verdict, FirstError | None]] | None = None,
    inherited: dict[str, str] | None = None,
) -> int:
    """Worker participant. Caller commits the shard with job progress, or rolls back both."""
    require_schema(db)
    scope = batch.actor
    sid = batch.batch_id
    if batch.kind != "mistake" or (batch.authorization == "assisted" and not assisted_enabled):
        raise Unavailable("核对授权不可用")
    sub, job = material.lock_batch(db, scope, sid)
    current = material.active_input(db, scope, sid)
    row = db.scalar(
        select(MistakeInput)
        .where(
            MistakeInput.family_id == scope.family_id,
            MistakeInput.child_id == scope.child_id,
            MistakeInput.id == sid,
            MistakeInput.contract_version == "edu.2",
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if (
        not row
        or not job
        or (row.family_id, row.child_id, row.id, row.actor_id, row.phase, row.revision)
        != (scope.family_id, scope.child_id, sid, scope.actor_id, "processing", batch.revision)
        or (job.id, job.family_id, job.submission_id, job.state, job.attempts, job.lease_until)
        != (job_id, scope.family_id, sid, "running", attempt, lease)
        or lease <= utcnow()
        or (sub.intake_kind, sub.state, sub.intake_actor, sub.occurred_at, sub.created_at)
        != ("mistake", "analyzing", scope.actor_id, batch.occurred_at, batch.created_at)
        or current.phase != "processing"
        or type(attempt) is not int
        or not 1 <= attempt <= 3
        or (
            current.revision,
            current.actor_id,
            current.authorization,
            current.digest,
            current.proposal_revision,
        )
        != (
            batch.revision,
            scope.actor_id,
            batch.authorization,
            batch.digest,
            batch.proposal_revision,
        )
    ):
        raise StaleRevision("核对任务已失效")
    selection = Recognize.model_validate_json(str(row.selection_json))
    if (selection.mode == "assisted") != (batch.authorization == "assisted") or (
        selection.mode == "marked"
    ) != (batch.authorization == "teacher_marked"):
        raise StaleRevision("核对范围已变化")
    frozen = json.loads(str(row.result_json))
    media = inputs.input_media(db, sub)
    if [m.id for m in media] != frozen["retained_ids"] or inputs.media_keys(
        db, sub, media
    ) != frozen["checks"]:
        raise StaleRevision("题图已变化")
    ids = [k.question_id for k in stage.keys]
    if set(ids).intersection(frozen.get("closed", [])) or (
        frozen.get("retry") and not set(ids) <= set(frozen["retry"])
    ):
        raise StaleRevision("只允许重试未决题目")
    input_id, version, loaded, shared = material.get_context(
        db, scope, sid, batch.revision, ids, lock=True
    )
    owner, decision, units = material.independent_units(db, scope, sid, batch.revision, lock=True)
    if input_id != frozen.get("input_id") or (owner, decision) != (input_id, version):
        raise StaleRevision("题目版本已变化")
    loaded = {qid: pair for qid, pair in loaded.items() if qid in units}
    ambiguous = _ambiguous(selection, units, set(loaded))
    nodes = {k: node for k, (_, node) in loaded.items()}
    configured = set(
        db.scalars(
            select(Subject.id)
            .where(
                Subject.family_id == scope.family_id,
                Subject.child_id == scope.child_id,
                Subject.active.is_(True),
                Subject.kind == "learning",
                Subject.id.in_({q.subject_id for q, _, _ in nodes.values() if q.subject_id}),
            )
            .order_by(Subject.id)
            .limit(20)
            .with_for_update()
        )
    )
    for logical, (question, refs, fields) in nodes.items():
        if question.subject_id and question.subject_id not in configured:
            nodes[logical] = (
                question.model_copy(
                    update={"subject_id": None, "subject_resolution": "unconfigured"}
                ),
                refs,
                fields,
            )
    checked, eligible = prepare_question_checks(
        batch,
        stage,
        nodes,
        reads,
        page_count=len(media),
        assisted_enabled=assisted_enabled,
        shared=shared,
    )
    if eligible:
        if solutions is not None and comparisons is not None:
            verify(
                AssistedSheet(items=list(checked.values()), more=False),
                eligible,
                solutions,
                comparisons,
            )
        else:
            pending = {r.number for r in eligible}
            for candidate in checked.values():
                if candidate.number in pending:
                    candidate.reason = "unavailable"
    existing = {
        e.question_row_id: e
        for e in db.scalars(
            select(Entry)
            .where(
                Entry.family_id == scope.family_id,
                Entry.child_id == scope.child_id,
                Entry.input_id == input_id,
                Entry.question_row_id.in_([r for r, _ in loaded.values()]),
            )
            .order_by(Entry.id)
            .limit(20)
            .with_for_update()
        )
    }
    changed = False
    verified: dict[str, FirstError] = {}
    for qid, (physical, _) in loaded.items():
        node = nodes[qid]
        q, _, fields = node
        entry = existing.get(physical)
        if entry and entry.outcome in ("saved", "excluded"):
            continue
        item = checked.get(qid)
        process, first = (processes or {}).get(qid, ("not_checked", None))
        outcome, issue = assisted.disposition(
            batch,
            node,
            item,
            assisted_enabled=assisted_enabled,
            process=process,
            first_error=first,
            ambiguous=qid in ambiguous,
        )
        prior = (inherited or {}).get(qid)
        prior_answer = checked[prior].answer if prior and prior in verified else None
        if prior is not None and (
            prior not in verified
            or not prior_answer
            or first is not None
            or process != "incorrect"
            or not assisted.inherited_error(q, nodes[prior][0], verified[prior])
            or not any(f.role == "working" and prior_answer in (f.value.text or "") for f in fields)
        ):
            outcome, issue, prior = "needs_review", "invalid_evidence", None
        if entry is None:
            entry = Entry(
                id=new_id(),
                family_id=scope.family_id,
                child_id=scope.child_id,
                input_id=input_id,
                question_row_id=physical,
                reading_order=q.reading_order,
            )
        mode = batch.authorization
        if mode == "assisted" and any(
            f.role == "teacher_annotation" and f.value.status != "not_present" for f in fields
        ):
            mode = "teacher_marked"
        verdict: Verdict = "not_checked"
        if mode == "assisted" and item:
            if item.verdict == "wrong":
                verdict = "incorrect"
            elif item.verdict == "correct":
                verdict = "correct"
            elif issue == "unanswered":
                verdict = "not_present"
            else:
                verdict = "uncertain"
        if mode != "assisted" or issue not in ("incorrect", "verified_correct", "process_conflict"):
            process, first, prior = "not_checked", None, None
        if first is not None:
            verified[qid] = first
        values = dict(
            batch_id=sid,
            revision=batch.revision,
            legacy=False,
            item_id=entry.id,
            question_id=qid,
            subject_id=q.subject_id,
            subject_resolution=q.subject_resolution,
            display_locator=q.display_locator,
            outcome=outcome,
            issue=issue,
            source_mode=mode,
            answer_verdict=verdict,
            process_verdict=process,
            first_error=first,
            error_kind="unknown",
            inherited_from=prior,
            field_roles=q.field_roles,
            content_ids=[],
            scope_deferred=outcome == "saved",
            corrected_at=None,
            mistake_id=None,
            attempt_id=None,
            attempt_revision=None,
            review_state=None,
            decision_revision=version + 1,
            question_revision=batch.revision,
        )
        if outcome != "saved":
            obs = Observation.model_validate(values)
            if (
                entry.observation
                and obs.model_copy(
                    update={"decision_revision": entry.decision_revision}
                ).model_dump_json()
                == entry.observation
            ):
                continue
            entry.observation = obs.model_dump_json()
            db.add(entry)
        entry.subject_id = q.subject_id
        entry.outcome = outcome
        entry.decision_revision = version + 1
        if outcome == "saved":
            basis = {
                "teacher_marked": "marked",
                "assisted": "ai_checked",
                "parent_designated": "parent",
            }[mode]
            _save_observation(db, row, sub, entry, node, values, batch.digest, basis, shared[qid])
        changed = True
    if changed:
        bump(db, scope.family_id, scope.child_id)
        version = material.advance_decision(
            db, scope, sid, batch.revision, expected_decision_revision=version
        )
    if lease <= utcnow():
        raise StaleRevision("任务已过期")
    return version
