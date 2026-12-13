"""Shared, non-grading host adapter for authorised learning and mistake transcription."""

import hashlib
import json
from collections.abc import Iterable, Iterator, Mapping
from pathlib import Path
from typing import TypeVar
from uuid import uuid4

from PIL import Image, ImageOps

from push_kids.agent_processing.question_validation import uploaded_region, validate_locate
from push_kids.material_analysis.contracts import (
    Continuation,
    FieldValue,
    ImageRef,
    InputBinding,
    LocateBinding,
    PageImage,
    QuestionDetail,
    QuestionKey,
    SourceRef,
    SourceSnapshot,
    TextRef,
)
from push_kids.material_analysis.evidence import QuestionEvidence, parent_sources, validate_evidence

_T = TypeVar("_T")


class _NeedsSplit(ValueError):
    """The next position cannot be represented in this bounded batch."""


def target_shards(atoms: Iterable[Iterable[_T]]) -> Iterator[list[_T]]:
    """Keep at most twenty targets in one provider request."""
    pending: list[_T] = []
    count = 0
    for atom in atoms:
        for index, target in enumerate(atom):
            if count == 400:
                if pending:
                    yield pending
                raise ValueError("needs_split")
            if index and index % 4 == 0 and pending:
                yield pending
                pending = []
            count += 1
            pending.append(target)
            if len(pending) == 20:
                yield pending
                pending = []
    if pending:
        yield pending


def snapshot_page(
    path: Path, binding: InputBinding, media_id: str, ordinal: int, *, expected_digest: str
) -> SourceSnapshot:
    """Hash uploaded bytes and the EXIF-oriented RGB canvas without retaining either."""
    with path.open("rb") as data:
        if data.seek(0, 2) > 10 * 1024 * 1024:
            raise ValueError("needs_split")
        data.seek(0)
        digest = hashlib.file_digest(data, "sha256").hexdigest()
        if digest != expected_digest:
            raise ValueError("source_changed")
        data.seek(0)
        with Image.open(data, formats=["JPEG", "PNG", "WEBP"]) as image:
            if image.width * image.height > 16_000_000 or getattr(image, "is_animated", False):
                raise ValueError("needs_split")
            with ImageOps.exif_transpose(image) as oriented:
                width, height = oriented.size
                pixels = hashlib.sha256()
                for top in range(0, height, 256):
                    band = oriented.crop((0, top, width, min(height, top + 256)))
                    pixels.update(band.convert("RGB").tobytes())
    return SourceSnapshot(
        batch_id=binding.batch_id,
        revision=binding.revision,
        page=PageImage(
            media_id=media_id,
            page_ordinal=ordinal,
            width=width,
            height=height,
            transform_version=1,
            page_revision=binding.revision,
        ),
        content_digest=digest,
        decoded_digest=pixels.hexdigest(),
        rotation=0,
        crop=None,
        transform_origin="uploaded",
        mirror_before_rotation=False,
    )


class QuestionLocator:
    """Collect one validated position at a time; only the host assigns durable IDs."""

    def __init__(
        self,
        source: InputBinding,
        binding: LocateBinding,
        pages: list[SourceSnapshot],
        text: str | None,
        *,
        selection_digest: str,
        subjects: Mapping[str, str],
    ):
        validate_locate(binding, source, pages, text=text, selection_digest=selection_digest)
        self.source = source
        self.binding = binding
        self.subjects = subjects
        self.text = text
        self.pages = {p.page.media_id: p for p in pages}
        self._aliases = {f"image-{p.page.page_ordinal}": p for p in pages}

    def locate(
        self,
        *,
        order: int,
        locator: str | None,
        statement: str | None,
        subject: str | None,
        status: str,
        parent: QuestionEvidence | None,
        fragments: list[dict[str, object]],
        confirmed_blank_roles: frozenset[str] = frozenset(),
    ) -> QuestionEvidence:
        """Adapter input contains page aliases and positions only, never foreign DB keys."""
        if order > 100 or len(fragments) > 20:
            raise _NeedsSplit("needs_split")
        qid = str(uuid4())
        refs: list[SourceRef] = []
        for fragment in fragments:
            alias = fragment.get("page_key")
            if not isinstance(alias, str) or alias not in self.binding.page_keys:
                raise ValueError("invalid_evidence")
            data = dict(
                question_id=qid,
                source_id=str(uuid4()),
                role=fragment.get("role"),
                quote=fragment.get("quote"),
            )
            if alias == "text-1":
                if set(fragment) != {"page_key", "role", "quote", "start", "end"}:
                    raise ValueError("invalid_evidence")
                refs.append(
                    TextRef.model_validate(
                        dict(
                            data,
                            start=fragment["start"],
                            end=fragment["end"],
                            text_key=alias,
                            region=[],
                            media_id=None,
                            page_ordinal=None,
                            coordinate_space="text",
                            transform_version=None,
                        )
                    )
                )
            else:
                if set(fragment) != {"page_key", "role", "quote", "region"}:
                    raise ValueError("invalid_evidence")
                page = self._aliases[alias]
                region = fragment["region"]
                if not isinstance(region, list):
                    raise ValueError("invalid_evidence")
                refs.append(
                    ImageRef.model_validate(
                        dict(
                            data,
                            media_id=page.page.media_id,
                            page_ordinal=page.page.page_ordinal,
                            coordinate_space="uploaded_1000",
                            region=uploaded_region(page, region),
                            transform_version=page.page.transform_version,
                        )
                    )
                )
        if parent:
            prior = parent[0]
            if (
                prior.parent_question_id
                or prior.reading_order >= order
                or (prior.batch_id, prior.revision) != (self.source.batch_id, self.source.revision)
            ):
                raise ValueError("invalid_evidence")
        sid = self.subjects.get(subject) if subject else None
        resolution = "resolved" if sid else ("unconfigured" if subject else "ambiguous")
        issue = None if sid else ("missing_subject" if subject else "subject_ambiguous")
        if status == "partial":
            issue = "missing_material"
        if status in ("missing_material", "unreadable", "no_learning_target"):
            issue = status
        fields = _transcribed_fields(refs, confirmed_blank_roles)
        shared = parent_sources(parent)
        if len(refs) + len(shared) > 20:
            raise _NeedsSplit("needs_split")
        question = QuestionDetail.model_validate(
            dict(
                batch_id=self.source.batch_id,
                revision=self.source.revision,
                question_id=qid,
                parent_question_id=parent[0].question_id if parent else None,
                display_locator=locator,
                reading_order=order,
                subject_id=sid,
                subject_resolution=resolution,
                transcription_status=status,
                summary=statement[:300] if statement else None,
                source_count=len(refs),
                issue=issue,
                statement=statement,
                shared_source_ids=shared,
                field_roles=[f.role for f in fields],
                proposal_revision=self.source.proposal_revision,
            )
        )
        result = (question, refs, fields)
        validate_evidence(result, self.pages, self.text)
        return result


def _transcribed_fields(
    refs: list[SourceRef], confirmed_blank_roles: frozenset[str]
) -> list[FieldValue]:
    roles = {
        "answer": "student_answer",
        "annotation": "teacher_annotation",
        "working": "working",
        "correction": "correction",
        "reference": "reference_answer",
        "diagram": "diagram",
    }
    if not confirmed_blank_roles <= roles.keys():
        raise ValueError("invalid_evidence")
    fields = []
    for role, field in roles.items():
        sources = [r for r in refs if r.role == role]
        if not sources and role not in confirmed_blank_roles:
            continue
        blank = role in confirmed_blank_roles
        if blank and any(not isinstance(r, ImageRef) or r.quote is not None for r in sources):
            raise ValueError("invalid_evidence")
        visible = all(r.quote is not None for r in sources)
        fields.append(
            FieldValue.model_validate(
                dict(
                    role=field,
                    author="material",
                    source_ids=[s.source_id for s in sources],
                    value={"status": "not_present", "text": ""}
                    if blank
                    else {"status": "present", "text": "".join(s.quote or "" for s in sources)}
                    if visible
                    else {"status": "uncertain", "text": None},
                )
            )
        )
    return fields


def question_key(node: QuestionEvidence) -> QuestionKey:
    q, refs, _ = node
    if (
        any(r.question_id != q.question_id for r in refs)
        or len(refs) != q.source_count
        or q.shared_source_ids
        and not q.parent_question_id
    ):
        raise ValueError("invalid_evidence")
    ids = [r.source_id for r in refs] + q.shared_source_ids
    if len(ids) > 20:
        raise _NeedsSplit("needs_split")
    return QuestionKey(
        batch_id=q.batch_id,
        revision=q.revision,
        question_id=q.question_id,
        item_key=q.question_id,
        source_ids=ids,
    )


def question_shards(
    nodes: Iterable[QuestionEvidence], *, byte_limit: int = 65536
) -> tuple[list[list[QuestionEvidence]], Continuation | None]:
    """Limit provider work before aggregation, preserving the last processed source."""
    shards: list[list[QuestionEvidence]] = []
    seen: dict[str, QuestionEvidence] = {}
    children: dict[str, int] = {}
    used = 2

    def overflow() -> tuple[list[list[QuestionEvidence]], Continuation]:
        last = shards[-1][-1][1] if shards else []
        return shards, Continuation(
            last_reading_order=len(seen),
            page_ordinal=last[-1].page_ordinal if last else None,
            after_source_id=last[-1].source_id if last else None,
            reason="needs_split",
            action="split_material",
            remaining_unknown=True,
        )

    iterator = iter(nodes)
    while True:
        try:
            node = next(iterator)
        except StopIteration:
            break
        except _NeedsSplit:
            return overflow()
        q, refs, fields = node
        parent = q.parent_question_id
        size = len(
            json.dumps(
                [q.model_dump(), [r.model_dump() for r in refs], [f.model_dump() for f in fields]],
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode()
        )
        if (
            len(seen) == 100
            or (parent and children.get(parent, 0) == 20)
            or size + 2 > byte_limit
            or len(refs) + len(q.shared_source_ids) > 20
        ):
            return overflow()
        if q.question_id in seen or q.reading_order != len(seen) + 1:
            raise ValueError("invalid_evidence")
        if seen:
            first = shards[0][0][0]
            if (first.batch_id, first.revision) != (q.batch_id, q.revision):
                raise ValueError("invalid_evidence")
        if parent:
            if parent not in seen or seen[parent][0].parent_question_id:
                raise ValueError("invalid_evidence")
            children[parent] = children.get(parent, 0) + 1
        if set(q.shared_source_ids) != set(parent_sources(seen[parent] if parent else None)):
            raise ValueError("invalid_evidence")
        if not shards or len(shards[-1]) == 20 or used + size + 1 > byte_limit:
            shards.append([])
            used = 2
        used += size + int(bool(shards[-1]))
        shards[-1].append(node)
        seen[q.question_id] = node
    return shards, None
