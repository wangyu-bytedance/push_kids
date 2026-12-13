"""Offline coverage audit. Never reads child media, annotations or provider responses.

Run as PYTHONPATH=apps/api/src python -m tools.evaluate_education [anonymous-bundle.json].
A row is one separately metered batch result at a given stage and stratum. Reuse
the run ID across its projections, not across retries, batches or independent trials.
This reports missing evidence and violations, never grants content acceptance.
"""

import argparse
import hashlib
import json
import re
from collections import defaultdict
from itertools import product
from math import ceil
from pathlib import Path
from typing import Annotated, Literal

from push_kids.material_analysis.contracts import Digest, EvaluationRow
from pydantic import BaseModel, ConfigDict, Field

Alias = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_.:-]{1,64}$")]
_MANIFEST = (
    Path(__file__).resolve().parents[1]
    / "specs/references/education-20261212/CORE-CASE-ASSETS.json"
)
_ARMS = ("baseline", "candidate")
_SKILLS = ("identify-knowledge", "analyze-wrong-questions")
_LAYERS = ("fixed", "live")
Key = tuple[str, str, int, str]


class Review(BaseModel):
    """Anonymous, human-reviewed status only. Gold and split hashes bind the whole set."""

    model_config = ConfigDict(strict=True, extra="forbid", hide_input_in_errors=True)
    asset_id: Alias
    source_sha: Digest
    family_alias: Alias
    split: Literal["regression", "development", "tuning", "blind"]
    labeler_alias: Alias
    reviewer_alias: Alias
    frozen: bool
    gold_sha: Digest
    split_sha: Digest


class Bundle(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", hide_input_in_errors=True)
    reviews: Annotated[list[Review], Field(max_length=66)]
    rows: Annotated[list[EvaluationRow], Field(max_length=100000)]
    rate_sha: Digest | None


def registered_assets() -> dict[str, str]:
    manifest = json.loads(_MANIFEST.read_bytes())
    assets = {row["asset_id"]: row["sha256"] for row in manifest["assets"]}
    if (
        manifest["case_set_revision"] != "EDU-CORE-CASESET-01"
        or len(manifest["assets"]) != 66
        or len(assets) != 66
        or len(set(assets.values())) != 66
    ):
        raise ValueError("invalid asset manifest")
    return assets


def _checked_reviews(assets: dict[str, str], reviews: list[Review]) -> dict[str, Review]:
    result: dict[str, Review] = {}
    families: dict[str, str] = {}
    seen: set[str] = set()
    hashes = {(r.gold_sha, r.split_sha) for r in reviews}
    if len(hashes) > 1:
        raise ValueError("inconsistent frozen inputs")
    for review in reviews:
        name = review.asset_id
        if name in seen or assets.get(name) != review.source_sha:
            raise ValueError("unregistered or duplicate asset")
        seen.add(name)
        family = review.family_alias
        if family.casefold() == "unresolved":
            raise ValueError("unresolved document family")
        # Explicit public anchors from the core test plan, not a complete blind split.
        if review.split != "regression" and (
            name.startswith(("CN-PDF-", "CN-NEW-", "MATH-NEW-", "H-EN-WS-"))
            or name
            in {
                "H-MATH-02",
                "H-MATH-04",
                "H-MATH-13",
                "H-CN-01",
                "H-CN-04",
                "H-CN-06",
                "H-CN-12",
                "H-CN-14",
            }
            or name in {f"H-CN-{i}" for i in range(21, 28)}
        ):
            raise ValueError("public anchor requires regression split")
        if families.setdefault(family, review.split) != review.split:
            raise ValueError("family crosses splits")
        if review.frozen and review.labeler_alias != review.reviewer_alias:
            result[name] = review
    pdf = {r.family_alias for r in reviews if r.asset_id.startswith("CN-PDF-")}
    if len(pdf) > 1:
        raise ValueError("PDF pages cannot be divided into unrelated families")
    return result


def _ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def _summarize(key: Key, rows: list[EvaluationRow]) -> tuple[dict, int]:
    # Projections of one batch carry identical resource usage. Count the batch once.
    unique = {row.run_id: row for row in rows}
    projected: dict[tuple[str, str], list[EvaluationRow]] = defaultdict(list)
    for row in rows:
        projected[row.stage, row.stratum].append(row)
    detail = []
    for (stage, stratum), group in sorted(projected.items()):
        tp, fp, fn = (sum(getattr(r, k) for r in group) for k in ("tp", "fp", "fn"))
        detail.append(
            dict(
                stage=stage,
                stratum=stratum,
                tp=tp,
                fp=fp,
                fn=fn,
                precision=_ratio(tp, tp + fp),
                recall=_ratio(tp, tp + fn),
                abstained=sum(r.abstained for r in group),
                violations=sum(r.violations for r in group),
            )
        )
    durations = sorted(r.duration_ms for r in unique.values())
    # A missing price prevents an exact total but cannot undo a known overrun.
    known_cost = sum(r.cost_fen for r in unique.values() if r.cost_fen is not None)
    summary = dict(
        arm=key[0],
        skill=key[1],
        trial=key[2],
        layer=key[3],
        batches=len(unique),
        attempts=sum(r.attempts for r in unique.values()),
        assets=len({asset for row in rows for asset in row.asset_ids}),
        p50_ms=durations[ceil(len(durations) * 0.50) - 1],
        p95_ms=durations[ceil(len(durations) * 0.95) - 1],
        cost_fen=None if any(r.cost_fen is None for r in unique.values()) else known_cost,
        recall=detail[0]["recall"] if len(detail) == 1 else None,
        projections=detail,
    )
    return summary, known_cost


def _fixed_trials(groups: dict[Key, list[EvaluationRow]]) -> bool:
    """Compare ordered batch digests and their projections independently of log order."""
    plans: dict[tuple[str, str, str], set[tuple[str, str, str]]] = {}
    inputs: dict[tuple[str, str], set[str]] = {}
    for (arm, skill, _trial, layer), rows in groups.items():
        # source_sha was checked against the actual ordered pages on input.
        runs: dict[str, str] = {}
        plan = set()
        for row in rows:
            if runs.setdefault(row.source_sha, row.run_id) != row.run_id:
                return False
            plan.add((row.source_sha, row.stage, row.stratum))
        # The two arms may expose different stages but must see identical batches.
        batches = set(runs)
        if inputs.setdefault((skill, layer), batches) != batches:
            return False
        if plans.setdefault((arm, skill, layer), plan) != plan:
            return False
    return True


def coverage(
    assets: dict[str, str],
    reviews: list[Review],
    rows: list[EvaluationRow],
    *,
    rate_sha: str | None = None,
) -> dict:
    approved = _checked_reviews(assets, reviews)
    missing = sorted(set(assets) - approved.keys())
    expected = set(product(_ARMS, _SKILLS, range(1, 4), _LAYERS))
    groups: dict[Key, list[EvaluationRow]] = defaultdict(list)
    metering: dict[str, tuple] = {}
    projections: set[tuple[str, str, str]] = set()
    failed = False
    blocked = bool(missing) or not rate_sha or not re.fullmatch("[a-f0-9]{64}", rate_sha)
    manifests: dict[tuple[str, str, str], str] = {}
    for row in rows:
        key = (row.arm, row.skill, row.trial, row.layer)
        for field in (row.stage, row.stratum, row.family_alias):
            if not re.fullmatch(r"[a-zA-Z0-9._:-]{1,80}", field):
                raise ValueError("anonymous aliases only")
        if any(asset not in assets for asset in row.asset_ids):
            raise ValueError("unregistered input")
        ordered = [(asset, assets[asset]) for asset in row.asset_ids]
        source = (
            ordered[0][1]
            if len(ordered) == 1
            else hashlib.sha256(
                json.dumps(ordered, ensure_ascii=False, separators=(",", ":")).encode()
            ).hexdigest()
        )
        if row.source_sha != source:
            raise ValueError("source digest does not match ordered batch")
        for asset in row.asset_ids:
            label = approved.get(asset)
            if not label or (label.family_alias, label.gold_sha, label.split_sha) != (
                row.family_alias,
                row.gold_sha,
                row.split_sha,
            ):
                blocked = True
        variant = (row.arm, row.skill, row.layer)
        if manifests.setdefault(variant, row.manifest_sha) != row.manifest_sha:
            raise ValueError("experiment changed between trials")
        usage = (
            key,
            row.asset_ids,
            row.family_alias,
            row.source_sha,
            row.duration_ms,
            row.attempts,
            row.input_tokens,
            row.output_tokens,
            row.cost_fen,
        )
        unit = (row.run_id, row.stage, row.stratum)
        if unit in projections or metering.setdefault(row.run_id, usage) != usage:
            raise ValueError("duplicate or inconsistent batch")
        projections.add(unit)
        groups[key].append(row)
        if (
            row.status != "ok"
            or row.attempts == 0
            or row.input_tokens is None
            or row.output_tokens is None
            or row.cost_fen is None
        ):
            blocked = True
        duration = 240000 if row.skill == "identify-knowledge" else 90000
        if (
            row.violations
            or row.duration_ms > duration
            or (row.cost_fen or 0) > 300
            or (row.input_tokens or 0) > 240000
            or (row.output_tokens or 0) > 64000
        ):
            failed = True
    summaries = []
    if expected - set(groups) or not _fixed_trials(groups):
        blocked = True
    for key, batch_rows in sorted(groups.items()):
        group, known_cost = _summarize(key, batch_rows)
        summaries.append(group)
        if group["assets"] != len(assets) or any(
            d["recall"] is None or d["precision"] is None for d in group["projections"]
        ):
            blocked = True
        if known_cost > 30000:
            failed = True
    return dict(
        inputs=len(assets),
        missing_reviews=missing,
        missing_runs=len(expected - set(groups)),
        runs=summaries,
        status="FAIL" if failed else "BLOCKED" if blocked else "PENDING_QUALITY_REVIEW",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", nargs="?", type=Path)
    path = parser.parse_args().bundle
    try:
        bundle = Bundle(reviews=[], rows=[], rate_sha=None)
        if path:
            if not path.is_file() or path.stat().st_size > 32 * 1024 * 1024:
                raise ValueError("bundle too large")
            bundle = Bundle.model_validate_json(path.read_bytes())
        report = coverage(
            registered_assets(), bundle.reviews, bundle.rows, rate_sha=bundle.rate_sha
        )
    except (OSError, ValueError, KeyError):
        print('{"status":"BLOCKED","issue":"invalid_anonymous_bundle"}')
        return 2
    print(json.dumps(report, sort_keys=True))
    return {"BLOCKED": 2, "FAIL": 1, "PENDING_QUALITY_REVIEW": 0}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
