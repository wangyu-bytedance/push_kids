"""Persist evidence-bound review materials and daily question selections."""

import sqlalchemy as sa
from alembic import op

revision = "20261115_0029"
down_revision = "20261114_0028"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "knowledge_review_materials",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("family_id", sa.String(80), nullable=False),
        sa.Column(
            "child_id",
            sa.String(36),
            sa.ForeignKey("children.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "submission_id",
            sa.String(36),
            sa.ForeignKey("learning_submissions.id", ondelete="CASCADE"),
        ),
        sa.Column(
            "knowledge_id", sa.String(36), sa.ForeignKey("knowledge_items.id", ondelete="CASCADE")
        ),
        sa.Column("source_key", sa.String(180), nullable=False),
        sa.Column("knowledge_index", sa.Integer()),
        sa.Column("review_id", sa.String(36)),
        sa.Column("review_key", sa.String(48)),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("subject_name", sa.String(40), nullable=False),
        sa.Column("rules_json", sa.Text(), nullable=False),
        sa.Column("exam_points_json", sa.Text(), nullable=False),
        sa.Column("checked_points_json", sa.Text(), nullable=False),
        sa.Column("points_prepared", sa.Boolean(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("edit_version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("explicit_retries", sa.Integer(), nullable=False),
        sa.Column("lease_token", sa.String(36)),
        sa.Column("lease_until", sa.DateTime()),
        sa.Column("available_at", sa.DateTime(), nullable=False),
        sa.Column("error_code", sa.String(40)),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("family_id", "child_id", "source_key", name="uq_kreview_source"),
    )
    op.create_index(
        "ix_kreview_submission",
        "knowledge_review_materials",
        ["family_id", "submission_id", "source_key"],
    )
    op.create_index(
        "ix_kreview_knowledge",
        "knowledge_review_materials",
        ["family_id", "child_id", "knowledge_id", "created_at", "id"],
    )
    op.create_index(
        "ix_kreview_claim", "knowledge_review_materials", ["status", "available_at", "id"]
    )
    op.create_index(
        "ix_kreview_lease", "knowledge_review_materials", ["status", "lease_until", "id"]
    )
    op.create_table(
        "knowledge_review_questions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("family_id", sa.String(80), nullable=False),
        sa.Column("child_id", sa.String(36), nullable=False),
        sa.Column(
            "material_id",
            sa.String(36),
            sa.ForeignKey("knowledge_review_materials.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "knowledge_id",
            sa.String(36),
            sa.ForeignKey("knowledge_items.id", ondelete="CASCADE"),
        ),
        sa.Column("exam_point_id", sa.String(36), nullable=False),
        sa.Column("exam_point_key", sa.String(64), nullable=False),
        sa.Column("exam_point_label", sa.String(100), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("prompt", sa.String(240), nullable=False),
        sa.Column("answer", sa.String(120), nullable=False),
        sa.Column("explanation", sa.String(240), nullable=False),
        sa.UniqueConstraint("material_id", "exam_point_id", "ordinal", name="uq_kquestion_ordinal"),
    )
    op.create_index(
        "ix_kquestion_material",
        "knowledge_review_questions",
        ["family_id", "child_id", "material_id", "id"],
    )
    op.create_index(
        "ix_kquestion_point",
        "knowledge_review_questions",
        ["family_id", "child_id", "exam_point_key", "material_id"],
    )
    op.create_index(
        "ix_kquestion_topic",
        "knowledge_review_questions",
        ["family_id", "child_id", "knowledge_id", "id"],
    )
    op.create_index(
        "ix_kquestion_topic_label",
        "knowledge_review_questions",
        ["family_id", "child_id", "knowledge_id", "exam_point_label", "id"],
    )
    op.create_table(
        "review_worksheet_bank_picks",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("family_id", sa.String(80), nullable=False),
        sa.Column(
            "child_id",
            sa.String(36),
            sa.ForeignKey("children.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "plan_id",
            sa.String(36),
            sa.ForeignKey("daily_review_plans.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "plan_item_id",
            sa.String(36),
            sa.ForeignKey("daily_review_plan_items.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "knowledge_id",
            sa.String(36),
            sa.ForeignKey("knowledge_items.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "question_id",
            sa.String(36),
            sa.ForeignKey("knowledge_review_questions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("plan_date", sa.Date(), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.UniqueConstraint(
            "family_id", "child_id", "plan_date", "knowledge_id", name="uq_bank_day_topic"
        ),
    )
    op.create_index(
        "ix_bank_picks_history",
        "review_worksheet_bank_picks",
        ["family_id", "child_id", "knowledge_id", "plan_date", "id"],
    )
    op.create_index("ix_bank_picks_expiry", "review_worksheet_bank_picks", ["plan_date", "id"])


def downgrade() -> None:
    op.drop_table("review_worksheet_bank_picks")
    op.drop_table("knowledge_review_questions")
    op.drop_table("knowledge_review_materials")
