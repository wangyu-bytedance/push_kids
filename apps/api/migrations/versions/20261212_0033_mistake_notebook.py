"""Add the independent notebook, leaving existing submissions as learning."""

import sqlalchemy as sa
from alembic import op

revision = "20261212_0033"
down_revision = "20261212_0032"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "learning_submissions",
        sa.Column("intake_kind", sa.String(16), nullable=False, server_default="learning"),
    )
    op.add_column("learning_submissions", sa.Column("intake_actor", sa.String(36)))
    op.create_table(
        "mistake_inventories",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("family_id", "child_id", name="uq_mistake_inventory"),
    )
    op.create_table(
        "mistake_questions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("question_key", sa.String(length=36), nullable=False),
        sa.Column("subject_id", sa.String(length=36), nullable=False),
        sa.Column("subject_name", sa.String(length=40), nullable=False),
        sa.Column("stem_hash", sa.String(length=64), nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("question_type", sa.String(length=120), nullable=True),
        sa.Column("diagram", sa.Text(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("state", sa.String(length=20), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("latest_id", sa.String(length=36), nullable=False),
        sa.Column("occurred_at", sa.DateTime(), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("family_id", "child_id", "question_key", name="uq_mistake_key"),
    )
    op.create_index(
        "ix_mistake_day",
        "mistake_questions",
        ["family_id", "child_id", "occurred_at", "id"],
        unique=False,
    )
    op.create_index(
        "ix_mistake_similar",
        "mistake_questions",
        ["family_id", "child_id", "subject_id", "stem_hash", "id"],
        unique=False,
    )
    op.create_index(
        "ix_mistake_state",
        "mistake_questions",
        ["family_id", "child_id", "state", "occurred_at", "id"],
        unique=False,
    )
    op.create_index(
        "ix_mistake_subject",
        "mistake_questions",
        ["family_id", "child_id", "subject_id", "occurred_at", "id"],
        unique=False,
    )
    op.create_table(
        "mistake_save_receipts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("input_id", sa.String(length=36), nullable=False),
        sa.Column("input_revision", sa.Integer(), nullable=False),
        sa.Column("actor_id", sa.String(length=36), nullable=False),
        sa.Column("commit_key", sa.String(length=64), nullable=False),
        sa.Column("payload_digest", sa.String(length=64), nullable=False),
        sa.Column("save_mode", sa.String(length=24), nullable=False),
        sa.Column("question_id", sa.String(length=36), nullable=True),
        sa.Column("result_json", sa.Text(), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("family_id", "child_id", "commit_key", name="uq_mistake_commit"),
    )
    op.create_index(
        "ix_mistake_receipt_input",
        "mistake_save_receipts",
        ["family_id", "child_id", "input_id", "input_revision"],
        unique=False,
    )
    op.create_index(
        "ix_mistake_receipt_question",
        "mistake_save_receipts",
        ["family_id", "child_id", "question_id"],
        unique=False,
    )
    op.create_table(
        "mistake_attempts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("question_id", sa.String(length=36), nullable=False),
        sa.Column("input_id", sa.String(length=36), nullable=False),
        sa.Column("input_revision", sa.Integer(), nullable=False),
        sa.Column("source_item_key", sa.String(length=64), nullable=False),
        sa.Column("occurred_at", sa.DateTime(), nullable=False),
        sa.Column("answer", sa.Text(), nullable=True),
        sa.Column("reference_answer", sa.Text(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("basis", sa.String(length=24), nullable=False),
        sa.Column("mark", sa.String(length=120), nullable=True),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["question_id"], ["mistake_questions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "family_id",
            "child_id",
            "input_id",
            "input_revision",
            "source_item_key",
            name="uq_mistake_occurrence",
        ),
    )
    op.create_index(
        "ix_mistake_attempt_page",
        "mistake_attempts",
        ["family_id", "child_id", "question_id", "occurred_at", "id"],
        unique=False,
    )
    op.create_table(
        "mistake_inputs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("subject_id", sa.String(length=36), nullable=False),
        sa.Column("actor_id", sa.String(length=36), nullable=False),
        sa.Column("expected_count", sa.Integer(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("phase", sa.String(length=24), nullable=False),
        sa.Column("selection_json", sa.Text(), nullable=False),
        sa.Column("result_json", sa.Text(), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["id"], ["learning_submissions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_mistake_input_scope",
        "mistake_inputs",
        ["family_id", "child_id", "phase", "created_at", "id"],
        unique=False,
    )
    op.create_table(
        "mistake_knowledge_links",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("question_id", sa.String(length=36), nullable=False),
        sa.Column("concept_id", sa.String(length=36), nullable=False),
        sa.Column("point_id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("point_name", sa.String(length=120), nullable=True),
        sa.Column("target_json", sa.Text(), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["question_id"], ["mistake_questions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("question_id", "concept_id", "point_id", name="uq_mistake_point"),
    )
    op.create_index(
        "ix_mistake_concept",
        "mistake_knowledge_links",
        ["family_id", "child_id", "concept_id", "question_id"],
        unique=False,
    )
    op.create_table(
        "mistake_learning_links",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("attempt_id", sa.String(length=36), nullable=False),
        sa.Column("learning_commit_id", sa.String(length=36), nullable=False),
        sa.Column("event_key", sa.String(length=64), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["attempt_id"], ["mistake_attempts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("attempt_id", "learning_commit_id", name="uq_mistake_learning"),
        sa.UniqueConstraint(
            "family_id", "child_id", "attempt_id", "event_key", name="uq_mistake_learning_event"
        ),
    )
    op.create_table(
        "mistake_sources",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("attempt_id", sa.String(length=36), nullable=False),
        sa.Column("media_id", sa.String(length=36), nullable=False),
        sa.Column("submission_id", sa.String(length=36), nullable=False),
        sa.Column("fragment_key", sa.String(length=64), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("region_json", sa.String(length=400), nullable=True),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["attempt_id"], ["mistake_attempts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("attempt_id", "media_id", "fragment_key", name="uq_mistake_fragment"),
    )
    op.create_index(
        "ix_mistake_references",
        "mistake_sources",
        ["family_id", "child_id", "submission_id", "media_id"],
        unique=False,
    )
    op.create_index(
        "ix_mistake_source",
        "mistake_sources",
        ["family_id", "child_id", "attempt_id", "ordinal"],
        unique=False,
    )


def downgrade() -> None:
    # Empty installations can roll back. Never discard an attempt, receipt or private upload.
    conn = op.get_bind()
    tables = (
        "mistake_sources",
        "mistake_learning_links",
        "mistake_knowledge_links",
        "mistake_inputs",
        "mistake_attempts",
        "mistake_save_receipts",
        "mistake_questions",
        "mistake_inventories",
    )
    if conn.execute(
        sa.text(
            "SELECT 1 FROM learning_submissions WHERE intake_kind <> 'learning' "
            "OR intake_actor IS NOT NULL LIMIT 1"
        )
    ).first() or any(
        conn.execute(sa.text(f"SELECT 1 FROM {table} LIMIT 1")).first() for table in tables
    ):
        raise RuntimeError("Cannot discard mistake notebook data or private material")
    for table in tables:
        op.drop_table(table)
    op.drop_column("learning_submissions", "intake_actor")
    op.drop_column("learning_submissions", "intake_kind")
