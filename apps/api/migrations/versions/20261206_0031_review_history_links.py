"""Keep historical review evidence linked without moving feedback."""

import sqlalchemy as sa
from alembic import op

revision = "20261206_0031"
down_revision = "20261115_0030"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "review_history_links",
        sa.Column(
            "target_knowledge_id",
            sa.String(36),
            sa.ForeignKey("knowledge_items.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "source_review_id",
            sa.String(36),
            sa.ForeignKey("review_items.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("family_id", sa.String(80), nullable=False),
        sa.Column("child_id", sa.String(36), nullable=False),
        sa.Column("related_scope", sa.String(240), nullable=False),
    )
    op.create_index(
        "ix_review_history_target",
        "review_history_links",
        ["family_id", "child_id", "target_knowledge_id"],
    )
    op.create_index("ix_review_history_source", "review_history_links", ["source_review_id"])


def downgrade() -> None:
    if op.get_bind().execute(sa.text("SELECT 1 FROM review_history_links LIMIT 1")).first():
        raise RuntimeError("Restore the catalog batch before removing review history links")
    op.drop_table("review_history_links")
