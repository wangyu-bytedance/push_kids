"""Synthetic qualified titles must reuse only the bounded two-part decomposition identity."""

import json

import pytest
from push_kids.agent_processing.contracts import AnalysisInput
from push_kids.agent_processing.runner import AnalysisAgentRunner
from push_kids.bootstrap.app import create_app
from push_kids.knowledge.normalization import normalize_knowledge_name
from push_kids.knowledge.review_models import ReviewMaterial
from push_kids.persistence.models import (
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningSubmission,
    ReviewItem,
)
from push_kids.platform.config import Settings
from push_kids.platform.time import utcnow
from sqlalchemy import func, select

from tests.staged_analysis_fakes import StageFake


@pytest.fixture(params=[False, True], ids=["bank-off", "bank-on"])
def app(tmp_path, request):
    return create_app(
        Settings(
            PUSH_KIDS_ENV="test",
            PUSH_KIDS_DATABASE_URL="sqlite:///:memory:",
            PUSH_KIDS_MEDIA_ROOT=tmp_path / "uploads",
            PUSH_KIDS_AI_PROVIDER="test",
            PUSH_KIDS_RUN_WORKER=False,
            PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=False,
            PUSH_KIDS_REVIEW_MATERIALS_ENABLED=request.param,
        )
    )


def confirm(client, headers, child, title, evidence, subject="数学"):
    created = client.post(
        "/api/v1/submissions",
        headers=headers,
        json={
            "child_id": child["id"],
            "input_text": evidence,
            "occurred_at": utcnow().isoformat(),
        },
    )
    assert created.status_code == 202, created.text
    sid = created.json()["id"]
    result = client.post(
        f"/api/v1/submissions/{sid}/confirm",
        headers=headers,
        json={
            "manual_entry": True,
            "proposal": {
                "summary": "确认本次来源",
                "subject_name": subject,
                "knowledge_points": [
                    {
                        "name": title,
                        "category": "数的分与合",
                        "direct_evidence": [{"source": "parent_text", "detail": evidence}],
                    }
                ],
            },
        },
    )
    assert result.status_code == 200, result.text
    return sid, result.json()


@pytest.mark.parametrize(
    "title",
    [
        "数的分与合：7的分解与组成",
        "7的分解与组成：数的分与合",
        "数的分与合:7的分解与组成",
    ],
)
def test_qualified_seven_keeps_existing_six_progress_and_each_confirmed_source(
    client, app, family_headers, child, title
):
    six = "6分成1和5，1和5合成6"
    seven = "7分成3和4，3和4合成7"
    first_sid, first = confirm(client, family_headers, child, "6的分解", six)
    review_id = first["review_item_ids"][0]
    with app.state.database.session_factory() as db:
        review = db.get(ReviewItem, review_id)
        review.step, review.review_count = 3, 4
        db.commit()
        state = (review.step, review.review_count, review.due_date, review.state_version)
    second_sid, second = confirm(client, family_headers, child, title, seven)
    assert second["knowledge_item_ids"] == first["knowledge_item_ids"]
    assert second["review_item_ids"] == first["review_item_ids"]
    with app.state.database.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(KnowledgeItem)) == 1
        assert db.scalar(select(func.count()).select_from(ReviewItem)) == 1
        assert db.scalar(select(func.count()).select_from(KnowledgeOccurrence)) == 2
        review = db.get(ReviewItem, review_id)
        assert (review.step, review.review_count, review.due_date, review.state_version) == state
        for sid, expected in [(first_sid, six), (second_sid, seven)]:
            stored = json.loads(db.get(LearningSubmission, sid).proposal_json)
            assert [e["detail"] for e in stored["knowledge_points"][0]["direct_evidence"]] == [
                expected
            ]
        if db.info["review_materials_enabled"]:
            rules = [
                rule["text"]
                for row in db.scalars(select(ReviewMaterial))
                for rule in json.loads(row.rules_json)
            ]
            assert {six, seven} <= set(rules)


@pytest.mark.parametrize(
    ("subject", "title"),
    [
        ("数学", "数的分与合：7的加减法"),
        ("数学", "数的分与合：7的分解与组成和加减法"),
        ("数学", "数的分与合：7的数位组成"),
        ("数学", "数的分与合：质因数分解"),
        ("数学", "数的分与合：17的分解与组成"),
        ("数学", "数的分与合：7的分解与组成：6的分解"),
        ("数学", "数的分与合：本课范围"),
        ("数学", "6的分解：7的分解与组成"),
        ("数学", "数的分与合：数的分与合"),
        ("英语", "数的分与合：7的分解与组成"),
    ],
)
def test_qualified_independent_targets_do_not_inherit_decomposition_progress(
    client, family_headers, child, subject, title
):
    _, six = confirm(client, family_headers, child, "6的分解", "6分成1和5")
    _, separate = confirm(client, family_headers, child, title, "仅确认本次明确材料", subject)
    assert separate["knowledge_item_ids"] != six["knowledge_item_ids"]
    assert separate["review_item_ids"] != six["review_item_ids"]


class QualifiedStages(StageFake):
    async def generate_stage(self, stage, instructions, payload, *args):
        value = await super().generate_stage(stage, instructions, payload, *args)
        if stage in {"extract", "merge"}:
            value.items[0].name = "数的分与合：7的分解与组成"
            if stage == "extract":
                value.items[0].evidence = "7分成3和4，3和4合成7"
            else:
                value.items[0].category = "数的分与合"
        return value


def test_runner_searches_and_outputs_the_same_canonical_qualified_identity(
    app, family_headers, child
):
    result = AnalysisAgentRunner(app.state.database, QualifiedStages()).run(
        AnalysisInput(text="7分成3和4，3和4合成7", existing_subjects=["数学"]),
        family_id=family_headers["X-Family-ID"],
        child_id=child["id"],
        time_budget_seconds=10,
    )
    assert result.knowledge_points[0].name == "数的分与合"
    assert result.knowledge_points[0].direct_evidence[0].detail == "7分成3和4，3和4合成7"


@pytest.mark.parametrize(
    "title",
    [
        "数的分与合：7的分解与组成",
        "7的分解与组成：数的分与合",
        "数的分与合:7的分解与组成",
        "7的分解与组成:数的分与合",
        "数的分与合：6和7的分解与组成",
        "六、七的数的分与合：数的分与合",
        "数的分与合：７的分解与组成",
    ],
)
def test_existing_qualified_title_is_reused_by_later_eight(
    client, app, family_headers, child, title
):
    _, prior = confirm(client, family_headers, child, "6的分解", "6分成1和5")
    with app.state.database.session_factory.begin() as db:
        knowledge = db.get(KnowledgeItem, prior["knowledge_item_ids"][0])
        knowledge.name = title
        knowledge.normalized_name = normalize_knowledge_name(title)
    _, later = confirm(client, family_headers, child, "8的分解", "8分成3和5")
    assert later["knowledge_item_ids"] == prior["knowledge_item_ids"]
    assert later["review_item_ids"] == prior["review_item_ids"]
    with app.state.database.session_factory() as db:
        assert db.get(KnowledgeItem, prior["knowledge_item_ids"][0]).name == title
        assert db.scalar(select(func.count()).select_from(KnowledgeItem)) == 1
        assert db.scalar(select(func.count()).select_from(ReviewItem)) == 1


@pytest.mark.parametrize(
    "title",
    [
        "数的分与合：7的加减法",
        "数的分与合：17的分解与组成",
        "数的分与合：7的分解：6的分解",
        "6的分解：7的分解",
    ],
)
def test_legacy_qualified_independent_title_is_not_selected_by_sql_lookup(
    client, app, family_headers, child, title
):
    _, prior = confirm(client, family_headers, child, "6的分解", "6分成1和5")
    with app.state.database.session_factory.begin() as db:
        knowledge = db.get(KnowledgeItem, prior["knowledge_item_ids"][0])
        knowledge.name = title
        knowledge.normalized_name = normalize_knowledge_name(title)
    _, later = confirm(client, family_headers, child, "8的分解", "8分成3和5")
    assert later["knowledge_item_ids"] != prior["knowledge_item_ids"]
    assert later["review_item_ids"] != prior["review_item_ids"]
