"""Evidence ownership for independent targets in a single proposal correction."""

from dataclasses import dataclass

from push_kids.agent_processing.failures import StageFailure
from push_kids.agent_processing.stage_contracts import (
    AuditedEvidence,
    CorrectionResult,
    ExtractedPoint,
    MergedPoint,
    OmittedCandidates,
    QualityIssue,
)


@dataclass(frozen=True)
class TargetGroup:
    aliases: frozenset[str]
    members: frozenset[str]
    materials: frozenset[str]
    evidence_keys: frozenset[str]

    def model_payload(self) -> dict[str, list[str]]:
        return {
            "editable_aliases": sorted(self.aliases),
            "members": sorted(self.members),
            "materials": sorted(self.materials),
            "evidence_keys": sorted(self.evidence_keys),
        }


def independent_groups(
    issues: list[QualityIssue],
    targets: dict[str, TargetGroup],
    evidence: dict[str, AuditedEvidence],
    candidates: dict[str, ExtractedPoint],
) -> tuple[TargetGroup, ...]:
    """Keep issues that share a reviewed target or its evidence in the same component."""
    if len(issues) < 2 or any(alias not in targets for issue in issues for alias in issue.items):
        return ()
    # Two aliases may identify exactly the same observed fact on the same page.
    facts = {
        alias: {(evidence[k].material, evidence[k].detail.strip()) for k in target.evidence_keys}
        for alias, target in targets.items()
    }
    components: list[set[str]] = []
    for issue in issues:
        joined = set(issue.items)
        issue_facts = {fact for alias in joined for fact in facts[alias]}
        separate = []
        for component in components:
            if component & joined or any(facts[alias] & issue_facts for alias in component):
                joined.update(component)
            else:
                separate.append(component)
        components = [*separate, joined]
    if len(components) < 2:
        return ()
    groups = tuple(
        TargetGroup(
            frozenset(component),
            frozenset(member for alias in component for member in targets[alias].members),
            frozenset(source for alias in component for source in targets[alias].materials),
            frozenset(key for alias in component for key in targets[alias].evidence_keys),
        )
        for component in components
    )
    # The initial consolidation can itself have swapped two sources. Do not lock
    # its attribution unless the extraction independently identifies the owner.
    fact_owners: dict[tuple[str, str], set[int]] = {}
    source_owners: dict[str, set[int]] = {}
    for index, group in enumerate(groups):
        for member in group.members:
            candidate = candidates[member]
            for source in candidate.materials:
                source_owners.setdefault(source, set()).add(index)
                fact_owners.setdefault((source, candidate.evidence.strip()), set()).add(index)
    for index, group in enumerate(groups):
        for alias in group.aliases:
            for fact in facts[alias]:
                owners = fact_owners.get(fact, source_owners.get(fact[0], set()))
                if owners != {index}:
                    return ()
    return groups


def validate_group_ownership(
    groups: tuple[TargetGroup, ...],
    previous: dict[str, AuditedEvidence],
    replacement: CorrectionResult,
) -> None:
    """A corrected row is identified by its candidates, or by prior evidence on a split."""
    supplied = {entry.key: entry for entry in replacement.evidence}
    owners: dict[str, TargetGroup] = {}
    prior_facts: dict[tuple[str, str], set[str]] = {}
    for key, old_entry in previous.items():
        prior_facts.setdefault((old_entry.material, old_entry.detail.strip()), set()).add(key)
    rows: list[MergedPoint | OmittedCandidates] = [*replacement.items, *replacement.omissions]
    for row in rows:
        members = set(row.members)
        keys = set(getattr(row, "evidence_keys", []))
        matching = [
            group
            for group in groups
            if (members & group.members if members else keys & group.evidence_keys)
        ]
        if len(matching) != 1 or not members <= matching[0].members:
            raise StageFailure("validation", diagnostics=("stage.items.members:scope",))
        group = matching[0]
        for key in keys:
            entry = supplied.get(key) or previous.get(key)
            if entry is None:
                raise StageFailure(
                    "validation", diagnostics=("stage.items.evidence_keys:reference",)
                )
            if (
                (key in previous and key not in group.evidence_keys)
                or entry.material not in group.materials
                or owners.setdefault(key, group) != group
            ):
                raise StageFailure("validation", diagnostics=("stage.items.evidence_keys:scope",))
            original_keys = prior_facts.get((entry.material, entry.detail.strip()))
            if original_keys and not original_keys & group.evidence_keys:
                raise StageFailure("validation", diagnostics=("stage.items.evidence_keys:scope",))
    if any(key not in owners and entry != previous.get(key) for key, entry in supplied.items()):
        raise StageFailure("validation", diagnostics=("stage.evidence:scope",))
