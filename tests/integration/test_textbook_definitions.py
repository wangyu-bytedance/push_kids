"""Private textbook suggestions preserve scope, confirmation and direct observations."""

from types import SimpleNamespace

import pytest
from push_kids.knowledge.catalog_contracts import EvidenceFragment, IdentityTarget, KnowledgeScope
from push_kids.knowledge.catalog_repository import (
    definition_id,
    register_private_definition,
    register_target,
    resolve_proposal_points,
    verify_resolution,
)
from push_kids.knowledge.identity_models import (
    ExamPointDefinition,
    KnowledgeConceptDefinition,
    KnowledgeObservedEvidence,
    KnowledgeObservedPoint,
)
from push_kids.knowledge.observed_points import record_observed_points
from push_kids.knowledge.textbook_definitions import (
    confirm_textbook_definition,
    merge_textbook_targets,
    prepare_textbook_definition,
)
from push_kids.persistence.models import (
    Child,
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    LearningSubmission,
    ReviewItem,
    Subject,
)
from push_kids.platform.errors import ConflictError, ConsentRequiredError, NotFoundError
from push_kids.platform.time import utcnow
from sqlalchemy import event, func, select
from sqlalchemy.exc import OperationalError


def scope_for(db, child, subject_name="数学"):
    subject = Subject(
        family_id="family-test-a", child_id=child["id"], name=subject_name, kind="learning"
    )
    db.add(subject)
    db.flush()
    return KnowledgeScope(
        family_id="family-test-a",
        child_id=child["id"],
        subject_id=subject.id,
        subject_name=subject_name,
    )


def test_confirmed_private_definition_retains_actual_focus(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        target = IdentityTarget(
            kind="concept",
            structured_identity={"concept_code": "balance-model", "boundary": "天平等量关系"},
            evidence=(
                EvidenceFragment(key="source", source="parent_text", detail="练习天平两边等量"),
            ),
        )
        resolved = register_private_definition(
            db, scope, target, name="天平关系", confirmed=True, independent_from="与数的分合区分"
        )
        assert len(resolved.points) == 1
        assert resolved.points[0].rule == "练习天平两边等量"


def point(name="分数的基本性质", category="数学概念", detail="分子分母同时乘同一非零数"):
    return SimpleNamespace(
        name=name,
        category=category,
        direct_evidence=[SimpleNamespace(source="parent_text", image_index=None, detail=detail)],
    )


def hint(**changes):
    return {
        "source": "ai",
        "reason": "textbook_unavailable",
        "reference": "",
        "goal": "分子分母同乘或同除非零数保持分数大小",
        "boundary": "同一非零数、分母非零",
        "focus": "分子分母同时乘同一非零数",
        **changes,
    }


def suggestion(**changes):
    return {
        "name": "分数的基本性质",
        "kind": "math",
        "goal": hint()["goal"],
        "boundary": hint()["boundary"],
        "focus": hint()["focus"],
        "evidence": hint()["focus"],
        **changes,
    }


def test_first_suggestion_is_read_only_and_requires_explicit_confirmation(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        plan = prepare_textbook_definition(db, scope, point(), hint()["focus"], hint())
        assert plan.reason == "unregistered_identity" and not plan.ready
        assert plan.supplement["goal"] == hint()["goal"]
        assert "code" not in str(plan.supplement)
        with pytest.raises(ConsentRequiredError):
            confirm_textbook_definition(db, scope, **plan.supplement, confirmed=False)
        for model in (
            KnowledgeConceptDefinition,
            ExamPointDefinition,
            KnowledgeItem,
            LearningRecord,
            ReviewItem,
        ):
            assert db.scalar(select(func.count()).select_from(model)) == 0


def test_same_goal_reuses_definition_across_new_examples_and_labels(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        first = confirm_textbook_definition(db, scope, **suggestion(), confirmed=True)
        second_text = "用8/12练习分子分母同时除以同一非零数"
        next_hint = hint(focus="分子分母同时除以同一非零数")
        later = prepare_textbook_definition(
            db, scope, point(name="分数等值变换", detail=second_text), second_text, next_hint
        )
        assert later.reason is None
        assert later.ready[0].identity_key == first.identity_key
        assert later.ready[0].definition.name == first.definition.name
        assert later.ready[0].points[0].name == next_hint["focus"]
        assert later.ready[0].points[0].code != first.points[0].code
        register_target(db, scope, later.ready[0])
        assert db.scalar(select(func.count(KnowledgeConceptDefinition.id))) == 1
        assert db.scalar(select(func.count(ExamPointDefinition.id))) == 2
        assert db.scalar(select(func.count(KnowledgeItem.id))) == 0
        # Name-only resolution cannot adopt this new structured definition.
        assert not resolve_proposal_points(db, scope, [point()], hint()["focus"]).ready


def test_confirm_rechecks_equivalence_after_concurrent_parent_saved(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        draft = prepare_textbook_definition(db, scope, point(), hint()["focus"], hint()).supplement
        one = confirm_textbook_definition(db, scope, **draft, confirmed=True)
        two = confirm_textbook_definition(
            db, scope, **{**draft, "name": "等值分数"}, confirmed=True
        )
        assert one.identity_key == two.identity_key
        assert one.definition.name == two.definition.name
        assert db.scalar(select(func.count(KnowledgeConceptDefinition.id))) == 1
        assert db.scalar(select(func.count(ExamPointDefinition.id))) == 1


def test_same_title_different_goal_requires_explicit_disambiguation(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        first = confirm_textbook_definition(db, scope, **suggestion(), confirmed=True)
        other = suggestion(
            goal="独立比较分数的大小",
            boundary="异分母分数比较",
            focus="比较3/4和2/3",
            evidence="比较3/4和2/3",
        )
        p = point(detail=other["evidence"])
        h = hint(goal=other["goal"], boundary=other["boundary"], focus=other["focus"])
        plan = prepare_textbook_definition(db, scope, p, other["evidence"], h)
        assert plan.reason == "ambiguous_identity" and not plan.ready
        assert plan.candidates[0]["id"] == first.identity_key
        assert hint()["boundary"] in plan.candidates[0]["description"]
        with pytest.raises(ConflictError):
            confirm_textbook_definition(db, scope, **other, confirmed=True)
        selected = prepare_textbook_definition(
            db, scope, p, other["evidence"], h, selected_identity=first.identity_key
        )
        assert selected.ready[0].identity_key == first.identity_key
        independent = confirm_textbook_definition(
            db,
            scope,
            **other,
            confirmed=True,
            independent_from="这次比较大小，不是分子分母同时扩大缩小",
        )
        assert independent.identity_key != first.identity_key


@pytest.mark.parametrize(
    "changes",
    [
        {"goal": ""},
        {"boundary": ""},
        {"focus": "没有学习的约分"},
        {"goal": "x" * 301},
        {"conflict": True},
    ],
)
def test_invalid_or_conflicting_hints_never_create_ready_definitions(app, child, changes):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        result = prepare_textbook_definition(db, scope, point(), hint()["focus"], hint(**changes))
        assert result.reason in {"missing_evidence", "ambiguous_identity"}
        assert not result.ready and not result.supplement
        assert db.scalar(select(func.count(KnowledgeConceptDefinition.id))) == 0


def test_local_history_fault_is_not_an_empty_catalog(app, child, monkeypatch):
    import push_kids.knowledge.textbook_definitions as definitions

    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)

        def broken(*_args):
            raise OperationalError("history", {}, Exception("unavailable"))

        monkeypatch.setattr(definitions, "_candidates", broken)
        plan = prepare_textbook_definition(db, scope, point(), hint()["focus"], hint())
        assert plan.reason == "history_unavailable" and plan.supplement and not plan.ready
        with pytest.raises(ConflictError, match="历史查询"):
            confirm_textbook_definition(db, scope, **plan.supplement, confirmed=True)
        assert db.scalar(select(func.count(KnowledgeConceptDefinition.id))) == 0


def test_definition_identity_failure_cannot_be_treated_as_reuse_or_absence(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        first = confirm_textbook_definition(db, scope, **suggestion(), confirmed=True)
        row = db.get(KnowledgeConceptDefinition, definition_id(first.definition))
        row.structured_identity_json = '{"goal":"另一个目标","boundary":"另一个边界"}'
        db.flush()
        plan = prepare_textbook_definition(db, scope, point(), hint()["focus"], hint())
        assert plan.reason == "history_unavailable" and not plan.ready
        with pytest.raises(ConflictError, match="身份"):
            confirm_textbook_definition(db, scope, **suggestion(), confirmed=True)


def test_candidates_truncated_at_twenty_are_never_called_unique_or_empty(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        for index in range(21):
            confirm_textbook_definition(
                db,
                scope,
                **suggestion(goal=f"独立目标{index}"),
                confirmed=True,
                independent_from="已逐一核对区别",
            )
        plan = prepare_textbook_definition(db, scope, point(), hint()["focus"], hint())
        assert plan.reason == "history_incomplete" and not plan.ready
        with pytest.raises(ConflictError, match="不完整"):
            confirm_textbook_definition(db, scope, **suggestion(), confirmed=True)


def test_family_and_child_scope_do_not_manufacture_learning(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        first = confirm_textbook_definition(db, scope, **suggestion(), confirmed=True)
        second_child = Child(family_id=scope.family_id, name="同家庭另一个孩子", grade="小学二年级")
        db.add(second_child)
        db.flush()
        other_scope = scope_for(db, {"id": second_child.id})
        plan = prepare_textbook_definition(db, other_scope, point(), hint()["focus"], hint())
        assert plan.ready[0].identity_key == first.identity_key
        assert db.scalar(select(func.count(KnowledgeItem.id))) == 0
        with pytest.raises(NotFoundError):
            prepare_textbook_definition(
                db,
                scope.model_copy(update={"family_id": "other"}),
                point(),
                hint()["focus"],
                hint(),
            )


def test_selected_candidate_is_scoped_to_this_suggestion(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        first = confirm_textbook_definition(db, scope, **suggestion(), confirmed=True)
        with pytest.raises(ConflictError):
            prepare_textbook_definition(
                db,
                scope,
                point(name="无关目标"),
                hint()["focus"],
                hint(goal="无关目标"),
                selected_identity=first.identity_key,
            )


def test_word_senses_and_sentence_goals_keep_independent_identity(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child, "英语")
        fruit = suggestion(
            name="orange",
            kind="word",
            goal="橙子的水果义",
            boundary="水果义项",
            evidence="orange的水果义和拼写",
            focus="水果义",
        )
        first = confirm_textbook_definition(db, scope, **fruit, confirmed=True)
        second = confirm_textbook_definition(
            db, scope, **{**fruit, "focus": "拼写"}, confirmed=True
        )
        assert first.identity_key == second.identity_key
        color = confirm_textbook_definition(
            db,
            scope,
            **{**fruit, "goal": "橙色", "boundary": "颜色义项"},
            confirmed=True,
            independent_from="颜色义不是水果义",
        )
        assert color.identity_key != first.identity_key
        ability = suggestion(
            name="I can + 动作",
            kind="sentence",
            goal="表达能力",
            boundary="陈述自己的能力",
            evidence="I can swim表达能力",
            focus="表达能力",
        )
        statement = confirm_textbook_definition(db, scope, **ability, confirmed=True)
        next_statement = confirm_textbook_definition(
            db, scope, **{**ability, "evidence": "I can run表达能力"}, confirmed=True
        )
        assert statement.identity_key == next_statement.identity_key
        permission = confirm_textbook_definition(
            db,
            scope,
            **{**ability, "goal": "请求许可", "boundary": "向对方请求许可"},
            confirmed=True,
            independent_from="请求许可与陈述能力不同",
        )
        assert permission.identity_key != statement.identity_key


def test_private_observations_merge_without_source_cross_product(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        first = confirm_textbook_definition(db, scope, **suggestion(), confirmed=True)
        second_text = "分子分母同时除以同一非零数"
        second = confirm_textbook_definition(
            db, scope, **suggestion(focus=second_text, evidence=second_text), confirmed=True
        )
        merged = merge_textbook_targets(first, second)
        verify_resolution(db, scope, merged)
        knowledge = KnowledgeItem(
            family_id=scope.family_id,
            child_id=scope.child_id,
            subject_id=scope.subject_id,
            identity_key=merged.identity_key,
            name=merged.definition.name,
            normalized_name=merged.definition.name,
            category="数学概念",
        )
        sub = LearningSubmission(
            family_id=scope.family_id,
            child_id=scope.child_id,
            occurred_at=utcnow(),
            state="confirmed",
        )
        db.add_all([knowledge, sub])
        db.flush()
        record = LearningRecord(
            family_id=scope.family_id,
            child_id=scope.child_id,
            subject_id=scope.subject_id,
            submission_id=sub.id,
            occurred_at=utcnow(),
            summary="学习分数性质",
            source="人工录入",
        )
        db.add(record)
        db.flush()
        occurrence = KnowledgeOccurrence(
            family_id=scope.family_id,
            knowledge_item_id=knowledge.id,
            learning_record_id=record.id,
            occurred_at=utcnow(),
        )
        db.add(occurrence)
        db.flush()
        for _ in range(2):
            record_observed_points(db, scope, knowledge.id, occurrence.id, merged)
        assert db.scalar(select(func.count(KnowledgeObservedPoint.id))) == 2
        assert db.scalar(select(func.count(KnowledgeObservedEvidence.id))) == 2
        observed = list(db.scalars(select(KnowledgeObservedEvidence)))
        assert {row.detail for row in observed} == {hint()["focus"], second_text}
        assert knowledge.observed_scope_revision == 1
        forged = merged.model_copy(update={"point_evidence": {}})
        with pytest.raises(ConflictError):
            record_observed_points(db, scope, knowledge.id, occurrence.id, forged)


def test_sql_reads_are_bounded_and_use_scope_indexes(app, child):
    from push_kids.knowledge.identity import family_catalog_scope

    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        confirm_textbook_definition(
            db, scope, **suggestion(goal="现有不同范围的目标"), confirmed=True
        )
        db.execute(
            KnowledgeConceptDefinition.__table__.insert(),
            [
                dict(
                    id=f"scale-textbook-{i}",
                    scope_key=family_catalog_scope(scope.family_id),
                    family_id=scope.family_id,
                    subject_name=scope.subject_name,
                    target_kind="concept",
                    concept_code=f"scale-textbook-{i}",
                    definition_signature=f"{i:064x}",
                    structured_identity_json="{}",
                    name=f"其他目标{i}",
                    source_kind="parent_private",
                    source_reference="合成规模夹具",
                    catalog_revision="test",
                )
                for i in range(1000)
            ],
        )
        observed = []

        def record(_conn, _cursor, statement, parameters, *_args):
            if "FROM knowledge_concept_definitions" in statement:
                observed.append((statement, parameters))

        connection = db.connection()
        event.listen(connection, "before_cursor_execute", record)
        try:
            prepare_textbook_definition(db, scope, point(), hint()["focus"], hint())
        finally:
            event.remove(connection, "before_cursor_execute", record)
        assert len(observed) == 2
        for sql, parameters in observed:
            assert "LIMIT" in sql and "family_id" in sql and "scope_key" in sql
            prefix = "EXPLAIN " if connection.dialect.name == "mysql" else "EXPLAIN QUERY PLAN "
            plan = connection.exec_driver_sql(prefix + sql, parameters).mappings().all()
            if connection.dialect.name == "mysql":
                # A missing unique key is evaluated as a constant during EXPLAIN.
                # The positive name query must still prove the tenant-leading index.
                if "knowledge_concept_definitions.definition_signature =" in sql:
                    assert plan[0]["Extra"] == "no matching row in const table"
                else:
                    assert plan[0]["key"] == "ix_kconcept_scope_name"
            else:
                assert "INDEX" in str(plan)
        assert "ix_kconcept_scope_name" in str(plan)
        exact = []

        def record_exact(_conn, _cursor, sql, parameters, *_args):
            if "FROM knowledge_concept_definitions" in sql:
                exact.append((sql, parameters))

        event.listen(connection, "before_cursor_execute", record_exact)
        try:
            existing = prepare_textbook_definition(
                db, scope, point(), hint()["focus"], hint(goal="现有不同范围的目标")
            )
        finally:
            event.remove(connection, "before_cursor_execute", record_exact)
        assert existing.ready and len(exact) == 1
        sql, parameters = exact[0]
        prefix = "EXPLAIN " if connection.dialect.name == "mysql" else "EXPLAIN QUERY PLAN "
        positive_plan = connection.exec_driver_sql(prefix + sql, parameters).mappings().all()
        if connection.dialect.name == "mysql":
            assert positive_plan[0]["key"] == "uq_kconcept_signature"
            assert positive_plan[0]["rows"] == 1
        else:
            assert "INDEX" in str(positive_plan)
        print(f"textbook-plan dialect={connection.dialect.name} name={plan} exact={positive_plan}")


def test_image_source_and_index_survive_first_confirmation(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        incoming = point()
        incoming.direct_evidence = [
            SimpleNamespace(source="image", image_index=2, detail=hint()["focus"])
        ]
        plan = prepare_textbook_definition(db, scope, incoming, "", hint())
        assert plan.evidence[0].image_index == 2
        result = confirm_textbook_definition(
            db, scope, **plan.supplement, confirmed=True, evidence_fragments=plan.evidence
        )
        assert result.evidence == plan.evidence
        assert result.evidence[0].source == "image"
        assert result.point_evidence[result.points[0].code] == (plan.evidence[0].key,)


def test_definition_and_point_are_rolled_back_together(app, child):
    from push_kids.platform.database import begin_sqlite_write

    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        db.commit()
        begin_sqlite_write(db)

        def fail(_conn, _cursor, statement, *_args):
            if statement.startswith("INSERT INTO knowledge_exam_point_definitions"):
                raise OperationalError("point insert", {}, Exception("interrupted"))

        connection = db.connection()
        event.listen(connection, "after_cursor_execute", fail)
        try:
            with pytest.raises(OperationalError):
                confirm_textbook_definition(db, scope, **suggestion(), confirmed=True)
        finally:
            event.remove(connection, "after_cursor_execute", fail)
            db.rollback()
        for model in (KnowledgeConceptDefinition, ExamPointDefinition):
            assert db.scalar(select(func.count()).select_from(model)) == 0


def test_character_confirmation_reuses_controlled_identity_and_rejects_groups(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child, "语文")
        first = confirm_textbook_definition(
            db,
            scope,
            **suggestion(
                name="清",
                kind="hanzi",
                goal="认识清",
                boundary="单字清",
                focus="认读",
                evidence="认读清",
            ),
            confirmed=True,
        )
        second = confirm_textbook_definition(
            db,
            scope,
            **suggestion(
                name="清",
                kind="hanzi",
                goal="书写清",
                boundary="单字清",
                focus="听写",
                evidence="听写清",
            ),
            confirmed=True,
        )
        assert first.definition.scope_key == "public"
        assert first.identity_key == second.identity_key
        assert [p.code for p in first.points] == ["recognize"]
        assert [p.code for p in second.points] == ["dictate"]
        with pytest.raises(ValueError, match="单字"):
            confirm_textbook_definition(
                db,
                scope,
                **suggestion(
                    name="清晴情",
                    kind="hanzi",
                    goal="认识单字",
                    boundary="单字",
                    focus="认读",
                    evidence="认读清晴情",
                ),
                confirmed=True,
            )
        assert db.scalar(select(func.count(KnowledgeConceptDefinition.id))) == 0


def test_same_lesson_has_independent_targets_and_grammar_is_not_a_word(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child, "语文")
        order = suggestion(
            name="《观潮》",
            kind="concept",
            goal="按顺序梳理景物变化",
            boundary="景物变化与描写顺序",
            focus="按顺序梳理景物变化",
            evidence="《观潮》按顺序梳理景物变化",
        )
        first = confirm_textbook_definition(db, scope, **order, confirmed=True)
        words = confirm_textbook_definition(
            db,
            scope,
            **{
                **order,
                "goal": "理解修辞表达效果",
                "boundary": "描写语句中的修辞",
                "focus": "理解修辞表达效果",
                "evidence": "《观潮》理解修辞表达效果",
            },
            confirmed=True,
            independent_from="修辞表达目标与按顺序梳理目标不同",
        )
        assert first.identity_key != words.identity_key
        english = scope_for(db, child, "英语")
        plan = prepare_textbook_definition(
            db,
            english,
            point(name="plural", category="语法", detail="复数变化规则"),
            "复数变化规则",
            hint(goal="名词复数", boundary="规则复数", focus="复数变化规则"),
        )
        assert plan.supplement["kind"] == "concept"


def test_plural_task_is_not_reused_as_a_word_sense(app, child):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child, "英语")
        text = "练习apple的名词复数变化"
        for category, name in [
            ("名词复数", "apple的复数"),
            ("英语词汇", "apple的复数"),
            ("Grammar", "apple"),
            ("英语词汇", "apple"),
        ]:
            incoming = point(name=name, category=category, detail=text)
            controlled = resolve_proposal_points(db, scope, [incoming], text)
            assert not controlled.ready, (name, category)
            plan = prepare_textbook_definition(
                db,
                scope,
                incoming,
                text,
                hint(goal="使用英语名词复数", boundary="规则名词", focus=text),
            )
            assert plan.supplement["kind"] == "concept"

        incoming = point(name="apple", category="英语词汇", detail="拼写 apple")
        assert resolve_proposal_points(db, scope, [incoming], "拼写 apple").ready
        other = point(name="apple", category="英语词汇", detail="将 apple 变成 apples")
        assert not resolve_proposal_points(
            db, scope, [other], "将 apple 变成 apples", teaching_goals=("掌握规则名词复数变化",)
        ).ready
