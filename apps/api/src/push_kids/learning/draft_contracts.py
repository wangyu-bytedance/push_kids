"""Editable values only. No consent, inference metadata, URLs or trusted identities."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from push_kids.learning.schemas import CurriculumEdit, CurriculumRemoval

Revision = Annotated[int, Field(ge=0, le=2_147_483_647)]
Source = Annotated[str, Field(pattern="^[0-9a-f]{64}$")]
Index = Annotated[int, Field(ge=0, lt=20)]
Id = Annotated[str, Field(min_length=1, max_length=36)]


class Edit(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class PointEdit(Edit):
    original_index: Index | None = None
    unlink: bool = False
    name: str = Field("", max_length=120)
    category: str = Field("", max_length=50)
    review_method: str = Field("", max_length=60)
    estimated_minutes: int = Field(3, ge=1, le=20)
    subject_name: str = Field("", max_length=40)


class LegacyEdits(Edit):
    mode: Literal["legacy"]
    summary: str = Field(max_length=500)
    source: str = Field(max_length=40)
    points: list[PointEdit] = Field(max_length=20)
    todo_indexes: list[Index] = Field(max_length=20)
    curriculum_changes: list[
        Annotated[CurriculumEdit | CurriculumRemoval, Field(discriminator="action")]
    ] = Field(default_factory=list, max_length=20)


class SupplementEdit(Edit):
    kind: Literal["hanzi", "word", "sentence", "math", "concept"]
    name: str = Field("", max_length=120)
    object: str = Field("", max_length=120)
    sense: str = Field("", max_length=120)
    goal: str = Field("", max_length=300)
    focus: str = Field("", max_length=300)
    boundary: str = Field("", max_length=300)
    evidence: str = Field("", max_length=300)
    independent_from: str = Field("", max_length=300)


class SlotEdit(Edit):
    slot_id: Id
    subject_id: Id | None = None
    candidate_id: str | None = Field(None, min_length=1, max_length=120)
    form: SupplementEdit | None = None


class PendingEdits(Edit):
    mode: Literal["pending"]
    edits: list[SlotEdit] = Field(max_length=20)
    active_slot_id: Id | None = None
    manual_text: str | None = Field(None, max_length=120)
    manual_subject_id: Id | None = None
    manual_hanzi: bool = False


Content = Annotated[LegacyEdits | PendingEdits, Field(discriminator="mode")]


class SaveDraft(Edit):
    source_version: Source
    expected_draft_revision: Revision
    content: Content

    @model_validator(mode="after")
    def check_size(self):
        if len(self.content.model_dump_json().encode()) > 48 * 1024:
            raise ValueError("本次草稿超过容量，请分批保留")
        return self


class DraftView(Edit):
    source_version: Source
    draft_revision: Revision
    content: Content | None


class DiscardDraft(Edit):
    draft_revision: Revision | None = None
    expected_input_revision: Revision | None = None
    resolution_id: Id | None = None
