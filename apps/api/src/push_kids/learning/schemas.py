from __future__ import annotations

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from push_kids.agent_processing.contracts import AnalysisProposal
from push_kids.agent_processing.curriculum_contracts import CURRICULUM_MAX_NOTES, CurriculumNote
from push_kids.agent_processing.presentation import DisplayGroup
from push_kids.knowledge.textbook_definitions import PrivateDefinitionSuggestion


class SubjectGroupView(BaseModel):
    """How the draft splits across the child's configured subjects."""

    subject_id: str | None = None
    subject_name: str
    # False means the name is not in the child's catalogue yet and needs a parent decision.
    listed: bool
    knowledge_indexes: list[int] = Field(default_factory=list)
    knowledge_names: list[str] = Field(default_factory=list)


class IntakeOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")
    intake_mode: Literal["learning"] = "learning"
    save_mode: Literal["manual_confirm", "auto"] = "manual_confirm"
    save_intent: bool = Field(False, strict=True)
    input_revision: int | None = Field(None, ge=1, le=1)
    curriculum_context: (
        dict[
            Literal[
                "publisher",
                "edition",
                "grade",
                "volume",
                "term",
                "starting_grade",
                "subject_id",
                "subject_name",
            ],
            Annotated[str, Field(min_length=1, max_length=80)],
        ]
        | None
    ) = None
    record_another_event: bool = Field(False, strict=True)

    @model_validator(mode="after")
    def check_authorization(self):
        if (self.save_mode == "auto") != self.save_intent:
            raise ValueError("请明确选择本批识别并保存")
        if self.save_mode == "auto" and self.input_revision != 1:
            raise ValueError("请确认当前输入版本")
        return self


class SubmissionCreate(IntakeOptions):
    child_id: str
    occurred_at: datetime
    input_text: str = Field(min_length=1, max_length=4000)
    source: str = Field(default="manual", max_length=30)


class PhotoDraftCreate(IntakeOptions):
    expected_media_count: int | None = Field(None, ge=1, le=9)
    child_id: str
    occurred_at: datetime
    input_text: str | None = Field(default=None, max_length=4000)


class MediaUploadTicketRequest(BaseModel):
    submission_id: str
    content_type: Literal["image/jpeg", "image/png", "image/webp"]
    byte_size: int = Field(gt=0)


class MediaUploadTicket(BaseModel):
    ticket_id: str
    cloud_path: str
    expires_at: datetime


class MediaClaimRequest(BaseModel):
    ticket_id: str
    file_id: str = Field(min_length=12, max_length=700)


class ManualLearning(BaseModel):
    kind: Literal["hanzi"] | None = None
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    child_id: str = Field(min_length=1, max_length=36)
    subject_id: str = Field(min_length=1, max_length=36)
    occurred_at: datetime
    input_text: str = Field(min_length=1, max_length=120)
    record_another_event: bool = Field(False, strict=True)


class Correction(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    commit_id: str = Field(min_length=1, max_length=36)
    note: str | None = Field(None, min_length=1, max_length=300)
    occurred_at: datetime | None = None
    knowledge_item_id: str | None = None
    subject_id: str | None = None


class ResolutionCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")
    draft_revision: int | None = Field(
        None, ge=0, strict=True, exclude_if=lambda value: value is None
    )
    expected_input_revision: int = Field(ge=1)
    resolution_id: str = Field(min_length=1, max_length=36)


class ManualReplacement(ResolutionCommand):
    kind: Literal["hanzi"] | None = None
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    subject_id: str = Field(min_length=1, max_length=36)
    input_text: str = Field(min_length=1, max_length=120)


class TextbookConfirmation(PrivateDefinitionSuggestion):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    independent_from: str | None = Field(None, min_length=1, max_length=300)
    confirmed: bool = Field(strict=True)

    @model_validator(mode="after")
    def explicit_consent(self):
        if not self.confirmed:
            raise ValueError("请确认本次新增知识")
        return self


class ResolveSelection(ResolutionCommand):
    subject_id: str | None = Field(None, max_length=36)
    slot_id: str = Field(min_length=1, max_length=36)
    candidate_id: str | None = Field(None, min_length=1, max_length=120)
    supplement: PrivateSupplement | None = None
    textbook_confirmation: TextbookConfirmation | None = Field(
        None, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def one_selection(self):
        if (
            sum(
                v is not None
                for v in (self.candidate_id, self.supplement, self.textbook_confirmation)
            )
            != 1
        ):
            raise ValueError("请选择一个候选或明确补充")
        return self


class PrivateSupplement(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=120)
    kind: Literal["hanzi", "word", "sentence", "math", "concept"]
    structured_identity: dict[
        Annotated[str, Field(min_length=1, max_length=40)],
        Annotated[str, Field(min_length=1, max_length=120)],
    ] = Field(min_length=1, max_length=8)
    evidence: str = Field(min_length=1, max_length=200)
    independent_from: str = Field(min_length=1, max_length=300)
    confirmed: Literal[True]


class SubmissionView(BaseModel):
    save_mode: str = "manual_confirm"
    input_revision: int | None = None
    resolution_id: str | None = None
    processing_phase: str | None = None
    save_state: str | None = None
    saved_count: int = 0
    unresolved_count: int = 0
    remaining_count: int = 0
    commit_receipts: list[dict] = Field(default_factory=list, max_length=20)
    resolutions: list[dict] = Field(default_factory=list, max_length=20)
    available_actions: list[str] = Field(default_factory=list)
    receipt_count: int = 0
    cancelled_count: int = 0
    correction_count: int = 0
    corrections: list[dict] = Field(default_factory=list, max_length=20)
    expected_media_count: int = 0
    new_count: int = 0
    reused_count: int = 0
    model_config = ConfigDict(from_attributes=True)
    id: str
    child_id: str
    occurred_at: datetime
    input_text: str | None
    source: str
    state: str
    proposal: AnalysisProposal | None = None
    display_groups: list[DisplayGroup] = Field(default_factory=list, max_length=7)
    # Deterministic split of the draft against the child's configured subjects.
    subject_groups: list[SubjectGroupView] = Field(default_factory=list, max_length=6)
    # True when the model merged several subjects, guessed a subject, or named an unlisted one.
    subject_review_needed: bool = False
    error_code: str | None
    error_message: str | None
    media_count: int = 0
    can_finalize_upload: bool = False
    awaiting_upload: bool = False
    upload_batch_key: str | None = None
    created_at: datetime
    updated_at: datetime


class SubmissionDetailView(SubmissionView):
    edit_draft_source: str | None = None
    review_materials_enabled: bool = False
    curriculum_notes: list[CurriculumNote] = Field(
        default_factory=list, max_length=CURRICULUM_MAX_NOTES
    )


class CurriculumChange(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: str = Field(min_length=1, max_length=40)


class CurriculumEdit(CurriculumChange):
    action: Literal["edit"]
    summary: str = Field(max_length=120)
    extension: str = Field(max_length=200)
    prompt: str = Field(max_length=75)


class CurriculumRemoval(CurriculumChange):
    action: Literal["remove"]


class ConfirmGroup(BaseModel):
    """One subject worth of a confirmation; a batch spanning subjects sends several."""

    subject_id: str | None = None
    subject_name: str = Field(min_length=1, max_length=40)
    # A parent must answer "add this subject?" before a name outside the catalogue is created.
    create_subject: bool = False
    # Defaults to the batch summary when the parent did not write a per-subject one.
    summary: str | None = Field(default=None, max_length=500)
    # Positions inside `ConfirmSubmission.proposal.knowledge_points` that belong to this subject.
    knowledge_indexes: list[int] = Field(min_length=1, max_length=20)


class ConfirmSubmission(BaseModel):
    draft_revision: int | None = Field(
        None, ge=0, strict=True, exclude_if=lambda value: value is None
    )
    manual_entry: bool = False
    subject_id: str | None = None
    create_subject: bool = False
    proposal: AnalysisProposal
    # When present this is authoritative for the records to create; `proposal` still carries the
    # batch-level Todo matches and source so older clients keep working unchanged.
    groups: list[ConfirmGroup] | None = Field(default=None, max_length=6)
    curriculum_changes: list[
        Annotated[CurriculumEdit | CurriculumRemoval, Field(discriminator="action")]
    ] = Field(default_factory=list, max_length=CURRICULUM_MAX_NOTES)


class ConfirmedRecord(BaseModel):
    record_id: str
    subject_id: str
    subject_name: str
    knowledge_item_ids: list[str]
    review_item_ids: list[str]


class UpdatedReview(BaseModel):
    review_id: str
    step: int
    due_date: date
    active: bool


class ConfirmationResult(BaseModel):
    record_id: str | None = None
    subject_id: str | None = None
    knowledge_item_ids: list[str]
    review_item_ids: list[str]
    records: list[ConfirmedRecord] = Field(default_factory=list)
    updated_reviews: list[UpdatedReview] = Field(default_factory=list)
    saved_count: int | None = None
    remaining_count: int | None = None
    unresolved_count: int | None = None
    save_state: str | None = None
    receipt_count: int = 0
    commit_receipts: list[dict] = Field(default_factory=list, max_length=20)


class FeedbackRequest(BaseModel):
    action: Literal["complete", "reinforce", "partial", "defer"]
