"""Record approved historical review rebuilds atomically with their changes."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision = "20261115_0030"
down_revision = "20261115_0029"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "historical_review_batches",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("family_id", sa.String(80), nullable=False),
        sa.Column(
            "child_id",
            sa.String(36),
            sa.ForeignKey("children.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("state", sa.String(20), nullable=False),
        sa.Column(
            "rollback_json", sa.Text().with_variant(mysql.MEDIUMTEXT(), "mysql"), nullable=False
        ),
    )
    op.create_index(
        "ix_historical_review_batch_scope",
        "historical_review_batches",
        ["family_id", "child_id", "id"],
    )


def downgrade() -> None:
    # Preserve recovery evidence while a batch can still be reverted.
    count = (
        op.get_bind()
        .execute(sa.text("SELECT COUNT(*) FROM historical_review_batches WHERE state = 'applied'"))
        .scalar_one()
    )
    if count:
        raise RuntimeError("Rollback historical review batches before removing their journal")
    op.drop_table("historical_review_batches")
