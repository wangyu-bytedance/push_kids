"""EDU-00-SPEC-02: wire conformance plus independent cross-field counterexamples."""

import ast
import hashlib
import json
from pathlib import Path

import pytest
from push_kids.curriculum_progress import contracts as progress
from push_kids.knowledge import content_contracts as content
from push_kids.knowledge import curriculum_directory_contracts as directory
from push_kids.learning import education_contracts as learning
from push_kids.material_analysis import contracts as material
from push_kids.mistakes import education_contracts as mistakes
from pydantic import TypeAdapter, ValidationError

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "specs/evidence/education-20261212/EDU-00"
EXAMPLES = json.loads((EVIDENCE / "examples-02.json").read_bytes())
MODULES = (material, content, directory, learning, mistakes, progress)
SHA = "a" * 64
AT = "2026-12-10T16:00:00+08:00"


def adapter(name):
    return TypeAdapter(next(getattr(module, name) for module in MODULES if hasattr(module, name)))


def sample(name, index=0):
    return [row["data"] for row in EXAMPLES["pass"] if row["schema"] == name][index]


def test_approved_schema_and_examples_are_the_reviewed_bytes():
    for name, digest in (
        (
            "EDU-CONTRACTS-02.openapi.json",
            "db495a26709333e99f0b5da56a8b35805f81b4874ef58bf018364bf36d2f2b0f",
        ),
        ("examples-02.json", "1e35ccf75af0b8d829c177cf2c817763662134736e43f439686eed43074da6e0"),
    ):
        assert hashlib.sha256((EVIDENCE / name).read_bytes()).hexdigest() == digest
    schemas = json.loads((EVIDENCE / "EDU-CONTRACTS-02.openapi.json").read_bytes())["components"][
        "schemas"
    ]
    assert len(schemas) == 118
    for name, schema in schemas.items():
        actual = adapter(name).json_schema()
        if schema.get("type") == "object":
            assert set(actual["properties"]) == set(schema["properties"]), name
            assert set(actual["required"]) == set(schema["required"]), name
            assert actual["additionalProperties"] is False, name


@pytest.mark.parametrize("row", EXAMPLES["pass"], ids=lambda row: row["schema"])
def test_frozen_positive_round_trip(row):
    codec = adapter(row["schema"])
    decoded = codec.validate_json(json.dumps(row["data"]))
    assert codec.validate_json(codec.dump_json(decoded)) == decoded
    if isinstance(decoded, (material.EducationValue, content.KnowledgeValue)):
        with pytest.raises(ValidationError):
            codec.validate_python({**row["data"], "family_override": "foreign"})


@pytest.mark.parametrize("row", EXAMPLES["fail"], ids=lambda row: row["schema"])
def test_frozen_negative(row):
    with pytest.raises(ValidationError):
        adapter(row["schema"]).validate_json(json.dumps(row["data"]))


@pytest.mark.parametrize(
    ("schema", "bad"),
    [
        ("ImageRef", {**sample("SourceRef"), "region": [2, 0, 1, 4]}),
        ("ImageRef", {**sample("SourceRef"), "region": [0, 1, 4, 1]}),
        ("TextRef", {**sample("SourceRef", 4), "end": 1}),
        ("Question", {**sample("QuestionPage")["items"][0], "parent_question_id": "q1"}),
        (
            "QuestionPage",
            {**sample("QuestionPage"), "items": [sample("QuestionPage")["items"][0]] * 2},
        ),
        (
            "InputBinding",
            {
                "batch_id": "b",
                "revision": 1,
                "actor": {"family_id": "f", "child_id": "c", "actor_id": "a"},
                "proposal_revision": 0,
                "occurred_at": AT,
                "created_at": AT,
                "kind": "learning",
                "authorization": "assisted",
                "digest": SHA,
            },
        ),
        ("LearningStart", {**sample("LearningStart"), "input_revision": True}),
        ("LearningStart", {**sample("LearningStart"), "input_text": "a\x00b"}),
        ("LearningConfirm", {**sample("LearningConfirm"), "confirmed_learned": 1}),
        (
            "LearningConfirm",
            {
                **sample("LearningConfirm"),
                "selections": sample("LearningConfirm")["selections"]
                + [{**sample("LearningConfirm")["selections"][0], "expected_draft_revision": 1}],
            },
        ),
        ("TargetProposal", {**sample("TargetProposal"), "source_ids": ["s2"]}),
        ("Resolution", {**sample("Resolution"), "coverage_eligible": True}),
        (
            "ResolveRequest",
            {"batch_id": "b", "revision": 2, "targets": [sample("TargetProposal")], "book": None},
        ),
        ("SaveLine", {**sample("SaveReceipt")["items"][0], "occurrence_id": None}),
        ("SelectionReceipt", {**sample("SaveReceipt")["next_selection"], "next_count": 2}),
        ("Content", {**sample("Content", 3), "sentence": "A different sentence"}),
        ("Content", {**sample("Content", 5), "title": "<script>alert(1)</script>"}),
        ("Content", {**sample("Content", 5), "rule": "https://invalid.example/remote"}),
        (
            "QuestionEdit",
            {
                "expected_revision": 1,
                "change": {
                    "action": "correct_field",
                    "field": {**sample("FieldValue", 3), "author": "verified_reference"},
                },
            },
        ),
    ],
    ids=lambda value: value if isinstance(value, str) else None,
)
def test_reject_invalid_authority_and_evidence(schema, bad):
    with pytest.raises(ValidationError):
        adapter(schema).validate_python(bad)


def test_batch_limits_and_partial_continuation():
    data = dict(
        batch_id="b",
        revision=1,
        intake_kind="learning",
        occurred_at=AT,
        created_at=AT,
        phase="partial",
        has_text=False,
        question_count=100,
        target_count=400,
        remaining=1,
        issue="needs_split",
        proposal_revision=1,
        decision_revision=0,
        processed_units=99,
        shared_parent_count=1,
        pages=[
            dict(
                media_id=f"m{i}",
                page_ordinal=i,
                width=300,
                height=400,
                transform_version=1,
                page_revision=1,
            )
            for i in range(1, 10)
        ],
        continuation=dict(
            last_reading_order=100,
            page_ordinal=9,
            after_source_id="s9",
            reason="needs_split",
            action="split_material",
            remaining_unknown=True,
        ),
    )
    assert material.Batch.model_validate(data).target_count == 400
    for delta in (
        {"question_count": 101},
        {"target_count": 401},
        {"continuation": None},
        {"pages": data["pages"] * 2},
        {"phase": "committed"},
    ):
        with pytest.raises(ValidationError):
            material.Batch.model_validate({**data, **delta})


def test_unknown_template_is_never_writable():
    partial = dict(
        content_id="ct",
        content={"kind": "summary_only", "summary": None},
        observed_points=[],
        read_only=True,
        issue="unsupported_scope",
        content_revision=1,
        unknown_fields=[],
        unasked_fields=[],
        part=1,
        part_count=1,
    )
    assert content.ContentView.model_validate(partial).read_only
    with pytest.raises(ValidationError):
        content.ContentView.model_validate({**partial, "read_only": False})


def test_partial_does_not_authorize_complete_directory():
    scope = dict(
        subject="英语",
        grade=2,
        edition_id="e",
        edition_revision=None,
        volume="全一册",
        catalog_revision="r",
        publisher="示例",
        edition_name="课本",
        starting_grade=None,
    )
    assert directory.DirectoryRequest(scope=scope, limit=20, cursor=None).scope.grade == 2
    with pytest.raises(ValidationError):
        directory.DirectoryRequest.model_validate(
            dict(scope=scope, limit=20, cursor=None, child_id="x")
        )
    with pytest.raises(ValidationError):
        directory.DirectoryProof.model_validate(
            dict(
                scope=scope,
                source_revision="s",
                directory_revision=SHA,
                page_count=1,
                total=51,
                chapter_count=1,
                complete=True,
            )
        )


def test_legacy_learning_projection_keeps_original_consent_and_context():
    from push_kids.learning.schemas import PhotoDraftCreate, SubmissionCreate

    old = SubmissionCreate(
        child_id="c", occurred_at=AT, input_text="认读", curriculum_context={"volume": "上册"}
    )
    assert old.save_mode == "manual_confirm" and not old.save_intent
    assert old.curriculum_context == {"volume": "上册"} and old.input_revision is None
    with pytest.raises(ValidationError):
        learning.LearningStart.model_validate(old.model_dump())
    # Only the common fields are compared. The old route retains its own scope and context.
    new = learning.LearningStart.model_validate(sample("LearningStart"))
    for key in ("occurred_at", "input_text", "save_mode", "save_intent", "record_another_event"):
        assert getattr(old, key) == getattr(new, key)
    photo = PhotoDraftCreate(child_id="c", occurred_at=AT)
    assert photo.expected_media_count is None
    with pytest.raises(ValidationError):
        learning.LearningStart.model_validate(
            {
                **sample("LearningStart"),
                "expected_media_count": photo.expected_media_count,
                "input_text": None,
            }
        )
    for cls in (SubmissionCreate, PhotoDraftCreate):
        with pytest.raises(ValidationError):
            cls(
                child_id="c",
                occurred_at=AT,
                input_text="旧资料",
                save_mode="auto",
                save_intent=True,
            )


def test_legacy_mistake_regions_do_not_authorize_assisted_checking():
    from push_kids.agent_processing.question_validation import legacy_region
    from push_kids.mistakes.schemas import Selection

    original = Selection.model_validate(
        dict(
            input_revision=3,
            mode="regions",
            regions=[dict(media_id="m1", item="1", box=[0.1015, 0.0201, 0.2, 0.3])],
        )
    )
    region = original.regions[0]
    projected = mistakes.Recognize(
        expected_revision=original.input_revision,
        mode=original.mode,
        numbers=[],
        confirmed_all=original.confirmed_all,
        record_another_event=original.record_another_event,
        regions=[
            mistakes.RegionSelection(
                media_id=region.media_id, region=legacy_region(region.box), transform_version=1
            )
        ],
    )
    assert projected.mode == "regions" and not projected.confirmed_all
    assert projected.regions[0].region == [101, 20, 302, 321]
    with pytest.raises(ValidationError):
        mistakes.Recognize.model_validate({**projected.model_dump(), "mode": "assisted"})
    unknown = material.FieldValue.model_validate(sample("FieldValue", 1))
    assert unknown.value.text is None and unknown.value.status == "legacy_unknown"
    with pytest.raises(ValidationError):
        material.FieldValue.model_validate(
            {**unknown.model_dump(), "value": dict(status="not_present", text=None)}
        )


def test_pure_contract_dependencies():
    for module in MODULES:
        source = Path(module.__file__)
        for node in ast.walk(ast.parse(source.read_text())):
            if isinstance(node, ast.ImportFrom):
                name = node.module or ""
                assert name.split(".")[0] not in {"fastapi", "sqlalchemy", "openai"}
                if name.startswith("push_kids."):
                    assert name in {m.__name__ for m in MODULES}
                    if module in (content, directory):
                        assert name.startswith("push_kids.knowledge.")
                    if module is learning:
                        assert "curriculum_progress" not in name


@pytest.mark.parametrize(
    "delta", ["family_id", "child_id", "actor_id", "batch", "revision", "proposal", "choice"]
)
def test_menu_must_match_the_authenticated_snapshot(delta):
    actor = material.ActorScope(family_id="f", child_id="c", actor_id="parent")
    current = material.InputBinding(
        batch_id="b",
        revision=1,
        proposal_revision=2,
        actor=actor,
        occurred_at=AT,
        created_at=AT,
        kind="learning",
        authorization="manual_confirm",
        digest=SHA,
    )
    menu = {}
    selections = []
    for key in ("one", "two"):
        menu[key] = learning.AggregateDetail(
            aggregate_id=key,
            subject_id="math",
            kind="math",
            name="例题",
            canonical_id=None,
            resolution="ambiguous",
            origin="parent_manual",
            lookup="not_requested",
            member_count=1,
            source_count=1,
            question_count=1,
            focus_count=0,
            draft_revision=3,
            state="edited",
            goal="分解",
            boundary="十以内",
            content_id="content" + key,
            candidates=[
                directory.Candidate(candidate_id="candidate-" + key, name="候选", difference="数域")
            ],
            editable_fields=[],
            difference=None,
            content_revision=1,
        )
        selections.append(
            dict(
                aggregate_id=key,
                expected_draft_revision=3,
                definition_decision=dict(action="reuse", candidate_id="candidate-" + key),
            )
        )
    args = dict(actor=actor, issued_to=actor, current=current, batch_id="b", offered=menu)
    decision = {**sample("LearningConfirm"), "selections": selections}
    assert not learning.LearningConfirm.model_validate(decision).rejected_choices(**args)
    rejected = {"one", "two"}
    if delta in {"family_id", "child_id", "actor_id"}:
        args["issued_to"] = actor.model_copy(update={delta: "foreign"})
    elif delta == "batch":
        args["batch_id"] = "other"
    elif delta == "revision":
        decision["expected_revision"] = 2
    elif delta == "proposal":
        decision["expected_proposal_revision"] = 1
    else:
        selections[0]["definition_decision"]["candidate_id"] = "candidate-two"
        rejected = {"one"}
    assert learning.LearningConfirm.model_validate(decision).rejected_choices(**args) == rejected


def test_wire_size_uses_utf8_envelope_and_actual_cursor():
    base = sample("QuestionPage")["items"][0]
    rows = [
        {
            **base,
            "question_id": f"q{i}",
            "parent_question_id": None,
            "reading_order": i,
            "summary": "课" * 300,
            "display_locator": "题" * 80,
        }
        for i in range(1, 51)
    ]

    def size():
        return len(
            json.dumps(
                {"schema_version": "edu.2", "data": page}, ensure_ascii=False, separators=(",", ":")
            ).encode()
        )

    page = {"snapshot": SHA, "items": rows, "next_cursor": "x"}
    while size() > 65536:
        rows.pop()
    page["next_cursor"] += "x" * (65536 - size())
    encoded = material.encode_success(material.QuestionPage.model_validate(page))
    assert len(encoded) == 65536 and json.loads(encoded)["data"] == page
    page["next_cursor"] += "x"
    with pytest.raises(ValueError, match="needs_split"):
        material.encode_success(material.QuestionPage.model_validate(page))


@pytest.mark.parametrize("case", ["repeat", "nested", "oversized", "nan", "utf8"])
def test_original_json_rejects_duplicate_keys_and_oversize(case):
    raw = json.dumps(sample("LearningConfirm"), separators=(",", ":")).encode()
    assert material.decode_request(learning.LearningConfirm, raw.ljust(65536)).confirmed_learned
    bad = {
        "repeat": b'{"expected_revision":9,' + raw[1:],
        "nested": raw.replace(b'"confirmed":true', b'"confirmed":false,"confirmed":true'),
        "oversized": raw.ljust(65537),
        "nan": raw.replace(b'"expected_revision":1', b'"expected_revision":NaN'),
        "utf8": raw + b"\xff",
    }[case]
    with pytest.raises(ValueError):
        material.decode_request(learning.LearningConfirm, bad)


def test_selection_token_never_in_debug_repr():
    receipt = learning.SaveReceipt.model_validate(sample("SaveReceipt"))
    command = progress.BackfillConfirm.model_validate(sample("BackfillConfirm"))
    assert not command.review_opt_in
    assert receipt.next_selection.selection_token not in repr(receipt)
    assert command.selection_token not in repr(command)
    assert command.selection_token not in repr(
        progress.CurrentSelection(selection_token=command.selection_token, expected_revision=2)
    )


def test_shared_scalar_constraints_are_identical():
    for name in ("Id", "Cursor", "Digest", "Issue"):
        assert (
            TypeAdapter(getattr(material, name)).json_schema()
            == TypeAdapter(getattr(content, name)).json_schema()
        )
    with pytest.raises(ValidationError):
        adapter("Instant").validate_python("2026-12-10T16:00:00+00:99")


def test_stage_shard_and_confirmation_limits():
    keys = [
        dict(batch_id="b", revision=1, question_id=f"q{i}", item_key=f"k{i}", source_ids=[f"s{i}"])
        for i in range(21)
    ]
    data = dict(
        skill="identify-knowledge",
        stage="target",
        schema_version="edu.2",
        prompt_sha=SHA,
        schema_sha=SHA,
        shard=1,
    )
    assert len(material.StageBinding(**data, keys=keys[:20]).keys) == 20
    for bad in (
        keys,
        [keys[0], {**keys[1], "item_key": "k0"}],
        [keys[0], {**keys[1], "revision": 2}],
    ):
        with pytest.raises(ValidationError):
            material.StageBinding(**data, keys=bad)
    selection = sample("LearningConfirm")["selections"][0]
    choices = [{**selection, "aggregate_id": f"a{i}"} for i in range(101)]
    assert (
        len(
            learning.LearningConfirm.model_validate(
                {**sample("LearningConfirm"), "selections": choices[:100]}
            ).selections
        )
        == 100
    )
    with pytest.raises(ValidationError):
        learning.LearningConfirm.model_validate(
            {**sample("LearningConfirm"), "selections": choices}
        )


CASES03 = json.loads((EVIDENCE / "examples-03.json").read_bytes())


def test_03_is_the_approved_delta_and_is_opt_in():
    for name, digest in (
        (
            "contract-03.delta.json",
            "a2e2caf8fa95c62619ae118e2f87f9cfe1ee6582f6d7239f36d3f4d76de31722",
        ),
        ("examples-03.json", "f1404466e6c2f92301bc9618d6f84e3b068d28963e815bdfb99be09c229094ae"),
    ):
        assert hashlib.sha256((EVIDENCE / name).read_bytes()).hexdigest() == digest
    delta = json.loads((EVIDENCE / "contract-03.delta.json").read_bytes())
    for name, schema in delta["schemas"].items():
        actual = adapter(name).json_schema()
        assert set(actual["properties"]) == set(schema["properties"])
        assert set(actual["required"]) == set(schema["required"])
        assert actual["additionalProperties"] is False
    base = dict(
        learning=True,
        mistake=False,
        progress=True,
        assisted=False,
        auto_save=True,
        writable=True,
        content_versions=[],
    )
    old = material.Capabilities.model_validate(base)
    with pytest.raises(ValidationError):
        material.Capabilities03.model_validate(old.model_dump())
    extended = material.Capabilities03(**base, contract_revision="EDU-CONTRACTS-03")
    with pytest.raises(ValidationError):
        material.Capabilities.model_validate(extended.model_dump())
    with pytest.raises(ValidationError):
        material.Version.model_validate(CASES03["pass"][0][1])
    with pytest.raises(ValidationError):
        progress.Select.model_validate(CASES03["pass"][1][1])
    assert progress.Select03.model_validate(sample("Select")).model_dump() == sample("Select")


@pytest.mark.parametrize(("name", "case"), CASES03["pass"])
def test_approved_03_positive(name, case):
    codec = adapter(name)
    parsed = codec.validate_python(case)
    assert codec.validate_json(codec.dump_json(parsed)) == parsed


@pytest.mark.parametrize(("name", "case"), CASES03["fail"])
def test_approved_03_negative(name, case):
    with pytest.raises(ValidationError):
        adapter(name).validate_python(case)


@pytest.mark.parametrize(
    "field", ["revision", "proposal_revision", "decision_revision", "cancel_revision"]
)
def test_late_cancel_cannot_discard_another_edit(field):
    command = material.CancelPending.model_validate(CASES03["pass"][0][1])
    snapshot = material.BatchSnapshot(
        batch_id="b",
        revision=1,
        proposal_revision=2,
        decision_revision=0,
        cancel_revision=3,
        intake_kind="learning",
        occurred_at=AT,
        created_at=AT,
        phase="ready",
        pages=[],
        has_text=True,
        question_count=2,
        target_count=2,
        remaining=2,
        issue=None,
        continuation=None,
        processed_units=2,
        shared_parent_count=0,
    )
    assert command.matches(snapshot)
    assert not command.matches(snapshot.model_copy(update={field: getattr(snapshot, field) + 1}))
    for bad in (True, -1, 2**31, None):
        with pytest.raises(ValidationError):
            material.CancelPending.model_validate(
                {**command.model_dump(), "expected_" + field: bad}
            )
    with pytest.raises(ValidationError):
        material.Batch.model_validate(snapshot.model_dump())


@pytest.mark.parametrize("index", [1, 2])
def test_exact_selection_does_not_confuse_chapters_or_repeat_ids(index):
    case = CASES03["pass"][index][1]
    scope = case["scope"]
    ids = [f"c{i:03}" for i in range(1, 125)]
    one = progress.Select03.model_validate(case)
    remaining = [key for key in ids if key not in one.scope.excluded_candidate_ids]
    assert len(remaining) == 123 and "c062" not in remaining
    assert len(remaining[:100]) == 100 and len(remaining[100:]) == 23
    full = {**scope, "excluded_candidate_ids": ids[:100]}
    assert (
        progress.Select03.model_validate({**case, "scope": full}).scope.excluded_candidate_ids
        == ids[:100]
    )
    for bad in ([], ids[:101], ["c062", "c062"]):
        with pytest.raises(ValidationError):
            progress.Select03.model_validate(
                {**case, "scope": {**scope, "excluded_candidate_ids": bad}}
            )
    mixed = (
        {**scope, "chapter_id": "ch1"}
        if index == 1
        else {"mode": "chapter_except", "excluded_candidate_ids": ["c1"]}
    )
    with pytest.raises(ValidationError):
        progress.Select03.model_validate({**case, "scope": mixed})


def test_receipt_pages_are_unique_bounded_and_never_grant_actions():
    item = CASES03["pass"][3][1]["items"][0]
    rows = [{**item, "operation_id": str(n).zfill(100)} for n in range(50)]
    page = learning.ReceiptRefPage(items=rows, next_cursor="x" * 1500)
    assert len(material.encode_success(page)) < 65536
    for bad in [
        rows + [item],
        [item, {**item, "revision": 3}],
        [{**item, "selection_token": "x" * 43}],
    ]:
        with pytest.raises(ValidationError):
            learning.ReceiptRefPage(items=bad, next_cursor=None)
    with pytest.raises(ValidationError):
        learning.ReceiptRefPage(items=[], next_cursor="orphan")


@pytest.mark.parametrize(
    "relation",
    [
        "a<b，c>d",
        "a<b>c",
        "a < b，c > d",
        "a < b > c",
        "x<y,z>w",
        "1<x>2",
        "2<3",
        "a < b 且 c > d",
        "5 < x ≤ 9，y > 3",
        "a<b 或 c≥3 且 d>2",
        "甲<b 且 c>乙",
        "a<b ∧ c>d，e < f ∨ g > h",
        "a < b\nc > d",
        "a<b>c<d>e",
        "1 < x ≤ 2 或 3 < y ≥ 2，z > 0",
        "x < y + 2，z > 3",
        "若 a < b 且 c > d，则 x ≤ y",
        "a < b 且 c >= d",
        "AB < CD 且 EF > GH",
        "0 < a 且 a+b=10，b > 2",
        "a < b and c > d",
        "a<b and c>d",
        "a<b 且 c>=d",
        "0<a 且 a+b=10，b>2",
        "AB<CD 且 EF>GH",
        "0.1 < t and t > .5",
        "a<b>.5",
        "a<b>=c",
        "x < y and y < z or z >= .2",
        "1 < x / 2，y > -3.5",
        "AB<CD and EF>GH",
        "AB < CD and EF > GH",
        "1<x and x=2",
        "1 < x and x = 2",
        "a<b and c=2",
        "a < b and c = 2",
        "width<height or speed>distance",
        "width < height or speed > distance",
        "(AB+CD)<EF and GH>(JK-LM)",
        "(AB+CD) < EF and GH > (JK-LM)",
        "AB<CD>EF",
        "AB < CD > EF",
        "x<area and area=length*width",
        "x < area and area = length*width",
        "（甲+乙）<ab xor cd>（丙+丁）",
        "（甲+乙） < ab xor cd > （丙+丁）",
        ".5<x and y>=-1.25",
        ".5 < x and y >= -1.25",
        "a<(b+c) and d>(e-f)",
        "a < (b+c) and d > (e-f)",
        "xy<uv AND mn>op",
        "xy < uv AND mn > op",
    ],
)
def test_comparisons_remain_exact_plain_text(relation):
    from push_kids.knowledge.content_templates import (
        content_parts,
        read_content_view,
        validate_content,
    )

    data = {**sample("Content", 4), "relations": [relation], "conditions": [relation]}
    change = dict(
        expected_revision=1,
        expected_proposal_revision=1,
        expected_content_revision=1,
        expected_draft_revision=0,
        edit=dict(
            action="edit",
            name="比较",
            goal="判断大小",
            boundary="整数",
            subject_id="math",
            content=data,
            focus=[],
        ),
    )
    raw = json.dumps(change, ensure_ascii=False).encode()
    draft = material.decode_request(learning.DraftChange, raw)
    rebuilt = validate_content(draft.edit.content.model_dump())
    assert rebuilt.relations == rebuilt.conditions == [relation]
    (part,) = content_parts(
        rebuilt, content_id="c", revision=1, source_ids=rebuilt.diagram_source_ids or ["s"]
    )
    result = read_content_view(part.model_dump()).content
    assert result.relations == result.conditions == [relation]


@pytest.mark.parametrize(
    "value",
    [
        "<script>坏</script>",
        "<b>内容</b>",
        "<i>",
        "x<b>bold</b>",
        "x<b>bold",
        "text<b>c",
        "a<b>c</b>",
        "a<b onclick='x'>c",
        "a<b\nonclick=x>c",
        "a<b hidden>c",
        "a<b />c",
        "a<script>c",
        "a<SCRIPT>c",
        "a<b 且 c>d <img src=x>",
        "a<b 且 c>d</script>",
        "a<b>c <a href='x'>d",
        "a<b>c //example.invalid/img",
        '<img alt="1<2">',
        "<img alt='1<2'>",
        '<img alt="1 > 0 且 1 < 2" src="x" />',
        '<svg data-note="x<y" onload="bad()">',
        '<a title="1<2" href="x">链接</a>',
        'a<b 且 d>e <img alt="a<b>c">',
        'a<b <img alt="1<2">',
        '<X-Label data-text="x<y">值</X-Label>',
        '<img 标题="1<2">',
        '<img\nalt="1<2">',
        "<input disabled>",
        "<br/>",
        '1<x and x=2 <img alt="x<y">',
        'AB<CD and EF>GH <a title="x>y">链接</a>',
        'a<b title="x > y and y < z">c',
        "a<b title='x > y and y < z'>c",
        "a<b data-index=2>c",
        "a<b aria-label='x'/>c",
        "a<b and c>d</b>",
        "<a href='x'>",
        "<img src=x>",
        "<SVG/onload=x>",
        "<x:y test='x'/>",
        "<!--comment-->",
        "<?xml version='1.0'?>",
        "ftp://example.invalid/a",
        "//example.invalid/img",
        "DATA:image/png,x",
        "file:///tmp/example",
        "javascript:run()",
        "vbscript:x",
        "https://example.invalid",
        "https ://example.invalid",
    ],
)
def test_markup_and_remote_content_are_not_comparisons(value):
    with pytest.raises(ValidationError):
        content.Math.model_validate({**sample("Content", 4), "relations": [value]})


@pytest.mark.parametrize("value", ["0001-01-01T00:00:00+08:00", "9999-12-31T23:59:59-01:00"])
def test_utc_overflow_is_invalid_input_before_backfill(value):
    from datetime import datetime

    for timestamp in (value, datetime.fromisoformat(value)):
        with pytest.raises(ValidationError, match="invalid_input") as error:
            progress.BackfillConfirm.model_validate(
                {**sample("BackfillConfirm"), "occurred_at": timestamp}
            )
        assert value not in str(error.value)
    for schema, name in (
        (progress.BackfillConfirm, "BackfillConfirm"),
        (mistakes.MistakeStart, "MistakeStart"),
    ):
        raw = json.dumps({**sample(name), "occurred_at": value}).encode()
        with pytest.raises(ValidationError, match="invalid_input") as error:
            material.decode_request(schema, raw)
        assert value not in str(error.value)


@pytest.mark.parametrize("value", ["0001-01-01T08:00:00+08:00", "9999-12-31T22:59:59-01:00"])
def test_representable_utc_edges_keep_the_original_offset(value):
    from datetime import datetime

    parsed = adapter("Instant").validate_python(value)
    assert parsed.isoformat() == datetime.fromisoformat(value).isoformat()


@pytest.mark.parametrize("outcome", ["needs_review", "missing_material", "excluded"])
@pytest.mark.parametrize(
    ("field", "key"), [("mistake_id", "m"), ("attempt_id", "a"), ("attempt_revision", 1)]
)
def test_unsaved_observation_cannot_advertise_formal_ids(outcome, field, key):
    from push_kids.mistakes.education_queries import entry_summary

    base = dict(
        subject_id="math",
        subject_resolution="resolved",
        question_id="q",
        item_id="i",
        display_locator=None,
        outcome=outcome,
        issue=None,
        mistake_id=None,
        attempt_id=None,
        attempt_revision=None,
        review_state=None,
        scope_deferred=False,
        source_mode="teacher_marked",
        answer_verdict="not_checked",
        process_verdict="not_checked",
        first_error=None,
        inherited_from=None,
        error_kind="unknown",
        field_roles=[],
        content_ids=[],
        corrected_at=None,
        batch_id="b",
        revision=1,
        decision_revision=1,
        question_revision=1,
        legacy=False,
    )
    clean = mistakes.Observation.model_validate(base)
    assert clean.mistake_id is None
    assert entry_summary(clean).outcome == outcome
    staged = mistakes.Observation.model_validate(
        {**base, "outcome": "saved", "scope_deferred": True}
    )
    assert staged.attempt_id is None
    legacy = mistakes.Observation.model_validate(
        {
            **base,
            "outcome": "saved",
            "legacy": True,
            "mistake_id": "m",
            "attempt_id": "a",
            "item_id": None,
            "question_id": None,
            "batch_id": None,
            "revision": None,
            "decision_revision": None,
            "source_mode": "legacy_unknown",
        }
    )
    assert legacy.attempt_revision is None
    with pytest.raises(ValidationError):
        mistakes.Observation.model_validate({**base, field: key})
    with pytest.raises(ValidationError):
        entry_summary(clean.model_copy(update={field: key}))


@pytest.mark.parametrize("control", ["\0", "\t", "\r", "\x1f", "\x7f", "\x80", "\x85", "\x9f"])
@pytest.mark.parametrize("shape", ["material", "knowledge"])
def test_control_characters_rejected_but_body_line_feeds_retained(control, shape):
    if shape == "material":

        def parse(text):
            return learning.LearningStart.model_validate(
                {**sample("LearningStart"), "input_text": text}
            ).input_text
    else:

        def parse(text):
            return content.Math.model_validate(
                {**sample("Content", 4), "relations": [text]}
            ).relations[0]

    assert parse("第一行\n第二行") == "第一行\n第二行"
    with pytest.raises(ValidationError):
        parse("前" + control + "后")
