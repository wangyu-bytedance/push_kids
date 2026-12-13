"""Typed educational content and observed evidence. EDU-CONTRACTS-02."""

from __future__ import annotations

import re
from typing import Annotated, Literal, Self, TypeAlias, TypeVar

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

_UNSAFE_TEXT = re.compile(
    r"[\x00-\x09\x0b-\x1f\x7f-\x9f]|"
    r"(?<![a-z0-9_])(?:https?|ftp|javascript|vbscript|data|file)\s*:|(?<!:)//[^\s/]",
    re.IGNORECASE,
)
# Match element syntax, not everything between two comparison operators.
# A quoted attribute is a single token even if it contains angle brackets.
_TAG_NAME = re.compile(r"<[A-Za-z][A-Za-z0-9_.:-]*")
_ATTRIBUTE = re.compile(
    r"""(?:[\w:.-]+\s*=\s*("[^"]*"|'[^']*'|[^\s"'=<>]+)|([A-Za-z_:][\w:.-]*))"""
)
_MARKUP_CONTROL = re.compile(r"<\s*[/!?]")
_LEFT_SYMBOL = re.compile(r"(?:(?<![A-Za-z_])(?:[a-z]|[A-Z]+)|\d|[\u3400-\u9fff)\]）])\s*$")
_RIGHT_SYMBOL = re.compile(
    r"=?\s*[+−-]?(?:(?:[a-z]|[A-Z]+)(?![A-Za-z_])|\.?\d|[\u3400-\u9fff(\[（])"
)
_LEFT_LABEL = re.compile(r"(?<![A-Za-z_])[A-Z]+\s*$")
_RIGHT_LABEL = re.compile(r"=?\s*[A-Z]+(?![A-Za-z_])")
_LEFT_TERM = re.compile(r"[\w)\]）]\s*$")
_RIGHT_TERM = re.compile(r"=?\s*[+−-]?(?:\w|\.\d|[(\[（])")


def _plain_relation(text: str, name: re.Match[str], end: int, words: list[str]) -> bool:
    if not words:
        # Bare inline element or a comparison chain of symbols / geometric labels.
        symbol = name[0][1:]
        if len(symbol) == 1:
            left, right = _LEFT_SYMBOL, _RIGHT_SYMBOL
        elif symbol.isalpha() and symbol.isupper():
            left, right = _LEFT_LABEL, _RIGHT_LABEL
        else:
            return False
    else:
        # Two relations separated by an unassigned connective and another term.
        # Their operands may be named quantities, not just single-letter symbols.
        if len(words) != 2 or not words[0].isalpha() or not words[1].isidentifier():
            return False
        left, right = _LEFT_TERM, _RIGHT_TERM
    return bool(left.search(text, 0, name.start()) and right.match(text, end + 1))


def _is_element(text: str, start: re.Match[str]) -> bool:
    pos = start.end()
    words: list[str] = []
    assigned = False
    while pos < len(text):
        if text.startswith("/>", pos):
            return True
        if text[pos] == ">":
            # An assignment alone does not complete a tag. Wait for the
            # terminator outside quoted values before deciding the overlap.
            return assigned or not _plain_relation(text, start, pos, words)
        if not (text[pos].isspace() or text[pos] == "/"):
            return False
        pos += 1
        while pos < len(text) and text[pos].isspace():
            pos += 1
        if text.startswith((">", "/>"), pos):
            continue
        attr = _ATTRIBUTE.match(text, pos)
        if not attr:
            return False
        if attr[1] is not None:
            assigned = True
        else:
            words.append(attr[2])
        pos = attr.end()
    return False


def validate_plain_text(value: str) -> str:
    """Validate plain text without interpreting or rewriting the expression."""
    if (
        _UNSAFE_TEXT.search(value)
        or _MARKUP_CONTROL.search(value)
        or any(_is_element(value, tag) for tag in _TAG_NAME.finditer(value))
    ):
        raise ValueError("invalid content text")
    return value


class KnowledgeValue(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, frozen=True, allow_inf_nan=False, hide_input_in_errors=True
    )

    @field_validator("*")
    @classmethod
    def safe_text(cls, value: object) -> object:
        for item in value if isinstance(value, list) else (value,):
            if isinstance(item, str):
                validate_plain_text(item)
        return value


def strict_number(value: object) -> int:
    if type(value) is not int:
        raise ValueError("integer required")
    return value


def strict_true(value: object) -> bool:
    if value is not True:
        raise ValueError("explicit confirmation required")
    return True


_Item = TypeVar("_Item")


def unique_items(items: list[_Item]) -> list[_Item]:
    seen: set[object] = set()
    for item in items:
        key = item.model_dump_json() if isinstance(item, BaseModel) else item
        if key in seen:
            raise ValueError("duplicate item")
        seen.add(key)
    return items


Id: TypeAlias = Annotated[str, Field(max_length=36, min_length=1, pattern="^[A-Za-z0-9._:-]+$")]

Digest: TypeAlias = Annotated[str, Field(pattern="^[a-f0-9]{64}$")]

Cursor: TypeAlias = Annotated[str, Field(max_length=1500, min_length=1, pattern="\\S")]

Issue: TypeAlias = Literal[
    "missing_material",
    "unreadable",
    "no_learning_target",
    "needs_split",
    "subject_ambiguous",
    "lookup_unavailable",
    "lookup_budget_exhausted",
    "no_reference_match",
    "invalid_evidence",
    "ambiguous",
    "unsupported_scope",
    "provider_timeout",
    "invalid_result",
    "budget_exhausted",
    "stale_revision",
    "selection_conflict",
    "consent_required",
    "duplicate_event",
    "capability_unavailable",
    "wrong_edition",
    "scope_conflict",
    "incomplete_pages",
    "source_changed",
    "chapter_missing",
    "conflicting_marks",
    "answer_uncertain",
    "process_conflict",
    "legacy_unknown",
    "unmatched",
    "not_checked",
    "incorrect",
    "verified_correct",
    "parent_decision",
    "missing_subject",
    "unanswered",
    "uncertain",
    "multiple_answers",
    "unreadable_content",
    "teacher_conflict",
    "unmarked",
    "service_failure",
    "needs_selection",
]

Kind: TypeAlias = Literal["hanzi", "word", "poem", "sentence", "math", "general"]


class Point(KnowledgeValue):
    code: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")]
    name: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]
    rule: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    source_ids: Annotated[
        list[Id], Field(max_length=20, min_length=1), AfterValidator(unique_items)
    ]
    support_group: Id


class Hanzi(KnowledgeValue):
    kind: Literal["hanzi"]
    template_version: Annotated[Literal[1], BeforeValidator(strict_number)]
    character: Annotated[str, Field(max_length=1, min_length=1, pattern="^[\\u3400-\\u9fff]$")]
    pinyin: Annotated[
        list[Annotated[str, Field(max_length=40, min_length=1, pattern="\\S")]],
        Field(max_length=10),
    ]
    radical: Annotated[str, Field(max_length=8, min_length=1, pattern="\\S")] | None
    words: Annotated[
        list[Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")]],
        Field(max_length=20),
    ]
    observed_actions: Annotated[
        list[Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")]],
        Field(max_length=20),
    ]
    confusable_source_ids: Annotated[list[Id], Field(max_length=20), AfterValidator(unique_items)]


class Word(KnowledgeValue):
    kind: Literal["word"]
    template_version: Annotated[Literal[1], BeforeValidator(strict_number)]
    lemma: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]
    sense: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")] | None
    part_of_speech: Annotated[str, Field(max_length=40, min_length=1, pattern="\\S")] | None
    pronunciation: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")] | None
    collocations: Annotated[
        list[Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]],
        Field(max_length=20),
    ]
    example: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")] | None
    translation: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")] | None
    unit: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")] | None
    theme: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")] | None
    order: Annotated[int, Field(ge=1, le=2147483647)] | None
    language: Literal["en", "zh"]
    proper_name: bool | None


class PoemLine(KnowledgeValue):
    line_no: Annotated[int, Field(ge=1, le=2147483647)]
    text: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    source_ids: Annotated[
        list[Id], Field(max_length=20, min_length=1), AfterValidator(unique_items)
    ]


class Poem(KnowledgeValue):
    kind: Literal["poem"]
    template_version: Annotated[Literal[1], BeforeValidator(strict_number)]
    title: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]
    author: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")] | None
    text_version: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")] | None
    lines: Annotated[list[PoemLine], Field(max_length=80)]
    excerpt: bool | None
    work_part: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")] | None

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if any(
            right.line_no != left.line_no + 1
            for left, right in zip(self.lines, self.lines[1:], strict=False)
        ):
            raise ValueError("noncontiguous poem lines")
        return self


class SentenceSegment(KnowledgeValue):
    text: Annotated[str, Field(max_length=300, min_length=1)]
    role: Literal["fixed", "slot", "punctuation", "space"]


class Sentence(KnowledgeValue):
    kind: Literal["sentence"]
    template_version: Annotated[Literal[1], BeforeValidator(strict_number)]
    language: Literal["zh", "en"]
    function: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]
    canonical_pattern: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    conditions: Annotated[
        list[Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]],
        Field(max_length=20),
    ]
    sentence: Annotated[str, Field(max_length=1000, min_length=1, pattern="\\S")] | None
    segments: Annotated[list[SentenceSegment], Field(max_length=80)]
    examples: Annotated[
        list[Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]],
        Field(max_length=20),
    ]
    translation: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")] | None

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if self.sentence is None:
            if self.segments:
                raise ValueError("unverified sentence cannot have segments")
        elif "".join(segment.text for segment in self.segments) != self.sentence:
            raise ValueError("segments must reproduce the verified sentence")
        if any((segment.role == "space") != segment.text.isspace() for segment in self.segments):
            raise ValueError("explicit space segment required")
        return self


class Math(KnowledgeValue):
    kind: Literal["math"]
    template_version: Annotated[Literal[1], BeforeValidator(strict_number)]
    problem_family: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]
    objects: Annotated[
        list[Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]],
        Field(max_length=20),
    ]
    relations: Annotated[
        list[Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]],
        Field(max_length=20),
    ]
    conditions: Annotated[
        list[Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]],
        Field(max_length=20),
    ]
    representation: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")] | None
    method_steps: Annotated[
        list[Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]],
        Field(max_length=20),
    ]
    diagram_source_ids: Annotated[list[Id], Field(max_length=20), AfterValidator(unique_items)]
    visible_edges: Annotated[
        list[Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")]],
        Field(max_length=20),
    ]
    unknown_edges: Annotated[
        list[Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")]],
        Field(max_length=20),
    ]


class General(KnowledgeValue):
    kind: Literal["general"]
    template_version: Annotated[Literal[1], BeforeValidator(strict_number)]
    title: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]
    goal: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    boundary: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    rule: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")] | None
    examples: Annotated[
        list[Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]],
        Field(max_length=20),
    ]


Content: TypeAlias = Hanzi | Word | Poem | Sentence | Math | General


class SummaryFallback(KnowledgeValue):
    kind: Literal["summary_only"]
    summary: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")] | None


class ContentView(KnowledgeValue):
    content_id: Id
    content: Hanzi | Word | Poem | Sentence | Math | General | SummaryFallback
    observed_points: Annotated[list[Point], Field(max_length=20)]
    read_only: bool
    issue: Issue | None
    content_revision: Annotated[int, Field(ge=1, le=2147483647)]
    unknown_fields: Annotated[
        list[Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")]],
        Field(max_length=20),
        AfterValidator(unique_items),
    ]
    unasked_fields: Annotated[
        list[Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")]],
        Field(max_length=20),
        AfterValidator(unique_items),
    ]
    part: Annotated[int, Field(ge=1, le=80)]
    part_count: Annotated[int, Field(ge=1, le=80)]

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if self.part > self.part_count or set(self.unknown_fields).intersection(
            self.unasked_fields
        ):
            raise ValueError("invalid content page or missing-field set")
        if isinstance(self.content, SummaryFallback) and not self.read_only:
            raise ValueError("unknown templates are read-only")
        if len(self.model_dump_json().encode()) > 48 * 1024:
            raise ValueError("content requires another part")
        return self


class TargetProposal(KnowledgeValue):
    batch_id: Id
    revision: Annotated[int, Field(ge=1, le=2147483647)]
    target_id: Id
    question_ids: Annotated[
        list[Id], Field(max_length=100, min_length=1), AfterValidator(unique_items)
    ]
    subject_id: Id
    kind: Kind
    object: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]
    action: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]
    conditions: Annotated[
        list[Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]],
        Field(max_length=20),
    ]
    goal: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    boundary: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    focus: Annotated[list[Point], Field(max_length=20)]
    source_ids: Annotated[
        list[Id], Field(max_length=20, min_length=1), AfterValidator(unique_items)
    ]
    content_id: Id

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if any(not set(point.source_ids).issubset(self.source_ids) for point in self.focus):
            raise ValueError("point outside target evidence")
        return self


class DefinitionKey(KnowledgeValue):
    kind: Kind
    signature_version: Annotated[int, Field(ge=1, le=2)]
    semantic_key: Digest
    canonical_id: Id | None
