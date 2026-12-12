"""Only the parent can designate work or record a reason."""

from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from push_kids.platform.time import utcnow


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)


class Dated(Command):
    occurred_at: AwareDatetime

    @model_validator(mode="after")
    def occurred(self):
        if self.occurred_at > utcnow():
            raise ValueError("请选择已发生的时间")
        return self


class ParentEntry(Dated):
    subject_id: str = Field(min_length=1, max_length=36)
    question: str = Field(min_length=1, max_length=8000)
    answer: str | None = Field(None, max_length=4000)
    reference_answer: str | None = Field(None, max_length=4000)
    reason: str | None = Field(None, max_length=2000)
    note: str | None = Field(None, max_length=2000)
    confirmed_wrong: bool = Field(strict=True)
    record_another_event: bool = Field(False, strict=True)

    @model_validator(mode="after")
    def designated(self):
        if not self.confirmed_wrong:
            raise ValueError("请确认这道题由家长指定")
        return self


class Edit(Command):
    expected_revision: int = Field(ge=1)
    question: str | None = Field(None, min_length=1, max_length=8000)
    note: str | None = Field(None, max_length=2000)
    answer: str | None = Field(None, max_length=4000)
    reference_answer: str | None = Field(None, max_length=4000)
    reason: str | None = Field(None, max_length=2000)
    state: Literal["pending", "organized"] | None = None
    evidence: list[Annotated[str, Field(min_length=1, max_length=120)]] | None = Field(
        None, max_length=20
    )


class Learn(Dated):
    confirmed: bool = Field(strict=True)
    expected_revision: int = Field(ge=1)
    attempt_id: str = Field(min_length=1, max_length=36)
    concept_ids: list[Annotated[str, Field(min_length=1, max_length=36)]] = Field(
        min_length=1, max_length=20
    )


class Draft(Dated):
    subject_id: str = Field(min_length=1, max_length=36)
    expected_media_count: int = Field(ge=1, le=9)


class Region(Command):
    media_id: str = Field(min_length=1, max_length=36)
    item: str = Field(min_length=1, max_length=16, pattern=r"^[0-9A-Za-z.-]+$")
    box: tuple[float, float, float, float]

    @model_validator(mode="after")
    def normalized(self):
        x, y, w, h = self.box
        if min(x, y) < 0 or min(w, h) <= 0 or x + w > 1 or y + h > 1:
            raise ValueError("选区超出题图")
        return self


class Selection(Command):
    input_revision: int = Field(ge=1)
    mode: Literal["marked", "regions", "numbers", "all", "manual", "assisted"]
    regions: list[Region] = Field(default_factory=list, max_length=20)
    numbers: list[
        Annotated[str, Field(min_length=1, max_length=16, pattern=r"^[0-9A-Za-z.-]+$")]
    ] = Field(default_factory=list, max_length=20)
    confirmed_all: bool = Field(False, strict=True)
    record_another_event: bool = Field(False, strict=True)
    manual_question: str | None = Field(None, max_length=8000)
    manual_note: str | None = Field(None, max_length=2000)
    manual_answer: str | None = Field(None, max_length=4000)

    @model_validator(mode="after")
    def selection(self):
        if (self.mode == "regions") != bool(self.regions) or (self.mode == "numbers") != bool(
            self.numbers
        ):
            raise ValueError("请指定错题范围")
        if (self.mode in ("all", "manual")) != self.confirmed_all:
            raise ValueError("请确认所选范围")
        if self.mode != "manual" and (
            self.manual_question or self.manual_answer or self.manual_note
        ):
            raise ValueError("不能混合识别和手动录入")
        if len(set(self.numbers)) != len(self.numbers):
            raise ValueError("题号不能重复")
        return self


class Decision(Command):
    expected_revision: int = Field(ge=1)
    item_id: str = Field(min_length=1, max_length=64, pattern=r"^[0-9a-f]+$")
    decision: Literal["wrong", "correct"]
