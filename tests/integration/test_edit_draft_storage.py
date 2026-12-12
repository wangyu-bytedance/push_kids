"""Compare-and-swap and migration tests with isolated SQLite and MySQL fixtures."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from alembic import command
from push_kids.learning.intake_models import EditedDraft, LearningIntakeRequest
from sqlalchemy import create_engine, func, inspect, select, text

from tests.integration.test_automatic_intake_mysql import app as app
from tests.integration.test_edit_drafts import legacy, payload, put
from tests.integration.test_notification_migration import _config, _seed


def test_concurrent_save_and_authoritative_confirm(client, app, child, family_headers):
    path, original = legacy(client, app, child, family_headers)
    start = Barrier(2)

    def save(i):
        data = payload(original)
        data["content"]["summary"] = f"家长 {i} 的版本"
        start.wait(timeout=15)
        return put(client, path, family_headers, data, "concurrent-" + str(i)).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(save, [1, 2])) == [200, 409]
    current = client.get(path + "/edit-draft", headers=family_headers)
    assert current.json()["draft_revision"] == 1
    assert "no-store" in current.headers["cache-control"]
    choice = original["proposal"]
    choice["summary"] = current.json()["content"]["summary"]
    response = client.post(
        path + "/confirm",
        headers=family_headers,
        json={
            "draft_revision": 1,
            "proposal": choice,
            "subject_id": original["subject_groups"][0]["subject_id"],
        },
    )
    assert response.status_code == 200, response.text
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(EditedDraft)) == 0
        assert (
            db.scalar(
                select(func.count())
                .select_from(LearningIntakeRequest)
                .where(LearningIntakeRequest.command == "keep-edits")
            )
            == 0
        )
    assert put(client, path, family_headers, payload(original)).status_code == 409


@pytest.mark.parametrize("action", ["confirm", "cancel"])
def test_concurrent_keep_and_close_require_the_same_version(
    client, app, child, family_headers, action
):
    path, original = legacy(client, app, child, family_headers)
    start = Barrier(2)

    def save():
        start.wait(timeout=15)
        return put(client, path, family_headers, payload(original)).status_code

    def close():
        data = {"draft_revision": 0}
        if action == "confirm":
            data.update(
                proposal=original["proposal"],
                subject_id=original["subject_groups"][0]["subject_id"],
            )
        start.wait(timeout=15)
        return client.post(path + "/" + action, headers=family_headers, json=data).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = [pool.submit(operation) for operation in [save, close]]
        save_status, end_status = [r.result() for r in results]
    assert sorted([save_status, end_status]) == [200, 409]
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(EditedDraft)) == int(save_status == 200)


def test_migrated_constraints_plans_and_empty_rollback(app, client, family_headers, child):
    engine = app.state.database.engine
    path, original = legacy(client, app, child, family_headers)
    assert put(client, path, family_headers, payload(original)).status_code == 200
    with engine.connect() as db:
        prefix = "EXPLAIN " if engine.dialect.name == "mysql" else "EXPLAIN QUERY PLAN "
        plan = db.execute(
            text(
                prefix + "SELECT revision FROM learning_edited_drafts "
                "WHERE family_id=:family AND child_id=:child AND submission_id=:sid"
            ),
            dict(family=family_headers["X-Family-ID"], child=child["id"], sid=original["id"]),
        )
        row = dict(plan.mappings().one())
        if engine.dialect.name == "mysql":
            assert row["key"] in {"PRIMARY", "uq_edited_draft_scope"} and row["rows"] == 1
        else:
            assert "SEARCH learning_edited_drafts USING INDEX" in row["detail"]
    if engine.dialect.name == "mysql":
        app.state.database.verify_cloud_schema(verify_triggers=True)
        config = _config(engine.url.render_as_string(hide_password=False).replace("%", "%%"))
        with pytest.raises(RuntimeError, match="Cannot discard saved parent edits"):
            command.downgrade(config, "20261212_0033")
        assert (
            client.get(path + "/edit-draft", headers=family_headers).json()["draft_revision"] == 1
        )
        assert (
            client.post(
                path + "/cancel", headers=family_headers, json={"draft_revision": 1}
            ).status_code
            == 200
        )
        command.downgrade(config, "20261212_0033")
        assert not inspect(engine).has_table("learning_edited_drafts")
        command.upgrade(config, "head")
        assert inspect(engine).has_table("learning_edited_drafts")
        app.state.database.verify_cloud_schema(verify_triggers=True)
        assert "ix_knowledge_occurrences_family_record_knowledge" in {
            index["name"] for index in inspect(engine).get_indexes("knowledge_occurrences")
        }


def test_edit_draft_migration_protects_data_and_cascades(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'draft.db'}"
    monkeypatch.setenv("PUSH_KIDS_DATABASE_URL", url)
    config = _config(url)
    command.upgrade(config, "20261024_0025")
    _seed(url)
    command.upgrade(config, "20261212_0033")
    engine = create_engine(url)
    with engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO learning_submissions (id,family_id,child_id,"
                "occurred_at,source,state,created_at,updated_at) "
                "VALUES ('parent','family-1','child-1',CURRENT_TIMESTAMP,'manual',"
                "'pending_confirmation',CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)"
            )
        )
    command.upgrade(config, "head")
    with engine.begin() as db:
        assert db.scalar(text("SELECT COUNT(*) FROM learning_edited_drafts")) == 0
        db.execute(
            text(
                "INSERT INTO learning_edited_drafts "
                "(submission_id,family_id,child_id,actor_id,source_version,revision,"
                "content_json,created_at,updated_at) VALUES "
                "('parent','family-1','child-1','local','v',1,'{}',CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)"
            )
        )
    with pytest.raises(RuntimeError, match="Cannot discard saved parent edits"):
        command.downgrade(config, "20261212_0033")
    with engine.begin() as db:
        db.exec_driver_sql("PRAGMA foreign_keys=ON")
        db.execute(text("DELETE FROM learning_submissions WHERE id='parent'"))
        assert db.scalar(text("SELECT COUNT(*) FROM learning_edited_drafts")) == 0
    command.downgrade(config, "20261212_0033")
    assert not inspect(engine).has_table("learning_edited_drafts")
    command.upgrade(config, "head")
    assert inspect(engine).has_table("learning_edited_drafts")
    engine.dispose()
