"""Scope, atomic support edges and first confirmation. In-memory synthetic data only."""

from functools import partial

import pytest
from push_kids.agent_processing.textbook_chapter import TextbookResolver
from push_kids.bootstrap.analysis_completion import resolution_questions
from push_kids.curriculum_progress import domain as progress
from push_kids.knowledge import education_targets as targets
from push_kids.knowledge import textbook_definitions as definitions
from push_kids.knowledge.catalog_contracts import KnowledgeScope
from push_kids.knowledge.catalog_repository import reviewed_identities
from push_kids.knowledge.content_contracts import Point, Word
from push_kids.knowledge.content_templates import validate_content
from push_kids.knowledge.curriculum_directory_contracts import DirectoryRequest
from push_kids.knowledge.education_targets import (
    EducationSupport,
    EducationTarget,
    purge_education,
    read_occurrence_support,
    read_ordinals,
    read_points_page,
    read_support,
    read_support_page,
    read_targets,
    stage_target,
)
from push_kids.knowledge.identity import education_identity_key, family_catalog_scope
from push_kids.knowledge.identity_models import DefinitionMap, KnowledgeConceptDefinition
from push_kids.knowledge.ordered_collections import (
    read_complete_content,
    read_content_part,
    store_content,
)
from push_kids.material_analysis.models import MaterialInput, MaterialQuestion, MaterialSource
from push_kids.material_analysis.nodes import insert_nodes, load_nodes
from push_kids.persistence.models import (
    Child,
    Family,
    LearningRecord,
    LearningSubmission,
    ReviewFeedback,
    ReviewItem,
    Subject,
)
from push_kids.platform.errors import ConflictError, ConsentRequiredError, NotFoundError
from sqlalchemy import event, func, insert, select
from sqlalchemy.dialects import mysql

from tests.contract.test_education_curriculum_resolution import ACTOR, LINE_MATERIAL, NOW, sample
from tests.integration.test_textbook_definitions import hint, scope_for
from tests.integration.test_textbook_definitions import point as old_point
from tests.unit.test_knowledge_content_templates import hanzi, math, poem, sentence


def count(db, model):
    return db.scalar(select(func.count()).select_from(model))


def assert_no_formal_writes(db):
    for model in (LearningRecord, ReviewItem, ReviewFeedback):
        assert count(db, model) == 0


def seed(db, scope, *, prefix=""):
    resolver, req, _, args = sample(mode="timeout", subject_id=scope.subject_id)
    target = req.targets[0]
    result = resolver.resolve(ACTOR, req).items[0]
    tenant = dict(family_id=scope.family_id, child_id=scope.child_id)
    # Independent physical positions, even when the two diagrams have identical labels.
    original = "\n".join([LINE_MATERIAL, LINE_MATERIAL])
    db.execute(
        insert(LearningSubmission),
        [dict(tenant, id=prefix + "batch", occurred_at=NOW, input_text=original)],
    )
    db.execute(
        insert(MaterialInput),
        [
            dict(
                tenant,
                id=prefix + "input",
                submission_id=prefix + "batch",
                revision=1,
                proposal_revision=1,
                decision_revision=0,
                actor_id="local",
                authorization="manual_confirm",
                digest="a" * 64,
                phase="ready",
                text_snapshot=original,
                active=True,
            )
        ],
    )
    sources = {}
    points = []
    for n in (1, 2):
        qid, physical, sid = f"q{n}", f"{prefix}row{n}", f"{prefix}s{n}"
        db.execute(
            insert(MaterialQuestion),
            [
                dict(
                    tenant,
                    id=physical,
                    input_id=prefix + "input",
                    question_id=qid,
                    reading_order=n,
                    subject_id=scope.subject_id,
                    subject_resolution="resolved",
                    transcription_status="readable",
                    statement=LINE_MATERIAL,
                )
            ],
        )
        start = (n - 1) * (len(LINE_MATERIAL) + 1)
        ref = args["questions"]["q"][1][0].model_copy(
            update={
                "source_id": sid,
                "question_id": qid,
                "start": start,
                "end": start + len(LINE_MATERIAL),
                "quote": original[start : start + len(LINE_MATERIAL)],
            }
        )
        db.execute(
            insert(MaterialSource),
            [
                dict(
                    tenant,
                    id=sid,
                    question_row_id=physical,
                    ordinal=1,
                    source_ref=ref.model_dump_json(),
                )
            ],
        )
        sources[sid] = (qid, physical, n)
        points.append(
            Point(
                code=f"p{n}", name="计数", rule="核对端点", source_ids=[sid], support_group=f"g{n}"
            )
        )
    content = args["contents"]["content"].content.model_copy(
        update={"diagram_source_ids": list(sources)}
    )
    cid = store_content(db, scope, content, source_ids=list(sources), points=points)
    target = target.model_copy(
        update={
            "content_id": cid,
            "batch_id": prefix + "batch",
            "target_id": prefix + "t",
            "question_ids": ["q1", "q2"],
            "source_ids": list(sources),
            "focus": points,
        }
    )
    result = result.model_copy(
        update={"question_ids": target.question_ids, "target_id": target.target_id}
    )
    return dict(
        input_id=prefix + "input",
        proposal_revision=1,
        ordinal=1,
        target=target,
        result=result,
        semantic_key=None,
        sources=sources,
    )


def test_scoped_target_round_trip_exact_edges_budget_and_rollback(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        args = seed(db, scope)
        stage_target(db, scope, **args)
        assert set(
            db.execute(
                select(
                    EducationSupport.question_row_id,
                    EducationSupport.source_id,
                    EducationSupport.point_code,
                    EducationSupport.support_group,
                )
            )
        ) == {("row1", "s1", "p1", "g1"), ("row2", "s2", "p2", "g2")}
        read = dict(input_id="input", proposal_revision=1, target_ids=["t"])
        queries = []
        event.listen(db.connection(), "before_cursor_execute", lambda *a: queries.append(a[2]))
        assert read_targets(db, scope, **read) == {"t": (args["target"], args["result"], None)}
        assert len(queries) == 2 and "LIMIT" in queries[-1]
        queries.clear()
        edges = read_support(db, scope, **read)["t"]
        assert len(queries) == 3 and "LIMIT" in queries[-1]
        assert {edge[0] for edge in edges} == set(db.scalars(select(EducationSupport.id)))
        assert [edge[1:] for edge in edges] == [
            ("row1", "s1", 1, "p1", "g1"),
            ("row2", "s2", 2, "p2", "g2"),
        ]
        for change in ({"input_id": "other"}, {"proposal_revision": 2}, {"target_ids": ["T"]}):
            with pytest.raises(NotFoundError):
                read_targets(db, scope, **(read | change))
        for change in ({"family_id": "other"}, {"child_id": "other"}):
            with pytest.raises(NotFoundError):
                read_targets(db, scope.model_copy(update=change), **read)
        for ids in ([], ["t", "t"], [f"t{i}" for i in range(21)]):
            with pytest.raises(ValueError):
                read_targets(db, scope, **(read | {"target_ids": ids}))
        edge = db.get(EducationSupport, edges[0][0])
        edge.question_row_id = "row2"
        db.flush()
        with pytest.raises(ConflictError):
            read_support(db, scope, **read)
        db.delete(edge)
        db.flush()
        with pytest.raises(ConflictError):
            read_support(db, scope, **read)
        assert_no_formal_writes(db)
        db.rollback()
        assert count(db, EducationTarget) == count(db, EducationSupport) == 0


def test_purge_only_frozen_scope_deletes_edges_first_and_rolls_back(app, client):
    with app.state.database.session_factory() as db:
        for family in ["fam-1", "fam-2"]:
            db.add(Family(id=family, display_name="合成家庭"))
        db.flush()
        for family, cid in [("fam-1", "a"), ("fam-1", "b"), ("fam-2", "c")]:
            db.add(Child(id=cid, family_id=family, name="合成孩子"))
            db.flush()
            subject = Subject(family_id=family, child_id=cid, name="数学", kind="learning")
            db.add(subject)
            db.flush()
            scope = KnowledgeScope(
                family_id=family, child_id=cid, subject_id=subject.id, subject_name="数学"
            )
            stage_target(db, scope, **seed(db, scope, prefix=cid))
        db.commit()

        def check(children):
            assert set(db.scalars(select(EducationTarget.child_id))) == set(children)
            assert sorted(db.scalars(select(EducationSupport.child_id))) == sorted(children * 2)
            assert count(db, MaterialInput) == 3 and count(db, MaterialSource) == 6
            assert_no_formal_writes(db)

        for family, cid in [
            ("fam-1", "a"),
            ("fam-1", None),
            ("fam-2", "a"),
            ("fam-1", ""),
            ("", None),
        ]:
            with pytest.raises(ConflictError):
                purge_education(db, family, cid)
        check("abc")
        db.get(Child, "a").deleting = True
        db.commit()

        def fail_after_support(_conn, _cursor, sql, *args):
            if sql.startswith("DELETE FROM edu_targets"):
                raise RuntimeError("injected after edge deletion")

        event.listen(db.connection(), "before_cursor_execute", fail_after_support)
        with pytest.raises(RuntimeError, match="after edge"):
            purge_education(db, "fam-1", "a")
        event.remove(db.connection(), "before_cursor_execute", fail_after_support)
        assert count(db, EducationSupport) == 4
        db.rollback()
        check("abc")
        for _ in range(2):
            purge_education(db, "fam-1", "a")
            check("bc")
        db.rollback()
        check("abc")
        db.get(Family, "fam-1").status = "deleting"
        db.flush()
        for _ in range(2):
            purge_education(db, "fam-1", None)
            check("c")
        db.rollback()
        check("abc")


def test_legacy_schema_purge_never_touches_expansion_tables(tmp_path, monkeypatch):
    from pathlib import Path

    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine, inspect
    from sqlalchemy.orm import Session

    url = f"sqlite:///{tmp_path / 'legacy-0035.db'}"
    monkeypatch.setenv("PUSH_KIDS_DATABASE_URL", url)
    cfg = Config()
    cfg.set_main_option("script_location", str(Path(__file__).parents[2] / "apps/api/migrations"))
    command.upgrade(cfg, "20261212_0035")
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            assert (
                conn.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one()
                == "20261212_0035"
            )
            assert not any(name.startswith("edu_") for name in inspect(conn).get_table_names())
        # A checked legacy database is distinct from an unchecked application factory.
        sql = []
        event.listen(engine, "before_cursor_execute", lambda *a: sql.append(a[2]))
        with Session(engine, info={"education_schema_ready": False}, autobegin=False) as db:
            purge_education(db, "fam-1", None)
            purge_education(db, "fam-1", "a")
            assert not db.in_transaction()
        assert not sql
    finally:
        engine.dispose()


@pytest.mark.parametrize("chinese,mode", [(False, "timeout"), (True, "unrelated")])
def test_first_confirmation_is_scoped_reusable_and_atomic(app, child, chinese, mode):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child, "语文" if chinese else "数学")
        resolver, req, _, args = sample(mode=mode, subject_id=scope.subject_id, chinese=chinese)
        (item,) = resolver.resolve(ACTOR, req).items
        source = args["contents"]["content"]
        cid = store_content(db, scope, source.content, source_ids=["s"])
        content = read_content_part(db, scope.family_id, scope.child_id, cid)
        target = req.targets[0].model_copy(update={"content_id": cid})
        sources = {"s": ("q", args["questions"]["q"][1][0].quote)}
        prepared = definitions.prepare_education_definition(
            db, scope, target, content, target_sources=sources
        )
        assert not prepared.canonical_id and prepared.signature_version == 2
        assert prepared.kind == target.kind and item.origin.kind == "ai_personal"
        confirm = partial(definitions.confirm_education_definition, target_sources=sources)
        for invalid in (False, 1):
            with pytest.raises(ConsentRequiredError):
                confirm(db, scope, target, content, result=item, confirmed=invalid)
        for invalid_result in (
            item.model_copy(update={"target_id": "other"}),
            item.model_copy(update={"identity_state": "blocked"}),
            item.model_copy(update={"question_ids": ["other"]}),
        ):
            with pytest.raises(ConflictError):
                confirm(db, scope, target, content, result=invalid_result, confirmed=True)
        with pytest.raises(ConflictError):
            confirm(
                db,
                scope,
                target,
                content.model_copy(update={"content_revision": 2}),
                result=item,
                confirmed=True,
            )
        assert count(db, DefinitionMap) == count(db, KnowledgeConceptDefinition) == 0
        key = confirm(db, scope, target, content, result=item, confirmed=True)
        assert key.canonical_id and key.semantic_key == prepared.semantic_key
        identity = education_identity_key(family_catalog_scope(scope.family_id), key.semantic_key)
        assert reviewed_identities(db, scope, [key.semantic_key]) == {
            key.semantic_key: (
                key.canonical_id,
                identity,
                "连词成句" if chinese else "数线段",
                target.kind,
            )
        }
        assert (
            definitions.prepare_education_definition(
                db, scope, target, content, target_sources=sources
            )
            == key
        )
        with pytest.raises(ConflictError):
            confirm(db, scope, target, content, result=item, confirmed=True)
        mapping = db.scalar(select(DefinitionMap))
        mapping.reviewed = False
        db.flush()
        with pytest.raises(ConflictError):
            confirm(
                db,
                scope,
                target,
                content,
                result=item,
                confirmed=True,
                independent_from="另一个定义",
            )
        assert count(db, DefinitionMap) == count(db, KnowledgeConceptDefinition) == 1
        assert_no_formal_writes(db)
        db.rollback()
        assert count(db, DefinitionMap) == count(db, KnowledgeConceptDefinition) == 0


def test_reject_misbound_support_before_staging_any_write(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        args = seed(db, scope)
        for sources in ({}, {"s1": ("q1", "row1", 1), "s2": ("other", "row2", 2)}):
            with pytest.raises(ConflictError):
                stage_target(db, scope, **(args | {"sources": sources}))
        assert count(db, EducationTarget) == count(db, EducationSupport) == 0
        assert count(db, DefinitionMap) == count(db, KnowledgeConceptDefinition) == 0
        assert_no_formal_writes(db)


def _seed_sources(db, scope, args):
    ids = list(args["target"].question_ids)
    item = db.get(MaterialInput, args["input_id"])
    actor = ACTOR.model_copy(update={"family_id": scope.family_id, "child_id": scope.child_id})
    nodes = load_nodes(db, actor, item, ids, limit=20)
    return {r.source_id: (qid, r.quote) for qid, (_, (_, refs, _)) in nodes.items() for r in refs}


def test_similar_name_needs_explicit_difference_and_remains_separate(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        args = seed(db, scope)
        target = args["target"]
        content = read_content_part(db, scope.family_id, scope.child_id, target.content_id)
        db.add(
            KnowledgeConceptDefinition(
                scope_key="public",
                subject_name="数学",
                target_kind="math",
                concept_code="legacy",
                definition_signature="b" * 64,
                name="数线段",
                catalog_revision="old",
                structured_identity_json="{}",
                source_kind="controlled_rule",
                source_reference="旧规则",
            )
        )
        db.flush()
        confirm = partial(
            definitions.confirm_education_definition, target_sources=_seed_sources(db, scope, args)
        )
        with pytest.raises(ConsentRequiredError):
            confirm(db, scope, target, content, result=args["result"], confirmed=True)
        assert count(db, DefinitionMap) == 0
        key = confirm(
            db,
            scope,
            target,
            content,
            result=args["result"],
            confirmed=True,
            independent_from="限标记点作端点",
        )
        assert count(db, KnowledgeConceptDefinition) == 2 and count(db, DefinitionMap) == 1
        row = db.get(KnowledgeConceptDefinition, key.canonical_id)
        assert row.family_id == scope.family_id and row.source_reference == "限标记点作端点"
        assert_no_formal_writes(db)


def _page_data(db, scope, size):
    args = seed(db, scope)
    t = args["target"]
    points = [
        Point(code=code, support_group=group, source_ids=sources, name="计数", rule="核对端点")
        for code, group, sources in (
            ("A", "g", ["s2", "s1"]),
            ("a", "g", ["s1"]),
            ("A", "G", ["s1"]),
        )
    ]
    ids = []
    for i in range(size):
        tid = f"t{i:03}"
        ids.append(tid)
        target = t.model_copy(update={"target_id": tid, "focus": points if i else []})
        result = args["result"].model_copy(update={"target_id": tid})
        stage_target(db, scope, **(args | {"ordinal": i + 1, "target": target, "result": result}))
    return dict(input_id="input", proposal_revision=1, target_ids=ids)


def test_member_pages_and_grouped_points_are_bounded_and_stable(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        read = _page_data(db, scope, 400)
        ordinal_queries = []

        def capture_ordinal(*a):
            ordinal_queries.append(a[2])

        event.listen(db.connection(), "before_cursor_execute", capture_ordinal)
        ordinals = read_ordinals(db, scope, **(read | {"target_ids": read["target_ids"][::-1]}))
        event.remove(db.connection(), "before_cursor_execute", capture_ordinal)
        assert list(ordinals.items()) == [(tid, i + 1) for i, tid in enumerate(read["target_ids"])]
        assert len(ordinal_queries) == 1
        assert "edu_targets.proposal " not in ordinal_queries[0] and "LIMIT" in ordinal_queries[0]
        assert read_ordinals(db, scope, **(read | {"target_ids": ["t399", "t005"]})) == {
            "t005": 6,
            "t399": 400,
        }
        with pytest.raises(NotFoundError):
            read_ordinals(db, scope, **(read | {"proposal_revision": 2}))
        with pytest.raises(NotFoundError):
            read_ordinals(db, scope.model_copy(update={"family_id": "other"}), **read)
        with pytest.raises(ValueError):
            read_ordinals(db, scope, **(read | {"target_ids": ["t005", "t005"]}))
        expected = sorted(
            (r.reading_order, r.target_id, r.point_code or "", r.source_id, r.id)
            for r in db.scalars(select(EducationSupport))
        )
        points = sorted(
            (code, group, tid)
            for code, group in [("A", "G"), ("A", "g"), ("a", "g")]
            for tid in read["target_ids"][1:]
        )
        captures = []
        event.listen(db.connection(), "before_cursor_execute", lambda *a: captures.append(a[2:5]))
        for reader, keys in [(read_support_page, expected), (read_points_page, points)]:
            prior = None
            seen = []
            while True:
                captures.clear()
                page = reader(db, scope, **read, limit=50, after=prior)
                assert len(captures) == 1
                sql, params, ctx = captures[0]
                assert "LIMIT" in sql and "edu_targets.resolution" not in sql
                if reader is read_support_page:
                    assert "edu_targets.proposal " not in sql
                if len(seen) in (0, 50):
                    compiled = str(ctx.compiled.statement.compile(dialect=mysql.dialect()))
                    assert "LIMIT" in compiled
                    plan = [
                        row[-1]
                        for row in db.connection().exec_driver_sql(
                            "EXPLAIN QUERY PLAN " + sql, params
                        )
                    ]
                    for table in ("edu_targets", "edu_support"):
                        assert any(f"SEARCH {table} USING" in item for item in plan), plan
                        assert not any(item.startswith(f"SCAN {table}") for item in plan), plan
                assert len(page) <= 51 and len(page) == min(51, len(keys) - len(seen))
                for key, value in page[:50]:
                    if reader is read_points_page:
                        assert key[:2] == (value.code, value.support_group)
                        if key[:2] == ("A", "g"):
                            assert value.source_ids == ["s2", "s1"]
                    else:
                        assert (value[3], value[4] or "", value[2], value[0]) == (key[0], *key[2:])
                    seen.append(key)
                if len(page) <= 50:
                    break
                prior = seen[-1]
            assert seen == keys
            assert reader(db, scope, **read, after=seen[-1]) == []
        assert_no_formal_writes(db)


@pytest.mark.parametrize("reader", [read_support_page, read_points_page])
def test_page_anchor_must_belong_to_current_target_scope(app, child, reader):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        read = _page_data(db, scope, 3)
        anchor = reader(db, scope, **read, limit=1)[0][0]
        for forged in (anchor[:-1], (*anchor[:-1], "foreign"), (True, *anchor[1:])):
            with pytest.raises(ValueError):
                reader(db, scope, **read, after=forged)
        for limit in [0, True, 51]:
            with pytest.raises(ValueError):
                reader(db, scope, **read, limit=limit)
        for ids in ([], ["t000", "t000"], [f"t{i}" for i in range(401)]):
            with pytest.raises(ValueError):
                reader(db, scope, **(read | {"target_ids": ids}))
        for patch in (
            {"target_ids": ["t000", "other"]},
            {"target_ids": ["T000"]},
            {"proposal_revision": 2},
            {"input_id": "other"},
        ):
            with pytest.raises(NotFoundError):
                reader(db, scope, **(read | patch))
        for field in ("family_id", "child_id", "subject_id", "subject_name"):
            with pytest.raises(NotFoundError):
                reader(db, scope.model_copy(update={field: "other"}), **read)
        with pytest.raises(ValueError):
            reader(db, scope, **(read | {"target_ids": ["t002"]}), after=anchor)
        assert read_points_page(db, scope, **(read | {"target_ids": ["t000"]})) == []


def _word_case(db, scope, goal, action, boundary):
    resolver, req, _, _ = sample(mode="timeout", subject_id=scope.subject_id)
    (result,) = resolver.resolve(ACTOR, req).items
    value = Word(
        kind="word",
        template_version=1,
        lemma="apple",
        sense="苹果",
        part_of_speech="名词",
        pronunciation=None,
        collocations=[],
        example=None,
        translation=None,
        unit=None,
        theme=None,
        order=None,
        language="en",
        proper_name=False,
    )
    cid = store_content(db, scope, value, source_ids=["s"])
    view = read_content_part(db, scope.family_id, scope.child_id, cid)
    target = req.targets[0].model_copy(
        update={
            "kind": "word",
            "object": "apple",
            "goal": goal,
            "action": action,
            "boundary": boundary,
            "conditions": [],
            "content_id": cid,
        }
    )
    return target, view, result


@pytest.mark.parametrize(
    "goal,action,boundary",
    [
        ("把apple改成复数", "改成复数", "名词复数"),
        ("用apple造句", "造句", "例句"),
        ("读出apple", "读出", "词义"),
        ("朗读I eat an apple. 我吃一个苹果", "朗读", "例句"),
        ("判断apple（苹果）前a/an", "判断", "冠词"),
        ("把apple（苹果）改成名词单数", "改成名词单数", "名词单数"),
        ("解释apple指公司而不是苹果", "解释", "公司"),
    ],
)
def test_unproved_word_cannot_become_reviewed_definition(app, child, goal, action, boundary):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child, "英语")
        target, view, result = _word_case(db, scope, goal, action, boundary)
        evidence = {"s": ("q", goal)}
        with pytest.raises(ConflictError):
            definitions.prepare_education_definition(
                db, scope, target, view, target_sources=evidence
            )
        for supplied in ({}, {"word_sources": evidence}, {"target_sources": evidence}):
            with pytest.raises(ConflictError):
                definitions.confirm_education_definition(
                    db, scope, target, view, result=result, confirmed=True, **supplied
                )
        assert count(db, DefinitionMap) == count(db, KnowledgeConceptDefinition) == 0
        assert_no_formal_writes(db)


def test_legacy_same_name_meets_v2_requires_explicit_review(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        args = seed(db, scope)
        target = args["target"]
        view = read_content_part(db, scope.family_id, scope.child_id, target.content_id)
        old = old_point(name="数线段")
        before = definitions.prepare_textbook_definition(db, scope, old, hint()["focus"], hint())
        assert before.reason == "unregistered_identity" and before.supplement
        definitions.confirm_education_definition(
            db,
            scope,
            target,
            view,
            result=args["result"],
            confirmed=True,
            target_sources=_seed_sources(db, scope, args),
        )
        plan = definitions.prepare_textbook_definition(db, scope, old, hint()["focus"], hint())
        assert plan.reason == "client_upgrade_required" and not plan.ready and not plan.supplement
        with pytest.raises(ConflictError) as error:
            definitions.confirm_textbook_definition(
                db,
                scope,
                name="数线段",
                kind="math",
                confirmed=True,
                goal=hint()["goal"],
                boundary=hint()["boundary"],
                focus=hint()["focus"],
                evidence=hint()["focus"],
                independent_from="另一个定义",
            )
        assert error.value.code == "client_upgrade_required"
        assert count(db, DefinitionMap) == count(db, KnowledgeConceptDefinition) == 1
        assert_no_formal_writes(db)


def test_word_sense_requires_exact_sources_and_is_reusable_across_family_children(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child, "英语")
        task = ("认识apple的词义苹果", "认识", "水果词义")
        target, view, result = _word_case(db, scope, *task)
        confirm = definitions.confirm_education_definition
        for wrong in (
            {"s": ("other", task[0])},
            {"other": ("q", task[0])},
            {"s": ("q", "另一个词")},
            {},
        ):
            with pytest.raises(ConflictError):
                confirm(db, scope, target, view, result=result, confirmed=True, word_sources=wrong)
        assert count(db, DefinitionMap) == count(db, KnowledgeConceptDefinition) == 0
        sources = {"s": ("q", task[0])}
        with pytest.raises(ConflictError):
            confirm(
                db,
                scope,
                target,
                view,
                result=result,
                confirmed=True,
                word_sources=sources,
                target_sources=sources,
            )
        key = confirm(
            db, scope, target, view, result=result, confirmed=True, target_sources=sources
        )
        other = Child(family_id=scope.family_id, name="合成样本二")
        db.add(other)
        db.flush()
        sibling = scope_for(db, {"id": other.id}, "英语")
        target2, view2, result2 = _word_case(db, sibling, *task)
        assert (
            definitions.prepare_education_definition(
                db, sibling, target2, view2, word_sources=sources
            )
            == key
        )
        with pytest.raises(ConflictError):
            confirm(
                db, sibling, target2, view2, result=result2, confirmed=True, word_sources=sources
            )
        assert count(db, DefinitionMap) == count(db, KnowledgeConceptDefinition) == 1
        assert_no_formal_writes(db)


def test_prepare_and_confirm_accept_reordered_but_not_swapped_support(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        args = seed(db, scope)
        target = args["target"]
        view = read_content_part(db, scope.family_id, scope.child_id, target.content_id)
        one, two = target.focus
        swapped = target.model_copy(
            update={
                "focus": [
                    one.model_copy(update={"source_ids": ["s2"]}),
                    two.model_copy(update={"source_ids": ["s1"]}),
                ]
            }
        )
        sources = _seed_sources(db, scope, args)
        with pytest.raises(ConflictError):
            definitions.confirm_education_definition(
                db,
                scope,
                swapped,
                view,
                result=args["result"],
                confirmed=True,
                target_sources=sources,
            )
        reversed_target = target.model_copy(update={"focus": [two, one]})
        original = definitions.prepare_education_definition(
            db, scope, target, view, target_sources=sources
        )
        key = definitions.confirm_education_definition(
            db,
            scope,
            reversed_target,
            view,
            result=args["result"],
            confirmed=True,
            target_sources=sources,
        )
        assert original.semantic_key == key.semantic_key and key.canonical_id
        assert read_content_part(db, scope.family_id, scope.child_id, target.content_id) == view
        assert_no_formal_writes(db)


def test_occurrence_support_preserves_exact_physical_history_and_fails_closed(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        _page_data(db, scope, 14)
        edges = list(db.scalars(select(EducationSupport).order_by(EducationSupport.id).limit(50)))
        ids = [e.id for e in edges]
        assert len(ids) == 50
        sql = []
        event.listen(db.connection(), "before_cursor_execute", lambda *a: sql.append(a[2]))
        rows = read_occurrence_support(db, scope, support_ids=ids[::-1])
        assert len(sql) == 1 and "LIMIT" in sql[-1]
        assert "edu_targets.proposal" not in sql[-1] and "edu_targets.resolution" not in sql[-1]
        assert rows == {
            e.id: (
                "input",
                e.target_id,
                e.question_row_id,
                e.source_id,
                e.reading_order,
                e.point_code,
                e.support_group,
            )
            for e in edges
        }
        for invalid in ([], ids + ["extra"], ids[:1] * 2):
            with pytest.raises(ValueError):
                read_occurrence_support(db, scope, support_ids=invalid)
        with pytest.raises(NotFoundError):
            read_occurrence_support(db, scope, support_ids=[ids[0], "stale"])
        for field in ("child_id", "family_id", "subject_id"):
            with pytest.raises(NotFoundError):
                read_occurrence_support(
                    db, scope.model_copy(update={field: "other"}), support_ids=ids
                )
        edges[0].edge_digest = "0" * 64
        db.flush()
        with pytest.raises(ConflictError):
            read_occurrence_support(db, scope, support_ids=ids)
        assert_no_formal_writes(db)


@pytest.mark.parametrize(
    "mode,role,expected",
    [
        ("all", "stem", "scope_conflict"),
        ("all", "diagram", "scope_conflict"),
        ("later_shard", "stem", "scope_conflict"),
        ("shared_conflict", "diagram", "scope_conflict"),
        ("shared_matched", "stem", None),
        ("shared_other_subject", "stem", "missing_material"),
        ("shared_unreadable", "diagram", "missing_material"),
        ("shared_absent", "instruction", None),
        ("shared_answer", "stem", "invalid_evidence"),
        ("shared_wrong_owner", "stem", "invalid_evidence"),
        ("shared_wrong_text", "stem", "invalid_evidence"),
        ("shared_duplicate", "stem", "invalid_evidence"),
        ("child_only", "stem", "missing_material"),
        ("missing_link", "stem", "invalid_evidence"),
        ("wrong_version", "stem", "invalid_evidence"),
        ("matched", "stem", None),
        ("matched", "diagram", None),
    ],
)
def test_only_checked_parent_stem_and_diagram_affect_progress(app, child, mode, role, expected):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        tenant = dict(family_id=scope.family_id, child_id=scope.child_id)
        actor = ACTOR.model_copy(update=tenant | {"actor_id": "local"})
        _, req, calls, args = sample(subject_id=scope.subject_id)
        args["binding"] = args["binding"].model_copy(update={"actor": actor})
        q, refs, _ = args["questions"]["q"]
        wrong = "人教版数学五年级下册。"
        unavailable = mode in {"shared_other_subject", "shared_unreadable"}
        note = "数学一年级全一册" if mode in {"matched", "shared_matched"} or unavailable else wrong
        start = len(args["text"])
        args["text"] += note + wrong
        db.execute(
            insert(LearningSubmission),
            [dict(tenant, id="batch", occurred_at=NOW, input_text=args["text"])],
        )
        item = MaterialInput(
            **tenant,
            id="input",
            submission_id="batch",
            revision=1,
            proposal_revision=0,
            decision_revision=0,
            actor_id=actor.actor_id,
            authorization="manual_confirm",
            digest="d" * 64,
            phase="processing",
            text_snapshot=args["text"],
            active=True,
        )
        db.add(item)
        db.flush()
        shared = refs[0].model_copy(
            update={
                "source_id": "h",
                "question_id": "parent",
                "role": role,
                "quote": note,
                "start": start,
                "end": start + len(note),
            }
        )
        excluded = [
            shared.model_copy(
                update={
                    "source_id": r,
                    "role": r,
                    "quote": wrong,
                    "start": start + len(note),
                    "end": len(args["text"]),
                }
            )
            for r in ("answer", "annotation")
        ]
        parent_props = {"question_id": "parent", "source_count": 3, "statement": note}
        if mode == "shared_other_subject":
            parent_props["subject_id"] = scope_for(db, child, "语文").subject_id
        elif mode == "shared_unreadable":
            parent_props["transcription_status"] = "unreadable"
        parent = (
            q.model_copy(update=parent_props),
            [shared, *excluded],
            [],
        )
        child_node = (
            q.model_copy(
                update={
                    "parent_question_id": "parent",
                    "shared_source_ids": [] if mode == "shared_absent" else ["h"],
                    "reading_order": 2,
                }
            ),
            refs,
            [],
        )
        neighbor = (
            q.model_copy(update={"question_id": "other", "reading_order": 3, "statement": wrong}),
            [
                excluded[0].model_copy(
                    update={"question_id": "other", "source_id": "neighbor", "role": "stem"}
                )
            ],
            [],
        )
        insert_nodes(db, actor, item, [], [parent])
        insert_nodes(db, actor, item, [], [child_node, neighbor])
        if mode.startswith("shared_"):
            nodes, inherited = resolution_questions(
                db, args["binding"], input_id=item.id, decision_revision=0, question_ids=["q"]
            )
            assert set(nodes) == {"q"}
            assert nodes["q"][0].shared_source_ids == child_node[0].shared_source_ids
            assert inherited == {"q": [] if unavailable or mode == "shared_absent" else [shared]}
            changes = {
                "shared_answer": {"role": "answer"},
                "shared_wrong_owner": {"question_id": "other"},
                "shared_wrong_text": {"quote": "数学一年级全一册"},
            }
            if mode in changes:
                inherited["q"] = [shared.model_copy(update=changes[mode])]
            if mode == "shared_duplicate":
                inherited["q"].append(shared)
            args["shared_sources"] = inherited
        else:
            ids = ["q"] if mode in {"child_only", "later_shard"} else None
            rows = load_nodes(db, actor, item, ids, limit=20)
            if mode == "later_shard":
                rows.update(load_nodes(db, actor, item, ["parent"], limit=20))
            nodes = {key: pair[1] for key, pair in rows.items()}
        if mode == "missing_link":
            nodes["q"][0].shared_source_ids.clear()
        if mode == "wrong_version":
            p, refs, fields = nodes["parent"]
            nodes["parent"] = (p.model_copy(update={"revision": 2}), refs, fields)
        args["questions"] = nodes
        output = TextbookResolver(**args).resolve(actor, req)
        (result,) = output.items
        assert result.coverage_eligible is (expected is None)
        assert len(calls) == int(expected is None)
        page = args["directory"].read(DirectoryRequest(scope=req.book.book, cursor=None, limit=50))
        _, entries = progress.verify_directory(req.book, [page])
        proposal = progress.propose("pending", req.book, entries, req, output, 1)
        if expected:
            assert result.origin.reason_code == expected
            assert result.identity_state in {"blocked", "ambiguous"}
            assert not result.origin.citations and not result.canonical_id
            assert not proposal.proposed_chapter_id and not proposal.source_target_id
            if expected == "scope_conflict":
                assert proposal.issue == "scope_conflict" and not proposal.complete
        else:
            assert proposal.proposed_chapter_id == "ch1"
        assert_no_formal_writes(db)


def test_every_question_requires_direct_support_before_definition(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        args = seed(db, scope)
        target = args["target"]
        view = read_content_part(db, scope.family_id, scope.child_id, target.content_id)
        good = {"s1": ("q1", target.goal), "s2": ("q2", target.goal)}
        for call in (
            definitions.prepare_education_definition,
            partial(
                definitions.confirm_education_definition, result=args["result"], confirmed=True
            ),
        ):
            for evidence in ({}, {"word_sources": good}):
                with pytest.raises(ConflictError):
                    call(db, scope, target, view, **evidence)
            for wrong in (
                {"s2": ("q2", "其他题")},
                {"s2": ("q1", target.goal)},
                {"s3": ("q2", target.goal)},
                {"s2": ("q2", "")},
            ):
                with pytest.raises(ConflictError):
                    call(db, scope, target, view, target_sources=good | wrong)
        assert count(db, DefinitionMap) == count(db, KnowledgeConceptDefinition) == 0
        assert_no_formal_writes(db)


def _resolve_stored(db, scope, value, obj, action, conditions, goal, *, material=None):
    material = material or {"s": ("stem", goal)}
    cid = store_content(db, scope, value, source_ids=list(material))
    view, whole = read_complete_content(db, scope.family_id, scope.child_id, cid)
    actor = ACTOR.model_copy(update={"family_id": scope.family_id, "child_id": scope.child_id})
    resolver, req, _, args = sample(mode="timeout", subject_id=scope.subject_id)
    (pending,) = resolver.resolve(ACTOR, req).items
    q, refs, _ = args["questions"]["q"]
    text = ""
    evidence = []
    for sid, (role, quote) in material.items():
        start = len(text)
        text += quote
        evidence.append(
            refs[0].model_copy(
                update={
                    "role": role,
                    "source_id": sid,
                    "start": start,
                    "end": len(text),
                    "quote": text[start:],
                }
            )
        )
        text += "\n"
    args.update(
        subject_name=scope.subject_name,
        book=None,
        text=text,
        binding=args["binding"].model_copy(update={"actor": actor}),
        contents={cid: (view, whole) if view.part_count > 1 else view},
        questions={
            "q": (
                q.model_copy(update={"statement": text, "source_count": len(evidence)}),
                evidence,
                [],
            )
        },
    )
    target = req.targets[0].model_copy(
        update=dict(
            kind=value.kind,
            object=obj,
            action=action,
            conditions=conditions,
            goal=goal,
            content_id=cid,
            source_ids=list(material),
        )
    )
    request = req.model_copy(update={"book": None, "targets": [target]})
    (result,) = TextbookResolver(**args).resolve(actor, request).items
    return target, view, result, pending, actor, request, args


@pytest.mark.parametrize(
    "subject,obj,action,conditions,goal,positive,wrong",
    [
        ("语文", "清", "认读", [], "认读清", hanzi(), hanzi("晴")),
        (
            "语文",
            "春晓",
            "背诵",
            [],
            "背诵《春晓》",
            poem(title="春晓", lines=[]),
            poem(title="春日", lines=[]),
        ),
        (
            "英语",
            "Can I",
            "请求许可",
            ["原形"],
            "用Can I加动词原形请求许可",
            sentence(
                function="请求许可", canonical_pattern="Can I + V?", sentence=None, segments=[]
            ),
            sentence(),
        ),
        (
            "数学",
            "甲乙",
            "求解",
            ["相向"],
            "求解甲乙相向相遇",
            math("相遇", ["相向"], relations=["相遇"]),
            math("追及", ["相向"], relations=["追及"]),
        ),
    ],
)
def test_old_pending_cannot_register_different_task(
    app, child, subject, obj, action, conditions, goal, positive, wrong
):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child, subject)
        for content in (wrong, positive):
            target, view, result, old, *_ = _resolve_stored(
                db, scope, validate_content(content), obj, action, conditions, goal
            )
            prepare = partial(
                definitions.prepare_education_definition,
                db,
                scope,
                target,
                view,
                target_sources={"s": ("q", goal)},
            )
            confirm = partial(
                definitions.confirm_education_definition,
                db,
                scope,
                target,
                view,
                confirmed=True,
                target_sources={"s": ("q", goal)},
            )
            if content == wrong:
                assert result.identity_state == "ambiguous" and not result.coverage_eligible
                with pytest.raises(ConflictError):
                    prepare()
                with pytest.raises(ConflictError):
                    confirm(result=old)
                assert count(db, DefinitionMap) == count(db, KnowledgeConceptDefinition) == 0
            else:
                assert result.identity_state == "needs_confirmation"
                assert prepare().semantic_key == confirm(result=result).semantic_key
                assert count(db, DefinitionMap) == 1
        assert_no_formal_writes(db)


def _assert_unproved_task(db, scope, resolved):
    target, view, result, old, _, _, args = resolved
    refs = args["questions"]["q"][1]
    facts = {r.source_id: (r.question_id, r.quote) for r in refs}
    assert result.identity_state == "ambiguous" and not result.coverage_eligible
    with pytest.raises(ConflictError):
        definitions.prepare_education_definition(db, scope, target, view, target_sources=facts)
    with pytest.raises(ConflictError):
        definitions.confirm_education_definition(
            db, scope, target, view, result=old, confirmed=True, target_sources=facts
        )
    assert count(db, DefinitionMap) == count(db, KnowledgeConceptDefinition) == 0
    assert_no_formal_writes(db)


@pytest.mark.parametrize(
    "goal",
    [
        "以标记点为端点数线段",
        "图示 A──B（线段AB）。以标记点为端点数线段",
        "图示 A──C（线段AC），A、C共线。以标记点为端点数线段",
    ],
)
def test_diagram_role_alone_cannot_prove_the_proposed_geometry(app, child, goal):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        value = sample()[3]["contents"]["content"].content
        resolved = _resolve_stored(
            db,
            scope,
            value,
            "线段",
            "数",
            ["以标记点为端点"],
            goal,
            material={"s": ("diagram", goal)},
        )
        _assert_unproved_task(db, scope, resolved)


@pytest.mark.parametrize(
    "diagram,proved", [("图一", False), ("图示 A──B（线段AB），A、B共线。", True)]
)
def test_math_instruction_requires_original_figure_facts(app, child, diagram, proved):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        goal = "以标记点为端点数线段"
        original = {"task": ("instruction", goal), "s": ("diagram", diagram)}
        value = sample()[3]["contents"]["content"].content
        resolved = _resolve_stored(
            db, scope, value, "线段", "数", ["以标记点为端点"], goal, material=original
        )
        if not proved:
            _assert_unproved_task(db, scope, resolved)
            return
        target, view, result, _, _, _, args = resolved
        refs = args["questions"]["q"][1]
        facts = {r.source_id: (r.question_id, r.quote) for r in refs}
        assert result.identity_state == "needs_confirmation" and not result.coverage_eligible
        prepared = definitions.prepare_education_definition(
            db, scope, target, view, target_sources=facts
        )
        confirmed = definitions.confirm_education_definition(
            db, scope, target, view, result=result, confirmed=True, target_sources=facts
        )
        assert prepared.semantic_key == confirmed.semantic_key
        assert count(db, DefinitionMap) == 1
        assert_no_formal_writes(db)


@pytest.mark.parametrize("kind", ["poem", "hanzi", "math"])
def test_conflicting_instruction_cannot_authorize_an_old_proposal(app, child, kind):
    if kind == "math":
        subject = "数学"
        value = sample()[3]["contents"]["content"].content
        obj, action, conditions = "线段", "数", ["以标记点为端点"]
        goal, note = LINE_MATERIAL, "不要数线段，只判断哪些点共线"
    elif kind == "poem":
        subject = "语文"
        value = poem(title="合成诗", lines=[])
        obj, action, conditions = "合成诗", "背诵", []
        goal, note = "背诵《合成诗》", "不要求背诵，只读诗题"
    else:
        subject = "语文"
        value = hanzi()
        obj, action, conditions = "清", "认读", []
        goal, note = "认读清", "不要认读清，只练习笔顺"
    sources = {
        "s": ("diagram" if kind == "math" else "stem", goal),
        "note": ("instruction", note),
    }
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child, subject)
        resolved = _resolve_stored(
            db, scope, validate_content(value), obj, action, conditions, goal, material=sources
        )
        _assert_unproved_task(db, scope, resolved)


def test_complete_poem_requires_intact_bound_tail_on_each_read(app, child):
    from push_kids.knowledge.content_models import ContentPart

    with app.state.database.session_factory() as db:
        scope = scope_for(db, child, "语文")
        value = validate_content(
            poem(
                title="合成诗",
                lines=[
                    dict(line_no=i, text="春" * 299 + chr(0x4E00 + i), source_ids=["s"])
                    for i in range(1, 81)
                ],
            )
        )
        target, head, result, old, actor, req, args = _resolve_stored(
            db, scope, value, "合成诗", "背诵", [], "背诵《合成诗》"
        )
        # A valid storage round trip cannot prove a body from the title alone.
        assert result.identity_state == "ambiguous" and head.part_count == 2
        cid = target.content_id
        assert read_complete_content(db, scope.family_id, scope.child_id, cid) == (head, value)
        bad_tail = value.lines[-1].model_copy(update={"source_ids": ["not_selected"]})
        for broken in (
            head,
            (head, head.content),
            (head, value.model_copy(update={"lines": [*value.lines[:-1], bad_tail]})),
        ):
            args["contents"][cid] = broken
            (blocked,) = TextbookResolver(**args).resolve(actor, req).items
            assert (
                blocked.identity_state in {"blocked", "ambiguous"} and not blocked.coverage_eligible
            )
        sources = {"s": ("q", target.goal)}
        with pytest.raises(ConflictError):
            definitions.prepare_education_definition(
                db, scope, target, head, target_sources=sources
            )
        confirm = partial(
            definitions.confirm_education_definition,
            db,
            scope,
            target,
            head,
            result=old,
            confirmed=True,
            target_sources=sources,
        )
        tail = db.scalar(
            select(ContentPart).where(ContentPart.content_id == cid, ContentPart.part == 2)
        )
        original = tail.value
        tail.value = original.replace("春", "冬", 1)
        db.flush()
        with pytest.raises(ConflictError, match="内容片缺失或摘要不一致"):
            confirm()
        assert count(db, DefinitionMap) == 0
        tail.value = original
        db.flush()
        with db.begin_nested() as tx:
            db.delete(tail)
            db.flush()
            with pytest.raises(ConflictError, match="内容片缺失或摘要不一致"):
                confirm()
            tx.rollback()
        assert count(db, DefinitionMap) == 0
        assert read_complete_content(db, scope.family_id, scope.child_id, cid) == (head, value)
        with pytest.raises(ConflictError, match="目标与题目任务不符"):
            confirm()
        assert count(db, DefinitionMap) == 0
        assert_no_formal_writes(db)


def test_target_manifest_reads_all_subjects_in_one_indexed_pass(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        read = _page_data(db, scope, 400)
        alternate = scope_for(db, child, "语文")
        # Exercise only the manifest projection. Payload and support checks stay with read_targets.
        tail = db.get(EducationTarget, "t399")
        tail.subject_id = alternate.subject_id
        db.flush()
        captured = []

        def record(*args):
            captured.append(args[2:5])

        event.listen(db.connection(), "before_cursor_execute", record)
        rows = targets.read_target_manifest(
            db, scope.family_id, scope.child_id, input_id="input", proposal_revision=1
        )
        event.remove(db.connection(), "before_cursor_execute", record)
        assert rows == tuple(
            (i, scope.subject_id if i < 400 else alternate.subject_id, tid)
            for i, tid in enumerate(read["target_ids"], 1)
        )
        assert len(captured) == 1
        sql, params, context = captured[0]
        assert "LIMIT" in sql and 401 in params
        for column in (
            "edu_targets.proposal ",
            "edu_targets.resolution",
            "edu_targets.content_id",
            "edu_support",
        ):
            assert column not in sql
        mysql_sql = str(context.compiled.statement.compile(dialect=mysql.dialect()))
        assert "LIMIT" in mysql_sql and "ORDER BY edu_targets.ordinal" in mysql_sql
        plan = [
            row[-1] for row in db.connection().exec_driver_sql("EXPLAIN QUERY PLAN " + sql, params)
        ]
        assert any("SEARCH edu_targets USING INDEX" in line for line in plan), plan
        assert not any("SCAN edu_targets" in line or "TEMP B-TREE" in line for line in plan), plan
        # Prove that the 401st row is detected rather than silently truncated to 400.
        db.execute(
            insert(EducationTarget),
            [
                dict(
                    family_id=scope.family_id,
                    child_id=scope.child_id,
                    id="overflow",
                    input_id="input",
                    subject_id=scope.subject_id,
                    ordinal=401,
                    proposal_revision=1,
                    content_id=tail.content_id,
                    proposal="{}",
                    resolution="{}",
                )
            ],
        )
        for allow_empty in (False, True):
            with pytest.raises(ConflictError):
                targets.read_target_manifest(
                    db,
                    scope.family_id,
                    scope.child_id,
                    input_id="input",
                    proposal_revision=1,
                    allow_empty=allow_empty,
                )
        assert_no_formal_writes(db)


def test_target_manifest_cannot_be_proved_by_requested_subset(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        args = _page_data(db, scope, 21)
        subset = args["target_ids"][:20]
        assert list(read_ordinals(db, scope, **(args | {"target_ids": subset}))) == subset
        manifest = partial(
            targets.read_target_manifest,
            db,
            scope.family_id,
            scope.child_id,
            input_id="input",
            proposal_revision=1,
        )
        assert tuple(row[2] for row in manifest()) == tuple(args["target_ids"])
        for wrong in ({"input_id": "INPUT"}, {"input_id": "other"}, {"proposal_revision": 2}):
            with pytest.raises(NotFoundError):
                manifest(**wrong)
        for family, cid in ((scope.family_id.upper(), scope.child_id), (scope.family_id, "other")):
            with pytest.raises(NotFoundError):
                targets.read_target_manifest(db, family, cid, input_id="input", proposal_revision=1)
        for invalid in (True, 0, -1, 2147483648):
            with pytest.raises(ValueError):
                manifest(proposal_revision=invalid)
        for invalid in ("", "bad id", "x" * 37):
            with pytest.raises(ValueError):
                manifest(input_id=invalid)
        # A different child owns a real subject. An inner join could hide this final row.
        other = Child(family_id=scope.family_id, name="合成二")
        db.add(other)
        db.flush()
        alien = scope_for(db, {"id": other.id})
        last = db.get(EducationTarget, "t020")
        last.subject_id = alien.subject_id
        db.flush()
        with pytest.raises(ConflictError):
            manifest()
        last.subject_id = scope.subject_id
        last.ordinal = 22
        db.flush()
        with pytest.raises(ConflictError):
            manifest()
        last.ordinal = 0
        db.flush()
        with pytest.raises(ConflictError):
            manifest()
        last.ordinal = 21
        db.flush()
        assert len(manifest()) == 21
        assert_no_formal_writes(db)


def test_target_manifest_keeps_original_ids_and_versions_separate(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        args = seed(db, scope)
        stage_target(db, scope, **args)
        tid = "T.2-Key:upper"
        other = dict(args, proposal_revision=2)
        for key in ("target", "result"):
            other[key] = args[key].model_copy(update={"target_id": tid})
        stage_target(db, scope, **other)
        manifest = partial(
            targets.read_target_manifest, db, scope.family_id, scope.child_id, input_id="input"
        )
        assert manifest(proposal_revision=1) == ((1, scope.subject_id, "t"),)
        assert manifest(proposal_revision=2) == ((1, scope.subject_id, tid),)
        db.execute(
            insert(EducationTarget),
            [
                dict(
                    family_id=scope.family_id,
                    child_id=scope.child_id,
                    id="bad id",
                    input_id="input",
                    subject_id=scope.subject_id,
                    ordinal=2,
                    proposal_revision=2,
                    content_id=args["target"].content_id,
                    proposal="{}",
                    resolution="{}",
                )
            ],
        )
        with pytest.raises(ConflictError):
            manifest(proposal_revision=2)
        assert manifest(proposal_revision=1) == ((1, scope.subject_id, "t"),)
        assert_no_formal_writes(db)


def test_target_manifest_empty_is_explicit_and_strict(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        args = seed(db, scope)
        manifest = partial(
            targets.read_target_manifest,
            db,
            scope.family_id,
            scope.child_id,
            input_id="input",
            proposal_revision=1,
        )
        with pytest.raises(NotFoundError):
            manifest()
        with pytest.raises(NotFoundError):
            manifest(allow_empty=False)
        for invalid in (None, 0, 1, "true", [], {}):
            with pytest.raises(ValueError):
                manifest(allow_empty=invalid)
        assert manifest(allow_empty=True) == ()
        stage_target(db, scope, **args)
        assert manifest(allow_empty=True) == manifest() == ((1, scope.subject_id, "t"),)
        db.get(EducationTarget, "t").ordinal = 2
        db.flush()
        with pytest.raises(ConflictError):
            manifest(allow_empty=True)
        assert_no_formal_writes(db)


def test_target_manifest_collation_matches_cannot_be_swallowed_as_empty():
    # SQLite's NOCASE models an equality predicate that matched different bytes.
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    engine = create_engine("sqlite:///:memory:")
    with Session(engine) as db:
        sql = db.connection().exec_driver_sql
        sql(
            "CREATE TABLE subjects (id TEXT COLLATE NOCASE, family_id TEXT, "
            "child_id TEXT, kind TEXT)"
        )
        sql(
            "CREATE TABLE edu_targets (id TEXT, family_id TEXT COLLATE NOCASE, "
            "child_id TEXT COLLATE NOCASE, input_id TEXT COLLATE NOCASE, "
            "proposal_revision INTEGER, subject_id TEXT COLLATE NOCASE, ordinal INTEGER)"
        )
        sql("INSERT INTO subjects VALUES ('math','f','child','learning')")
        sql("INSERT INTO edu_targets VALUES ('T','f','child','Input',1,'math',1)")
        manifest = partial(
            targets.read_target_manifest,
            db,
            family_id="f",
            child_id="child",
            input_id="Input",
            proposal_revision=1,
            allow_empty=True,
        )
        assert manifest() == ((1, "math", "T"),)
        assert manifest(input_id="absent") == ()
        for mismatch in ({"family_id": "F"}, {"child_id": "Child"}, {"input_id": "input"}):
            with pytest.raises(NotFoundError):
                manifest(**mismatch)
        sql("UPDATE edu_targets SET subject_id='MATH'")
        with pytest.raises(ConflictError):
            manifest()
        db.rollback()
    engine.dispose()


@pytest.mark.parametrize("case", ["valid", "reversed", "invented", "wrong_source", "cross_source"])
def test_poem_body_requires_ordered_text_at_the_cited_source(app, child, case):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child, "语文")
        goal = "背诵《合成诗》"
        original = {"task": ("instruction", goal), "body": ("stem", "雨过小桥青\n云开山色明")}
        lines = ["雨过小桥青", "云开山色明"]
        source_ids = ["body", "body"]
        if case == "reversed":
            lines.reverse()
        elif case == "invented":
            lines[1] = "从未出现的诗行"
        elif case == "wrong_source":
            source_ids = ["task", "task"]
        elif case == "cross_source":
            original = {
                "task": ("instruction", goal),
                "z": ("stem", lines[0]),
                "a": ("stem", lines[1]),
            }
            source_ids = ["z", "a"]
        content = validate_content(
            poem(
                title="合成诗",
                excerpt=False,
                lines=[
                    dict(line_no=i, text=line, source_ids=[sid])
                    for i, (line, sid) in enumerate(zip(lines, source_ids, strict=True), 1)
                ],
            )
        )
        target, view, result, old, _, _, args = _resolve_stored(
            db, scope, content, "合成诗", "背诵", [], goal, material=original
        )
        # Physical text order is inside the cited passage. Map iteration order conveys nothing.
        sources = {
            r.source_id: (r.question_id, r.quote) for r in reversed(args["questions"]["q"][1])
        }
        prepare = partial(
            definitions.prepare_education_definition,
            db,
            scope,
            target,
            view,
            target_sources=sources,
        )
        confirm = partial(
            definitions.confirm_education_definition,
            db,
            scope,
            target,
            view,
            confirmed=True,
            target_sources=sources,
        )
        if case == "valid":
            assert result.identity_state == "needs_confirmation"
            assert prepare().semantic_key == confirm(result=result).semantic_key
            assert count(db, DefinitionMap) == 1
        else:
            assert result.identity_state == "ambiguous" and not result.coverage_eligible
            with pytest.raises(ConflictError):
                prepare()
            with pytest.raises(ConflictError):
                confirm(result=old)
            assert count(db, DefinitionMap) == count(db, KnowledgeConceptDefinition) == 0
        assert_no_formal_writes(db)
