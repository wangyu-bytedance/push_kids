"""MR05: real filtered/count queries over 50k questions and 100k attempts."""

import time
import tracemalloc

from push_kids.mistakes.models import MistakeAttempt, MistakeLearningLink, MistakeQuestion
from push_kids.persistence.models import KnowledgeOccurrence, LearningRecord
from push_kids.platform.time import utcnow
from sqlalchemy import event, insert, select

from tests.integration.test_mistake_notebook import create
from tests.integration.test_mistake_review import learn


def test_filtered_review_scale_and_plans(app, client, family_headers, child):
    h, cid = family_headers, child["id"]
    family = h["X-Family-ID"]
    seed = create(client, h, cid, question="8的分与合：8可以分成3和几？")
    receipt = learn(client, h, seed)
    assert receipt.status_code == 200, receipt.text
    record = receipt.json()["learning_record_id"]
    assert (
        client.delete(f"/api/v1/mistakes/{seed['id']}?confirmed=true", headers=h).status_code == 204
    )
    now = utcnow().replace(microsecond=0)
    common = {"family_id": family, "child_id": cid, "occurred_at": now}
    with app.state.database.session_factory.begin() as db:
        original = db.get(LearningRecord, record)
        knowledge_id = db.scalar(
            select(KnowledgeOccurrence.knowledge_item_id).where(
                KnowledgeOccurrence.learning_record_id == record
            )
        )
        for start in range(0, 50000, 500):
            confirmed = range(start, start + 500, 2)
            db.execute(
                insert(LearningRecord),
                [
                    {
                        **common,
                        "id": f"rr{i:08}",
                        "subject_id": seed["subject_id"],
                        "submission_id": original.submission_id,
                        "summary": "已确认",
                        "source": "manual",
                    }
                    for i in confirmed
                ],
            )
            db.execute(
                insert(KnowledgeOccurrence),
                [
                    {
                        "id": f"ro{i:08}",
                        "family_id": family,
                        "knowledge_item_id": knowledge_id,
                        "learning_record_id": f"rr{i:08}",
                        "occurred_at": now,
                    }
                    for i in confirmed
                ],
            )
            db.execute(
                insert(MistakeQuestion),
                [
                    {
                        **common,
                        "id": f"rq{i:08}",
                        "subject_id": seed["subject_id"],
                        "subject_name": "数学",
                        "question": "题" * (8000 if i > 49800 else 8),
                        "stem_hash": "b" * 64,
                        "attempt_count": 2,
                        "latest_id": f"rb{i:08}",
                    }
                    for i in range(start, start + 500)
                ],
            )
            db.execute(
                insert(MistakeAttempt),
                [
                    {
                        **common,
                        "id": f"r{prefix}{i:08}",
                        "question_id": f"rq{i:08}",
                        "input_id": f"ri{i:08}",
                        "input_revision": 1,
                        "source_item_key": prefix,
                        "basis": "parent",
                    }
                    for i in range(start, start + 500)
                    for prefix in "ab"
                ],
            )
            db.execute(
                insert(MistakeLearningLink),
                [
                    {
                        "family_id": family,
                        "child_id": cid,
                        "attempt_id": f"ra{i:08}",
                        "learning_commit_id": f"rr{i:08}",
                        "event_key": "c" * 64,
                    }
                    for i in range(start, start + 500)
                    if i % 2 == 0
                ],
            )
    path = f"/api/v1/children/{cid}/mistakes"
    previous_calls = None
    for state in ("pending_review", "recorded"):
        for limit in (1, 50):
            calls = []

            def observe(conn, cursor, statement, params, ctx, many, calls=calls):
                if statement.lstrip().upper().startswith("SELECT"):
                    calls.append((statement, params))

            event.listen(app.state.database.engine, "before_cursor_execute", observe)
            tracemalloc.start()
            started = time.perf_counter()
            try:
                response = client.get(
                    path,
                    headers=h,
                    params={
                        "review_state": state,
                        "subject": seed["subject_id"],
                        "limit": limit,
                    },
                )
                elapsed = time.perf_counter() - started
                _, peak = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
                event.remove(app.state.database.engine, "before_cursor_execute", observe)
            assert response.status_code == 200, response.text
            data = response.json()
            assert data["total"] == 25000 and len(data["items"]) == limit
            assert all(x["review_state"] == state for x in data["items"])
            assert len(response.content) < 256 * 1024 and peak < 16 * 1024 * 1024
            assert len(calls) <= 10
            if previous_calls is not None:
                assert len(calls) == previous_calls
            previous_calls = len(calls)
            mysql = app.state.database.engine.dialect.name == "mysql"
            plans = []
            with app.state.database.engine.connect() as conn:
                for sql, params in calls:
                    if "FROM mistake_questions" not in sql:
                        continue
                    plan = (
                        conn.exec_driver_sql(
                            ("EXPLAIN " if mysql else "EXPLAIN QUERY PLAN ") + sql, params
                        )
                        .mappings()
                        .all()
                    )
                    plans.append(plan)
                    assert "ix_knowledge_occurrences_family_record_knowledge" in str(plan)
                    if "mistake_questions.subject_id =" in sql:
                        assert "ix_mistake_subject" in str(plan)
                    if "ORDER BY mistake_questions" in sql:
                        if mysql:
                            assert plan[0]["key"] == "ix_mistake_subject"
                            assert "filesort" not in str(plan[0]["Extra"])
                        else:
                            assert "TEMP B-TREE" not in str(plan)
            print(
                "MR05",
                app.state.database.engine.dialect.name,
                state,
                limit,
                "queries",
                len(calls),
                "bytes",
                len(response.content),
                "peak",
                peak,
                "seconds",
                round(elapsed, 3),
                "plans",
                plans,
            )
            next_page = client.get(
                path,
                headers=h,
                params={
                    "review_state": state,
                    "subject": seed["subject_id"],
                    "limit": limit,
                    "cursor": data["next_cursor"],
                },
            )
            assert next_page.status_code == 200, next_page.text
            assert not {x["id"] for x in data["items"]} & {
                x["id"] for x in next_page.json()["items"]
            }
