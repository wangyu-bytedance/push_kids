"""Assemble a bounded correction while retaining the already verified proposal parts."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from push_kids.agent_processing.correction_groups import (
    TargetGroup,
    independent_groups,
    validate_group_ownership,
)
from push_kids.agent_processing.failures import StageFailure
from push_kids.agent_processing.stage_contracts import (
    ConsolidatedResult,
    CorrectionResult,
    ExtractedPoint,
    MergedPoint,
    OmittedCandidates,
    QualityReviewResult,
    SourceCheck,
)

CORRECTION_REVISION = "scoped-correction-20261130-01"


def resolve_retry_titles(patch: CorrectionResult, references: dict[str, dict[str, Any]]) -> None:
    """Resolve a retry shorthand to the server's validated name for that same learning target."""
    for item in patch.items:
        if not (item.name.startswith("@i") and item.name[2:].isascii() and item.name[2:].isdigit()):
            continue
        prior = references.get(item.name)
        if (
            prior is None
            or item.subject != prior["subject"]
            or set(item.members) != set(prior["members"])
            or not (item.members or set(item.evidence_keys).intersection(prior["evidence_keys"]))
        ):
            raise StageFailure("validation", diagnostics=("stage.items.name:scope",))
        item.name = prior["name"]


@dataclass(frozen=True)
class CorrectionScope:
    editable_aliases: tuple[str, ...]
    allowed_members: frozenset[str]
    allowed_materials: frozenset[str]
    protected_evidence_keys: frozenset[str]
    editable_evidence_keys: frozenset[str]
    targeted_materials: frozenset[str]
    groups: tuple[TargetGroup, ...]

    def model_payload(self) -> dict[str, Any]:
        return {
            "revision": CORRECTION_REVISION,
            "editable_aliases": list(self.editable_aliases),
            "allowed_members": sorted(self.allowed_members),
            "allowed_materials": sorted(self.allowed_materials),
            "protected_evidence_keys": sorted(self.protected_evidence_keys),
            **(
                {"target_groups": [group.model_payload() for group in self.groups]}
                if self.groups
                else {}
            ),
        }


def correction_scope(
    previous: ConsolidatedResult,
    quality: QualityReviewResult,
    candidates: dict[str, ExtractedPoint],
) -> CorrectionScope:
    evidence = {entry.key: entry for entry in previous.evidence}
    targets = {alias for issue in quality.issues for alias in issue.items}
    target_materials = targets & {entry.material for entry in previous.source_checks}
    entries: dict[str, MergedPoint | OmittedCandidates] = {
        **{f"i{index}": item for index, item in enumerate(previous.items)},
        **{f"o{index}": item for index, item in enumerate(previous.omissions)},
    }
    editable, members, materials, editable_keys, protected_keys = [], set(), set(), set(), set()
    targets_by_alias = {}
    for alias, entry in entries.items():
        keys = set(getattr(entry, "evidence_keys", []))
        sources = (
            {evidence[key].material for key in keys}
            if keys
            else {material for member in entry.members for material in candidates[member].materials}
        )
        if alias in targets or sources & target_materials:
            editable.append(alias)
            members.update(entry.members)
            materials.update(sources)
            editable_keys.update(keys)
            targets_by_alias[alias] = TargetGroup(
                frozenset([alias]), frozenset(entry.members), frozenset(sources), frozenset(keys)
            )
        else:
            protected_keys.update(keys)
    materials.update(target_materials)
    editable_keys.update(
        key for key, entry in evidence.items() if entry.material in target_materials
    )
    return CorrectionScope(
        tuple(editable),
        frozenset(members),
        frozenset(materials),
        frozenset(protected_keys),
        frozenset(editable_keys),
        frozenset(target_materials),
        independent_groups(quality.issues, targets_by_alias, evidence, candidates),
    )


def apply_correction(
    previous: ConsolidatedResult, scope: CorrectionScope, replacement: CorrectionResult
) -> ConsolidatedResult:
    replacements: list[MergedPoint | OmittedCandidates] = [
        *replacement.items,
        *replacement.omissions,
    ]
    for point in replacements:
        if not set(point.members) <= scope.allowed_members:
            raise StageFailure("validation", diagnostics=("stage.members:scope",))
    directory = {entry.key: entry for entry in previous.evidence}
    if scope.groups:
        validate_group_ownership(scope.groups, directory, replacement)
    replacement_keys = [entry.key for entry in replacement.evidence]
    if len(replacement_keys) != len(set(replacement_keys)):
        raise StageFailure("validation", diagnostics=("stage.evidence:reference",))
    for entry in replacement.evidence:
        old = directory.get(entry.key)
        if entry == old:
            continue
        if entry.key in scope.protected_evidence_keys:
            raise StageFailure("validation", diagnostics=("stage.evidence:protected",))
        if entry.material not in scope.allowed_materials or (
            old is not None and entry.key not in scope.editable_evidence_keys
        ):
            raise StageFailure("validation", diagnostics=("stage.evidence:scope",))
        directory[entry.key] = entry
    for item in replacement.items:
        keys = set(item.evidence_keys)
        if not keys <= directory.keys():
            raise StageFailure("validation", diagnostics=("stage.items.evidence_keys:reference",))
        if not {directory[key].material for key in keys} <= scope.allowed_materials:
            raise StageFailure("validation", diagnostics=("stage.items.evidence_keys:scope",))
        if not item.members and not (
            keys & scope.editable_evidence_keys
            or {directory[key].material for key in keys} <= scope.targeted_materials
        ):
            raise StageFailure("validation", diagnostics=("stage.items.members:scope",))

    def replace_entries(old_entries, replacements, prefix):
        result, inserted = [], False
        for index, entry in enumerate(old_entries):
            if f"{prefix}{index}" in scope.editable_aliases:
                if not inserted:
                    result.extend(replacements)
                    inserted = True
            else:
                result.append(entry)
        if not inserted:
            result.extend(replacements)
        return result

    items = replace_entries(previous.items, replacement.items, "i")
    omissions = replace_entries(previous.omissions, replacement.omissions, "o")
    changed_checks = {check.material: check for check in replacement.source_checks}
    if (
        len(changed_checks) != len(replacement.source_checks)
        or not changed_checks.keys() <= scope.allowed_materials
    ):
        raise StageFailure("validation", diagnostics=("stage.source_checks:scope",))
    checks = []
    for old_check in previous.source_checks:
        aliases = [
            f"i{index}"
            for index, item in enumerate(items)
            if any(directory[key].material == old_check.material for key in item.evidence_keys)
        ]
        check = changed_checks.get(old_check.material, old_check)
        if (check.disposition == "covered") != bool(aliases):
            raise StageFailure("validation", diagnostics=("stage.source_checks:coverage",))
        checks.append(
            SourceCheck(
                material=check.material,
                disposition=check.disposition,
                item_aliases=aliases,
                basis=check.basis,
            )
        )
    used_keys = {key for item in items for key in item.evidence_keys}
    return ConsolidatedResult(
        summary=replacement.summary,
        uncertainties=replacement.uncertainties,
        items=items,
        omissions=omissions,
        evidence=[entry for key, entry in directory.items() if key in used_keys],
        source_checks=checks,
    )
