"""Bounded, transport-independent worksheet generation contracts."""

from __future__ import annotations

from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field


class WorksheetInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    alias: str = Field(pattern=r"^[a-z][a-z0-9_]{0,15}$")
    subject: str = Field(min_length=1, max_length=40)
    knowledge_title: str = Field(min_length=1, max_length=240)
    review_action: str = Field(default="", max_length=240)


class WorksheetSource(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=120)
    url: str = Field(min_length=1, max_length=2048)
    domain: str = Field(min_length=1, max_length=253)


class WorksheetQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    alias: str = Field(pattern=r"^[a-z][a-z0-9_]{0,15}$")
    question_type: Literal["calculation", "fill_blank", "short_answer", "oral"]
    prompt: str = Field(min_length=1, max_length=240)
    answer: str = Field(min_length=1, max_length=120)
    explanation: str = Field(min_length=1, max_length=240)
    source: WorksheetSource | None = None


class WorksheetGeneration(BaseModel):
    model_config = ConfigDict(extra="forbid")

    questions: tuple[WorksheetQuestion, ...] = Field(min_length=1, max_length=6)
    search_status: Literal["used", "no_reference", "unavailable", "not_requested"]
    search_calls: int = Field(ge=0, le=1)
    generation_calls: int = Field(ge=1, le=1)


class WorksheetGenerationError(Exception):
    """Safe failure category for worker retry decisions."""

    def __init__(self, reason: str, *, retryable: bool):
        self.reason = reason
        self.retryable = retryable
        super().__init__(reason)


class WorksheetProvider(Protocol):
    async def generate(
        self,
        inputs: tuple[WorksheetInput, ...],
        grade: str | None,
        *,
        search_enabled: bool,
        known_names: tuple[str, ...] = (),
        deadline: float | None = None,
    ) -> WorksheetGeneration: ...
