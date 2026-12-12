"""Notebook expansion preserves legacy learning and refuses destructive reversal."""

import pytest
from alembic import command
from sqlalchemy import create_engine, inspect, text

from tests.integration.test_notification_migration import _config, _seed


def test_additive_upgrade_and_safe_only_empty_reversal(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'mistake.db'}"
    monkeypatch.setenv("PUSH_KIDS_DATABASE_URL", url)
    config = _config(url)
    command.upgrade(config, "20261024_0025")
    _seed(url)
    command.upgrade(config, "20261212_0032")
    engine = create_engine(url)
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO learning_submissions (id,family_id,child_id,"
                "occurred_at,source,state,created_at,updated_at) "
                "VALUES ('older','family-1','child-1',CURRENT_TIMESTAMP,'manual',"
                "'queued',CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)"
            )
        )
    command.upgrade(config, "head")
    with engine.begin() as conn:
        assert (
            conn.scalar(text("SELECT intake_kind FROM learning_submissions WHERE id='older'"))
            == "learning"
        )
        conn.execute(text("UPDATE learning_submissions SET intake_kind='mistake' WHERE id='older'"))
    with pytest.raises(RuntimeError, match="Cannot discard mistake"):
        command.downgrade(config, "20261212_0032")
    assert inspect(engine).has_table("mistake_questions")
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE learning_submissions SET intake_kind='learning' WHERE id='older'")
        )
    command.downgrade(config, "20261212_0032")
    assert not inspect(engine).has_table("mistake_questions")
    command.upgrade(config, "head")
    assert inspect(engine).has_table("mistake_questions")
    engine.dispose()
