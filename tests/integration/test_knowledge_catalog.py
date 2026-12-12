from __future__ import annotations

from types import SimpleNamespace

import pytest
from push_kids.knowledge.catalog_contracts import EvidenceFragment, IdentityTarget, KnowledgeScope
from push_kids.knowledge.catalog_repository import (
    bind_identity,
    register_private_definition,
    resolve_proposal_points,
)
from push_kids.knowledge.identity import resolve_targets
from push_kids.knowledge.identity_models import (
    KnowledgeConceptDefinition,
    KnowledgeObservedEvidence,
    KnowledgeObservedPoint,
)
from push_kids.knowledge.observed_points import record_observed_points
from push_kids.persistence.models import (
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    LearningSubmission,
    Subject,
)
from push_kids.platform.errors import ConflictError, ConsentRequiredError, NotFoundError
from push_kids.platform.time import utcnow
from sqlalchemy import func, select


def catalogue_scope(db, child_id, family_id="family-test-a", subject_name="数学"):
    subject = db.scalar(
        select(Subject).where(Subject.child_id == child_id, Subject.name == subject_name)
    )
    if subject is None:
        subject = Subject(
            family_id=family_id, child_id=child_id, name=subject_name, kind="learning"
        )
        db.add(subject)
        db.flush()
    return KnowledgeScope(
        family_id=family_id, child_id=child_id, subject_id=subject.id, subject_name=subject_name
    )


def test_private_candidate_lookup_at_fifty_thousand_rows(app, child):
    from time import monotonic

    from push_kids.knowledge.identity import family_catalog_scope
    from sqlalchemy import event

    with app.state.database.session_factory() as db:
        scope = catalogue_scope(db, child["id"])
        owner = family_catalog_scope(scope.family_id)
        for start in range(0, 50000, 500):
            db.execute(
                KnowledgeConceptDefinition.__table__.insert(),
                [
                    dict(
                        id=f"scale-{i}",
                        scope_key=owner,
                        family_id=scope.family_id,
                        subject_name=scope.subject_name,
                        target_kind="concept",
                        concept_code=f"scale-{i}",
                        definition_signature=f"{i:064x}",
                        structured_identity_json='{"concept_code":"scale-' + str(i) + '"}',
                        name=f"概念{i}",
                        source_kind="parent_private",
                        source_reference="合成",
                        catalog_revision="test-v1",
                    )
                    for i in range(start, start + 500)
                ],
            )
        db.flush()
        connection = db.connection()
        selects = []

        def record(_conn, _cursor, statement, values, *_args):
            if statement.lstrip().upper().startswith("SELECT"):
                selects.append((statement, values))

        event.listen(connection, "before_cursor_execute", record)
        started = monotonic()
        try:
            point = SimpleNamespace(name="概念49999", category="知识点", direct_evidence=[])
            result = resolve_proposal_points(db, scope, [point], point.name)
        finally:
            event.remove(connection, "before_cursor_execute", record)
        duration = monotonic() - started
        assert len(result.ready) == 1 and result.ready[0].definition.name == point.name
        assert len(selects) == 2
        query, args = selects[-1]
        assert "LIMIT" in query
        dialect = connection.dialect.name
        plan = (
            connection.exec_driver_sql(
                ("EXPLAIN " if dialect == "mysql" else "EXPLAIN QUERY PLAN ") + query, args
            )
            .mappings()
            .all()
        )
        if dialect == "mysql":
            assert plan[0]["key"] == "ix_kconcept_scope_name" and plan[0]["rows"] <= 20
        else:
            assert "ix_kconcept_scope_name" in str(plan)
        size = len(result.model_dump_json().encode())
        assert size < 4096
        print(
            f"candidate-scale {dialect} queries={len(selects)} bytes={size} elapsed={duration:.4f}s"
        )


def test_hanzi_label_and_action_cross_product_only_emits_list_tokens(app, child):
    from itertools import product

    with app.state.database.session_factory() as db:
        scope = catalogue_scope(db, child["id"], subject_name="语文")
        for lesson, label, objects, action in product(
            ("", "学习", "学习了", "练习", "今天学习了"),
            ("", "汉字", "生字", "单字"),
            ("清与晴", "清和晴", "清、晴", "“清”和“晴”"),
            ("", "书写", "认读", "认读和书写"),
        ):
            text = lesson + label + objects + action
            point = SimpleNamespace(name=text, category="汉字", direct_evidence=[])
            result = resolve_proposal_points(db, scope, [point], text)
            assert not result.unresolved, text
            assert [t.definition.name for t in result.ready] == ["清", "晴"], text
            expected = {name for name in ("认读", "书写") if name in action}
            assert all({p.name for p in t.points} == expected for t in result.ready), text


def resolved_parts(scope, number=6):
    evidence = EvidenceFragment(
        key=f"text-{number}", source="parent_text", detail=f"学习了{number}的分与合"
    )
    return resolve_targets(
        scope,
        (
            IdentityTarget(
                kind="math",
                structured_identity={"method_code": "number-parts"},
                evidence=(evidence,),
            ),
        ),
    ).ready[0]


def seed_occurrence(db, scope, resolved, knowledge=None):
    if knowledge is None:
        knowledge = KnowledgeItem(
            family_id=scope.family_id,
            child_id=scope.child_id,
            subject_id=scope.subject_id,
            identity_key=resolved.identity_key,
            name=resolved.definition.name,
            normalized_name=resolved.definition.name,
            category="数学概念",
        )
        db.add(knowledge)
    bind_identity(db, scope, resolved, knowledge)
    submission = LearningSubmission(
        family_id=scope.family_id,
        child_id=scope.child_id,
        occurred_at=utcnow(),
        state="confirmed",
        input_text="合成夹具",
    )
    db.add(submission)
    db.flush()
    record = LearningRecord(
        family_id=scope.family_id,
        child_id=scope.child_id,
        subject_id=scope.subject_id,
        submission_id=submission.id,
        occurred_at=utcnow(),
        summary="合成夹具",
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
    return knowledge, occurrence


def test_binding_observed_points_are_idempotent_and_preserve_per_occurrence_evidence(
    app, client, child
):
    with app.state.database.session_factory() as db:
        scope = catalogue_scope(db, child["id"])
        first = resolved_parts(scope)
        knowledge, occurrence = seed_occurrence(db, scope, first)
        record_observed_points(db, scope, knowledge.id, occurrence.id, first)
        revision = knowledge.observed_scope_revision
        record_observed_points(db, scope, knowledge.id, occurrence.id, first)
        assert knowledge.observed_scope_revision == revision
        second = resolved_parts(scope, 7)
        same, later = seed_occurrence(db, scope, second, knowledge)
        record_observed_points(db, scope, same.id, later.id, second)
        assert db.scalar(select(func.count(KnowledgeItem.id))) == 1
        assert db.scalar(select(func.count(KnowledgeObservedPoint.id))) == 2
        assert db.scalar(select(func.count(KnowledgeObservedEvidence.id))) == 4
        assert db.scalar(select(func.count(KnowledgeOccurrence.id))) == 2
        db.rollback()
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(KnowledgeItem.id))) == 0
        assert db.scalar(select(func.count(KnowledgeObservedEvidence.id))) == 0


def test_private_definition_requires_confirmation_and_reuses_structured_signature(
    app, client, child
):
    with app.state.database.session_factory() as db:
        scope = catalogue_scope(db, child["id"])
        target = IdentityTarget(
            kind="concept",
            structured_identity={
                "concept_code": "balance-model",
                "boundary": "已明确的天平等量关系",
            },
            evidence=(EvidenceFragment(key="f", source="parent_text", detail="练习天平两边等量"),),
        )
        with pytest.raises(ConsentRequiredError):
            register_private_definition(
                db,
                scope,
                target,
                name="天平关系",
                confirmed=False,
                independent_from="区别于数的分合",
            )
        one = register_private_definition(
            db, scope, target, name="天平关系", confirmed=True, independent_from="区别于数的分合"
        )
        two = register_private_definition(
            db, scope, target, name="天平等量", confirmed=True, independent_from="区别于数的分合"
        )
        assert one.identity_key == two.identity_key
        assert one.definition.name == two.definition.name
        assert db.scalar(select(func.count(KnowledgeConceptDefinition.id))) == 1
        incoming = SimpleNamespace(name="天平关系", category="知识点", direct_evidence=[])
        repeated = resolve_proposal_points(db, scope, [incoming], "练习天平关系")
        assert repeated.ready[0].identity_key == one.identity_key
        assert not repeated.ready[0].points
        unrelated = resolve_proposal_points(db, scope, [incoming], "练习别的知识")
        assert not unrelated.ready
        other = scope.model_copy(update={"family_id": "other"})
        with pytest.raises(NotFoundError):
            register_private_definition(
                db,
                other,
                target,
                name="天平关系",
                confirmed=True,
                independent_from="区别于数的分合",
            )


def test_persisted_legacy_identity_requires_explicit_mapping(app, client, child):
    with app.state.database.session_factory() as db:
        scope = catalogue_scope(db, child["id"])
        knowledge = KnowledgeItem(
            family_id=scope.family_id,
            child_id=scope.child_id,
            subject_id=scope.subject_id,
            name="6分合",
            normalized_name="6分合",
            category="数学",
        )
        db.add(knowledge)
        db.flush()
        assert knowledge.identity_key.startswith("legacy:")
        with pytest.raises(ConflictError):
            bind_identity(db, scope, resolved_parts(scope), knowledge)
        bind_identity(db, scope, resolved_parts(scope), knowledge, reuse_legacy_confirmed=True)
        assert knowledge.identity_key == resolved_parts(scope).identity_key


def test_adapter_uses_original_parent_text_and_returns_stable_serializable_slots(
    app, client, child
):
    with app.state.database.session_factory() as db:
        scope = catalogue_scope(db, child["id"])
        hint = SimpleNamespace(
            name="任意模型标题",
            category="知识点",
            direct_evidence=[
                SimpleNamespace(source="parent_text", image_index=None, detail="自动化测试输入")
            ],
        )
        six = resolve_proposal_points(db, scope, [hint], "数学，学习了6的分与合")
        seven = resolve_proposal_points(db, scope, [hint], "数学，学习了7的分与合")
        assert six.ready[0].identity_key == seven.ready[0].identity_key
        assert six.ready[0].source_index == 0
        assert type(six).model_validate_json(six.model_dump_json()) == six
        assert db.scalar(select(func.count(KnowledgeConceptDefinition.id))) == 0
        unrelated = resolve_proposal_points(db, scope, [hint], "比较分数的大小")
        assert unrelated.unresolved[0].reason == "unregistered_identity"


def test_multi_object_offsets_keep_source_indices_and_revalidate_explicit_selection(
    app, client, child
):
    with app.state.database.session_factory() as db:
        scope = catalogue_scope(db, child["id"], subject_name="语文")
        characters = "".join(chr(code) for code in range(0x4E30, 0x4E50))
        hint = SimpleNamespace(name=characters, category="汉字", direct_evidence=[])
        first = resolve_proposal_points(db, scope, [hint], "认读" + characters)
        second = resolve_proposal_points(db, scope, [hint], "认读" + characters, offset=20)
        assert len(first.ready) == 20 and len(second.ready) == first.remaining_count
        assert second.remaining_count == 0
        all_targets = (*first.ready, *second.ready)
        assert len({value.identity_key for value in all_targets}) == len(all_targets)
        assert {value.source_index for value in all_targets} == {0}
        selected = resolve_proposal_points(
            db, scope, [hint], "认读" + characters, selected_identity=second.ready[0].identity_key
        )
        assert selected.ready == (second.ready[0],)
        with pytest.raises(ConflictError):
            resolve_proposal_points(
                db, scope, [hint], "认读" + characters, selected_identity="cn:forged"
            )


def test_model_only_title_and_unlocatable_long_paraphrase_cannot_establish_identity(
    app, client, child
):
    with app.state.database.session_factory() as db:
        scope = catalogue_scope(db, child["id"])
        hint = SimpleNamespace(
            name="学习了6的分与合",
            category="数学概念",
            direct_evidence=[
                SimpleNamespace(source="parent_text", image_index=None, detail="学习了6的分与合")
            ],
        )
        result = resolve_proposal_points(db, scope, [hint], "比较大小" * 100)
        assert not result.ready and result.unresolved[0].reason == "missing_evidence"
