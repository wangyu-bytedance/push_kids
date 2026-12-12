"""The read-path index is additive and reversible without discarding facts."""

from alembic import command
from sqlalchemy import create_engine, inspect

from tests.integration.test_notification_migration import _config, _seed


def test_review_index_upgrade_and_reversal_preserve_data(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'review-index.db'}"
    monkeypatch.setenv("PUSH_KIDS_DATABASE_URL", url)
    config = _config(url)
    command.upgrade(config, "20261024_0025")
    _seed(url)
    command.upgrade(config, "20261212_0034")
    engine = create_engine(url)
    index = "ix_knowledge_occurrences_family_record_knowledge"
    with engine.connect() as conn:
        before = conn.exec_driver_sql("SELECT id, family_id, name FROM children ORDER BY id").all()
    assert index not in {x["name"] for x in inspect(engine).get_indexes("knowledge_occurrences")}
    command.upgrade(config, "20261212_0035")
    actual = next(
        x for x in inspect(engine).get_indexes("knowledge_occurrences") if x["name"] == index
    )
    assert actual["column_names"] == ["family_id", "learning_record_id", "knowledge_item_id"]
    command.downgrade(config, "20261212_0034")
    assert index not in {x["name"] for x in inspect(engine).get_indexes("knowledge_occurrences")}
    with engine.connect() as conn:
        assert (
            conn.exec_driver_sql("SELECT id, family_id, name FROM children ORDER BY id").all()
            == before
        )
    command.upgrade(config, "20261212_0035")
    assert index in {x["name"] for x in inspect(engine).get_indexes("knowledge_occurrences")}
    engine.dispose()
