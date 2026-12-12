"""One recoverable edit per submission. No backfill of children's materials."""

import sqlalchemy as sa
from alembic import op

revision = "20261212_0034"
down_revision = "20261212_0033"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "learning_edited_drafts",
        sa.Column("submission_id", sa.String(36), nullable=False, primary_key=True),
        sa.Column("family_id", sa.String(80), nullable=False),
        sa.Column("child_id", sa.String(36), nullable=False),
        sa.Column("actor_id", sa.String(36), nullable=False),
        sa.Column("source_version", sa.String(64), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("content_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["submission_id"], ["learning_submissions.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("family_id", "child_id", "submission_id", name="uq_edited_draft_scope"),
    )


def downgrade() -> None:
    if op.get_bind().scalar(sa.text("SELECT 1 FROM learning_edited_drafts LIMIT 1")):
        raise RuntimeError("Cannot discard saved parent edits. Keep the compatible reader.")
    op.drop_table("learning_edited_drafts")
