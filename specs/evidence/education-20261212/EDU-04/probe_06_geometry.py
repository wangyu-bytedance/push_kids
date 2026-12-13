"""Run explicitly with tests.conftest. Exercise only a synthetic in-memory database."""

import pytest
from push_kids.knowledge.education_targets import stage_target
from push_kids.knowledge.identity_models import DefinitionMap
from push_kids.learning.education_service import confirm_learning, publish_aggregates
from push_kids.learning.intake_models import LearningCommitReceipt
from push_kids.material_analysis.contracts import ActorScope, TextRef
from push_kids.material_analysis.models import MaterialInput, MaterialQuestion, MaterialSource
from push_kids.persistence.education_operations import Operations
from push_kids.persistence.models import (
    KnowledgeOccurrence,
    LearningRecord,
    LearningSubmission,
    ReviewItem,
)
from push_kids.platform.errors import ConflictError
from sqlalchemy import func, select

from tests.integration.test_education_confirmation import _confirm_body
from tests.integration.test_education_textbook_resolution import LINE_MATERIAL, scope_for, seed


@pytest.mark.parametrize("case", ["proved", "caption", "different_edge", "all_selected"])
def test_geometry_on_formal_save(app, child, case):
    with app.state.database.session_factory() as db:
        scope = scope_for(db, child)
        actor = ActorScope(family_id=scope.family_id, child_id=scope.child_id, actor_id="local")
        args = seed(db, scope)
        second = {
            "caption": "图一。以标记点为端点数线段",
            "different_edge": "图示 A──C（线段AC），A、C共线。以标记点为端点数线段",
        }.get(case, LINE_MATERIAL)
        original = LINE_MATERIAL + "\n" + second
        row = db.get(MaterialSource, "s2")
        ref = TextRef.model_validate_json(row.source_ref)
        row.source_ref = ref.model_copy(
            update={"quote": second, "end": len(original)}
        ).model_dump_json()
        db.get(MaterialQuestion, "row2").statement = second
        if case == "all_selected":
            note = "不要数线段，只判断哪些点共线"
            start = len(original) + 1
            original += "\n" + note
            extra = ref.model_copy(
                update={
                    "source_id": "note",
                    "role": "instruction",
                    "quote": note,
                    "start": start,
                    "end": len(original),
                }
            )
            db.add(
                MaterialSource(
                    family_id=actor.family_id,
                    child_id=actor.child_id,
                    id="note",
                    question_row_id="row2",
                    ordinal=2,
                    source_ref=extra.model_dump_json(),
                )
            )
            args["sources"]["note"] = ("q2", "row2", 2)
            args["target"] = args["target"].model_copy(update={"source_ids": ["s1", "s2", "note"]})
        db.get(LearningSubmission, "batch").input_text = original
        db.get(MaterialInput, "input").text_snapshot = original
        db.flush()
        stage_target(db, scope, **args)
        (detail,) = publish_aggregates(
            db,
            actor,
            input_id="input",
            batch_id="batch",
            revision=1,
            proposal_revision=1,
            target_ids_by_subject={scope.subject_id: ["t"]},
        )
        db.commit()

        def save():
            return confirm_learning(
                db,
                Operations({"confirmLearning"}),
                actor,
                "batch",
                "geometry",
                _confirm_body(detail),
            )

        if case == "proved":
            assert save().state == "committed"
        else:
            with pytest.raises(ConflictError, match="目标与本题依据不符"):
                save()
        for model in (
            DefinitionMap,
            LearningRecord,
            KnowledgeOccurrence,
            LearningCommitReceipt,
            ReviewItem,
        ):
            assert db.scalar(select(func.count(model.id))) == int(case == "proved")
