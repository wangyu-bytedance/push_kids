"""End-to-end parent commands and durable, scoped learning receipts."""

from datetime import timedelta

import pytest
from push_kids.learning import save_results
from push_kids.learning.intake_models import LearningCommitReceipt
from push_kids.persistence.models import (
    AgentJob,
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    ReviewFeedback,
    ReviewItem,
)
from push_kids.platform.time import utcnow
from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError

URL = "/api/v1/submissions"


def setup(client, app, family_headers, child, subject="数学"):
    app.state.settings.automatic_intake_enabled = True
    created = client.post(
        "/api/v1/subjects", headers=family_headers, json={"child_id": child["id"], "name": subject}
    )
    created.raise_for_status()
    return {
        "child_id": child["id"],
        "occurred_at": (utcnow() - timedelta(days=3)).isoformat(),
        "subject_id": created.json()["id"],
        "input_text": "数学学习了6的分与合",
    }


def post(client, headers, body, action="", key="new-learning-key"):
    return client.post(URL + action, headers={**headers, "Idempotency-Key": key}, json=body)


def auto(body):
    return {
        **{k: v for k, v in body.items() if k != "subject_id"},
        "save_intent": True,
        "save_mode": "auto",
        "input_revision": 1,
    }


def version(view):
    return dict(expected_input_revision=view["input_revision"], resolution_id=view["resolution_id"])


def test_manual_without_model_and_immutable_history(client, app, family_headers, child):
    body = setup(client, app, family_headers, child)
    response = post(client, family_headers, body, "/manual-learning")
    assert response.status_code == 200, response.text
    view = response.json()
    assert view["save_state"] == "saved", view
    assert view["commit_receipts"][0]["save_mode"] == "manual_confirm"
    assert post(client, family_headers, body, "/manual-learning").json()["id"] == view["id"]
    path = "/" + view["id"]
    assert post(client, family_headers, {}, path + "/cancel").json()["save_state"] == "saved"
    note = {"commit_id": view["commit_receipts"][0]["commit_id"], "note": "补记教材页码"}
    for _ in range(2):
        corrected = post(client, family_headers, note, path + "/corrections", "append-note")
        assert corrected.json()["corrections"][0]["note"] == note["note"]
        assert len(corrected.json()["corrections"]) == 1
    assert (
        post(
            client,
            family_headers,
            {**note, "occurred_at": utcnow().isoformat()},
            path + "/corrections",
            "bad-change",
        ).status_code
        == 409
    )
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(AgentJob.id))) == 0
        assert db.scalar(select(func.count(LearningRecord.id))) == 1


def test_partial_cancel_does_not_remove_commits(client, app, family_headers, child):
    body = setup(client, app, family_headers, child)
    body["input_text"] = "数学，学习了6的分与合，测量树的高度"
    sid = post(client, family_headers, auto(body)).json()["id"]
    assert app.state.worker.process_one()
    view = client.get(URL + "/" + sid, headers=family_headers).json()
    assert (view["save_state"], view["saved_count"], view["unresolved_count"]) == (
        "partial",
        1,
        1,
    ), view
    assert view["resolutions"][0]["name"] == "测量树的高度"
    history = client.get(
        f"/api/v1/children/{child['id']}/history?view=confirmed", headers=family_headers
    ).json()
    assert len(history["items"]) == 1 and history["items"][0]["state"] == "confirmed"
    for _ in range(2):
        closed = post(client, family_headers, {}, "/" + sid + "/cancel").json()
        assert closed["save_state"] == "saved" and closed["cancelled_count"] == 1
        assert closed["commit_receipts"] == view["commit_receipts"]
    assert post(client, family_headers, version(view), "/" + sid + "/save-retry").status_code == 409
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(LearningRecord.id))) == 1


@pytest.mark.parametrize(
    "table",
    [
        "learning_records",
        "knowledge_items",
        "knowledge_coverage_jobs",
        "knowledge_occurrences",
        "knowledge_concept_definitions",
        "knowledge_exam_point_definitions",
        "knowledge_observed_points",
        "knowledge_observed_evidence",
        "review_items",
        "learning_commit_receipts",
        "knowledge_review_materials",
    ],
)
def test_partial_sql_failure_rolls_back_entire_segment(client, app, family_headers, child, table):
    """Fail after a real SQL insert, including SAVEPOINT-owned catalogue rows."""
    from push_kids.knowledge.identity_models import (
        ExamPointDefinition,
        KnowledgeConceptDefinition,
        KnowledgeObservedEvidence,
        KnowledgeObservedPoint,
    )
    from push_kids.knowledge.review_models import ReviewMaterial
    from push_kids.persistence.models import KnowledgeCoverageJob
    from sqlalchemy import event

    body = setup(client, app, family_headers, child)
    database = app.state.database
    if table == "knowledge_review_materials":
        database.session_factory.configure(
            info={**database.session_factory.kw["info"], "review_materials_enabled": True}
        )
    sid = post(client, family_headers, auto(body)).json()["id"]
    hits = []

    def fail_after_insert(_conn, _cursor, statement, _values, *_args):
        if not hits and statement.lower().startswith(f"insert into {table} "):
            hits.append(table)
            raise OperationalError("simulated", {}, Exception("write interrupted"))

    event.listen(database.engine, "after_cursor_execute", fail_after_insert)
    try:
        assert app.state.worker.process_one()
    finally:
        event.remove(database.engine, "after_cursor_execute", fail_after_insert)
    assert hits == [table]
    view = client.get(URL + "/" + sid, headers=family_headers).json()
    assert view["save_state"] == "save_failed" and view["saved_count"] == 0
    with database.session_factory() as db:
        for model in (
            LearningRecord,
            KnowledgeItem,
            KnowledgeCoverageJob,
            KnowledgeOccurrence,
            KnowledgeConceptDefinition,
            ExamPointDefinition,
            KnowledgeObservedPoint,
            KnowledgeObservedEvidence,
            ReviewItem,
            ReviewFeedback,
            LearningCommitReceipt,
            ReviewMaterial,
        ):
            assert db.scalar(select(func.count()).select_from(model)) == 0, model
    retry = post(client, family_headers, version(view), "/" + sid + "/save-retry", "retry-fault")
    assert retry.status_code == 200 and retry.json()["saved_count"] == 1
    assert not app.state.worker.process_one()


def test_rollback_then_retry_without_provider(client, app, family_headers, child, monkeypatch):
    body = setup(client, app, family_headers, child)
    sid = post(client, family_headers, auto(body)).json()["id"]
    write = save_results.create_learning_record

    def fail(*args, **kwargs):
        write(*args, **kwargs)
        raise OperationalError("write", {}, Exception("rollback"))

    with monkeypatch.context() as patch:
        patch.setattr(save_results, "create_learning_record", fail)
        assert app.state.worker.process_one()
    view = client.get(URL + "/" + sid, headers=family_headers).json()
    assert view["save_state"] == "save_failed", view
    with app.state.database.session_factory() as db:
        for m in (
            LearningRecord,
            KnowledgeItem,
            KnowledgeOccurrence,
            ReviewItem,
            LearningCommitReceipt,
            ReviewFeedback,
        ):
            assert db.scalar(select(func.count(m.id))) == 0
    for _ in range(2):
        v = post(client, family_headers, version(view), "/" + sid + "/save-retry").json()
        assert v["saved_count"] == 1
    assert not app.state.worker.process_one()


def test_parent_takes_over_server_work(client, app, family_headers, child):
    body = setup(client, app, family_headers, child)
    view = post(client, family_headers, auto(body)).json()
    path = "/" + view["id"] + "/manual-learning"
    command = {**version(view), "subject_id": body["subject_id"], "input_text": "7的分与合"}
    for _ in range(2):
        saved = post(client, family_headers, command, path)
        assert saved.status_code == 200, saved.text
        assert saved.json()["save_state"] == "saved"
    assert not app.state.worker.process_one()
    assert post(client, family_headers, command, path, "another-try").status_code == 409
    assert post(client, {"X-Family-ID": "other"}, command, path, "other-family").status_code == 404


def test_direct_hanzi_continuation_no_double_save(client, app, family_headers, child):
    body = setup(client, app, family_headers, child, "语文")
    body["kind"] = "hanzi"
    body["input_text"] = "清晴情请青睛树木花草日月星空上下左右东西南北"
    view = post(client, family_headers, body, "/manual-learning").json()
    assert view["saved_count"] == 20 and view["remaining_count"] == 2, view
    path = "/" + view["id"] + "/save-retry"
    for _ in range(2):
        final = post(client, family_headers, version(view), path, "continue-chars").json()
        assert final["saved_count"] == 22 and final["receipt_count"] == 2
    assert post(client, family_headers, version(view), path, "stale-version").status_code == 409
