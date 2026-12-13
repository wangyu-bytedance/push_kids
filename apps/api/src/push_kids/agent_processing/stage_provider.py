"""Ark structured calls with absolute deadlines and a process-wide request bound."""

from __future__ import annotations

import asyncio
import base64
import json
from pathlib import Path
from time import monotonic
from typing import Any

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    DefaultAsyncHttpxClient,
)
from pydantic import BaseModel, ValidationError

from push_kids.agent_processing.contracts import AnalysisCapabilityError
from push_kids.agent_processing.curriculum import CurriculumResearch
from push_kids.agent_processing.curriculum_kebiao import KebiaoSearch
from push_kids.agent_processing.curriculum_search import CurriculumSearch
from push_kids.agent_processing.failures import StageFailure, schema_diagnostics
from push_kids.agent_processing.learning_photo_encoding import encode_learning_photo
from push_kids.agent_processing.request_limits import REQUEST_SLOTS as _REQUEST_SLOTS
from push_kids.agent_processing.review_material_provider import skill_instructions, skill_version
from push_kids.agent_processing.stage_contracts import TeachingScope
from push_kids.agent_processing.system_one_provider import SystemOneDecisionProvider
from push_kids.agent_processing.telemetry import AnalysisTrace
from push_kids.agent_processing.textbook_chapter import REVISION, TextbookResearch
from push_kids.platform.config import Settings

_REVIEW_MATERIAL_SKILLS = {
    "merge": "push-kids-identify-knowledge",
    "match": "push-kids-match-knowledge",
}


class StagedArkProvider:
    """No DB ownership; every request is stateless and returns a validated DTO."""

    question_first = True

    def __init__(self, settings: Settings):
        self.settings = settings
        self.coverage_enabled = settings.coverage_enabled
        self.model = settings.ark_model
        self.acceptance_provider = (
            SystemOneDecisionProvider(settings) if settings.system_one_enabled else None
        )
        self.ai_knowledge_supplement_enabled = settings.ai_knowledge_supplement_enabled
        self.curriculum_research: CurriculumResearch | TextbookResearch | None = None
        self.question_standards: KebiaoSearch | None = None
        if settings.curriculum_enabled:
            if settings.mcp_config is not None:
                self.question_standards = KebiaoSearch()
                self.curriculum_research = CurriculumResearch(self.question_standards)
            elif settings.curriculum_search_api_key is not None:
                search_key = settings.curriculum_search_api_key.get_secret_value().strip()
                if search_key:
                    self.curriculum_research = CurriculumResearch(CurriculumSearch(search_key))
        if settings.textbook_chapter_enabled or settings.ai_knowledge_supplement_enabled:
            self.question_standards = None  # Existing mutually exclusive textbook policy.
            self.curriculum_research = TextbookResearch(
                chapters_enabled=settings.textbook_chapter_enabled
                and settings.mcp_config is not None,
                supplement_enabled=settings.ai_knowledge_supplement_enabled,
            )
        self.concurrency = settings.analysis_concurrency
        self.parameter_revision = (
            f"{self.model}:disabled:4096:8192:"
            "review8192:match2048:reuse2048:queue-deadline:execute45-30"
        )
        if isinstance(self.curriculum_research, TextbookResearch):
            self.parameter_revision += (
                f":{REVISION}:chapter-{self.curriculum_research.chapters_enabled}"
                f":supplement-{self.ai_knowledge_supplement_enabled}"
            )
        self._review_material_instructions: dict[str, str] = {}
        if settings.review_materials_enabled:
            self._review_material_instructions = {
                stage: skill_instructions(name) for stage, name in _REVIEW_MATERIAL_SKILLS.items()
            }
            guide = self._review_material_instructions["merge"]
            _, heading, section = guide.partition("\n## 输出粒度\n")
            naming, end, _ = section.partition("\n## 输出\n")
            if not heading or not end or not naming.strip():
                raise StageFailure("config", retryable=False)
            self._review_material_instructions["review"] = (
                "核对知识名称时使用与生成阶段相同的题库命名约定。先从原始材料辨明实际考查目标，再对照名称和直接证据。"
                "约定允许将具体对象放在范围时，逐项核验这些对象都在本次证据中且能定位；"
                "名称含糊到无法区分目标、具体对象缺失、事实扩大或遗漏仍须指出。"
                "表里的示例只解释命名，不能证明本次学过的内容。仍仅返回当前复核 Schema。\n\n"
                + naming.strip()
            )
            self.parameter_revision += ":" + ":".join(
                f"{stage}-{skill_version(name)}" for stage, name in _REVIEW_MATERIAL_SKILLS.items()
            )

    async def generate_stage(
        self,
        stage: str,
        instructions: str,
        payload: dict[str, Any],
        schema: type[BaseModel],
        images: list[tuple[str, Path]],
        deadline: float,
        trace: AnalysisTrace,
    ) -> BaseModel:
        key = self.settings.ark_api_key
        if not key:
            raise StageFailure("config", retryable=False)
        limit = 45 if stage in {"extract", "group"} else 30
        started = monotonic()
        if deadline <= started:
            raise StageFailure("local_deadline")
        payload_text = json.dumps(payload, ensure_ascii=False)
        payload_bytes = len(payload_text.encode("utf-8"))
        if payload_bytes > 512 * 1024 or len(images) > 9:
            raise StageFailure("capacity", retryable=False)
        skill = self._review_material_instructions.get(stage)
        if skill:
            instructions = f"{instructions}\n\n{skill}"
        output_schema = schema.model_json_schema()
        merged_schema = output_schema.get("$defs", {}).get("MergedPoint")
        if isinstance(merged_schema, dict) and isinstance(
            self.curriculum_research, TextbookResearch
        ):
            # Keep the rollback provider contract unchanged. Only the new, flagged
            # stage admits an explicitly nullable teaching scope from the model.
            output_schema["$defs"]["TeachingScope"] = TeachingScope.model_json_schema()
            merged_schema["properties"]["teaching_scope"] = {
                "anyOf": [{"$ref": "#/$defs/TeachingScope"}, {"type": "null"}]
            }
            merged_schema["required"].append("teaching_scope")
        acquired = False
        try:
            # Queueing consumes the absolute budget; the network limit starts at acquisition.
            async with asyncio.timeout(deadline - started):
                while not _REQUEST_SLOTS.acquire(blocking=False):
                    await asyncio.sleep(0.01)
                acquired = True
                queued_ms = int((monotonic() - started) * 1000)
                execution_deadline = min(deadline, monotonic() + limit)
                if execution_deadline <= monotonic():
                    raise StageFailure("local_deadline")
                async with asyncio.timeout(execution_deadline - monotonic()):
                    content: list[dict[str, Any]] = [{"type": "input_text", "text": payload_text}]
                    image_bytes = 0
                    for alias, path in images:
                        encoding = asyncio.create_task(
                            asyncio.to_thread(
                                encode_learning_photo, path, self.settings.upload_max_bytes
                            )
                        )
                        try:
                            raw = await asyncio.shield(encoding)
                        except asyncio.CancelledError:
                            # Retain the shared request slot until the bounded decode finishes.
                            while not encoding.done():
                                try:
                                    await asyncio.shield(encoding)
                                except asyncio.CancelledError:
                                    continue
                                except Exception:
                                    break
                            raise
                        image_bytes += len(raw)
                        content.extend(
                            [
                                {"type": "input_text", "text": f"材料短编号 {alias}"},
                                {
                                    "type": "input_image",
                                    "image_url": "data:image/jpeg;base64,"
                                    + base64.b64encode(raw).decode(),
                                },
                            ]
                        )
                        del raw
                    request_bytes = 0

                    async def count_request(request: Any) -> None:
                        nonlocal request_bytes
                        request_bytes = len(request.content)

                    async with AsyncOpenAI(
                        base_url=self.settings.ark_base_url,
                        api_key=key.get_secret_value(),
                        max_retries=0,
                        timeout=max(0.001, execution_deadline - monotonic()),
                        http_client=DefaultAsyncHttpxClient(
                            event_hooks={"request": [count_request]}
                        ),
                    ) as client:
                        request: Any = dict(
                            model=self.model,
                            instructions=instructions,
                            input=[{"role": "user", "content": content}],
                            store=False,
                            max_output_tokens={
                                "extract": 4096,
                                "group": 4096,
                                "merge": 8192,
                                "review": 8192,
                                "match": 2048,
                                "reuse": 2048,
                                "coverage": 4096,
                                "curriculum_select": 1024,
                                "curriculum_summarize": 4096,
                            }[stage],
                            extra_body={"thinking": {"type": "disabled"}},
                            text={
                                "format": {
                                    "type": "json_schema",
                                    "name": stage,
                                    "strict": True,
                                    "schema": output_schema,
                                }
                            },
                        )
                        response = await client.responses.create(**request)
                usage = response.usage
                trace.info(
                    "analysis_stage_completed",
                    stage=stage,
                    duration_ms=int((monotonic() - started) * 1000),
                    queue_ms=queued_ms,
                    payload_bytes=payload_bytes,
                    image_bytes=image_bytes,
                    request_bytes=request_bytes,
                    input_tokens=usage.input_tokens if usage else None,
                    output_tokens=usage.output_tokens if usage else None,
                    reasoning_tokens=(
                        usage.output_tokens_details.reasoning_tokens
                        if usage and usage.output_tokens_details
                        else None
                    ),
                    status=response.status,
                    request_id=getattr(response, "_request_id", None),
                )
                if response.status != "completed":
                    raise StageFailure("incomplete")
                try:
                    return schema.model_validate_json(response.output_text)
                except ValidationError as exc:
                    raise StageFailure("validation", diagnostics=schema_diagnostics(exc)) from None
                except ValueError:
                    raise StageFailure(
                        "validation", diagnostics=("stage.fields:json_invalid",)
                    ) from None
        except (TimeoutError, APITimeoutError):
            raise StageFailure(
                "queue_deadline"
                if not acquired
                else "local_deadline"
                if monotonic() >= deadline
                else "provider_timeout"
            ) from None
        except APIStatusError as exc:
            status = exc.status_code
            if status == 400:
                # Preserve the existing public structured-output capability contract.
                raise AnalysisCapabilityError() from None
            reason = (
                "rate_limited"
                if status == 429
                else "auth"
                if status in {401, 403}
                else "provider_error"
                if status >= 500
                else "config"
            )
            raw_retry = exc.response.headers.get("retry-after", "0")
            retry = int(raw_retry) if raw_retry.isdigit() else 0
            trace.warning("analysis_stage_failed", stage=stage, reason=reason, http_status=status)
            raise StageFailure(
                reason, retryable=status == 429 or status >= 500, retry_after=retry
            ) from None
        except APIConnectionError:
            raise StageFailure("network") from None
        finally:
            if acquired:
                _REQUEST_SLOTS.release()
