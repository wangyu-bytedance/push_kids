"""ID-first photo routing via the real runner, using bounded public fixture results."""

from collections import Counter
from datetime import date
from io import BytesIO

import pytest
from PIL import Image
from push_kids.agent_processing import runner
from push_kids.agent_processing.contracts import AnalysisInput
from push_kids.agent_processing.curriculum_kebiao import _result
from push_kids.agent_processing.photo_identity import PhotoIdentity
from push_kids.persistence.models import KnowledgeItem, ReviewItem, Subject
from push_kids.platform.time import utcnow
from sqlalchemy import event, select

from tests.integration.test_curriculum_learning import confirm, get_draft, row_counts
from tests.staged_analysis_fakes import StageFake

COMPARISON = ("20以内数的大小比较", "比较20以内两个整数的大小，填入大于、小于或等于号", "12 ○ 17")
PLACE = ("100以内数的数位认识", "识别两位数中十位和个位上的数字", "36的十位是(   )，个位是(   )。")
OTHER = ("进位加法", "一位数进位加法", "8+7")
STANDARD = (
    "能用数表示物体的个数或事物的顺序；能说出不同数位上的数表示的数值；能用符号表示数的大小关系。"
)


class StandardFixture:
    code = "MA-S1-NA-01.1"
    text = STANDARD

    async def search_batch(self, queries, deadline, trace):
        row = dict(
            subject="数学",
            stage="第一学段（1–2 年级）",
            code="MA-S1-NA-01",
            matched_point=dict(
                code=self.code,
                text=self.text,
                page="第10页",
                url=f"https://www.kebiao.org/standards/MA-S1-NA-01#{self.code}",
            ),
        )
        return [
            _result(
                {"structuredContent": {"results": [row], "query": "数"}},
                query,
                dict(query="数", subject="数学", stage=query.grade),
            )
            for query in queries
        ]


class Worksheet(StageFake):
    question_first = True
    locator = ""

    def __init__(self, rows):
        super().__init__()
        self.rows = rows
        self.question_standards = StandardFixture()
        self.stages = Counter()
        self.match_inputs = []

    async def generate_stage(self, stage, instructions, payload, schema, images, deadline, trace):
        self.stages[stage] += 1
        if schema.__name__ == "QuestionPage":
            return schema(
                status="content",
                incomplete=False,
                needs_context=False,
                excerpt="数学练习",
                items=[
                    dict(
                        subject="数学",
                        locator=self.locator or str(i),
                        target=name,
                        focus=focus,
                        stem=stem,
                        form="填空",
                        confidence="high",
                    )
                    for i, (name, focus, stem) in enumerate(self.rows, 1)
                ],
            )
        if schema.__name__ == "GroupPlan":
            return schema(groups=[[k] for k in payload["questions"]])
        if schema.__name__ == "KnowledgePlan":
            return schema(
                summary="数学练习",
                omitted=[],
                references=[],
                items=[
                    dict(
                        groups=[k],
                        name=payload["questions"][k]["name"],
                        category="数学",
                        display_kind="arithmetic",
                        review_method="变式练习",
                        estimated_minutes=2,
                    )
                    for k in payload["groups"]
                ],
            )
        if stage == "match":
            self.match_inputs.extend(payload["candidates"])
        return await super().generate_stage(
            stage, instructions, payload, schema, images, deadline, trace
        )


@pytest.fixture
def analyze(app, child, family_headers, tmp_path, monkeypatch):
    calls = []
    original = runner.search_history_items

    def record(*args, **kwargs):
        calls.append(kwargs["request"].candidate_key)
        return original(*args, **kwargs)

    monkeypatch.setattr(runner, "search_history_items", record)
    path = tmp_path / "page.png"
    path.write_bytes(b"worksheet")

    def run(provider, **kwargs):
        calls.clear()
        data = AnalysisInput(
            existing_subjects=["数学"], image_paths=[path], curriculum_grade="一年级", **kwargs
        )
        result = runner.AnalysisAgentRunner(app.state.database, provider).run(
            data, family_id=family_headers["X-Family-ID"], child_id=child["id"]
        )
        return result, calls.copy()

    return run


def test_a_standard_can_map_to_three_distinct_skill_ids(analyze):
    ordinal = ("数列中的序数位置", "按指定方向数数", "1、3、5、7、9，从右边数，第3个数是（ ）。")
    result, calls = analyze(Worksheet([COMPARISON, PLACE, ordinal]))
    assert not calls and len(set(result._photo_identities.values())) == 3
    assert [len(p.direct_evidence) for p in result.knowledge_points] == [1, 1, 1]


def test_a_negated_clause_cannot_bind_the_positive_identity(analyze):
    provider = Worksheet([COMPARISON])
    provider.question_standards.text = "不能用符号表示数的大小关系。"
    result, calls = analyze(provider)
    assert calls == [COMPARISON[0]] and not result._photo_identities


@pytest.mark.parametrize("locator", ["1", "21", "1-2", "第21题", "第2页左上角第21题"])
def test_question_number_never_changes_identity(analyze, locator):
    provider = Worksheet([COMPARISON])
    provider.locator = locator
    result, calls = analyze(provider)
    assert not calls and len(result._photo_identities) == 1
    assert result.knowledge_points[0].direct_evidence[0].detail.startswith(locator + "：")


def test_locator_cannot_supply_missing_question_evidence(analyze):
    provider = Worksheet([(*COMPARISON[:2], "在空格中填符号")])
    provider.locator = "12○17"
    result, calls = analyze(provider)
    assert calls == [COMPARISON[0]] and not result._photo_identities


def test_comparison_with_number_order_as_context_is_not_a_sorting_task(analyze):
    provider = Worksheet(
        [(COMPARISON[0], "根据20以内数的顺序比较两个数的大小，填写关系符号", "12 ○ 17")]
    )
    result, calls = analyze(provider)
    assert calls == [] and len(result._photo_identities) == 1


@pytest.fixture
def registered(analyze, app, child, family_headers):
    result, _ = analyze(Worksheet([COMPARISON]))
    name = result.knowledge_points[0].name
    key = result._photo_identities[0]
    scope = dict(family_id=family_headers["X-Family-ID"], child_id=child["id"])
    with app.state.database.session_factory() as db:
        subject = Subject(name="数学", **scope)
        db.add(subject)
        db.flush()
        knowledge = KnowledgeItem(
            subject_id=subject.id,
            name=name,
            normalized_name=name,
            identity_key=key,
            evidence_json="不可加载的历史原文",
            **scope,
        )
        db.add(knowledge)
        db.flush()
        review = ReviewItem(knowledge_item_id=knowledge.id, due_date=date(2026, 12, 13), **scope)
        db.add(review)
        db.flush()
        ids = dict(
            knowledge_id=knowledge.id, review_id=review.id, knowledge_name=name, subject_name="数学"
        )
        db.commit()
    return PhotoIdentity(key, "数学", name), ids, scope


def test_binding_is_one_scoped_query_without_past_evidence(app, registered):
    identity, ids, scope = registered
    with app.state.database.session_factory() as db:
        sql = []
        event.listen(
            db.connection(), "before_cursor_execute", lambda c, cur, stmt, *args: sql.append(stmt)
        )
        bindings = runner.load_photo_bindings(db, **scope, identities=frozenset({identity}))
        assert (
            len(sql) == 1
            and "evidence_json" not in sql[0]
            and "knowledge_search_terms" not in sql[0]
        )
        assert bindings[identity.key].knowledge_id == ids["knowledge_id"]
        assert bindings[identity.key].evidence == ""
        for wrong in [{"family_id": "other"}, {"child_id": "other"}]:
            assert not runner.load_photo_bindings(
                db, **(scope | wrong), identities=frozenset({identity})
            )


def test_fallback_and_exact_review_share_one_identity_and_both_sources(analyze, registered):
    class Match(Worksheet):
        async def generate_stage(self, stage, instructions, payload, schema, *args):
            if stage == "match":
                (candidate,) = payload["candidates"]
                assert candidate["name"] == "整数关系式"
                return schema(
                    decisions=[
                        dict(
                            candidate=candidate["candidate"],
                            match=candidate["options"][0],
                            uncertain=False,
                        )
                    ]
                )
            return await super().generate_stage(stage, instructions, payload, schema, *args)

    _, ids, _ = registered
    provider = Match([COMPARISON, ("整数关系式", "填写关系符号", "14 ○ 16")])
    result, calls = analyze(provider, todo_candidates=[ids])
    assert calls == ["整数关系式"] and len(result.todo_matches) == 1
    assert "12 ○ 17" in result.todo_matches[0].evidence
    assert "14 ○ 16" in result.todo_matches[0].evidence


def test_existing_photo_id_bypasses_matching_and_preserves_today_review(analyze, registered):
    _, ids, _ = registered
    provider = Worksheet([COMPARISON, PLACE])
    result, calls = analyze(provider, todo_candidates=[ids])
    assert calls == [] and provider.stages["match"] == 0 and provider.stages["reuse"] == 0
    assert len(result.todo_matches) == 1 and result.todo_matches[0].match_kind == "today_review"
    assert result.todo_matches[0].review_id == ids["review_id"]
    assert len(result.knowledge_points) == 1 and result.knowledge_points[0].name.startswith(
        "两位数"
    )
    assert list(result._photo_identities) == [0]
    same_day = dict(
        knowledge_id=ids["knowledge_id"],
        name=ids["knowledge_name"],
        subject_name="数学",
        category="数学",
    )
    result, calls = analyze(provider, same_day_learning=[same_day])
    assert not calls and not result.todo_matches and len(result.knowledge_points) == 1
    assert any("当天已确认" in message for message in result.uncertainties)


def test_mixed_batch_only_matches_unresolved_rows(analyze):
    provider = Worksheet([COMPARISON, OTHER])
    old = dict(
        knowledge_id="known", subject_name="数学", name=OTHER[0], category="计算", evidence="8+7"
    )
    result, calls = analyze(provider, existing_knowledge=[old])
    assert calls == [OTHER[0]]
    assert [r["name"] for r in provider.match_inputs] == [OTHER[0]]
    assert provider.stages["reuse"] == 1 and provider.stages["coverage"] == 0
    assert result.todo_matches[0].knowledge_id == "known"
    assert len(result._photo_identities) == 1


@pytest.mark.parametrize("edited", [False, True])
def test_uploaded_draft_binds_confirmed_photo_without_trusting_client_ids(
    app, client, family_headers, child, edited
):
    app.state.worker.provider = Worksheet([COMPARISON, PLACE])
    photo = BytesIO()
    Image.new("RGB", (64, 64), "white").save(photo, format="PNG")
    response = client.post(
        "/api/v1/submissions/upload",
        headers=family_headers,
        data={"child_id": child["id"], "occurred_at": utcnow().isoformat()},
        files={"files": ("page.png", photo.getvalue(), "image/png")},
    )
    assert response.status_code == 202 and app.state.worker.process_one()
    draft = get_draft(client, family_headers, response.json()["id"])
    assert row_counts(app) == (0, 0, 0)
    assert "_photo_identities" not in str(draft)
    points = draft["proposal"]["knowledge_points"]
    assert points[0]["name"] == "20以内整数符号比较"
    if edited:
        points[0]["name"] = "另一个学习目标"
        points[0]["_photo_identity_key"] = "cn:" + "f" * 64
    points.reverse()
    saved = confirm(client, family_headers, draft)
    assert saved.status_code == 200, saved.text
    with app.state.database.session_factory() as db:
        rows = dict(db.execute(select(KnowledgeItem.name, KnowledgeItem.identity_key)).all())
    assert len(rows) == 2
    assert rows["两位数十位和个位辨认"].startswith("cn:")
    if edited:
        assert not rows["另一个学习目标"].startswith("cn:")
    else:
        assert rows["20以内整数符号比较"].startswith("cn:")
    assert len(set(rows.values())) == 2
    assert confirm(client, family_headers, draft).status_code == 409


@pytest.mark.parametrize("mixed", [True, False])
def test_exact_identity_only_searches_unresolved_and_skips_empty_match(analyze, mixed):
    provider = Worksheet([COMPARISON, PLACE] + ([OTHER] if mixed else []))
    result, calls = analyze(provider)
    assert calls == (["进位加法"] if mixed else [])
    assert not provider.stages["match"] and not provider.stages["reuse"]
    assert len(set(result._photo_identities.values())) == 2
    assert [p.name for p in result.knowledge_points][:2] == [
        "20以内整数符号比较",
        "两位数十位和个位辨认",
    ]
    assert "_photo_identities" not in result.model_dump()


def test_same_identity_with_distinct_names_uses_one_goal_and_retains_evidence(analyze):
    provider = Worksheet([COMPARISON, ("比较整数大小", COMPARISON[1], "18 ○ 13")])
    result, calls = analyze(provider)
    assert calls == []
    assert len(result.knowledge_points) == 1
    assert len(result.knowledge_points[0].direct_evidence) == 2


@pytest.mark.parametrize("bad", ["code", "text", "disabled", "ambiguous"])
def test_untrusted_or_unsupported_point_must_search_history(analyze, bad):
    provider = Worksheet([COMPARISON])
    if bad == "code":
        provider.question_standards.code = "MA-S1-NA-01.2"
    elif bad == "text":
        provider.question_standards.text = "能用数表示物体的个数。"
    elif bad == "disabled":
        provider.question_standards = None
    else:
        provider.rows = [(*COMPARISON[:2], "12 + 4 ○ 17")]
    result, calls = analyze(provider)
    assert calls == [COMPARISON[0]]
    assert provider.stages["match"] == 0
    assert not result._photo_identities
