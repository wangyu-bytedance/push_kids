"""Strict transcription and worker-owned evidence contracts."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ExtractedItem(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    number: str = Field(min_length=1, max_length=16, pattern=r"^[0-9A-Za-z.-]+$")
    pages: list[int] = Field(min_length=1, max_length=9)
    stem: str | None = Field(max_length=8000)
    diagram: str | None = Field(max_length=2000)
    answer: str | None = Field(max_length=4000)
    reference_answer: str | None = Field(max_length=4000)
    mark: Literal["×", "✗", "错误", "错"] | None
    complete: bool = Field(strict=True)


class ExtractedSheet(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[ExtractedItem] = Field(max_length=20)
    more: bool = Field(strict=True)


class AssistedItem(ExtractedItem):
    """A server decision. Model responses never supply these fields."""

    verdict: Literal[
        "wrong", "correct", "uncertain", "marked_wrong", "marked_correct", "incomplete"
    ]
    reason: Literal["unavailable"] | None = None
    expected: str | None = Field(None, max_length=500)
    explanation: str | None = Field(None, max_length=500)


class AssistedSheet(ExtractedSheet):
    items: list[AssistedItem] = Field(max_length=20)  # type: ignore[assignment]


class Reading(ExtractedItem):
    teacher: Literal["none", "wrong", "correct", "conflict"]
    legible: bool


class Readings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[Reading] = Field(max_length=20)
    more: bool


class Solution(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    number: str = Field(min_length=1, max_length=16)
    expected: str | None = Field(max_length=500)
    unique: bool


class Solutions(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[Solution] = Field(max_length=20)


class Comparison(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    number: str = Field(min_length=1, max_length=16)
    pages: list[int] = Field(min_length=1, max_length=9)
    stem: str = Field(max_length=8000)
    answer: str | None = Field(max_length=4000)
    expected: str | None = Field(max_length=500)
    explanation: str | None = Field(max_length=500)
    verified: bool
    comparison: Literal["correct", "wrong", "uncertain"]


class Comparisons(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[Comparison] = Field(max_length=20)
