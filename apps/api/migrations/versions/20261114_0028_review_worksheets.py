"""Add bounded daily review worksheet reservations and question rows."""

import sqlalchemy as sa
from alembic import op

revision = "20261114_0028"
down_revision = "20261105_0027"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "review_worksheets",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("family_id", sa.String(80), nullable=False),
        sa.Column("child_id", sa.String(36), sa.ForeignKey("children.id"), nullable=False),
        sa.Column("plan_id", sa.String(36), sa.ForeignKey("daily_review_plans.id"), nullable=False),
        sa.Column("plan_date", sa.Date(), nullable=False),
        sa.Column("state", sa.String(20), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("explicit_retries", sa.Integer(), nullable=False),
        sa.Column("failed_attempt", sa.Integer()),
        sa.Column("lease_token", sa.String(36)),
        sa.Column("lease_until", sa.DateTime()),
        sa.Column("available_at", sa.DateTime(), nullable=False),
        sa.Column("search_status", sa.String(20), nullable=False),
        sa.Column("safe_error_code", sa.String(40)),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("family_id", "child_id", "plan_date", name="uq_worksheet_scope_day"),
    )
    op.create_index("ix_worksheet_claim", "review_worksheets", ["state", "available_at", "id"])
    op.create_index("ix_worksheet_lease", "review_worksheets", ["state", "lease_until", "id"])
    op.create_index("ix_worksheet_expiry", "review_worksheets", ["plan_date", "id"])
    op.create_table(
        "review_worksheet_questions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("family_id", sa.String(80), nullable=False),
        sa.Column("child_id", sa.String(36), nullable=False),
        sa.Column(
            "worksheet_id",
            sa.String(36),
            sa.ForeignKey("review_worksheets.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "plan_item_id",
            sa.String(36),
            sa.ForeignKey("daily_review_plan_items.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(20)),
        sa.Column("prompt", sa.String(240)),
        sa.Column("answer", sa.String(120)),
        sa.Column("explanation", sa.String(240)),
        sa.Column("source_title", sa.String(120)),
        sa.Column("source_domain", sa.String(253)),
        sa.Column("source_url", sa.String(2048)),
        sa.UniqueConstraint("worksheet_id", "ordinal", name="uq_worksheet_question_ordinal"),
        sa.UniqueConstraint("worksheet_id", "plan_item_id", name="uq_worksheet_plan_item"),
    )
    op.create_index(
        "ix_worksheet_questions_scope",
        "review_worksheet_questions",
        ["family_id", "child_id", "worksheet_id", "ordinal"],
    )


def downgrade() -> None:
    op.drop_table("review_worksheet_questions")
    op.drop_table("review_worksheets")
