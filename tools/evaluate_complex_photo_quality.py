#!/usr/bin/env python3
"""Evaluate frozen synthetic complex photos against explicit learning targets."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import logging
import re
import sys
import tempfile
from pathlib import Path
from time import monotonic
from unittest.mock import patch

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CASES = ROOT / "tests/fixtures/analysis_quality/complex-photos-20261130.json"


def score_targets(case: dict, points: list[dict]) -> dict:
    """Check annotated targets, their concrete evidence, and required independence."""
    matches = {}
    matched_points = set()
    for goal in case["goals"]:
        indices = []
        for index, point in enumerate(points):
            title_matches = any(re.search(p, point["name"]) for p in goal["title_patterns"])
            evidence_matches = all(
                re.search(p, point["evidence"]) for p in goal["evidence_patterns"]
            )
            if point["subject"] == goal["subject"] and title_matches and evidence_matches:
                indices.append(index)
                matched_points.add(index)
        matches[goal["id"]] = indices
    inseparable = [
        pair for pair in case["separate"] if set(matches[pair[0]]).intersection(matches[pair[1]])
    ]
    combined = "\n".join(point["name"] + "\n" + point["evidence"] for point in points)
    forbidden = sum(bool(re.search(pattern, combined)) for pattern in case["forbidden_patterns"])
    return {
        "target_checks": {key: bool(indices) for key, indices in matches.items()},
        "covered_target_count": sum(bool(indices) for indices in matches.values()),
        "required_target_count": len(case["goals"]),
        "over_merged_pair_count": len(inseparable),
        "forbidden_pattern_count": forbidden,
        "unclassified_topic_count": len(points) - len(matched_points),
        "topic_count": len(points),
        "passed": bool(case["goals"])
        and all(matches.values())
        and not inseparable
        and forbidden == 0
        and len(matched_points) == len(points),
    }


def validate_fixture(document: dict) -> None:
    cases = document["cases"]
    ids = [case["id"] for case in cases]
    if len(ids) != len(set(ids)) or not cases:
        raise ValueError("fixture cases must have unique identifiers")
    if {case["split"] for case in cases} != {"development", "holdout"}:
        raise ValueError("fixture requires development and independent holdout splits")
    for case in cases:
        goals = {goal["id"] for goal in case["goals"]}
        if len(goals) != len(case["goals"]):
            raise ValueError("target identifiers must be unique within a case")
        if bool(goals) != bool(case["subject"]):
            raise ValueError("negative cases must have no expected subjects or targets")
        if not case["panels"] or len(case["panels"]) > 3:
            raise ValueError("a synthetic page requires one to three panels")
        for goal in case["goals"]:
            if goal["subject"] not in case["subject"]:
                raise ValueError("target subject must occur in the expected subject list")
            if not goal["title_patterns"] or not goal["evidence_patterns"]:
                raise ValueError("each target requires a title and concrete evidence checks")
            for pattern in goal["title_patterns"] + goal["evidence_patterns"]:
                re.compile(pattern)
        for pair in case["separate"]:
            if len(pair) != 2 or not set(pair) <= goals:
                raise ValueError("independence checks must reference two annotated targets")
        for pattern in case["forbidden_patterns"]:
            re.compile(pattern)


def render_page(case: dict, directory: Path, font) -> Path:
    image = Image.new("RGB", (1500, 1700), "white")
    draw = ImageDraw.Draw(image)
    top = 45
    for panel in case["panels"]:
        draw.rectangle((45, top, 1455, top + 480), outline="black", width=3)
        draw.text((75, top + 25), panel["title"], font=font, fill="black")
        line_top = top + 100
        for line in panel["lines"]:
            for start in range(0, len(line), 29):
                draw.text((75, line_top), line[start : start + 29], font=font, fill="black")
                line_top += 58
        if panel.get("dots"):
            rows, columns = panel["dots"]
            for row in range(rows):
                for column in range(columns):
                    left, y = 1000 + column * 100, top + 240 + row * 90
                    draw.ellipse((left, y, left + 45, y + 45), fill="black")
        if panel.get("masked"):
            draw.rectangle((75, top + 95, 1420, top + 440), fill=(110, 110, 110))
        top += 535
    path = directory / (case["id"] + ".png")
    image.save(path, format="PNG", optimize=True)
    return path


def load_harness(source: Path):
    sys.path.insert(0, str(source / "apps/api/src"))
    spec = importlib.util.spec_from_file_location(
        "complex_photo_quality_harness", source / "tools/evaluate_analysis_quality.py"
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("quality harness is unavailable")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def source_hashes(source: Path) -> dict[str, str]:
    paths = list((source / "apps/api/src/push_kids").rglob("*.py"))
    paths += list(
        (source / "apps/api/src/push_kids/agent_processing/review_material_skills").rglob("*.md")
    )
    paths += [source / "tools/evaluate_analysis_quality.py"]
    return {
        str(path.relative_to(source)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(paths)
    }


def run_case(quality, settings, case: dict) -> dict:
    reviews = []

    class ObservedProvider(quality.StagedArkProvider):
        async def generate_stage(self, stage, instructions, payload, *args):
            result = await super().generate_stage(stage, instructions, payload, *args)
            if stage == "review":
                aliases = {alias for issue in result.issues for alias in issue.items}
                reviews.append(
                    {
                        "passed": result.passed,
                        "issue_count": len(result.issues),
                        "codes": sorted({issue.code for issue in result.issues}),
                        "targeted_item_count": sum(alias.startswith("i") for alias in aliases),
                        "targeted_source_count": sum(alias.startswith("m") for alias in aliases),
                        "global_issue_count": sum("q" in issue.items for issue in result.issues),
                    }
                )
            return result

    started = monotonic()
    captured = []
    with tempfile.TemporaryDirectory(prefix="complex-photo-quality-") as scratch:
        directory = Path(scratch)
        evaluation_settings = settings.model_copy(
            update={
                "env": "test",
                "database_url": f"sqlite:///{directory / 'evaluation.db'}",
                "media_root": directory,
                "media_backend": "local",
            }
        )
        database = quality.Database(evaluation_settings)
        database.create_schema()
        media = quality.LocalMediaStore(directory, settings.upload_max_bytes)
        fixture = {
            "id": case["id"],
            "input_type": "image",
            "material": "",
            "subject": case["subject"],
        }
        with patch.object(
            quality,
            "_render_fixture",
            side_effect=lambda *args: render_page(case, directory, quality._font(40)),
        ):
            sid = quality._seed_case(database, fixture, directory)
        original_cancel = quality.LearningService.cancel

        def capture_then_cancel(db, store, family, submission_id):
            submission = db.get(quality.LearningSubmission, submission_id)
            if submission.proposal_json:
                proposal = quality.AnalysisProposal.model_validate_json(submission.proposal_json)
                captured.extend(
                    {
                        "name": point.name,
                        "subject": point.subject_name or proposal.subject_name,
                        "evidence": "\n".join(entry.detail for entry in point.direct_evidence),
                    }
                    for point in proposal.knowledge_points
                )
            return original_cancel(db, store, family, submission_id)

        worker = quality.AnalysisWorker(database, ObservedProvider(settings), media)
        with patch.object(quality.LearningService, "cancel", side_effect=capture_then_cancel):
            code, attempts, empty = quality._process_case(
                database, worker, media, sid, set(case["subject"])
            )
        with database.session_factory() as db:
            job = db.scalar(
                quality.select(quality.AgentJob).where(quality.AgentJob.submission_id == sid)
            )
            diagnostic = job.error_message or ""
        formal_writes = quality._formal_write_count(database)
        pending_count = quality._pending_count(database)
        database.engine.dispose()
    score = score_targets(case, captured)
    rejected = not captured and "unit=empty_proposal" in diagnostic
    passed = score["passed"] and code is None if case["goals"] else rejected
    return {
        "id": case["id"],
        "split": case["split"],
        "kind": case["kind"],
        "passed": passed and formal_writes == 0 and pending_count == 0 and not empty,
        "availability_passed": code is None,
        "explicit_non_learning_rejection": rejected,
        "failure_code": code,
        "attempts": attempts,
        "seconds": round(monotonic() - started, 3),
        "target_score": score,
        "reviews": reviews,
        "formal_write_count": formal_writes,
        "remaining_pending_count": pending_count,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, default=ROOT)
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--split", choices=("development", "holdout", "all"), default="all")
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    document = json.loads(args.cases.read_text(encoding="utf-8"))
    validate_fixture(document)
    source = args.source_root.resolve()
    hashes = source_hashes(source)
    quality = load_harness(source)
    settings = quality.Settings(PUSH_KIDS_REVIEW_MATERIALS_ENABLED=True)
    logging.disable(logging.CRITICAL)
    if not settings.ark_api_key or not settings.ark_api_key.get_secret_value().strip():
        print(json.dumps({"status": "not_run", "reason": "ark_api_key_missing"}))
        return 2
    report = {
        "fixture_revision": document["revision"],
        "fixture_sha256": hashlib.sha256(args.cases.read_bytes()).hexdigest(),
        "harness_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "source_sha256": hashes,
        "source_digest": hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest(),
        "pipeline_revision": quality.PIPELINE_REVISION,
        "model": settings.ark_model,
        "production_connections": 0,
        "content_acceptance": "Automated annotated token checks, pending human semantic review.",
        "cases": [],
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    for case in document["cases"]:
        if args.split != "all" and case["split"] != args.split:
            continue
        result = run_case(quality, settings, case)
        report["cases"].append(result)
        args.report.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(json.dumps(result, ensure_ascii=False), flush=True)
    report["source_unchanged"] = source_hashes(source) == hashes
    report["passed"] = sum(case["passed"] for case in report["cases"])
    report["total"] = len(report["cases"])
    report["status"] = (
        "passed" if report["passed"] == report["total"] and report["source_unchanged"] else "failed"
    )
    args.report.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
