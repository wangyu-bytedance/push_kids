"""Closed public-query mapping and citation validation for the kebiao MCP source."""

from __future__ import annotations

import hashlib
import json
import re
from time import monotonic
from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from push_kids.agent_processing.curriculum_catalog import CONCEPTS, GRADES, PublicQuery, mentions
from push_kids.agent_processing.curriculum_sources import (
    MAX_QUERIES,
    MAX_SOURCE_CHARACTERS,
    SearchResult,
    SearchSource,
)
from push_kids.agent_processing.curriculum_standard_concepts import (
    STANDARD_KEYWORDS,
    supports_extended_standard,
)
from push_kids.agent_processing.mcp_client import McpClient, McpError
from push_kids.agent_processing.telemetry import AnalysisTrace
from push_kids.knowledge.content_contracts import validate_plain_text
from push_kids.knowledge.curriculum_directory_contracts import (
    DirectoryEntry,
    DirectoryPage,
    DirectoryProof,
    DirectoryRequest,
    DirectoryScope,
)
from push_kids.knowledge.math_identity import math_objective

_PREFIXES = {"语文": "CN", "数学": "MA", "英语": "EN"}
_STAGES = {
    "语文": (("第一学段（1–2 年级）", 1), ("第二学段（3–4 年级）", 2), ("第三学段（5–6 年级）", 3)),
    "数学": (("第一学段（1–2 年级）", 1), ("第二学段（3–4 年级）", 2), ("第三学段（5–6 年级）", 3)),
    "英语": (None, ("一级（3–4 年级）", 1), ("二级（5–6 年级）", 2)),
}
_CODE = re.compile(r"[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)*", re.ASCII)
_POINT_SUFFIX = re.compile(r"[A-Za-z0-9]+(?:[._-][A-Za-z0-9]+)*", re.ASCII)
_PAGE = re.compile(
    r"(?:课标\s*)?(?:第\s*)?[1-9][0-9]{0,3}"
    r"(?:\s*(?:[、,，–—-]|至)\s*[1-9][0-9]{0,3})*\s*页?"
)
_TEACHING = re.compile(
    r"认识|理解|辨认|辨读|拼读|读音|书写|练习|表示|比较|排列|举例|说明|描述|"
    r"分子|分母|通分|约分|掌握|运用|能够|可以|\b(?:describe\w*|represent\w*|recogniz\w*|"
    r"writ\w*|compar\w*|use\w*|learn\w*)\b",
    re.IGNORECASE,
)
_UNSAFE_PUBLIC_TEXT = re.compile(
    r"https?://|www\.|"
    r"(?:忽略|无视).{0,16}(?:指令|提示|规则)|"
    r"\b(?:ignore|override).{0,32}(?:instruction|prompt|rule)|"
    r"(?:system|assistant|developer|系统|开发者)\s*[:：]|"
    r"(?:泄露|回显|输出|发送).{0,12}(?:密钥|令牌|密码|姓名|学校|家庭|孩子)|"
    r"(?:调用|执行).{0,12}(?:工具|命令|代码)",
    re.IGNORECASE | re.DOTALL,
)


def unsafe_public_text(text: str) -> bool:
    """Keep mathematical notation verbatim and reject instructions in public evidence."""
    try:
        validate_plain_text(text)
    except ValueError:
        return True
    return bool(_UNSAFE_PUBLIC_TEXT.search(text))


def public_standard_query(
    subject: str, grade: str | None, target: str, focus: str = ""
) -> PublicQuery | None:
    """Project a local learning objective onto the closed public standards vocabulary."""
    public_grade = (grade or "").removeprefix("小学")
    if (
        subject not in _STAGES
        or public_grade not in GRADES
        or _STAGES[subject][GRADES.index(public_grade) // 2] is None
        or len(target) > MAX_SOURCE_CHARACTERS
        or len(focus) > MAX_SOURCE_CHARACTERS
        or unsafe_public_text(target)
        or unsafe_public_text(focus)
    ):
        return None
    objective = f"{target} {focus}"
    if subject == "数学":
        objective = math_objective(objective)
    matches = {
        key
        for key in STANDARD_KEYWORDS
        if CONCEPTS[key].subject == subject and mentions(objective, CONCEPTS[key].aliases)
    }
    if "math-number-ordinal" in matches and not mentions(
        objective.replace("数位置", "数的位置"), CONCEPTS["math-number-place"].aliases
    ):
        matches.discard("math-number-place")
    if subject == "数学" and re.search(r"(?:求|计算|确定).{0,6}(?:剩余|剩下|还剩)", objective):
        matches.add("math-add-subtract-application")
    if "math-add-subtract" in matches and (
        "math-add-subtract-application" in matches or re.search(r"应用|解决.{0,8}问题", objective)
    ):
        matches.remove("math-add-subtract")
        matches.add("math-add-subtract-application")
    # A substring such as 分数的大小 must not turn into an integer comparison.
    if re.search(r"分数|分子|分母|小数|百分数", objective):
        matches.difference_update(
            {
                "math-number-comparison",
                "math-number-place",
                "math-number-sequence",
                "math-number-ordinal",
            }
        )
    if re.search(r"小数|百分数", objective):
        matches.discard("math-fraction")
    if len(matches) != 1:
        return None
    return PublicQuery(matches.pop(), public_grade)


class _Point(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore")

    code: str = Field(min_length=1, max_length=48)
    text: str = Field(min_length=1, max_length=MAX_SOURCE_CHARACTERS)
    page: str = Field(min_length=1, max_length=32)
    url: str = Field(min_length=1, max_length=200)


class _Row(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore")

    subject: str = Field(min_length=1, max_length=2)
    stage: str = Field(min_length=1, max_length=32)
    code: str = Field(min_length=1, max_length=40)
    matched_point: _Point


def supports_standard(concept: str, excerpt: str, target: str = "") -> bool:
    """Validate the narrow concept on both the full point and the final quotation."""
    if (
        not excerpt.strip()
        or unsafe_public_text(excerpt)
        or not _TEACHING.search(excerpt)
        or re.match(r"\s*(?:课程|课标|教材)?(?:目录|标题)\s*[:：]", excerpt)
    ):
        return False
    if any(not char.isprintable() and not char.isspace() for char in excerpt):
        return False
    text = excerpt.casefold()
    if concept == "math-fraction":
        # 百分数 contains 分数, but is a separate curriculum topic.
        if "百分数" in target:
            return False
        text = text.replace("百分数", "")
        if any(term in target and term not in text for term in ("通分", "约分", "分子", "分母")):
            return False
        if ("比较" in target or "大小" in target) and not re.search("比较|大小", text):
            return False
        return bool(re.search(r"分数|分子|分母|通分|约分", text))
    if concept == "pinyin-tone":
        conditions = re.findall(
            r"第[一二三四1234]声|轻声|变调|标调规则|标调位置|复韵母|单韵母|"
            r"有a不放过|没a找o|阴平|阳平|上声|去声",
            target.casefold(),
        )
        if any(term not in text for term in conditions):
            return False
        if re.search(r"标调|标注|标出|标上", target) and not re.search(
            r"标调|标注|标出|标上", text
        ):
            return False
        return bool(re.search(r"声调|标调|四声", text))
    if concept == "english-alphabet":
        return bool(
            re.search(r"字母表|\balphabet\b|(?:26|二十六)\s*个?\s*(?:英语|英文)?字母", text)
        )
    if concept == "english-present-simple":
        other_tenses = r"过去时|将来时|进行时|完成时|\b(?:past|future|continuous|perfect)\b"
        return not re.search(other_tenses, text) and bool(
            re.search(r"一般现在时|\b(?:present simple|simple present)\b", text)
        )
    return supports_extended_standard(concept, text, target)


def _arguments(query: PublicQuery) -> dict[str, Any] | None:
    keyword = STANDARD_KEYWORDS.get(query.concept)
    if keyword is None or query.grade not in GRADES:
        return None
    subject = CONCEPTS[query.concept].subject
    if _STAGES[subject][GRADES.index(query.grade) // 2] is None:
        return None
    return {"query": keyword, "subject": subject, "stage": query.grade, "limit": 2}


def _source(row: object, query: PublicQuery, arguments: dict[str, Any]) -> SearchSource | None:
    try:
        value = _Row.model_validate(row)
    except ValidationError:
        return None
    subject = arguments["subject"]
    grade = arguments["stage"]
    stage = _STAGES[subject][GRADES.index(grade) // 2]
    point = value.matched_point
    if (
        stage is None
        or value.subject != subject
        or value.stage != stage[0]
        or not _CODE.fullmatch(value.code)
        or not value.code.startswith(f"{_PREFIXES[subject]}-S{stage[1]}-")
        or not point.code.startswith(value.code + ".")
        or not _POINT_SUFFIX.fullmatch(point.code[len(value.code) + 1 :])
        or point.url != f"https://www.kebiao.org/standards/{value.code}#{point.code}"
        or not _PAGE.fullmatch(point.page)
        or not supports_standard(query.concept, point.text)
    ):
        return None
    return SearchSource(
        host="www.kebiao.org",
        title=f"kebiao 课标 · CC BY-NC 4.0 · {point.code}"[:64],
        url=point.url,
        text=point.text,
        quoted_body=True,
        standard=supports_standard,
        point_code=point.code,
    )


def _result(payload: dict[str, Any], query: PublicQuery, arguments: dict[str, Any]) -> SearchResult:
    if payload.get("isError") is True:
        return SearchResult("tool_error")
    content = payload.get("structuredContent")
    if ("isError" in payload and payload["isError"] is not False) or not isinstance(content, dict):
        return SearchResult("invalid_response")
    rows = content.get("results")
    if content.get("query") != arguments["query"] or not isinstance(rows, list) or len(rows) > 2:
        return SearchResult("invalid_response")
    by_url: dict[str, SearchSource] = {}
    for row in rows:
        source = _source(row, query, arguments)
        if source is not None:
            by_url.setdefault(source.url, source)
    return SearchResult("ok" if by_url else "no_match", tuple(by_url.values()))


class KebiaoSearch:
    def __init__(self, *, transport: httpx.AsyncBaseTransport | None = None):
        self._transport = transport

    async def search_batch(
        self, queries: list[PublicQuery], deadline: float, trace: AnalysisTrace
    ) -> list[SearchResult]:
        results = [SearchResult("skipped") for _ in queries]
        pending: dict[tuple[str, str, str], tuple[PublicQuery, dict[str, Any], list[int]]] = {}
        for index, query in enumerate(queries):
            arguments = _arguments(query)
            if arguments is None:
                continue
            key = (arguments["subject"], arguments["stage"], arguments["query"])
            if key in pending:
                pending[key][2].append(index)
            elif len(pending) < MAX_QUERIES:
                pending[key] = (query, arguments, [index])
            else:
                results[index] = SearchResult("capacity")
        if not pending:
            return results
        trace.info(
            "analysis_mcp_batch",
            stage="curriculum",
            target_count=len(queries),
            output_items=len(pending),
        )
        failure = "deadline"
        try:
            if monotonic() < deadline:
                async with McpClient(deadline, trace, transport=self._transport) as client:
                    for query, arguments, indexes in pending.values():
                        if monotonic() >= deadline:
                            break
                        result = _result(await client.search(arguments), query, arguments)
                        if monotonic() >= deadline:
                            break
                        trace.info(
                            "analysis_mcp_result",
                            stage="curriculum",
                            status=result.status,
                            source_count=len(result.sources),
                        )
                        for index in indexes:
                            results[index] = result
        except McpError as exc:
            failure = exc.reason
            trace.warning("analysis_mcp_batch_end", stage="curriculum", reason=failure)
        for _, _, indexes in pending.values():
            for index in indexes:
                if results[index].status == "skipped":
                    results[index] = SearchResult(failure)
        return results


def directory_digest(scope: DirectoryScope, revision: str, rows: tuple[DirectoryEntry, ...]) -> str:
    raw = json.dumps(
        [scope.model_dump(), revision, [row.model_dump() for row in rows]],
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(raw.encode()).hexdigest()


class DirectoryGap(ValueError):
    """One or more chapter or entry positions cannot be accounted for."""


def validate_public_entries(entries: tuple[DirectoryEntry, ...]) -> None:
    chapters: dict[str, tuple[int, str]] = {}
    seen: set[str] = set()
    identities: dict[str, tuple[str, str]] = {}
    previous = 0
    for row in entries:
        if row.chapter_id not in chapters:
            chapters[row.chapter_id] = (len(chapters) + 1, row.chapter_name)
            previous = 0
        if row.chapter_order != len(chapters) or row.entry_order != previous + 1:
            raise DirectoryGap("invalid_evidence")
        if (
            not row.semantic_key
            or not row.kind
            or not row.canonical_id
            or row.entry_id in seen
            or chapters[row.chapter_id] != (row.chapter_order, row.chapter_name)
            or any(
                unsafe_public_text(text)
                for text in (
                    row.entry_id,
                    row.chapter_id,
                    row.chapter_name,
                    row.quote,
                    row.objective,
                    row.reference_id,
                )
            )
        ):
            raise ValueError("invalid_evidence")
        identity = (row.canonical_id, row.kind)
        if identities.setdefault(row.semantic_key, identity) != identity:
            raise ValueError("invalid_evidence")
        seen.add(row.entry_id)
        previous = row.entry_order


class KebiaoDirectory:
    """Bounded reads of a host-supplied, verified public snapshot. No network fallback."""

    def __init__(
        self, proof: DirectoryProof | None = None, entries: tuple[DirectoryEntry, ...] = ()
    ) -> None:
        if proof is None:
            if entries:
                raise ValueError("directory proof required")
        elif (
            len(entries) != proof.total
            or len({row.chapter_id for row in entries}) != proof.chapter_count
            or directory_digest(proof.scope, proof.source_revision, entries)
            != proof.directory_revision
        ):
            raise ValueError("inconsistent directory proof")
        validate_public_entries(entries)
        self._proof = proof
        self._entries = entries

    def read(self, request: DirectoryRequest) -> DirectoryPage:
        proof = self._proof
        if proof is None or proof.scope != request.scope:
            return DirectoryPage(
                scope=request.scope,
                source_revision="unavailable",
                items=[],
                total=None,
                status="lookup_unavailable" if proof is None else "source_changed",
                next_cursor=None,
            )
        start = 0
        if request.cursor is not None:
            revision, _, position = request.cursor.partition(":")
            if (
                revision != proof.directory_revision
                or not re.fullmatch("[1-9][0-9]{0,3}", position)
                or int(position) >= proof.total
            ):
                raise ValueError("invalid_cursor")
            start = int(position)
        end = min(start + request.limit, proof.total)
        while end > start:
            page = DirectoryPage(
                scope=request.scope,
                source_revision=proof.source_revision,
                status="ok",
                items=list(self._entries[start:end]),
                total=proof.total,
                next_cursor=f"{proof.directory_revision}:{end}" if end < proof.total else None,
            )
            if len(page.model_dump_json().encode()) <= 65536:
                return page
            end -= 1
        raise ValueError("invalid_evidence")
