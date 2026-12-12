"""Disposable real MySQL 5.7 evidence for structural definitions and caller locks."""

import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from push_kids.knowledge.identity_models import ExamPointDefinition, KnowledgeConceptDefinition
from push_kids.knowledge.textbook_definitions import confirm_textbook_definition
from push_kids.persistence.models import Family, KnowledgeItem
from sqlalchemy import func, select, text

from tests.integration import test_textbook_definitions as cases
from tests.integration.test_supersession_mysql import app as mysql_app

pytestmark = pytest.mark.skipif(
    not os.getenv("PUSH_KIDS_TEST_MYSQL_URL"), reason="isolated MySQL5.7 not configured"
)


@pytest.fixture
def app(tmp_path, monkeypatch):
    yield from mysql_app.__wrapped__(tmp_path, monkeypatch)


@pytest.mark.parametrize(
    "case",
    [
        cases.test_confirmed_private_definition_retains_actual_focus,
        cases.test_first_suggestion_is_read_only_and_requires_explicit_confirmation,
        cases.test_same_goal_reuses_definition_across_new_examples_and_labels,
        cases.test_confirm_rechecks_equivalence_after_concurrent_parent_saved,
        cases.test_same_title_different_goal_requires_explicit_disambiguation,
        cases.test_definition_identity_failure_cannot_be_treated_as_reuse_or_absence,
        cases.test_candidates_truncated_at_twenty_are_never_called_unique_or_empty,
        cases.test_family_and_child_scope_do_not_manufacture_learning,
        cases.test_selected_candidate_is_scoped_to_this_suggestion,
        cases.test_word_senses_and_sentence_goals_keep_independent_identity,
        cases.test_private_observations_merge_without_source_cross_product,
        cases.test_sql_reads_are_bounded_and_use_scope_indexes,
        cases.test_image_source_and_index_survive_first_confirmation,
        cases.test_definition_and_point_are_rolled_back_together,
        cases.test_character_confirmation_reuses_controlled_identity_and_rejects_groups,
        cases.test_same_lesson_has_independent_targets_and_grammar_is_not_a_word,
        cases.test_plural_task_is_not_reused_as_a_word_sense,
    ],
)
def test_mysql_private_definition_contract(case, app, child):
    with app.state.database.engine.connect() as connection:
        assert str(connection.scalar(text("SELECT VERSION()"))).startswith("5.7.")
    case(app, child)


def test_mysql_two_parents_confirm_with_existing_family_lock_protocol(app, child):
    with app.state.database.session_factory() as db:
        scope = cases.scope_for(db, child)
        if db.get(Family, scope.family_id) is None:
            db.add(Family(id=scope.family_id, display_name="合成家庭"))
        db.commit()
    start = Barrier(2)

    def confirm(_index):
        with app.state.database.session_factory() as db:
            start.wait(timeout=10)
            # learning owns the family -> child hierarchy and the transaction.
            db.scalar(select(Family).where(Family.id == scope.family_id).with_for_update())
            result = confirm_textbook_definition(db, scope, **cases.suggestion(), confirmed=True)
            db.commit()
            return result.identity_key

    with ThreadPoolExecutor(max_workers=2) as pool:
        identities = list(pool.map(confirm, range(2)))
    assert len(set(identities)) == 1
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count(KnowledgeConceptDefinition.id))) == 1
        assert db.scalar(select(func.count(ExamPointDefinition.id))) == 1
        assert db.scalar(select(func.count(KnowledgeItem.id))) == 0
