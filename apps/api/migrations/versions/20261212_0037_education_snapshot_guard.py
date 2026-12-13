"""Guard cancellation and seek one actor's learning receipts without loading bodies."""

import sqlalchemy as sa
from alembic import op

revision = "20261212_0037"
down_revision = "20261212_0036"
branch_labels = None
depends_on = None

INDEX = "ix_edu_operations_batch_actor"
KEYS = ["family_id", "child_id", "actor_id", "command", "resource_id", "created_at", "id"]


def upgrade() -> None:
    # A MySQL interruption may leave either DDL step committed. Resume only exact matches.
    schema = sa.inspect(op.get_bind())
    inputs = {c["name"]: c for c in schema.get_columns("edu_inputs")}
    indexes = {i["name"]: i for i in schema.get_indexes("edu_operations")}
    clock = inputs.get("cancel_revision")
    if clock is not None and (
        clock["nullable"]
        or not isinstance(clock["type"], sa.Integer)
        or str(clock["default"]).strip("'()") != "0"
    ):
        raise RuntimeError("Conflicting Education cancel clock")
    if INDEX in indexes and (indexes[INDEX]["column_names"] != KEYS or indexes[INDEX]["unique"]):
        raise RuntimeError("Conflicting Education receipt lookup")
    if clock is None:
        op.add_column(
            "edu_inputs",
            sa.Column("cancel_revision", sa.Integer(), nullable=False, server_default=sa.text("0")),
        )
    if INDEX not in indexes:
        op.create_index(INDEX, "edu_operations", KEYS)


def downgrade() -> None:
    # Reject before either DDL step, including when downgrading across both revisions.
    connection = op.get_bind()
    if connection.scalar(
        sa.text(
            "SELECT 1 FROM mistake_inputs WHERE contract_version IS NOT NULL "
            "OR subject_id IS NULL LIMIT 1"
        )
    ):
        raise RuntimeError("Cannot discard versioned or unclassified mistake inputs.")
    for name in sa.inspect(connection).get_table_names():
        if name.startswith("edu_") and connection.scalar(
            sa.select(1).select_from(sa.table(name)).limit(1)
        ):
            raise RuntimeError("Cannot discard Education history. Retain compatible reads.")
    op.drop_index(INDEX, table_name="edu_operations")
    op.drop_column("edu_inputs", "cancel_revision")
