import enum
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import declarative_base

from push_kids.persistence.types import UTCDateTime
from push_kids.platform.time import utcnow

Base = declarative_base()


def new_id() -> str:
    return str(uuid.uuid4())


def legacy_knowledge_identity(context) -> str:
    """Keep a unique nonsemantic identity for compatibility writers."""
    return "legacy:" + str(context.get_current_parameters()["id"])


class SubjectKind(enum.StrEnum):
    learning = "learning"
    activity = "activity"


class SubmissionState(enum.StrEnum):
    queued = "queued"
    analyzing = "analyzing"
    pending_confirmation = "pending_confirmation"
    failed = "failed"
    cancelled = "cancelled"
    confirmed = "confirmed"


class JobState(enum.StrEnum):
    queued = "queued"
    running = "running"
    succeeded = "succeeded"
    failed = "failed"
    cancelled = "cancelled"


class MediaState(enum.StrEnum):
    ticketed = "ticketed"
    claimed = "claimed"
    deleted = "deleted"


class FamilyStatus(enum.StrEnum):
    active = "active"
    deleting = "deleting"
    disabled = "disabled"


class MemberRole(enum.StrEnum):
    viewer = "viewer"
    editor = "editor"
    manager = "manager"


class MemberStatus(enum.StrEnum):
    active = "active"
    removed = "removed"
    disabled = "disabled"


class InviteStatus(enum.StrEnum):
    active = "active"
    exhausted = "exhausted"
    expired = "expired"
    revoked = "revoked"


class JoinRequestStatus(enum.StrEnum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    cancelled = "cancelled"
    expired = "expired"


class DeletionState(enum.StrEnum):
    queued = "queued"
    running = "running"
    succeeded = "succeeded"
    failed = "failed"


class NotificationType(enum.StrEnum):
    member_application = "member_application"
    schedule_reminder = "schedule_reminder"
    review_digest = "review_digest"


class SubscriptionStatus(enum.StrEnum):
    unknown = "unknown"
    accepted = "accepted"
    rejected = "rejected"
    expired = "expired"
    # Membership ended: the grant is unusable until the member joins and grants again.
    revoked = "revoked"


class DeliveryState(enum.StrEnum):
    pending = "pending"
    sending = "sending"
    sent = "sent"
    skipped = "skipped"
    failed = "failed"
    cancelled = "cancelled"


class DailyTask(Base):
    __tablename__ = "daily_tasks"
    __table_args__ = (
        Index(
            "ix_daily_tasks_scope_active_order",
            "family_id",
            "child_id",
            "active",
            "created_at",
            "id",
        ),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False)
    name = Column(String(30), nullable=False)
    target_minutes = Column(Integer, nullable=False)
    active = Column(Boolean, nullable=False, default=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class DailyTaskCompletion(Base):
    __tablename__ = "daily_task_completions"
    __table_args__ = (
        UniqueConstraint(
            "family_id", "child_id", "task_id", "day", name="uq_daily_task_completion_day"
        ),
        Index("ix_daily_completion_scope_day_task", "family_id", "child_id", "day", "task_id"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False)
    task_id = Column(String(36), ForeignKey("daily_tasks.id"), nullable=False)
    day = Column(Date, nullable=False)
    name_snapshot = Column(String(30), nullable=False)
    minutes_snapshot = Column(Integer, nullable=False)
    occurred_at = Column(UTCDateTime(), nullable=False)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class WeChatActorBinding(Base):
    __tablename__ = "wechat_actor_bindings"
    __table_args__ = (UniqueConstraint("app_id", "subject_hmac", name="uq_wechat_actor_subject"),)
    id = Column(String(36), primary_key=True, default=new_id)
    app_id = Column(String(32), nullable=False)
    subject_hmac = Column(String(64), nullable=False)
    family_id = Column(String(80), nullable=True, index=True)
    status = Column(String(20), nullable=False, default="active", index=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class Family(Base):
    __tablename__ = "families"
    id = Column(String(80), primary_key=True, default=new_id)
    display_name = Column(String(60), nullable=False)
    status = Column(String(20), nullable=False, default=FamilyStatus.active.value, index=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class FamilyMember(Base):
    __tablename__ = "family_members"
    __table_args__ = (
        UniqueConstraint("active_actor_binding_id", name="uq_family_member_active_actor"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), ForeignKey("families.id"), nullable=False, index=True)
    actor_binding_id = Column(
        String(36), ForeignKey("wechat_actor_bindings.id"), nullable=False, index=True
    )
    # MySQL and SQLite both allow multiple NULL values in a unique key. Keeping the
    # active projection separate preserves removed membership history while enforcing
    # at most one active family for an actor at the database boundary.
    active_actor_binding_id = Column(
        String(36), ForeignKey("wechat_actor_bindings.id"), nullable=True, index=True
    )
    role = Column(String(20), nullable=False, default=MemberRole.viewer.value, index=True)
    relationship_label = Column(String(30), nullable=False)
    status = Column(String(20), nullable=False, default=MemberStatus.active.value, index=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)
    removed_at = Column(UTCDateTime(), nullable=True)


class FamilyInvite(Base):
    __tablename__ = "family_invites"
    __table_args__ = (
        UniqueConstraint("token_hash", name="uq_family_invite_token"),
        UniqueConstraint("family_id", "idempotency_key", name="uq_family_invite_request"),
        Index("ux_family_invites_active_code_hash", "active_code_hash", unique=True),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), ForeignKey("families.id"), nullable=False, index=True)
    token_hash = Column(String(64), nullable=False)
    active_code_hash = Column(String(64), nullable=True)
    code_nonce = Column(Integer, nullable=False, default=0)
    idempotency_key = Column(String(100), nullable=False)
    status = Column(String(20), nullable=False, default=InviteStatus.active.value, index=True)
    expires_at = Column(UTCDateTime(), nullable=False, index=True)
    created_by_member_id = Column(
        String(36), ForeignKey("family_members.id"), nullable=False, index=True
    )
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class FamilyJoinRequest(Base):
    __tablename__ = "family_join_requests"
    __table_args__ = (
        UniqueConstraint(
            "applicant_binding_id", "idempotency_key", name="uq_family_join_request_key"
        ),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), ForeignKey("families.id"), nullable=False, index=True)
    invite_id = Column(String(36), ForeignKey("family_invites.id"), nullable=False, index=True)
    applicant_binding_id = Column(
        String(36), ForeignKey("wechat_actor_bindings.id"), nullable=False, index=True
    )
    idempotency_key = Column(String(100), nullable=False)
    relationship_label = Column(String(30), nullable=False)
    status = Column(String(20), nullable=False, default=JoinRequestStatus.pending.value, index=True)
    decided_role = Column(String(20), nullable=True)
    decided_by_member_id = Column(String(36), ForeignKey("family_members.id"), nullable=True)
    decision_reason = Column(String(160), nullable=True)
    decision_idempotency_key = Column(String(100), nullable=True)
    decided_at = Column(UTCDateTime(), nullable=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class FamilyAuditEvent(Base):
    __tablename__ = "family_audit_events"
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), ForeignKey("families.id"), nullable=False, index=True)
    actor_binding_id = Column(
        String(36), ForeignKey("wechat_actor_bindings.id"), nullable=False, index=True
    )
    action = Column(String(50), nullable=False, index=True)
    resource_type = Column(String(40), nullable=False)
    resource_id = Column(String(36), nullable=True)
    outcome = Column(String(20), nullable=False, default="success")
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow, index=True)


class DeletionRequest(Base):
    __tablename__ = "deletion_requests"
    __table_args__ = (
        UniqueConstraint(
            "actor_binding_id", "idempotency_key_hash", name="uq_deletion_actor_request"
        ),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    actor_binding_id = Column(
        String(36), ForeignKey("wechat_actor_bindings.id"), nullable=False, index=True
    )
    family_id = Column(String(80), nullable=True, index=True)
    target_type = Column(String(20), nullable=False, index=True)
    target_id = Column(String(80), nullable=True, index=True)
    idempotency_key_hash = Column(String(64), nullable=False)
    request_fingerprint = Column(String(64), nullable=False)
    state = Column(String(20), nullable=False, default=DeletionState.queued.value, index=True)
    attempts = Column(Integer, nullable=False, default=0)
    max_attempts = Column(Integer, nullable=False, default=3)
    available_at = Column(UTCDateTime(), nullable=False, default=utcnow, index=True)
    lease_until = Column(UTCDateTime(), nullable=True)
    error_code = Column(String(50), nullable=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)
    completed_at = Column(UTCDateTime(), nullable=True)
    expires_at = Column(UTCDateTime(), nullable=True, index=True)


class MediaObject(Base):
    __tablename__ = "media_objects"
    __table_args__ = (
        UniqueConstraint("storage_ref", name="uq_media_storage_ref"),
        UniqueConstraint("storage_path", name="uq_media_storage_path"),
        UniqueConstraint("family_id", "idempotency_key", name="uq_media_ticket_request"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    submission_id = Column(
        String(36), ForeignKey("learning_submissions.id"), nullable=False, index=True
    )
    backend = Column(String(30), nullable=False, default="wechat_cloud")
    storage_path = Column(String(500), nullable=False)
    storage_ref = Column(String(700), nullable=True)
    uploader_subject_hmac = Column(String(64), nullable=False)
    idempotency_key = Column(String(100), nullable=False)
    state = Column(String(20), nullable=False, default=MediaState.ticketed.value, index=True)
    content_type = Column(String(80), nullable=True)
    byte_size = Column(Integer, nullable=True)
    sha256 = Column(String(64), nullable=True)
    expires_at = Column(UTCDateTime(), nullable=False, index=True)
    claimed_at = Column(UTCDateTime(), nullable=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class Child(Base):
    __tablename__ = "children"
    __table_args__ = (
        Index(
            "ix_children_family_active_deleting_created_id",
            "family_id",
            "active",
            "deleting",
            "created_at",
            "id",
        ),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    name = Column(String(40), nullable=False)
    grade = Column(String(20), nullable=True)
    grade_confirmed_school_year = Column(Integer, nullable=True)
    grade_revision = Column(Integer, nullable=False, default=0, server_default="0")
    curriculum_revision = Column(Integer, nullable=False, default=0, server_default="0")
    daily_budget_minutes = Column(Integer, nullable=False, default=15)
    review_inventory_revision = Column(Integer, nullable=False, default=0, server_default="0")
    review_queue_resumed_on = Column(Date, nullable=True)
    # False archives the profile: it leaves the switcher and refuses new writes, while every
    # existing record, review item and report stays readable. There is no physical delete.
    active = Column(Boolean, nullable=False, default=True, index=True)
    # A durable deletion request freezes all new writes before the cross-store purge starts.
    deleting = Column(Boolean, nullable=False, default=False, index=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class Subject(Base):
    __tablename__ = "subjects"
    __table_args__ = (UniqueConstraint("family_id", "child_id", "name", name="uq_subject_name"),)
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False, index=True)
    name = Column(String(40), nullable=False)
    kind = Column(String(20), nullable=False, default=SubjectKind.learning.value)
    color = Column(String(20), nullable=False, default="#39847A")
    active = Column(Boolean, nullable=False, default=True)
    review_queue_resumed_on = Column(Date, nullable=True)
    # False marks the system preset catalog; True marks a parent- or proposal-created subject.
    is_custom = Column(Boolean, nullable=False, default=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class LearningSubmission(Base):
    __tablename__ = "learning_submissions"
    intake_kind = Column(String(16), nullable=False, default="learning", server_default="learning")
    intake_actor = Column(String(36))
    __table_args__ = (
        Index(
            "ix_learning_submissions_family_child_state_created_id",
            "family_id",
            "child_id",
            "state",
            "created_at",
            "id",
        ),
        Index(
            "ix_learning_submissions_family_child_state_occurred_id",
            "family_id",
            "child_id",
            "state",
            "occurred_at",
            "id",
        ),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False, index=True)
    occurred_at = Column(UTCDateTime(), nullable=False)
    input_text = Column(Text, nullable=True)
    source = Column(String(30), nullable=False, default="manual")
    state = Column(String(30), nullable=False, default=SubmissionState.queued.value, index=True)
    proposal_json = Column(Text, nullable=True)
    error_code = Column(String(50), nullable=True)
    error_message = Column(String(300), nullable=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)
    confirmed_at = Column(UTCDateTime(), nullable=True)


class SubmissionMedia(Base):
    __tablename__ = "submission_media"
    id = Column(String(36), primary_key=True, default=new_id)
    submission_id = Column(
        String(36), ForeignKey("learning_submissions.id"), nullable=False, index=True
    )
    media_object_id = Column(String(36), ForeignKey("media_objects.id"), nullable=True, index=True)
    path = Column(String(700), nullable=False)
    content_type = Column(String(80), nullable=False)
    byte_size = Column(Integer, nullable=False)
    # Stable parent-visible photo position inside one submission, assigned on write.
    sort_order = Column(Integer, nullable=False, default=0, index=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class AnalysisStageResult(Base):
    __tablename__ = "analysis_stage_results"
    __table_args__ = (
        UniqueConstraint("family_id", "job_id", "unit_key", name="uq_analysis_stage_unit"),
        Index("ix_analysis_stage_scope", "family_id", "child_id", "submission_id"),
        Index("ix_analysis_stage_expiry", "expires_at", "id"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False)
    submission_id = Column(String(36), ForeignKey("learning_submissions.id"), nullable=False)
    job_id = Column(String(36), ForeignKey("agent_jobs.id"), nullable=False)
    unit_key = Column(String(40), nullable=False)
    revision = Column(String(40), nullable=False)
    fingerprint = Column(String(64), nullable=False)
    payload = Column(Text, nullable=False)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    expires_at = Column(UTCDateTime(), nullable=False)


class AgentJob(Base):
    __tablename__ = "agent_jobs"
    __table_args__ = (UniqueConstraint("submission_id", name="uq_job_submission"),)
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    submission_id = Column(String(36), ForeignKey("learning_submissions.id"), nullable=False)
    state = Column(String(20), nullable=False, default=JobState.queued.value, index=True)
    attempts = Column(Integer, nullable=False, default=0)
    max_attempts = Column(Integer, nullable=False, default=3)
    available_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    lease_until = Column(UTCDateTime(), nullable=True)
    error_message = Column(String(300), nullable=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class SubmissionRequest(Base):
    """Maps a client retry key to exactly one learning submission."""

    __tablename__ = "submission_requests"
    __table_args__ = (
        UniqueConstraint("family_id", "idempotency_key", name="uq_submission_request_key"),
        UniqueConstraint("submission_id", name="uq_submission_request_submission"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    idempotency_key = Column(String(100), nullable=False)
    request_fingerprint = Column(String(64), nullable=False)
    submission_id = Column(
        String(36), ForeignKey("learning_submissions.id"), nullable=False, index=True
    )
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class LearningRecord(Base):
    __tablename__ = "learning_records"
    __table_args__ = (
        Index(
            "ix_learning_records_family_child_occurred_submission",
            "family_id",
            "child_id",
            "occurred_at",
            "submission_id",
            "id",
        ),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id"), nullable=False, index=True)
    # Not unique: one photo batch can span several subjects and then holds one record per subject.
    submission_id = Column(
        String(36), ForeignKey("learning_submissions.id"), nullable=False, index=True
    )
    occurred_at = Column(UTCDateTime(), nullable=False, index=True)
    summary = Column(String(500), nullable=False)
    source = Column(String(30), nullable=False)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class KnowledgeItem(Base):
    __tablename__ = "knowledge_items"
    __table_args__ = (
        UniqueConstraint(
            "family_id",
            "child_id",
            "subject_id",
            "identity_key",
            name="uq_knowledge_canonical_identity",
        ),
        Index(
            "ix_knowledge_recent_subject",
            "family_id",
            "child_id",
            "subject_id",
            "review_status",
            "created_at",
            "id",
        ),
        Index("ix_knowledge_status", "family_id", "child_id", "review_status", "subject_id", "id"),
        Index("ix_knowledge_discovery", "created_at", "id"),
        Index("ix_knowledge_covering", "superseded_by_knowledge_id"),
        Index("ix_knowledge_scope_minutes_id", "family_id", "child_id", "estimated_minutes", "id"),
        Index(
            "ix_knowledge_legacy_lookup",
            "family_id",
            "child_id",
            "subject_id",
            "normalized_name",
            "category",
        ),
        Index(
            "ix_knowledge_items_family_child_created_id",
            "family_id",
            "child_id",
            "created_at",
            "id",
        ),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id"), nullable=False, index=True)
    name = Column(String(120), nullable=False)
    normalized_name = Column(String(140), nullable=False)
    identity_key = Column(String(120), nullable=False, default=legacy_knowledge_identity)
    observed_scope_revision = Column(Integer, nullable=False, default=0, server_default="0")
    category = Column(String(50), nullable=False, default="知识点")
    review_method = Column(String(60), nullable=False, default="口头回顾")
    estimated_minutes = Column(Integer, nullable=False, default=3)
    # Machine recognition reliability of the extraction only; never a mastery judgement.
    confidence = Column(String(10), nullable=True)
    # Quoted material lines the extraction came from; never an evaluation of the child.
    evidence_json = Column(Text, nullable=True)
    review_status = Column(String(20), nullable=False, server_default="normal")
    superseded_by_knowledge_id = Column(
        String(36), ForeignKey("knowledge_items.id", ondelete="SET NULL"), nullable=True
    )
    superseded_at = Column(UTCDateTime(), nullable=True)
    supersession_policy_revision = Column(String(50), nullable=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class KnowledgeCoverageScan(Base):
    """Internal global discovery cursor; business writes remain family scoped."""

    __tablename__ = "knowledge_coverage_scan"
    id = Column(String(20), primary_key=True)
    after_created_at = Column(UTCDateTime(), nullable=True)
    after_id = Column(String(36), nullable=False, default="")


class KnowledgeCoverageJob(Base):
    """One bounded, restartable coverage pass per confirmed knowledge identity."""

    __tablename__ = "knowledge_coverage_jobs"
    __table_args__ = (
        Index("ix_coverage_claim", "state", "available_at", "id"),
        Index("ix_coverage_family", "family_id", "child_id", "state"),
    )
    knowledge_item_id = Column(
        String(36),
        ForeignKey("knowledge_items.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), nullable=False)
    state = Column(String(20), nullable=False, default="queued")
    attempts = Column(Integer, nullable=False, default=0)
    available_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    lease_token = Column(String(36), nullable=True)
    error_code = Column(String(30), nullable=True)


class KnowledgeSearchTerm(Base):
    """Deterministic, bounded recall index for the analysis history-search tool."""

    __tablename__ = "knowledge_search_terms"
    __table_args__ = (
        UniqueConstraint(
            "family_id",
            "child_id",
            "subject_id",
            "knowledge_item_id",
            "term",
            "term_kind",
            name="uq_knowledge_search_term",
        ),
        Index(
            "ix_knowledge_search_terms_scope_term_item",
            "family_id",
            "child_id",
            "subject_id",
            "term",
            "knowledge_item_id",
        ),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id"), nullable=False, index=True)
    knowledge_item_id = Column(
        String(36), ForeignKey("knowledge_items.id"), nullable=False, index=True
    )
    term = Column(String(40), nullable=False)
    term_kind = Column(String(12), nullable=False)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class KnowledgeOccurrence(Base):
    __tablename__ = "knowledge_occurrences"
    __table_args__ = (
        Index(
            "ix_knowledge_occurrences_family_record_knowledge",
            "family_id",
            "learning_record_id",
            "knowledge_item_id",
        ),
        Index(
            "ix_knowledge_occurrences_family_occurred_knowledge",
            "family_id",
            "occurred_at",
            "knowledge_item_id",
        ),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    knowledge_item_id = Column(
        String(36), ForeignKey("knowledge_items.id"), nullable=False, index=True
    )
    learning_record_id = Column(
        String(36), ForeignKey("learning_records.id"), nullable=False, index=True
    )
    occurred_at = Column(UTCDateTime(), nullable=False, index=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class ReviewItem(Base):
    __tablename__ = "review_items"
    __table_args__ = (
        Index(
            "ix_review_scope_offered_knowledge",
            "family_id",
            "child_id",
            "last_offered_on",
            "knowledge_item_id",
        ),
        UniqueConstraint("knowledge_item_id", name="uq_review_knowledge"),
        Index(
            "ix_review_scope_count_knowledge",
            "family_id",
            "child_id",
            "review_count",
            "knowledge_item_id",
        ),
        Index(
            "ix_review_items_family_child_active_due_last_id",
            "family_id",
            "child_id",
            "active",
            "due_date",
            "last_reviewed_on",
            "id",
        ),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False, index=True)
    knowledge_item_id = Column(String(36), ForeignKey("knowledge_items.id"), nullable=False)
    # First confirmation that created this review item; NULL for unrecoverable history.
    source_submission_id = Column(
        String(36), ForeignKey("learning_submissions.id"), nullable=True, index=True
    )
    step = Column(Integer, nullable=False, default=0)
    due_date = Column(Date, nullable=False, index=True)
    last_reviewed_on = Column(Date, nullable=True)
    queue_eligible_on = Column(Date, nullable=True)
    last_offered_on = Column(Date, nullable=True)
    review_count = Column(Integer, nullable=False, default=0)
    interval_days = Column(Integer, nullable=False, default=1)
    heat_milli = Column(Integer, nullable=False, default=0)
    lapse_count = Column(Integer, nullable=False, default=0)
    policy_revision = Column(String(40), nullable=False, default="curve_heat_v1")
    state_version = Column(Integer, nullable=False, default=0)
    last_feedback = Column(String(30), nullable=True)
    active = Column(Boolean, nullable=False, default=True)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class ReviewQueueEntry(Base):
    """Planning-owned, transactionally maintained index projection; never review history."""

    __tablename__ = "review_queue_entries"
    __table_args__ = (
        Index(
            "ix_review_queue_pool",
            "family_id",
            "child_id",
            "available",
            "manual",
            "repeated",
            "minutes",
            "priority_key",
            "due_on",
        ),
        Index(
            "ix_review_queue_subject",
            "family_id",
            "child_id",
            "available",
            "manual",
            "subject_id",
            "minutes",
            "priority_key",
            "due_on",
        ),
        Index(
            "ix_review_queue_subject_first",
            "family_id",
            "child_id",
            "available",
            "manual",
            "subject_id",
            "priority_key",
            "due_on",
        ),
        Index("ix_review_queue_offer", "family_id", "child_id", "subject_id", "last_offered_on"),
        Index(
            "ix_review_queue_manual",
            "family_id",
            "child_id",
            "available",
            "manual",
            "due_on",
            "review_item_id",
        ),
    )
    review_item_id = Column(
        String(36), ForeignKey("review_items.id", ondelete="CASCADE"), primary_key=True
    )
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), nullable=False)
    subject_id = Column(String(36), nullable=False)
    minutes = Column(Integer, nullable=False)
    repeated = Column(Boolean, nullable=False)
    available = Column(Boolean, nullable=False)
    manual = Column(Boolean, nullable=False)
    due_on = Column(Date, nullable=False)
    anchor_on = Column(Date, nullable=False)
    priority_key = Column(String(66), nullable=False)
    last_offered_on = Column(Date, nullable=True)


class ReviewEarlySlot(Base):
    """At most three indexed opportunities per review; never a changed due date."""

    __tablename__ = "review_early_slots"
    __table_args__ = (
        Index("ix_early_slots_pool", "family_id", "child_id", "slot_on", "minutes", "priority_key"),
        Index(
            "ix_early_slots_subject",
            "family_id",
            "child_id",
            "slot_on",
            "subject_id",
            "minutes",
            "priority_key",
        ),
        Index(
            "ix_early_slots_first", "family_id", "child_id", "slot_on", "subject_id", "priority_key"
        ),
    )
    review_item_id = Column(
        String(36), ForeignKey("review_items.id", ondelete="CASCADE"), primary_key=True
    )
    slot_on = Column(Date, primary_key=True)
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), nullable=False)
    subject_id = Column(String(36), nullable=False)
    minutes = Column(Integer, nullable=False)
    priority_key = Column(String(66), nullable=False)


class ReviewScheduleOverride(Base):
    """One pending parent reservation per review; scheduling is not a review event."""

    __tablename__ = "review_schedule_overrides"
    __table_args__ = (
        Index(
            "ix_review_override_scope_day",
            "family_id",
            "child_id",
            "scheduled_on",
            "review_item_id",
        ),
    )
    review_item_id = Column(String(36), ForeignKey("review_items.id"), primary_key=True)
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False)
    scheduled_on = Column(Date, nullable=False)
    requested_on = Column(Date, nullable=False)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class ReviewScheduleChange(Base):
    """Durable idempotent result and before/after scheduling audit, without child content."""

    __tablename__ = "review_schedule_changes"
    __table_args__ = (
        UniqueConstraint("family_id", "idempotency_key", name="uq_review_schedule_key"),
        Index("ix_review_schedule_scope_review", "family_id", "child_id", "review_item_id"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False)
    review_item_id = Column(String(36), ForeignKey("review_items.id"), nullable=False)
    idempotency_key = Column(String(100), nullable=False)
    request_fingerprint = Column(String(64), nullable=False)
    action = Column(String(20), nullable=False)
    before_due_date = Column(Date, nullable=False)
    after_due_date = Column(Date, nullable=False)
    before_version = Column(Integer, nullable=False)
    after_version = Column(Integer, nullable=False)
    result_json = Column(Text, nullable=False)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class ReviewFeedback(Base):
    __tablename__ = "review_feedback"
    __table_args__ = (
        Index(
            "ix_review_feedback_family_review_occurred",
            "family_id",
            "review_item_id",
            "occurred_at",
        ),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    review_item_id = Column(String(36), ForeignKey("review_items.id"), nullable=False, index=True)
    action = Column(String(30), nullable=False)
    reviewed_on = Column(Date, nullable=True, index=True)
    source = Column(String(20), nullable=False, default="manual")
    policy_revision = Column(String(40), nullable=False, default="curve_heat_v1")
    before_step = Column(Integer, nullable=True)
    after_step = Column(Integer, nullable=True)
    before_interval_days = Column(Integer, nullable=True)
    after_interval_days = Column(Integer, nullable=True)
    before_due_date = Column(Date, nullable=True)
    after_due_date = Column(Date, nullable=True)
    occurred_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class ReviewHistoryLink(Base):
    """One evidenced source of related review history for a catalog knowledge identity."""

    __tablename__ = "review_history_links"
    __table_args__ = (
        Index("ix_review_history_target", "family_id", "child_id", "target_knowledge_id"),
        Index("ix_review_history_source", "source_review_id"),
    )

    target_knowledge_id = Column(
        String(36), ForeignKey("knowledge_items.id", ondelete="CASCADE"), primary_key=True
    )
    source_review_id = Column(
        String(36), ForeignKey("review_items.id", ondelete="CASCADE"), primary_key=True
    )
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), nullable=False)
    related_scope = Column(String(240), nullable=False)


class DailyReviewPlan(Base):
    __tablename__ = "daily_review_plans"
    __table_args__ = (
        UniqueConstraint("family_id", "child_id", "plan_date", name="uq_daily_review_plan_day"),
        Index(
            "ix_daily_review_plans_family_child_date",
            "family_id",
            "child_id",
            "plan_date",
        ),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False, index=True)
    plan_date = Column(Date, nullable=False)
    budget_minutes = Column(Integer, nullable=False)
    total_minutes = Column(Integer, nullable=False, default=0)
    due_count = Column(Integer, nullable=False, default=0)
    eligible_subject_count = Column(Integer, nullable=True)
    covered_subject_count = Column(Integer, nullable=True)
    earliest_due = Column(Date, nullable=True)
    policy_revision = Column(String(40), nullable=False, default="daily-plan-v1")
    materialization_state = Column(String(20), nullable=False, server_default="legacy_fixed")
    evaluated_inventory_revision = Column(Integer, nullable=True)
    state = Column(String(20), nullable=False, default="active")
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class DailyReviewPlanItem(Base):
    __tablename__ = "daily_review_plan_items"
    __table_args__ = (
        UniqueConstraint("plan_id", "review_item_id", name="uq_daily_plan_review"),
        Index("ix_daily_plan_items_plan_ordinal", "plan_id", "ordinal", "id"),
        Index("ix_daily_plan_items_review_plan", "review_item_id", "plan_id"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False, index=True)
    plan_id = Column(String(36), ForeignKey("daily_review_plans.id"), nullable=False)
    review_item_id = Column(String(36), ForeignKey("review_items.id"), nullable=False)
    ordinal = Column(Integer, nullable=False)
    estimated_minutes = Column(Integer, nullable=False)
    state = Column(String(20), nullable=False, default="pending")
    selection_kind = Column(String(8), nullable=False, server_default="due")
    original_due_date = Column(Date, nullable=True)
    selected_review_version = Column(Integer, nullable=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class ReviewFeedbackRequest(Base):
    """Stores one parent feedback result so a network retry cannot advance twice."""

    __tablename__ = "review_feedback_requests"
    __table_args__ = (
        UniqueConstraint("family_id", "idempotency_key", name="uq_review_feedback_request_key"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    idempotency_key = Column(String(100), nullable=False)
    review_item_id = Column(String(36), ForeignKey("review_items.id"), nullable=False, index=True)
    action = Column(String(30), nullable=False)
    result_step = Column(Integer, nullable=False)
    result_due_date = Column(Date, nullable=False)
    result_active = Column(Boolean, nullable=False)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class ReviewFeedbackBatchRequest(Base):
    """Durable replay record for one all-or-nothing multi-review feedback request."""

    __tablename__ = "review_feedback_batch_requests"
    __table_args__ = (
        UniqueConstraint("family_id", "idempotency_key", name="uq_review_feedback_batch_key"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False, index=True)
    idempotency_key = Column(String(100), nullable=False)
    request_fingerprint = Column(String(64), nullable=False)
    result_json = Column(Text, nullable=False)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class ActivitySchedule(Base):
    __tablename__ = "activity_schedules"
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id"), nullable=False, index=True)
    weekdays = Column(String(30), nullable=False, default="")
    workday_only = Column(Boolean, nullable=False, default=False, server_default="0")
    time_text = Column(String(20), nullable=True)
    start_time = Column(Time, nullable=True)
    end_time = Column(Time, nullable=True)
    target_per_week = Column(Integer, nullable=True)
    note = Column(String(200), nullable=True)
    active = Column(Boolean, nullable=False, default=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class ActivityScheduleSlot(Base):
    __tablename__ = "activity_schedule_slots"
    __table_args__ = (
        UniqueConstraint("schedule_id", "weekday", name="uq_activity_schedule_slot_weekday"),
        CheckConstraint("weekday >= 0 AND weekday <= 6", name="ck_activity_slot_weekday"),
        CheckConstraint("end_time > start_time", name="ck_activity_slot_time_range"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    child_id = Column(
        String(36), ForeignKey("children.id", ondelete="CASCADE"), nullable=False, index=True
    )
    schedule_id = Column(
        String(36),
        ForeignKey("activity_schedules.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    weekday = Column(Integer, nullable=False, index=True)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)


class CalendarEvent(Base):
    __tablename__ = "calendar_events"
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False, index=True)
    name = Column(String(80), nullable=False)
    event_date = Column(Date, nullable=False, index=True)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    kind = Column(String(20), nullable=False, default="other")
    repeat_weekly = Column(Boolean, nullable=False, default=False)
    workday_only = Column(Boolean, nullable=False, default=False, server_default="0")
    active = Column(Boolean, nullable=False, default=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class CalendarEventRequest(Base):
    __tablename__ = "calendar_event_requests"
    __table_args__ = (
        UniqueConstraint("family_id", "idempotency_key", name="uq_calendar_event_request_key"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    idempotency_key = Column(String(100), nullable=False)
    request_fingerprint = Column(String(64), nullable=False)
    event_id = Column(String(36), ForeignKey("calendar_events.id"), nullable=False, index=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class TravelArrangement(Base):
    __tablename__ = "travel_arrangements"
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False, index=True)
    name = Column(String(30), nullable=False)
    weekdays = Column(String(30), nullable=False)
    # Transitional compatibility mirror. New runtime reads only travel_arrangement_slots;
    # mixed schedules keep the first canonical slot here solely for the old NOT NULL schema.
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    active = Column(Boolean, nullable=False, default=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class TravelArrangementSlot(Base):
    __tablename__ = "travel_arrangement_slots"
    __table_args__ = (
        UniqueConstraint("arrangement_id", "weekday", name="uq_travel_arrangement_slot_weekday"),
        CheckConstraint("weekday >= 0 AND weekday <= 6", name="ck_travel_slot_weekday"),
        CheckConstraint("end_time > start_time", name="ck_travel_slot_time_range"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    child_id = Column(
        String(36), ForeignKey("children.id", ondelete="CASCADE"), nullable=False, index=True
    )
    arrangement_id = Column(
        String(36),
        ForeignKey("travel_arrangements.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    weekday = Column(Integer, nullable=False, index=True)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)


class TravelArrangementRequest(Base):
    __tablename__ = "travel_arrangement_requests"
    __table_args__ = (
        UniqueConstraint("family_id", "idempotency_key", name="uq_travel_request_key"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    idempotency_key = Column(String(100), nullable=False)
    request_fingerprint = Column(String(64), nullable=False)
    arrangement_id = Column(
        String(36), ForeignKey("travel_arrangements.id"), nullable=False, index=True
    )
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class ActivityRecord(Base):
    __tablename__ = "activity_records"
    __table_args__ = (
        Index(
            "ix_activity_records_family_child_occurred_id",
            "family_id",
            "child_id",
            "occurred_at",
            "id",
        ),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False, index=True)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id"), nullable=False, index=True)
    occurred_at = Column(UTCDateTime(), nullable=False, index=True)
    duration_minutes = Column(Integer, nullable=True)
    note = Column(String(300), nullable=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class NotificationPreference(Base):
    """One family member's own opt-in for one reminder type. Never a family-wide switch."""

    __tablename__ = "notification_preferences"
    __table_args__ = (
        UniqueConstraint("member_id", "type", name="uq_notification_preference_member_type"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), ForeignKey("families.id"), nullable=False, index=True)
    member_id = Column(String(36), ForeignKey("family_members.id"), nullable=False, index=True)
    type = Column(String(30), nullable=False, index=True)
    enabled = Column(Boolean, nullable=False, default=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class NotificationDestination(Base):
    """Encrypted external receiver identity. The plaintext OpenID is never stored or indexed.

    The row is keyed by family member so the scheduled dispatcher can route a queued message
    without reading membership tables that belong to the families domain.
    """

    __tablename__ = "notification_destinations"
    __table_args__ = (UniqueConstraint("member_id", name="uq_notification_destination_member"),)
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), ForeignKey("families.id"), nullable=False, index=True)
    member_id = Column(String(36), ForeignKey("family_members.id"), nullable=False, index=True)
    actor_binding_id = Column(
        String(36), ForeignKey("wechat_actor_bindings.id"), nullable=True, index=True
    )
    app_id = Column(String(32), nullable=False)
    key_version = Column(String(10), nullable=False, default="v1")
    ciphertext = Column(Text, nullable=False)
    status = Column(String(20), nullable=False, default="active", index=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class NotificationSubscription(Base):
    """Latest WeChat one-off subscription grant per member and reminder type."""

    __tablename__ = "notification_subscriptions"
    __table_args__ = (
        UniqueConstraint("member_id", "type", name="uq_notification_subscription_member_type"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), ForeignKey("families.id"), nullable=False, index=True)
    member_id = Column(String(36), ForeignKey("family_members.id"), nullable=False, index=True)
    type = Column(String(30), nullable=False, index=True)
    status = Column(String(20), nullable=False, default=SubscriptionStatus.unknown.value)
    # One accepted WeChat one-off subscription authorises exactly one message, so the balance
    # is a real spend counter, not a boolean. Long-term templates set it to -1 (unlimited).
    remaining_quota = Column(Integer, nullable=False, default=0)
    granted_at = Column(UTCDateTime(), nullable=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class ReviewMemberCompletionProgress(Base):
    """Planning-owned monotonic cursor; historical feedback has no trustworthy actor."""

    __tablename__ = "review_member_completion_progress"
    family_id = Column(String(80), ForeignKey("families.id"), primary_key=True)
    member_id = Column(String(36), ForeignKey("family_members.id"), primary_key=True)
    total_completed = Column(Integer, nullable=False, default=0)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class ReviewMemberCompletionReceipt(Base):
    __tablename__ = "review_member_completion_receipts"
    family_id = Column(String(80), ForeignKey("families.id"), primary_key=True)
    member_id = Column(String(36), ForeignKey("family_members.id"), primary_key=True)
    review_id = Column(String(36), ForeignKey("review_items.id"), primary_key=True)
    day = Column(Date, primary_key=True)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    __table_args__ = (Index("ix_completion_receipt_scope_child", "family_id", "child_id"),)


class NotificationRenewalPreference(Base):
    __tablename__ = "notification_renewal_preferences"
    family_id = Column(String(80), ForeignKey("families.id"), primary_key=True)
    member_id = Column(String(36), ForeignKey("family_members.id"), primary_key=True)
    choice = Column(String(12), nullable=False, default="unseen")
    version = Column(Integer, nullable=False, default=0)
    last_request_key = Column(String(100), nullable=True)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class NotificationRenewalState(Base):
    __tablename__ = "notification_renewal_states"
    family_id = Column(String(80), ForeignKey("families.id"), primary_key=True)
    member_id = Column(String(36), ForeignKey("family_members.id"), primary_key=True)
    type = Column(String(30), primary_key=True)
    template_fingerprint = Column(String(64), nullable=False)
    consented = Column(Boolean, nullable=False, default=False)
    last_prompt_cursor = Column(Integer, nullable=False, default=0)
    stop_reason = Column(String(30), nullable=True)
    retry_after = Column(UTCDateTime(), nullable=True)
    active_attempt_id = Column(String(36), nullable=True)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class NotificationGrantAttempt(Base):
    __tablename__ = "notification_grant_attempts"
    __table_args__ = (
        UniqueConstraint("family_id", "member_id", "request_key", name="uq_grant_attempt_request"),
        Index("ix_grant_attempt_scope_created", "family_id", "member_id", "created_at"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), ForeignKey("families.id"), nullable=False)
    member_id = Column(String(36), ForeignKey("family_members.id"), nullable=False)
    request_key = Column(String(100), nullable=False)
    request_fingerprint = Column(String(64), nullable=False)
    mode = Column(String(12), nullable=False)
    choice_version = Column(Integer, nullable=False)
    bindings_json = Column(Text, nullable=False)
    state = Column(String(16), nullable=False, default="prepared")
    expires_at = Column(UTCDateTime(), nullable=False)
    result_fingerprint = Column(String(64), nullable=True)
    result_json = Column(Text, nullable=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class NotificationDelivery(Base):
    """Durable outbox row: one intended message to one member, claimed and retried at most once."""

    __tablename__ = "notification_deliveries"
    __table_args__ = (
        UniqueConstraint("dedupe_key", name="uq_notification_delivery_dedupe"),
        Index("ix_notification_deliveries_claim", "state", "available_at", "scheduled_at"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), ForeignKey("families.id"), nullable=False, index=True)
    member_id = Column(String(36), ForeignKey("family_members.id"), nullable=False, index=True)
    type = Column(String(30), nullable=False, index=True)
    # Stable identity of the real-world source (join request id, occurrence id, digest day) so an
    # edited schedule updates the same row instead of queueing a second message.
    dedupe_key = Column(String(200), nullable=False)
    payload_json = Column(Text, nullable=False)
    scheduled_at = Column(UTCDateTime(), nullable=False, index=True)
    state = Column(String(20), nullable=False, default=DeliveryState.pending.value, index=True)
    attempts = Column(Integer, nullable=False, default=0)
    max_attempts = Column(Integer, nullable=False, default=3)
    available_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    lease_until = Column(UTCDateTime(), nullable=True)
    # Safe classification only: never the WeChat payload, template content or receiver identity.
    result_code = Column(String(50), nullable=True)
    sent_at = Column(UTCDateTime(), nullable=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class NotificationDeliveryChild(Base):
    """Normalized child ownership for delivery payloads that can mention multiple children."""

    __tablename__ = "notification_delivery_children"
    __table_args__ = (
        UniqueConstraint("delivery_id", "child_id", name="uq_notification_delivery_child_scope"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    delivery_id = Column(
        String(36),
        ForeignKey("notification_deliveries.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    child_id = Column(
        String(36), ForeignKey("children.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
