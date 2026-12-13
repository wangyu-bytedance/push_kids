"""A parent edit keeps the semantic identity but still needs direct evidence."""

import pytest
from push_kids.knowledge.identity_models import DefinitionMap
from push_kids.knowledge.ordered_collections import read_content_part
from push_kids.learning.education_service import aggregate_view, confirm_learning, save_draft
from push_kids.learning.intake_models import LearningCommitReceipt
from push_kids.persistence.models import KnowledgeOccurrence, LearningRecord, ReviewItem
from push_kids.platform.errors import ConflictError
from sqlalchemy import func, select

from tests.integration.test_education_confirmation import _confirm_body, _draft_change, _published


@pytest.mark.parametrize("patch", [{"visible_edges": ["AC"]}, {"diagram_source_ids": ["s1"]}])
def test_edit_requires_each_original_diagram(app, child, patch):
    with app.state.database.session_factory() as db:
        ops, actor, detail = _published(db, child)
        original = read_content_part(db, actor.family_id, actor.child_id, detail.content_id)
        change = _draft_change(
            detail,
            action="edit",
            name=detail.name,
            goal=detail.goal,
            boundary=detail.boundary,
            subject_id=detail.subject_id,
            content=original.content.model_copy(update=patch),
            focus=original.observed_points,
        )
        save_draft(db, ops, actor, "batch", detail.aggregate_id, "edited-geometry", change)
        edited = aggregate_view(db, actor, "batch", 1, detail.aggregate_id, section="detail")
        assert edited.content_id != detail.content_id and edited.content_revision == 2
        with pytest.raises(ConflictError, match="目标与本题依据不符"):
            confirm_learning(db, ops, actor, "batch", "confirm-edit", _confirm_body(edited))
        for model in (
            DefinitionMap,
            LearningRecord,
            KnowledgeOccurrence,
            LearningCommitReceipt,
            ReviewItem,
        ):
            assert db.scalar(select(func.count(model.id))) == 0
