"""Group only verified structural equivalents, preserving every target and support edge."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from push_kids.knowledge.content_contracts import Poem, TargetProposal
from push_kids.knowledge.content_templates import compatible_poem_texts
from push_kids.knowledge.curriculum_directory_contracts import Resolution
from push_kids.platform.errors import ConflictError

Support = tuple[str, str, str, int, str | None, str | None]


@dataclass(frozen=True)
class SupportedTarget:
    target: TargetProposal
    result: Resolution
    semantic: str | None
    edges: tuple[Support, ...]
    ordinal: int
    content_revision: int
    poem: Poem | None = None
    review_binding: str | None = None

    @property
    def order(self) -> tuple[int, int, str]:
        return min(edge[3] for edge in self.edges), self.ordinal, self.target.target_id

    def check(
        self, batch_id: str, revision: int, owners: Mapping[str, tuple[str, str, int]]
    ) -> None:
        t, r = self.target, self.result
        if (
            t.batch_id != batch_id
            or t.revision != revision
            or t.target_id != r.target_id
            or not set(t.source_ids) <= owners.keys()
            or set(t.question_ids) != {owners[s][0] for s in t.source_ids}
            or set(t.question_ids) != set(r.question_ids)
        ):
            raise ConflictError("题目或目标与输入不符")
        expected: list[tuple[str, str | None, str | None]] = [
            (sid, point.code, point.support_group) for point in t.focus for sid in point.source_ids
        ]
        referenced = {sid for sid, _, _ in expected}
        expected.extend((sid, None, None) for sid in t.source_ids if sid not in referenced)
        actual = {(sid, code, group) for _, _, sid, _, code, group in self.edges}
        if (
            len(actual) != len(self.edges)
            or len(actual) != len(expected)
            or actual != set(expected)
            or any(
                owners[sid][1:] != (physical, order) for _, physical, sid, order, _, _ in self.edges
            )
        ):
            raise ConflictError("考点与题目来源不符")


def group_targets(
    targets: Sequence[SupportedTarget],
    *,
    batch_id: str,
    revision: int,
    owners: Mapping[str, tuple[str, str, int]],
) -> list[list[SupportedTarget]]:
    """A key comes from template validation, never from a label or nearest match."""
    if (
        not 1 <= len(targets) <= 400
        or len({m.target.target_id for m in targets}) != len(targets)
        or len(owners) > 2000
    ):
        raise ConflictError("批次目标超限或重复")
    groups: dict[tuple, list[SupportedTarget]] = {}
    works: dict[tuple[str, str], list[Poem]] = {}
    for member in targets:
        member.check(batch_id, revision, owners)
        if member.target.kind == "poem" and member.semantic:
            if not member.poem:
                raise ConflictError("请核对诗文版本")
            works.setdefault((member.target.subject_id, member.semantic), []).append(member.poem)
    if any(not compatible_poem_texts(texts) for texts in works.values()):
        raise ConflictError("同一版本的诗文内容不一致")
    for member in sorted(targets, key=lambda m: m.order):
        t, r = member.target, member.result
        distinct: tuple = (t.target_id,)
        if (
            member.semantic
            and r.identity_state not in {"blocked", "ambiguous"}
            and r.resolution not in {"ambiguous", "missing_material"}
            and (r.identity_state != "equivalent" or r.canonical_id)
        ):
            # An unconfirmed definition may share a preview, never a grant of consent.
            distinct = (t.subject_id, t.kind, member.semantic, r.canonical_id, r.identity_state)
        groups.setdefault(distinct, []).append(member)
    return list(groups.values())
