"""Validated public excerpts and per-target explanations from curriculum research."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

CurriculumStatus = Literal["textbook", "grade_reference", "general_reference", "unverified"]
CURRICULUM_KEY = "_curriculum_notes"
CURRICULUM_MAX_NOTES = 20
CURRICULUM_MAX_BYTES = 16 * 1024
_SUBMISSION_TEXT_MAX_BYTES = 65_535  # Existing MySQL 5.7 TEXT column.
_CONFIRMED_NOTE_ID_RESERVE = 72  # Up to two confirmed UUIDs and a cleared draft index.


class CurriculumSource(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    title: str = Field(min_length=1, max_length=64)
    url: str = Field(min_length=10, max_length=512)
    kind: Literal["textbook", "reference"]
    support: Literal["summary", "extension", "both"] = "both"
    book: str | None = Field(default=None, max_length=64)
    edition: str | None = Field(default=None, max_length=40)
    volume: str | None = Field(default=None, max_length=40)
    unit: str | None = Field(default=None, max_length=80)

    @field_validator("url")
    @classmethod
    def valid_https_link(cls, value: str) -> str:
        if any(char.isspace() or ord(char) < 32 for char in value) or "\\" in value:
            raise ValueError("invalid curriculum source link")
        url = urlsplit(value)
        if url.scheme != "https" or not url.hostname or url.username or url.password:
            raise ValueError("invalid curriculum source link")
        return value


class CurriculumContent(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

    status: CurriculumStatus
    summary: str = Field(default="", max_length=120)
    extension: str = Field(default="", max_length=200)
    prompt: str = Field(default="", max_length=75)
    sources: list[CurriculumSource] = Field(default_factory=list, max_length=2)

    @model_validator(mode="after")
    def source_level(self) -> CurriculumContent:
        if self.status == "unverified":
            if self.sources or self.summary or self.extension or self.prompt:
                raise ValueError("unverified curriculum cannot include notes or sources")
        elif not self.sources or (
            (self.status == "textbook") != any(source.kind == "textbook" for source in self.sources)
        ):
            raise ValueError("curriculum status and sources disagree")
        return self


@dataclass(frozen=True)
class CurriculumAlignment:
    content: CurriculumContent
    canonical_name: str | None = None
    textbook_hint: dict[str, Any] | None = None


class CurriculumNote(CurriculumContent):
    """One display note with the identity of its current draft or confirmed occurrence."""

    id: str = Field(min_length=1, max_length=40)
    edited: bool = False
    knowledge_index: int | None = Field(default=None, ge=0, lt=CURRICULUM_MAX_NOTES)
    record_id: str | None = Field(default=None, max_length=36)
    knowledge_id: str | None = Field(default=None, max_length=36)
    review_id: str | None = Field(default=None, max_length=36)
    name: str = Field(min_length=1, max_length=120)
    subject_name: str = Field(min_length=1, max_length=40)


def _note_bytes(note: CurriculumNote, *, reserve_confirmation: bool) -> int:
    provisional = note.knowledge_index is not None or (
        note.review_id is None and note.record_id is None
    )
    reserve = _CONFIRMED_NOTE_ID_RESERVE if reserve_confirmation and provisional else 0
    return len(note.model_dump_json().encode("utf-8")) + reserve


def curriculum_note_bytes(
    notes: list[CurriculumNote], *, reserve_confirmation: bool = False
) -> int:
    return 2 + sum(
        _note_bytes(note, reserve_confirmation=reserve_confirmation) + 1 for note in notes
    )


def curriculum_snapshot_json(proposal: dict[str, Any], notes: list[CurriculumNote]) -> str:
    """Keep only notes that fit beside the proposal, reserving space for confirmed IDs."""
    if not notes:
        return json.dumps(proposal, ensure_ascii=False)
    base = json.dumps(proposal, ensure_ascii=False, separators=(",", ":"))
    remaining = _SUBMISSION_TEXT_MAX_BYTES - len(base.encode("utf-8"))
    remaining -= len(CURRICULUM_KEY) + 6  # New key, comma, colon and list brackets.
    selected: list[CurriculumNote] = []
    for note in notes:
        size = _note_bytes(note, reserve_confirmation=True) + bool(selected)
        if size <= remaining:
            selected.append(note)
            remaining -= size
        elif note.edited:
            raise ValueError("这次记录的说明超过保存容量，请精简后重试")
    additions = {CURRICULUM_KEY: [note.model_dump(mode="json") for note in selected]}
    return json.dumps(
        proposal | additions if selected else proposal,
        ensure_ascii=False,
        separators=(",", ":"),
    )
