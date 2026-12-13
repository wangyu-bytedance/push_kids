"""EDU-06. Frozen DTOs, synthetic public data only."""

import hashlib
import json

import pytest
from push_kids.curriculum_progress import domain
from push_kids.knowledge.curriculum_directory_contracts import (
    BookSnapshot,
    DirectoryEntry,
    DirectoryPage,
    DirectoryScope,
)

SCOPE = DirectoryScope(
    subject="数学",
    grade=2,
    edition_id="E",
    edition_revision="R",
    volume="上册",
    catalog_revision="V1",
    publisher="测试出版社",
    edition_name="试验版",
    starting_grade=None,
)


def entry(i, chapter=1, pos=None, identity=None):
    k = identity or i
    return DirectoryEntry(
        entry_id=f"entry{i}",
        chapter_id=f"ch{chapter}",
        chapter_order=chapter,
        chapter_name=f"第{chapter}章",
        entry_order=pos or i,
        objective=f"方法{k}",
        quote=f"依据{i}",
        reference_id=f"ref{i}",
        semantic_key=f"{k:064x}",
        kind="math",
        canonical_id=f"concept{k}",
    )


def directory(rows):
    raw = json.dumps(
        [SCOPE.model_dump(), "src1", [r.model_dump() for r in rows]],
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    book = BookSnapshot(
        subject_id="math",
        preference_revision=1,
        academic_year=2026,
        term="上学期",
        option_id="a" * 64,
        book=SCOPE,
        directory_revision=hashlib.sha256(raw).hexdigest(),
    )
    pages = [
        DirectoryPage(
            scope=SCOPE,
            source_revision="src1",
            status="ok",
            items=rows[i : i + 50],
            total=len(rows),
            next_cursor=str(i + 50) if i + 50 < len(rows) else None,
        )
        for i in range(0, len(rows), 50)
    ]
    return book, pages


def test_complete_directory_requires_all_pages_and_proven_identity():
    rows = [entry(i) for i in range(1, 51)] + [entry(51, 2, 1)]
    book, pages = directory(rows)
    proof, actual = domain.verify_directory(book, pages)
    assert actual == tuple(rows)
    assert (proof.page_count, proof.total, proof.chapter_count, proof.complete) == (2, 51, 2, True)
    assert proof.directory_revision == book.directory_revision
    with pytest.raises(domain.DirectoryFailure, match="incomplete_pages"):
        domain.verify_directory(book, pages[:1])


@pytest.mark.parametrize(
    ("failure", "reason"),
    [
        ("wrong_book", "wrong_edition"),
        ("total", "source_changed"),
        ("switch", "source_changed"),
        ("missing", "chapter_missing"),
        ("gap", "chapter_missing"),
        ("duplicate", "invalid_evidence"),
        ("unknown", "invalid_evidence"),
        ("next", "incomplete_pages"),
        ("partial", "partial"),
        ("lookup_unavailable", "lookup_unavailable"),
        ("no_reference_match", "no_reference_match"),
        ("lookup_budget_exhausted", "lookup_budget_exhausted"),
    ],
)
def test_incomplete_or_unreliable_source_never_yields_proof(failure, reason):
    book, pages = directory([entry(i) for i in range(1, 52)])
    row = pages[-1].items[0]
    change = {
        "wrong_book": {"scope": SCOPE.model_copy(update={"grade": 1})},
        "total": {"total": 52},
        "switch": {"source_revision": "src2"},
        "missing": {"items": [entry(51, 3, 1)]},
        "gap": {"items": [entry(51, 1, 52)]},
        "duplicate": {"items": [entry(1, 1, 51)]},
        "unknown": {"items": [row.model_copy(update={"semantic_key": None})]},
        "next": {"next_cursor": "again"},
    }.get(failure, {"status": failure})
    pages[-1] = pages[-1].model_copy(update=change)
    with pytest.raises(domain.DirectoryFailure, match=reason):
        domain.verify_directory(book, pages)


def test_repeated_cursor_and_maximum_directory_budget():
    book, pages = directory([entry(i) for i in range(1, 2001)])
    proof, _ = domain.verify_directory(book, pages)
    assert proof.total == 2000 and proof.page_count == 40
    pages[1] = pages[1].model_copy(update={"next_cursor": pages[0].next_cursor})
    with pytest.raises(domain.DirectoryFailure, match="invalid_evidence"):
        domain.verify_directory(book, pages)


def test_farthest_direct_evidence_adjustment_and_withdrawal_do_not_confirm_learning():
    from push_kids.curriculum_progress.contracts import ProgressChange
    from push_kids.knowledge.curriculum_directory_contracts import ResolveRequest, ResolveResult

    rows = [entry(i, i, 1) for i in range(1, 7)]
    book, pages = directory(rows)
    _, verified = domain.verify_directory(book, pages)
    data = {"batch_id": "batch", "revision": 1}
    targets, results = [], []
    for i in [4, 2, 6]:
        row = rows[i - 1]
        target = {"target_id": f"t{i}", "question_ids": [f"q{i}"]}
        targets.append(
            {
                **target,
                **data,
                "subject_id": "math",
                "kind": "math",
                "object": "方法",
                "action": "辨识",
                "conditions": [],
                "goal": row.objective,
                "boundary": "本题",
                "focus": [],
                "source_ids": [f"s{i}"],
                "content_id": f"content{i}",
            }
        )
        cite = {
            "reference_id": row.reference_id,
            "entry_id": row.entry_id,
            "directory_revision": book.directory_revision,
            "quote": row.quote,
            "objective": row.objective,
        }
        results.append(
            {
                **target,
                "canonical_id": row.canonical_id,
                "candidates": [],
                "resolution": "existing_equivalent",
                "identity_state": "equivalent",
                "coverage_eligible": i != 6,
                "stage": "align",
                "origin": {
                    "kind": "textbook_verified" if i != 6 else "ai_personal",
                    "lookup": "verified" if i != 6 else "not_requested",
                    "citations": [cite] if i != 6 else [],
                    "reason": None,
                    "difference": None,
                    "reason_code": None,
                },
            }
        )
    request = ResolveRequest.model_validate({**data, "targets": targets, "book": book})
    resolved = ResolveResult.model_validate({**data, "items": results})
    initial = domain.propose("p", book, verified, request, resolved, 0)
    assert initial.proposed_chapter_id == "ch4" and initial.source_target_id == "t4"
    assert initial.confirmed_chapter_id is None
    other = resolved.items[-1]
    conflict = other.model_copy(
        update={"origin": other.origin.model_copy(update={"reason_code": "scope_conflict"})}
    )
    mixed = resolved.model_copy(update={"items": [conflict, *resolved.items[:-1]]})
    assert domain.propose("p", book, verified, request, mixed, 0) == initial
    confirm = ProgressChange(expected_revision=1, change={"action": "confirm", "chapter_id": "ch5"})
    current = domain.decide(initial, confirm, {r.chapter_id for r in rows})
    assert current.confirmed_chapter_id == "ch5" and current.coverage_revision == 0
    with pytest.raises(domain.StaleRevision):
        domain.decide(current, confirm, {"ch5"})
    withdraw = ProgressChange(expected_revision=2, change={"action": "withdraw"})
    assert domain.decide(current, withdraw, set()).confirmed_chapter_id is None
    results[0]["origin"]["citations"][0]["reference_id"] = "other"
    tampered = ResolveResult.model_validate({**data, "items": results})
    with pytest.raises(domain.DirectoryFailure, match="invalid_evidence"):
        domain.propose("p", book, verified, request, tampered, 0)


@pytest.fixture
def progress_db(app, client):
    from push_kids.knowledge.identity_models import KnowledgeConceptDefinition
    from push_kids.persistence.models import Child, Subject

    with app.state.database.session_factory() as db:
        db.add_all(
            [
                Child(id=c, family_id=f, name="合成", daily_budget_minutes=10)
                for c, f in (("c", "f"), ("other", "f"), ("separate", "g"))
            ]
        )
        db.flush()
        db.add(Subject(id="math", family_id="f", child_id="c", name="数学", kind="learning"))
        db.add_all(
            [
                KnowledgeConceptDefinition(
                    id=f"concept{i}",
                    scope_key="public",
                    subject_name="数学",
                    target_kind="math",
                    concept_code=f"test{i}",
                    definition_signature=f"{i:064x}",
                    structured_identity_json="{}",
                    name=f"方法{i}",
                    source_kind="textbook_verified",
                    source_reference=f"ref{i}",
                    catalog_revision="V1",
                )
                for i in range(1, 127)
            ]
        )
        db.commit()
        yield db


def setup_progress(db, monkeypatch, *, reconciled=False, publish=True):
    from push_kids.bootstrap.education_selection import SelectionSigner
    from push_kids.curriculum_progress.contracts import ProgressChange
    from push_kids.curriculum_progress.service import ProgressService
    from push_kids.knowledge.curriculum_directory_contracts import ResolveRequest, ResolveResult
    from push_kids.learning.education_contracts import CoverageResult
    from push_kids.persistence.education_operations import Operations
    from push_kids.platform.config import Settings
    from push_kids.platform.context import RequestContext
    from push_kids.platform.time import utcnow

    rows = (
        [entry(i) for i in range(1, 52)]
        + [entry(i, 2, i - 51) for i in range(52, 104)]
        + [entry(104, 2, 53, identity=2), entry(105, 3, 1)]
    )
    if reconciled:
        from push_kids.knowledge.identity import education_signature
        from push_kids.knowledge.identity_models import DefinitionMap, KnowledgeConceptDefinition
        from push_kids.learning.education_models import CoverageClock

        rows = (
            [entry(i) for i in range(1, 52)]
            + [entry(i, 2, i - 51) for i in range(52, 125)]
            + [entry(125, 2, 74, identity=2), entry(126, 3, 1)]
        )
        for row in rows[:124]:
            concept = db.get(KnowledgeConceptDefinition, row.canonical_id)
            signature = education_signature("public", row.semantic_key)
            concept.definition_signature = signature
            db.add(
                DefinitionMap(
                    scope_key="public",
                    subject_name="数学",
                    signature_version=2,
                    semantic_key=row.semantic_key,
                    concept_id=concept.id,
                    original_signature=signature,
                    reviewed=True,
                )
            )
        db.add(
            CoverageClock(
                family_id="f", child_id="c", subject_id="math", revision=7, reconciled=True
            )
        )
        db.commit()
    book, pages = directory(rows)
    state = dict(book=book, revision=7, binding="input-1", now=utcnow(), calls=[])
    monkeypatch.setattr("push_kids.curriculum_progress.service.utcnow", lambda: state["now"])

    def current(session, actor, subject):
        assert (actor.family_id, actor.child_id, subject) == ("f", "c", "math")
        if reconciled:
            from sqlalchemy import select

            state["revision"] = session.scalar(
                select(CoverageClock.revision).where(
                    CoverageClock.family_id == actor.family_id,
                    CoverageClock.child_id == actor.child_id,
                    CoverageClock.subject_id == subject,
                )
            )
        return state["book"], state["binding"], state["revision"]

    def coverage(actor, request):
        state["calls"].append(len(request.semantic_keys))
        if reconciled:
            from push_kids.learning.backfill_commands import BackfillCommands

            return BackfillCommands(db, operations=registry).coverage(actor, request)
        return CoverageResult.model_validate(
            {
                "coverage_revision": state["revision"],
                "items": [
                    {
                        "semantic_key": key,
                        "state": {1: "covered", 3: "legacy_unknown"}.get(int(key, 16), "missing"),
                    }
                    for key in request.semantic_keys
                ],
            }
        )

    def names(actor, subject, ids):
        return {k: "名称" + k for k in ids}

    registry = Operations(
        {"decideProgress", "selectBackfill", "cancelSelection", "confirmBackfill"}
    )
    signer = SelectionSigner(
        Settings(
            _env_file=None,
            PUSH_KIDS_EDUCATION_SELECTION_KEYS=json.dumps(
                {"active": "test", "keys": {"test": "b" * 64}}
            ),
        )
    )
    svc = ProgressService(
        db,
        RequestContext("f", None, None, None),
        "c",
        current=current,
        coverage=coverage,
        names=names,
        operations=registry,
        signer=signer,
    )
    if not publish:
        return svc, None, state
    data = {"batch_id": "batch", "revision": 1}
    request = ResolveRequest.model_validate(
        {
            **data,
            "book": book,
            "targets": [
                {
                    **data,
                    "target_id": "t1",
                    "question_ids": ["q1"],
                    "subject_id": "math",
                    "kind": "math",
                    "object": "方法",
                    "action": "计算",
                    "conditions": [],
                    "goal": "目标",
                    "boundary": "范围",
                    "focus": [],
                    "source_ids": ["s1"],
                    "content_id": "content1",
                }
            ],
        }
    )
    result = ResolveResult.model_validate(
        {
            **data,
            "items": [
                {
                    "target_id": "t1",
                    "question_ids": ["q1"],
                    "resolution": "ambiguous",
                    "identity_state": "ambiguous",
                    "coverage_eligible": False,
                    "stage": None,
                    "canonical_id": None,
                    "candidates": [],
                    "origin": {
                        "kind": "ai_personal",
                        "lookup": "not_requested",
                        "citations": [],
                        "reason": None,
                        "difference": None,
                        "reason_code": None,
                    },
                }
            ],
        }
    )
    state.update(request=request, result=result, pages=pages)
    initial = svc.publish(request, result, pages)
    pid = initial.progress_id
    db.commit()
    with pytest.raises(domain.SelectionConflict):
        svc.candidates(pid, 1)
    db.rollback()
    change = ProgressChange(expected_revision=1, change={"action": "confirm", "chapter_id": "ch3"})
    saved = svc.decide(pid, "decision-1", change)
    db.commit()
    assert saved == svc.decide(pid, "decision-1", change)
    db.commit()
    assert state["calls"] == [100, 24 if reconciled else 3]
    return svc, pid, state


def test_pages_and_chapter_selection_bind_complete_scope(progress_db, monkeypatch):
    from push_kids.curriculum_progress.contracts import CurrentSelection, Select
    from push_kids.curriculum_progress.models import Selection, SelectionItem
    from push_kids.curriculum_progress.service import InvalidCursor
    from push_kids.persistence.models import KnowledgeOccurrence, LearningRecord, ReviewItem
    from push_kids.platform.errors import GoneError
    from sqlalchemy import func, select

    db = progress_db
    svc, pid, state = setup_progress(db, monkeypatch)
    first = svc.candidates(pid, 2)
    assert len(first.items) == 20 and first.eligible_count == 101
    assert first.items[0].canonical_id == "concept2"
    assert first.items[1].coverage == "legacy_unknown"
    ids = []
    cursor = None
    for expected in [50, 50, 2]:
        page = svc.candidates(pid, 2, limit=50, cursor=cursor)
        assert len(page.items) == expected
        ids.extend(c.canonical_id for c in page.items)
        cursor = page.next_cursor
    assert cursor is None and ids == [f"concept{i}" for i in range(2, 104)]
    with pytest.raises(InvalidCursor):
        svc.candidates(pid, 2, cursor=first.next_cursor, chapter_id="ch2")
    chapter = svc.candidates(pid, 2, chapter_id="ch2")
    assert chapter.eligible_count == 53
    by_chapter = Select(
        expected_revision=2,
        snapshot=chapter.snapshot,
        scope={"mode": "chapter", "chapter_id": "ch2"},
    )
    assert svc.select(pid, "select-chapter", by_chapter).count == 53
    db.commit()
    all_items = Select(expected_revision=2, snapshot=first.snapshot, scope={"mode": "all"})
    receipt = svc.select(pid, "select-all", all_items)
    db.commit()
    assert (receipt.count, receipt.next_count) == (101, 100)
    assert svc.select(pid, "select-all", all_items) == receipt
    assert db.scalar(select(func.count(SelectionItem.id))) == 154
    assert db.scalar(select(func.count(Selection.id))) == 2
    assert state["calls"] == [100, 3]
    cancel = CurrentSelection(expected_revision=1, selection_token=receipt.selection_token)
    closed = svc.cancel(pid, "cancel-01", cancel)
    assert closed.cancelled and closed.revision == receipt.revision
    db.commit()
    assert svc.cancel(pid, "cancel-01", cancel) == closed
    with pytest.raises(GoneError):
        svc.select(pid, "select-all", all_items)
    for model in LearningRecord, KnowledgeOccurrence, ReviewItem:
        assert db.scalar(select(func.count(model.id))) == 0


def test_stale_unauthorized_and_unknown_candidates_fail_closed(progress_db, monkeypatch):
    from dataclasses import replace

    from push_kids.curriculum_progress.contracts import Select
    from push_kids.curriculum_progress.models import Selection
    from push_kids.platform.errors import ForbiddenError, NotFoundError
    from sqlalchemy import select

    db = progress_db
    svc, pid, state = setup_progress(db, monkeypatch)
    page = svc.candidates(pid, 2)
    for candidate in [page.items[1].candidate_id, "nonexistent"]:
        select_one = Select(
            expected_revision=2,
            snapshot=page.snapshot,
            scope={"mode": "items", "candidate_ids": [candidate]},
        )
        with pytest.raises(domain.SelectionConflict):
            svc.select(pid, "choose-invalid", select_one)
        db.rollback()
    body = Select(expected_revision=2, snapshot=page.snapshot, scope={"mode": "all"})
    old_actor = svc.actor
    svc.actor = old_actor.model_copy(update={"child_id": "other"})
    with pytest.raises(NotFoundError):
        svc.select(pid, "choose-other", body)
    svc.actor = old_actor
    svc.context = replace(svc.context, role="viewer")
    with pytest.raises(ForbiddenError):
        svc.select(pid, "choose-viewer", body)
    svc.context = replace(svc.context, role="manager")
    for field, value in [
        ("revision", 8),
        ("binding", "input-2"),
        ("book", state["book"].model_copy(update={"preference_revision": 2})),
    ]:
        old = state[field]
        state[field] = value
        with pytest.raises(domain.StaleRevision):
            svc.select(pid, "choose-stale", body)
        db.rollback()
        state[field] = old
    assert db.scalar(select(Selection.id)) is None


def test_one_hundred_then_only_the_original_remainder(progress_db, monkeypatch):
    from datetime import timedelta

    from push_kids.curriculum_progress.contracts import BackfillConfirm, Select
    from push_kids.curriculum_progress.models import Selection
    from push_kids.curriculum_progress.service import BackfillSelection
    from push_kids.learning.education_contracts import ChunkResult, SaveLine
    from push_kids.platform.errors import GoneError
    from sqlalchemy import select

    db = progress_db
    svc, pid, state = setup_progress(db, monkeypatch)
    page = svc.candidates(pid, 2)
    receipt = svc.select(
        pid,
        "choose-one",
        Select(expected_revision=2, snapshot=page.snapshot, scope={"mode": "all"}),
    )
    db.commit()

    def confirm(r):
        return BackfillConfirm(
            expected_revision=r.revision,
            selection_token=r.selection_token,
            range_digest=r.range_digest,
            confirmed_learned=True,
            occurred_at=state["now"] - timedelta(days=65),
            expected_progress_revision=2,
        )

    original = confirm(receipt)
    callback = BackfillSelection(svc, pid, "confirm-one", original)
    selected = []
    for i in range(1, 6):
        chunk = callback.chunk(i)
        assert len(chunk.entries) == 20 and chunk.review_opt_in is False
        assert chunk.occurred_at == original.occurred_at
        assert chunk.coverage_revision == i + 6
        callback.lock(db, svc.actor, chunk)
        op = svc._claim(pid, "confirm-one", "confirmBackfill", "confirm", callback.payload)
        callback.validate(db, svc.actor, chunk)
        selected.extend(e.canonical_id for e in chunk.entries)
        simulated = ChunkResult(
            coverage_revision=i + 7,
            items=[
                SaveLine(
                    item_id=e.candidate_id,
                    state="accepted",
                    issue=None,
                    commit_id=f"commit{i}",
                    record_id=f"record{i}",
                    knowledge_id=e.canonical_id,
                    occurrence_id=f"occur{j}",
                    review_id=None,
                )
                for j, e in enumerate(chunk.entries)
            ],
        )
        callback.advance(db, svc.actor, chunk, simulated, operation_row_id=op.row_id)
        assert callback.remaining == 100 - 20 * i
        if i < 5:
            assert callback.next_selection is None
        db.commit()
        state["revision"] += 1
    assert len(set(selected)) == 100 and "concept103" not in selected
    assert db.scalar(select(Selection.state).where(Selection.revision == 1)) == "consumed"
    remainder = callback.next_selection
    assert (remainder.count, remainder.next_count, remainder.coverage_revision) == (1, 1, 12)
    assert remainder.selection_token != receipt.selection_token
    tail = BackfillSelection(svc, pid, "confirm-two", confirm(remainder))
    last = tail.chunk(1)
    assert [e.canonical_id for e in last.entries] == ["concept103"]
    tail.lock(db, svc.actor, last)
    tail.validate(db, svc.actor, last)
    stale = BackfillSelection(svc, pid, "new-operation", original)
    first = stale.chunk(1)
    stale.lock(db, svc.actor, first)
    with pytest.raises(domain.SelectionConflict):
        stale.validate(db, svc.actor, first)
    state["revision"] += 1
    with pytest.raises(domain.StaleRevision):
        tail.validate(db, svc.actor, last)
    state["revision"] -= 1
    state["now"] = remainder.expires_at
    with pytest.raises(GoneError):
        tail.validate(db, svc.actor, last)


def test_synthetic_directory_uses_real_closed_public_port():
    from push_kids.agent_processing.curriculum_kebiao import KebiaoDirectory
    from push_kids.curriculum_progress.service import read_directory

    rows = [entry(i) for i in range(1, 52)]
    expression = "比较 a<b，c>d、a<b>c、a < b，c > d、2<3、2 < 3 和 2＜3"
    rows[-1] = rows[-1].model_copy(update={"quote": expression, "objective": expression})
    book, pages = directory(rows)
    with pytest.raises(domain.DirectoryFailure, match="lookup_unavailable"):
        read_directory(KebiaoDirectory(), book)
    proof, items = domain.verify_directory(book, pages)
    assert read_directory(KebiaoDirectory(proof, items), book) == (proof, items)
    assert items[-1].quote == items[-1].objective == expression


def test_exact_exclusion_freezes_only_the_verified_remainder(progress_db, monkeypatch):
    from push_kids.curriculum_progress.contracts import Select03

    svc, pid, _ = setup_progress(progress_db, monkeypatch, reconciled=True)
    page = svc.candidates(pid, 2)
    assert page.eligible_count == 124
    excluded = page.items[1].candidate_id
    request = Select03(
        expected_revision=2,
        snapshot=page.snapshot,
        scope={"mode": "all_except", "excluded_candidate_ids": [excluded]},
    )
    selected = svc.select(pid, "choose-123", request)
    assert (selected.count, selected.next_count) == (123, 100)

    from datetime import timedelta

    from push_kids.curriculum_progress.contracts import BackfillConfirm
    from push_kids.curriculum_progress.models import Selection, SelectionItem
    from push_kids.curriculum_progress.service import BackfillSelection
    from push_kids.learning.backfill_commands import BackfillCommands
    from push_kids.persistence.models import (
        KnowledgeOccurrence,
        LearningRecord,
        ReviewFeedback,
        ReviewItem,
    )
    from push_kids.platform.time import local_date, utcnow
    from sqlalchemy import func, select

    db = progress_db
    db.commit()
    when = utcnow() - timedelta(days=65)

    def submit(choice, key, opt=False):
        body = BackfillConfirm(
            expected_revision=choice.revision,
            expected_progress_revision=2,
            selection_token=choice.selection_token,
            range_digest=choice.range_digest,
            confirmed_learned=True,
            occurred_at=when,
            **({"review_opt_in": True} if opt else {}),
        )
        return BackfillSelection(svc, pid, key, body).confirm()

    original = BackfillCommands.commit_backfill

    def interrupted(self, actor, chunk):
        if chunk.chunk == 2:
            raise RuntimeError("synthetic interruption")
        return original(self, actor, chunk)

    with monkeypatch.context() as patch:
        patch.setattr(BackfillCommands, "commit_backfill", interrupted)
        with pytest.raises(RuntimeError, match="synthetic interruption"):
            submit(selected, "confirm-123")
    db.rollback()

    def count(model):
        return db.scalar(select(func.count(model.id)))

    assert count(KnowledgeOccurrence) == 20 and count(Selection) == 1
    receipt = submit(selected, "confirm-123")
    assert receipt.state == "committed" and len(receipt.items) == 100 and receipt.remaining == 23
    assert receipt.next_selection.count == 23 and receipt.next_selection.next_count == 23
    assert submit(selected, "confirm-123") == receipt
    from push_kids.platform.errors import ConflictError

    with pytest.raises(ConflictError):
        submit(selected, "confirm-123", True)
    db.rollback()
    with monkeypatch.context() as patch:

        def changed(*args):
            raise AssertionError("receipt replay must not require the current textbook")

        patch.setattr(svc, "current", changed)
        assert submit(selected, "confirm-123") == receipt
    assert count(Selection) == 2 and count(ReviewItem) == 0
    assert svc.candidates(pid, 2).eligible_count == 24
    assert db.scalar(select(SelectionItem.id).where(SelectionItem.candidate_id == excluded)) is None
    final = submit(receipt.next_selection, "confirm-23", True)
    assert final.state == "committed" and len(final.items) == 23 and final.remaining == 0
    assert len({line.item_id for line in receipt.items + final.items}) == 123
    assert all(line.item_id != excluded for line in receipt.items + final.items)
    assert submit(selected, "confirm-123").next_selection is None
    assert submit(receipt.next_selection, "confirm-23", True) == final
    assert svc.candidates(pid, 2).eligible_count == 1
    assert [c.missing_count for c in svc.chapters(pid, 2).items] == [1, 1, None]
    assert (
        count(KnowledgeOccurrence) == 123 and count(ReviewItem) == 23 and count(ReviewFeedback) == 0
    )
    assert set(db.scalars(select(ReviewItem.due_date))) == {local_date()}
    assert all(
        r.occurred_at == when < r.created_at and r.source == "parent_textbook_backfill"
        for r in db.scalars(select(LearningRecord))
    )


def test_exclusion_boundaries_scope_and_sorting(progress_db, monkeypatch):
    from push_kids.curriculum_progress.contracts import Select03
    from push_kids.curriculum_progress.models import Selection, SelectionItem
    from push_kids.curriculum_progress.service import InvalidRequest
    from push_kids.platform.errors import NotFoundError
    from pydantic import ValidationError
    from sqlalchemy import select

    db = progress_db
    svc, pid, _ = setup_progress(db, monkeypatch, reconciled=True)

    def candidates(chapter):
        cursor = None
        ids = []
        while True:
            page = svc.candidates(pid, 2, chapter_id=chapter, limit=50, cursor=cursor)
            ids.extend(item.candidate_id for item in page.items)
            cursor = page.next_cursor
            if cursor is None:
                return page.snapshot, ids

    whole, ids = candidates(None)
    section, chapter = candidates("ch2")
    assert len(chapter) == 74 and len(ids) == 124

    def selection(excluded, *, single=False):
        scope = dict(mode="all_except", excluded_candidate_ids=excluded)
        if single:
            scope.update(mode="chapter_except", chapter_id="ch2")
        return Select03(expected_revision=2, snapshot=section if single else whole, scope=scope)

    for invalid in [[], ids[:101], [ids[0], ids[0]]]:
        with pytest.raises(ValidationError):
            selection(invalid)
    for invalid, error in [
        ([ids[0]], InvalidRequest),
        (chapter, InvalidRequest),
        (["unknown"], NotFoundError),
    ]:
        with pytest.raises(error):
            svc.select(pid, "reject-scope", selection(invalid, single=True))
        db.rollback()
        assert db.scalar(select(Selection.id)) is None
    for n, excluded in enumerate(([ids[0]], [ids[63]], [ids[-1]], ids[:100])):
        key = f"except-{n}-test"
        receipt = svc.select(pid, key, selection(excluded))
        db.commit()
        assert receipt.count == 124 - len(excluded)
        assert receipt == svc.select(pid, key, selection(excluded[::-1]))
        assert receipt.range_digest == domain.digest(
            [
                whole,
                {
                    "mode": "all_except",
                    "chapter_id": None,
                    "excluded_candidate_ids": sorted(excluded),
                },
                [(cid, f"{index:064x}") for index, cid in enumerate(ids, 1) if cid not in excluded],
            ]
        )
    receipt = svc.select(pid, "except-chapter", selection([chapter[-1]], single=True))
    assert receipt.count == 73
    assert (
        db.scalar(select(SelectionItem.id).where(SelectionItem.candidate_id == chapter[-1])) is None
    )


def test_router_dual_capability_budgets_and_disabled_corrections(progress_db, monkeypatch):
    from fastapi import FastAPI
    from fastapi.responses import JSONResponse
    from fastapi.testclient import TestClient
    from push_kids.curriculum_progress.router import build_router
    from push_kids.curriculum_progress.service import ProgressService
    from push_kids.platform.context import request_context
    from push_kids.platform.dependencies import get_db
    from push_kids.platform.errors import AppError

    db = progress_db
    svc, pid, state = setup_progress(db, monkeypatch)
    api = FastAPI()
    api.dependency_overrides[request_context] = lambda: svc.context
    api.dependency_overrides[get_db] = lambda: db

    @api.exception_handler(AppError)
    async def handle(request, err):
        return JSONResponse({"code": err.code}, status_code=err.status_code)

    def factory(db, ctx, child, ops):
        return ProgressService(
            db,
            ctx,
            child,
            current=svc.current,
            coverage=svc.coverage,
            names=svc.names,
            operations=ops,
            signer=svc.signer,
        )

    api.include_router(
        build_router(
            enabled=lambda req: True,
            registry=svc.operations,
            factory=factory,
            enabled03=lambda req: state.get("v3", False),
            books=lambda svc: {"math": (state["book"], state["binding"], state["revision"])},
        ),
        prefix="/api/v1",
    )
    with TestClient(api, raise_server_exceptions=False) as client:
        base = "/api/v1/children/c/education/progress"
        path = f"{base}/{pid}"
        assert client.get(base).status_code == 409
        client.headers.update(
            {"X-Client-Capabilities": "education-2", "Idempotency-Key": "http-select-1"}
        )
        preview = client.get(base)
        assert preview.json()["data"]["items"][0]["confirmed_chapter_id"] == "ch3"
        assert preview.headers["cache-control"] == "no-store"
        chapters = client.get(path + "/chapters", params={"revision": 2, "limit": 1}).json()["data"]
        assert chapters["items"][0]["missing_count"] == 49
        second = client.get(
            path + "/chapters",
            params={"revision": 2, "limit": 1, "cursor": chapters["next_cursor"]},
        )
        assert second.json()["data"]["items"][0]["chapter_id"] == "ch2"
        response = client.get(path + "/candidates?revision=2")
        assert response.status_code == 200 and len(response.content) <= 65536
        data = response.json()["data"]
        assert data["eligible_count"] == 101
        route = path + "/selections"
        payload = {
            "expected_revision": 2,
            "snapshot": data["snapshot"],
            "scope": {
                "mode": "all_except",
                "excluded_candidate_ids": [data["items"][0]["candidate_id"]],
            },
        }
        assert client.get(path + "/candidates?revision=2&revision=2").status_code == 422
        assert client.get(path + "/candidates?revision=2&offset=1").status_code == 422
        assert client.post(route, content='{"a":1,"a":2}').status_code == 422
        assert client.post(route, content="x" * 65537).status_code == 413
        assert client.post(route, json=payload).status_code == 422
        client.headers.update({"X-Client-Capabilities": "education-2,education-2.1"})
        assert client.post(route, json=payload).status_code == 422
        state["v3"] = True
        chosen = client.post(route, json=payload)
        assert chosen.status_code == 201 and chosen.json()["data"]["count"] == 100
        assert client.post(route, json=payload).content == chosen.content
        from push_kids.curriculum_progress.contracts import BackfillConfirm
        from push_kids.curriculum_progress.service import BackfillSelection
        from push_kids.persistence.models import LearningRecord
        from sqlalchemy import select

        client.headers.update({"Idempotency-Key": "confirm-offset"})
        selected = chosen.json()["data"]
        confirm = dict(
            confirmed_learned=True,
            expected_revision=1,
            expected_progress_revision=2,
            selection_token=selected["selection_token"],
            range_digest=selected["range_digest"],
        )
        for stamp in ("0001-01-01T00:00:00+08:00", "9999-12-31T23:59:59-01:00"):
            invalid = client.post(path + "/confirm", json={**confirm, "occurred_at": stamp})
            assert invalid.status_code == 422 and invalid.json()["code"] == "invalid_input"
        assert db.scalar(select(LearningRecord.id)) is None
        ordinary = BackfillConfirm(**confirm, occurred_at="2026-03-01T01:02:03+08:00")
        action = BackfillSelection(svc, pid, "confirm-offset", ordinary)
        assert action.payload["occurred_at"] == "2026-02-28T17:02:03Z"
        client.headers.update({"Idempotency-Key": "http-cancel-1"})
        cancelled = client.post(
            route + "/cancel",
            json={
                "expected_revision": 1,
                "selection_token": chosen.json()["data"]["selection_token"],
            },
        )
        assert cancelled.json()["data"] == {"cancelled": True, "revision": 1}
        assert client.post(path + "/corrections", json={}).status_code == 409
        assert (
            client.get(
                base.replace("/c/", "/other/") + "/" + pid + "/candidates?revision=2"
            ).status_code
            == 404
        )


def test_two_parents_confirming_same_identity_serialize(tmp_path, progress_db, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from push_kids.curriculum_progress.contracts import BackfillConfirm, Select
    from push_kids.curriculum_progress.service import BackfillSelection, ProgressService
    from push_kids.persistence.models import (
        Family,
        FamilyMember,
        KnowledgeOccurrence,
        WeChatActorBinding,
    )
    from push_kids.platform.config import Settings
    from push_kids.platform.context import RequestContext
    from push_kids.platform.database import Database
    from push_kids.platform.errors import ConflictError, NotFoundError
    from sqlalchemy import func, select

    db = progress_db
    template, pid, state = setup_progress(db, monkeypatch, reconciled=True)
    db.add(Family(id="f", display_name="测试家庭"))
    members = ["parent-a", "parent-b"]
    for member in members:
        db.add(
            WeChatActorBinding(
                id="bind-" + member, app_id="test", family_id="f", subject_hmac=member
            )
        )
    db.flush()
    for member in members:
        db.add(
            FamilyMember(
                id=member,
                family_id="f",
                actor_binding_id="bind-" + member,
                active_actor_binding_id="bind-" + member,
                role="editor",
                relationship_label="家长",
            )
        )
    db.commit()

    def actor(session, member):
        return ProgressService(
            session,
            RequestContext("f", member, "test", None, "bind-" + member, member, "editor"),
            "c",
            current=template.current,
            coverage=template.coverage,
            names=template.names,
            operations=template.operations,
            signer=template.signer,
        )

    page = template.candidates(pid, 2)
    choice = Select(
        expected_revision=2,
        snapshot=page.snapshot,
        scope={"mode": "items", "candidate_ids": [page.items[2].candidate_id]},
    )
    requests = {}
    for member in members:
        chosen = actor(db, member).select(pid, "choose-" + member, choice)
        db.commit()
        requests[member] = BackfillConfirm(
            expected_revision=1,
            expected_progress_revision=2,
            confirmed_learned=True,
            occurred_at=state["now"],
            range_digest=chosen.range_digest,
            selection_token=chosen.selection_token,
        )
    with pytest.raises(NotFoundError):
        BackfillSelection(
            actor(db, members[0]), pid, "wrong-parent", requests[members[1]]
        ).confirm()
    db.rollback()
    filedb = Database(
        Settings(
            _env_file=None,
            PUSH_KIDS_ENV="test",
            PUSH_KIDS_DATABASE_URL="sqlite:///" + str(tmp_path / "race.sqlite"),
        )
    )
    with filedb.engine.connect() as connection:
        db.connection().connection.driver_connection.backup(connection.connection.driver_connection)
    gate = Barrier(2, timeout=10)

    def confirm(member):
        with filedb.session_factory() as session:
            action = BackfillSelection(
                actor(session, member), pid, "confirm-" + member, requests[member]
            )
            gate.wait()
            try:
                return action.confirm().state
            except ConflictError as error:
                return error.code

    try:
        with ThreadPoolExecutor(2) as pool:
            assert sorted(pool.map(confirm, members)) == ["committed", "stale_revision"]
        with filedb.session_factory() as session:
            assert session.scalar(select(func.count(KnowledgeOccurrence.id))) == 1
    finally:
        filedb.engine.dispose()


def test_candidate_queries_bounded_and_indexed(progress_db, monkeypatch):
    from push_kids.material_analysis.contracts import encode_success
    from sqlalchemy import event

    db = progress_db
    svc, pid, _ = setup_progress(db, monkeypatch)
    engine = db.get_bind()
    queries = []

    def collect(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().upper().startswith("SELECT"):
            queries.append((statement, parameters))

    event.listen(engine, "before_cursor_execute", collect)
    try:
        for limit in [1, 20, 50]:
            queries.clear()
            first = svc.candidates(pid, 2, limit=limit)
            assert len(queries) <= 8 and len(encode_success(first)) <= 65536
            queries.clear()
            second = svc.candidates(pid, 2, limit=limit, cursor=first.next_cursor)
            assert len(queries) <= 8 and len(encode_success(second)) <= 65536
            assert set(c.candidate_id for c in first.items).isdisjoint(
                c.candidate_id for c in second.items
            )
        statement, parameters = queries[-1]
        plan = " ".join(
            r[-1]
            for r in db.connection().exec_driver_sql("EXPLAIN QUERY PLAN " + statement, parameters)
        )
        assert "ix_edu_candidate_page" in plan and "ix_edu_candidate_identity" in plan
    finally:
        event.remove(engine, "before_cursor_execute", collect)


def test_all_covered_and_first_chapter_have_different_proofs(progress_db, monkeypatch):
    from push_kids.curriculum_progress.contracts import ProgressChange
    from push_kids.learning.education_contracts import CoverageResult
    from push_kids.persistence.models import LearningRecord
    from sqlalchemy import select

    db = progress_db
    svc, pid, state = setup_progress(db, monkeypatch)

    def covered(actor, request):
        return CoverageResult(
            coverage_revision=state["revision"],
            items=[{"semantic_key": k, "state": "covered"} for k in request.semantic_keys],
        )

    svc.coverage = covered

    def decide(revision, chapter):
        result = svc.decide(
            pid,
            f"decide-{revision}",
            ProgressChange(
                expected_revision=revision, change={"action": "confirm", "chapter_id": chapter}
            ),
        )
        db.commit()
        return result.revision

    rev = decide(2, "ch2")
    page = svc.candidates(pid, rev)
    assert page.complete and page.items == [] and page.eligible_count == 0
    assert svc.chapters(pid, rev).items[0].missing_count == 0
    state["revision"] += 1
    with pytest.raises(domain.StaleRevision):
        svc.candidates(pid, rev)
    rev = decide(rev, "ch1")
    page = svc.candidates(pid, rev)
    assert page.complete and page.items == [] and page.eligible_count == 0
    assert db.scalar(select(LearningRecord.id)) is None


def test_same_directory_in_different_term_cannot_borrow_book(progress_db, monkeypatch):
    from push_kids.curriculum_progress.contracts import BackfillConfirm, ProgressChange, Select
    from push_kids.curriculum_progress.models import Directory, ProgressRow
    from push_kids.curriculum_progress.service import BackfillSelection
    from push_kids.persistence.models import KnowledgeOccurrence
    from sqlalchemy import func, select

    db = progress_db
    svc, pid, state = setup_progress(db, monkeypatch, reconciled=True)
    original = state["book"]

    def prepare(progress, key):
        page = svc.candidates(progress, 2)
        picked = svc.select(
            progress,
            "choose-" + key,
            Select(
                expected_revision=2,
                snapshot=page.snapshot,
                scope={"mode": "items", "candidate_ids": [page.items[0].candidate_id]},
            ),
        )
        db.commit()
        return BackfillSelection(
            svc,
            progress,
            "confirm-" + key,
            BackfillConfirm(
                expected_revision=picked.revision,
                expected_progress_revision=2,
                selection_token=picked.selection_token,
                range_digest=picked.range_digest,
                confirmed_learned=True,
                occurred_at=state["now"],
            ),
        )

    pending = prepare(pid, "pending")
    saved = prepare(pid, "saved")
    receipt = saved.confirm()
    db.commit()
    state["book"] = original.model_copy(update={"academic_year": 2027, "preference_revision": 2})
    request = state["request"].model_copy(update={"book": state["book"]})
    latest = svc.publish(request, state["result"], state["pages"])
    db.commit()
    assert latest.progress_id != pid and latest.source_target_id is None
    assert db.scalar(select(func.count(ProgressRow.id))) == 2
    assert db.scalar(select(func.count(Directory.id))) == 1
    assert BookSnapshot.model_validate_json(db.scalar(select(Directory.book))) == original
    assert saved.confirm() == receipt
    with pytest.raises(domain.StaleRevision):
        pending.confirm()
    db.rollback()
    with pytest.raises(domain.StaleRevision):
        svc.candidates(pid, 2)
    latest_id = latest.progress_id
    view = svc.progress({"math": (state["book"], state["binding"], state["revision"])})
    assert [i.progress_id for i in view.items] == [latest_id]
    svc.decide(
        latest_id,
        "decide-latest",
        ProgressChange(expected_revision=1, change={"action": "confirm", "chapter_id": "ch3"}),
    )
    db.commit()
    action = prepare(latest_id, "latest")
    with monkeypatch.context() as patch:
        patch.setattr(svc, "current", lambda *args: None)
        with pytest.raises(domain.StaleRevision):
            action.chunk(1)
        assert saved.confirm() == receipt
    chunk = action.chunk(1)
    assert chunk.book == state["book"]
    action.lock(db, svc.actor, chunk)
    state["book"] = original
    with pytest.raises(domain.StaleRevision):
        action.validate(db, svc.actor, chunk)
    db.rollback()
    state["book"] = request.book
    directory = db.scalar(select(Directory))
    proof = json.loads(directory.proof)
    proof["scope"]["grade"] = 3
    directory.proof = json.dumps(proof)
    db.flush()
    with pytest.raises(domain.StaleRevision):
        action.chunk(1)
    db.rollback()
    assert action.confirm().state == "committed"
    assert db.scalar(select(func.count(KnowledgeOccurrence.id))) == 2
    assert saved.confirm() == receipt


@pytest.mark.parametrize("opt_in", [False, True])
def test_prior_review_is_never_reset_or_deleted(progress_db, monkeypatch, opt_in):
    from datetime import timedelta

    from push_kids.curriculum_progress.contracts import BackfillConfirm, Select
    from push_kids.curriculum_progress.service import BackfillSelection
    from push_kids.knowledge.catalog_contracts import KnowledgeScope
    from push_kids.knowledge.catalog_repository import reviewed_identities
    from push_kids.persistence.models import KnowledgeItem, ReviewItem
    from push_kids.platform.time import local_date
    from sqlalchemy import select

    db = progress_db
    svc, pid, state = setup_progress(db, monkeypatch, reconciled=True)
    page = svc.candidates(pid, 2)
    candidate = page.items[0]
    scope = KnowledgeScope(family_id="f", child_id="c", subject_id="math", subject_name="数学")
    identity = reviewed_identities(db, scope, [candidate.semantic_key])[candidate.semantic_key][1]
    # Historical fixture: an independently scheduled item is not evidence of a covered event.
    item = KnowledgeItem(
        family_id="f",
        child_id="c",
        subject_id="math",
        identity_key=identity,
        name="方法1",
        normalized_name="方法1",
        category="数学方法",
    )
    db.add(item)
    db.flush()
    due = local_date() + timedelta(days=7)
    review = ReviewItem(
        family_id="f", child_id="c", knowledge_item_id=item.id, step=2, due_date=due, review_count=3
    )
    db.add(review)
    db.commit()
    original = db.execute(select(ReviewItem.__table__)).one()
    choice = svc.select(
        pid,
        "pick-existing",
        Select(
            expected_revision=2,
            snapshot=page.snapshot,
            scope={"mode": "items", "candidate_ids": [candidate.candidate_id]},
        ),
    )
    db.commit()
    body = BackfillConfirm(
        confirmed_learned=True,
        review_opt_in=opt_in,
        selection_token=choice.selection_token,
        range_digest=choice.range_digest,
        expected_progress_revision=2,
        expected_revision=1,
        occurred_at=state["now"] - timedelta(days=30),
    )
    receipt = BackfillSelection(svc, pid, "save-existing", body).confirm()
    assert receipt.items[0].knowledge_id == item.id
    assert db.execute(select(ReviewItem.__table__)).one() == original


@pytest.mark.parametrize("include_note", [True, False])
def test_explicit_conflict_from_resolver_cannot_offer_backfill(
    progress_db, monkeypatch, include_note
):
    from push_kids.agent_processing.textbook_chapter import TextbookResolver
    from push_kids.curriculum_progress.models import Candidate, Directory, ProgressRow, Selection
    from push_kids.knowledge.curriculum_directory_contracts import DirectoryRequest
    from push_kids.persistence.models import LearningRecord, ReviewItem
    from sqlalchemy import select

    from tests.contract.test_education_curriculum_resolution import sample

    db = progress_db
    svc, _, state = setup_progress(db, monkeypatch, publish=False)
    _, request, calls, args = sample(subject_id="math")
    args["binding"] = args["binding"].model_copy(update={"actor": svc.actor})
    book = state["book"] = request.book
    assert book.book.grade == 1 and book.book.volume == "全一册"
    question, refs, _ = args["questions"]["q"]
    label = "人教版数学五年级下册。"
    start = len(args["text"])
    args["text"] += label
    note = refs[0].model_copy(
        update={
            "role": "instruction",
            "source_id": "note",
            "quote": label,
            "start": start,
            "end": start + len(label),
        }
    )
    args["questions"]["q"] = (question.model_copy(update={"source_count": 2}), [refs[0], note], [])
    if include_note:
        request = request.model_copy(
            update={
                "targets": [request.targets[0].model_copy(update={"source_ids": ["s", "note"]})]
            }
        )
    output = TextbookResolver(**args).resolve(svc.actor, request)
    item = output.items[0]
    assert not calls and item.origin.reason_code == "scope_conflict"
    assert not item.coverage_eligible and not item.canonical_id and not item.origin.citations
    pages = [args["directory"].read(DirectoryRequest(scope=book.book, cursor=None, limit=50))]
    _, entries = domain.verify_directory(book, pages)
    suggestion = domain.propose("pending", book, entries, request, output, 7)
    assert suggestion.proposed_chapter_id is None and suggestion.source_target_id is None
    assert suggestion.issue == "scope_conflict" and not suggestion.complete
    with pytest.raises(domain.DirectoryFailure, match="scope_conflict"):
        svc.publish(request, output, pages)
    assert state["calls"] == []
    for row in [ProgressRow, Directory, Candidate, Selection, LearningRecord, ReviewItem]:
        assert db.scalar(select(row.id)) is None


def test_progress_foreign_keys_protect_subject_until_scoped_cleanup(progress_db, monkeypatch):
    from push_kids.persistence.models import Subject
    from sqlalchemy import delete
    from sqlalchemy.exc import IntegrityError

    db = progress_db
    setup_progress(db, monkeypatch)
    with pytest.raises(IntegrityError, match="FOREIGN KEY"):
        db.execute(
            delete(Subject).where(
                Subject.id == "math", Subject.child_id == "c", Subject.family_id == "f"
            )
        )
    db.rollback()


@pytest.mark.parametrize("whole_family", [False, True])
def test_purge_only_frozen_scope_rollback_retry_and_legacy(progress_db, monkeypatch, whole_family):
    from dataclasses import replace

    from push_kids.curriculum_progress.contracts import ProgressChange, Select
    from push_kids.curriculum_progress.models import (
        Candidate,
        Directory,
        Entry,
        ProgressRow,
        Selection,
        SelectionItem,
    )
    from push_kids.curriculum_progress.service import ProgressService, purge_education
    from push_kids.persistence.models import Child, Family, Subject
    from sqlalchemy import event, select

    db = progress_db
    template, pid, state = setup_progress(db, monkeypatch)
    db.add_all([Family(id=f, display_name="合成家庭") for f in ("f", "g")])
    db.commit()

    def add_selection(svc, progress_id):
        page = svc.candidates(progress_id, 2)
        svc.select(
            progress_id,
            "selection-" + svc.actor.child_id,
            Select(expected_revision=2, snapshot=page.snapshot, scope={"mode": "all"}),
        )
        db.commit()

    add_selection(template, pid)
    for family, child in [("f", "other"), ("g", "separate")]:
        subject = "math-" + child
        db.add(Subject(id=subject, child_id=child, family_id=family, name="数学", kind="learning"))
        db.flush()
        book = state["book"].model_copy(update={"subject_id": subject})
        target = state["request"].targets[0].model_copy(update={"subject_id": subject})
        request = state["request"].model_copy(update={"book": book, "targets": [target]})
        service = ProgressService(
            db,
            replace(template.context, family_id=family),
            child,
            current=lambda db, actor, subject, book=book: (book, "bound", 7),
            coverage=template.coverage,
            names=template.names,
            operations=template.operations,
            signer=template.signer,
        )
        progress = service.publish(request, state["result"], state["pages"])
        service.decide(
            progress.progress_id,
            "decision-" + child,
            ProgressChange(expected_revision=1, change={"action": "confirm", "chapter_id": "ch3"}),
        )
        add_selection(service, progress.progress_id)

    models = (SelectionItem, Selection, Candidate, ProgressRow, Entry, Directory)

    def image():
        return {
            model.__tablename__: set(db.execute(select(model.family_id, model.child_id, model.id)))
            for model in models
        }

    before = image()
    assert all({row[1] for row in rows} == {"c", "other", "separate"} for rows in before.values())
    child_id = None if whole_family else "c"
    with pytest.raises(domain.SelectionConflict):
        purge_education(db, "f", child_id)
    db.rollback()
    if whole_family:
        db.get(Family, "f").status = "deleting"
    else:
        db.get(Child, "c").deleting = True
    db.commit()
    for family, child in [("f", ""), ("g", "c"), ("F", child_id), ("", child_id)]:
        with pytest.raises(domain.SelectionConflict):
            purge_education(db, family, child)
        db.rollback()
    db.info["education_schema_ready"] = False
    writes = []

    def statements(conn, cursor, statement, params, context, executemany):
        writes.append(statement)

    engine = db.get_bind()
    event.listen(engine, "before_cursor_execute", statements)
    try:
        purge_education(db, "f", child_id)
        assert not writes
        db.info["education_schema_ready"] = True
        purge_education(db, "f", child_id)
        assert [s.split()[2] for s in writes if s.startswith("DELETE FROM")] == list(before)
    finally:
        event.remove(engine, "before_cursor_execute", statements)
    expected = {
        name: {r for r in rows if r[0] != "f" or (not whole_family and r[1] != "c")}
        for name, rows in before.items()
    }
    assert image() == expected
    db.rollback()
    assert image() == before
    for _ in range(2):
        purge_education(db, "f", child_id)
        db.commit()
        assert image() == expected
    assert set(db.scalars(select(Child.id))) == {"c", "other", "separate"}


def _one_choice(svc, pid, state, idx=0, operation="initial-choice"):
    from push_kids.curriculum_progress.contracts import BackfillConfirm, Select
    from push_kids.curriculum_progress.service import BackfillSelection

    page = svc.candidates(pid, 2)
    receipt = svc.select(
        pid,
        operation,
        Select(
            expected_revision=2,
            snapshot=page.snapshot,
            scope={"mode": "items", "candidate_ids": [page.items[idx].candidate_id]},
        ),
    )
    svc.db.commit()
    body = BackfillConfirm(
        expected_revision=receipt.revision,
        expected_progress_revision=2,
        selection_token=receipt.selection_token,
        range_digest=receipt.range_digest,
        confirmed_learned=True,
        occurred_at=state["now"],
    )
    return BackfillSelection(svc, pid, "confirm-" + operation, body), page


@pytest.mark.parametrize("drift", ["input", "coverage"])
def test_latest_pages_recover_after_backfill_without_another_decision(
    progress_db, monkeypatch, drift
):
    from push_kids.curriculum_progress.service import InvalidCursor
    from push_kids.learning.education_models import CoverageClock
    from push_kids.persistence.models import KnowledgeOccurrence
    from sqlalchemy import func, select

    svc, pid, state = setup_progress(progress_db, monkeypatch, reconciled=True)
    old, _ = _one_choice(svc, pid, state, 2, "other-selection")
    action, before = _one_choice(svc, pid, state, 1)
    saved = action.confirm()
    assert saved.state == "committed"
    current = svc.current(progress_db, svc.actor, "math")
    preview = svc.progress({"math": current}).items[0]
    assert (preview.revision, preview.coverage_revision, preview.complete) == (2, 8, True)
    chapters = svc.chapters(pid, 2)
    assert [c.missing_count for c in chapters.items] == [50, 73, None]
    updated = svc.candidates(pid, 2)
    assert updated.eligible_count == 123 and updated.snapshot != before.snapshot
    assert all(c.canonical_id != "concept2" for c in updated.items)
    with pytest.raises(InvalidCursor):
        svc.candidates(pid, 2, cursor=before.next_cursor)
    with pytest.raises(domain.StaleRevision):
        old.confirm()
    progress_db.rollback()
    assert action.confirm() == saved
    if drift == "input":
        state["binding"] = "new-input"
    else:
        progress_db.scalar(select(CoverageClock)).revision += 1
        progress_db.commit()
    latest = svc.current(progress_db, svc.actor, "math")
    expired = svc.progress({"math": latest}).items[0]
    assert expired.issue == "stale_revision" and not expired.complete
    with pytest.raises(domain.StaleRevision):
        svc.chapters(pid, 2)
    with pytest.raises(domain.StaleRevision):
        svc.candidates(pid, 2)
    for _ in range(2):
        result = svc.publish(state["request"], state["result"], state["pages"])
        assert result.revision == 2 and svc.candidates(pid, 2).eligible_count == 123
        assert [c.missing_count for c in svc.chapters(pid, 2).items] == [50, 73, None]
        assert svc.progress({"math": latest}).items[0].complete
    assert action.confirm() == saved
    assert progress_db.scalar(select(func.count(KnowledgeOccurrence.id))) == 1


def test_withdraw_requires_explicit_new_confirmation_does_not_lock_book(progress_db, monkeypatch):
    from push_kids.curriculum_progress.contracts import ProgressChange
    from push_kids.persistence.models import LearningRecord
    from sqlalchemy import select

    svc, pid, state = setup_progress(progress_db, monkeypatch, reconciled=True)
    old, _ = _one_choice(svc, pid, state)
    withdraw = ProgressChange(expected_revision=2, change={"action": "withdraw"})
    withdrawn = svc.decide(pid, "withdraw-scope", withdraw)
    progress_db.commit()
    assert withdrawn.status == "withdrawn" and withdrawn.confirmed_chapter_id is None
    state["binding"] = "other-batch"
    req = state["request"]
    target = req.targets[0].model_copy(update={"batch_id": "other-batch"})
    another = svc.publish(
        req.model_copy(update={"batch_id": "other-batch", "targets": [target]}),
        state["result"].model_copy(update={"batch_id": "other-batch"}),
        state["pages"],
    )
    assert another.confirmed_chapter_id is None
    assert all(c.missing_count is None for c in svc.chapters(pid, another.revision).items)
    with pytest.raises(domain.SelectionConflict):
        svc.candidates(pid, another.revision)
    restored = svc.decide(
        pid,
        "choose-again",
        ProgressChange(
            expected_revision=another.revision, change={"action": "confirm", "chapter_id": "ch2"}
        ),
    )
    progress_db.commit()
    assert restored.revision > 3 and svc.candidates(pid, restored.revision).eligible_count == 51
    assert svc.decide(pid, "withdraw-scope", withdraw) == withdrawn
    with pytest.raises(domain.StaleRevision):
        svc.decide(pid, "late-withdraw", withdraw)
    progress_db.rollback()
    assert svc.candidates(pid, restored.revision).eligible_count == 51
    with pytest.raises(domain.StaleRevision):
        old.confirm()
    assert progress_db.scalar(select(LearningRecord.id)) is None


def test_signed_range_rejects_replaced_selection_pair(progress_db, monkeypatch):
    from push_kids.curriculum_progress.models import SelectionItem
    from push_kids.persistence.models import KnowledgeOccurrence, LearningRecord
    from sqlalchemy import select

    svc, pid, state = setup_progress(progress_db, monkeypatch, reconciled=True)
    action, page = _one_choice(svc, pid, state)
    row = progress_db.scalar(select(SelectionItem))
    other = page.items[2]
    row.candidate_id, row.semantic_key = other.candidate_id, other.semantic_key
    progress_db.commit()
    with pytest.raises(domain.SelectionConflict):
        action.confirm()
    progress_db.rollback()
    assert progress_db.scalar(select(LearningRecord.id)) is None
    assert progress_db.scalar(select(KnowledgeOccurrence.id)) is None


@pytest.mark.parametrize("fault", ["remove_last", "remove_first", "swap"])
def test_frozen_order_and_membership_guard_entire_selection(progress_db, monkeypatch, fault):
    from push_kids.curriculum_progress.contracts import BackfillConfirm, Select
    from push_kids.curriculum_progress.models import Selection, SelectionItem
    from push_kids.curriculum_progress.service import BackfillSelection
    from push_kids.learning.education_models import CoverageClock, SaveLineRow
    from push_kids.persistence.models import KnowledgeOccurrence, LearningRecord, ReviewItem
    from sqlalchemy import select

    db = progress_db
    svc, pid, state = setup_progress(db, monkeypatch, reconciled=True)
    page = svc.candidates(pid, 2)
    first = svc.select(
        pid,
        "pick-fault",
        Select(expected_revision=2, snapshot=page.snapshot, scope={"mode": "all"}),
    )
    db.commit()
    rows = list(db.scalars(select(SelectionItem).order_by(SelectionItem.ordinal)))
    assert len(rows) == 124
    if fault == "swap":
        rows[0].ordinal = 125
        db.flush()
        rows[-1].ordinal = 1
        db.flush()
        rows[0].ordinal = 124
    else:
        db.delete(rows[0 if fault == "remove_first" else -1])
    db.commit()
    body = BackfillConfirm(
        expected_revision=first.revision,
        expected_progress_revision=2,
        selection_token=first.selection_token,
        range_digest=first.range_digest,
        confirmed_learned=True,
        review_opt_in=True,
        occurred_at=state["now"],
    )
    with pytest.raises(domain.SelectionConflict):
        BackfillSelection(svc, pid, "write-fault", body).confirm()
    db.rollback()
    for model in (KnowledgeOccurrence, LearningRecord, ReviewItem, SaveLineRow):
        assert db.scalar(select(model.id)) is None
    assert db.scalar(select(CoverageClock.revision)) == 7
    assert db.scalar(select(Selection.next_ordinal)) == 1
    assert svc.operations.lookup(db, **svc.actor.model_dump(), operation_id="write-fault") is None


@pytest.mark.parametrize("cancel", [False, True])
def test_partial_retry_checks_unsubmitted_tail_and_expiration(progress_db, monkeypatch, cancel):
    from push_kids.curriculum_progress.contracts import BackfillConfirm, CurrentSelection, Select03
    from push_kids.curriculum_progress.models import Selection, SelectionItem
    from push_kids.curriculum_progress.service import BackfillSelection
    from push_kids.learning.backfill_commands import BackfillCommands
    from push_kids.persistence.models import KnowledgeOccurrence
    from push_kids.platform.errors import GoneError
    from sqlalchemy import func, select

    db = progress_db
    svc, pid, state = setup_progress(db, monkeypatch, reconciled=True)
    page = svc.candidates(pid, 2, limit=50)
    excluded = page.items[:23]
    first = svc.select(
        pid,
        "pick-101",
        Select03(
            expected_revision=2,
            snapshot=page.snapshot,
            scope={
                "mode": "all_except",
                "excluded_candidate_ids": [c.candidate_id for c in excluded],
            },
        ),
    )
    db.commit()
    assert first.count == 101
    start = state["now"]

    def action(r, key="write-101"):
        return BackfillSelection(
            svc,
            pid,
            key,
            BackfillConfirm(
                expected_revision=r.revision,
                expected_progress_revision=2,
                confirmed_learned=True,
                selection_token=r.selection_token,
                range_digest=r.range_digest,
                occurred_at=start,
            ),
        )

    def occurred():
        return db.scalar(select(func.count(KnowledgeOccurrence.id)))

    def replace_pair(revision, ordinal):
        sid = db.scalar(select(Selection.id).where(Selection.revision == revision))
        row = db.scalar(
            select(SelectionItem).where(
                SelectionItem.selection_id == sid, SelectionItem.ordinal == ordinal
            )
        )
        row.candidate_id, row.semantic_key = excluded[0].candidate_id, excluded[0].semantic_key
        db.flush()

    original = BackfillCommands.commit_backfill

    def interrupt(self, actor, chunk):
        if chunk.chunk == 2:
            raise TimeoutError("synthetic timeout")
        return original(self, actor, chunk)

    with monkeypatch.context() as patch:
        patch.setattr(BackfillCommands, "commit_backfill", interrupt)
        with pytest.raises(TimeoutError, match="synthetic timeout"):
            action(first).confirm()
    db.rollback()
    assert occurred() == 20 and svc.candidates(pid, 2).eligible_count == 104
    assert (
        db.scalar(select(Selection.operation_row_id))
        == svc.operations.lookup(db, **svc.actor.model_dump(), operation_id="pick-101").row_id
    )
    if cancel:
        commands = BackfillCommands(db, operations=svc.operations)
        before = commands.receipt(svc.actor, "write-101")
        assert (before.state, len(before.items), before.remaining) == ("partial", 20, 80)
        body = CurrentSelection(
            expected_revision=first.revision, selection_token=first.selection_token
        )
        cancelled = svc.cancel(pid, "cancel-partial", body)
        db.commit()
        stored = db.scalar(select(Selection).execution_options(populate_existing=True))
        assert stored.state == "cancelled" and stored.next_ordinal == 21
        assert cancelled.revision == stored.revision == first.revision
        assert svc.cancel(pid, "cancel-partial", body) == cancelled
        assert commands.receipt(svc.actor, "write-101") == before
        with pytest.raises(domain.SelectionConflict):
            action(first).confirm()
        db.rollback()
        with pytest.raises(domain.SelectionConflict):
            svc.cancel(pid, "cancel-again", body)
        db.rollback()
        assert occurred() == 20 and svc.candidates(pid, 2).eligible_count == 104
        return
    replace_pair(1, 101)
    with pytest.raises(domain.SelectionConflict):
        action(first).confirm()
    db.rollback()
    assert occurred() == 20
    state["now"] = first.expires_at
    with pytest.raises(GoneError):
        action(first).confirm()
    db.rollback()
    assert occurred() == 20
    state["now"] = start
    after = action(first).confirm()
    assert occurred() == 100 and after.next_selection.count == 1
    assert action(first).confirm() == after and svc.candidates(pid, 2).eligible_count == 24
    replace_pair(2, 1)
    with pytest.raises(domain.SelectionConflict):
        action(after.next_selection, "write-single").confirm()
    db.rollback()
    assert occurred() == 100
    assert action(after.next_selection, "write-single").confirm().remaining == 0
    assert occurred() == 101 and svc.candidates(pid, 2).eligible_count == 23
    assert action(first).confirm().next_selection is None
