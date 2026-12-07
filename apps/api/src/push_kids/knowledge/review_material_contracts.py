from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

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
