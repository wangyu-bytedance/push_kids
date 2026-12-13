"""Exercise the learning runner and automatic-save boundary without external dependencies."""

from collections import Counter

import pytest
from push_kids.agent_processing.contracts import AnalysisInput
from push_kids.agent_processing.failures import StageFailure
from push_kids.agent_processing.runner import AnalysisAgentRunner
from push_kids.learning import service
from push_kids.persistence.models import LearningRecord
from sqlalchemy import func, select

from tests.integration.test_automatic_intake import payload, submit
from tests.staged_analysis_fakes import StageFake


class Photos(StageFake):
    question_first = True
    fail = ""

    def __init__(self):
        super().__init__()
        self.called = Counter()

    async def generate_stage(self, stage, instructions, payload, schema, images, deadline, trace):
        self.called[schema.__name__] += 1
        if schema.__name__ == "QuestionPage":
            alias = images[0][0]
            if alias == "m2" and self.fail:
                raise StageFailure(self.fail)
            return schema(
                status="content",
                excerpt="口算",
                incomplete=False,
                needs_context=False,
                items=[
                    dict(
                        subject="数学",
                        locator="1",
                        stem="8+7" if alias == "m1" else "9+6",
                        target="进位加法",
                        focus="一位数进位加法",
                        form="口算",
                        confidence="high",
                    )
                ],
            )
        if schema.__name__ == "GroupPlan":
            return schema(groups=[list(payload["questions"])])
        if schema.__name__ == "KnowledgePlan":
            assert len(payload["groups"]) == 1
            return schema(
                summary="练习进位加法",
                omitted=[],
                references=[],
                items=[
                    dict(
                        name="进位加法",
                        category="计算",
                        display_kind="arithmetic",
                        review_method="变式练习",
                        estimated_minutes=2,
                        groups=list(payload["groups"]),
                    )
                ],
            )
        return await super().generate_stage(
            stage, instructions, payload, schema, images, deadline, trace
        )


@pytest.mark.parametrize("failure", ["network", "provider_error"])
def test_ambiguous_adjacent_page_does_not_discard_completed_question(
    app, child, family_headers, tmp_path, failure
):
    class Adjacent(Photos):
        async def generate_stage(
            self, stage, instructions, payload, schema, images, deadline, trace
        ):
            if stage == "group":
                raise StageFailure(failure)
            if stage == "extract" and images[0][0] == "m2":
                return schema(
                    status="content",
                    excerpt="见上页",
                    incomplete=False,
                    needs_context=True,
                    items=[],
                )
            return await super().generate_stage(
                stage, instructions, payload, schema, images, deadline, trace
            )

    photos = [tmp_path / "independent.png", tmp_path / "incomplete.png"]
    for i, p in enumerate(photos):
        p.write_bytes(bytes([i]))
    result = AnalysisAgentRunner(app.state.database, Adjacent()).run(
        AnalysisInput(existing_subjects=["数学"], image_paths=photos),
        family_id=family_headers["X-Family-ID"],
        child_id=child["id"],
    )
    assert result._incomplete_sources
    assert [p.name for p in result.knowledge_points] == ["进位加法"]
    assert result.knowledge_points[0].direct_evidence[0].image_index == 1
    assert "照片2" in result.uncertainties[0] and "照片1" not in result.uncertainties[0]


@pytest.mark.parametrize("reason", ["", "unreadable", "provider_timeout", "validation", "auth"])
def test_runner_resolves_grouped_evidence_and_isolates_only_local_errors(
    app, child, family_headers, tmp_path, reason
):
    paths = [tmp_path / "a.png", tmp_path / "b.png"]
    for i, path in enumerate(paths):
        path.write_bytes(bytes([i]))
    provider = Photos()
    provider.fail = reason
    db = app.state.database
    runner = AnalysisAgentRunner(db, provider)
    data = AnalysisInput(existing_subjects=["数学"], image_paths=paths)
    scope = dict(family_id=family_headers["X-Family-ID"], child_id=child["id"])
    if reason == "auth":
        with pytest.raises(StageFailure, match="auth"):
            runner.run(data, **scope)
        return
    result = runner.run(data, **scope)
    assert provider.called["QuestionPage"] == (3 if reason == "validation" else 2)
    assert [k.name for k in result.knowledge_points] == ["进位加法"]
    assert [e.image_index for e in result.knowledge_points[0].direct_evidence] == (
        [1] if reason else [1, 2]
    )
    assert result._incomplete_sources is bool(reason)
    if reason:
        assert any("照片2" in note for note in result.uncertainties)
    with db.session_factory() as session:
        assert session.scalar(select(func.count(LearningRecord.id))) == 0


@pytest.mark.parametrize("current", [True, False])
def test_only_current_subject_scoped_book_hints_reach_photo_stages(
    app, child, family_headers, tmp_path, current
):
    payloads = {}

    class Inspect(Photos):
        async def generate_stage(
            self, stage, instructions, payload, schema, images, deadline, trace
        ):
            payloads[stage] = payload
            return await super().generate_stage(
                stage, instructions, payload, schema, images, deadline, trace
            )

    path = tmp_path / "source.png"
    path.write_bytes(b"fixture")
    math = dict(
        subject_name="数学",
        grade="小学一年级",
        volume="上册",
        publisher="沪教版（五四制）",
        status="ready",
        subject_id="private-secret",
    )
    snapshot = {
        "historical": not current,
        "items": [
            math,
            dict(math, subject_name="语文", publisher="private-secret"),
            dict(math, subject_name="英语", status="needs_review"),
        ],
    }
    proposal = AnalysisAgentRunner(app.state.database, Inspect()).run(
        AnalysisInput(
            intake_authorized=True,
            existing_subjects=["数学", "语文", "英语"],
            grade="小学一年级",
            curriculum_grade="小学一年级",
            image_paths=[path],
            frozen_curriculum=snapshot,
        ),
        family_id=family_headers["X-Family-ID"],
        child_id=child["id"],
    )
    assert [p.name for p in proposal.knowledge_points] == ["进位加法"]
    assert "private-secret" not in str(payloads)
    for stage in ("extract", "merge", "review"):
        hints = payloads[stage].get("book_hints", {})
        assert hints == ({"数学": "沪教版（五四制）·上册"} if current else {})


def test_repeated_result_survives_model_review_as_a_pending_transcription(
    app, child, family_headers, tmp_path
):
    class Ambiguous(Photos):
        async def generate_stage(
            self, stage, instructions, payload, schema, images, deadline, trace
        ):
            result = await super().generate_stage(
                stage, instructions, payload, schema, images, deadline, trace
            )
            if schema.__name__ == "QuestionPage":
                result.items[0].stem = "7=□+4=7"
            return result

    photo = tmp_path / "ambiguous.png"
    photo.write_bytes(b"synthetic")
    proposal = AnalysisAgentRunner(app.state.database, Ambiguous()).run(
        AnalysisInput(existing_subjects=["数学"], image_paths=[photo]),
        family_id=family_headers["X-Family-ID"],
        child_id=child["id"],
    )
    assert proposal._incomplete_sources
    assert any("照片1" in u and "算式" in u for u in proposal.uncertainties)
    assert proposal.knowledge_points[0].direct_evidence[0].detail == "1：7=□+4=7"


@pytest.mark.parametrize(
    "subject,original,initial,verified,corrected,also",
    [
        ("语文", "读一读 ā ó ě", "汉字拼写", "读一读 ā ó ě", "拼音认读", None),
        ("语文", "背诵古诗《春晓》", "古诗词《春晓》", "背诵古诗《春日》", "古诗词《春日》", None),
        ("英语", "用 I can ... 造句", "I can ...", "用 I like ... 造句", "I like ...", None),
        (
            "语文",
            "背诵古诗《静夜思》",
            "古诗词《静夜思》",
            "背诵古诗《春晓》",
            "古诗词《春晓》",
            "默写古诗《春晓》",
        ),
        (
            "英语",
            "用 I can ... 造句",
            "I can ...",
            "用 I like ... 造句",
            "I like ...",
            "练习 I like ...",
        ),
    ],
)
def test_scoped_correction_can_replace_a_wrong_first_reading(
    app, child, family_headers, tmp_path, subject, original, initial, verified, corrected, also
):
    exercises = [(original, initial)]
    if also:
        exercises.append((also, corrected))
    exercises.append(("写出水的笔顺", "汉字笔顺"))

    class Corrected(Photos):
        async def generate_stage(
            self, stage, instructions, payload, schema, images, deadline, trace
        ):
            if schema.__name__ == "QuestionPage":
                return schema(
                    status="content",
                    excerpt="两道练习",
                    incomplete=False,
                    needs_context=False,
                    items=[
                        dict(
                            subject=subject if i < len(exercises) - 1 else "语文",
                            locator=str(i),
                            stem=stem,
                            target=target,
                            focus=target,
                            form="练习",
                            confidence="high",
                        )
                        for i, (stem, target) in enumerate(exercises)
                    ],
                )
            if schema.__name__ == "GroupPlan":
                return schema(groups=[[k] for k in payload["questions"]])
            if schema.__name__ == "KnowledgePlan":
                return schema(
                    summary="学习两项内容",
                    omitted=[],
                    references=[],
                    items=[
                        dict(
                            name=p["name"],
                            category=p["subject"],
                            display_kind="concept",
                            review_method="主动回忆",
                            estimated_minutes=2,
                            groups=[k],
                        )
                        for k, p in payload["questions"].items()
                    ],
                )
            if stage == "review":
                self.called["review"] += 1
                if "previous_review" not in payload:
                    return schema(
                        passed=False,
                        issues=[
                            dict(
                                code="should_merge" if also else "unsupported_by_evidence",
                                items=["i0", "i1"] if also else ["i0"],
                                basis=verified,
                            )
                        ],
                    )
                assert [x["name"] for x in payload["final_items"].values()] == [
                    corrected,
                    "汉字笔顺",
                ]
                return schema(passed=True, issues=[])
            if schema.__name__ == "CorrectionResult":
                members = ["c1", "c2"] if also else ["c1"]
                assert payload["correction_scope"]["allowed_members"] == members
                replacement = {
                    **payload["previous_items"]["i0"],
                    "name": corrected,
                    "members": members,
                    "evidence_keys": ["e0", "e1"] if also else ["e0"],
                }
                return schema(
                    summary="学习两项内容",
                    uncertainties=[],
                    omissions=[],
                    evidence=[{**payload["previous_evidence"][0], "detail": verified}],
                    source_checks=[],
                    items=[replacement],
                )
            return await super().generate_stage(
                stage, instructions, payload, schema, images, deadline, trace
            )

    photo = tmp_path / "reading.png"
    photo.write_bytes(b"fixture")
    provider = Corrected()
    proposal = AnalysisAgentRunner(app.state.database, provider).run(
        AnalysisInput(existing_subjects=["语文", "英语"], image_paths=[photo]),
        family_id=family_headers["X-Family-ID"],
        child_id=child["id"],
    )
    assert provider.called["review"] == 2
    assert len(proposal.knowledge_points) == 2
    assert {p.name: [e.detail for e in p.direct_evidence] for p in proposal.knowledge_points} == {
        corrected: [verified, f"1：{also}"] if also else [verified],
        "汉字笔顺": [f"{len(exercises) - 1}：写出水的笔顺"],
    }
    assert not proposal._incomplete_sources


def test_poem_split_by_model_is_reviewed_as_one_work(app, child, family_headers, tmp_path):
    class Poems(Photos):
        async def generate_stage(
            self, stage, instructions, payload, schema, images, deadline, trace
        ):
            if schema.__name__ == "QuestionPage":
                task = "默写" if images[0][0] == "m1" else "解释字义"
                return schema(
                    status="content",
                    excerpt=task,
                    incomplete=False,
                    needs_context=False,
                    items=[
                        dict(
                            subject="语文",
                            locator="一",
                            stem=f"古诗《咏鹅》{task}",
                            target=f"《咏鹅》{task}",
                            focus=task,
                            form=task,
                            confidence="high",
                        )
                    ],
                )
            if schema.__name__ == "GroupPlan":
                return schema(groups=[[k] for k in payload["questions"]])
            if schema.__name__ == "KnowledgePlan":
                return schema(
                    summary="学习古诗",
                    omitted=[],
                    references=[],
                    items=[
                        dict(
                            name=f"古诗练习{i}",
                            category="古诗",
                            display_kind="concept",
                            review_method="主动回忆",
                            estimated_minutes=2,
                            groups=[k],
                        )
                        for i, k in enumerate(payload["groups"])
                    ],
                )
            if stage == "review":
                assert [x["name"] for x in payload["final_items"].values()] == ["古诗词《咏鹅》"]
            return await super().generate_stage(
                stage, instructions, payload, schema, images, deadline, trace
            )

    paths = [tmp_path / "one.png", tmp_path / "two.png"]
    for i, path in enumerate(paths):
        path.write_bytes(bytes([i]))
    result = AnalysisAgentRunner(app.state.database, Poems()).run(
        AnalysisInput(existing_subjects=["语文"], image_paths=paths + [paths[0]]),
        family_id=family_headers["X-Family-ID"],
        child_id=child["id"],
    )
    assert [p.name for p in result.knowledge_points] == ["古诗词《咏鹅》"]
    assert result.knowledge_points[0].display_kind == "poem"
    assert {e.image_index for e in result.knowledge_points[0].direct_evidence} == {1, 2, 3}


def test_repeated_photo_extracted_once_keeps_both_positions(app, child, family_headers, tmp_path):
    path = tmp_path / "repeat.png"
    path.write_bytes(b"fixture")
    provider = Photos()
    data = AnalysisInput(existing_subjects=["数学"], image_paths=[path, path])
    result = AnalysisAgentRunner(app.state.database, provider).run(
        data, family_id=family_headers["X-Family-ID"], child_id=child["id"]
    )
    assert provider.called["QuestionPage"] == 1
    assert [e.image_index for e in result.knowledge_points[0].direct_evidence] == [1, 2]


def test_incomplete_result_never_triggers_automatic_commit(
    app, client, child, family_headers, monkeypatch
):
    app.state.settings.automatic_intake_enabled = True
    original = service.make_plan

    def partial(db, submission, intent, proposal):
        proposal._incomplete_sources = True
        return original(db, submission, intent, proposal)

    monkeypatch.setattr(service, "make_plan", partial)

    def no_auto(*args, **kwargs):
        pytest.fail("incomplete proposal must never trigger save_segment")

    monkeypatch.setattr(service, "save_segment", no_auto)
    client.post(
        "/api/v1/subjects", headers=family_headers, json={"child_id": child["id"], "name": "数学"}
    ).raise_for_status()
    response = submit(client, family_headers, payload(child))
    assert response.status_code == 202
    assert app.state.worker.process_one()
    view = client.get("/api/v1/submissions/" + response.json()["id"], headers=family_headers).json()
    assert view["save_state"] == "needs_input"
    assert view["saved_count"] == 0
