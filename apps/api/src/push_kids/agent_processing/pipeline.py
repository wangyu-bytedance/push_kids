"""Fixed extraction, consolidation and history matching with recoverable stage DTOs."""

from __future__ import annotations

import asyncio
import json
from collections import Counter
from collections.abc import Callable
from functools import partial
from hashlib import sha256
from pathlib import Path
from time import monotonic
from typing import Any, Protocol, TypeVar
from uuid import uuid4

from pydantic import BaseModel, ValidationError

from push_kids.agent_processing.checkpoints import StageCheckpoints, fingerprint
from push_kids.agent_processing.contracts import (
    AnalysisInput,
    AnalysisProposal,
    ExistingKnowledgeContext,
    ModelAnalysisResult,
    ModelEvidenceReference,
    ModelLearningItem,
    _has_runtime_uncertainty,
    _model_summary_errors,
    explicit_same_day_review,
    review_candidate_key,
)
from push_kids.agent_processing.correction import (
    apply_correction,
    correction_scope,
    resolve_retry_titles,
)
from push_kids.agent_processing.coverage import propose_coverage
from push_kids.agent_processing.curriculum import MAX_SECONDS, unverified_alignments
from push_kids.agent_processing.curriculum_contracts import (
    CURRICULUM_MAX_BYTES,
    CurriculumAlignment,
    CurriculumContent,
    CurriculumNote,
    curriculum_note_bytes,
)
from push_kids.agent_processing.failures import StageFailure, schema_diagnostics
from push_kids.agent_processing.history_search import HistorySearchRequest
from push_kids.agent_processing.learning_groups import (
    GROUP_INSTRUCTIONS,
    PLAN_INSTRUCTIONS,
    QUESTION_BOUNDARY,
    QUESTION_REVIEW,
    GroupPlan,
    KnowledgePlan,
    align_references,
    assemble,
    bind_plan,
    build_groups,
    find_references,
    retain_reviewed,
    validate_goals,
)
from push_kids.agent_processing.learning_page import (
    PAGE_INSTRUCTIONS,
    QuestionPage,
    page_incomplete,
    photo_book_hints,
    to_material,
    validate_page,
)
from push_kids.agent_processing.photo_identity import PhotoIdentity, reviewed_identities
from push_kids.agent_processing.stage_contracts import (
    CONSOLIDATED_MAX_BYTES,
    CORRECTION_INSTRUCTIONS,
    EXTRACT_INSTRUCTIONS,
    GROUPED_CORRECTION_INSTRUCTIONS,
    MATCH_INSTRUCTIONS,
    MERGE_INSTRUCTIONS,
    PIPELINE_REVISION,
    REUSE_INSTRUCTIONS,
    REVIEW_INSTRUCTIONS,
    ConsolidatedResult,
    CorrectionResult,
    ExtractedPoint,
    MatchingResult,
    MaterialResult,
    MergedPoint,
    QualityReviewResult,
    ReuseReviewResult,
)
from push_kids.agent_processing.stage_io import stage_io
from push_kids.agent_processing.telemetry import AnalysisTrace
from push_kids.agent_processing.textbook_chapter import TextbookResearch
from push_kids.knowledge.math_concepts import (
    DECOMPOSITION_CATEGORY,
    DECOMPOSITION_NAME,
    is_number_decomposition,
)
from push_kids.knowledge.normalization import normalize_knowledge_name

T = TypeVar("T", bound=BaseModel)

# Two history matching attempts at 30s each, one 30s reuse review, plus local query time.
# The worker's lease/writeback reserve is already outside the pipeline deadline.
CURRICULUM_HISTORY_RESERVE_SECONDS = 100
_ISOLATABLE_PHOTO_ERRORS = frozenset(
    {
        "unreadable",
        "validation",
        "coverage",
        "incomplete",
        "provider_timeout",
        "provider_error",
        "network",
    }
)
CURRICULUM_MATERIAL_CONTEXT_RULE = """
为后续教材查证保留已有目标的材料出处。若原图或家长文字清楚写出该目标所在教材的
版本、起始年级、年级、册次、出版年份或课次，尽量在该目标关联的 evidence.detail
简短保留可定位的原文标注。只从同一目标的来源提取，不从档案年级、月份、单元内容或其他目标猜测。
只为已有证据补充原文标注，不把页眉、封面或目录本身当作已学对象。
"""
CURRICULUM_ALIAS_RULE = """
curriculum_name 是同一目标的已核验教材术语，可辅助判等价。name 和直接材料证据仍决定本次范围，
教材名相同本身不能证明已学对象、范围或技能相同。"""
TEXTBOOK_SCOPE_RULE = """
教材候选只描述本次直接材料支持的教学目标。每个学习目标的 teaching_scope：
goal 写材料体现的学习动作与独立教学意图，不能重复标题代替目标或宣称已掌握；
boundary 写区分相近目标的适用条件、规则、义项或对象范围，不能泛写“仅限本次材料”；
focus_evidence_key 选本目标 evidence_keys 中一条确实体现本次考点的直接证据。
同一目标换数值和例子不新建范围，不按整课目标扩充。缺乏材料依据时为 null。
复核 teaching_scope 与原图/parent_text 和所选证据一致，不允许加入未见内容。
"""


class StageProvider(Protocol):
    concurrency: int
    parameter_revision: str

    async def generate_stage(
        self,
        stage: str,
        instructions: str,
        payload: dict[str, Any],
        schema: type[BaseModel],
        images: list[tuple[str, Path]],
        deadline: float,
        trace: AnalysisTrace,
    ) -> BaseModel: ...


class StagedPipeline:
    def __init__(
        self,
        provider: StageProvider,
        trace: AnalysisTrace,
        checkpoints: StageCheckpoints | None = None,
    ):
        self.provider, self.trace, self.checkpoints = provider, trace, checkpoints
        self.calls = 0
        self._checkpoint_lock = asyncio.Lock()

    async def _curriculum_alignments(
        self, data: AnalysisInput, merged: ConsolidatedResult, deadline: float
    ) -> dict[int, CurriculumAlignment]:
        research = getattr(self.provider, "curriculum_research", None)
        if research is None:
            return {}
        started = monotonic()
        research_deadline = min(
            deadline - CURRICULUM_HISTORY_RESERVE_SECONDS, started + MAX_SECONDS
        )
        if research_deadline <= started:
            self.trace.info("analysis_curriculum_skipped", reason="history_reserve")
            if isinstance(research, TextbookResearch):
                return await research.align(data, merged, self.provider, self.trace, started)
            return unverified_alignments(data, merged)
        try:
            async with asyncio.timeout(research_deadline - started):
                return await research.align(
                    data, merged, self.provider, self.trace, research_deadline
                )
        except TimeoutError:
            self.trace.info("analysis_curriculum_skipped", reason="local_deadline")
        except StageFailure as exc:
            self.trace.info("analysis_curriculum_skipped", reason=exc.reason)
        return unverified_alignments(data, merged)

    @staticmethod
    def _curriculum_names(
        items: list[MergedPoint], alignments: dict[int, CurriculumAlignment]
    ) -> dict[int, str]:
        original = {(item.subject, normalize_knowledge_name(item.name)) for item in items}
        suggestions = {}
        for index, alignment in alignments.items():
            if alignment.content.status not in {"textbook", "grade_reference"}:
                continue
            name = (alignment.canonical_name or "").strip()
            if (
                0 < len(name) <= 120
                and normalize_knowledge_name(name)
                and name != items[index].name
            ):
                suggestions[index] = name
        proposed = Counter(
            (items[index].subject, normalize_knowledge_name(name))
            for index, name in suggestions.items()
        )
        return {
            index: name
            for index, name in suggestions.items()
            if (items[index].subject, normalize_knowledge_name(name))
            == (items[index].subject, normalize_knowledge_name(items[index].name))
            or (
                (items[index].subject, normalize_knowledge_name(name)) not in original
                and proposed[items[index].subject, normalize_knowledge_name(name)] == 1
            )
        }

    @staticmethod
    def _checkpoint_reusable(unit: str, value: BaseModel) -> bool:
        if unit == "question-groups":
            # Transient partition. The merge checkpoint fingerprints its full input.
            return False
        if unit == "match" and isinstance(value, MatchingResult):
            return not any(choice.uncertain for choice in value.decisions)
        if unit == "review1" and isinstance(value, QualityReviewResult):
            return value.passed
        if unit == "reuse" and isinstance(value, ReuseReviewResult):
            return all(decision.verdict != "uncertain" for decision in value.decisions)
        return True

    async def _call(
        self,
        stage: str,
        unit: str,
        instructions: str,
        payload: dict[str, Any],
        schema: type[T],
        images: list[tuple[str, Path]],
        deadline: float,
        validate: Callable[[T], None],
        cache_input: object = None,
    ) -> T:
        if deadline <= monotonic():
            raise StageFailure("local_deadline", stage=stage, unit=unit)
        image_digests = [(alias, sha256(path.read_bytes()).hexdigest()) for alias, path in images]
        expected_sources = payload.get("source_digests")
        if expected_sources is not None and dict(image_digests) != expected_sources:
            raise StageFailure("input", retryable=False, stage=stage, unit=unit)
        digest = fingerprint(
            {
                "revision": PIPELINE_REVISION,
                "parameters": self.provider.parameter_revision,
                "payload": payload,
                "context": cache_input,
                "images": image_digests,
            }
        )
        cached = self.checkpoints.get(unit, digest) if self.checkpoints else None
        if cached is not None:
            try:
                value = schema.model_validate(cached)
                validate(value)
                if self._checkpoint_reusable(unit, value):
                    self.trace.info(
                        "analysis_stage_cache",
                        stage=stage,
                        unit=unit,
                        revision=PIPELINE_REVISION,
                        checkpoint_hit=True,
                    )
                    return value
            except (ValueError, StageFailure):
                pass
        attempts = 1 if stage in {"review", "reuse"} else 2
        retry_titles: dict[str, dict[str, Any]] | None = None
        for correction in range(attempts):
            if deadline <= monotonic():
                raise StageFailure("local_deadline", stage=stage, unit=unit)
            if self.calls >= 33:
                raise StageFailure("capacity", retryable=False, stage=stage, unit=unit)
            self.calls += 1
            try:
                async with asyncio.timeout(max(0.001, deadline - monotonic())):
                    response = await self.provider.generate_stage(
                        stage,
                        instructions,
                        payload,
                        schema,
                        images,
                        deadline,
                        self.trace,
                    )
                value = schema.model_validate(response.model_dump())
                if retry_titles is not None and isinstance(value, CorrectionResult):
                    resolve_retry_titles(value, retry_titles)
                if (
                    expected_sources is not None
                    and {alias: sha256(path.read_bytes()).hexdigest() for alias, path in images}
                    != expected_sources
                ):
                    raise StageFailure("input", retryable=False)
                validate(value)
                if self.checkpoints and self._checkpoint_reusable(unit, value):
                    async with self._checkpoint_lock:
                        await stage_io(
                            partial(
                                self.checkpoints.put,
                                unit,
                                digest,
                                value.model_dump(),
                                deadline=deadline,
                            ),
                            deadline,
                        )
                return value
            except TimeoutError:
                self.trace.warning(
                    "analysis_stage_failed",
                    stage=stage,
                    unit=unit,
                    revision=PIPELINE_REVISION,
                    reason="local_deadline",
                )
                raise StageFailure("local_deadline", stage=stage, unit=unit) from None
            except (ValidationError, StageFailure) as exc:
                reason = exc.reason if isinstance(exc, StageFailure) else "validation"
                diagnostics = (
                    exc.diagnostics if isinstance(exc, StageFailure) else schema_diagnostics(exc)
                )
                self.trace.warning(
                    "analysis_stage_failed",
                    stage=stage,
                    unit=unit,
                    revision=PIPELINE_REVISION,
                    reason=reason,
                    validation_codes=diagnostics,
                )
                if correction or reason not in {"validation", "coverage"}:
                    raise StageFailure(
                        reason,
                        retryable=getattr(exc, "retryable", True),
                        retry_after=getattr(exc, "retry_after", 0),
                        stage=stage,
                        unit=unit,
                        diagnostics=diagnostics,
                    ) from None
                requirement = (
                    "重读相同材料并返回完整有效对象；仅修正结构或引用约束，不补造或截断学习对象。"
                )
                if unit == "merge-correction" and any(
                    code.startswith("stage.items.") and code.endswith(".name:string_too_long")
                    for code in diagnostics
                ):
                    scope = payload["correction_scope"]
                    retry_titles = {
                        f"@{alias}": payload["previous_items"][alias]
                        for alias in scope["editable_aliases"]
                        if alias in payload["previous_items"]
                    }
                    payload = {
                        **payload,
                        "correction_scope": {**scope, "title_references": list(retry_titles)},
                    }
                    requirement = (
                        "只返回获准修改的局部补丁。name最多120个字符。优先用简短的知识名称；"
                        "当原来的标题仍准确且科目和成员相同，可以把对应的 @i 编号直接作为name，"
                        "服务端会恢复该原名。需要更名时写新的短名。把对象、条件和例子完整保存在"
                        "原材料支持的各条evidence中。长词表确需分组时保留每个学习对象与来源。"
                        "不得截断标题、丢弃学习对象或改动未被点名的内容。"
                    )
                payload = {
                    **payload,
                    "correction": {
                        "reason": reason,
                        "diagnostics": list(diagnostics),
                        "requirement": requirement,
                    },
                }
        raise StageFailure("validation", stage=stage, unit=unit)

    @staticmethod
    def _validate_material(value: MaterialResult, aliases: set[str], subjects: set[str]) -> None:
        if value.status == "unreadable":
            raise StageFailure("unreadable")
        if value.status != "content" and (value.items or value.needs_context):
            raise StageFailure("coverage")
        for index, item in enumerate(value.items):
            if item.subject not in subjects:
                raise StageFailure(
                    "validation", diagnostics=(f"stage.items.{index}.subject:reference",)
                )
            if not set(item.materials) <= aliases or len(item.materials) != len(
                set(item.materials)
            ):
                raise StageFailure(
                    "validation", diagnostics=(f"stage.items.{index}.materials:reference",)
                )
            if not item.name.strip() or not item.evidence.strip():
                raise StageFailure("validation")

    async def run(
        self,
        data: AnalysisInput,
        search: Callable[[HistorySearchRequest], list[dict]],
        deadline: float,
        *,
        lookup: Callable[[frozenset[PhotoIdentity]], dict[str, ExistingKnowledgeContext]]
        | None = None,
    ) -> AnalysisProposal:
        self.calls = 0
        subjects = set(data.allowed_analysis_subjects())
        if not subjects or len(data.image_paths) > 9 or not (data.image_paths or data.text):
            raise StageFailure("input", retryable=False)
        materials: dict[str, Path] = {}
        material_digests: dict[str, str] = {}
        first_index: dict[str, int] = {}
        duplicates: dict[int, list[int]] = {}
        for index, path in enumerate(data.image_paths, 1):
            digest = sha256(path.read_bytes()).hexdigest()
            if digest not in first_index:
                materials[f"m{index}"] = path
                material_digests[f"m{index}"] = digest
                first_index[digest] = index
            else:
                duplicates.setdefault(first_index[digest], []).append(index)
        by_question = bool(materials and getattr(self.provider, "question_first", False))
        common: dict[str, Any] = {
            "subjects": sorted(subjects),
            "grade": data.grade,
            "parent_text": data.text,
        }
        if by_question and data.intake_authorized:
            hints = photo_book_hints(data.frozen_curriculum, data.curriculum_grade, subjects)
            if hints:
                common["book_hints"] = hints
        incomplete: set[str] = set()
        check_equations: set[str] = set()
        semaphore = asyncio.Semaphore(self.provider.concurrency)
        extraction_deadline = min(deadline, monotonic() + 180)

        async def extract(alias: str, path: Path | None) -> tuple[str, MaterialResult]:
            async with semaphore:
                aliases = {alias}
                if by_question and path is not None:
                    page = await self._call(
                        "extract",
                        alias,
                        PAGE_INSTRUCTIONS,
                        {**common, "materials": [alias]},
                        QuestionPage,
                        [(alias, path)],
                        extraction_deadline,
                        lambda value: validate_page(value, aliases, subjects),
                    )
                    if page_incomplete(page):
                        incomplete.add(alias)
                    if any(item.check_transcription for item in page.items):
                        check_equations.add(alias)
                    return alias, to_material(page, alias)
                result = await self._call(
                    "extract",
                    alias,
                    EXTRACT_INSTRUCTIONS,
                    {**common, "materials": [alias]},
                    MaterialResult,
                    [(alias, path)] if path is not None else [],
                    extraction_deadline,
                    lambda value: self._validate_material(value, aliases, subjects),
                )
                return alias, result

        tasks = [asyncio.create_task(extract(a, p)) for a, p in materials.items()]
        if data.text and data.text.strip():
            tasks.append(asyncio.create_task(extract("t", None)))
        try:
            # Keep independent successful units even when another fails.
            results = await asyncio.gather(*tasks, return_exceptions=True)
        except BaseException:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            raise
        failed_pages: dict[str, StageFailure] = {}
        for alias, result in zip([*materials, "t"], results, strict=False):
            if (
                by_question
                and isinstance(result, StageFailure)
                and result.reason in _ISOLATABLE_PHOTO_ERRORS
            ):
                failed_pages[alias] = result
                incomplete.add(alias)
                continue
            if isinstance(result, BaseException):
                raise result
        extracted = dict(result for result in results if isinstance(result, tuple))
        if failed_pages:
            if not any(r.items for r in extracted.values()):
                raise next(iter(failed_pages.values()))
            for alias in failed_pages:
                extracted[alias] = MaterialResult(
                    status="unreadable", needs_context=False, excerpt="", items=[]
                )
        pending = [a for a, r in extracted.items() if r.needs_context]
        groups: list[set[str]] = []
        unresolved_materials: list[str] = []
        ordered = list(materials)
        for alias in pending:
            if alias == "t":
                group = set(ordered[:3]) | {"t"}
            else:
                index = ordered.index(alias)
                group = set(ordered[max(0, index - 1) : index + 2])
                if "t" in extracted:
                    group.add("t")
            if len(group) < 2:
                # The original-source audit can retain supported goals without inventing a page.
                unresolved_materials.append(alias)
                continue
            if len(group - {"t"}) > 3:
                raise StageFailure("coverage", stage="group", unit=alias)
            if not any(group <= existing for existing in groups):
                groups.append(group)
        if by_question and len(groups) > 2:
            incomplete.update(a for group in groups[2:] for a in group if a in pending)
            groups = groups[:2]
        if len(groups) > 2:
            raise StageFailure("capacity", stage="group", unit="groups")
        for index, group in enumerate(groups):

            def validate_group(value: MaterialResult, aliases: set[str] = group) -> None:
                self._validate_material(value, aliases, subjects)
                if value.needs_context:
                    raise StageFailure("coverage")
                unresolved = {a for a in aliases if extracted[a].needs_context}
                covered = {a for item in value.items for a in item.materials}
                if not unresolved <= covered:
                    raise StageFailure("coverage")

            try:
                enriched = await self._call(
                    "group",
                    f"group{index}",
                    EXTRACT_INSTRUCTIONS,
                    {
                        **common,
                        "materials": sorted(group),
                        "required_materials": sorted(
                            a for a in group if extracted[a].needs_context
                        ),
                        "excerpts": {a: extracted[a].excerpt for a in group},
                    },
                    MaterialResult,
                    [(a, materials[a]) for a in sorted(group) if a in materials],
                    extraction_deadline,
                    validate_group,
                )
            except StageFailure as exc:
                if not by_question or exc.reason not in _ISOLATABLE_PHOTO_ERRORS:
                    raise
                incomplete.update(a for a in group if extracted[a].needs_context)
                continue
            # Keep already identified units; consolidation accounts for all candidates.
            extracted[f"group{index}"] = enriched
        candidates: dict[str, ExtractedPoint] = {}
        seen: set[str] = set()
        for material_result in extracted.values():
            for extracted_item in material_result.items:
                digest = fingerprint(extracted_item.model_dump())
                if digest not in seen:
                    seen.add(digest)
                    candidates[f"c{len(candidates) + 1}"] = extracted_item
        if len(candidates) > 200:
            raise StageFailure("capacity", stage="extract", unit="materials")
        source_aliases = set(materials) | ({"t"} if "t" in extracted else set())
        mapped: dict[str, PhotoIdentity] = {}

        def validate_merge(
            value: ConsolidatedResult, *, corrected: frozenset[str] = frozenset()
        ) -> None:
            if len(value.model_dump_json().encode("utf-8")) > CONSOLIDATED_MAX_BYTES:
                raise StageFailure("validation", diagnostics=("stage.fields:byte_limit",))
            if _model_summary_errors(value.summary) or _has_runtime_uncertainty(
                value.uncertainties
            ):
                raise StageFailure("validation")
            members = [m for item in value.items for m in item.members] + [
                m for omission in value.omissions for m in omission.members
            ]
            identities = [
                (item.subject, normalize_knowledge_name(item.name)) for item in value.items
            ]
            if len(identities) != len(set(identities)):
                raise StageFailure("validation")
            if len(members) != len(set(members)) or set(members) != set(candidates):
                raise StageFailure("coverage")
            if by_question:
                validate_goals(value, candidates, corrected=corrected)
                if any(len({mapped.get(k) for k in item.members}) > 1 for item in value.items):
                    raise StageFailure("validation")
            evidence = {entry.key: entry for entry in value.evidence}
            if len(evidence) != len(value.evidence) or any(
                entry.material not in source_aliases or not entry.detail.strip()
                for entry in value.evidence
            ):
                raise StageFailure("validation", diagnostics=("stage.evidence:reference",))
            for item in value.items:
                if (
                    not normalize_knowledge_name(item.name)
                    or not item.category.strip()
                    or not item.review_method.strip()
                ):
                    raise StageFailure("validation")
                if (
                    item.subject not in subjects
                    or len(item.evidence_keys) != len(set(item.evidence_keys))
                    or not set(item.evidence_keys) <= evidence.keys()
                    or (
                        item.teaching_scope is not None
                        and item.teaching_scope.focus_evidence_key not in item.evidence_keys
                    )
                ):
                    raise StageFailure("validation", diagnostics=("stage.items:reference",))
            if any(not omission.basis.strip() for omission in value.omissions):
                raise StageFailure("validation", diagnostics=("stage.omissions.basis:blank",))
            checks = {check.material: check for check in value.source_checks}
            if len(checks) != len(value.source_checks) or checks.keys() != source_aliases:
                raise StageFailure("coverage", diagnostics=("stage.source_checks:reference",))
            for material, check in checks.items():
                actual = {
                    f"i{index}"
                    for index, item in enumerate(value.items)
                    if any(evidence[key].material == material for key in item.evidence_keys)
                }
                if (
                    not check.basis.strip()
                    or len(check.item_aliases) != len(set(check.item_aliases))
                    or set(check.item_aliases) != actual
                    or (check.disposition == "covered") != bool(actual)
                ):
                    raise StageFailure("validation", diagnostics=("stage.source_checks:reference",))

        candidate_payload = {k: v.model_dump() for k, v in candidates.items()}
        with_curriculum = getattr(self.provider, "curriculum_research", None) is not None
        with_textbook = isinstance(
            getattr(self.provider, "curriculum_research", None), TextbookResearch
        )
        merge_instructions = MERGE_INSTRUCTIONS + (
            (CURRICULUM_MATERIAL_CONTEXT_RULE if with_curriculum else "")
            + (TEXTBOOK_SCOPE_RULE if with_textbook and data.intake_authorized else "")
        )
        source_payload = {
            **common,
            "materials": list(materials) + (["t"] if "t" in extracted else []),
            "excerpts": {a: result.excerpt for a, result in extracted.items()},
            "source_digests": material_digests,
            "unresolved_materials": unresolved_materials,
            **({"curriculum_material_context": 1} if with_curriculum else {}),
        }
        source_images = list(materials.items())

        def review_items(value: ConsolidatedResult) -> dict[str, Any]:
            return {f"i{index}": item.model_dump() for index, item in enumerate(value.items)}

        def review_omissions(value: ConsolidatedResult) -> dict[str, Any]:
            return {f"o{index}": item.model_dump() for index, item in enumerate(value.omissions)}

        standards = getattr(self.provider, "question_standards", None)
        plan = None
        if by_question:
            if not candidates:
                raise StageFailure("unreadable", stage="extract", unit="materials")
            incomplete.update(unresolved_materials)
            partition = {key: [key] for key in candidates}
            if len(candidates) > 1:

                def validate_partition(value: GroupPlan) -> None:
                    build_groups(candidates, value)

                try:
                    grouped = await self._call(
                        "group",
                        "question-groups",
                        GROUP_INSTRUCTIONS,
                        {"questions": candidate_payload},
                        GroupPlan,
                        [],
                        deadline,
                        validate_partition,
                    )
                    partition = build_groups(candidates, grouped)
                except StageFailure as exc:
                    if exc.reason not in _ISOLATABLE_PHOTO_ERRORS:
                        raise
                    self.trace.warning("analysis_question_partition", reason=exc.reason)
            refs = await find_references(
                candidates,
                partition,
                data.curriculum_grade,
                standards,
                min(monotonic() + MAX_SECONDS, deadline - CURRICULUM_HISTORY_RESERVE_SECONDS),
                self.trace,
                identities=mapped if lookup is not None else None,
            )
            self.trace.info(
                "analysis_question_groups",
                target_count=len(candidates),
                group_count=len(partition),
                source_count=len(refs),
            )

            def materialize(value: KnowledgePlan) -> ConsolidatedResult:
                return assemble(value, candidates, partition, refs, source_aliases)

            proposed = await self._call(
                "merge",
                "merge",
                PLAN_INSTRUCTIONS
                + ("已经定位的组见 fixed_groups。不得与其他组混合，保留其名称。" if mapped else ""),
                {
                    **source_payload,
                    "questions": candidate_payload,
                    "groups": partition,
                    **(
                        {"fixed_groups": {k: mapped[k].name for k in partition if k in mapped}}
                        if mapped
                        else {}
                    ),
                    "standards": {k: [s.text for s in sources] for k, sources in refs.items()},
                },
                KnowledgePlan,
                source_images,
                deadline,
                lambda value: validate_merge(
                    materialize(bind_plan(value, partition, mapped, candidates))
                ),
            )
            plan = bind_plan(proposed, partition, mapped, candidates)
            merged = materialize(plan)
        else:
            merged = await self._call(
                "merge",
                "merge",
                merge_instructions,
                {**source_payload, "candidates": candidate_payload},
                ConsolidatedResult,
                source_images,
                deadline,
                validate_merge,
            )

        async def review_quality(
            value: ConsolidatedResult, *, unit: str, previous_review: dict[str, Any] | None = None
        ) -> QualityReviewResult:
            item_aliases = review_items(value).keys()
            aliases = item_aliases | review_omissions(value).keys() | source_aliases | {"q"}

            def validate_review(review: QualityReviewResult) -> None:
                if review.passed != (not review.issues):
                    raise StageFailure("validation")
                identities: set[tuple[str, tuple[str, ...]]] = set()
                for issue in review.issues:
                    if len(issue.items) != len(set(issue.items)) or not set(issue.items) <= aliases:
                        raise StageFailure("validation")
                    if not issue.basis.strip():
                        raise StageFailure("validation", diagnostics=("stage.issues.basis:blank",))
                    if issue.code == "should_merge" and (
                        len(issue.items) < 2 or not set(issue.items) <= item_aliases
                    ):
                        raise StageFailure(
                            "validation", diagnostics=("stage.issues.items:reference",)
                        )
                    if issue.code == "over_merged" and not set(issue.items) <= item_aliases:
                        raise StageFailure(
                            "validation", diagnostics=("stage.issues.items:reference",)
                        )
                    identity = (issue.code, tuple(sorted(issue.items)))
                    if identity in identities:
                        raise StageFailure("validation")
                    identities.add(identity)

            result = await self._call(
                "review",
                unit,
                (QUESTION_REVIEW if by_question else REVIEW_INSTRUCTIONS)
                + (TEXTBOOK_SCOPE_RULE if with_textbook else ""),
                {
                    **source_payload,
                    "candidates": candidate_payload,
                    "summary": value.summary,
                    "uncertainties": value.uncertainties,
                    "evidence": [entry.model_dump() for entry in value.evidence],
                    "source_checks": [check.model_dump() for check in value.source_checks],
                    "final_items": review_items(value),
                    "final_omissions": review_omissions(value),
                    **({"previous_review": previous_review} if previous_review else {}),
                },
                QualityReviewResult,
                source_images,
                deadline,
                validate_review,
            )
            named = {alias for issue in result.issues for alias in issue.items}
            self.trace.info(
                "analysis_quality_review",
                stage="review",
                unit=unit,
                revision=PIPELINE_REVISION,
                issue_count=len(result.issues),
                target_count=len(named & item_aliases),
                source_count=len(source_aliases),
                global_issue_count=sum(
                    bool(set(issue.items) & (source_aliases | {"q"})) for issue in result.issues
                ),
                validation_codes=[f"quality.{issue.code}" for issue in result.issues],
            )
            return result

        quality = await review_quality(merged, unit="review0")
        if not quality.passed:
            previous_items, previous_omissions = review_items(merged), review_omissions(merged)
            previous_evidence = {entry.key: entry.model_dump() for entry in merged.evidence}
            scope = correction_scope(merged, quality, candidates)
            self.trace.info(
                "analysis_correction_scope",
                stage="merge",
                unit="merge-correction",
                revision=PIPELINE_REVISION,
                group_count=len(scope.groups),
                target_count=len(scope.editable_aliases),
            )

            def validate_correction(value: CorrectionResult) -> None:
                validate_merge(
                    apply_correction(merged, scope, value), corrected=scope.allowed_members
                )

            issues = [issue.model_dump() for issue in quality.issues]
            previous_review = {
                "previous_items": previous_items,
                "previous_omissions": previous_omissions,
                "previous_evidence": list(previous_evidence.values()),
                "previous_source_checks": [check.model_dump() for check in merged.source_checks],
                "previous_summary": merged.summary,
                "previous_uncertainties": merged.uncertainties,
                "issues": issues,
            }
            # Restore the first reviewed snapshot if a targeted repair is invalid.
            original, initial_review = merged, quality
            try:
                replacement = await self._call(
                    "merge",
                    "merge-correction",
                    "\n".join(
                        [merge_instructions, CORRECTION_INSTRUCTIONS]
                        + ([QUESTION_BOUNDARY] if by_question else [])
                        + ([GROUPED_CORRECTION_INSTRUCTIONS] if scope.groups else [])
                    ),
                    {
                        **source_payload,
                        "candidates": candidate_payload,
                        "previous_items": previous_items,
                        "previous_omissions": previous_omissions,
                        "previous_evidence": list(previous_evidence.values()),
                        "previous_source_checks": [
                            check.model_dump() for check in merged.source_checks
                        ],
                        "previous_summary": merged.summary,
                        "previous_uncertainties": merged.uncertainties,
                        "review_issues": issues,
                        "correction_scope": scope.model_payload(),
                    },
                    CorrectionResult,
                    source_images,
                    deadline,
                    validate_correction,
                )
                merged = apply_correction(merged, scope, replacement)
                quality = await review_quality(
                    merged, unit="review1", previous_review=previous_review
                )
            except StageFailure as exc:
                if not by_question or exc.reason not in _ISOLATABLE_PHOTO_ERRORS:
                    raise
                merged, quality = original, initial_review
            if not quality.passed:
                self.trace.warning(
                    "analysis_stage_failed",
                    stage="review",
                    unit="review1",
                    revision=PIPELINE_REVISION,
                    reason="quality",
                    validation_codes=[f"quality.{issue.code}" for issue in quality.issues],
                )
                if not by_question:
                    raise StageFailure(
                        "quality",
                        retryable=False,
                        stage="review",
                        unit="review1",
                        diagnostics=tuple(f"quality.{issue.code}" for issue in quality.issues),
                    )
                merged = retain_reviewed(merged, quality)
                validate_merge(merged, corrected=scope.allowed_members)
        if not merged.items:
            raise StageFailure("coverage", retryable=False, stage="review", unit="empty_proposal")

        if plan is not None and standards is not None:
            alignments = align_references(
                plan, partition, refs, merged, materialize(plan), data.curriculum_grade
            )
        else:
            alignments = await self._curriculum_alignments(data, merged, deadline)
        curriculum_names = self._curriculum_names(merged.items, alignments)

        direct: dict[int, PhotoIdentity] = {}
        bindings: dict[str, ExistingKnowledgeContext] = {}
        if plan is not None and mapped and lookup is not None:
            direct = reviewed_identities(mapped, candidates, materialize(plan), merged)
            if direct:
                bindings = await stage_io(partial(lookup, frozenset(direct.values())), deadline)
        if by_question:
            self.trace.info(
                "analysis_question_identity",
                target_count=len(merged.items),
                group_count=sum(k in mapped for k in partition),
                result_count=len(direct),
                request_count=len(merged.items) - len(direct),
            )

        # Exact bindings stay out of the history prompt and do not consume tool calls.
        options: dict[str, dict[str, Any]] = {}
        option_facts: dict[str, dict[str, Any]] = {}
        option_aliases: dict[tuple[str, str | None, str | None], str] = {}
        decision_inputs = []
        history_calls = 0

        async def query_history(request: HistorySearchRequest) -> None:
            nonlocal history_calls
            if history_calls >= 20:
                raise StageFailure("capacity", stage="match", unit="history_queries")
            history_calls += 1
            await stage_io(partial(search, request), deadline)
            if len({known.knowledge_id for known in data.existing_knowledge}) > 100:
                raise StageFailure("capacity", stage="match", unit="history_results")

        directory = {entry.key: entry for entry in merged.evidence}

        def current_facts(index: int) -> dict[str, Any]:
            item = merged.items[index]
            return {
                "subject": item.subject,
                "name": item.name,
                **(
                    {"curriculum_name": curriculum_names[index]}
                    if index in curriculum_names
                    else {}
                ),
                "review_method": item.review_method,
                "direct_evidence": [
                    {
                        "materials": [directory[key].material],
                        "detail": directory[key].detail,
                        "confidence": item.confidence,
                    }
                    for key in item.evidence_keys
                ],
            }

        def register_option(kind: str, name: str, value) -> str:
            identity = (kind, value.knowledge_id, getattr(value, "review_id", None))
            if identity not in option_aliases:
                if len(option_aliases) >= 420:
                    raise StageFailure("capacity", stage="match", unit="history_options")
                alias = {"same_day": "s", "today_review": "t", "history_item": "h"}[kind] + str(
                    len(option_aliases)
                )
                context = next(
                    (k for k in data.existing_knowledge if k.knowledge_id == value.knowledge_id),
                    None,
                )
                evidence = context.evidence if context else getattr(value, "evidence", None) or ""
                option_aliases[identity] = alias
                option_facts[alias] = {
                    "id": alias,
                    "kind": kind,
                    "subject": value.subject_name,
                    "name": name,
                    "review_method": context.review_method if context else "",
                    "evidence": evidence[:4000],
                    "evidence_complete": bool(evidence)
                    and len(evidence) <= 4000
                    and (context.coverage_evidence_complete if context else False),
                }
            return option_aliases[identity]

        def bound_history_payload(payload: dict[str, Any], histories: list[dict[str, Any]]) -> None:
            # Never truncate the current learning target; explicitly mark reduced history evidence.
            while len(json.dumps(payload, ensure_ascii=False).encode()) > 512 * 1024:
                longest = max(histories, key=lambda item: len(item["evidence"]), default=None)
                if longest is None or not longest["evidence"]:
                    raise StageFailure("capacity", stage="match", unit="history_payload")
                longest["evidence"] = longest["evidence"][: len(longest["evidence"]) // 2]
                longest["evidence_complete"] = False

        for index, item in enumerate(merged.items):
            if index in direct:
                continue
            curriculum_name = curriculum_names.get(index)
            keywords = tuple(
                dict.fromkeys(
                    name[:40]
                    for name in (
                        item.name,
                        curriculum_name,
                        *(
                            (DECOMPOSITION_NAME, "分解", "分与合")
                            if is_number_decomposition(item.subject, item.name, item.category)
                            else ()
                        ),
                    )
                    if name and normalize_knowledge_name(name[:40])
                )
            ) or (item.name[:40],)
            request = HistorySearchRequest(
                candidate_key=DECOMPOSITION_NAME
                if is_number_decomposition(item.subject, item.name, item.category)
                else curriculum_name or item.name,
                subject_name=item.subject,
                keywords=keywords,
                original_name=item.name
                if curriculum_name
                or is_number_decomposition(item.subject, item.name, item.category)
                else None,
            )
            await query_history(request)
            candidate_options: dict[str, Any] = {}
            for known in data.same_day_learning:
                if known.subject_name == item.subject:
                    option_alias = register_option("same_day", known.name, known)
                    candidate_options[option_alias] = {
                        "kind": "same_day",
                        "name": known.name,
                        "value": known,
                    }
            for known_review in data.review_candidates().values():
                if known_review.subject_name == item.subject:
                    option_alias = register_option(
                        known_review.match_kind, known_review.knowledge_name, known_review
                    )
                    candidate_options[option_alias] = {
                        "kind": known_review.match_kind,
                        "name": known_review.knowledge_name,
                        "value": known_review,
                    }
            if len(candidate_options) > 320:
                raise StageFailure("capacity")
            if by_question and not candidate_options:
                continue
            alias = f"i{index}"
            options[alias] = candidate_options
            decision_inputs.append(
                {
                    "candidate": alias,
                    **current_facts(index),
                    "options": list(candidate_options),
                }
            )

        def validate_matches(value: MatchingResult) -> None:
            aliases = [d.candidate for d in value.decisions]
            if len(aliases) != len(set(aliases)) or set(aliases) != set(options):
                raise StageFailure("coverage")
            for choice in value.decisions:
                if choice.match is not None and choice.match not in options[choice.candidate]:
                    raise StageFailure("validation")

        matching_payload = {"candidates": decision_inputs, "options": option_facts}
        bound_history_payload(matching_payload, list(option_facts.values()))
        matched = (
            await self._call(
                "match",
                "match",
                MATCH_INSTRUCTIONS + (CURRICULUM_ALIAS_RULE if curriculum_names else ""),
                matching_payload,
                MatchingResult,
                [],
                deadline,
                validate_matches,
                cache_input={
                    k: {a: v["value"].model_dump() for a, v in choices.items()}
                    for k, choices in options.items()
                },
            )
            if decision_inputs
            else None
        )
        choices = matched.decisions if matched else []
        if any(choice.uncertain for choice in choices):
            raise StageFailure("validation", stage="match", unit="match")
        decisions = {d.candidate: d for d in choices}
        # An explicit same-day review may need an ID lookup. Validate the name it
        # actually resolves to before accepting it, rather than the earlier snapshot.
        if explicit_same_day_review(data.text):
            for decision in choices:
                choice = options[decision.candidate].get(decision.match or "")
                if choice is None or choice["kind"] != "same_day":
                    continue
                knowledge_id = choice["value"].knowledge_id
                resolved = next(
                    (
                        r
                        for r in data.review_candidates().values()
                        if r.knowledge_id == knowledge_id
                    ),
                    None,
                )
                if resolved is None:
                    item = merged.items[int(decision.candidate[1:])]
                    await query_history(
                        HistorySearchRequest(
                            candidate_key=item.name,
                            subject_name=item.subject,
                            keywords=(item.name[:40],),
                            knowledge_id=knowledge_id,
                        )
                    )
                    resolved = next(
                        (
                            r
                            for r in data.review_candidates().values()
                            if r.knowledge_id == knowledge_id
                        ),
                        None,
                    )
                if resolved is None or resolved.subject_name != choice["value"].subject_name:
                    raise StageFailure("validation", stage="match", unit="same_day_identity")
                resolved_match_alias = decision.match
                assert resolved_match_alias is not None
                resolved_alias = register_option(
                    resolved.match_kind, resolved.knowledge_name, resolved
                )
                options[decision.candidate][resolved_match_alias] = {
                    "kind": resolved.match_kind,
                    "name": resolved.knowledge_name,
                    "value": resolved,
                }
                option_facts[resolved_match_alias] = {
                    **option_facts[resolved_alias],
                    "id": resolved_match_alias,
                }
        selected = {d.candidate: d.match for d in choices if d.match is not None}
        if selected:
            reuse_payload: dict[str, Any] = {
                "matches": [
                    {
                        "candidate": alias,
                        "match": match,
                        "current": current_facts(int(alias[1:])),
                        "selected": option_facts[match],
                    }
                    for alias, match in selected.items()
                ]
            }
            bound_history_payload(
                reuse_payload, [row["selected"] for row in reuse_payload["matches"]]
            )

            def validate_reuse(value: ReuseReviewResult) -> None:
                aliases = [decision.candidate for decision in value.decisions]
                if len(aliases) != len(set(aliases)) or set(aliases) != set(selected):
                    raise StageFailure("coverage")
                for decision in value.decisions:
                    if decision.match != selected[decision.candidate]:
                        raise StageFailure("validation")
                    if decision.verdict != "accept" and not decision.basis.strip():
                        raise StageFailure(
                            "validation", diagnostics=("stage.decisions.basis:blank",)
                        )

            reuse = await self._call(
                "reuse",
                "reuse",
                REUSE_INSTRUCTIONS + (CURRICULUM_ALIAS_RULE if curriculum_names else ""),
                reuse_payload,
                ReuseReviewResult,
                [],
                deadline,
                validate_reuse,
            )
            for reuse_decision in reuse.decisions:
                if reuse_decision.verdict == "uncertain":
                    self.trace.warning(
                        "analysis_stage_failed",
                        stage="reuse",
                        unit="reuse",
                        revision=PIPELINE_REVISION,
                        reason="validation",
                    )
                    raise StageFailure("validation", retryable=False, stage="reuse", unit="reuse")
                if reuse_decision.verdict == "reject":
                    decisions[reuse_decision.candidate].match = None
        final: dict[str, list[ModelLearningItem]] = {s: [] for s in subjects}
        uncertainties = list(merged.uncertainties)
        if incomplete:
            pages = "、".join(
                "文字说明" if a == "t" else f"照片{a[1:]}" for a in sorted(incomplete)
            )
            uncertainties.insert(0, f"{pages}有内容待补充，请核对题目和知识点。")
            if check_equations:
                sources = "、".join(f"照片{a[1:]}" for a in sorted(check_equations))
                uncertainties[0] += f"{sources}有填空算式两端数字重复，请对照原图核对划改。"
        valid_new_names: set[tuple[str, str]] = set()
        direct_new: dict[tuple[str, str], str] = {}
        if bindings:
            present = {known.knowledge_id for known in data.existing_knowledge}
            data.existing_knowledge.extend(
                row for row in bindings.values() if row.knowledge_id not in present
            )
            if len(data.existing_knowledge) > 100:
                raise StageFailure("capacity", stage="match", unit="history_results")
        reviews_by_id = {r.knowledge_id: r for r in data.review_candidates().values()}
        today_ids = {r.knowledge_id for r in data.same_day_learning}
        new_content: dict[tuple[str, str], CurriculumContent] = {}
        review_content: dict[str, CurriculumContent] = {}
        for index, item in enumerate(merged.items):
            alias = f"i{index}"
            selection = decisions.get(alias)
            chosen = options[alias].get(selection.match or "") if selection else None
            resolved_identity = direct.get(index)
            if resolved_identity and (bound := bindings.get(resolved_identity.key)):
                if bound.knowledge_id in today_ids and not explicit_same_day_review(data.text):
                    uncertainties.append(f"{item.name}当天已确认，已省略重复材料。")
                    continue
                existing = reviews_by_id[bound.knowledge_id]
                chosen = {
                    "kind": existing.match_kind,
                    "name": existing.knowledge_name,
                    "value": existing,
                }
            decomposition = is_number_decomposition(item.subject, item.name, item.category)
            if (
                decomposition
                and chosen
                and not is_number_decomposition(item.subject, chosen["name"])
            ):
                chosen = None
            if chosen and chosen["kind"] == "same_day" and not decomposition:
                uncertainties.append(f"{item.name}当天已确认，已省略重复材料。")
                continue
            evidence = [
                ModelEvidenceReference(
                    source="parent_text" if directory[key].material == "t" else "image",
                    image_index=None
                    if directory[key].material == "t"
                    else int(directory[key].material[1:]),
                    detail=directory[key].detail,
                )
                for key in item.evidence_keys
            ]
            # New decomposition evidence always reaches confirmation, including a later
            # number on the same day. Identity resolution runs under the confirmation lock.
            if decomposition:
                chosen = None
            matched_review = chosen["value"] if chosen else None
            name = item.name
            if decomposition:
                name = DECOMPOSITION_NAME
            elif matched_review:
                name = matched_review.knowledge_name
            elif not resolved_identity and (curriculum_name := curriculum_names.get(index)):
                # A history candidate can share the proposed alias yet differ in learning scope.
                # Keep the original name so confirmation cannot silently reuse that older ID.
                alias_key = normalize_knowledge_name(curriculum_name)
                if not any(
                    normalize_knowledge_name(option["name"]) == alias_key
                    for option in options.get(alias, {}).values()
                ):
                    name = curriculum_name
            key = (item.subject, normalize_knowledge_name(name))
            if matched_review is None:
                if key in direct_new or (resolved_identity and key in valid_new_names):
                    raise StageFailure("validation", stage="match", unit="identity_collision")
                if resolved_identity:
                    direct_new[key] = resolved_identity.key
                valid_new_names.add(key)
            if index in alignments:
                content = alignments[index].content
                if matched_review:
                    review_key = review_candidate_key(matched_review)
                    if (
                        review_key not in review_content
                        or review_content[review_key].status == "unverified"
                    ):
                        review_content[review_key] = content
                else:
                    new_content[key] = content
            final[item.subject].append(
                ModelLearningItem(
                    kind=chosen["kind"] if chosen else "new",
                    name=name,
                    review_id=matched_review.review_id if matched_review else None,
                    existing_knowledge_id=matched_review.knowledge_id if matched_review else None,
                    category=DECOMPOSITION_CATEGORY if decomposition else item.category,
                    display_kind=item.display_kind,
                    review_method=item.review_method,
                    estimated_minutes=item.estimated_minutes,
                    direct_evidence=evidence,
                    context_used=[],
                    confidence=item.confidence,
                )
            )
        # Distinct extracted names can resolve to one canonical history item. Preserve
        # every source before the public validator deduplicates review identities.
        for subject, items in final.items():
            unique: dict[tuple[str, str], ModelLearningItem] = {}
            for assembled in items:
                key = (
                    assembled.kind,
                    assembled.existing_knowledge_id or normalize_knowledge_name(assembled.name),
                )
                if key not in unique:
                    unique[key] = assembled
                else:
                    kept = unique[key]
                    kept.direct_evidence.extend(
                        e for e in assembled.direct_evidence if e not in kept.direct_evidence
                    )
                    if len(kept.direct_evidence) > 20:
                        raise StageFailure("capacity")
            final[subject] = list(unique.values())
        proposal = data.validate_model_result(
            ModelAnalysisResult(
                summary=merged.summary,
                source="图片记录" if materials else "手动记录",
                subjects=final,
                uncertainties=uncertainties[:20],
            ),
            # This is an internal server-owned decision, never a model/transport field.
            # A name collision cannot overturn reviewed non-equivalence or null matching.
            verified_new_keys=frozenset(valid_new_names),
        )
        proposal._incomplete_sources = bool(by_question and (incomplete or merged.omissions))
        for index, point in enumerate(proposal.knowledge_points):
            identity_key = direct_new.get(
                (point.subject_name or proposal.subject_name, normalize_knowledge_name(point.name))
            )
            if identity_key:
                proposal._photo_identities[index] = identity_key
        if by_question and duplicates:
            for first, copies in duplicates.items():
                for number in copies:
                    if (
                        sha256(data.image_paths[number - 1].read_bytes()).hexdigest()
                        != material_digests[f"m{first}"]
                    ):
                        raise StageFailure("input", retryable=False)
            for point in proposal.knowledge_points:
                for source in list(point.direct_evidence):
                    if source.image_index is None or source.image_index not in duplicates:
                        continue
                    for page_index in duplicates[source.image_index]:
                        if len(point.direct_evidence) < 20:
                            point.direct_evidence.append(
                                source.model_copy(update={"image_index": page_index})
                            )
                        else:
                            proposal._incomplete_sources = True
                            proposal.uncertainties = [
                                "重复照片较多，部分来源未展开。",
                                *proposal.uncertainties[:19],
                            ]
                            break
        notes: list[CurriculumNote] = []
        proposal._ai_supplement_enabled = bool(
            data.intake_authorized
            and (data.text and data.text.strip() or data.image_paths)
            and getattr(self.provider, "ai_knowledge_supplement_enabled", False)
        )
        hints_by_key = {
            (item.subject, normalize_knowledge_name(item.name)): alignments[index].textbook_hint
            for index, item in enumerate(merged.items)
            if index in alignments and alignments[index].textbook_hint is not None
        }
        for index, point in enumerate(proposal.knowledge_points):
            subject = point.subject_name or proposal.subject_name
            if hint := hints_by_key.get((subject, normalize_knowledge_name(point.name))):
                proposal._textbook_hints[index] = dict(hint)
            if point_content := new_content.get((subject, normalize_knowledge_name(point.name))):
                notes.append(
                    CurriculumNote(
                        **point_content.model_dump(),
                        id=uuid4().hex,
                        knowledge_index=index,
                        name=point.name,
                        subject_name=subject,
                    )
                )
        for match in proposal.todo_matches:
            if match_content := review_content.get(review_candidate_key(match)):
                notes.append(
                    CurriculumNote(
                        **match_content.model_dump(),
                        id=uuid4().hex,
                        review_id=match.review_id,
                        knowledge_id=match.knowledge_id,
                        name=match.knowledge_name,
                        subject_name=match.subject_name or proposal.subject_name,
                    )
                )
        while curriculum_note_bytes(notes, reserve_confirmation=True) > CURRICULUM_MAX_BYTES:
            notes.pop()
        proposal._curriculum_notes = notes
        await propose_coverage(
            self.provider, proposal, data.existing_knowledge, deadline, self.trace
        )
        return proposal
