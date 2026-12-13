"""Fixed public kebiao bibliography boundary, independent of model tools and private input."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import re
from collections import OrderedDict
from concurrent.futures import Future
from threading import Lock
from time import monotonic
from typing import Literal, Protocol

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from push_kids.platform.errors import DependencyError

CATALOG_URL = "https://www.kebiao.org/api/v1/textbooks"
MAX_ROWS = 100
MAX_BYTES = 256 * 1024
MAX_OUTPUT_BYTES = 64 * 1024
MAX_CACHE_KEYS = 128
CACHE_TTL = 600
TIMEOUT_SECONDS = 15
PUBLIC_SUBJECTS = frozenset({"语文", "数学", "英语"})
_LOG = logging.getLogger(__name__)


class CatalogUnavailable(DependencyError):
    code = "catalog_unavailable"


class CatalogOption(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    option_id: str
    label: str
    subject: str
    edition_name: str
    explicit_revision: str | None
    starting_grade: str | None
    available_volumes: tuple[str | None, ...]
    source_edition_ids: tuple[str, ...]


class CatalogOptions(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    source: Literal["kebiao"] = "kebiao"
    source_revision: str | None = None
    status: Literal["ok", "grade_pending", "unsupported"]
    total_count: int = Field(ge=0, le=MAX_ROWS)
    items: tuple[CatalogOption, ...] = Field(max_length=MAX_ROWS)


class PublicCatalog(Protocol):
    def read(self, subject: str, grade: int) -> CatalogOptions: ...

    def peek(self, subject: str, grade: int) -> CatalogOptions | None: ...


class _Book(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore", frozen=True)
    edition_id: str = Field(min_length=1, max_length=100)
    edition_name: str = Field(min_length=1, max_length=80)
    stage: Literal["primary"]
    subject: str = Field(min_length=1, max_length=2)
    grade: int = Field(ge=1, le=6)
    resource_type: Literal["student_textbook"]
    volume: str | None = Field(default=None, max_length=30)
    explicit_revision: str | None = Field(default=None, min_length=1, max_length=80)
    starting_grade: str | None = Field(default=None, min_length=1, max_length=20)

    @field_validator("edition_id", "edition_name", "explicit_revision", "starting_grade", "volume")
    @classmethod
    def safe_text(cls, value: str | None) -> str | None:
        if value is not None and (
            not value.strip()
            or value != value.strip()
            or any(ord(c) < 32 for c in value)
            or re.search(r"https?://|[<>]", value, re.I)
        ):
            raise ValueError("invalid catalogue text")
        return value


class _Meta(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore")
    total: int = Field(ge=0, le=MAX_ROWS)
    data_version: str = Field(min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9._-]+$")
    offset: int = Field(ge=0, le=0)
    limit: int = Field(ge=101, le=101)


class _Catalogue(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore")
    data: list[_Book] = Field(max_length=MAX_ROWS)
    meta: _Meta


def parse_catalogue(payload: bytes, subject: str, grade: int) -> CatalogOptions:
    """Reject incomplete or contradictory sets instead of presenting a partial catalogue."""
    try:
        if len(payload) > MAX_BYTES:
            raise ValueError("catalogue byte budget")
        parsed = _Catalogue.model_validate_json(payload)
        if len(parsed.data) != parsed.meta.total:
            raise ValueError("incomplete catalogue")
        by_id: dict[str, _Book] = {}
        groups: dict[tuple[str, str | None, str | None], list[_Book]] = {}
        for row in parsed.data:
            if row.subject != subject or row.grade != grade:
                raise ValueError("catalogue scope mismatch")
            previous = by_id.get(row.edition_id)
            if previous:
                if previous != row:
                    raise ValueError("contradictory catalogue identity")
                continue
            by_id[row.edition_id] = row
            groups.setdefault(
                (row.edition_name, row.explicit_revision, row.starting_grade), []
            ).append(row)
        options = []
        for (name, revision, start), rows in sorted(
            groups.items(), key=lambda x: tuple(v or "" for v in x[0])
        ):
            ids = tuple(sorted(row.edition_id for row in rows))
            identity = json.dumps([subject, grade, name, revision, start, ids], ensure_ascii=False)
            volumes: tuple[str | None, ...] = tuple(
                sorted({row.volume for row in rows if row.volume is not None})
            )
            # A missing/unknown volume remains in the evidence set, preventing a guessed pair.
            if any(row.volume is None for row in rows):
                volumes = (*volumes, None)
            options.append(
                CatalogOption(
                    option_id=hashlib.sha256(identity.encode()).hexdigest(),
                    label=" · ".join(
                        v for v in (name, revision, f"{start}起点" if start else None) if v
                    ),
                    subject=subject,
                    edition_name=name,
                    explicit_revision=revision,
                    starting_grade=start,
                    available_volumes=volumes,
                    source_edition_ids=ids,
                )
            )
        result = CatalogOptions(
            source_revision=parsed.meta.data_version,
            status="ok",
            total_count=len(options),
            items=tuple(options),
        )
        if len(result.model_dump_json().encode()) > MAX_OUTPUT_BYTES:
            raise ValueError("catalogue output budget")
        return result
    except (ValidationError, ValueError, RecursionError) as exc:
        raise CatalogUnavailable("教材目录暂不可用，请稍后重试") from exc


class KebiaoCatalog:
    """Application-owned public cache is disposable evidence, never persisted preference truth."""

    def __init__(self, *, transport: httpx.AsyncBaseTransport | None = None):
        self._transport = transport
        self._cache: OrderedDict[tuple[str, int], tuple[float, CatalogOptions]] = OrderedDict()
        self._flights: dict[tuple[str, int], Future[CatalogOptions]] = {}
        self._lock = Lock()

    def peek(self, subject: str, grade: int) -> CatalogOptions | None:
        with self._lock:
            key = (subject, grade)
            cached = self._cache.get(key)
            if cached is None:
                return None
            if monotonic() >= cached[0]:
                del self._cache[key]
                return None
            self._cache.move_to_end(key)
            return cached[1]

    def read(self, subject: str, grade: int) -> CatalogOptions:
        if subject not in PUBLIC_SUBJECTS or type(grade) is not int or not 1 <= grade <= 6:
            raise ValueError("invalid public catalogue scope")
        cached = self.peek(subject, grade)
        if cached is not None:
            return cached
        key = (subject, grade)
        with self._lock:
            # Recheck under the same lock that elects the sole producer for this key.
            entry = self._cache.get(key)
            if entry is not None and monotonic() < entry[0]:
                self._cache.move_to_end(key)
                return entry[1]
            flight = self._flights.get(key)
            owner = flight is None
            if flight is None:
                if len(self._flights) >= MAX_CACHE_KEYS:
                    raise CatalogUnavailable("教材目录暂不可用，请稍后重试")
                flight = Future()
                self._flights[key] = flight
        if not owner:
            try:
                return flight.result(timeout=TIMEOUT_SECONDS)
            except TimeoutError as exc:
                raise CatalogUnavailable("教材目录暂不可用，请稍后重试") from exc
        try:
            result = asyncio.run(self._fetch(subject, grade))
            with self._lock:
                self._cache[key] = (monotonic() + CACHE_TTL, result)
                self._cache.move_to_end(key)
                while len(self._cache) > MAX_CACHE_KEYS:
                    self._cache.popitem(last=False)
            flight.set_result(result)
            return result
        except BaseException as exc:
            # Wake all followers even if a producer is interrupted; failure is never cached.
            flight.set_exception(exc)
            raise
        finally:
            with self._lock:
                del self._flights[key]

    async def _fetch(self, subject: str, grade: int) -> CatalogOptions:
        params: dict[str, str | int] = {
            "stage": "primary",
            "subject": subject,
            "grade": grade,
            "resource_type": "student_textbook",
            "limit": 101,
            "offset": 0,
        }
        try:
            async with asyncio.timeout(TIMEOUT_SECONDS):
                async with httpx.AsyncClient(
                    transport=self._transport,
                    follow_redirects=False,
                    timeout=TIMEOUT_SECONDS,
                    trust_env=False,
                ) as client:
                    async with client.stream(
                        "GET", CATALOG_URL, params=params, headers={"Accept-Encoding": "identity"}
                    ) as response:
                        response.raise_for_status()
                        if (
                            response.headers.get("content-encoding", "identity").strip().lower()
                            != "identity"
                        ):
                            raise ValueError("compressed catalogue response")
                        body = bytearray()
                        async for part in response.aiter_bytes(chunk_size=8192):
                            if len(body) + len(part) > MAX_BYTES:
                                raise ValueError("catalogue byte budget")
                            body.extend(part)
                    result = parse_catalogue(bytes(body), subject, grade)
            _LOG.info("curriculum_catalog_read status=ok item_count=%s", result.total_count)
            return result
        except (httpx.HTTPError, TimeoutError, ValueError, CatalogUnavailable) as exc:
            _LOG.warning(
                "curriculum_catalog_read status=unavailable error_type=%s", type(exc).__name__
            )
            raise CatalogUnavailable("教材目录暂不可用，请稍后重试") from exc
