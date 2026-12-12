"""Closed local SQLite transition from name uniqueness to canonical identity."""

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import inspect
from sqlalchemy.engine import Engine


def replace_legacy_name_constraint(engine: Engine) -> None:
    """Rebuild atomically with referencing rows and original triggers preserved.

    SQLite cannot drop a table-owned UNIQUE autoindex. Foreign keys must be disabled
    before BEGIN, or dropping the old table can cascade-delete historical rows.
    This startup-only transition never runs inside a user transaction.
    """
    with engine.connect() as connection:
        constraints = inspect(connection).get_unique_constraints("knowledge_items")
        connection.commit()
        if not any(item["name"] == "uq_knowledge_identity" for item in constraints):
            return
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.commit()
        try:
            if connection.exec_driver_sql("PRAGMA foreign_keys").scalar() != 0:
                raise RuntimeError("SQLite identity migration requires foreign keys suspended")
            connection.commit()
            with connection.begin():
                connection.exec_driver_sql("BEGIN IMMEDIATE")
                if connection.exec_driver_sql("PRAGMA foreign_key_check").first():
                    raise RuntimeError("SQLite identity migration found invalid historical links")
                triggers = connection.exec_driver_sql(
                    "SELECT name,sql FROM sqlite_master WHERE type='trigger' "
                    "AND LOWER(sql) LIKE '%knowledge_items%'"
                ).all()
                for name, _ in triggers:
                    connection.exec_driver_sql('DROP TRIGGER "' + name.replace('"', '""') + '"')
                operations = Operations(MigrationContext.configure(connection))
                with operations.batch_alter_table("knowledge_items") as batch:
                    batch.drop_constraint("uq_knowledge_identity", type_="unique")
                    batch.create_index(
                        "ix_knowledge_legacy_lookup",
                        ["family_id", "child_id", "subject_id", "normalized_name", "category"],
                    )
                for _, statement in triggers:
                    connection.exec_driver_sql(statement)
                if connection.exec_driver_sql("PRAGMA foreign_key_check").first():
                    raise RuntimeError("SQLite identity migration damaged historical links")
        finally:
            connection.rollback()
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            if connection.exec_driver_sql("PRAGMA foreign_keys").scalar() != 1:
                raise RuntimeError("SQLite identity migration failed to restore foreign keys")
