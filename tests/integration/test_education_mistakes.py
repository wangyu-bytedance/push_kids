"""EDU-05. Exercise server authority using synthetic material only."""

import pytest
from push_kids.agent_processing.mistake_evidence import Reading
from push_kids.agent_processing.mistake_extraction import prepare_question_checks
from push_kids.material_analysis.contracts import (
    FieldValue,
    ImageRef,
    InputBinding,
    QuestionDetail,
    QuestionKey,
    StageBinding,
)
from push_kids.mistakes import intake
from push_kids.mistakes.models import MistakeInput
from push_kids.mistakes.schemas import Selection
from push_kids.platform.context import RequestContext
from push_kids.platform.errors import ClientUpgradeRequiredError
from sqlalchemy import inspect

from tests.integration.test_mistake_notebook import photo
from tests.unit.test_assisted_mistake_check import read


def test_optional_subject_only_for_new_input_and_legacy_writer_stays_out(
    app, client, child, family_headers
):
    dbm = app.state.database
    columns = {c["name"]: c for c in inspect(dbm.engine).get_columns("mistake_inputs")}
    assert columns["subject_id"]["nullable"]
    assert columns["contract_version"]["nullable"]
    sid = photo(client, family_headers, child["id"]).rsplit("/", 1)[1]
    actor = RequestContext(family_headers["X-Family-ID"], None, None, None)
    with dbm.session_factory() as db:
        db.info["education_schema_ready"] = True
        row = db.get(MistakeInput, sid)
        assert row.subject_id and row.contract_version is None
        row.contract_version = "edu.2"
        db.commit()
        with pytest.raises(ClientUpgradeRequiredError):
            intake.recognize(
                db, actor, sid, "old-client", Selection(input_revision=1, mode="marked")
            )
        db.rollback()
        assert db.get(MistakeInput, sid).phase == "uploading"
        assert not app.state.worker.process_one()


def binding(authorization="assisted"):
    return InputBinding.model_validate(
        {
            "actor": {"family_id": "family", "child_id": "child", "actor_id": "local"},
            "occurred_at": "2026-01-01T10:00:00Z",
            "created_at": "2026-01-01T10:00:00Z",
            "batch_id": "batch",
            "revision": 3,
            "proposal_revision": 1,
            "digest": "0" * 64,
            "kind": "learning" if authorization == "manual_confirm" else "mistake",
            "authorization": authorization,
        }
    )


def unit(qid, page, answer, mark="", working="", correction="", subject="math"):
    refs, fields = [], []

    def source(role, text):
        ref = ImageRef(
            question_id=qid,
            source_id=f"{qid}-{role}",
            media_id=f"m{page}",
            page_ordinal=page,
            role=role,
            quote=text,
            coordinate_space="uploaded_1000",
            region=[100, 100, 200, 200],
            transform_version=1,
        )
        refs.append(ref)
        return ref.source_id

    source("stem", "3 × 4")
    for role, label, text in [
        ("student_answer", "answer", answer),
        ("teacher_annotation", "annotation", mark),
        ("working", "working", working),
        ("correction", "correction", correction),
    ]:
        status = "present" if text else "uncertain" if text is None else "not_present"
        fields.append(
            FieldValue.model_validate(
                {
                    "role": role,
                    "value": {"status": status, "text": text},
                    "author": "material",
                    "source_ids": [source(label, text)] if text else [],
                }
            )
        )
    q = QuestionDetail(
        question_id=qid,
        batch_id="batch",
        revision=3,
        parent_question_id=None,
        display_locator="2",
        reading_order=int(qid[1:]),
        subject_id=subject,
        subject_resolution="resolved" if subject else "missing",
        transcription_status="readable",
        summary="3 × 4",
        source_count=len(refs),
        issue=None,
        statement="3 × 4",
        shared_source_ids=[],
        field_roles=[f.role for f in fields],
        proposal_revision=1,
    )
    key = QuestionKey(
        batch_id="batch",
        revision=3,
        question_id=qid,
        item_key=f"key-{qid}",
        source_ids=[r.source_id for r in refs],
    )
    teacher = {"×": "wrong", "√": "correct", "": "none"}.get(mark, "conflict")
    row = Reading.model_validate(
        read(2, answer=answer, teacher=teacher, mark="×" if mark == "×" else None, pages=[page])
    )
    return (q, refs, fields), (key, row)


def prepare(*units, mode="assisted", enabled=True, returned=None):
    stage = StageBinding(
        skill="analyze-wrong-questions",
        stage="check",
        schema_version="edu.2",
        prompt_sha="0" * 64,
        schema_sha="1" * 64,
        shard=1,
        keys=[item[1][0] for item in units],
    )
    return prepare_question_checks(
        binding(mode),
        stage,
        {q.question_id: (q, r, f) for (q, r, f), _ in units},
        returned if returned is not None else [item[1] for item in units],
        page_count=2,
        assisted_enabled=enabled,
    )


def test_same_locator_has_distinct_evidence_and_blind_check_eligibility():
    rows = [unit("q1", 1, "11", "×"), unit("q2", 2, "12", "√"), unit("q3", 2, "11")]
    result, eligible = prepare(*rows, returned=[r[1] for r in reversed(rows)])
    assert {k: v.verdict for k, v in result.items()} == {
        "q1": "marked_wrong",
        "q2": "marked_correct",
        "q3": "uncertain",
    }
    assert [item.number for item in eligible] == [result["q3"].number]
    assert len({item.number for item in result.values()}) == 3


@pytest.mark.parametrize("mode", ["parent_designated", "teacher_marked"])
def test_non_assisted_never_invites_independent_solution(mode):
    _, eligible = prepare(unit("q1", 1, "11"), mode=mode)
    assert not eligible


def test_no_check_on_switch_off_learning_or_mismatched_answer():
    node = unit("q1", 1, "11", correction="12")
    with pytest.raises(ValueError):
        prepare(node, enabled=False)
    with pytest.raises(ValueError):
        prepare(node, mode="manual_confirm")
    k, row = node[1]
    wrong_read = (k, row.model_copy(update={"answer": "12"}))
    result, eligible = prepare(node, returned=[wrong_read])
    assert not eligible and not result


def test_repeated_and_wrong_source_keys_do_not_discard_good_sibling():
    one, two, three = unit("q1", 1, "11"), unit("q2", 2, "12"), unit("q3", 2, "11", "×")
    key, row = two[1]
    returned = [
        one[1],
        one[1],
        (key.model_copy(update={"source_ids": ["q1-answer"]}), row),
        three[1],
    ]
    result, eligible = prepare(one, two, three, returned=returned)
    assert not eligible and list(result) == ["q3"] and result["q3"].verdict == "marked_wrong"


def test_0035_legacy_insert_and_read_do_not_require_education_column():
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import Session

    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as cx:
        cx.execute(
            text("""CREATE TABLE mistake_inputs (
            id VARCHAR(36) PRIMARY KEY, family_id VARCHAR(80), child_id VARCHAR(36),
            created_at DATETIME NOT NULL, subject_id VARCHAR(36) NOT NULL,
            actor_id VARCHAR(36), expected_count INTEGER, revision INTEGER, phase VARCHAR(24),
            selection_json TEXT, result_json TEXT)""")
        )
    with Session(engine) as db:
        db.add(
            MistakeInput(
                id="legacy",
                family_id="family",
                child_id="child",
                actor_id="local",
                subject_id="math",
                expected_count=1,
            )
        )
        db.commit()
        assert intake.lookup(db, "family", "legacy").subject_id == "math"


def test_uncertain_empty_and_subjectless_answers_are_distinct():
    from push_kids.mistakes.assisted import disposition

    for node, issue in [
        (unit("q1", 1, None, "×", correction="12"), "answer_uncertain"),
        (unit("q1", 1, ""), "unanswered"),
        (unit("q1", 1, "11", "×", subject=None), "missing_subject"),
        (unit("q1", 1, "11", "×√"), "conflicting_marks"),
    ]:
        result, eligible = prepare(node)
        assert not eligible
        assert disposition(binding(), node[0], result["q1"], assisted_enabled=True) == (
            "needs_review",
            issue,
        )


def checked_item(node, verdict):
    from push_kids.agent_processing.mistake_evidence import AssistedSheet, Comparisons, Solutions
    from push_kids.agent_processing.mistake_verification import verify

    from tests.unit.test_assisted_mistake_check import check, solve

    result, rows = prepare(node)
    sheet = AssistedSheet(items=list(result.values()), more=False)
    item = rows[0].model_dump()
    verify(
        sheet,
        rows,
        Solutions.model_validate({"items": [solve(item)]}),
        Comparisons.model_validate({"items": [check(item, verdict=verdict)]}),
    )
    return sheet.items[0]


def test_answer_process_evidence_and_writeback_gate():
    from push_kids.mistakes.assisted import disposition
    from push_kids.mistakes.education_contracts import FirstError

    node = unit("q1", 1, "12", working="3+3=7，7+5=12")
    checked = checked_item(node, "correct")
    first = FirstError(question_id="q1", source_id="q1-working", quote="3+3=7", rule="3+3=6")
    assert disposition(
        binding(), node[0], checked, assisted_enabled=True, process="incorrect", first_error=first
    ) == ("needs_review", "process_conflict")
    wrong = unit("q1", 1, "11")
    checked = checked_item(wrong, "wrong")
    assert disposition(binding(), wrong[0], checked, assisted_enabled=True) == (
        "saved",
        "incorrect",
    )
    with pytest.raises(ValueError):
        disposition(binding(), wrong[0], checked)
    with pytest.raises(ValueError):
        disposition(binding("manual_confirm"), wrong[0], checked, assisted_enabled=True)
    for evidence, error in [
        (wrong, first),
        (node, first.model_copy(update={"quote": "5+5=11"})),
        (node, first.model_copy(update={"question_id": "q2"})),
        (node, first.model_copy(update={"source_id": "q1-answer"})),
    ]:
        result = checked_item(evidence, "wrong" if evidence is wrong else "correct")
        assert disposition(
            binding(),
            evidence[0],
            result,
            assisted_enabled=True,
            process="incorrect",
            first_error=error,
        ) == ("needs_review", "invalid_evidence")


def test_designation_never_requires_a_solution_or_invents_a_grade():
    from push_kids.mistakes.assisted import disposition

    node = unit("q1", 1, "11")
    rows, eligible = prepare(node, mode="parent_designated")
    assert not eligible
    assert disposition(binding("parent_designated"), node[0], rows["q1"]) == (
        "saved",
        "parent_decision",
    )
    assert disposition(binding("teacher_marked"), node[0], rows["q1"]) == (
        "needs_review",
        "unmarked",
    )


def operations():
    from push_kids.persistence.education_operations import Operations

    return Operations({"startMistake", "actOnAttempt", "decideMistake", "recognizeMistakes"})


def test_start_is_scoped_optional_and_replayable(app, child, family_headers):
    from push_kids.mistakes.education_contracts import MistakeStart
    from push_kids.platform.errors import ConflictError, ForbiddenError
    from sqlalchemy import select

    ctx = RequestContext(family_headers["X-Family-ID"], None, None, None)
    data = MistakeStart(
        occurred_at="2026-01-01T12:10:00+08:00", subject_hint_id=None, expected_media_count=2
    )
    with app.state.database.session_factory() as db:
        registry = operations()

        def begin(body=data, actor=ctx):
            return intake.start_education(db, actor, child["id"], "start-edu", body, registry)

        db.info["education_schema_ready"] = False
        with pytest.raises(ConflictError):
            begin()
        db.info["education_schema_ready"] = True
        with pytest.raises(ForbiddenError):
            begin(actor=RequestContext(ctx.family_id, None, None, None, role="viewer"))
        db.rollback()
        first = begin()
        assert first.phase == "uploading" and first.revision == 1
        assert begin(data.model_copy(update={"occurred_at": first.occurred_at})) == first
        with pytest.raises(ConflictError):
            begin(data.model_copy(update={"expected_media_count": 1}))
        db.rollback()
        row = db.scalars(select(MistakeInput)).one()
        assert (
            row.id == first.batch_id and row.subject_id is None and row.contract_version == "edu.2"
        )


def snapshots(db, scope, sid, revision):
    from push_kids.learning import mistake_commands as inputs
    from push_kids.material_analysis.contracts import PageImage, SourceSnapshot

    sub = inputs.read_input(db, scope.family_id, sid)
    media = inputs.input_media(db, sub)
    keys = inputs.media_keys(db, sub, media)
    return [
        SourceSnapshot(
            batch_id=sid,
            revision=revision,
            page=PageImage(
                media_id=m.id,
                page_ordinal=i + 1,
                width=640,
                height=480,
                transform_version=1,
                page_revision=1,
            ),
            content_digest=keys[i],
            decoded_digest=str(i) * 64,
            rotation=0,
            crop=None,
            transform_origin="uploaded",
            mirror_before_rotation=False,
        )
        for i, m in enumerate(media)
    ]


@pytest.fixture
def uploaded(app, client, child, family_headers):
    from push_kids.mistakes.education_contracts import MistakeStart, Recognize

    ctx = RequestContext(family_headers["X-Family-ID"], None, None, None)
    with app.state.database.session_factory() as db:
        db.info["education_schema_ready"] = True
        draft = intake.start_education(
            db,
            ctx,
            child["id"],
            "edu-start",
            MistakeStart(
                occurred_at="2026-01-01T12:00:00Z", subject_hint_id=None, expected_media_count=2
            ),
            operations(),
        )
        for n in range(2):
            r = client.post(
                f"/api/v1/submissions/{draft.batch_id}/media",
                headers=family_headers,
                files={"file": ("sample.jpg", b"\xff\xd8\xff" + bytes([n]), "image/jpeg")},
            )
            assert r.status_code == 200
        body = Recognize(
            mode="assisted",
            expected_revision=1,
            regions=[],
            numbers=[],
            confirmed_all=False,
            record_another_event=False,
        )
        yield db, ctx, child["id"], draft.batch_id, body


def test_recognition_requires_capability_frozen_media_and_new_worker(uploaded):
    from push_kids.agent_processing import mistake_jobs
    from push_kids.learning import mistake_commands as inputs
    from push_kids.platform.errors import ConflictError

    db, ctx, cid, sid, body = uploaded

    def submit(**kwargs):
        return intake.recognize_education(
            db, ctx, cid, sid, "edu-recognize", body, operations(), **kwargs
        )

    for kwargs in [{"snapshots": snapshots}, {"assisted_enabled": True}]:
        with pytest.raises(ConflictError):
            submit(**kwargs)
        db.rollback()
        assert not mistake_jobs.job_for_input(db, ctx.family_id, sid)
    result = submit(snapshots=snapshots, assisted_enabled=True)
    assert len(result.pages) == 2 and result.phase == "queued"
    from push_kids.material_analysis import service as material
    from push_kids.material_analysis.contracts import ActorScope

    scope = ActorScope(family_id=ctx.family_id, child_id=cid, actor_id="local")
    _, view = material.batch_snapshot(db, scope, sid)
    assert view.cancel_revision == 1
    assert submit(snapshots=snapshots, assisted_enabled=True) == result
    sub = inputs.read_input(db, ctx.family_id, sid)
    job = mistake_jobs.job_for_input(db, ctx.family_id, sid)
    assert job.state == "queued"
    with pytest.raises(ConflictError):
        mistake_jobs.run_mistake(db, sub, job, [], pytest.fail, pytest.fail, pytest.fail)


@pytest.fixture
def located(uploaded):
    from push_kids.persistence.models import Subject
    from sqlalchemy import select

    db, ctx, cid, sid, body = uploaded
    batch, queued, job = _claim_batch(uploaded)
    nodes, reads = [], []
    for i, (name, answer, mark) in enumerate(
        [
            ("数学", "8−6=2", "×"),
            ("英语", "abc", "×"),
            ("语文", "也", "×"),
            ("数学", "12", "√"),
            ("数学", None, "×"),
            ("数学", "11", ""),
        ],
        1,
    ):
        subject = db.scalar(
            select(Subject).where(
                Subject.family_id == ctx.family_id, Subject.child_id == cid, Subject.name == name
            )
        )
        if not subject:
            subject = Subject(family_id=ctx.family_id, child_id=cid, name=name)
            db.add(subject)
            db.flush()
        (q, refs, fields), (key, row) = unit(
            f"q{i}",
            1 if i != 2 else 2,
            answer,
            mark,
            correction="8+8=16" if i == 1 else "",
            subject=subject.id,
        )
        q = q.model_copy(update={"batch_id": sid, "revision": 1, "proposal_revision": 0})
        refs = [
            r.model_copy(update={"media_id": queued.pages[r.page_ordinal - 1].media_id})
            for r in refs
        ]
        nodes.append((q, refs, fields))
        reads.append((key.model_copy(update={"batch_id": sid, "revision": 1}), row))
    params = _publish_nodes(db, batch, job, nodes)
    return db, ctx, batch, _stage(reads), reads, params


def _claim_batch(uploaded, snapshotter=snapshots):
    from datetime import timedelta

    from push_kids.material_analysis import service as material
    from push_kids.material_analysis.contracts import ActorScope
    from push_kids.platform.time import utcnow

    db, ctx, cid, sid, body = uploaded
    queued = intake.recognize_education(
        db,
        ctx,
        cid,
        sid,
        "edu-recognize-again" if body.record_another_event else "edu-recognize",
        body,
        operations(),
        snapshots=snapshotter,
        assisted_enabled=True,
    )
    scope = ActorScope(family_id=ctx.family_id, child_id=cid, actor_id="local")
    sub, job = material.lock_batch(db, scope, sid)
    item = material.active_input(db, scope, sid)
    batch = InputBinding(
        batch_id=sid,
        revision=1,
        proposal_revision=0,
        actor=scope,
        occurred_at=sub.occurred_at,
        created_at=sub.created_at,
        kind="mistake",
        authorization=item.authorization,
        digest=item.digest,
    )
    sub.state = "analyzing"
    job.state = "running"
    job.attempts = 1
    job.lease_until = utcnow() + timedelta(minutes=3)
    return batch, queued, job


def _publish_nodes(db, batch, job, nodes, shard=1, *, seal=True):
    from push_kids.material_analysis import service as material

    db.commit()
    # Mirror the worker's durable lease token, including MySQL DATETIME precision.
    db.refresh(job, attribute_names=["lease_until"])
    params = dict(job_id=job.id, attempt=1, lease=job.lease_until)
    reservation = dict(**params, shard=shard, fingerprint=("b" if shard == 1 else "c") * 64)
    assert material.reserve_shard(
        db, batch, **reservation, input_tokens=50, output_tokens=50, cost_fen=1, elapsed_ms=1000
    )
    db.commit()
    assert material.publish_shard(db, batch, **reservation, nodes=nodes)
    if seal:
        assert material.seal_location(
            db, batch, **params, fingerprints=["b" * 64, "c" * 64][:shard]
        )
    db.commit()
    return params


def _stage(reads):
    return StageBinding(
        skill="analyze-wrong-questions",
        stage="check",
        schema_version="edu.2",
        prompt_sha="0" * 64,
        schema_sha="1" * 64,
        shard=1,
        keys=[k for k, _ in reads],
    )


def _locator_chain(uploaded, mode="assisted", page=1, *, duplicate=False):
    from push_kids.agent_processing.question_extraction import QuestionLocator, question_key
    from push_kids.material_analysis.contracts import ActorScope, LocateBinding
    from push_kids.mistakes.education_contracts import Recognize
    from push_kids.persistence.models import Subject
    from sqlalchemy import select

    db, ctx, cid, sid, body = uploaded
    scope = ActorScope(family_id=ctx.family_id, child_id=cid, actor_id="local")
    pages = snapshots(db, scope, sid, 1)
    if duplicate:
        pages[1] = pages[1].model_copy(update={"decoded_digest": pages[0].decoded_digest})
    box = [100, 100, 200, 200]
    media_id = pages[page - 1].page.media_id
    body = Recognize.model_validate(
        {
            **body.model_dump(),
            "mode": mode,
            "numbers": [dict(media_id=media_id, number="2")] if mode == "numbers" else [],
            "regions": [dict(media_id=media_id, region=box, transform_version=1)]
            if mode == "regions"
            else [],
        }
    )
    batch, _, job = _claim_batch((db, ctx, cid, sid, body), lambda *_: pages)
    subject = db.scalar(
        select(Subject.id).where(
            Subject.family_id == ctx.family_id, Subject.child_id == cid, Subject.name == "数学"
        )
    )
    if not subject:
        created = Subject(family_id=ctx.family_id, child_id=cid, name="数学")
        db.add(created)
        db.flush()
        subject = created.id
    locator = QuestionLocator(
        batch,
        LocateBinding(
            batch_id=sid,
            revision=1,
            skill="analyze-wrong-questions",
            stage="locate",
            schema_version="edu.2",
            prompt_sha="0" * 64,
            schema_sha="1" * 64,
            shard=1,
            page_keys=["image-1", "image-2"],
            selection_digest=batch.digest,
        ),
        pages,
        None,
        selection_digest=batch.digest,
        subjects={"数学": subject},
    )

    def locate(
        order,
        page,
        mark="×",
        *,
        parent=None,
        blank=False,
        answer="11",
        obscured=False,
        region=None,
        diagram=None,
        stem="3 × 4",
        blank_diagram=False,
        instruction=None,
    ):
        if obscured:
            stem = "图中几个三角形？"
        fragments = [("stem", stem), ("answer", answer)]
        if instruction:
            fragments.append(("instruction", instruction))
        if obscured:
            fragments.append(("diagram", None))
        elif diagram:
            fragments.append(("diagram", diagram))
        if mark != "":
            fragments.append(("annotation", mark))
        node = locator.locate(
            order=order,
            locator="2",
            statement=stem,
            subject="数学",
            status="readable",
            parent=parent,
            fragments=[
                dict(page_key=f"image-{page}", role=role, quote=text, region=region or box)
                for role, text in fragments
            ],
            confirmed_blank_roles=frozenset(
                ({"annotation"} if blank else set()) | ({"diagram"} if blank_diagram else set())
            ),
        )
        teacher = {"×": "wrong", "√": "correct"}.get(mark, "none")
        row = Reading.model_validate(
            read(
                2,
                stem=stem,
                answer=answer,
                diagram=diagram,
                teacher=teacher,
                mark="×" if mark == "×" else None,
                pages=[1, 2] if parent else [page],
            )
        )
        return node, (question_key(node), row)

    return batch, job, locate


@pytest.mark.parametrize("mode", ["numbers", "regions"])
def test_locator_chain_ambiguous_selection_across_shards(uploaded, mode):
    from push_kids.mistakes.education_contracts import Observation
    from push_kids.mistakes.education_models import EducationMistakeEntry as Entry
    from push_kids.mistakes.models import MistakeAttempt
    from sqlalchemy import select

    db = uploaded[0]
    batch, job, locate = _locator_chain(uploaded, mode)
    first, one = locate(1, 1)
    second, two = locate(2, 1, "√", answer="12")
    third, three = locate(3, 1, answer=None)
    params = _publish_nodes(db, batch, job, [first], seal=False)
    from push_kids.material_analysis.queries import StaleRevision

    with pytest.raises(StaleRevision):
        intake.publish_checks(db, batch, _stage([one]), [one], **params)
    db.rollback()
    assert not db.scalar(select(Entry.id))
    params = _publish_nodes(db, batch, job, [second, third], shard=2)
    for reads in ([one], [two, three]):
        intake.publish_checks(db, batch, _stage(reads), reads, **params)
        db.commit()
    results = [Observation.model_validate_json(e.observation) for e in db.scalars(select(Entry))]
    assert [(o.outcome, o.issue) for o in results] == [("needs_review", "ambiguous")] * 3
    assert not db.scalar(select(MistakeAttempt.id))


@pytest.mark.parametrize("mode", ["numbers", "regions"])
def test_locator_chain_unique_on_selected_page_only(uploaded, mode):
    from push_kids.mistakes.education_models import EducationMistakeEntry as Entry
    from push_kids.platform.errors import ConflictError
    from sqlalchemy import select

    db = uploaded[0]
    batch, job, locate = _locator_chain(uploaded, mode, page=2)
    first, one = locate(1, 1)
    second, two = locate(2, 2)
    params = _publish_nodes(db, batch, job, [first, second])
    with pytest.raises(ConflictError):
        intake.publish_checks(db, batch, _stage([one]), [one], **params)
    db.rollback()
    intake.publish_checks(db, batch, _stage([two]), [two], **params)
    db.commit()
    assert db.scalars(select(Entry.outcome)).all() == ["saved"]


@pytest.mark.parametrize("complete", [True, False])
def test_locator_chain_cross_page_parent_is_not_an_attempt(uploaded, complete):
    from push_kids.mistakes import queries
    from push_kids.mistakes.education_models import EducationMistakeEntry as Entry
    from push_kids.mistakes.models import MistakeAttempt, MistakeSource
    from sqlalchemy import select

    db, ctx, cid, _, _ = uploaded
    batch, job, locate = _locator_chain(uploaded)
    parent, one = locate(1, 1, answer="77")
    child, two = locate(2, 2, parent=parent)
    _publish_nodes(db, batch, job, [parent], seal=False)
    params = _publish_nodes(db, batch, job, [child], shard=2)
    if not complete:
        two[1].pages = [2]
    reads = [one, two]
    intake.publish_checks(db, batch, _stage(reads), reads, assisted_enabled=True, **params)
    db.commit()
    entries = list(db.scalars(select(Entry)))
    assert [e.reading_order for e in entries] == [2]
    if not complete:
        assert entries[0].outcome == "needs_review" and not entries[0].attempt_id
        return
    assert entries[0].outcome == "saved"
    attempt = db.get(MistakeAttempt, entries[0].attempt_id)
    assert attempt.answer == "11"
    assert sorted(db.scalars(select(MistakeSource.ordinal))) == [1, 2]
    refs = queries.attempt_sources(
        db, ctx, cid, attempt.question_id, attempt.id, limit=20, cursor=None
    )
    assert {s.source_id for s in refs.items} == set(two[0].source_ids)
    assert [s.role for s in refs.items if s.question_id == parent[0].question_id] == ["stem"]


@pytest.mark.parametrize("mark,blank", [(None, True), ("", True), (None, False), ("", False)])
def test_locator_chain_only_confirmed_blank_invites_solver(uploaded, mark, blank):
    batch, _, locate = _locator_chain(uploaded)
    node, pair = locate(1, 1, mark, blank=blank)
    rows, eligible = prepare_question_checks(
        batch,
        _stage([pair]),
        {node[0].question_id: node},
        [pair],
        page_count=2,
        assisted_enabled=True,
    )
    assert len(eligible) == int(blank)
    if blank:
        assert rows[node[0].question_id].verdict == "uncertain"


@pytest.mark.parametrize("obscured", [True, False, "omitted", "absent"])
def test_locator_chain_verified_reference_requires_complete_diagram(uploaded, obscured):
    import hashlib

    from push_kids.agent_processing.mistake_evidence import Comparisons, Solutions
    from push_kids.mistakes import queries
    from push_kids.mistakes.education_models import EducationMistakeEntry as Entry
    from push_kids.mistakes.models import MistakeAttempt
    from sqlalchemy import select

    from tests.unit.test_assisted_mistake_check import check, solve

    db, ctx, cid, _, _ = uploaded
    batch, job, locate = _locator_chain(uploaded)
    node, pair = locate(
        1,
        1,
        "",
        blank=True,
        obscured=obscured is True,
        stem="图中几个三角形？" if obscured else "3 × 4",
        blank_diagram=obscured == "absent",
    )
    params = _publish_nodes(db, batch, job, [node])
    key, row = pair
    stage = _stage([pair])
    _, eligible = prepare_question_checks(
        batch, stage, {key.question_id: node}, [pair], page_count=2, assisted_enabled=True
    )
    alias = hashlib.sha256(key.model_dump_json().encode()).hexdigest()[:16]
    sent = dict(row.model_dump(), number=alias)
    intake.publish_checks(
        db,
        batch,
        stage,
        [pair],
        assisted_enabled=True,
        **params,
        solutions=Solutions.model_validate({"items": [solve(sent)]}),
        comparisons=Comparisons.model_validate({"items": [check(sent)]}),
    )
    db.commit()
    entry = db.scalars(select(Entry)).one()
    if obscured:
        assert entry.outcome == "needs_review" and not entry.attempt_id
        assert not eligible and not db.scalar(select(MistakeAttempt.id))
        return
    assert len(eligible) == 1 and entry.outcome == "saved"
    attempt = db.get(MistakeAttempt, entry.attempt_id)
    assert attempt.answer == "11" and attempt.reference_answer is None
    args = db, ctx, cid, attempt.question_id, attempt.id
    obs = queries.attempt_observation(*args)
    assert "ai_reference" in obs.field_roles and "reference_answer" not in obs.field_roles
    field = queries.attempt_field(*args, "ai_reference")
    assert field.author == "verified_reference" and field.source_ids == []
    assert "12" in field.value.text and check(sent)["explanation"] in field.value.text
    detail = queries.detail(db, ctx.family_id, attempt.question_id, attempt.id, c=ctx)
    assert (detail["expected"], detail["explanation"]) == ("12", check(sent)["explanation"])


def test_locator_chain_only_authorized_parent_diagram_can_enter_solver(uploaded):
    from push_kids.material_analysis import service as material

    db = uploaded[0]
    batch, job, locate = _locator_chain(uploaded)
    parent, _ = locate(1, 1, answer="77", diagram="三行，每行四个圆")
    other, _ = locate(2, 1, answer="88", diagram="三行，每行四个圆")
    child, pair = locate(3, 2, "", parent=parent, blank=True, stem="图中有几个圆？")
    _publish_nodes(db, batch, job, [parent, other, child])
    qid = child[0].question_id
    _, _, loaded, shared = material.get_context(db, batch.actor, batch.batch_id, 1, [qid])

    def eligible(inherited):
        return prepare_question_checks(
            batch,
            _stage([pair]),
            {qid: loaded[qid][1]},
            [pair],
            page_count=2,
            assisted_enabled=True,
            shared={qid: inherited},
        )[1]

    assert not eligible(shared[qid])
    pair[1].diagram = "三行，每行四个圆"
    assert len(eligible(shared[qid])) == 1
    assert not eligible([s for s in other[1] if s.role in ("stem", "diagram")])
    assert not eligible(parent[1])


def test_required_illustration_uses_original_prompt_and_direct_parent_only(uploaded):
    batch, _, locate = _locator_chain(uploaded)
    parent, _ = locate(1, 1, stem="请看下图。")
    for order, (stem, instruction, inherited, allowed) in enumerate(
        [
            ("写出结果", "请观察右图", False, False),
            ("共有几个？", None, True, False),
            ("How many dots are in the picture?", None, False, False),
            ("数一数，几个三角形？", None, False, False),
            ("数一数，下 面共有多少个正方形？", None, False, False),
            ("下列图形的阴影部分占几分之几？", None, False, False),
            ("一个三角形有几个角？", None, False, True),
            ("小明每天看图书3本，4天看几本？", None, False, True),
        ],
        2,
    ):
        node, pair = locate(
            order,
            2,
            "",
            blank=True,
            stem=stem,
            instruction=instruction,
            parent=parent if inherited else None,
        )
        qid = node[0].question_id
        shared = [r for r in parent[1] if r.role == "stem"] if inherited else []
        _, eligible = prepare_question_checks(
            batch,
            _stage([pair]),
            {qid: node},
            [pair],
            page_count=2,
            assisted_enabled=True,
            shared={qid: shared},
        )
        assert bool(eligible) == allowed


def test_locator_chain_same_pixels_do_not_create_second_attempt(uploaded):
    from push_kids.mistakes.education_contracts import Observation
    from push_kids.mistakes.education_models import EducationMistakeEntry as Entry
    from push_kids.mistakes.models import MistakeAttempt, MistakeQuestion, MistakeSource
    from sqlalchemy import select

    db = uploaded[0]
    batch, job, locate = _locator_chain(uploaded, duplicate=True)
    first, one = locate(1, 1)
    second, two = locate(2, 2)
    third, three = locate(3, 2, region=[400, 450, 650, 600])
    _publish_nodes(db, batch, job, [first], seal=False)
    params = _publish_nodes(db, batch, job, [second, third], shard=2)
    for reads in ([one], [two, three]):
        intake.publish_checks(db, batch, _stage(reads), reads, assisted_enabled=True, **params)
        db.commit()
    entries = list(db.scalars(select(Entry).order_by(Entry.reading_order)))
    assert [e.outcome for e in entries] == ["saved", "excluded", "saved"]
    duplicate = Observation.model_validate_json(entries[1].observation)
    assert duplicate.question_id == two[0].question_id and duplicate.issue == "duplicate_event"
    assert not duplicate.attempt_id and not duplicate.mistake_id
    assert sorted(
        db.scalars(
            select(MistakeSource.ordinal).where(MistakeSource.attempt_id == entries[0].attempt_id)
        )
    ) == [1, 2]
    for model in (MistakeQuestion, MistakeAttempt):
        assert len(db.scalars(select(model.id)).all()) == 2


@pytest.mark.parametrize("change", ["none", "cell", "parent", "diagram", "parent_box"])
def test_same_physical_parent_and_cell_across_uploads(uploaded, change):
    from push_kids.mistakes.education_models import EducationMistakeEntry as Entry
    from push_kids.mistakes.models import MistakeAttempt, MistakeQuestion, MistakeSource
    from sqlalchemy import select

    db = uploaded[0]
    batch, job, locate = _locator_chain(uploaded, duplicate=True)
    parent, _ = locate(1, 1, stem="数一数", diagram="四组圆点")
    copy, _ = locate(
        3,
        2,
        stem="算一算" if change == "parent" else "数一数",
        diagram="五组圆点" if change == "diagram" else "四组圆点",
        region=[300, 100, 400, 200] if change == "parent_box" else None,
    )
    assert parent[0].question_id != copy[0].question_id
    child, one = locate(2, 1, parent=parent, region=[100, 300, 400, 400])
    region = [100, 500, 400, 600] if change == "cell" else [100, 300, 400, 400]
    again, two = locate(4, 2, parent=copy, region=region)
    one[1].pages, two[1].pages = [1], [2]
    one[1].diagram = "四组圆点"
    two[1].diagram = "五组圆点" if change == "diagram" else "四组圆点"
    _publish_nodes(db, batch, job, [parent, child], seal=False)
    params = _publish_nodes(db, batch, job, [copy, again], shard=2)
    for pair in (one, two):
        intake.publish_checks(db, batch, _stage([pair]), [pair], assisted_enabled=True, **params)
        db.commit()
    entries = list(db.scalars(select(Entry).order_by(Entry.reading_order)))
    assert [e.outcome for e in entries] == ["saved", "excluded" if change == "none" else "saved"]
    for model in (MistakeAttempt, MistakeQuestion):
        assert len(db.scalars(select(model.id)).all()) == (1 if change == "none" else 2)
    assert sorted(db.scalars(select(MistakeSource.ordinal))) == [1, 2]


def test_explicit_separate_event_keeps_same_parent_cell(uploaded, client, family_headers):
    from push_kids.mistakes.education_contracts import MistakeStart
    from push_kids.mistakes.education_models import EducationAttemptDetail as Detail
    from sqlalchemy import select

    db, ctx, cid, sid, body = uploaded

    def publish(source):
        batch, job, locate = _locator_chain(source, duplicate=True)
        parent, _ = locate(1, 1, stem="算一算")
        child, pair = locate(2, 1, parent=parent, region=[100, 300, 400, 400])
        pair[1].pages = [1]
        params = _publish_nodes(db, batch, job, [parent, child])
        intake.publish_checks(db, batch, _stage([pair]), [pair], assisted_enabled=True, **params)
        db.commit()

    publish(uploaded)
    draft = intake.start_education(
        db,
        ctx,
        cid,
        "another-event",
        MistakeStart(
            occurred_at="2026-01-01T12:00:00Z", subject_hint_id=None, expected_media_count=2
        ),
        operations(),
    )
    for n in range(2):
        assert (
            client.post(
                f"/api/v1/submissions/{draft.batch_id}/media",
                headers=family_headers,
                files={"file": ("sample.jpg", b"\xff\xd8\xff" + bytes([n + 10]), "image/jpeg")},
            ).status_code
            == 200
        )
    publish((db, ctx, cid, draft.batch_id, body.model_copy(update={"record_another_event": True})))
    results = list(db.scalars(select(Detail)))
    assert {d.event_id for d in results} == {sid, draft.batch_id}
    assert len({d.evidence_digest for d in results}) == 1
    assert len({d.attempt_id for d in results}) == 2


def protected(db):
    from push_kids.persistence.models import (
        LearningRecord,
        ReviewFeedback,
        ReviewItem,
        ReviewQueueEntry,
    )
    from sqlalchemy import func, select

    return [
        db.scalar(select(func.count()).select_from(m))
        for m in (LearningRecord, ReviewItem, ReviewFeedback, ReviewQueueEntry)
    ]


def test_persist_scoped_results_once_and_reject_stale_lease(located):
    from push_kids.mistakes.education_models import EducationMistakeEntry as Entry
    from push_kids.mistakes.models import MistakeAttempt, MistakeQuestion
    from push_kids.platform.errors import ConflictError
    from sqlalchemy import select

    db, ctx, batch, stage, reads, params = located
    before = protected(db)
    db.rollback()
    for invalid in [dict(params, attempt=2, assisted_enabled=True), params]:
        with pytest.raises(ConflictError):
            intake.publish_checks(db, batch, stage, reads, **invalid)
        db.rollback()
        assert not db.scalar(select(MistakeAttempt.id))
        db.rollback()
    for _ in range(2):
        assert intake.publish_checks(db, batch, stage, reads, **params, assisted_enabled=True) == 1
        db.commit()
    entries = list(db.scalars(select(Entry).order_by(Entry.reading_order)))
    assert [e.outcome for e in entries] == ["saved"] * 3 + [
        "excluded",
        "needs_review",
        "needs_review",
    ]
    assert len(set(e.subject_id for e in entries[:3])) == 3
    assert len(list(db.scalars(select(MistakeQuestion)))) == 3
    attempts = list(db.scalars(select(MistakeAttempt)))
    assert len(attempts) == 3 and len({a.source_item_key for a in attempts}) == 3
    assert db.get(MistakeAttempt, entries[0].attempt_id).answer == "8−6=2"
    assert protected(db) == before


@pytest.fixture
def published(located):
    from push_kids.material_analysis import service as material
    from push_kids.mistakes.education_models import EducationMistakeEntry as Entry
    from sqlalchemy import select

    db, ctx, batch, stage, reads, params = located
    intake.publish_checks(db, batch, stage, reads, **params, assisted_enabled=True)
    db.commit()
    _, view = material.batch_snapshot(db, batch.actor, batch.batch_id, lock=True)
    material.finish_analysis(
        db, batch, **params, expected_cancel_revision=view.cancel_revision, issue="service_failure"
    )
    sub, job = material.lock_batch(db, batch.actor, batch.batch_id)
    job.state = "succeeded"
    job.lease_until = None
    sub.state = "pending_confirmation"
    db.commit()
    entries = list(db.scalars(select(Entry).order_by(Entry.reading_order)))
    return db, ctx, batch, entries


def test_correct_clear_withdraw_replay_and_shared_page_survive(published):
    from push_kids.mistakes import queries, service, sources
    from push_kids.mistakes.education_contracts import AttemptAction
    from push_kids.mistakes.models import MistakeAttempt
    from push_kids.platform.errors import ConflictError, ForbiddenError, NotFoundError

    db, ctx, batch, entries = published
    cid = batch.actor.child_id
    aid = entries[0].attempt_id
    qid = db.get(MistakeAttempt, aid).question_id
    before = protected(db)

    def act(key, action="mark_corrected", expected=1, actor=ctx, child=cid):
        return service.act_on_attempt(
            db,
            actor,
            child,
            qid,
            aid,
            key,
            AttemptAction(action=action, confirmed=True, expected_revision=expected),
            operations(),
        )

    with pytest.raises(ForbiddenError):
        act("readonly", actor=RequestContext(ctx.family_id, None, None, None, role="viewer"))
    db.rollback()
    with pytest.raises(NotFoundError):
        act("wrong-scope", child="other")
    db.rollback()
    receipt = act("mark-edu")
    assert receipt.revision == 2 and receipt.corrected_at and receipt == act("mark-edu")
    obs = queries.attempt_observation(db, ctx, cid, qid, aid)
    assert obs.corrected_at == receipt.corrected_at and obs.review_state == "recorded"
    assert (
        obs.answer_verdict == "not_checked"
        and obs.error_kind == "unknown"
        and obs.first_error is None
    )
    assert obs.attempt_revision == 2
    for key in ("mark-edu", "stale-edu"):
        with pytest.raises(ConflictError):
            act(key, "withdraw")
        db.rollback()
    assert not act("clear-edu", "clear_correction", 2).corrected_at
    withdrawn = act("withdraw-edu", "withdraw", 3)
    assert withdrawn.withdrawn and withdrawn == act("withdraw-edu", "withdraw", 3)
    assert not db.get(MistakeAttempt, aid)
    assert db.get(MistakeAttempt, entries[2].attempt_id)
    assert len(sources.retained(db, ctx.family_id, cid, batch.batch_id)) == 2
    assert protected(db) == before
    with pytest.raises(NotFoundError):
        queries.attempt_observation(db, ctx, cid, qid, aid)


@pytest.mark.parametrize("count,extra", [(0, 0), (2, 0), (1, 1), (3, 2)])
def test_withdraw_locks_survivor_before_claim_and_rejects_contradiction(published, count, extra):
    from push_kids.mistakes import service
    from push_kids.mistakes.education_contracts import AttemptAction
    from push_kids.mistakes.models import MistakeAttempt, MistakeInventory, MistakeQuestion
    from push_kids.mistakes.schemas import ParentEntry
    from push_kids.platform.errors import ConflictError
    from sqlalchemy import event, select
    from sqlalchemy.dialects import mysql

    db, ctx, batch, entries = published
    cid, aid = batch.actor.child_id, entries[0].attempt_id
    qid = db.get(MistakeAttempt, aid).question_id
    q = db.get(MistakeQuestion, qid)
    ids = []
    for i in range(extra):
        body = ParentEntry(
            subject_id=q.subject_id,
            question=q.question,
            answer=str(i),
            occurred_at=q.occurred_at,
            confirmed_wrong=True,
            record_another_event=True,
        )
        ids.append(service.manual(db, ctx, cid, f"same-second-{i}", body, qid)["attempt_id"])
    q.attempt_count = count
    db.commit()
    revision = q.revision
    inventory = select(MistakeInventory.version).where(MistakeInventory.child_id == cid)
    version = db.scalar(inventory)
    trace = []

    def observe(conn, clause, multiparams, params, options):
        if clause.is_select:
            sql = " ".join(str(clause.compile(dialect=mysql.dialect())).split())
            if "FROM mistake_attempts " in sql and "ORDER BY mistake_attempts.occurred_at" in sql:
                trace.append("locked" if "FOR UPDATE" in sql and "LIMIT" in sql else "plain")
        elif clause.is_insert and clause.table.name == "edu_operations":
            trace.append("insert")

    def withdraw():
        return service.act_on_attempt(
            db,
            ctx,
            cid,
            qid,
            aid,
            "withdraw-guard-01",
            AttemptAction(action="withdraw", confirmed=True, expected_revision=1),
            operations(),
        )

    event.listen(db.get_bind(), "before_execute", observe)
    try:
        if count != extra + 1:
            with pytest.raises(ConflictError):
                withdraw()
            db.rollback()
            assert db.get(MistakeAttempt, aid) and entries[0].attempt_id == aid
            assert db.scalar(inventory) == version and q.revision == revision
            assert trace == ["locked"]
        else:
            assert withdraw().withdrawn
            db.expire_all()
            assert q.latest_id == max(ids) and q.attempt_count == extra
            assert db.scalar(inventory) == version + 1 and q.revision == revision + 1
            assert not db.get(MistakeAttempt, aid)
            assert trace == ["locked", "insert"]
    finally:
        event.remove(db.get_bind(), "before_execute", observe)


def test_counts_decide_and_stale_projection(published):
    from push_kids.mistakes import queries
    from push_kids.mistakes.education_contracts import Decide
    from push_kids.platform.errors import ConflictError

    db, ctx, batch, entries = published
    cid = batch.actor.child_id
    before = protected(db)

    def page(**kwargs):
        return queries.result_page(db, ctx, cid, batch.batch_id, 1, 1, limit=2, **kwargs)

    initial = page()
    from push_kids.material_analysis import service as material

    _, snapshot = material.batch_snapshot(db, batch.actor, batch.batch_id)
    assert [e.question_id for e in initial.items] == ["q1", "q2"]
    assert initial.counts.model_dump() == dict(
        saved=3, excluded=1, needs_review=2, missing_material=0
    )
    assert [e.question_id for e in page(cursor=initial.next_cursor).items] == ["q3", "q4"]
    assert page(outcome="excluded").counts == initial.counts

    def decide(key, index):
        return intake.decide_education(
            db,
            ctx,
            cid,
            batch.batch_id,
            entries[index].id,
            key,
            Decide(
                question_id=f"q{index + 1}",
                decision="wrong",
                subject_id=entries[index].subject_id,
                expected_revision=1,
                expected_input_revision=1,
            ),
            operations(),
        )

    item = decide("parent-edu", 4)
    assert item.outcome == "saved" and item.attempt_id and item.decision_revision == 2
    assert item == decide("parent-edu", 4)
    _, after = material.batch_snapshot(db, batch.actor, batch.batch_id)
    assert after.cancel_revision == snapshot.cancel_revision + 1
    with pytest.raises(ConflictError):
        material.bump_cancel(
            db, batch.actor, batch.batch_id, 1, expected_cancel_revision=snapshot.cancel_revision
        )
    db.rollback()
    with pytest.raises(ConflictError):
        decide("other-edu", 5)
    db.rollback()
    with pytest.raises(ConflictError):
        page()
    assert protected(db) == before


def test_readback_exact_role_and_graded_routes(published):
    from fastapi import FastAPI
    from fastapi.responses import JSONResponse
    from fastapi.testclient import TestClient
    from push_kids.mistakes.models import MistakeAttempt
    from push_kids.mistakes.router import build_router
    from push_kids.platform.context import request_context
    from push_kids.platform.dependencies import get_db
    from push_kids.platform.errors import AppError

    db, ctx, batch, entry = published
    api = FastAPI()
    api.dependency_overrides[get_db] = lambda: db
    api.dependency_overrides[request_context] = lambda: ctx
    api.include_router(
        build_router(
            enabled=lambda req: req.headers.get("X-Client-Capabilities") == "education-2",
            registry=operations(),
        ),
        prefix="/api/v1",
    )

    @api.exception_handler(AppError)
    def rejected(request, exc):
        return JSONResponse({"code": exc.code}, status_code=exc.status_code)

    root = f"/api/v1/children/{batch.actor.child_id}/education"
    path = root + "/mistakes"
    aid = entry[0].attempt_id
    qid = db.get(MistakeAttempt, aid).question_id
    detail = f"{path}/{qid}/attempts/{aid}"
    with TestClient(api) as client:
        assert client.get(path).status_code == 409
        client.headers.update({"X-Client-Capabilities": "education-2"})

        def get(url, **params):
            result = client.get(url, params=params)
            assert result.status_code == 200
            assert result.json()["schema_version"] == "edu.2"
            return result.json()["data"]

        assert client.get(path + "?limit=2&limit=1").status_code == 422
        assert client.get(path + "?offset=1").status_code == 422
        assert get(detail + "/fields/student_answer")["value"]["text"] == "8−6=2"
        assert get(detail + "/fields/correction")["value"]["text"] == "8+8=16"
        assert get(detail)["corrected_at"] is None
        assert get(detail + "/sources", limit=1)["next_cursor"]
        assert get(detail + "/eligibility")["subject_id"] == entry[0].subject_id
        assert get(detail + "/links")["next_cursor"] is None
        assert get(f"{path}/{qid}/attempts")["items"][0]["attempt_id"] == aid
        assert client.get(f"{path}/{qid}/attempts/{entry[1].attempt_id}").status_code == 404
        receipt = root + f"/batches/{batch.batch_id}/mistake-results"
        assert get(receipt, revision=1, decision_revision=1)["counts"]["saved"] == 3
        assert get(receipt + "/" + entry[0].id, revision=1)["mistake_id"] == qid
        for group in ("time", "knowledge"):
            page = get(path, limit=2, group_by=group)
            assert page["total_questions"] == 3 and page["next_cursor"]
            tail = get(path, limit=2, group_by=group, cursor=page["next_cursor"])
            assert len({i["mistake_id"] for i in page["items"] + tail["items"]}) == 3
        assert (
            client.post(
                root + "/mistake-batches",
                headers={"Idempotency-Key": "no-media"},
                json={
                    "subject_hint_id": None,
                    "occurred_at": "2026-01-01T12:00:00Z",
                    "expected_media_count": 1,
                },
            ).status_code
            == 409
        )


def test_cancel_only_pending_and_no_resurrection(published):
    from push_kids.material_analysis import service as material
    from push_kids.mistakes.education_models import EducationMistakeEntry as Entry
    from push_kids.mistakes.models import MistakeAttempt
    from sqlalchemy import select

    db, ctx, batch, entries = published
    before = protected(db)
    _, view = material.batch_snapshot(db, batch.actor, batch.batch_id, lock=True)
    from push_kids.material_analysis.cancellation import cancel_pending
    from push_kids.material_analysis.contracts import CancelPending
    from push_kids.mistakes import queries
    from push_kids.persistence.education_operations import Operations
    from push_kids.platform.errors import ConflictError

    aid = entries[0].attempt_id
    qid = db.get(MistakeAttempt, aid).question_id

    def stop(conn, scope, sid):
        sub, job = material.lock_batch(conn, scope, sid)
        job.state = "cancelled"
        sub.state = "cancelled"

    body = CancelPending(
        expected_revision=1,
        expected_proposal_revision=view.proposal_revision,
        expected_decision_revision=view.decision_revision,
        expected_cancel_revision=view.cancel_revision,
    )

    def cancel(command):
        return cancel_pending(
            db,
            batch.actor,
            batch.batch_id,
            command,
            "cancel-edu",
            registry=Operations({"cancelPending"}),
            cancel_learning=None,
            cancel_mistake=intake.cancel_pending,
            stop_job=stop,
        )

    for name in body.model_fields_set:
        with pytest.raises(ConflictError):
            cancel(body.model_copy(update={name: getattr(body, name) + 1}))
        assert len(list(db.scalars(select(Entry)))) == 6
    assert cancel(body).phase == "cancelled"
    assert cancel(body).phase == "cancelled"
    assert (
        queries.attempt_field(db, ctx, batch.actor.child_id, qid, aid, "student_answer").value.text
        == "8−6=2"
    )
    assert sorted(db.scalars(select(Entry.outcome))) == ["excluded", "saved", "saved", "saved"]
    assert len(list(db.scalars(select(MistakeAttempt)))) == 3
    assert protected(db) == before


def test_process_verdict_requires_visible_work_and_current_authorization():
    from push_kids.mistakes.assisted import disposition

    bare = unit("q1", 1, "11")
    checked = checked_item(bare, "wrong")
    assert disposition(binding(), bare[0], checked, assisted_enabled=True, process="incorrect") == (
        "needs_review",
        "invalid_evidence",
    )
    assert disposition(binding("parent_designated"), bare[0], checked, process="correct") == (
        "needs_review",
        "invalid_evidence",
    )


def test_only_verified_previous_sibling_can_be_inherited():
    from push_kids.mistakes.assisted import inherited_error
    from push_kids.mistakes.education_contracts import FirstError

    first = unit("q1", 1, "11", working="5+5=11")[0]
    second = unit("q2", 1, "13", working="11+2=13")[0]
    q1 = first[0].model_copy(update={"parent_question_id": "group"})
    q2 = second[0].model_copy(update={"parent_question_id": "group"})
    previous = FirstError(question_id="q1", source_id="q1-working", quote="5+5=11", rule="5+5=10")
    assert inherited_error(q2, q1, previous)
    assert not inherited_error(q1, q2, previous)
    assert not inherited_error(q2.model_copy(update={"parent_question_id": "other"}), q1, previous)
    assert not inherited_error(q2, q1, None)


def test_retry_only_unresolved_service_failure_and_roll_back_rejected_scopes(published):
    from push_kids.material_analysis import service as material
    from push_kids.material_analysis.contracts import Retry
    from push_kids.persistence.education_operations import Operations
    from push_kids.platform.errors import ConflictError

    db, _, batch, entries = published
    before = protected(db)
    dispatched = []

    def enqueue(conn, scope, sid, revision, question_ids):
        sub, job = material.lock_batch(conn, scope, sid)
        assert sub.state == "queued" and job.attempts == 1
        job.state = "queued"
        dispatched.append(question_ids)

    def retry(ids):
        return intake.retry_mistake(
            db,
            batch.actor,
            batch.batch_id,
            "retry-edu",
            Retry(expected_revision=1, question_ids=ids),
            registry=Operations({"retryPending"}),
            enqueue=enqueue,
            assisted_enabled=True,
        )

    for ids in [["q1"], ["q4"], ["q5"], ["q1", "q6"]]:
        with pytest.raises(ConflictError):
            retry(ids)
        db.rollback()
    assert retry([]).phase == "queued"
    assert retry([]).phase == "queued"
    assert dispatched == [["q6"]]
    assert protected(db) == before


def test_subject_disabled_during_check_does_not_discard_other_subjects(located):
    from push_kids.mistakes.education_contracts import Observation
    from push_kids.mistakes.education_models import EducationMistakeEntry as Entry
    from push_kids.persistence.models import Subject
    from sqlalchemy import select

    db, ctx, batch, stage, reads, params = located
    target = db.scalar(
        select(Subject).where(
            Subject.family_id == ctx.family_id,
            Subject.child_id == batch.actor.child_id,
            Subject.name == "英语",
        )
    )
    target.active = False
    db.commit()
    intake.publish_checks(db, batch, stage, reads, **params, assisted_enabled=True)
    db.commit()
    records = list(db.scalars(select(Entry).order_by(Entry.reading_order)))
    assert records[0].attempt_id and records[2].attempt_id
    skipped = Observation.model_validate_json(records[1].observation)
    assert skipped.outcome == "needs_review" and skipped.subject_resolution == "unconfigured"
    assert skipped.subject_id is None and skipped.attempt_id is None


def test_edit_unsettled_keeps_saved_historical_evidence(published):
    from push_kids.material_analysis.contracts import AssignSubject, QuestionEdit
    from push_kids.material_analysis.edits import edit_question
    from push_kids.mistakes import queries
    from push_kids.mistakes.education_models import EducationMistakeEntry as Entry
    from push_kids.mistakes.models import MistakeAttempt
    from push_kids.persistence.education_operations import Operations
    from sqlalchemy import select

    db, ctx, batch, entries = published
    cid = batch.actor.child_id
    aid = entries[0].attempt_id
    qid = db.get(MistakeAttempt, aid).question_id
    result = edit_question(
        db,
        ctx,
        cid,
        batch.batch_id,
        "q5",
        "edit-item",
        QuestionEdit(
            expected_revision=1,
            change=AssignSubject(action="assign_subject", subject_id=entries[1].subject_id),
        ),
        registry=Operations({"editQuestion"}),
        invalidate=intake.invalidate,
        cancel_learning=None,
    )
    assert result.revision == 2
    assert db.get(MistakeInput, batch.batch_id).revision == 2
    assert sorted(db.scalars(select(Entry.outcome))) == ["excluded", "saved", "saved", "saved"]
    assert queries.attempt_field(db, ctx, cid, qid, aid, "correction").value.text == "8+8=16"


def test_page_query_count_is_independent_of_page_size_and_scope(published):
    from push_kids.material_analysis.queries import InvalidCursor
    from push_kids.mistakes import queries
    from sqlalchemy import event

    db, ctx, batch, entries = published
    cid = batch.actor.child_id
    statements = []

    def record(conn, cursor, statement, params, context, many):
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(len(statement))

    def fetch(size, **options):
        statements.clear()
        result = queries.result_page(db, ctx, cid, batch.batch_id, 1, 1, limit=size, **options)
        return result, len(statements)

    engine = db.get_bind()
    event.listen(engine, "before_cursor_execute", record)
    try:
        first, small = fetch(1)
        full, large = fetch(50)
        assert small == large and small <= 8 and len(full.items) == 6
        assert len(full.model_dump_json().encode()) < 65500
        with pytest.raises(InvalidCursor):
            fetch(1, cursor=first.next_cursor, subject_id=entries[1].subject_id)
    finally:
        event.remove(engine, "before_cursor_execute", record)


def test_parent_can_explicitly_restore_verified_exclusion_only_once(published):
    from push_kids.material_analysis import service as material
    from push_kids.mistakes.education_contracts import Decide
    from push_kids.mistakes.models import MistakeAttempt
    from push_kids.platform.errors import ConflictError
    from sqlalchemy import select

    db, ctx, batch, entries = published
    excluded = entries[3]
    assert excluded.outcome == "excluded" and not excluded.attempt_id
    before = protected(db)

    def decide(key, version, action="wrong"):
        return intake.decide_education(
            db,
            ctx,
            batch.actor.child_id,
            batch.batch_id,
            excluded.id,
            key,
            Decide(
                question_id="q4",
                subject_id=excluded.subject_id,
                decision=action,
                expected_revision=version,
                expected_input_revision=1,
            ),
            operations(),
        )

    with pytest.raises(ConflictError):
        decide("not-wrong", 1, "correct")
    db.rollback()
    with pytest.raises(ConflictError):
        decide("restore-stale", 2)
    db.rollback()
    _, job = material.lock_batch(db, batch.actor, batch.batch_id)
    job.state = "running"
    db.flush()
    with pytest.raises(ConflictError):
        decide("restore-busy", 1)
    db.rollback()
    saved = decide("restore-once", 1)
    assert saved.outcome == "saved" and saved.decision_revision == 2
    assert saved == decide("restore-once", 1)
    with pytest.raises(ConflictError):
        decide("restore-again", 2)
    db.rollback()
    assert db.get(MistakeAttempt, saved.attempt_id).basis == "parent_confirmed"
    assert len(db.scalars(select(MistakeAttempt.id)).all()) == 4
    assert protected(db) == before


def test_reopen_parent_exclusion_requires_fresh_parent_command(published):
    from push_kids.mistakes.education_contracts import Decide
    from push_kids.platform.errors import ConflictError, ForbiddenError

    db, ctx, batch, entries = published
    unresolved = entries[4]
    before = protected(db)

    def decide(key, action, revision, actor=ctx):
        return intake.decide_education(
            db,
            actor,
            batch.actor.child_id,
            batch.batch_id,
            unresolved.id,
            key,
            Decide(
                question_id="q5",
                subject_id=unresolved.subject_id,
                decision=action,
                expected_revision=revision,
                expected_input_revision=1,
            ),
            operations(),
        )

    excluded = decide("parent-excludes", "correct", 1)
    assert excluded.outcome == "excluded" and not excluded.attempt_id
    with pytest.raises(ForbiddenError):
        decide(
            "viewer-reopens",
            "wrong",
            2,
            RequestContext(ctx.family_id, None, None, None, role="viewer"),
        )
    db.rollback()
    with pytest.raises(ConflictError):
        decide("stale-reopens", "wrong", 1)
    db.rollback()
    restored = decide("parent-reopens", "wrong", 2)
    assert restored.outcome == "saved" and restored.attempt_id and restored.decision_revision == 3
    assert restored == decide("parent-reopens", "wrong", 2)
    assert protected(db) == before


def _count_reads(db, call):
    from sqlalchemy import event

    statements = []

    def record(conn, cursor, statement, params, context, many):
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(len(statement))

    engine = db.get_bind()
    event.listen(engine, "before_cursor_execute", record)
    try:
        return call(), len(statements)
    finally:
        event.remove(engine, "before_cursor_execute", record)


def test_education_read_budget_exact_sources(published):
    from push_kids.mistakes import queries
    from push_kids.mistakes.models import MistakeAttempt

    db, ctx, batch, entries = published
    aid = entries[0].attempt_id
    qid = db.get(MistakeAttempt, aid).question_id
    page, count = _count_reads(
        db, lambda: queries.attempt_sources(db, ctx, batch.actor.child_id, qid, aid, 20, None)
    )
    assert page.items and count <= 8


@pytest.mark.parametrize("stem", ["问" * 300, '🧮"\\' * 100])
def test_education_read_budget_long_chinese_group_pages(published, stem):
    import json

    from push_kids.mistakes import queries
    from push_kids.mistakes.models import MistakeAttempt, MistakeKnowledgeLink, MistakeQuestion
    from push_kids.mistakes.router import _envelope
    from push_kids.persistence.models import new_id

    db, ctx, batch, entries = published
    cid = batch.actor.child_id
    scope = dict(family_id=ctx.family_id, child_id=cid)
    subject = entries[0].subject_id
    concept = new_id()
    identities = {new_id(): new_id() for _ in range(51)}
    for qid, aid in identities.items():
        db.add(
            MistakeQuestion(
                **scope,
                id=qid,
                subject_id=subject,
                subject_name="数学",
                question=stem,
                stem_hash="a" * 64,
                occurred_at=batch.occurred_at,
                latest_id=aid,
                attempt_count=1,
            )
        )
    db.flush()
    for qid, aid in identities.items():
        db.add(
            MistakeAttempt(
                **scope,
                id=aid,
                question_id=qid,
                input_id=new_id(),
                occurred_at=batch.occurred_at,
                input_revision=1,
                source_item_key="manual",
                basis="parent",
            )
        )
        db.add(
            MistakeKnowledgeLink(
                **scope, question_id=qid, concept_id=concept, name="点" * 100, target_json="{}"
            )
        )
    db.commit()
    seen = []
    cursor = None
    versions = set()
    for _ in range(51):
        page, reads = _count_reads(
            db,
            lambda cursor=cursor: queries.cards(
                db,
                ctx,
                cid,
                limit=50,
                cursor=cursor,
                subject_id=subject,
                concept_id=concept,
                unmatched=False,
                review_state=None,
                start=None,
                end=None,
                group_by="knowledge",
            ),
        )
        assert page.total_questions == 51 and all(x.group_count == 51 for x in page.items)
        assert page.items and reads <= 8
        assert (
            len(json.dumps(_envelope(page), ensure_ascii=False, separators=(",", ":")).encode())
            <= 65536
        )
        versions.add(page.snapshot)
        seen.extend(x.mistake_id for x in page.items)
        cursor = page.next_cursor
        if not cursor:
            break
    assert seen == sorted(identities, reverse=True) and len(versions) == 1 and not cursor


def test_purge_education_is_scoped_transactional_and_preserves_legacy(published):
    from push_kids.mistakes import sources
    from push_kids.mistakes.education_models import (
        EducationAttemptDetail,
        EducationAttemptSource,
        EducationMistakeEntry,
    )
    from push_kids.mistakes.models import MistakeAttempt, MistakeQuestion, MistakeSource
    from push_kids.persistence.models import Child, Family
    from push_kids.platform.errors import ConflictError
    from sqlalchemy import func, select

    db, ctx, batch, _ = published
    family, child = ctx.family_id, batch.actor.child_id

    def count():
        return tuple(
            db.scalar(select(func.count()).select_from(t))
            for t in (
                EducationAttemptSource,
                EducationAttemptDetail,
                EducationMistakeEntry,
                MistakeQuestion,
                MistakeAttempt,
                MistakeSource,
            )
        )

    before = count()
    assert all(before)
    db.info["education_schema_ready"] = False
    sources.purge_education(db, family, None)
    assert count() == before
    db.info["education_schema_ready"] = True
    for wrong in [
        ("other", None),
        (family, ""),
        (family, "other"),
        (family.upper(), child),
        (family, child),
        (family, None),
    ]:
        with pytest.raises(ConflictError):
            sources.purge_education(db, *wrong)
        assert count() == before
    for target in (child, None):
        if target is None:
            household = db.get(Family, family) or Family(id=family, display_name="fixture")
            household.status = "deleting"
            db.add(household)
        else:
            db.get(Child, child).deleting = True
        db.flush()
        sources.purge_education(db, family, target)
        sources.purge_education(db, family, target)
        assert count() == (0, 0, 0, *before[3:])
        db.rollback()
        assert count() == before


def test_retry_rechecks_only_authorized_missed_unit_with_original_sources(published, located):
    from datetime import timedelta

    from push_kids.agent_processing.mistake_evidence import Comparisons, Solutions
    from push_kids.material_analysis import service as material
    from push_kids.material_analysis.contracts import Retry
    from push_kids.mistakes import queries
    from push_kids.persistence.education_operations import Operations
    from push_kids.platform.time import utcnow

    from tests.unit.test_assisted_mistake_check import check, solve

    db, ctx, batch, entries = published
    _, _, _, full, returned, _ = located
    stage = full.model_copy(update={"keys": [full.keys[-1]]})

    def enqueue(conn, scope, sid, revision, ids):
        assert ids == ["q6"]
        _, job = material.lock_batch(conn, scope, sid)
        job.state = "queued"

    response = intake.retry_mistake(
        db,
        batch.actor,
        batch.batch_id,
        "retry-answer",
        Retry(expected_revision=1, question_ids=["q6"]),
        registry=Operations({"retryPending"}),
        enqueue=enqueue,
        assisted_enabled=True,
    )
    batch = batch.model_copy(update={"proposal_revision": response.proposal_revision})
    sub, job = material.lock_batch(db, batch.actor, batch.batch_id)
    sub.state = "analyzing"
    job.state = "running"
    job.attempts += 1
    job.lease_until = utcnow() + timedelta(minutes=2)
    db.commit()
    db.refresh(job, attribute_names=["lease_until"])
    from push_kids.material_analysis.queries import StaleRevision

    claim = dict(job_id=job.id, attempt=job.attempts, lease=job.lease_until)
    with pytest.raises(StaleRevision):
        intake.publish_checks(db, batch, stage, returned[-1:], **claim, assisted_enabled=True)
    db.rollback()
    material.resume_analysis(db, batch, **claim)
    db.commit()
    _, _, nodes = material.get_evidence(db, batch.actor, batch.batch_id, 1, ["q6"], lock=True)
    _, eligible = prepare_question_checks(
        batch, stage, {"q6": nodes["q6"][1]}, returned[-1:], page_count=2, assisted_enabled=True
    )
    candidate = eligible[0].model_dump()
    db.commit()
    intake.publish_checks(
        db,
        batch,
        stage,
        returned[-1:],
        job_id=job.id,
        attempt=job.attempts,
        lease=job.lease_until,
        assisted_enabled=True,
        solutions=Solutions.model_validate({"items": [solve(candidate)]}),
        comparisons=Comparisons.model_validate({"items": [check(candidate)]}),
    )
    db.commit()
    result = queries.result_observation(
        db, ctx, batch.actor.child_id, batch.batch_id, 1, entries[-1].id
    )
    assert result.answer_verdict == "incorrect" and result.outcome == "saved"
    assert result.first_error is None and result.error_kind == "unknown"
    assert (
        queries.result_page(db, ctx, batch.actor.child_id, batch.batch_id, 1, 2).counts.saved == 4
    )


def test_legacy_null_original_is_not_new_blank_or_correction(app, client, child, family_headers):
    from push_kids.mistakes import queries

    from tests.integration.test_mistake_notebook import create

    item = create(client, family_headers, child["id"], answer=None)
    with app.state.database.session_factory() as db:
        obs = queries.attempt_observation(
            db,
            RequestContext(family_headers["X-Family-ID"], None, None, None),
            child["id"],
            item["id"],
            item["attempt_id"],
        )
        assert obs.legacy and not obs.question_id and not obs.field_roles
        assert obs.answer_verdict == obs.process_verdict == "legacy_unknown"
        assert obs.corrected_at is None


def test_current_observation_and_summary_never_expose_non_saved_formal_ids(published):
    from push_kids.mistakes import queries
    from push_kids.mistakes.education_contracts import Observation
    from pydantic import ValidationError

    db, ctx, batch, entries = published
    obs = queries.result_observation(
        db, ctx, batch.actor.child_id, batch.batch_id, 1, entries[4].id
    )
    for field, value in [("attempt_id", "fake"), ("mistake_id", "fake"), ("attempt_revision", 1)]:
        with pytest.raises(ValidationError):
            Observation.model_validate({**obs.model_dump(), field: value})
        with pytest.raises(ValidationError):
            queries.entry_summary(obs.model_copy(update={field: value}))


def test_reencoded_pixels_same_shanghai_day_require_explicit_second_event(
    uploaded, client, family_headers
):
    from push_kids.agent_processing import mistake_jobs
    from push_kids.material_analysis.queries import StaleRevision
    from push_kids.mistakes.education_contracts import MistakeStart

    db, ctx, cid, sid, body = uploaded

    def submit(batch_id, key, request):
        return intake.recognize_education(
            db,
            ctx,
            cid,
            batch_id,
            key,
            request,
            operations(),
            snapshots=snapshots,
            assisted_enabled=True,
        )

    submit(sid, "first-recognition", body)
    draft = intake.start_education(
        db,
        ctx,
        cid,
        "second-upload",
        MistakeStart(
            occurred_at="2026-01-01T21:00:00+08:00", subject_hint_id=None, expected_media_count=2
        ),
        operations(),
    )
    for n in range(2):
        response = client.post(
            f"/api/v1/submissions/{draft.batch_id}/media",
            headers=family_headers,
            files={"file": ("sample.jpg", b"\xff\xd8\xff" + bytes([n + 10]), "image/jpeg")},
        )
        assert response.status_code == 200
    with pytest.raises(StaleRevision):
        submit(draft.batch_id, "pixel-repeat", body)
    db.rollback()
    assert not mistake_jobs.job_for_input(db, ctx.family_id, draft.batch_id)
    again = body.model_copy(update={"record_another_event": True})
    assert submit(draft.batch_id, "explicit-event", again).phase == "queued"
