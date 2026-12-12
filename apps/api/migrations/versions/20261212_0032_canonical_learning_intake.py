"""Add canonical identities, explicit learning intents and textbook snapshots."""

import sqlalchemy as sa
from alembic import op

revision = "20261212_0032"
down_revision = "20261206_0031"
branch_labels = None
depends_on = None


def _suspend_sqlite_identity_triggers(bind) -> list[str]:
    if bind.dialect.name != "sqlite":
        return []
    triggers = bind.execute(
        sa.text(
            "SELECT name, sql FROM sqlite_master "
            "WHERE type='trigger' AND LOWER(sql) LIKE '%knowledge_items%'"
        )
    ).all()
    for name, _ in triggers:
        bind.exec_driver_sql('DROP TRIGGER "' + name.replace('"', '""') + '"')
    return [sql for _, sql in triggers]


def upgrade() -> None:
    op.add_column(
        "children",
        sa.Column("curriculum_revision", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column("knowledge_items", sa.Column("identity_key", sa.String(120), nullable=True))
    op.add_column(
        "knowledge_items",
        sa.Column("observed_scope_revision", sa.Integer(), nullable=False, server_default="0"),
    )
    bind = op.get_bind()
    expression = "CONCAT('legacy:', id)" if bind.dialect.name == "mysql" else "'legacy:' || id"
    # Phase 1 runs with all old writers drained. Bound each statement by key,
    # preserving each row's original id, schedule, labels and foreign keys.
    cursor = ""
    while True:
        ids = list(
            bind.scalars(
                sa.text("SELECT id FROM knowledge_items WHERE id > :after ORDER BY id LIMIT 500"),
                {"after": cursor},
            )
        )
        if not ids:
            break
        bind.execute(
            sa.text(
                "UPDATE knowledge_items SET identity_key = "
                + expression
                + " WHERE id > :after AND id <= :until AND identity_key IS NULL"
            ),
            {"after": cursor, "until": ids[-1]},
        )
        cursor = ids[-1]
    if bind.scalar(sa.text("SELECT 1 FROM knowledge_items WHERE identity_key IS NULL LIMIT 1")):
        raise RuntimeError("Missing canonical identity after legacy backfill")
    # Phase 2 replaces the name key. Only compatible binaries can resume writes.
    triggers = _suspend_sqlite_identity_triggers(bind)
    with op.batch_alter_table("knowledge_items") as batch:
        batch.alter_column("identity_key", existing_type=sa.String(120), nullable=False)
        batch.drop_constraint("uq_knowledge_identity", type_="unique")
        batch.create_index(
            "ix_knowledge_legacy_lookup",
            ["family_id", "child_id", "subject_id", "normalized_name", "category"],
        )
        batch.create_unique_constraint(
            "uq_knowledge_canonical_identity",
            ["family_id", "child_id", "subject_id", "identity_key"],
        )
    for statement in triggers:
        bind.exec_driver_sql(statement)
    op.create_table(
        "knowledge_concept_definitions",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("scope_key", sa.String(80), nullable=False),
        sa.Column("family_id", sa.String(80), nullable=True),
        sa.Column("subject_name", sa.String(40), nullable=False),
        sa.Column("target_kind", sa.String(24), nullable=False),
        sa.Column("concept_code", sa.String(80), nullable=False),
        sa.Column("definition_signature", sa.String(64), nullable=False),
        sa.Column("structured_identity_json", sa.Text(), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("source_kind", sa.String(30), nullable=False),
        sa.Column("source_reference", sa.String(300), nullable=False),
        sa.Column("catalog_revision", sa.String(80), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("scope_key", "subject_name", "concept_code", name="uq_kconcept_code"),
        sa.UniqueConstraint(
            "scope_key", "subject_name", "definition_signature", name="uq_kconcept_signature"
        ),
    )
    op.create_index(
        "ix_kconcept_scope_kind",
        "knowledge_concept_definitions",
        ["scope_key", "subject_name", "target_kind", "id"],
        unique=False,
    )
    op.create_index(
        "ix_kconcept_scope_name",
        "knowledge_concept_definitions",
        ["scope_key", "subject_name", "name", "id"],
        unique=False,
    )
    op.create_table(
        "curriculum_preference_requests",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("family_id", sa.String(80), nullable=False),
        sa.Column(
            "child_id",
            sa.String(36),
            sa.ForeignKey("children.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("key_hash", sa.String(64), nullable=False),
        sa.Column("payload_digest", sa.String(64), nullable=False),
        sa.Column("result_revision", sa.Integer(), nullable=False),
        sa.Column("response_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("family_id", "child_id", "key_hash", name="uq_curriculum_request"),
    )
    op.create_index(
        "ix_curriculum_request_scope",
        "curriculum_preference_requests",
        ["family_id", "child_id"],
        unique=False,
    )
    op.create_table(
        "knowledge_concept_aliases",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("scope_key", sa.String(80), nullable=False),
        sa.Column("subject_name", sa.String(40), nullable=False),
        sa.Column(
            "concept_id",
            sa.String(36),
            sa.ForeignKey("knowledge_concept_definitions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("alias", sa.String(140), nullable=False),
        sa.Column("alias_signature", sa.String(64), nullable=False),
        sa.Column("equivalence_kind", sa.String(24), nullable=False),
        sa.Column("reviewed", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("concept_id", "alias_signature", name="uq_kconcept_alias"),
    )
    op.create_index(
        "ix_kalias_scope_subject",
        "knowledge_concept_aliases",
        ["scope_key", "subject_name", "alias_signature", "id"],
        unique=False,
    )
    op.create_table(
        "knowledge_exam_point_definitions",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column(
            "concept_id",
            sa.String(36),
            sa.ForeignKey("knowledge_concept_definitions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("point_code", sa.String(80), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("rule", sa.String(300), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("concept_id", "point_code", name="uq_kpoint_code"),
    )
    op.create_index(
        "ix_kpoint_concept",
        "knowledge_exam_point_definitions",
        ["concept_id", "point_code", "id"],
        unique=False,
    )
    op.create_table(
        "curriculum_preferences",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("family_id", sa.String(80), nullable=False),
        sa.Column(
            "child_id",
            sa.String(36),
            sa.ForeignKey("children.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "subject_id",
            sa.String(36),
            sa.ForeignKey("subjects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("publisher", sa.String(80), nullable=True),
        sa.Column("edition", sa.String(80), nullable=True),
        sa.Column("starting_grade", sa.String(20), nullable=True),
        sa.Column("grade", sa.String(20), nullable=True),
        sa.Column("volume", sa.String(30), nullable=True),
        sa.Column("term", sa.String(50), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint(
            "family_id", "child_id", "subject_id", name="uq_curriculum_scope_subject"
        ),
    )
    op.create_index(
        "ix_curriculum_scope_subject",
        "curriculum_preferences",
        ["family_id", "child_id", "subject_id"],
        unique=False,
    )
    op.create_table(
        "learning_commit_receipts",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("family_id", sa.String(80), nullable=False),
        sa.Column("child_id", sa.String(36), nullable=False),
        sa.Column(
            "submission_id",
            sa.String(36),
            sa.ForeignKey("learning_submissions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("input_revision", sa.Integer(), nullable=False),
        sa.Column("segment_key", sa.String(64), nullable=False),
        sa.Column("payload_digest", sa.String(64), nullable=False),
        sa.Column("actor_id", sa.String(36), nullable=False),
        sa.Column("save_mode", sa.String(20), nullable=False),
        sa.Column("new_count", sa.Integer(), nullable=False),
        sa.Column("reused_count", sa.Integer(), nullable=False),
        sa.Column("result_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint(
            "family_id",
            "child_id",
            "submission_id",
            "input_revision",
            "segment_key",
            name="uq_learning_segment",
        ),
    )
    op.create_index(
        "ix_learning_receipt_page",
        "learning_commit_receipts",
        ["family_id", "submission_id", "created_at", "id"],
        unique=False,
    )
    op.create_table(
        "learning_intake_requests",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("family_id", sa.String(80), nullable=False),
        sa.Column(
            "submission_id",
            sa.String(36),
            sa.ForeignKey("learning_submissions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("command", sa.String(32), nullable=False),
        sa.Column("request_key", sa.String(100), nullable=False),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("family_id", "command", "request_key", name="uq_intake_request"),
    )
    op.create_index(
        "ix_learning_intake_requests_submission_id",
        "learning_intake_requests",
        ["submission_id"],
        unique=False,
    )
    op.create_table(
        "learning_intents",
        sa.Column(
            "submission_id",
            sa.String(36),
            sa.ForeignKey("learning_submissions.id", ondelete="CASCADE"),
            primary_key=True,
            nullable=False,
        ),
        sa.Column("family_id", sa.String(80), nullable=False),
        sa.Column("child_id", sa.String(36), nullable=False),
        sa.Column("actor_id", sa.String(36), nullable=False),
        sa.Column("save_mode", sa.String(20), nullable=False),
        sa.Column("input_revision", sa.Integer(), nullable=False),
        sa.Column("input_digest", sa.String(64), nullable=False),
        sa.Column("material_key", sa.String(64), nullable=False),
        sa.Column("context_json", sa.Text(), nullable=False),
        sa.Column("media_count", sa.Integer(), nullable=False),
        sa.Column("event_nonce", sa.String(36), nullable=True),
        sa.Column("resolution_id", sa.String(36), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("phase", sa.String(24), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("family_id", "child_id", "material_key", name="uq_intake_material"),
    )
    op.create_index(
        "ix_intake_child_created",
        "learning_intents",
        ["family_id", "child_id", "created_at", "submission_id"],
        unique=False,
    )
    op.create_table(
        "learning_resolution_slots",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("family_id", sa.String(80), nullable=False),
        sa.Column(
            "submission_id",
            sa.String(36),
            sa.ForeignKey("learning_submissions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("input_revision", sa.Integer(), nullable=False),
        sa.Column("slot_key", sa.String(64), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("subject_id", sa.String(36), nullable=True),
        sa.Column("source_index", sa.Integer(), nullable=False),
        sa.Column("state", sa.String(24), nullable=False),
        sa.Column("decision_json", sa.Text(), nullable=False),
        sa.Column("commit_id", sa.String(36), nullable=True),
        sa.UniqueConstraint(
            "family_id", "submission_id", "input_revision", "slot_key", name="uq_intake_slot"
        ),
    )
    op.create_index(
        "ix_intake_slot_page",
        "learning_resolution_slots",
        ["family_id", "submission_id", "state", "ordinal"],
        unique=False,
    )
    op.create_table(
        "knowledge_observed_points",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("family_id", sa.String(80), nullable=False),
        sa.Column(
            "child_id",
            sa.String(36),
            sa.ForeignKey("children.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "knowledge_id",
            sa.String(36),
            sa.ForeignKey("knowledge_items.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "point_id",
            sa.String(36),
            sa.ForeignKey("knowledge_exam_point_definitions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("knowledge_id", "point_id", name="uq_kobserved_point"),
    )
    op.create_index(
        "ix_kobserved_scope",
        "knowledge_observed_points",
        ["family_id", "child_id", "knowledge_id", "point_id", "id"],
        unique=False,
    )
    op.create_table(
        "knowledge_legacy_exam_point_links",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("family_id", sa.String(80), nullable=False),
        sa.Column(
            "legacy_material_id",
            sa.String(36),
            sa.ForeignKey("knowledge_review_materials.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("legacy_point_key", sa.String(80), nullable=False),
        sa.Column(
            "point_id",
            sa.String(36),
            sa.ForeignKey("knowledge_exam_point_definitions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("reviewed", sa.Boolean(), nullable=False),
        sa.UniqueConstraint(
            "family_id", "legacy_material_id", "legacy_point_key", name="uq_klegacy_point"
        ),
    )
    op.create_table(
        "knowledge_observed_evidence",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("family_id", sa.String(80), nullable=False),
        sa.Column(
            "child_id",
            sa.String(36),
            sa.ForeignKey("children.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "knowledge_id",
            sa.String(36),
            sa.ForeignKey("knowledge_items.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "occurrence_id",
            sa.String(36),
            sa.ForeignKey("knowledge_occurrences.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "point_id",
            sa.String(36),
            sa.ForeignKey("knowledge_exam_point_definitions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("fragment_key", sa.String(80), nullable=False),
        sa.Column("source", sa.String(20), nullable=False),
        sa.Column("image_index", sa.Integer(), nullable=True),
        sa.Column("detail", sa.String(300), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint(
            "occurrence_id", "point_id", "fragment_key", name="uq_kobserved_evidence"
        ),
    )
    op.create_index(
        "ix_kevidence_scope",
        "knowledge_observed_evidence",
        ["family_id", "child_id", "knowledge_id", "point_id", "id"],
        unique=False,
    )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.execute(sa.text("SELECT 1 FROM knowledge_concept_definitions LIMIT 1")).first():
        raise RuntimeError("Cannot discard canonical learning or curriculum facts")
    if bind.execute(sa.text("SELECT 1 FROM curriculum_preference_requests LIMIT 1")).first():
        raise RuntimeError("Cannot discard canonical learning or curriculum facts")
    if bind.execute(sa.text("SELECT 1 FROM knowledge_concept_aliases LIMIT 1")).first():
        raise RuntimeError("Cannot discard canonical learning or curriculum facts")
    if bind.execute(sa.text("SELECT 1 FROM knowledge_exam_point_definitions LIMIT 1")).first():
        raise RuntimeError("Cannot discard canonical learning or curriculum facts")
    if bind.execute(sa.text("SELECT 1 FROM curriculum_preferences LIMIT 1")).first():
        raise RuntimeError("Cannot discard canonical learning or curriculum facts")
    if bind.execute(sa.text("SELECT 1 FROM learning_commit_receipts LIMIT 1")).first():
        raise RuntimeError("Cannot discard canonical learning or curriculum facts")
    if bind.execute(sa.text("SELECT 1 FROM learning_intake_requests LIMIT 1")).first():
        raise RuntimeError("Cannot discard canonical learning or curriculum facts")
    if bind.execute(sa.text("SELECT 1 FROM learning_intents LIMIT 1")).first():
        raise RuntimeError("Cannot discard canonical learning or curriculum facts")
    if bind.execute(sa.text("SELECT 1 FROM learning_resolution_slots LIMIT 1")).first():
        raise RuntimeError("Cannot discard canonical learning or curriculum facts")
    if bind.execute(sa.text("SELECT 1 FROM knowledge_observed_points LIMIT 1")).first():
        raise RuntimeError("Cannot discard canonical learning or curriculum facts")
    if bind.execute(sa.text("SELECT 1 FROM knowledge_legacy_exam_point_links LIMIT 1")).first():
        raise RuntimeError("Cannot discard canonical learning or curriculum facts")
    if bind.execute(sa.text("SELECT 1 FROM knowledge_observed_evidence LIMIT 1")).first():
        raise RuntimeError("Cannot discard canonical learning or curriculum facts")
    if bind.execute(
        sa.text("SELECT 1 FROM knowledge_items WHERE identity_key NOT LIKE 'legacy:%' LIMIT 1")
    ).first():
        raise RuntimeError("Cannot remove canonical identities after use")
    if bind.execute(
        sa.text(
            "SELECT 1 FROM knowledge_items GROUP BY family_id,child_id,subject_id,"
            "normalized_name,category HAVING COUNT(*) > 1 LIMIT 1"
        )
    ).first():
        raise RuntimeError("Cannot restore name uniqueness after distinct identities share a name")
    op.drop_table("knowledge_observed_evidence")
    op.drop_table("knowledge_legacy_exam_point_links")
    op.drop_table("knowledge_observed_points")
    op.drop_table("learning_resolution_slots")
    op.drop_table("learning_intents")
    op.drop_table("learning_intake_requests")
    op.drop_table("learning_commit_receipts")
    op.drop_table("curriculum_preferences")
    op.drop_table("knowledge_exam_point_definitions")
    op.drop_table("knowledge_concept_aliases")
    op.drop_table("curriculum_preference_requests")
    op.drop_table("knowledge_concept_definitions")
    triggers = _suspend_sqlite_identity_triggers(bind)
    with op.batch_alter_table("knowledge_items") as batch:
        batch.drop_constraint("uq_knowledge_canonical_identity", type_="unique")
        batch.drop_index("ix_knowledge_legacy_lookup")
        batch.create_unique_constraint(
            "uq_knowledge_identity",
            ["family_id", "child_id", "subject_id", "normalized_name", "category"],
        )
        batch.drop_column("identity_key")
        batch.drop_column("observed_scope_revision")
    for statement in triggers:
        bind.exec_driver_sql(statement)
    op.drop_column("children", "curriculum_revision")
