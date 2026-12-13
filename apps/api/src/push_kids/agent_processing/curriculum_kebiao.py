"""Closed public-query mapping and citation validation for the kebiao MCP source."""

from __future__ import annotations

import hashlib
import json
import re
from time import monotonic
from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from push_kids.agent_processing.curriculum_catalog import GRADES, PublicQuery
from push_kids.agent_processing.curriculum_sources import (
    MAX_QUERIES,
    MAX_SOURCE_CHARACTERS,
    SearchResult,
    SearchSource,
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

_QUERIES = {
    "math-fraction": ("数学", "分数"),
    "pinyin-tone": ("语文", "汉语拼音 声调"),
    "english-alphabet": ("英语", "字母"),
    "english-present-simple": ("英语", "一般现在时"),
}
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
    if not excerpt.strip() or unsafe_public_text(excerpt) or not _TEACHING.search(excerpt):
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
    return False


def _arguments(query: PublicQuery) -> dict[str, Any] | None:
    mapping = _QUERIES.get(query.concept)
    if mapping is None or query.grade not in GRADES:
        return None
    subject, keyword = mapping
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
