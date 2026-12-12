from __future__ import annotations

import json
from time import perf_counter
from uuid import uuid4

from push_kids.knowledge.catalog_repository import definition_id
from push_kids.knowledge.identity_models import (
    ExamPointDefinition,
    KnowledgeObservedEvidence,
    KnowledgeObservedPoint,
)
from push_kids.knowledge.observed_points import record_observed_points
from push_kids.knowledge.observed_queries import decorate_cards, observed_points_page
from push_kids.persistence.models import (
    KnowledgeOccurrence,
    LearningRecord,
    ReviewFeedback,
    ReviewItem,
)
from push_kids.platform.time import local_date
from sqlalchemy import event, func, select

from tests.integration.test_knowledge_catalog import (
    catalogue_scope,
    resolved_parts,
    seed_occurrence,
)


def test_observed_points_are_read_only_and_parent_scope_is_enforced(
    app, client, child, family_headers
):
    with app.state.database.session_factory() as db:
        scope = catalogue_scope(db, child["id"])
        resolved = resolved_parts(scope)
        knowledge, occurrence = seed_occurrence(db, scope, resolved)
        record_observed_points(db, scope, knowledge.id, occurrence.id, resolved)
        db.commit()
        kid = knowledge.id
    path = f"/api/v1/children/{child['id']}/knowledge/{kid}/observed-points"
    response = client.get(path, headers=family_headers)
    assert response.status_code == 200
    assert response.json()["exact_total"] == 2
    assert response.json()["items"][0]["source_count"] == 1
    assert client.get(path, headers={"X-Family-ID": "other"}).status_code == 404
    assert (
        client.get(path.replace(child["id"], "other-child"), headers=family_headers).status_code
        == 404
    )
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(LearningRecord.id))) == 1
        assert db.scalar(select(func.count(KnowledgeOccurrence.id))) == 1
        assert db.scalar(select(func.count(ReviewItem.id))) == 0
        assert db.scalar(select(func.count(ReviewFeedback.id))) == 0


def test_observed_point_pages_are_bounded_with_version_guard(app, client, child, family_headers):
    with app.state.database.session_factory() as db:
        scope = catalogue_scope(db, child["id"])
        resolved = resolved_parts(scope)
        knowledge, _ = seed_occurrence(db, scope, resolved)
        kid = knowledge.id
        for index in range(55):
            point = ExamPointDefinition(
                concept_id=definition_id(resolved.definition),
                point_code=f"point-{index:02}",
                name=f"考点{index}",
                rule="已确认的合成考点",
            )
            db.add(point)
            db.flush()
            db.add(
                KnowledgeObservedPoint(
                    family_id=scope.family_id,
                    child_id=scope.child_id,
                    knowledge_id=kid,
                    point_id=point.id,
                )
            )
        knowledge.observed_scope_revision += 1
        db.commit()
    path = f"/api/v1/children/{child['id']}/knowledge/{kid}/observed-points"
    statements = []

    def capture(_connection, _cursor, statement, _parameters, *_rest):
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    event.listen(app.state.database.engine, "before_cursor_execute", capture)
    try:
        first = client.get(path, headers=family_headers).json()
    finally:
        event.remove(app.state.database.engine, "before_cursor_execute", capture)
    assert first["exact_total"] == 55 and len(first["items"]) == 20
    assert len(statements) <= 6
    assert all("OVER (" not in sql and not sql.lstrip().startswith("WITH ") for sql in statements)
    second = client.get(
        path, params={"cursor": first["next_cursor"]}, headers=family_headers
    ).json()
    third = client.get(
        path, params={"cursor": second["next_cursor"]}, headers=family_headers
    ).json()
    assert len(second["items"]) == 20 and len(third["items"]) == 15
    assert len({p["id"] for page in [first, second, third] for p in page["items"]}) == 55
    with app.state.database.session_factory() as db:
        from push_kids.persistence.models import KnowledgeItem

        db.get(KnowledgeItem, kid).observed_scope_revision += 1
        db.commit()
    assert (
        client.get(
            path, params={"cursor": first["next_cursor"]}, headers=family_headers
        ).status_code
        == 409
    )


def test_real_dashboard_cards_share_observed_scope_without_preparing_questions(
    app, client, child, family_headers
):
    with app.state.database.session_factory() as db:
        scope = catalogue_scope(db, child["id"])
        resolved = resolved_parts(scope)
        knowledge, occurrence = seed_occurrence(db, scope, resolved)
        record_observed_points(db, scope, knowledge.id, occurrence.id, resolved)
        db.add(
            ReviewItem(
                family_id=scope.family_id,
                child_id=scope.child_id,
                knowledge_item_id=knowledge.id,
                due_date=local_date(),
                interval_days=1,
            )
        )
        db.commit()
    response = client.get(f"/api/v1/children/{child['id']}/dashboard", headers=family_headers)
    assert response.status_code == 200
    body = response.json()
    selected = body["review_selection"]["all_items"][0]
    card = body["review_selection"]["sessions"][0]["items"][0]
    todo = body["todo_groups"][0]["items"][0]
    assert (
        card["observed_points_preview"]
        == selected["observed_points_preview"]
        == todo["observed_points_preview"]
    )
    assert card["observed_point_count"] == 2
    assert card["canonical_identity"] == resolved.identity_key
    assert card["material_status"] == "needs_confirmation"
    assert "mistake_count" not in card


def test_fifty_thousand_points_use_bounded_prefix_reads_and_tenant_indexes(app, client, child):
    """Synthetic scale fixtures are not catalogue or learning-content assertions."""
    with app.state.database.session_factory() as db:
        scope = catalogue_scope(db, child["id"])
        resolved = resolved_parts(scope)
        knowledge, occurrence = seed_occurrence(db, scope, resolved)
        concept_id = definition_id(resolved.definition)
        ids = [str(uuid4()) for _ in range(50_000)]
        db.execute(
            ExamPointDefinition.__table__.insert(),
            [
                dict(
                    id=point_id,
                    concept_id=concept_id,
                    point_code=f"scale-{index:05}",
                    name=f"合成考点{index}",
                    rule="仅用于规模验证",
                )
                for index, point_id in enumerate(ids)
            ],
        )
        db.execute(
            KnowledgeObservedPoint.__table__.insert(),
            [
                dict(
                    family_id=scope.family_id,
                    child_id=scope.child_id,
                    knowledge_id=knowledge.id,
                    point_id=point_id,
                )
                for point_id in ids
            ],
        )
        db.execute(
            KnowledgeObservedEvidence.__table__.insert(),
            [
                dict(
                    family_id=scope.family_id,
                    child_id=scope.child_id,
                    knowledge_id=knowledge.id,
                    occurrence_id=occurrence.id,
                    point_id=point_id,
                    fragment_key="scale",
                    source="parent_text",
                    detail="合成规模证据",
                )
                for point_id in ids
            ],
        )
        db.commit()
        statements = []

        def capture(_connection, _cursor, statement, parameters, *_rest):
            if statement.lstrip().upper().startswith("SELECT"):
                statements.append((statement, parameters))

        event.listen(app.state.database.engine, "before_cursor_execute", capture)
        started = perf_counter()
        try:
            page = observed_points_page(db, scope.family_id, scope.child_id, knowledge.id)
            page_selects = len(statements)
            card = {"knowledge_id": knowledge.id}
            decorate_cards(
                db,
                scope.family_id,
                scope.child_id,
                [card],
                {knowledge.id: (knowledge.identity_key, knowledge.observed_scope_revision)},
            )
        finally:
            event.remove(app.state.database.engine, "before_cursor_execute", capture)
        elapsed = perf_counter() - started
        assert page["exact_total"] == 50_000 and len(page["items"]) == 20
        assert page["items"][0]["source_count"] == 1
        assert page_selects == 3 and len(statements) == 6
        assert card["observed_point_count"] == 50_000
        assert len(card["observed_points_preview"]) == 3 and card["point_cursor"]
        payload_bytes = len(json.dumps([page, card], ensure_ascii=False).encode())
        assert payload_bytes < 24_000
        plans = [
            str(row)
            for statement, parameters in statements
            for row in db.connection().exec_driver_sql(
                ("EXPLAIN QUERY PLAN " if db.bind.dialect.name == "sqlite" else "EXPLAIN ")
                + statement,
                parameters,
            )
        ]
        assert any("ix_kobserved_scope" in row for row in plans)
        assert any("ix_kevidence_scope" in row for row in plans)
        assert not any("OVER (" in statement for statement, _ in statements)
        assert elapsed < 10
        print(f"50k observed: selects=6 bytes={payload_bytes} elapsed={elapsed:.3f}s")
