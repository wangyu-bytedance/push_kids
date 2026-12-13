"""Add Education 2 scoped records, then allow a subject hint only on new input.

Run only after checking the 0035 source schema and draining old writers. Keep DDL
independent of changing runtime models. A partially applied MySQL upgrade requires
exact structure reconciliation before continuing, never an automatic stamp or drop.
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision = "20261212_0036"
down_revision = "20261212_0035"
branch_labels = None
depends_on = None

TABLES = (
    "edu_contents",
    "edu_definition_map",
    "edu_operations",
    "edu_content_parts",
    "edu_coverage_clock",
    "edu_directories",
    "edu_inputs",
    "edu_lists",
    "edu_operation_parts",
    "edu_aggregates",
    "edu_books",
    "edu_entries",
    "edu_list_members",
    "edu_questions",
    "edu_runs",
    "edu_targets",
    "edu_edits",
    "edu_events",
    "edu_fields",
    "edu_list_occurrences",
    "edu_members",
    "edu_mistake_entries",
    "edu_pages",
    "edu_progress",
    "edu_attempt_details",
    "edu_candidates",
    "edu_selections",
    "edu_sources",
    "edu_attempt_sources",
    "edu_save_lines",
    "edu_selection_items",
    "edu_support",
    "edu_occurrence_sources",
)


def upgrade() -> None:
    """One-shot expand. On interrupted DDL inspect and recover before retrying."""
    if set(sa.inspect(op.get_bind()).get_table_names()).intersection(TABLES):
        raise RuntimeError("Partial Education expansion. Verify schema before recovery.")
    columns = {c["name"]: c for c in sa.inspect(op.get_bind()).get_columns("mistake_inputs")}
    if "contract_version" in columns or columns["subject_id"]["nullable"]:
        raise RuntimeError("Unexpected pre-expansion mistake_inputs schema")
    op.create_table(
        "edu_contents",
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("template_version", sa.Integer(), nullable=False),
        sa.Column("digest", sa.CHAR(length=64), nullable=False),
        sa.Column("part_count", sa.Integer(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_contents_scope"),
    )
    op.create_index("ix_edu_contents_child_id", "edu_contents", ["child_id"], unique=False)
    op.create_index(
        "ix_edu_contents_kind",
        "edu_contents",
        ["family_id", "child_id", "kind", "revision", "id"],
        unique=False,
    )
    op.create_table(
        "edu_definition_map",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("scope_key", sa.String(length=80), nullable=False),
        sa.Column("subject_name", sa.String(length=40), nullable=False),
        sa.Column("signature_version", sa.Integer(), nullable=False),
        sa.Column("semantic_key", sa.CHAR(length=64), nullable=False),
        sa.Column("concept_id", sa.String(length=36), nullable=False),
        sa.Column("original_signature", sa.CHAR(length=64), nullable=False),
        sa.Column("reviewed", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["concept_id"], ["knowledge_concept_definitions.id"], ondelete="RESTRICT", name=None
        ),
        sa.UniqueConstraint(
            "scope_key",
            "subject_name",
            "signature_version",
            "semantic_key",
            name="uq_edu_definition_map_key",
        ),
    )
    op.create_index(
        "ix_edu_definition_map_concept",
        "edu_definition_map",
        ["scope_key", "subject_name", "concept_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_definition_map_concept_id", "edu_definition_map", ["concept_id"], unique=False
    )
    op.create_table(
        "edu_operations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("actor_id", sa.String(length=36), nullable=False),
        sa.Column(
            "operation_id",
            sa.String(100).with_variant(
                mysql.VARCHAR(100, charset="ascii", collation="ascii_bin"), "mysql"
            ),
            nullable=False,
        ),
        sa.Column("command", sa.String(length=48), nullable=False),
        sa.Column("resource_id", sa.String(length=36), nullable=False),
        sa.Column("digest", sa.CHAR(length=64), nullable=False),
        sa.Column("state", sa.String(length=16), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("next_chunk", sa.Integer(), nullable=False),
        sa.Column("request_digest", sa.CHAR(length=64), nullable=False),
        sa.Column("response_status", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.UniqueConstraint("family_id", "operation_id", name="uq_edu_operation_key"),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_operations_scope"),
    )
    op.create_index(
        "ix_edu_operations_actor",
        "edu_operations",
        ["family_id", "child_id", "actor_id", "created_at", "id"],
        unique=False,
    )
    op.create_index("ix_edu_operations_child", "edu_operations", ["child_id"], unique=False)
    op.create_table(
        "edu_content_parts",
        sa.Column("content_id", sa.String(length=36), nullable=False),
        sa.Column("part", sa.Integer(), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "content_id"],
            ["edu_contents.family_id", "edu_contents.child_id", "edu_contents.id"],
            ondelete="CASCADE",
            name=None,
        ),
        sa.UniqueConstraint(
            "family_id", "child_id", "content_id", "part", name="uq_edu_content_parts_number"
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_content_parts_scope"),
    )
    op.create_index(
        "ix_edu_content_parts_child_id", "edu_content_parts", ["child_id"], unique=False
    )
    op.create_table(
        "edu_coverage_clock",
        sa.Column("subject_id", sa.String(length=36), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("reconciled", sa.Boolean(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT", name=None),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_coverage_clock_scope"),
        sa.UniqueConstraint(
            "family_id", "child_id", "subject_id", name="uq_edu_coverage_clock_subject"
        ),
    )
    op.create_index(
        "ix_edu_coverage_clock_child_id", "edu_coverage_clock", ["child_id"], unique=False
    )
    op.create_index(
        "ix_edu_coverage_clock_subject_id", "edu_coverage_clock", ["subject_id"], unique=False
    )
    op.create_table(
        "edu_directories",
        sa.Column("subject_id", sa.String(length=36), nullable=False),
        sa.Column("book", sa.Text(), nullable=False),
        sa.Column("directory_revision", sa.CHAR(length=64), nullable=False),
        sa.Column("proof", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT", name=None),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_directories_scope_id"),
        sa.UniqueConstraint(
            "family_id", "child_id", "subject_id", "directory_revision", name="uq_edu_directory"
        ),
    )
    op.create_index("ix_edu_directories_child_id", "edu_directories", ["child_id"], unique=False)
    op.create_index(
        "ix_edu_directories_subject_id", "edu_directories", ["subject_id"], unique=False
    )
    op.create_index(
        "ix_edu_directory_status",
        "edu_directories",
        ["family_id", "child_id", "subject_id", "status", "id"],
        unique=False,
    )
    op.create_table(
        "edu_inputs",
        sa.Column("submission_id", sa.String(length=36), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("proposal_revision", sa.Integer(), nullable=False),
        sa.Column("decision_revision", sa.Integer(), nullable=False),
        sa.Column("actor_id", sa.String(length=36), nullable=False),
        sa.Column("authorization", sa.String(length=24), nullable=False),
        sa.Column("digest", sa.CHAR(length=64), nullable=False),
        sa.Column("phase", sa.String(length=24), nullable=False),
        sa.Column("text_snapshot", sa.String(length=4000), nullable=True),
        sa.Column("issue", sa.String(length=40), nullable=True),
        sa.Column("continuation", sa.Text(), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["submission_id"], ["learning_submissions.id"], ondelete="RESTRICT", name=None
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_inputs_scope"),
        sa.UniqueConstraint(
            "family_id", "child_id", "submission_id", "revision", name="uq_edu_inputs_version"
        ),
    )
    op.create_index(
        "ix_edu_inputs_active",
        "edu_inputs",
        ["family_id", "child_id", "submission_id", "active", "revision"],
        unique=False,
    )
    op.create_index("ix_edu_inputs_child_id", "edu_inputs", ["child_id"], unique=False)
    op.create_index("ix_edu_inputs_submission_id", "edu_inputs", ["submission_id"], unique=False)
    op.create_table(
        "edu_lists",
        sa.Column("subject_id", sa.String(length=36), nullable=False),
        sa.Column("group_digest", sa.CHAR(length=64), nullable=False),
        sa.Column("book", sa.Text(), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("unit", sa.String(length=80), nullable=True),
        sa.Column("theme", sa.String(length=80), nullable=True),
        sa.Column("next_order", sa.Integer(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT", name=None),
        sa.UniqueConstraint(
            "family_id", "child_id", "subject_id", "group_digest", name="uq_edu_lists_group"
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_lists_scope"),
    )
    op.create_index("ix_edu_lists_child_id", "edu_lists", ["child_id"], unique=False)
    op.create_index(
        "ix_edu_lists_subject",
        "edu_lists",
        ["family_id", "child_id", "subject_id", "id"],
        unique=False,
    )
    op.create_index("ix_edu_lists_subject_id", "edu_lists", ["subject_id"], unique=False)
    op.create_table(
        "edu_operation_parts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("operation_row_id", sa.String(length=36), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("part", sa.Integer(), nullable=False),
        sa.Column("fragment", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "operation_row_id"],
            ["edu_operations.family_id", "edu_operations.child_id", "edu_operations.id"],
            ondelete="CASCADE",
            name="fk_edu_operation_parts_parent",
        ),
        sa.UniqueConstraint(
            "family_id",
            "child_id",
            "operation_row_id",
            "role",
            "part",
            name="uq_edu_operation_part",
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_operation_parts_scope"),
    )
    op.create_index(
        "ix_edu_operation_parts_child", "edu_operation_parts", ["child_id"], unique=False
    )
    op.create_table(
        "edu_aggregates",
        sa.Column("input_id", sa.String(length=36), nullable=False),
        sa.Column("proposal_revision", sa.Integer(), nullable=False),
        sa.Column("first_order", sa.Integer(), nullable=False),
        sa.Column("subject_id", sa.String(length=36), nullable=False),
        sa.Column("semantic_key", sa.CHAR(length=64), nullable=True),
        sa.Column("concept_id", sa.String(length=36), nullable=True),
        sa.Column("state", sa.String(length=24), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["concept_id"], ["knowledge_concept_definitions.id"], ondelete="RESTRICT", name=None
        ),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "input_id"],
            ["edu_inputs.family_id", "edu_inputs.child_id", "edu_inputs.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT", name=None),
        sa.UniqueConstraint(
            "family_id",
            "child_id",
            "input_id",
            "proposal_revision",
            "first_order",
            name="uq_edu_aggregates_order",
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_aggregates_scope"),
    )
    op.create_index("ix_edu_aggregates_child_id", "edu_aggregates", ["child_id"], unique=False)
    op.create_index(
        "ix_edu_aggregates_concept",
        "edu_aggregates",
        ["family_id", "child_id", "concept_id"],
        unique=False,
    )
    op.create_index("ix_edu_aggregates_concept_id", "edu_aggregates", ["concept_id"], unique=False)
    op.create_index(
        "ix_edu_aggregates_order",
        "edu_aggregates",
        ["family_id", "child_id", "input_id", "proposal_revision", "first_order", "id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_aggregates_subject",
        "edu_aggregates",
        ["family_id", "child_id", "subject_id"],
        unique=False,
    )
    op.create_index("ix_edu_aggregates_subject_id", "edu_aggregates", ["subject_id"], unique=False)
    op.create_index(
        "ix_edu_aggregates_subject_order",
        "edu_aggregates",
        [
            "family_id",
            "child_id",
            "input_id",
            "proposal_revision",
            "subject_id",
            "first_order",
            "id",
        ],
        unique=False,
    )
    op.create_table(
        "edu_books",
        sa.Column("input_id", sa.String(length=36), nullable=False),
        sa.Column("subject_id", sa.String(length=36), nullable=False),
        sa.Column("snapshot", sa.Text(), nullable=True),
        sa.Column("binding_digest", sa.CHAR(length=64), nullable=False),
        sa.Column("issue", sa.String(length=40), nullable=True),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "input_id"],
            ["edu_inputs.family_id", "edu_inputs.child_id", "edu_inputs.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT", name=None),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_books_scope"),
        sa.UniqueConstraint(
            "family_id", "child_id", "input_id", "subject_id", name="uq_edu_books_subject"
        ),
    )
    op.create_index("ix_edu_books_child_id", "edu_books", ["child_id"], unique=False)
    op.create_index(
        "ix_edu_books_subject", "edu_books", ["family_id", "child_id", "subject_id"], unique=False
    )
    op.create_index("ix_edu_books_subject_id", "edu_books", ["subject_id"], unique=False)
    op.create_table(
        "edu_entries",
        sa.Column("directory_id", sa.String(length=36), nullable=False),
        sa.Column("entry_digest", sa.CHAR(length=64), nullable=False),
        sa.Column("chapter_order", sa.Integer(), nullable=False),
        sa.Column("entry_order", sa.Integer(), nullable=False),
        sa.Column("semantic_key", sa.CHAR(length=64), nullable=True),
        sa.Column("concept_id", sa.String(length=36), nullable=True),
        sa.Column("detail", sa.Text(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["concept_id"], ["knowledge_concept_definitions.id"], ondelete="RESTRICT", name=None
        ),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "directory_id"],
            ["edu_directories.family_id", "edu_directories.child_id", "edu_directories.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_entries_scope_id"),
        sa.UniqueConstraint(
            "family_id", "child_id", "directory_id", "entry_digest", name="uq_edu_entry_digest"
        ),
        sa.UniqueConstraint(
            "family_id",
            "child_id",
            "directory_id",
            "chapter_order",
            "entry_order",
            name="uq_edu_entry_order",
        ),
    )
    op.create_index("ix_edu_entries_child_id", "edu_entries", ["child_id"], unique=False)
    op.create_index("ix_edu_entries_concept_id", "edu_entries", ["concept_id"], unique=False)
    op.create_index(
        "ix_edu_entry_identity",
        "edu_entries",
        [
            "family_id",
            "child_id",
            "directory_id",
            "semantic_key",
            "chapter_order",
            "entry_order",
            "id",
        ],
        unique=False,
    )
    op.create_index(
        "ix_edu_entry_scoped_concept",
        "edu_entries",
        ["family_id", "child_id", "concept_id"],
        unique=False,
    )
    op.create_table(
        "edu_list_members",
        sa.Column("list_id", sa.String(length=36), nullable=False),
        sa.Column("knowledge_id", sa.String(length=36), nullable=False),
        sa.Column("first_order", sa.Integer(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "list_id"],
            ["edu_lists.family_id", "edu_lists.child_id", "edu_lists.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["knowledge_id"], ["knowledge_items.id"], ondelete="RESTRICT", name=None
        ),
        sa.UniqueConstraint(
            "family_id", "child_id", "list_id", "knowledge_id", name="uq_edu_list_members_item"
        ),
        sa.UniqueConstraint(
            "family_id", "child_id", "list_id", "first_order", name="uq_edu_list_members_order"
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_list_members_scope"),
    )
    op.create_index("ix_edu_list_members_child_id", "edu_list_members", ["child_id"], unique=False)
    op.create_index(
        "ix_edu_list_members_knowledge",
        "edu_list_members",
        ["family_id", "child_id", "knowledge_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_list_members_knowledge_id", "edu_list_members", ["knowledge_id"], unique=False
    )
    op.create_index(
        "ix_edu_list_members_page",
        "edu_list_members",
        ["family_id", "child_id", "list_id", "active", "first_order", "id"],
        unique=False,
    )
    op.create_table(
        "edu_questions",
        sa.Column("input_id", sa.String(length=36), nullable=False),
        sa.Column("question_id", sa.String(length=36), nullable=False),
        sa.Column("parent_id", sa.String(length=36), nullable=True),
        sa.Column("reading_order", sa.Integer(), nullable=False),
        sa.Column("locator", sa.String(length=80), nullable=True),
        sa.Column("subject_id", sa.String(length=36), nullable=True),
        sa.Column("subject_resolution", sa.String(length=24), nullable=False),
        sa.Column("transcription_status", sa.String(length=32), nullable=False),
        sa.Column("statement", sa.String(length=8000), nullable=True),
        sa.Column("issue", sa.String(length=40), nullable=True),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "input_id"],
            ["edu_inputs.family_id", "edu_inputs.child_id", "edu_inputs.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "parent_id"],
            ["edu_questions.family_id", "edu_questions.child_id", "edu_questions.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT", name=None),
        sa.UniqueConstraint(
            "family_id", "child_id", "input_id", "question_id", name="uq_edu_questions_identity"
        ),
        sa.UniqueConstraint(
            "family_id", "child_id", "input_id", "reading_order", name="uq_edu_questions_order"
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_questions_scope"),
    )
    op.create_index("ix_edu_questions_child_id", "edu_questions", ["child_id"], unique=False)
    op.create_index(
        "ix_edu_questions_filtered",
        "edu_questions",
        ["family_id", "child_id", "input_id", "subject_id", "reading_order", "id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_questions_parent",
        "edu_questions",
        ["family_id", "child_id", "parent_id", "reading_order", "id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_questions_subject",
        "edu_questions",
        ["family_id", "child_id", "subject_id"],
        unique=False,
    )
    op.create_index("ix_edu_questions_subject_id", "edu_questions", ["subject_id"], unique=False)
    op.create_table(
        "edu_runs",
        sa.Column("input_id", sa.String(length=36), nullable=False),
        sa.Column("job_id", sa.String(length=36), nullable=False),
        sa.Column("stage", sa.String(length=40), nullable=False),
        sa.Column("shard", sa.Integer(), nullable=False),
        sa.Column("fingerprint", sa.CHAR(length=64), nullable=False),
        sa.Column("state", sa.String(length=16), nullable=False),
        sa.Column("generation", sa.Integer(), nullable=False),
        sa.Column("lease_until", sa.DateTime(), nullable=True),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("issue", sa.String(length=40), nullable=True),
        sa.Column("input_tokens", sa.Integer(), nullable=False),
        sa.Column("output_tokens", sa.Integer(), nullable=False),
        sa.Column("cost_fen", sa.Integer(), nullable=False),
        sa.Column("elapsed_ms", sa.Integer(), nullable=False),
        sa.Column("model_calls", sa.Integer(), nullable=False),
        sa.Column("lookup_calls", sa.Integer(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "input_id"],
            ["edu_inputs.family_id", "edu_inputs.child_id", "edu_inputs.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(["job_id"], ["agent_jobs.id"], ondelete="RESTRICT", name=None),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_runs_scope"),
        sa.UniqueConstraint(
            "family_id",
            "child_id",
            "input_id",
            "stage",
            "shard",
            "fingerprint",
            name="uq_edu_runs_shard",
        ),
    )
    op.create_index("ix_edu_runs_child_id", "edu_runs", ["child_id"], unique=False)
    op.create_index(
        "ix_edu_runs_job",
        "edu_runs",
        ["family_id", "child_id", "job_id", "state", "shard", "id"],
        unique=False,
    )
    op.create_index("ix_edu_runs_job_id", "edu_runs", ["job_id"], unique=False)
    op.create_table(
        "edu_targets",
        sa.Column("input_id", sa.String(length=36), nullable=False),
        sa.Column("proposal_revision", sa.Integer(), nullable=False),
        sa.Column("subject_id", sa.String(length=36), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("semantic_key", sa.CHAR(length=64), nullable=True),
        sa.Column("content_id", sa.String(length=36), nullable=False),
        sa.Column("proposal", sa.Text(), nullable=False),
        sa.Column("resolution", sa.Text(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "content_id"],
            ["edu_contents.family_id", "edu_contents.child_id", "edu_contents.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "input_id"],
            ["edu_inputs.family_id", "edu_inputs.child_id", "edu_inputs.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT", name=None),
        sa.UniqueConstraint(
            "family_id",
            "child_id",
            "input_id",
            "proposal_revision",
            "ordinal",
            name="uq_edu_targets_order",
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_targets_scope"),
    )
    op.create_index("ix_edu_targets_child_id", "edu_targets", ["child_id"], unique=False)
    op.create_index(
        "ix_edu_targets_content",
        "edu_targets",
        ["family_id", "child_id", "content_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_targets_semantic",
        "edu_targets",
        [
            "family_id",
            "child_id",
            "input_id",
            "proposal_revision",
            "subject_id",
            "semantic_key",
            "id",
        ],
        unique=False,
    )
    op.create_index(
        "ix_edu_targets_subject",
        "edu_targets",
        ["family_id", "child_id", "subject_id"],
        unique=False,
    )
    op.create_index("ix_edu_targets_subject_id", "edu_targets", ["subject_id"], unique=False)
    op.create_table(
        "edu_edits",
        sa.Column("aggregate_id", sa.String(length=36), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("actor_id", sa.String(length=36), nullable=False),
        sa.Column("expected_input", sa.Integer(), nullable=False),
        sa.Column("expected_proposal", sa.Integer(), nullable=False),
        sa.Column("patch", sa.Text(), nullable=True),
        sa.Column("state", sa.String(length=16), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "aggregate_id"],
            ["edu_aggregates.family_id", "edu_aggregates.child_id", "edu_aggregates.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.UniqueConstraint("family_id", "child_id", "aggregate_id", name="uq_edu_edits_aggregate"),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_edits_scope"),
    )
    op.create_index("ix_edu_edits_child_id", "edu_edits", ["child_id"], unique=False)
    op.create_table(
        "edu_events",
        sa.Column("submission_id", sa.String(length=36), nullable=False),
        sa.Column("subject_id", sa.String(length=36), nullable=False),
        sa.Column("event_digest", sa.CHAR(length=64), nullable=False),
        sa.Column("identity_key", sa.String(length=120), nullable=False),
        sa.Column("occurrence_id", sa.String(length=36), nullable=False),
        sa.Column("commit_id", sa.String(length=36), nullable=False),
        sa.Column("origin", sa.String(length=32), nullable=False),
        sa.Column("covered", sa.Boolean(), nullable=False),
        sa.Column("semantic_key", sa.CHAR(length=64), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["commit_id"], ["learning_commit_receipts.id"], ondelete="RESTRICT", name=None
        ),
        sa.ForeignKeyConstraint(
            ["occurrence_id"], ["knowledge_occurrences.id"], ondelete="RESTRICT", name=None
        ),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["submission_id"], ["learning_submissions.id"], ondelete="RESTRICT", name=None
        ),
        sa.UniqueConstraint(
            "family_id",
            "child_id",
            "subject_id",
            "event_digest",
            "identity_key",
            name="uq_edu_events_identity",
        ),
        sa.UniqueConstraint(
            "family_id", "child_id", "occurrence_id", name="uq_edu_events_occurrence"
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_events_scope"),
    )
    op.create_index("ix_edu_events_child_id", "edu_events", ["child_id"], unique=False)
    op.create_index(
        "ix_edu_events_commit", "edu_events", ["family_id", "child_id", "commit_id"], unique=False
    )
    op.create_index("ix_edu_events_commit_id", "edu_events", ["commit_id"], unique=False)
    op.create_index(
        "ix_edu_events_coverage",
        "edu_events",
        ["family_id", "child_id", "subject_id", "semantic_key", "active", "covered", "id"],
        unique=False,
    )
    op.create_index("ix_edu_events_occurrence_id", "edu_events", ["occurrence_id"], unique=False)
    op.create_index("ix_edu_events_subject_id", "edu_events", ["subject_id"], unique=False)
    op.create_index(
        "ix_edu_events_submission",
        "edu_events",
        ["family_id", "child_id", "submission_id"],
        unique=False,
    )
    op.create_index("ix_edu_events_submission_id", "edu_events", ["submission_id"], unique=False)
    op.create_table(
        "edu_fields",
        sa.Column("question_row_id", sa.String(length=36), nullable=False),
        sa.Column("role", sa.String(length=24), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "question_row_id"],
            ["edu_questions.family_id", "edu_questions.child_id", "edu_questions.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.UniqueConstraint(
            "family_id", "child_id", "question_row_id", "role", name="uq_edu_fields_role"
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_fields_scope"),
    )
    op.create_index("ix_edu_fields_child_id", "edu_fields", ["child_id"], unique=False)
    op.create_table(
        "edu_list_occurrences",
        sa.Column("member_id", sa.String(length=36), nullable=False),
        sa.Column("occurrence_id", sa.String(length=36), nullable=False),
        sa.Column("content_id", sa.String(length=36), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "content_id"],
            ["edu_contents.family_id", "edu_contents.child_id", "edu_contents.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "member_id"],
            ["edu_list_members.family_id", "edu_list_members.child_id", "edu_list_members.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["occurrence_id"], ["knowledge_occurrences.id"], ondelete="RESTRICT", name=None
        ),
        sa.UniqueConstraint(
            "family_id",
            "child_id",
            "member_id",
            "occurrence_id",
            name="uq_edu_list_occurrences_event",
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_list_occurrences_scope"),
    )
    op.create_index(
        "ix_edu_list_occurrences_child_id", "edu_list_occurrences", ["child_id"], unique=False
    )
    op.create_index(
        "ix_edu_list_occurrences_content",
        "edu_list_occurrences",
        ["family_id", "child_id", "content_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_list_occurrences_member",
        "edu_list_occurrences",
        ["family_id", "child_id", "occurrence_id", "member_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_list_occurrences_occurrence_id",
        "edu_list_occurrences",
        ["occurrence_id"],
        unique=False,
    )
    op.create_table(
        "edu_members",
        sa.Column("aggregate_id", sa.String(length=36), nullable=False),
        sa.Column("target_id", sa.String(length=36), nullable=False),
        sa.Column("proposal_revision", sa.Integer(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "aggregate_id"],
            ["edu_aggregates.family_id", "edu_aggregates.child_id", "edu_aggregates.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "target_id"],
            ["edu_targets.family_id", "edu_targets.child_id", "edu_targets.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_members_scope"),
        sa.UniqueConstraint(
            "family_id", "child_id", "target_id", "proposal_revision", name="uq_edu_members_version"
        ),
    )
    op.create_index("ix_edu_members_child_id", "edu_members", ["child_id"], unique=False)
    op.create_index(
        "ix_edu_members_target",
        "edu_members",
        ["family_id", "child_id", "aggregate_id", "target_id", "id"],
        unique=False,
    )
    op.create_table(
        "edu_mistake_entries",
        sa.Column("input_id", sa.String(length=36), nullable=False),
        sa.Column("question_row_id", sa.String(length=36), nullable=False),
        sa.Column("reading_order", sa.Integer(), nullable=False),
        sa.Column("subject_id", sa.String(length=36), nullable=True),
        sa.Column("outcome", sa.String(length=24), nullable=False),
        sa.Column("decision_revision", sa.Integer(), nullable=False),
        sa.Column("attempt_id", sa.String(length=36), nullable=True),
        sa.Column("observation", sa.Text(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["attempt_id"], ["mistake_attempts.id"], ondelete="RESTRICT", name=None
        ),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "input_id"],
            ["edu_inputs.family_id", "edu_inputs.child_id", "edu_inputs.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "question_row_id"],
            ["edu_questions.family_id", "edu_questions.child_id", "edu_questions.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT", name=None),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_mistake_entries_scope"),
        sa.UniqueConstraint(
            "family_id", "child_id", "input_id", "question_row_id", name="uq_edu_mistake_entry"
        ),
    )
    op.create_index(
        "ix_edu_me_attempt",
        "edu_mistake_entries",
        ["family_id", "child_id", "attempt_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_me_filtered",
        "edu_mistake_entries",
        ["family_id", "child_id", "input_id", "subject_id", "reading_order", "id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_me_order",
        "edu_mistake_entries",
        ["family_id", "child_id", "input_id", "reading_order", "id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_me_outcome",
        "edu_mistake_entries",
        ["family_id", "child_id", "input_id", "outcome", "reading_order", "id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_me_question",
        "edu_mistake_entries",
        ["family_id", "child_id", "question_row_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_me_subject",
        "edu_mistake_entries",
        ["family_id", "child_id", "subject_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_mistake_entries_attempt_id", "edu_mistake_entries", ["attempt_id"], unique=False
    )
    op.create_index(
        "ix_edu_mistake_entries_child_id", "edu_mistake_entries", ["child_id"], unique=False
    )
    op.create_index(
        "ix_edu_mistake_entries_subject_id", "edu_mistake_entries", ["subject_id"], unique=False
    )
    op.create_table(
        "edu_pages",
        sa.Column("input_id", sa.String(length=36), nullable=False),
        sa.Column("media_id", sa.String(length=36), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("snapshot", sa.Text(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "input_id"],
            ["edu_inputs.family_id", "edu_inputs.child_id", "edu_inputs.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["media_id"], ["submission_media.id"], ondelete="RESTRICT", name=None
        ),
        sa.UniqueConstraint(
            "family_id", "child_id", "input_id", "media_id", name="uq_edu_pages_media"
        ),
        sa.UniqueConstraint(
            "family_id", "child_id", "input_id", "ordinal", name="uq_edu_pages_order"
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_pages_scope"),
    )
    op.create_index("ix_edu_pages_child_id", "edu_pages", ["child_id"], unique=False)
    op.create_index(
        "ix_edu_pages_media",
        "edu_pages",
        ["family_id", "child_id", "media_id", "input_id"],
        unique=False,
    )
    op.create_index("ix_edu_pages_media_id", "edu_pages", ["media_id"], unique=False)
    op.create_table(
        "edu_progress",
        sa.Column("subject_id", sa.String(length=36), nullable=False),
        sa.Column("book_digest", sa.CHAR(length=64), nullable=False),
        sa.Column("directory_id", sa.String(length=36), nullable=True),
        sa.Column("source_target_id", sa.String(length=36), nullable=True),
        sa.Column("proposed_order", sa.Integer(), nullable=True),
        sa.Column("confirmed_order", sa.Integer(), nullable=True),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "directory_id"],
            ["edu_directories.family_id", "edu_directories.child_id", "edu_directories.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "source_target_id"],
            ["edu_targets.family_id", "edu_targets.child_id", "edu_targets.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT", name=None),
        sa.UniqueConstraint(
            "family_id", "child_id", "subject_id", "book_digest", name="uq_edu_progress_book"
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_progress_scope_id"),
    )
    op.create_index("ix_edu_progress_child_id", "edu_progress", ["child_id"], unique=False)
    op.create_index(
        "ix_edu_progress_directory",
        "edu_progress",
        ["family_id", "child_id", "directory_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_progress_subject",
        "edu_progress",
        ["family_id", "child_id", "subject_id", "id"],
        unique=False,
    )
    op.create_index("ix_edu_progress_subject_id", "edu_progress", ["subject_id"], unique=False)
    op.create_index(
        "ix_edu_progress_target",
        "edu_progress",
        ["family_id", "child_id", "source_target_id"],
        unique=False,
    )
    op.create_table(
        "edu_attempt_details",
        sa.Column("attempt_id", sa.String(length=36), nullable=False),
        sa.Column("entry_id", sa.String(length=36), nullable=False),
        sa.Column("event_id", sa.String(length=36), nullable=False),
        sa.Column("evidence_digest", sa.CHAR(length=64), nullable=False),
        sa.Column("subject_id", sa.String(length=36), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("corrected_at", sa.DateTime(), nullable=True),
        sa.Column("snapshot", sa.Text(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["attempt_id"], ["mistake_attempts.id"], ondelete="CASCADE", name=None
        ),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "entry_id"],
            [
                "edu_mistake_entries.family_id",
                "edu_mistake_entries.child_id",
                "edu_mistake_entries.id",
            ],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT", name=None),
        sa.UniqueConstraint("family_id", "child_id", "attempt_id", name="uq_edu_attempt_detail"),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_attempt_details_scope"),
        sa.UniqueConstraint(
            "family_id", "child_id", "event_id", "entry_id", name="uq_edu_attempt_event"
        ),
    )
    op.create_index(
        "ix_edu_ad_entry",
        "edu_attempt_details",
        ["family_id", "child_id", "entry_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_ad_evidence",
        "edu_attempt_details",
        ["family_id", "child_id", "subject_id", "evidence_digest", "id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_attempt_details_attempt_id", "edu_attempt_details", ["attempt_id"], unique=False
    )
    op.create_index(
        "ix_edu_attempt_details_child_id", "edu_attempt_details", ["child_id"], unique=False
    )
    op.create_index(
        "ix_edu_attempt_details_subject_id", "edu_attempt_details", ["subject_id"], unique=False
    )
    op.create_table(
        "edu_candidates",
        sa.Column("progress_id", sa.String(length=36), nullable=False),
        sa.Column("progress_revision", sa.Integer(), nullable=False),
        sa.Column("coverage_revision", sa.Integer(), nullable=False),
        sa.Column("snapshot", sa.CHAR(length=64), nullable=False),
        sa.Column("entry_id", sa.String(length=36), nullable=False),
        sa.Column("semantic_key", sa.CHAR(length=64), nullable=False),
        sa.Column("chapter_order", sa.Integer(), nullable=False),
        sa.Column("entry_order", sa.Integer(), nullable=False),
        sa.Column("coverage", sa.String(length=16), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "entry_id"],
            ["edu_entries.family_id", "edu_entries.child_id", "edu_entries.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "progress_id"],
            ["edu_progress.family_id", "edu_progress.child_id", "edu_progress.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.UniqueConstraint(
            "family_id", "child_id", "progress_id", "snapshot", "entry_id", name="uq_edu_candidate"
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_candidates_scope_id"),
    )
    op.create_index(
        "ix_edu_candidate_entry",
        "edu_candidates",
        ["family_id", "child_id", "entry_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_candidate_identity",
        "edu_candidates",
        ["family_id", "child_id", "progress_id", "snapshot", "semantic_key", "id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_candidate_page",
        "edu_candidates",
        ["family_id", "child_id", "progress_id", "snapshot", "chapter_order", "entry_order", "id"],
        unique=False,
    )
    op.create_index("ix_edu_candidates_child_id", "edu_candidates", ["child_id"], unique=False)
    op.create_table(
        "edu_selections",
        sa.Column("progress_id", sa.String(length=36), nullable=False),
        sa.Column("actor_id", sa.String(length=36), nullable=False),
        sa.Column("progress_revision", sa.Integer(), nullable=False),
        sa.Column("coverage_revision", sa.Integer(), nullable=False),
        sa.Column("snapshot", sa.CHAR(length=64), nullable=False),
        sa.Column("range_digest", sa.CHAR(length=64), nullable=False),
        sa.Column("key_version", sa.String(length=36), nullable=False),
        sa.Column("token_digest", sa.CHAR(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("state", sa.String(length=16), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("next_ordinal", sa.Integer(), nullable=False),
        sa.Column("operation_row_id", sa.String(length=36), nullable=True),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "operation_row_id"],
            ["edu_operations.family_id", "edu_operations.child_id", "edu_operations.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "progress_id"],
            ["edu_progress.family_id", "edu_progress.child_id", "edu_progress.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.UniqueConstraint("family_id", "child_id", "token_digest", name="uq_edu_selection_token"),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_selections_scope_id"),
    )
    op.create_index(
        "ix_edu_selection_operation",
        "edu_selections",
        ["family_id", "child_id", "operation_row_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_selection_state",
        "edu_selections",
        ["family_id", "child_id", "progress_id", "state", "expires_at", "id"],
        unique=False,
    )
    op.create_index("ix_edu_selections_child_id", "edu_selections", ["child_id"], unique=False)
    op.create_table(
        "edu_sources",
        sa.Column("question_row_id", sa.String(length=36), nullable=False),
        sa.Column("page_id", sa.String(length=36), nullable=True),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("source_ref", sa.Text(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "page_id"],
            ["edu_pages.family_id", "edu_pages.child_id", "edu_pages.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "question_row_id"],
            ["edu_questions.family_id", "edu_questions.child_id", "edu_questions.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.UniqueConstraint(
            "family_id", "child_id", "question_row_id", "ordinal", name="uq_edu_sources_order"
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_sources_scope"),
    )
    op.create_index("ix_edu_sources_child_id", "edu_sources", ["child_id"], unique=False)
    op.create_index(
        "ix_edu_sources_page", "edu_sources", ["family_id", "child_id", "page_id"], unique=False
    )
    op.create_index(
        "ix_edu_sources_read",
        "edu_sources",
        ["family_id", "child_id", "question_row_id", "ordinal", "id"],
        unique=False,
    )
    op.create_table(
        "edu_attempt_sources",
        sa.Column("attempt_id", sa.String(length=36), nullable=False),
        sa.Column("source_id", sa.String(length=36), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["attempt_id"], ["mistake_attempts.id"], ondelete="CASCADE", name=None
        ),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "source_id"],
            ["edu_sources.family_id", "edu_sources.child_id", "edu_sources.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.UniqueConstraint(
            "family_id", "child_id", "attempt_id", "source_id", name="uq_edu_attempt_source"
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_attempt_sources_scope"),
    )
    op.create_index(
        "ix_edu_as_read",
        "edu_attempt_sources",
        ["family_id", "child_id", "attempt_id", "ordinal", "id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_as_source",
        "edu_attempt_sources",
        ["family_id", "child_id", "source_id", "attempt_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_attempt_sources_attempt_id", "edu_attempt_sources", ["attempt_id"], unique=False
    )
    op.create_index(
        "ix_edu_attempt_sources_child_id", "edu_attempt_sources", ["child_id"], unique=False
    )
    op.create_table(
        "edu_save_lines",
        sa.Column("operation_row_id", sa.String(length=36), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("chunk", sa.Integer(), nullable=False),
        sa.Column("aggregate_id", sa.String(length=36), nullable=True),
        sa.Column("candidate_id", sa.String(length=36), nullable=True),
        sa.Column("state", sa.String(length=24), nullable=False),
        sa.Column("issue", sa.String(length=40), nullable=True),
        sa.Column("commit_id", sa.String(length=36), nullable=True),
        sa.Column("record_id", sa.String(length=36), nullable=True),
        sa.Column("knowledge_id", sa.String(length=36), nullable=True),
        sa.Column("occurrence_id", sa.String(length=36), nullable=True),
        sa.Column("review_id", sa.String(length=36), nullable=True),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["commit_id"], ["learning_commit_receipts.id"], ondelete="RESTRICT", name=None
        ),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "aggregate_id"],
            ["edu_aggregates.family_id", "edu_aggregates.child_id", "edu_aggregates.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "candidate_id"],
            ["edu_candidates.family_id", "edu_candidates.child_id", "edu_candidates.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "operation_row_id"],
            ["edu_operations.family_id", "edu_operations.child_id", "edu_operations.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["knowledge_id"], ["knowledge_items.id"], ondelete="RESTRICT", name=None
        ),
        sa.ForeignKeyConstraint(
            ["occurrence_id"], ["knowledge_occurrences.id"], ondelete="RESTRICT", name=None
        ),
        sa.ForeignKeyConstraint(
            ["record_id"], ["learning_records.id"], ondelete="RESTRICT", name=None
        ),
        sa.ForeignKeyConstraint(["review_id"], ["review_items.id"], ondelete="RESTRICT", name=None),
        sa.UniqueConstraint(
            "family_id", "child_id", "operation_row_id", "ordinal", name="uq_edu_save_lines_order"
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_save_lines_scope"),
    )
    op.create_index("ix_edu_save_lines_child_id", "edu_save_lines", ["child_id"], unique=False)
    op.create_index(
        "ix_edu_save_lines_chunk",
        "edu_save_lines",
        ["family_id", "child_id", "operation_row_id", "chunk", "ordinal", "id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_save_lines_commit",
        "edu_save_lines",
        ["family_id", "child_id", "commit_id", "id"],
        unique=False,
    )
    op.create_index("ix_edu_save_lines_commit_id", "edu_save_lines", ["commit_id"], unique=False)
    op.create_index(
        "ix_edu_save_lines_knowledge_id", "edu_save_lines", ["knowledge_id"], unique=False
    )
    op.create_index(
        "ix_edu_save_lines_occurrence_id", "edu_save_lines", ["occurrence_id"], unique=False
    )
    op.create_index("ix_edu_save_lines_record_id", "edu_save_lines", ["record_id"], unique=False)
    op.create_index("ix_edu_save_lines_review_id", "edu_save_lines", ["review_id"], unique=False)
    op.create_index(
        "ix_edu_save_lines_scope_aggregate_id",
        "edu_save_lines",
        ["family_id", "child_id", "aggregate_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_save_lines_scope_candidate_id",
        "edu_save_lines",
        ["family_id", "child_id", "candidate_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_save_lines_scope_knowledge_id",
        "edu_save_lines",
        ["family_id", "child_id", "knowledge_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_save_lines_scope_occurrence_id",
        "edu_save_lines",
        ["family_id", "child_id", "occurrence_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_save_lines_scope_record_id",
        "edu_save_lines",
        ["family_id", "child_id", "record_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_save_lines_scope_review_id",
        "edu_save_lines",
        ["family_id", "child_id", "review_id"],
        unique=False,
    )
    op.create_table(
        "edu_selection_items",
        sa.Column("selection_id", sa.String(length=36), nullable=False),
        sa.Column("candidate_id", sa.String(length=36), nullable=False),
        sa.Column("semantic_key", sa.CHAR(length=64), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "candidate_id"],
            ["edu_candidates.family_id", "edu_candidates.child_id", "edu_candidates.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "selection_id"],
            ["edu_selections.family_id", "edu_selections.child_id", "edu_selections.id"],
            ondelete="CASCADE",
            name=None,
        ),
        sa.UniqueConstraint(
            "family_id",
            "child_id",
            "selection_id",
            "semantic_key",
            name="uq_edu_selection_item_identity",
        ),
        sa.UniqueConstraint(
            "family_id", "child_id", "selection_id", "ordinal", name="uq_edu_selection_item_order"
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_selection_items_scope_id"),
    )
    op.create_index(
        "ix_edu_selection_item_candidate",
        "edu_selection_items",
        ["family_id", "child_id", "candidate_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_selection_item_order",
        "edu_selection_items",
        ["family_id", "child_id", "selection_id", "ordinal", "id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_selection_items_child_id", "edu_selection_items", ["child_id"], unique=False
    )
    op.create_table(
        "edu_support",
        sa.Column("target_id", sa.String(length=36), nullable=False),
        sa.Column("question_row_id", sa.String(length=36), nullable=False),
        sa.Column("source_id", sa.String(length=36), nullable=False),
        sa.Column("support_group", sa.String(length=36), nullable=True),
        sa.Column("point_code", sa.String(length=80), nullable=True),
        sa.Column("edge_digest", sa.CHAR(length=64), nullable=False),
        sa.Column("reading_order", sa.Integer(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "question_row_id"],
            ["edu_questions.family_id", "edu_questions.child_id", "edu_questions.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "source_id"],
            ["edu_sources.family_id", "edu_sources.child_id", "edu_sources.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "target_id"],
            ["edu_targets.family_id", "edu_targets.child_id", "edu_targets.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.UniqueConstraint(
            "family_id", "child_id", "target_id", "edge_digest", name="uq_edu_support_edge"
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_support_scope"),
    )
    op.create_index("ix_edu_support_child_id", "edu_support", ["child_id"], unique=False)
    op.create_index(
        "ix_edu_support_order",
        "edu_support",
        ["family_id", "child_id", "target_id", "reading_order", "source_id", "id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_support_question",
        "edu_support",
        ["family_id", "child_id", "question_row_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_support_source",
        "edu_support",
        ["family_id", "child_id", "source_id", "target_id"],
        unique=False,
    )
    op.create_table(
        "edu_occurrence_sources",
        sa.Column("occurrence_id", sa.String(length=36), nullable=False),
        sa.Column("support_id", sa.String(length=36), nullable=False),
        sa.Column("point_id", sa.String(length=36), nullable=True),
        sa.Column("content_id", sa.String(length=36), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("family_id", sa.String(length=80), nullable=False),
        sa.Column("child_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="RESTRICT", name=None),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "content_id"],
            ["edu_contents.family_id", "edu_contents.child_id", "edu_contents.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["family_id", "child_id", "support_id"],
            ["edu_support.family_id", "edu_support.child_id", "edu_support.id"],
            ondelete="RESTRICT",
            name=None,
        ),
        sa.ForeignKeyConstraint(
            ["occurrence_id"], ["knowledge_occurrences.id"], ondelete="RESTRICT", name=None
        ),
        sa.ForeignKeyConstraint(
            ["point_id"], ["knowledge_exam_point_definitions.id"], ondelete="RESTRICT", name=None
        ),
        sa.UniqueConstraint("family_id", "child_id", "id", name="uq_edu_occurrence_sources_scope"),
        sa.UniqueConstraint(
            "family_id", "child_id", "occurrence_id", "support_id", name="uq_edu_occurrence_support"
        ),
    )
    op.create_index(
        "ix_edu_occurrence_sources_child_id", "edu_occurrence_sources", ["child_id"], unique=False
    )
    op.create_index(
        "ix_edu_occurrence_sources_content",
        "edu_occurrence_sources",
        ["family_id", "child_id", "content_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_occurrence_sources_occurrence_id",
        "edu_occurrence_sources",
        ["occurrence_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_occurrence_sources_page",
        "edu_occurrence_sources",
        ["family_id", "child_id", "occurrence_id", "id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_occurrence_sources_point",
        "edu_occurrence_sources",
        ["family_id", "child_id", "point_id"],
        unique=False,
    )
    op.create_index(
        "ix_edu_occurrence_sources_point_id", "edu_occurrence_sources", ["point_id"], unique=False
    )
    op.create_index(
        "ix_edu_occurrence_sources_support",
        "edu_occurrence_sources",
        ["family_id", "child_id", "support_id"],
        unique=False,
    )

    with op.batch_alter_table("mistake_inputs") as change:
        change.add_column(sa.Column("contract_version", sa.String(12), nullable=True))
        change.alter_column("subject_id", existing_type=sa.String(36), nullable=True)


def downgrade() -> None:
    connection = op.get_bind()
    if connection.scalar(
        sa.text(
            "SELECT 1 FROM mistake_inputs WHERE contract_version IS NOT NULL "
            "OR subject_id IS NULL LIMIT 1"
        )
    ):
        raise RuntimeError("Cannot discard versioned or unclassified mistake inputs.")
    for name in TABLES:
        if connection.scalar(sa.select(1).select_from(sa.table(name)).limit(1)):
            raise RuntimeError(f"Cannot discard Education rows in {name}. Keep compatible reads.")
    with op.batch_alter_table("mistake_inputs") as change:
        change.alter_column("subject_id", existing_type=sa.String(36), nullable=False)
        change.drop_column("contract_version")
    for name in reversed(TABLES):
        op.drop_table(name)
