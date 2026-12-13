"""EDU-04 confirmation regression cases using synthetic, scoped learning inputs."""

import pytest
from push_kids.agent_processing.contracts import (
    AnalysisProposal,
    EvidenceReference,
    KnowledgeProposal,
)
from push_kids.knowledge.identity_models import ExamPointDefinition, KnowledgeObservedEvidence
from push_kids.learning import service
from push_kids.learning.intake_models import LearningCommitReceipt
from push_kids.persistence.models import (
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    ReviewFeedback,
    ReviewItem,
)
from sqlalchemy import func, select

from tests.integration.test_canonical_knowledge_intake import URL, auto, post, setup
from tests.integration.test_math_decomposition_identity import confirm_math
from tests.integration.test_textbook_backfill import progress_db as progress_db
from tests.integration.test_textbook_backfill import setup_progress


@pytest.mark.parametrize("actions", [("认读", "书写"), ("书写", "认读")])
def test_distinct_proposals_keep_action_support_in_either_order(
    client, app, family_headers, child, monkeypatch, actions
):
    data = auto(setup(client, app, family_headers, child, "语文"))
    details = ["清" + action for action in actions]
    data["input_text"] = "语文，" + "，".join(details)
    original = service.make_plan

    def two_targets(db, sub, intent, proposal):
        pair = AnalysisProposal(
            summary="汉字练习",
            subject_name="语文",
            knowledge_points=[
                KnowledgeProposal(
                    name="清",
                    subject_name="语文",
                    category="汉字",
                    direct_evidence=[EvidenceReference(source="parent_text", detail=detail)],
                )
                for detail in details
            ],
        )
        return original(db, sub, intent, pair)

    monkeypatch.setattr(service, "make_plan", two_targets)
    sid = post(client, family_headers, data).json()["id"]
    assert app.state.worker.process_one()
    view = client.get(URL + "/" + sid, headers=family_headers).json()
    assert view["save_state"] == "saved"
    assert view["commit_receipts"][0]["items"][0]["points"] == ["认读", "书写"]
    with app.state.database.session_factory() as db:
        edges = db.execute(
            select(ExamPointDefinition.name, KnowledgeObservedEvidence.detail).join(
                KnowledgeObservedEvidence,
                KnowledgeObservedEvidence.point_id == ExamPointDefinition.id,
            )
        ).all()
        assert sorted(edges) == [("书写", "清书写"), ("认读", "清认读")]
        for model in (KnowledgeItem, KnowledgeOccurrence, ReviewItem, LearningCommitReceipt):
            assert db.scalar(select(func.count(model.id))) == 1


@pytest.mark.parametrize("numbers", ["6、7", "7、6"])
def test_two_part_examples_use_one_progress_without_restarting_it(
    client, app, family_headers, child, numbers
):
    _, first = confirm_math(client, family_headers, child, ["6的分与合"], days=3)
    first.raise_for_status()
    rid = first.json()["review_item_ids"][0]
    client.post(
        f"/api/v1/reviews/{rid}/feedback", headers=family_headers, json={"action": "complete"}
    ).raise_for_status()

    def state():
        with app.state.database.session_factory() as db:
            review = db.get(ReviewItem, rid)
            return (
                review.step,
                review.due_date,
                review.interval_days,
                review.review_count,
                review.heat_milli,
                review.lapse_count,
                review.state_version,
                review.source_submission_id,
            )

    before = state()
    text = f"数的分与合：{numbers}分成两部分并合回原数"
    _, saved = confirm_math(client, family_headers, child, [text])
    saved.raise_for_status()
    assert saved.json()["knowledge_item_ids"] == first.json()["knowledge_item_ids"]
    assert saved.json()["review_item_ids"] == [rid]
    assert state() == before
    with app.state.database.session_factory() as db:
        assert [
            db.scalar(select(func.count(model.id)))
            for model in (
                KnowledgeItem,
                KnowledgeOccurrence,
                LearningRecord,
                ReviewItem,
                ReviewFeedback,
            )
        ] == [1, 2, 2, 1, 1]


@pytest.mark.parametrize(
    "title",
    [
        "数的分与合：6、17分成两部分并合回原数",
        "数的分与合：6、7分成三部分并合回原数",
        "数的分与合：6、7分成两部分并合回原数与加减法",
        "数位组成：6、7分成两部分并合回原数",
    ],
)
def test_distinct_conditions_do_not_inherit_decomposition(client, family_headers, child, title):
    _, first = confirm_math(client, family_headers, child, ["6的分与合"])
    _, other = confirm_math(client, family_headers, child, [title])
    first.raise_for_status()
    other.raise_for_status()
    assert first.json()["knowledge_item_ids"] != other.json()["knowledge_item_ids"]


def test_cn2_observation_and_frozen_private_ownership(app, client):
    import hashlib
    import json

    from push_kids.knowledge.canonical_cleanup import purge_canonical_data
    from push_kids.knowledge.identity_models import DefinitionMap, KnowledgeConceptDefinition
    from push_kids.knowledge.observed_queries import decorate_cards
    from push_kids.persistence.models import Child

    from tests.integration.test_canonical_deletion import _definition
    from tests.integration.test_data_deletion import _child, _family

    actor = "education-private-catalogue"
    family = _family(client, actor)["family"]["id"]
    child = _child(client, actor, "甲")["id"]
    sibling = _child(client, actor, "乙")["id"]
    with app.state.database.session_factory.begin() as db:
        ids = {}
        identities = {}
        for name, owners in [("独用", [child]), ("共享", [child, sibling]), ("错签", [child])]:
            concept = _definition(db, family, name, owners)
            ids[name] = concept
            row = db.get(KnowledgeConceptDefinition, concept)
            semantic = hashlib.sha256(name.encode()).hexdigest()
            material = json.dumps(["edu-def-2", row.scope_key, semantic], separators=(",", ":"))
            signature = hashlib.sha256(material.encode()).hexdigest()
            row.definition_signature = signature
            db.add(
                DefinitionMap(
                    scope_key=row.scope_key,
                    subject_name=row.subject_name,
                    signature_version=2,
                    semantic_key=semantic if name != "错签" else "f" * 64,
                    concept_id=concept,
                    original_signature=signature,
                    reviewed=True,
                )
            )
            for item in db.scalars(select(KnowledgeItem).where(KnowledgeItem.name == name)):
                item.identity_key = "cn2:" + signature
                if item.child_id == child:
                    identities[item.id] = (item.identity_key, 0)
        db.get(Child, child).deleting = True
        db.flush()
        cards = [{"knowledge_id": key} for key in identities]
        decorate_cards(db, family, child, cards, identities)
        assert [card["canonical_identity"] for card in cards] == [
            key for key, _ in identities.values()
        ]
        purge_canonical_data(db, family, child)
        db.expire_all()
        assert db.get(KnowledgeConceptDefinition, ids["独用"]) is None
        assert db.get(KnowledgeConceptDefinition, ids["共享"]) is not None
        assert db.get(KnowledgeConceptDefinition, ids["错签"]) is not None
        assert set(db.scalars(select(DefinitionMap.concept_id))) == {ids["共享"], ids["错签"]}


def test_legacy_confirmation_invalidates_reconciled_coverage(app, client, family_headers, child):
    from push_kids.learning.education_models import CoverageClock
    from push_kids.persistence.models import Subject

    _, saved = confirm_math(client, family_headers, child, ["6的分与合"])
    saved.raise_for_status()
    with app.state.database.session_factory.begin() as db:
        subject = db.scalar(
            select(Subject).where(Subject.child_id == child["id"], Subject.name == "数学")
        )
        clock = db.scalar(select(CoverageClock).where(CoverageClock.subject_id == subject.id))
        if not clock:
            clock = CoverageClock(
                family_id=subject.family_id, child_id=child["id"], subject_id=subject.id
            )
            db.add(clock)
        clock.revision = 4
        clock.reconciled = True
    _, second = confirm_math(client, family_headers, child, ["7的分与合"])
    second.raise_for_status()
    with app.state.database.session_factory() as db:
        clock = db.scalar(select(CoverageClock))
        assert (clock.revision, clock.reconciled) == (5, False)


@pytest.mark.parametrize("opt_in", [False, True])
def test_backfill_parent_receipt_replay_and_chunk_rollback(progress_db, monkeypatch, opt_in):
    from datetime import timedelta

    from push_kids.curriculum_progress.contracts import BackfillConfirm, Select
    from push_kids.curriculum_progress.service import BackfillSelection
    from push_kids.knowledge.identity import education_signature
    from push_kids.knowledge.identity_models import DefinitionMap, KnowledgeConceptDefinition
    from push_kids.learning.backfill_commands import BackfillCommands
    from push_kids.learning.education_contracts import CoverageRequest
    from push_kids.learning.education_models import CoverageClock, LearningEvent, SaveLineRow
    from push_kids.learning.intake import digest
    from push_kids.persistence.models import LearningSubmission
    from push_kids.platform.errors import ConflictError, NotFoundError
    from push_kids.platform.time import local_date

    db = progress_db
    svc, pid, state = setup_progress(db, monkeypatch)
    page = svc.candidates(pid, 2)
    candidate = page.items[0]
    selection = svc.select(
        pid,
        "selection-04",
        Select(
            expected_revision=2,
            snapshot=page.snapshot,
            scope={"mode": "items", "candidate_ids": [candidate.candidate_id]},
        ),
    )
    db.commit()
    body = BackfillConfirm(
        expected_revision=selection.revision,
        selection_token=selection.selection_token,
        range_digest=selection.range_digest,
        confirmed_learned=True,
        review_opt_in=opt_in,
        occurred_at=state["now"] - timedelta(days=65),
        expected_progress_revision=2,
    )
    callback = BackfillSelection(svc, pid, "confirm-04", body)
    command = BackfillCommands(db, operations=svc.operations, selection=callback)
    chunk = callback.chunk(1)
    actor = svc.actor
    key = chunk.entries[0].semantic_key
    request = CoverageRequest(
        subject_id="math",
        directory_revision=chunk.book.directory_revision,
        semantic_keys=[key, "b" * 64],
        scope_key=digest(["f", "c", "math", chunk.book.directory_revision]),
    )
    assert command.coverage(actor, request).items[0].state == "legacy_unknown"
    concept = db.get(KnowledgeConceptDefinition, candidate.canonical_id)
    signature = education_signature("public", key)
    concept.definition_signature = signature
    db.add(
        DefinitionMap(
            scope_key="public",
            subject_name="数学",
            signature_version=2,
            semantic_key=key,
            concept_id=concept.id,
            original_signature=signature,
            reviewed=True,
        )
    )
    db.add(
        CoverageClock(family_id="f", child_id="c", subject_id="math", revision=7, reconciled=True)
    )
    db.commit()
    assert [x.state for x in command.coverage(actor, request).items] == [
        "missing",
        "legacy_unknown",
    ]
    with monkeypatch.context() as patch:
        original = callback.advance

        def fail_after_selection(*args, **kwargs):
            original(*args, **kwargs)
            raise RuntimeError("synthetic post-write failure")

        patch.setattr(callback, "advance", fail_after_selection)
        with pytest.raises(RuntimeError, match="synthetic post-write"):
            command.commit_backfill(actor, chunk)
    for model in (
        KnowledgeItem,
        LearningSubmission,
        LearningRecord,
        KnowledgeOccurrence,
        LearningCommitReceipt,
        SaveLineRow,
        LearningEvent,
        ReviewItem,
    ):
        assert db.scalar(select(func.count(model.id))) == 0
    assert command.coverage(actor, request).coverage_revision == 7
    result = command.commit_backfill(actor, chunk)
    assert result.coverage_revision == 8
    assert command.commit_backfill(actor, chunk) == result
    receipt = command.receipt(actor, chunk.operation_id)
    assert receipt.items == result.items and receipt.remaining == 0 and receipt.state == "committed"
    with pytest.raises(NotFoundError):
        command.receipt(actor.model_copy(update={"child_id": "other"}), chunk.operation_id)
    with pytest.raises(ConflictError):
        command.commit_backfill(actor, chunk.model_copy(update={"review_opt_in": not opt_in}))
    assert command.coverage(actor, request).items[0].state == "covered"
    assert command.coverage(actor, request).coverage_revision == 8
    assert db.scalar(select(func.count(KnowledgeOccurrence.id))) == 1
    assert db.scalar(select(func.count(ReviewFeedback.id))) == 0
    line = result.items[0]
    record = db.get(LearningRecord, line.record_id)
    assert record.occurred_at == chunk.occurred_at < record.created_at
    assert record.source == "parent_textbook_backfill"
    from push_kids.learning.education_service import occurrence_sources

    assert occurrence_sources(db, actor, line.occurrence_id).items == []
    assert db.scalar(select(func.count(ReviewItem.id))) == int(opt_in)
    if opt_in:
        assert db.get(ReviewItem, line.review_id).due_date == local_date()
    else:
        assert line.review_id is None


def _seal_auto_fixture(db, actor, args):
    from datetime import timedelta

    from push_kids.material_analysis import service as material
    from push_kids.material_analysis.contracts import InputBinding
    from push_kids.material_analysis.models import MaterialInput, MaterialQuestion, MaterialSource
    from push_kids.persistence.models import AgentJob, LearningSubmission
    from push_kids.platform.time import utcnow
    from sqlalchemy import delete

    # Re-publish the two *synthetic* seed nodes via the actual authorized shard path.
    target = args["target"]
    _, _, evidence = material.get_evidence(db, actor, "batch", 1, target.question_ids, lock=True)
    nodes = [
        (q.model_copy(update={"proposal_revision": 0}), refs, fields)
        for _, (q, refs, fields) in evidence.values()
    ]
    for model, ids in (
        (MaterialSource, target.source_ids),
        (MaterialQuestion, [pk for pk, _ in evidence.values()]),
    ):
        db.execute(
            delete(model).where(
                model.family_id == actor.family_id,
                model.child_id == actor.child_id,
                model.id.in_(ids),
            )
        )
    sub = db.get(LearningSubmission, "batch")
    item = db.get(MaterialInput, "input")
    previous = sub.state
    sub.state = "analyzing"
    item.phase = "processing"
    item.proposal_revision = 0
    lease = utcnow() + timedelta(minutes=5)
    job = AgentJob(
        family_id=actor.family_id,
        submission_id="batch",
        state="running",
        attempts=1,
        lease_until=lease,
    )
    db.add(job)
    db.flush()
    binding = InputBinding(
        batch_id="batch",
        revision=1,
        actor=actor,
        proposal_revision=0,
        occurred_at=sub.occurred_at,
        created_at=sub.created_at,
        kind="learning",
        authorization="auto",
        digest=item.digest,
    )
    params = dict(job_id=job.id, attempt=1, lease=lease)
    shard = dict(**params, shard=1, fingerprint="b" * 64)
    assert material.reserve_shard(
        db, binding, **shard, input_tokens=50, output_tokens=50, cost_fen=10, elapsed_ms=1000
    )
    db.commit()
    assert material.publish_shard(db, binding, **shard, nodes=nodes)
    assert material.seal_location(db, binding, **params, fingerprints=[shard["fingerprint"]])
    args["sources"] = material.source_owners(db, actor, "batch", 1, target.source_ids, lock=True)

    def finish(manifest):
        assert material.finish_analysis(
            db,
            binding,
            **params,
            expected_cancel_revision=item.cancel_revision,
            verified_targets=manifest,
        ) == ("ready" if manifest is not None else "partial")
        job.state = "succeeded"
        job.lease_until = None
        sub.state = previous
        db.flush()

    return finish


def _published(
    db,
    child,
    *,
    pair=False,
    known=False,
    textbook=False,
    sealed=True,
    auto_new=False,
    verified=True,
):
    from push_kids.knowledge.education_targets import stage_target
    from push_kids.learning.education_service import publish_aggregates
    from push_kids.material_analysis.contracts import ActorScope
    from push_kids.persistence.education_operations import Operations

    from tests.integration.test_education_textbook_resolution import scope_for, seed

    scope = scope_for(db, child)
    args = seed(db, scope)
    if known:
        from push_kids.knowledge.curriculum_directory_contracts import Candidate
        from push_kids.knowledge.ordered_collections import read_content_part, store_content
        from push_kids.knowledge.textbook_definitions import confirm_education_definition
        from push_kids.material_analysis.models import MaterialInput
        from push_kids.persistence.models import LearningSubmission

        target = args["target"]
        view = read_content_part(db, scope.family_id, scope.child_id, target.content_id)
        from push_kids.material_analysis.contracts import TextRef
        from push_kids.material_analysis.models import MaterialSource

        refs = [
            TextRef.model_validate_json(db.get(MaterialSource, key).source_ref)
            for key in target.source_ids
        ]
        definition = confirm_education_definition(
            db,
            scope,
            target,
            view,
            result=args["result"],
            confirmed=True,
            target_sources={ref.source_id: (ref.question_id, ref.quote) for ref in refs},
        )
        cid = store_content(db, scope, view.content, source_ids=target.source_ids)
        args["target"] = target.model_copy(update={"focus": [], "content_id": cid})
        if textbook:
            # Only the dedicated verified-book adapter fixture supplies a textbook resolution.
            args["result"] = args["result"].model_copy(
                update={
                    "identity_state": "equivalent",
                    "resolution": "existing_equivalent",
                    "canonical_id": definition.canonical_id,
                    "candidates": [
                        Candidate(candidate_id="current", name="数线段", difference="相同条件")
                    ],
                }
            )
            args["semantic_key"] = definition.semantic_key
            from push_kids.knowledge.curriculum_directory_contracts import Citation, Origin

            from tests.contract.test_education_curriculum_resolution import sample

            _, _, _, source = sample(subject_id=scope.subject_id)
            evidence = Citation(
                reference_id="ref",
                entry_id="entry",
                directory_revision=source["book"].directory_revision,
                objective=target.goal,
                quote=target.goal,
            )
            origin = Origin(
                kind="textbook_verified",
                lookup="verified",
                citations=[evidence],
                reason=None,
                difference=None,
                reason_code=None,
            )
            args["result"] = args["result"].model_copy(
                update={"coverage_eligible": True, "origin": origin}
            )
        db.get(MaterialInput, "input").authorization = "auto"
        db.get(LearningSubmission, "batch").intake_actor = "local"
        db.flush()
    actor = ActorScope(family_id=scope.family_id, child_id=scope.child_id, actor_id="local")
    if auto_new:
        from push_kids.material_analysis.models import MaterialInput
        from push_kids.persistence.models import LearningSubmission

        db.get(LearningSubmission, "batch").intake_actor = "local"
        db.get(MaterialInput, "input").authorization = "auto"
        db.flush()
    finish = _seal_auto_fixture(db, actor, args) if (known or auto_new) and sealed else None
    ids = ["t", "a"] if pair else ["t"]
    plan = tuple((i, scope.subject_id, tid) for i, tid in enumerate(ids, 1))
    for i, _, tid in plan:
        current = dict(args, ordinal=i)
        updates = {"target_id": tid}
        if pair and known:
            # Each target is backed by one distinct original question and diagram.
            sid = f"s{i}"
            updates["question_ids"] = [f"q{i}"]
            content = view.content.model_copy(update={"diagram_source_ids": [sid]})
            cid = store_content(db, scope, content, source_ids=[sid])
            current["target"] = args["target"].model_copy(
                update={**updates, "source_ids": [sid], "content_id": cid}
            )
        else:
            current["target"] = args["target"].model_copy(update=updates)
        if pair and textbook:
            updates["candidates"] = [
                args["result"]
                .candidates[0]
                .model_copy(update={"candidate_id": f"target-menu-{tid}"})
            ]
        current["result"] = args["result"].model_copy(update=updates)
        stage_target(db, scope, **current)
    ids.reverse()
    registry = Operations({"confirmLearning", "editAggregate", "continueSaving"})
    batch = dict(input_id="input", batch_id="batch", revision=1, proposal_revision=1)
    (detail,) = publish_aggregates(
        db, actor, **batch, target_ids_by_subject={scope.subject_id: ids}
    )
    if finish:
        finish(plan if verified else None)
    db.commit()
    return registry, actor, detail


def test_aggregate_source_edges_and_draft_clock(app, child):
    from push_kids.learning.education_contracts import DraftChange
    from push_kids.learning.education_service import (
        InvalidCursor,
        StaleRevision,
        aggregate_view,
        preview,
        save_draft,
    )
    from push_kids.material_analysis.models import MaterialInput
    from push_kids.platform.errors import ConflictError

    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child)
        page = preview(db, actor, "batch", 1)
        assert page.items[0].member_count == 1 and page.items[0].source_count == 2

        def members(cursor=None):
            return aggregate_view(
                db,
                actor,
                "batch",
                1,
                detail.aggregate_id,
                section="members",
                limit=1,
                cursor=cursor,
            )

        first = members()
        last = members(first.next_cursor)
        assert [
            (x.question_id, x.source_id, x.point_code, x.support_group)
            for x in first.items + last.items
        ] == [("q1", "s1", "p1", "g1"), ("q2", "s2", "p2", "g2")]
        assert last.next_cursor is None
        change = DraftChange(
            expected_revision=1,
            expected_draft_revision=0,
            expected_proposal_revision=1,
            expected_content_revision=None,
            edit={"action": "exclude"},
        )

        def save(key, cmd):
            return save_draft(db, ops, actor, "batch", detail.aggregate_id, key, cmd)

        clock = db.get(MaterialInput, "input").cancel_revision
        result = save("exclude-01", change)
        assert result.remaining == 0
        assert result == save("exclude-01", change)
        assert db.get(MaterialInput, "input").cancel_revision == clock + 1
        with pytest.raises(InvalidCursor):
            members(first.next_cursor)
        with pytest.raises(StaleRevision):
            save("bad-clock", change)
        restore = DraftChange.model_validate(
            change.model_dump() | {"expected_draft_revision": 1, "edit": {"action": "restore"}}
        )
        with pytest.raises(ConflictError):
            save("exclude-01", restore)
        assert save("restore-01", restore).remaining == 1
        assert db.get(MaterialInput, "input").cancel_revision == clock + 2
        assert preview(db, actor, "batch", 1).items[0].draft_revision == 2
        for model in (LearningRecord, KnowledgeItem, ReviewItem):
            assert db.scalar(select(func.count(model.id))) == 0


def test_0035_cleanup_without_any_expanded_tables():
    from push_kids.knowledge.canonical_cleanup import purge_canonical_data
    from push_kids.knowledge.identity_models import KnowledgeConceptDefinition
    from push_kids.persistence.models import Base, Child, Subject
    from sqlalchemy import create_engine, event, inspect
    from sqlalchemy.orm import Session

    from tests.integration.test_canonical_deletion import _definition

    engine = create_engine("sqlite://")
    Base.metadata.create_all(
        engine, tables=[t for t in Base.metadata.tables.values() if not t.name.startswith("edu_")]
    )
    assert "edu_definition_map" not in inspect(engine).get_table_names()
    statements = []
    event.listen(engine, "before_cursor_execute", lambda *args: statements.append(args[2]))
    with Session(engine, info={"education_schema_ready": False}) as db:
        for cid in ["a", "b"]:
            db.add(Child(id=cid, family_id="family", name="合成", deleting=cid == "a"))
            db.add(Subject(child_id=cid, family_id="family", name="语文"))
        db.flush()
        ids = [
            _definition(db, "family", label, owners)
            for label, owners in (
                ("专属", ["a"]),
                ("共享", ["a", "b"]),
                ("其他", ["b"]),
                ("未使用", []),
            )
        ]
        purge_canonical_data(db, "family", "a")
        assert set(db.scalars(select(KnowledgeConceptDefinition.id))) == set(ids[1:])
    assert not any("edu_definition_map" in sql for sql in statements)
    assert "edu_definition_map" not in inspect(engine).get_table_names()


def _confirm_body(detail):
    from push_kids.learning.education_contracts import LearningConfirm

    return LearningConfirm(
        expected_revision=1,
        expected_proposal_revision=1,
        confirmed_learned=True,
        selections=[
            {
                "aggregate_id": detail.aggregate_id,
                "expected_draft_revision": detail.draft_revision,
                "definition_decision": {
                    "action": "confirm_new",
                    "confirmed": True,
                    "independent_from": None,
                },
            }
        ],
    )


def test_confirm_one_new_definition_links_exact_occurrence_and_receipt(app, child):
    from push_kids.knowledge.education_targets import EducationSupport
    from push_kids.learning.education_models import LearningEvent, OccurrenceSource
    from push_kids.learning.education_service import confirm_learning, read_receipt, receipt_page
    from push_kids.material_analysis.models import MaterialInput
    from push_kids.platform.errors import ConflictError, ForbiddenError

    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child)
        body = _confirm_body(detail)
        clock = db.get(MaterialInput, "input").cancel_revision
        with pytest.raises(ForbiddenError):
            confirm_learning(db, ops, actor, "batch", "auto-04-test", body, automatic=True)
        assert not receipt_page(db, ops, actor, "batch", 1).items
        assert db.scalar(select(func.count(LearningRecord.id))) == 0
        receipt = confirm_learning(db, ops, actor, "batch", "confirm-04-test", body)
        assert receipt.state == "committed" and receipt.remaining == 0
        assert receipt == confirm_learning(db, ops, actor, "batch", "confirm-04-test", body)
        assert receipt == read_receipt(db, ops, actor, receipt.operation_id)
        assert [r.operation_id for r in receipt_page(db, ops, actor, "batch", 1).items] == [
            receipt.operation_id
        ]
        assert db.get(MaterialInput, "input").cancel_revision == clock + 2
        with pytest.raises(ConflictError):
            confirm_learning(
                db,
                ops,
                actor,
                "batch",
                "confirm-04-test",
                body.model_copy(update={"expected_revision": 2}),
            )
        for model in (
            KnowledgeItem,
            LearningEvent,
            LearningRecord,
            LearningCommitReceipt,
            ReviewItem,
            KnowledgeOccurrence,
        ):
            assert db.scalar(select(func.count(model.id))) == 1
        assert db.scalar(select(func.count(ReviewFeedback.id))) == 0
        assert not db.scalar(select(LearningEvent.covered))
        line = receipt.items[0]
        assert db.get(KnowledgeItem, line.knowledge_id).identity_key.startswith("cn2:")
        edges = db.execute(
            select(EducationSupport.source_id, ExamPointDefinition.point_code)
            .select_from(OccurrenceSource)
            .join(ExamPointDefinition, ExamPointDefinition.id == OccurrenceSource.point_id)
            .join(EducationSupport, EducationSupport.id == OccurrenceSource.support_id)
            .where(OccurrenceSource.occurrence_id == line.occurrence_id)
        )
        assert set(edges) == {("s1", "p1"), ("s2", "p2")}
        from push_kids.learning.education_service import occurrence_sources

        first = occurrence_sources(db, actor, line.occurrence_id, limit=1)
        second = occurrence_sources(
            db, actor, line.occurrence_id, limit=1, cursor=first.next_cursor
        )
        assert [
            (s.question_id, s.source_id, s.support_group) for s in first.items + second.items
        ] == [("q1", "s1", "g1"), ("q2", "s2", "g2")]
        assert first.next_cursor and second.next_cursor is None


def test_learning_router_start_and_upload_are_atomic(app, child, family_headers):
    from fastapi import FastAPI
    from fastapi.responses import JSONResponse
    from fastapi.testclient import TestClient
    from push_kids.learning.education_router import build_router
    from push_kids.learning.intake_models import LearningIntent
    from push_kids.material_analysis.models import MaterialInput
    from push_kids.persistence.education_operations import Operations
    from push_kids.persistence.models import AgentJob, LearningSubmission
    from push_kids.platform.context import RequestContext, request_context
    from push_kids.platform.dependencies import get_db
    from push_kids.platform.errors import AppError
    from push_kids.platform.time import utcnow

    registry = Operations({"startLearning", "finalizeLearning", "retryPending", "confirmLearning"})
    api = FastAPI()

    def db_session():
        with app.state.database.session_factory() as db:
            yield db

    api.dependency_overrides[get_db] = db_session
    api.dependency_overrides[request_context] = lambda: RequestContext(
        "family-test-a", None, None, None
    )

    @api.exception_handler(AppError)
    def error(_, exc):
        return JSONResponse(status_code=exc.status_code, content={"code": exc.code})

    def enqueue(db, scope, batch_id, revision, question_ids):
        db.add(AgentJob(family_id=scope.family_id, submission_id=batch_id))

    api.include_router(
        build_router(
            enabled=lambda request: True,
            enabled03=lambda request: True,
            registry=registry,
            enqueue=enqueue,
            snapshots=lambda *args: (),
        ),
        prefix="/api/v1",
    )
    prefix = f"/api/v1/children/{child['id']}/education"
    headers = {
        "Idempotency-Key": "learning-01",
        "X-Client-Capabilities": "education-2,education-2.1",
    }
    data = dict(
        occurred_at=utcnow().isoformat(),
        input_text="合成教材练习",
        expected_media_count=0,
        save_mode="manual_confirm",
        save_intent=False,
        input_revision=1,
        record_another_event=False,
    )
    with TestClient(api) as web:

        def start(body, key):
            return web.post(
                prefix + "/learning-batches", json=body, headers={**headers, "Idempotency-Key": key}
            )

        first = start(data, "first-04")
        assert first.status_code == 202, first.text
        assert first.json()["data"]["phase"] == "queued"
        assert start(data, "first-04").json() == first.json()
        assert start(data, "second-04").status_code == 409
        assert start({**data, "record_another_event": True}, "third-04").status_code == 202
        assert (
            start({**data, "save_mode": "auto", "save_intent": True}, "auto-disallow").status_code
            == 409
        )
        photo = start({**data, "expected_media_count": 1}, "photo-04")
        assert photo.json()["data"]["phase"] == "uploading"
        pid = photo.json()["data"]["batch_id"]
        assert (
            web.post(
                prefix + f"/batches/{pid}/finalize", json={"expected_revision": 1}, headers=headers
            ).status_code
            == 409
        )
        assert (
            web.post(
                prefix + "/learning-batches", content=b'{"x":1,"x":2}', headers=headers
            ).status_code
            == 422
        )
        url = prefix + f"/batches/{pid}/receipts?revision=1"
        assert web.get(url, headers=headers).json()["data"] == {"items": [], "next_cursor": None}
        assert web.get(url, headers={"X-Client-Capabilities": "education-2"}).status_code == 409
        from push_kids.persistence.models import Child

        with app.state.database.session_factory() as db:
            db.get(Child, child["id"]).active = False
            db.commit()
        assert start(data, "first-04").json() == first.json()
        assert start({**data, "record_another_event": True}, "archived-new").status_code == 409
    with app.state.database.session_factory() as db:
        for model, expected in (
            (LearningSubmission, 3),
            (MaterialInput, 3),
            (LearningIntent, 3),
            (AgentJob, 2),
            (LearningRecord, 0),
            (ReviewItem, 0),
        ):
            assert db.scalar(select(func.count()).select_from(model)) == expected


@pytest.mark.parametrize("action", ["resume", "cancel_remaining"])
def test_pending_root_is_readable_after_interruption_and_action_replay(
    app, child, monkeypatch, action
):
    from push_kids.knowledge.identity_models import DefinitionMap
    from push_kids.learning import save_results
    from push_kids.learning.education_contracts import ContinueSave
    from push_kids.learning.education_service import (
        confirm_learning,
        continue_saving,
        read_receipt,
        receipt_page,
    )

    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child)
        body = _confirm_body(detail)

        def fail(*args, **kwargs):
            raise RuntimeError("simulated interruption")

        with monkeypatch.context() as patch:
            patch.setattr(save_results, "save_education_slice", fail)
            with pytest.raises(RuntimeError, match="simulated interruption"):
                confirm_learning(db, ops, actor, "batch", "root-op-04", body)
        assert db.scalar(select(func.count(DefinitionMap.id))) == 0
        assert db.scalar(select(func.count(LearningRecord.id))) == 0
        page = receipt_page(db, ops, actor, "batch", 1)
        assert len(page.items) == 1 and page.items[0].operation_id == "root-op-04"
        original = read_receipt(db, ops, actor, page.items[0].operation_id)
        assert original.state == "processing" and original.items[0].state == "pending"
        command = ContinueSave(
            expected_revision=original.revision, prior_operation_id="root-op-04", action=action
        )

        def apply():
            return continue_saving(db, ops, actor, "root-op-04", "resume-op-04", command)

        result = apply()
        assert result == apply() == read_receipt(db, ops, actor, "resume-op-04")
        assert result.remaining == 0
        assert result.state == ("committed" if action == "resume" else "cancelled")
        assert result == read_receipt(db, ops, actor, "root-op-04")
        assert len(receipt_page(db, ops, actor, "batch", 1).items) == 1
        for model in (LearningRecord, KnowledgeOccurrence, LearningCommitReceipt, ReviewItem):
            assert db.scalar(select(func.count(model.id))) == int(action == "resume")


def test_receipt_cursor_invalidated_by_another_saved_draft(app, child, monkeypatch):
    from push_kids.learning import save_results
    from push_kids.learning.education_contracts import ContinueSave, DraftChange
    from push_kids.learning.education_service import (
        InvalidCursor,
        confirm_learning,
        continue_saving,
        receipt_page,
        save_draft,
    )
    from sqlalchemy import event

    def stop(*args, **kwargs):
        raise RuntimeError("interrupted")

    monkeypatch.setattr(save_results, "save_education_slice", stop)
    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child)
        for index in range(2):
            key = f"readonly-04-{index}"
            with pytest.raises(RuntimeError, match="interrupted"):
                confirm_learning(db, ops, actor, "batch", key, _confirm_body(detail))
            continue_saving(
                db,
                ops,
                actor,
                key,
                f"cancel-04-{index}",
                ContinueSave(
                    expected_revision=2, prior_operation_id=key, action="cancel_remaining"
                ),
            )
        statements = []
        event.listen(
            db.connection(), "before_cursor_execute", lambda *args: statements.append(args[2])
        )

        def page(cursor=None):
            return receipt_page(db, ops, actor, "batch", 1, limit=1, cursor=cursor)

        first = page()
        second = page(first.next_cursor)
        assert [r.operation_id for r in first.items + second.items] == [
            "readonly-04-1",
            "readonly-04-0",
        ]
        assert not any("edu_operation_parts" in sql for sql in statements)
        assert second.next_cursor is None
        change = DraftChange(
            expected_revision=1,
            expected_draft_revision=0,
            expected_proposal_revision=1,
            expected_content_revision=None,
            edit={"action": "exclude"},
        )
        save_draft(db, ops, actor, "batch", detail.aggregate_id, "draft-04", change)
        with pytest.raises(InvalidCursor):
            page(first.next_cursor)
        assert db.scalar(select(func.count(LearningRecord.id))) == 0


def test_legacy_writes_cannot_finalize_an_education_batch(app, child):
    from push_kids.learning.service import LearningService
    from push_kids.platform.errors import ClientUpgradeRequiredError

    with app.state.database.session_factory() as db:
        _, actor, _ = _published(db, child)
        with pytest.raises(ClientUpgradeRequiredError):
            LearningService.finalize_upload(db, actor.family_id, "batch")
        db.rollback()
        assert db.scalar(select(func.count(LearningRecord.id))) == 0


def test_education_frozen_purge_scope_and_rollback(app, child):
    from push_kids.learning.education_models import (
        AggregateMember,
        AggregateRow,
        CoverageClock,
        LearningEvent,
        OccurrenceSource,
        SaveLineRow,
    )
    from push_kids.learning.education_service import confirm_learning, purge_education
    from push_kids.persistence.models import Child, Family, Subject
    from push_kids.platform.errors import ConflictError

    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child)
        confirm_learning(db, ops, actor, "batch", "frozen-04", _confirm_body(detail))
        family = actor.family_id
        with pytest.raises(ConflictError):
            purge_education(db, family, child["id"])
        db.rollback()
        db.add(Family(id=family, display_name="合成家庭"))
        for key, owner in [("sibling", family), ("other", "elsewhere")]:
            db.add(Child(id=key, family_id=owner, name="合成"))
            db.flush()
            db.add(Subject(id=key, family_id=owner, child_id=key, name="数学"))
            db.flush()
            db.add(
                CoverageClock(
                    family_id=owner, child_id=key, subject_id=key, revision=1, reconciled=False
                )
            )
        db.get(Child, child["id"]).deleting = True
        db.commit()
        models = (LearningEvent, SaveLineRow, AggregateRow, AggregateMember, OccurrenceSource)
        purge_education(db, family, child["id"])
        assert all(db.scalar(select(func.count()).select_from(m)) == 0 for m in models)
        assert set(db.scalars(select(CoverageClock.child_id))) == {"other", "sibling"}
        assert db.scalar(select(func.count(LearningRecord.id))) == 1
        db.rollback()
        assert all(db.scalar(select(func.count()).select_from(m)) for m in models)
        db.get(Family, family).status = "deleting"
        db.flush()
        purge_education(db, family, None)
        assert set(db.scalars(select(CoverageClock.child_id))) == {"other"}


def test_terminal_input_retains_only_receipt_discovery(app, child):
    from push_kids.learning.education_service import confirm_learning, preview, receipt_page
    from push_kids.material_analysis.models import MaterialInput
    from push_kids.persistence.models import LearningSubmission
    from push_kids.platform.errors import AppError

    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child)
        receipt = confirm_learning(db, ops, actor, "batch", "root-closed", _confirm_body(detail))
        sub = db.get(LearningSubmission, "batch")
        source = db.get(MaterialInput, "input")
        sub.state = source.phase = "cancelled"
        source.cancel_revision += 1
        db.commit()
        with pytest.raises(AppError):
            preview(db, actor, "batch", 1)
        page = receipt_page(db, ops, actor, "batch", 1)
        assert [r.operation_id for r in page.items] == [receipt.operation_id]
        with pytest.raises(AppError):
            receipt_page(db, ops, actor, "batch", 2)


def test_pending_root_blocks_a_second_command_for_the_same_target(app, child, monkeypatch):
    from push_kids.learning import save_results
    from push_kids.learning.education_service import confirm_learning, receipt_page
    from push_kids.platform.errors import ConflictError

    def stop(*args, **kwargs):
        raise RuntimeError("interrupted")

    monkeypatch.setattr(save_results, "save_education_slice", stop)
    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child)
        body = _confirm_body(detail)
        with pytest.raises(RuntimeError, match="interrupted"):
            confirm_learning(db, ops, actor, "batch", "root-key-1", body)
        with pytest.raises(ConflictError):
            confirm_learning(db, ops, actor, "batch", "root-key-2", body)
        assert [r.operation_id for r in receipt_page(db, ops, actor, "batch", 1).items] == [
            "root-key-1"
        ]
        assert db.scalar(select(func.count(LearningRecord.id))) == 0


def _draft_change(detail, **edit):
    from push_kids.learning.education_contracts import DraftChange

    return DraftChange(
        expected_revision=1,
        expected_draft_revision=detail.draft_revision,
        expected_proposal_revision=1,
        expected_content_revision=detail.content_revision if edit["action"] == "edit" else None,
        edit=edit,
    )


def test_split_uses_real_member_ids_and_original_order(app, child):
    from push_kids.learning.education_service import aggregate_view, preview, save_draft
    from push_kids.platform.errors import ConflictError

    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child, pair=True)
        assert detail.member_count == 2

        def split(ids):
            return save_draft(
                db,
                ops,
                actor,
                "batch",
                detail.aggregate_id,
                "split-04",
                _draft_change(detail, action="split", target_ids=ids),
            )

        for invalid in (["unknown"], ["a", "t"]):
            with pytest.raises(ConflictError):
                split(invalid)
        result = split(["t"])
        assert result == split(["t"]) and result.remaining == 2 and result.target_count == 2
        rows = preview(db, actor, "batch", 1).items
        assert len(rows) == 2
        assert all(row.member_count == row.draft_revision == 1 for row in rows)
        assert [
            [
                item.target_id
                for item in aggregate_view(
                    db, actor, "batch", 1, row.aggregate_id, section="members"
                ).items
            ]
            for row in rows
        ] == [["t", "t"], ["a", "a"]]
        with pytest.raises(ConflictError):
            save_draft(
                db,
                ops,
                actor,
                "batch",
                rows[0].aggregate_id,
                "merge-04",
                _draft_change(rows[0], action="merge", aggregate_ids=[rows[1].aggregate_id]),
            )
        assert db.scalar(select(func.count(LearningRecord.id))) == 0


@pytest.mark.parametrize("archived", [False, True])
def test_parent_content_overlay_survives_exclusion_and_confirm(app, child, archived):
    from push_kids.knowledge.ordered_collections import read_content_part
    from push_kids.learning.education_models import OccurrenceSource
    from push_kids.learning.education_service import aggregate_view, confirm_learning, save_draft

    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child)
        if archived:
            from push_kids.persistence.models import Child

            db.get(Child, actor.child_id).active = False
            db.commit()

        def read(section="detail"):
            return aggregate_view(db, actor, "batch", 1, detail.aggregate_id, section=section)

        def write(op, **edit):
            return save_draft(
                db, ops, actor, "batch", detail.aggregate_id, op, _draft_change(read(), **edit)
            )

        original = read_content_part(db, actor.family_id, actor.child_id, detail.content_id)
        content = original.content.model_copy(update={"representation": "画线段并标出端点"})
        write(
            "edit-04-a",
            action="edit",
            name=detail.name,
            goal=detail.goal,
            boundary=detail.boundary,
            subject_id=detail.subject_id,
            content=content,
            focus=original.observed_points,
        )
        edited = read()
        assert edited.content_id != detail.content_id and edited.content_revision == 2
        write("exclude-04-a", action="exclude")
        write("restore-04-a", action="restore")
        assert read("draft").current.content == content and read().draft_revision == 3
        assert read_content_part(db, actor.family_id, actor.child_id, detail.content_id) == original
        assert db.scalar(select(func.count(LearningRecord.id))) == 0
        saved = confirm_learning(db, ops, actor, "batch", "confirm-edited", _confirm_body(read()))
        assert saved.state == "committed"
        assert set(db.scalars(select(OccurrenceSource.content_id))) == {edited.content_id}


def test_merge_only_verified_equivalents_and_disable_auto_for_both_sides(app, child):
    from push_kids.learning.education_service import preview, save_draft

    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child, pair=True, known=True)
        save_draft(
            db,
            ops,
            actor,
            "batch",
            detail.aggregate_id,
            "split-key",
            _draft_change(detail, action="split", target_ids=["t"]),
        )
        first, last = preview(db, actor, "batch", 1).items
        assert first.draft_revision and last.draft_revision
        body = _draft_change(last, action="merge", aggregate_ids=[first.aggregate_id])
        result = save_draft(db, ops, actor, "batch", last.aggregate_id, "merge-key", body)
        assert result.target_count == 2 and result.remaining == 1
        (merged,) = preview(db, actor, "batch", 1).items
        assert (
            merged.aggregate_id == last.aggregate_id
            and merged.member_count == 2
            and merged.draft_revision == 2
        )
        assert db.scalar(select(func.count(LearningRecord.id))) == 0


def test_each_question_must_support_goal_before_formal_creation(app, child):
    from push_kids.knowledge.identity_models import DefinitionMap
    from push_kids.learning.education_service import confirm_learning
    from push_kids.material_analysis.contracts import TextRef
    from push_kids.material_analysis.models import MaterialSource
    from push_kids.platform.errors import ConflictError

    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child)
        source = db.get(MaterialSource, "s2")
        ref = TextRef.model_validate_json(source.source_ref)
        source.source_ref = ref.model_copy(
            update={"quote": ref.quote[:-1], "end": ref.end - 1}
        ).model_dump_json()
        db.commit()
        with pytest.raises(ConflictError):
            confirm_learning(db, ops, actor, "batch", "wrong-scope", _confirm_body(detail))
        for model in (KnowledgeItem, LearningRecord, ReviewItem, DefinitionMap):
            assert db.scalar(select(func.count(model.id))) == 0


@pytest.mark.parametrize("known", [True, False])
def test_worker_only_auto_confirms_authorized_existing_equivalents(app, child, known):
    from push_kids.learning.education_service import auto_confirm, receipt_page

    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child, known=known, auto_new=not known)
        results = auto_confirm(db, ops, actor, "batch", 1, 1)
        assert len(results) == int(known)
        if known:
            assert results[0].state == "committed"
            assert db.scalar(select(LearningCommitReceipt.save_mode)) == "auto"
        assert len(receipt_page(db, ops, actor, "batch", 1).items) == int(known)
        for model in (KnowledgeItem, LearningRecord, ReviewItem):
            assert db.scalar(select(func.count(model.id))) == int(known)


@pytest.mark.parametrize("last", ["青", "红"])
def test_poem_text_conflict_cannot_hide_under_one_version(app, child, last):
    from push_kids.knowledge.content_contracts import Poem, PoemLine
    from push_kids.knowledge.education_targets import stage_target
    from push_kids.knowledge.ordered_collections import store_content
    from push_kids.learning.education_service import publish_aggregates
    from push_kids.material_analysis.contracts import ActorScope
    from push_kids.platform.errors import ConflictError

    from tests.integration.test_education_textbook_resolution import scope_for, seed

    with app.state.database.session_factory() as db:
        scope = scope_for(db, child, "语文")
        actor = ActorScope(family_id=scope.family_id, child_id=scope.child_id, actor_id="local")
        args = seed(db, scope)
        for ordinal, text in enumerate(("青", last), 1):
            poem = Poem(
                kind="poem",
                template_version=1,
                title="春日小诗",
                author="甲",
                text_version="初版",
                work_part=None,
                excerpt=False,
                lines=[PoemLine(line_no=1, text=text, source_ids=["s1"])],
            )
            cid = store_content(
                db, scope, poem, source_ids=["s1", "s2"], points=args["target"].focus
            )
            key = f"target-{ordinal}"
            target = args["target"].model_copy(
                update={
                    "kind": "poem",
                    "object": "春日小诗",
                    "goal": "朗读春日小诗",
                    "action": "朗读",
                    "conditions": [],
                    "target_id": key,
                    "content_id": cid,
                }
            )
            result = args["result"].model_copy(update={"target_id": key})
            stage_target(db, scope, **dict(args, target=target, result=result, ordinal=ordinal))

        def publish():
            return publish_aggregates(
                db,
                actor,
                input_id="input",
                batch_id="batch",
                revision=1,
                proposal_revision=1,
                target_ids_by_subject={scope.subject_id: ["target-2", "target-1"]},
            )

        if last == "红":
            with pytest.raises(ConflictError):
                publish()
        else:
            (detail,) = publish()
            assert detail.member_count == 2
        assert db.scalar(select(func.count(LearningRecord.id))) == 0


def test_cancel_pending_marks_real_open_aggregate_and_draft_stale(app, child):
    from push_kids.learning.education_models import AggregateEdit, AggregateRow
    from push_kids.learning.education_service import (
        batch_counts,
        cancel_drafts,
        receipt_page,
        save_draft,
    )
    from push_kids.material_analysis.cancellation import cancel_pending
    from push_kids.material_analysis.contracts import CancelPending
    from push_kids.material_analysis.service import batch_snapshot
    from push_kids.persistence.education_operations import Operations
    from push_kids.persistence.models import LearningSubmission

    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child)
        db.get(LearningSubmission, "batch").intake_actor = "local"
        db.commit()
        save_draft(
            db,
            ops,
            actor,
            "batch",
            detail.aggregate_id,
            "draft-key",
            _draft_change(detail, action="exclude"),
        )

        def counts(session, i):
            return batch_counts(session, actor, i)

        _, snapshot = batch_snapshot(db, actor, "batch", 1, counts=counts)
        cancel = CancelPending(
            expected_revision=1,
            expected_proposal_revision=1,
            expected_decision_revision=0,
            expected_cancel_revision=snapshot.cancel_revision,
        )

        def stop_job(session, scope, batch_id):
            session.get(LearningSubmission, batch_id).state = "cancelled"

        registry = Operations({"cancelPending"})
        result = cancel_pending(
            db,
            actor,
            "batch",
            cancel,
            "cancel-key",
            registry=registry,
            cancel_learning=cancel_drafts,
            cancel_mistake=None,
            stop_job=stop_job,
            counts=counts,
        )
        assert result.phase == "cancelled"
        assert (
            db.scalar(select(AggregateRow.state))
            == db.scalar(select(AggregateEdit.state))
            == "stale"
        )
        assert not receipt_page(db, ops, actor, "batch", 1).items
        assert db.scalar(select(func.count(LearningRecord.id))) == 0


@pytest.mark.parametrize("binding", ["missing", "mismatch", "valid"])
def test_textbook_coverage_requires_exact_frozen_book(app, child, binding):
    from push_kids.learning.education_models import LearningEvent
    from push_kids.learning.education_service import auto_confirm
    from push_kids.material_analysis.models import MaterialBook
    from push_kids.platform.errors import ConflictError
    from sqlalchemy import insert

    from tests.contract.test_education_curriculum_resolution import sample

    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child, known=True, textbook=True)
        if binding != "missing":
            _, _, _, source = sample(subject_id=detail.subject_id)
            book = source["book"]
            if binding == "mismatch":
                book = book.model_copy(update={"directory_revision": "d" * 64})
            db.execute(
                insert(MaterialBook),
                [
                    dict(
                        family_id=actor.family_id,
                        child_id=actor.child_id,
                        input_id="input",
                        subject_id=detail.subject_id,
                        snapshot=book.model_dump_json(),
                        binding_digest="b" * 64,
                    )
                ],
            )
            db.commit()
        if binding != "valid":
            with pytest.raises(ConflictError):
                auto_confirm(db, ops, actor, "batch", 1, 1)
            assert db.scalar(select(func.count(LearningRecord.id))) == 0
            assert db.scalar(select(func.count(LearningEvent.id))) == 0
        else:
            auto_confirm(db, ops, actor, "batch", 1, 1)
            assert db.scalar(select(LearningEvent.covered)) is True


def test_manual_batch_cannot_be_auto_confirmed_even_with_reviewed_mapping(app, child):
    from push_kids.learning.education_service import auto_confirm, receipt_page
    from push_kids.material_analysis.models import MaterialInput

    with app.state.database.session_factory() as db:
        ops, actor, _ = _published(db, child, known=True)
        db.get(MaterialInput, "input").authorization = "manual_confirm"
        db.commit()
        assert auto_confirm(db, ops, actor, "batch", 1, 1) == []
        assert not receipt_page(db, ops, actor, "batch", 1).items
        assert db.scalar(select(func.count(LearningRecord.id))) == 0


@pytest.mark.parametrize("issue", ["budget_exhausted", "provider_timeout"])
def test_partial_analysis_is_never_auto_confirmed_without_complete_work(app, child, issue):
    from datetime import timedelta

    from push_kids.learning.education_service import auto_confirm, receipt_page
    from push_kids.material_analysis.contracts import InputBinding
    from push_kids.material_analysis.execution import finish_analysis
    from push_kids.material_analysis.models import MaterialInput
    from push_kids.persistence.models import AgentJob, LearningSubmission
    from push_kids.platform.time import utcnow

    with app.state.database.session_factory() as db:
        ops, actor, _ = _published(db, child, known=True, sealed=False)
        sub = db.get(LearningSubmission, "batch")
        item = db.get(MaterialInput, "input")
        sub.state = "analyzing"
        item.phase = "processing"
        item.proposal_revision = 0
        lease = utcnow() + timedelta(minutes=5)
        job = AgentJob(
            family_id=actor.family_id,
            submission_id="batch",
            state="running",
            attempts=1,
            lease_until=lease,
        )
        db.add(job)
        db.flush()
        binding = InputBinding(
            batch_id="batch",
            revision=1,
            actor=actor,
            proposal_revision=0,
            occurred_at=sub.occurred_at,
            created_at=sub.created_at,
            kind="learning",
            authorization="auto",
            digest=item.digest,
        )
        phase = finish_analysis(
            db,
            binding,
            job_id=job.id,
            attempt=1,
            lease=lease,
            expected_cancel_revision=item.cancel_revision,
            issue=issue,
            continuation=None,
        )
        assert phase == "partial"
        db.commit()
        assert auto_confirm(db, ops, actor, "batch", 1, 1) == []
        assert not receipt_page(db, ops, actor, "batch", 1).items
        assert db.get(MaterialInput, "input").phase == "partial"
        for model in (LearningRecord, KnowledgeOccurrence, ReviewItem, LearningCommitReceipt):
            assert db.scalar(select(func.count(model.id))) == 0


def test_automatic_receipt_resume_must_recheck_unfinished_analysis(app, child, monkeypatch):
    from push_kids.learning import education_service as learning
    from push_kids.learning.education_contracts import ContinueSave
    from push_kids.material_analysis.models import MaterialInput
    from push_kids.platform.errors import ForbiddenError

    with app.state.database.session_factory() as db:
        ops, actor, _ = _published(db, child, known=True)
        original = learning._commit_next

        def stop_between_root_and_slice(*args, **kwargs):
            source = db.get(MaterialInput, "input")
            source.issue = "budget_exhausted"
            source.phase = "partial"
            source.cancel_revision += 1
            db.commit()
            return original(*args, **kwargs)

        with monkeypatch.context() as patch:
            patch.setattr(learning, "_commit_next", stop_between_root_and_slice)
            with pytest.raises(ForbiddenError):
                learning.auto_confirm(db, ops, actor, "batch", 1, 1)
        (root,) = learning.receipt_page(db, ops, actor, "batch", 1).items
        assert root.state == "processing"
        resume = ContinueSave(
            prior_operation_id=root.operation_id, expected_revision=root.revision, action="resume"
        )
        with pytest.raises(ForbiddenError):
            learning.continue_saving(db, ops, actor, root.operation_id, "resume-after-stop", resume)
        assert db.scalar(select(func.count(LearningRecord.id))) == 0
        assert db.scalar(select(func.count(ReviewItem.id))) == 0


def test_auto_refuses_ready_batch_without_sealed_location(app, child):
    from push_kids.learning.education_service import auto_confirm, receipt_page
    from push_kids.material_analysis.queries import StaleRevision

    with app.state.database.session_factory() as db:
        ops, actor, _ = _published(db, child, known=True, sealed=False)
        with pytest.raises(StaleRevision):
            auto_confirm(db, ops, actor, "batch", 1, 1)
        assert not receipt_page(db, ops, actor, "batch", 1).items
        assert db.scalar(select(func.count(LearningRecord.id))) == 0


def test_archive_keeps_existing_learning_only_and_freeze_wins(app, child):
    from push_kids.learning.education_service import (
        authorize,
        confirm_learning,
        occurrence_sources,
        preview,
        read_receipt,
        receipt_page,
    )
    from push_kids.persistence.models import Child
    from push_kids.platform.errors import AppError, NotFoundError

    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child)
        profile = db.get(Child, actor.child_id)
        profile.active = False
        db.commit()
        with pytest.raises(AppError):
            authorize(db, actor, write=True)
        assert preview(db, actor, "batch", 1).items[0].aggregate_id == detail.aggregate_id
        body = _confirm_body(detail)
        root = "archive-04"
        receipt = confirm_learning(db, ops, actor, "batch", root, body)
        assert receipt.state == "committed"
        assert (
            confirm_learning(db, ops, actor, "batch", root, body)
            == read_receipt(db, ops, actor, root)
            == receipt
        )
        assert [r.operation_id for r in receipt_page(db, ops, actor, "batch", 1).items] == [root]
        assert len(occurrence_sources(db, actor, receipt.items[0].occurrence_id).items) == 2
        assert db.scalar(select(func.count(LearningRecord.id))) == 1
        assert db.scalar(select(func.count(ReviewItem.id))) == 1
        profile.deleting = True
        db.commit()
        for action in (
            lambda: read_receipt(db, ops, actor, root),
            lambda: receipt_page(db, ops, actor, "batch", 1),
            lambda: confirm_learning(db, ops, actor, "batch", root, body),
        ):
            with pytest.raises(NotFoundError):
                action()


@pytest.mark.parametrize("other_parent", [False, True])
def test_c01_cancel_cannot_leave_unreachable_pending_root(app, child, monkeypatch, other_parent):
    from push_kids.learning import education_service as learning
    from push_kids.learning import save_results
    from push_kids.learning.education_models import SaveLineRow
    from push_kids.material_analysis.cancellation import cancel_pending
    from push_kids.material_analysis.contracts import CancelPending
    from push_kids.material_analysis.service import batch_snapshot
    from push_kids.persistence.education_operations import Operations
    from push_kids.persistence.models import LearningSubmission

    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child)
        db.get(LearningSubmission, "batch").intake_actor = "local"
        owner = actor
        if other_parent:
            from push_kids.persistence.models import Family, FamilyMember, WeChatActorBinding

            owner = actor.model_copy(update={"actor_id": "editor-04"})
            if db.get(Family, actor.family_id) is None:
                db.add(Family(id=actor.family_id, display_name="测试家庭"))
            db.add(
                WeChatActorBinding(
                    id="binding-04", app_id="test", subject_hmac="e" * 64, family_id=actor.family_id
                )
            )
            db.flush()
            db.add(
                FamilyMember(
                    id=owner.actor_id,
                    role="editor",
                    family_id=actor.family_id,
                    actor_binding_id="binding-04",
                    active_actor_binding_id="binding-04",
                    relationship_label="家长",
                )
            )
        db.commit()

        def fail(*a, **kw):
            raise RuntimeError("interrupted")

        with monkeypatch.context() as patch:
            patch.setattr(save_results, "save_education_slice", fail)
            with pytest.raises(RuntimeError, match="interrupted"):
                learning.confirm_learning(
                    db, ops, owner, "batch", "original-04", _confirm_body(detail)
                )
        original = learning.read_receipt(db, ops, owner, "original-04")
        assert original.remaining == 1 and original.items[0].state == "pending"

        def counts(session, i):
            return learning.batch_counts(session, actor, i)

        _, snapshot = batch_snapshot(db, actor, "batch", 1, counts=counts)
        body = CancelPending(
            expected_revision=1,
            expected_proposal_revision=1,
            expected_decision_revision=0,
            expected_cancel_revision=snapshot.cancel_revision,
        )

        def stop(session, scope, bid):
            session.get(LearningSubmission, bid).state = "cancelled"

        cancel_ops = Operations({"cancelPending"})
        from functools import partial

        def cancel():
            return cancel_pending(
                db,
                actor,
                "batch",
                body,
                "cancel-interrupted",
                registry=cancel_ops,
                cancel_learning=partial(learning.cancel_drafts, registry=ops),
                cancel_mistake=None,
                stop_job=stop,
                counts=counts,
            )

        if other_parent:
            from push_kids.learning.education_contracts import ContinueSave

            with pytest.raises(learning.SelectionConflict):
                cancel()
            assert learning.read_receipt(db, ops, owner, "original-04") == original
            assert not learning.receipt_page(db, ops, actor, "batch", 1).items
            assert (
                batch_snapshot(db, actor, "batch", 1, counts=counts)[1].cancel_revision
                == snapshot.cancel_revision
            )
            resumed = learning.continue_saving(
                db,
                ops,
                owner,
                "original-04",
                "resume-owner",
                ContinueSave(
                    expected_revision=original.revision,
                    prior_operation_id="original-04",
                    action="resume",
                ),
            )
            assert (
                resumed.state == "committed"
                and db.scalar(select(func.count(LearningRecord.id))) == 1
            )
            return
        with monkeypatch.context() as patch:
            patch.setattr(ops, "page_roots", lambda *a, **kw: [])
            with pytest.raises(learning.SelectionConflict):
                cancel()
        assert learning.read_receipt(db, ops, actor, "original-04") == original
        assert (
            batch_snapshot(db, actor, "batch", 1, counts=counts)[1].cancel_revision
            == snapshot.cancel_revision
        )
        result = cancel()
        assert result.phase == "cancelled" and cancel() == result
        saved = learning.read_receipt(db, ops, actor, "original-04")
        page = learning.receipt_page(db, ops, actor, "batch", 1)
        line = db.scalar(select(SaveLineRow))
        assert (saved.state, page.items[0].state, saved.items[0].state, line.state) == (
            "cancelled",
            "cancelled",
            "rejected",
            "rejected",
        )
        assert saved.remaining == 0 and saved.revision == original.revision + 1
        assert saved.items[0].issue == "parent_decision" and saved.items[0].commit_id is None
        assert db.scalar(select(func.count(LearningRecord.id))) == 0


@pytest.mark.parametrize("missing", ["publish", "auto", "wrong_completion_order", "complete"])
def test_registered_target_cannot_disappear_from_complete_analysis(
    app, child, monkeypatch, missing
):
    from push_kids.learning import education_service as learning
    from push_kids.learning.education_models import AggregateMember
    from push_kids.material_analysis.contracts import ActorScope
    from push_kids.persistence.education_operations import Operations
    from push_kids.platform.errors import ConflictError
    from sqlalchemy import delete

    with app.state.database.session_factory() as db:
        if missing == "publish":
            publish = learning.publish_aggregates

            def omit(db, actor, *, target_ids_by_subject, **kw):
                return publish(
                    db,
                    actor,
                    **kw,
                    target_ids_by_subject={next(iter(target_ids_by_subject)): ["t"]},
                )

            monkeypatch.setattr(learning, "publish_aggregates", omit)
            with pytest.raises(ConflictError):
                _published(db, child, pair=True, known=True)
            actor = ActorScope(family_id="family-test-a", child_id=child["id"], actor_id="local")
            ops = Operations({"confirmLearning"})
        else:
            ops, actor, detail = _published(db, child, pair=True, known=True)
            assert (
                detail.member_count == 2 and detail.source_count == 2 and detail.question_count == 2
            )
            if missing == "complete":
                (receipt,) = learning.auto_confirm(db, ops, actor, "batch", 1, 1)
                sources = learning.occurrence_sources(
                    db, actor, receipt.items[0].occurrence_id
                ).items
                assert [(s.question_id, s.source_id) for s in sources] == [
                    ("q1", "s1"),
                    ("q2", "s2"),
                ]
                return
            if missing == "auto":
                db.execute(delete(AggregateMember).where(AggregateMember.target_id == "a"))
                db.commit()
            else:
                from push_kids.knowledge import education_targets

                read = education_targets.read_target_manifest

                def swapped(*a, **kw):
                    return tuple(
                        (i, sid, tid) for i, (_, sid, tid) in enumerate(reversed(read(*a, **kw)), 1)
                    )

                monkeypatch.setattr(education_targets, "read_target_manifest", swapped)
            with pytest.raises(ConflictError):
                learning.auto_confirm(db, ops, actor, "batch", 1, 1)
        assert not learning.receipt_page(db, ops, actor, "batch", 1).items
        for model in (LearningRecord, ReviewItem):
            assert db.scalar(select(func.count(model.id))) == 0


@pytest.mark.parametrize("shared", [False, True])
def test_viewer_cannot_reopen_a_parent_edit_through_aggregate_reads(app, child, client, shared):
    import hashlib

    from push_kids.bootstrap.education import EducationAccess
    from push_kids.knowledge.ordered_collections import read_content_part
    from push_kids.learning.education_service import aggregate_view, confirm_learning, save_draft
    from push_kids.persistence.models import Family, FamilyMember, WeChatActorBinding

    app.state.education_access = EducationAccess(readable=True, allow_confirmation=True)
    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child, pair=shared)
        if db.get(Family, actor.family_id) is None:
            db.add(Family(id=actor.family_id, display_name="合成家庭"))
            db.flush()
        binding = "draft-reader-binding"
        db.add(
            WeChatActorBinding(
                id=binding,
                app_id="local-debug",
                subject_hmac=hashlib.sha256(b"local:v1:draft-reader").hexdigest(),
                family_id=actor.family_id,
            )
        )
        db.flush()
        db.add(
            FamilyMember(
                id="draft-reader",
                role="viewer",
                family_id=actor.family_id,
                actor_binding_id=binding,
                active_actor_binding_id=binding,
                relationship_label="家长",
            )
        )
        db.commit()

    def role(value):
        with app.state.database.session_factory() as db:
            db.get(FamilyMember, "draft-reader").role = value
            db.commit()

    root = f"/api/v1/children/{actor.child_id}/education"
    path = root + "/batches/batch/aggregates"
    item = path + "/" + detail.aggregate_id
    headers = {"X-Client-Capabilities": "education-2", "X-Debug-Actor": "draft-reader"}

    def read(url):
        return client.get(url, headers=headers, params={"revision": 1})

    assert read(item).json()["data"]["content_id"] == detail.content_id
    assert len(read(path).json()["data"]["items"]) == 1
    assert read(item + "/draft").status_code == 403
    if shared:
        # The split rows reference the same stored content, only one is accepted.
        with app.state.database.session_factory() as db:
            save_draft(
                db,
                ops,
                actor,
                "batch",
                detail.aggregate_id,
                "split-shared",
                _draft_change(detail, action="split", target_ids=["t"]),
            )
            selected = aggregate_view(db, actor, "batch", 1, detail.aggregate_id)
            assert selected.content_id == detail.content_id
            confirm_learning(db, ops, actor, "batch", "accept-second", _confirm_body(selected))
        role("editor")
        first = client.get(path, headers=headers, params={"revision": 1, "limit": 1}).json()["data"]
        pending = path + "/" + first["items"][0]["aggregate_id"]
        assert read(pending).json()["data"]["content_id"] == selected.content_id
        assert first["next_cursor"]
        members = client.get(
            item + "/members", headers=headers, params={"revision": 1, "limit": 1}
        ).json()["data"]
        assert members["next_cursor"]
        role("viewer")
        stale = client.get(
            path, headers=headers, params={"revision": 1, "cursor": first["next_cursor"]}
        )
        assert stale.status_code == 422
        assert (
            client.get(
                item + "/members",
                headers=headers,
                params={"revision": 1, "cursor": members["next_cursor"]},
            ).status_code
            == 422
        )
        assert len(read(item + "/members").json()["data"]["items"]) == 2
        assert read(pending).status_code == 404
        assert read(item).json()["data"]["content_id"] == selected.content_id
        public = client.get(path, headers=headers, params={"revision": 1, "limit": 1}).json()[
            "data"
        ]
        assert [r["aggregate_id"] for r in public["items"]] == [selected.aggregate_id]
        assert public["next_cursor"] is None and public["snapshot"] != first["snapshot"]
        return
    with app.state.database.session_factory() as db:
        view = read_content_part(db, actor.family_id, actor.child_id, detail.content_id)
        change = _draft_change(
            detail,
            action="edit",
            name=view.content.problem_family,
            goal=detail.goal,
            boundary="合成范围甲",
            subject_id=detail.subject_id,
            content=view.content.model_copy(update={"representation": "合成内容乙"}),
            focus=view.observed_points,
        )
        assert change.edit.name != detail.name
        save_draft(db, ops, actor, "batch", detail.aggregate_id, "private-edit", change)
        edited = aggregate_view(db, actor, "batch", 1, detail.aggregate_id)
    for allowed in ("editor", "manager"):
        role(allowed)
        assert read(item + "/draft").json()["data"]["current"]["boundary"] == "合成范围甲"
        assert read(item).json()["data"]["content_id"] == edited.content_id
        assert read(path).json()["data"]["items"][0]["name"] == change.edit.name
    role("viewer")
    assert read(item + "/draft").status_code == 403
    assert read(path).json()["data"]["items"] == []
    for suffix in ("", "/members", "/points", "/resolutions"):
        assert read(item + suffix).status_code == 404
    for action in ("exclude", "restore"):
        with app.state.database.session_factory() as db:
            save_draft(
                db,
                ops,
                actor,
                "batch",
                detail.aggregate_id,
                action + "-private",
                _draft_change(edited, action=action),
            )
            edited = aggregate_view(db, actor, "batch", 1, detail.aggregate_id)
        assert read(item).status_code == 404
        assert read(path).json()["data"]["items"] == []
    assert (
        client.post(
            root + "/batches/batch/confirm",
            headers={**headers, "Idempotency-Key": "viewer-denied"},
            json=_confirm_body(edited).model_dump(mode="json"),
        ).status_code
        == 403
    )
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(LearningRecord.id))) == 0
        # Restore the evidence-backed object before testing access to a formal occurrence.
        change = _draft_change(edited, **(change.edit.model_dump() | {"name": detail.name}))
        save_draft(db, ops, actor, "batch", detail.aggregate_id, "restore-name", change)
        edited = aggregate_view(db, actor, "batch", 1, detail.aggregate_id)
        receipt = confirm_learning(
            db, ops, actor, "batch", "parent-approved", _confirm_body(edited)
        )
    assert read(item + "/draft").status_code == 403
    assert read(item).json()["data"]["state"] == "accepted"
    assert read(path).json()["data"]["items"][0]["state"] == "accepted"
    assert len(read(item + "/members").json()["data"]["items"]) == 2
    occurrence = receipt.items[0].occurrence_id
    history = client.get(root + f"/occurrences/{occurrence}/sources", headers=headers)
    assert len(history.json()["data"]["items"]) == 2


def test_four_clock_cancel_preserves_accepted_first_twenty_after_second_slice_stops(
    app, child, monkeypatch
):
    from functools import partial

    from push_kids.knowledge.content_contracts import Hanzi, TargetProposal
    from push_kids.knowledge.curriculum_directory_contracts import Resolution
    from push_kids.knowledge.education_targets import stage_target
    from push_kids.knowledge.ordered_collections import store_content
    from push_kids.learning import education_service as learning
    from push_kids.learning import save_results
    from push_kids.material_analysis.cancellation import cancel_pending
    from push_kids.material_analysis.contracts import ActorScope, CancelPending, TextRef
    from push_kids.material_analysis.models import MaterialInput, MaterialQuestion, MaterialSource
    from push_kids.persistence.education_operations import Operations
    from push_kids.persistence.models import LearningSubmission
    from push_kids.platform.time import utcnow

    from tests.integration.test_textbook_definitions import scope_for

    with app.state.database.session_factory() as db:
        scope = scope_for(db, child, "语文")
        tenant = dict(family_id=scope.family_id, child_id=scope.child_id)
        actor = ActorScope(**tenant, actor_id="local")
        characters = "春夏秋冬东西南北上下左右高低大小天地日月星"
        assert len(set(characters)) == 21
        text = "\n".join("认读" + c for c in characters)
        db.add(
            LearningSubmission(
                **tenant, id="batch", intake_actor="local", occurred_at=utcnow(), input_text=text
            )
        )
        db.flush()
        current = MaterialInput(
            **tenant,
            id="input",
            submission_id="batch",
            revision=1,
            proposal_revision=1,
            decision_revision=0,
            actor_id="local",
            authorization="manual_confirm",
            digest="b" * 64,
            phase="ready",
            text_snapshot=text,
            active=True,
        )
        db.add(current)
        db.flush()
        ids = []
        for i, c in enumerate(characters, 1):
            qid, sid, tid, physical = f"q{i}", f"s{i}", f"t{i}", f"row{i}"
            goal = "认读" + c
            start = text.index(goal)
            ref = TextRef(
                source_id=sid,
                question_id=qid,
                role="instruction",
                quote=goal,
                media_id=None,
                text_key="text-1",
                page_ordinal=None,
                coordinate_space="text",
                region=[],
                transform_version=None,
                start=start,
                end=start + len(goal),
            )
            db.add(
                MaterialQuestion(
                    **tenant,
                    id=physical,
                    input_id="input",
                    question_id=qid,
                    reading_order=i,
                    subject_id=scope.subject_id,
                    subject_resolution="resolved",
                    transcription_status="readable",
                    statement=goal,
                )
            )
            db.flush()
            db.add(
                MaterialSource(
                    **tenant,
                    id=sid,
                    question_row_id=physical,
                    ordinal=1,
                    source_ref=ref.model_dump_json(),
                )
            )
            db.flush()
            content = Hanzi(
                kind="hanzi",
                template_version=1,
                character=c,
                pinyin=[],
                radical=None,
                words=[],
                observed_actions=["认读"],
                confusable_source_ids=[],
            )
            cid = store_content(db, scope, content, source_ids=[sid])
            target = TargetProposal(
                batch_id="batch",
                revision=1,
                subject_id=scope.subject_id,
                target_id=tid,
                question_ids=[qid],
                source_ids=[sid],
                object=c,
                kind="hanzi",
                action="认读",
                conditions=[],
                goal=goal,
                boundary="只认读",
                focus=[],
                content_id=cid,
            )
            result = Resolution(
                target_id=tid,
                question_ids=[qid],
                canonical_id=None,
                candidates=[],
                resolution="needs_definition_confirmation",
                identity_state="needs_confirmation",
                stage="local",
                coverage_eligible=False,
                origin={
                    "kind": "parent_manual",
                    "lookup": "not_requested",
                    "citations": [],
                    "reason": None,
                    "difference": None,
                    "reason_code": "not_requested",
                },
            )
            stage_target(
                db,
                scope,
                input_id="input",
                proposal_revision=1,
                ordinal=i,
                target=target,
                result=result,
                semantic_key=None,
                sources={sid: (qid, physical, i)},
            )
            ids.append(tid)
        details = learning.publish_aggregates(
            db,
            actor,
            batch_id="batch",
            input_id="input",
            revision=1,
            proposal_revision=1,
            target_ids_by_subject={scope.subject_id: ids},
        )
        db.commit()
        body = _confirm_body(details[0]).model_copy(
            update={"selections": [_confirm_body(d).selections[0] for d in details]}
        )
        ops = Operations({"confirmLearning"})
        save = save_results.save_education_slice

        def stop_after_twenty(db, actor, sub, batch, entries, **kw):
            if len(entries) == 1:
                raise RuntimeError("second slice stopped")
            return save(db, actor, sub, batch, entries, **kw)

        monkeypatch.setattr(save_results, "save_education_slice", stop_after_twenty)
        with pytest.raises(RuntimeError, match="second slice stopped"):
            learning.confirm_learning(db, ops, actor, "batch", "save-21-items", body)
        before = learning.read_receipt(db, ops, actor, "save-21-items")
        assert (
            before.state == "partial"
            and before.remaining == 1
            and all(x.state == "accepted" for x in before.items[:20])
        )

        def stop(db, actor, bid):
            db.get(LearningSubmission, bid).state = "cancelled"

        action = CancelPending(
            expected_revision=1,
            expected_proposal_revision=1,
            expected_decision_revision=0,
            expected_cancel_revision=current.cancel_revision,
        )
        cancel_pending(
            db,
            actor,
            "batch",
            action,
            "cancel-21-items",
            registry=Operations({"cancelPending"}),
            cancel_learning=partial(learning.cancel_drafts, registry=ops),
            cancel_mistake=None,
            stop_job=stop,
            counts=lambda session, i: learning.batch_counts(session, actor, i),
        )
        after = learning.read_receipt(db, ops, actor, "save-21-items")
        assert (
            after.state == "cancelled"
            and not after.remaining
            and after.items[:20] == before.items[:20]
        )
        assert after.items[20].state == "rejected" and after.items[20].issue == "parent_decision"
        assert db.scalar(select(func.count(LearningRecord.id))) == 1
        for model in (KnowledgeOccurrence, ReviewItem):
            assert db.scalar(select(func.count(model.id))) == 20
        assert len(learning.occurrence_sources(db, actor, after.items[0].occurrence_id).items) == 1


@pytest.mark.parametrize("count", [21, 123])
def test_publish_rejects_a_missing_registered_tail_before_any_aggregation(app, child, count):
    from push_kids.knowledge.education_targets import stage_target
    from push_kids.learning.education_models import AggregateRow, SaveLineRow
    from push_kids.learning.education_service import SelectionConflict, publish_aggregates
    from push_kids.material_analysis.contracts import ActorScope

    from tests.integration.test_education_textbook_resolution import scope_for, seed

    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        args = seed(db, scope)
        actor = ActorScope(family_id=scope.family_id, child_id=scope.child_id, actor_id="local")
        expected = []
        for ordinal in range(1, count + 1):
            tid = f"target-{ordinal}"
            row = dict(args, ordinal=ordinal)
            for field in ("target", "result"):
                row[field] = args[field].model_copy(update={"target_id": tid})
            stage_target(db, scope, **row)
            expected.append(tid)
        with pytest.raises(SelectionConflict, match="提案与已登记目标不一致"):
            publish_aggregates(
                db,
                actor,
                input_id="input",
                batch_id="batch",
                revision=1,
                proposal_revision=1,
                target_ids_by_subject={scope.subject_id: expected[: 20 if count == 21 else 100]},
            )
        for model in (AggregateRow, SaveLineRow, LearningRecord, ReviewItem):
            assert db.scalar(select(func.count(model.id))) == 0


@pytest.mark.parametrize(
    "case", ["authentic", "title_only", "wrong_id", "reversed", "invented", "omitted_instruction"]
)
def test_poem_formal_save_requires_ordered_lines_from_the_named_source(app, child, case):
    from push_kids.knowledge.content_contracts import Poem, PoemLine
    from push_kids.knowledge.education_targets import stage_target
    from push_kids.knowledge.identity_models import DefinitionMap
    from push_kids.knowledge.ordered_collections import store_content
    from push_kids.learning import education_service as learning
    from push_kids.material_analysis.contracts import ActorScope, TextRef
    from push_kids.material_analysis.models import MaterialInput, MaterialQuestion, MaterialSource
    from push_kids.persistence.education_operations import Operations
    from push_kids.persistence.models import LearningSubmission
    from push_kids.platform.errors import ConflictError

    from tests.integration.test_education_textbook_resolution import scope_for, seed

    with app.state.database.session_factory() as db:
        scope = scope_for(db, child, "语文")
        actor = ActorScope(family_id=scope.family_id, child_id=scope.child_id, actor_id="local")
        args = seed(db, scope)
        goal = "背诵《合成诗》"
        lines = ["晨风吹过山岗", "晚霞映红河面"]
        pieces = [goal] if case == "title_only" else [goal, "\n".join(lines)]
        if case == "omitted_instruction":
            pieces.append("不要求背诵，只读诗题")
        full = "\n".join(pieces)
        db.get(LearningSubmission, "batch").input_text = full
        db.get(MaterialInput, "input").text_snapshot = full
        db.get(MaterialQuestion, "row1").statement = full
        source_ids = []
        ref = TextRef.model_validate_json(db.get(MaterialSource, "s1").source_ref)
        for i, quote in enumerate(pieces, 1):
            sid = f"s{i}"
            if i == 3:
                src = MaterialSource(family_id=actor.family_id, child_id=actor.child_id, id=sid)
                db.add(src)
            else:
                source_ids.append(sid)
                src = db.get(MaterialSource, sid)
            start = full.index(quote)
            src.question_row_id = "row1"
            src.ordinal = i
            src.source_ref = ref.model_copy(
                update={
                    "source_id": sid,
                    "question_id": "q1",
                    "role": "stem" if i == 2 else "instruction",
                    "start": start,
                    "end": start + len(quote),
                    "quote": quote,
                }
            ).model_dump_json()
        if case == "title_only":
            db.delete(db.get(MaterialSource, "s2"))
        db.flush()
        db.delete(db.get(MaterialQuestion, "row2"))
        db.flush()
        if case == "reversed":
            lines.reverse()
        if case == "invented":
            lines[-1] = "并无此行"
        evidence_id = "s1" if case in {"title_only", "wrong_id"} else "s2"
        poem = Poem(
            kind="poem",
            template_version=1,
            title="合成诗",
            author="甲",
            text_version="初版",
            work_part=None,
            excerpt=False,
            lines=[
                PoemLine(line_no=i, text=text, source_ids=[evidence_id])
                for i, text in enumerate(lines, 1)
            ],
        )
        cid = store_content(db, scope, poem, source_ids=source_ids)
        target = args["target"].model_copy(
            update={
                "content_id": cid,
                "goal": goal,
                "action": "背诵",
                "object": "合成诗",
                "kind": "poem",
                "conditions": [],
                "boundary": "全诗",
                "focus": [],
                "question_ids": ["q1"],
                "source_ids": source_ids,
            }
        )
        from push_kids.knowledge.curriculum_directory_contracts import Resolution

        result = Resolution(
            target_id=target.target_id,
            question_ids=["q1"],
            canonical_id=None,
            candidates=[],
            resolution="needs_definition_confirmation",
            identity_state="needs_confirmation",
            stage="local",
            coverage_eligible=False,
            origin={
                "kind": "parent_manual",
                "lookup": "not_requested",
                "citations": [],
                "reason": None,
                "difference": None,
                "reason_code": "not_requested",
            },
        )
        sources = {sid: ("q1", "row1", 1) for sid in source_ids}
        stage_target(db, scope, **dict(args, target=target, result=result, sources=sources))
        (detail,) = learning.publish_aggregates(
            db,
            actor,
            input_id="input",
            batch_id="batch",
            revision=1,
            proposal_revision=1,
            target_ids_by_subject={scope.subject_id: ["t"]},
        )
        db.commit()

        def save():
            return learning.confirm_learning(
                db,
                Operations({"confirmLearning"}),
                actor,
                "batch",
                "poem-save",
                _confirm_body(detail),
            )

        if case == "authentic":
            saved = save()
            assert saved.state == "committed"
            assert [
                s.source_id
                for s in learning.occurrence_sources(db, actor, saved.items[0].occurrence_id).items
            ] == ["s1", "s2"]
        else:
            with pytest.raises(ConflictError, match="目标与本题依据不符"):
                save()
        for model in (
            DefinitionMap,
            LearningRecord,
            KnowledgeOccurrence,
            LearningCommitReceipt,
            ReviewItem,
        ):
            assert db.scalar(select(func.count(model.id))) == int(case == "authentic")


def test_equivalent_verified_members_keep_one_bound_menu_with_distinct_candidate_keys(app, child):
    from push_kids.learning.education_service import aggregate_view

    with app.state.database.session_factory() as db:
        _, actor, detail = _published(db, child, pair=True, known=True, textbook=True)
        assert (
            detail.member_count == 2 and detail.state == "proposed" and len(detail.candidates) == 1
        )
        assert detail.candidates[0].candidate_id not in {"target-menu-t", "target-menu-a"}
        page = aggregate_view(db, actor, "batch", 1, detail.aggregate_id, section="resolutions")
        assert len(page.items) == 2 and all(
            item.candidates == detail.candidates for item in page.items
        )
        assert all(
            item.origin.kind == "textbook_verified" and item.coverage_eligible
            for item in page.items
        )
        assert db.scalar(select(func.count(LearningRecord.id))) == 0


@pytest.mark.parametrize(
    "ordering", ["archive_first", "freeze_first", "snapshot_rollback", "enqueue_rollback"]
)
def test_first_photo_freeze_is_serialized_with_archive(app, child, ordering):
    from datetime import timedelta

    from push_kids.learning.education_contracts import LearningStart
    from push_kids.learning.education_intake import submit
    from push_kids.material_analysis.contracts import ActorScope, PageImage, SourceSnapshot, Version
    from push_kids.material_analysis.models import MaterialInput, MaterialPage
    from push_kids.persistence.education_operations import Operations
    from push_kids.persistence.models import AgentJob, Child, MediaObject, SubmissionMedia
    from push_kids.platform.context import RequestContext
    from push_kids.platform.errors import NotFoundError
    from push_kids.platform.time import utcnow

    actor = ActorScope(family_id="family-test-a", child_id=child["id"], actor_id="local")
    context = RequestContext(actor.family_id, None, None, None)
    ops = Operations({"startLearning", "finalizeLearning"})
    reads = []

    def snapshots(db, scope, bid, revision):
        reads.append(bid)
        if ordering == "snapshot_rollback":
            raise RuntimeError("snapshot interrupted")
        return [
            SourceSnapshot(
                batch_id=bid,
                revision=revision,
                page=PageImage(
                    media_id="media-04",
                    page_ordinal=1,
                    width=640,
                    height=480,
                    transform_version=1,
                    page_revision=1,
                ),
                content_digest="a" * 64,
                decoded_digest="b" * 64,
                rotation=0,
                crop=None,
                transform_origin="uploaded",
                mirror_before_rotation=False,
            )
        ]

    def enqueue(db, scope, bid, revision, ids):
        db.add(AgentJob(family_id=scope.family_id, submission_id=bid))
        if ordering == "enqueue_rollback":
            db.flush()
            raise RuntimeError("enqueue interrupted")

    with app.state.database.session_factory() as db:
        start = LearningStart(
            occurred_at=utcnow(),
            input_text=None,
            expected_media_count=1,
            save_mode="manual_confirm",
            save_intent=False,
            input_revision=1,
            record_another_event=False,
        )
        callbacks = dict(enqueue=enqueue, snapshots=snapshots)
        upload = submit(db, context, actor, ops, "photo-init", start, **callbacks)
        assert upload.phase == "uploading"
        bid = upload.batch_id
        db.add(
            MediaObject(
                id="cloud-04",
                family_id=actor.family_id,
                submission_id=bid,
                storage_path="synthetic",
                storage_ref="a" * 64 + ".jpg",
                uploader_subject_hmac="d" * 64,
                idempotency_key="synthetic-media",
                state="claimed",
                sha256="a" * 64,
                expires_at=utcnow() + timedelta(hours=1),
                claimed_at=utcnow(),
            )
        )
        db.flush()
        db.add(
            SubmissionMedia(
                id="media-04",
                media_object_id="cloud-04",
                submission_id=bid,
                path="a" * 64 + ".jpg",
                content_type="image/jpeg",
                byte_size=10,
            )
        )
        db.commit()

        def freeze(key):
            return submit(
                db,
                context,
                actor,
                ops,
                key,
                Version(expected_revision=1),
                batch_id=bid,
                **callbacks,
            )

        committed = ordering == "freeze_first"
        if committed:
            frozen = freeze("photo-final")
            assert frozen.phase == "queued"
        elif ordering.endswith("rollback"):
            with pytest.raises(RuntimeError, match="interrupted"):
                freeze("photo-final")
        db.get(Child, actor.child_id).active = False
        db.commit()
        if committed:
            assert freeze("photo-final") == frozen
        else:
            with pytest.raises(NotFoundError):
                freeze("photo-final")
            assert not ops.lookup(db, **actor.model_dump(), operation_id="photo-final")
        with pytest.raises(NotFoundError):
            freeze("photo-new")
        assert not ops.lookup(db, **actor.model_dump(), operation_id="photo-new")
        assert reads == ([] if ordering == "archive_first" else [bid])
        assert db.scalar(select(MaterialInput.phase)) == ("queued" if committed else "uploading")
        for model in (AgentJob, MaterialPage):
            assert db.scalar(select(func.count(model.id))) == int(committed)
        assert db.scalar(select(func.count(LearningRecord.id))) == 0


def test_second_real_submission_offers_confirmed_private_identity(app, child):
    from push_kids.knowledge.education_targets import stage_target
    from push_kids.learning import education_service as learning
    from push_kids.learning.education_contracts import Reuse
    from push_kids.platform.errors import ConflictError

    from tests.integration.test_education_textbook_resolution import seed

    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child)
        first = learning.confirm_learning(
            db, ops, actor, "batch", "initial-04", _confirm_body(detail)
        ).items[0]
        scope = learning.subject_scope(db, actor, detail.subject_id)
        args = seed(db, scope, prefix="other")
        assert args["result"].resolution == "needs_definition_confirmation"
        stage_target(db, scope, **args)
        (second,) = learning.publish_aggregates(
            db,
            actor,
            input_id="otherinput",
            batch_id="otherbatch",
            revision=1,
            proposal_revision=1,
            target_ids_by_subject={detail.subject_id: ["othert"]},
        )
        db.commit()
        assert (
            second.resolution == "existing_equivalent"
            and second.canonical_id
            and len(second.candidates) == 1
        )
        assert second.lookup == detail.lookup and second.origin == detail.origin
        projected = learning.aggregate_view(
            db, actor, "otherbatch", 1, second.aggregate_id, section="resolutions"
        ).items[0]
        assert (
            projected.candidates == second.candidates
            and projected.canonical_id == second.canonical_id
        )
        assert not projected.coverage_eligible
        body = _confirm_body(second)
        with pytest.raises(ConflictError):
            learning.confirm_learning(db, ops, actor, "otherbatch", "reject-new", body)
        assert not learning.receipt_page(db, ops, actor, "otherbatch", 1).items

        def reuse(key):
            choice = body.selections[0].model_copy(
                update={"definition_decision": Reuse(action="reuse", candidate_id=key)}
            )
            return body.model_copy(update={"selections": [choice]})

        with pytest.raises(ConflictError):
            learning.confirm_learning(db, ops, actor, "otherbatch", "reject-fake", reuse("bad"))
        result = learning.confirm_learning(
            db, ops, actor, "otherbatch", "reuse-04", reuse(second.candidates[0].candidate_id)
        )
        current = result.items[0]
        assert current.knowledge_id == first.knowledge_id
        assert current.occurrence_id != first.occurrence_id
        for model in (LearningRecord, KnowledgeOccurrence):
            assert db.scalar(select(func.count(model.id))) == 2
        for model in (KnowledgeItem, ReviewItem):
            assert db.scalar(select(func.count(model.id))) == 1


@pytest.mark.parametrize("action", ["split", "cancel_remaining"])
def test_preview_does_not_mix_snapshot_and_concurrent_split(
    app, child, tmp_path, monkeypatch, action
):
    from push_kids.learning import education_service as learning
    from push_kids.persistence.models import Base, Child
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    engine = create_engine(f"sqlite:///{tmp_path}/split.db")
    try:
        with engine.connect() as conn:
            conn.exec_driver_sql("PRAGMA journal_mode=WAL")
        Base.metadata.create_all(engine)
        with (
            app.state.database.session_factory() as source,
            Session(engine) as reader,
            Session(engine) as writer,
        ):
            reader.merge(source.get(Child, child["id"]))
            reader.commit()
            ops, actor, detail = _published(reader, child, pair=True)
            if action == "cancel_remaining":
                from push_kids.learning.education_contracts import ContinueSave

                def interrupt(*args, **kwargs):
                    raise RuntimeError("before first slice")

                with monkeypatch.context() as patch:
                    patch.setattr(learning, "_commit_next", interrupt)
                    with pytest.raises(RuntimeError, match="before first slice"):
                        learning.confirm_learning(
                            writer, ops, actor, "batch", "cancel-on-read", _confirm_body(detail)
                        )
                old = learning.receipt_page(reader, ops, actor, "batch", 1)
                reader.rollback()
                page = ops.page_roots

                def after_clock(db, **kw):
                    monkeypatch.setattr(ops, "page_roots", page)
                    learning.continue_saving(
                        writer,
                        ops,
                        actor,
                        "cancel-on-read",
                        "cancel-in-other",
                        ContinueSave(
                            action="cancel_remaining",
                            prior_operation_id="cancel-on-read",
                            expected_revision=old.items[0].revision,
                        ),
                    )
                    return page(db, **kw)

                monkeypatch.setattr(ops, "page_roots", after_clock)
                assert learning.receipt_page(reader, ops, actor, "batch", 1) == old
                assert learning.read_receipt(reader, ops, actor, "cancel-on-read").remaining == 1
                reader.rollback()
                assert (
                    learning.receipt_page(reader, ops, actor, "batch", 1).items[0].state
                    == "cancelled"
                )
                assert learning.read_receipt(reader, ops, actor, "cancel-on-read").remaining == 0
                return
            original = learning.preview(reader, actor, "batch", 1)
            reader.rollback()
            snapshot = learning._snapshot

            def interleave(db, *a, **kw):
                result = snapshot(db, *a, **kw)
                if db is reader:
                    monkeypatch.setattr(learning, "_snapshot", snapshot)
                    learning.save_draft(
                        writer,
                        ops,
                        actor,
                        "batch",
                        detail.aggregate_id,
                        "split-after-read",
                        _draft_change(detail, action="split", target_ids=["t"]),
                    )
                return result

            monkeypatch.setattr(learning, "_snapshot", interleave)
            assert learning.preview(reader, actor, "batch", 1) == original
            reader.rollback()
            current = learning.preview(reader, actor, "batch", 1)
            assert (
                original.snapshot != current.snapshot
                and len(original.items) == 1
                and len(current.items) == 2
            )
    finally:
        engine.dispose()


@pytest.mark.parametrize(
    "problem", ["wrong_subject", "wrong_task", "ambiguous", "wrong_diagram_role"]
)
def test_confirmed_identity_does_not_override_changed_evidence(app, child, problem):
    from push_kids.knowledge.education_targets import stage_target
    from push_kids.learning import education_service as learning
    from push_kids.material_analysis.contracts import TextRef
    from push_kids.material_analysis.models import MaterialQuestion, MaterialSource

    from tests.integration.test_education_textbook_resolution import seed

    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child)
        learning.confirm_learning(db, ops, actor, "batch", "first-evidence", _confirm_body(detail))
        scope = learning.subject_scope(db, actor, detail.subject_id)
        args = seed(db, scope, prefix="other")
        if problem == "wrong_subject":
            from tests.integration.test_education_textbook_resolution import scope_for

            wrong = scope_for(db, child, "语文")
            db.get(MaterialQuestion, "otherrow2").subject_id = wrong.subject_id
        elif problem == "wrong_diagram_role":
            source = db.get(MaterialSource, "others1")
            ref = TextRef.model_validate_json(source.source_ref)
            source.source_ref = ref.model_copy(update={"role": "stem"}).model_dump_json()
        elif problem == "wrong_task":
            source = db.get(MaterialSource, "others2")
            ref = TextRef.model_validate_json(source.source_ref)
            source.source_ref = ref.model_copy(
                update={"quote": ref.quote[:-1], "end": ref.end - 1}
            ).model_dump_json()
        else:
            args["result"] = args["result"].model_copy(
                update={"identity_state": "ambiguous", "resolution": "ambiguous"}
            )
        db.flush()
        stage_target(db, scope, **args)
        (second,) = learning.publish_aggregates(
            db,
            actor,
            input_id="otherinput",
            batch_id="otherbatch",
            revision=1,
            proposal_revision=1,
            target_ids_by_subject={detail.subject_id: ["othert"]},
        )
        assert (
            second.canonical_id is None
            and not second.candidates
            and second.state == "needs_confirmation"
        )
        assert db.scalar(select(func.count(LearningRecord.id))) == 1


def test_auto_needs_target_completion_even_after_all_registered_members_match(app, child):
    from push_kids.learning import education_service as learning
    from push_kids.material_analysis.service import batch_snapshot

    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child, pair=True, known=True, verified=False)
        assert detail.resolution == "existing_equivalent" and detail.member_count == 2
        _, snapshot = batch_snapshot(
            db,
            actor,
            "batch",
            1,
            counts=lambda session, key: learning.batch_counts(session, actor, key),
        )
        assert snapshot.phase == "partial" and snapshot.issue == "not_checked"
        db.rollback()
        assert learning.auto_confirm(db, ops, actor, "batch", 1, 1) == []
        assert not learning.receipt_page(db, ops, actor, "batch", 1).items
        for model in (LearningRecord, ReviewItem):
            assert db.scalar(select(func.count(model.id))) == 0
