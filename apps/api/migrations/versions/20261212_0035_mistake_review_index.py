"""Bound confirmed-source review lookup by family and exact learning record."""

from alembic import op

revision = "20261212_0035"
down_revision = "20261212_0034"
branch_labels = None
depends_on = None

INDEX = "ix_knowledge_occurrences_family_record_knowledge"


def upgrade() -> None:
    op.create_index(
        INDEX,
        "knowledge_occurrences",
        ["family_id", "learning_record_id", "knowledge_item_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(INDEX, table_name="knowledge_occurrences")
