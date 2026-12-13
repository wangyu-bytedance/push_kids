from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from push_kids.knowledge.content_contracts import ContentView, SummaryFallback
from push_kids.platform.errors import ClientUpgradeRequiredError

MAX_RULES = 12
MAX_EXAM_POINTS = 12
MAX_SUBMISSION_MATERIALS = 40
Identifier = Annotated[str, StringConstraints(min_length=1, max_length=36)]
RuleText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]


class Rule(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: Identifier
    text: RuleText


class ExamPoint(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: Identifier
    label: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    rule: RuleText
    example: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""
    rule_ids: tuple[Identifier, ...] = Field(min_length=1, max_length=MAX_RULES)


class GeneratedQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    prompt: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=240)]
    answer: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    explanation: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=240)
    ]


class EditReviewMaterial(BaseModel):
    model_config = ConfigDict(extra="forbid")

    revision: int = Field(ge=1)
    rules: list[Rule] = Field(max_length=MAX_RULES)
    exam_points: list[ExamPoint] = Field(max_length=MAX_EXAM_POINTS)

    @model_validator(mode="after")
    def validate_links(self):
        rule_ids = {rule.id for rule in self.rules}
        if len(rule_ids) != len(self.rules):
            raise ValueError("要点标识重复")
        if len({point.id for point in self.exam_points}) != len(self.exam_points):
            raise ValueError("考点标识重复")
        if any(set(point.rule_ids) - rule_ids for point in self.exam_points):
            raise ValueError("考点须关联保留的要点")
        return self


def legacy_review_points(view: ContentView) -> tuple[tuple[Rule, ...], tuple[ExamPoint, ...]]:
    """Project a complete verified view without mutating material IDs or editing the bank."""
    if (
        view.part_count != 1
        or view.issue is not None
        or view.unknown_fields
        or isinstance(view.content, SummaryFallback)
        or len(view.observed_points) > min(MAX_RULES, MAX_EXAM_POINTS)
    ):
        raise ClientUpgradeRequiredError("请使用新版查看完整内容")
    rules: dict[str, Rule] = {}
    points: list[ExamPoint] = []
    for point in view.observed_points:
        if (
            len(point.code) > 36
            or len(point.name) > 100
            or point.code in rules
            or any(text.strip() != text for text in (point.code, point.name, point.rule))
        ):
            raise ClientUpgradeRequiredError("考点无法无损显示，请使用新版")
        rules[point.code] = Rule(id=point.code, text=point.rule)
        points.append(
            ExamPoint(id=point.code, label=point.name, rule=point.rule, rule_ids=(point.code,))
        )
    return tuple(rules.values()), tuple(points)
