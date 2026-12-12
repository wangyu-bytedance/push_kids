"""Parent edits survive both entry points but never count as confirmation."""

from copy import deepcopy
from datetime import timedelta

import pytest
from push_kids.learning.intake_models import LearningIntent
from push_kids.persistence.models import (
    KnowledgeItem,
    LearningRecord,
    LearningSubmission,
    ReviewItem,
)
from push_kids.platform.time import utcnow
from sqlalchemy import func, select

from tests.integration.test_automatic_intake_mysql import process
from tests.integration.test_canonical_knowledge_intake import URL, auto, post, setup, version
from tests.integration.test_multi_subject_confirmation import _draft, _subject


def legacy(client, app, child, headers):
    _subject(client, headers, child, "数学")
    sid = _draft(client, app, child, headers, "数学学习两位数加法")
    path = URL + "/" + sid
    source = client.get(path, headers=headers).json()
    if source["state"] == "queued":
        # MySQL 5.7 may round available_at up to the next whole second.
        assert process(app)
        source = client.get(path, headers=headers).json()
    assert source["state"] == "pending_confirmation"
    return path, source


def put(client, path, h, payload, key="keep-edits-1"):
    return client.put(path + "/edit-draft", headers={**h, "Idempotency-Key": key}, json=payload)


def payload(source):
    return dict(
        source_version=source["edit_draft_source"],
        expected_draft_revision=0,
        content=dict(
            mode="legacy",
            summary="家长的修改",
            source="",
            todo_indexes=[],
            points=[
                dict(
                    name="生字",
                    subject_name="语文",
                    category="识字",
                    review_method="听写",
                    estimated_minutes=2,
                ),
                dict(name="", subject_name="数学"),
            ],
        ),
    )


def test_missing_additive_fields_preserve_old_command_fingerprints():
    from push_kids.learning.schemas import ManualReplacement, ResolveSelection

    base = {"expected_input_revision": 1, "resolution_id": "first"}
    manual = {**base, "kind": None, "subject_id": "subject", "input_text": "内容"}
    picked = {
        **base,
        "subject_id": None,
        "slot_id": "slot",
        "candidate_id": "candidate",
        "supplement": None,
    }
    assert ManualReplacement(**manual).model_dump(mode="json") == manual
    assert ResolveSelection(**picked).model_dump(mode="json") == picked
    assert ResolveSelection(**picked, draft_revision=2).model_dump()["draft_revision"] == 2


def test_only_edits_can_round_trip(client, app, child, family_headers):
    path, original = legacy(client, app, child, family_headers)
    assert client.get(path + "/edit-draft", headers=family_headers).json()["draft_revision"] == 0
    body = payload(original)
    for _ in range(2):
        saved = put(client, path, family_headers, body)
        assert saved.status_code == 200, saved.text
        assert saved.json()["draft_revision"] == 1
    draft = client.get(path + "/edit-draft", headers=family_headers).json()
    assert draft == saved.json()
    assert draft["content"]["source"] == ""
    assert [p["name"] for p in draft["content"]["points"]] == ["生字", ""]
    assert draft["content"]["points"][0]["subject_name"] == "语文"
    assert client.get(path, headers=family_headers).json()["proposal"] == original["proposal"]
    with app.state.database.session_factory() as db:
        for m in (KnowledgeItem, LearningRecord, ReviewItem):
            assert db.scalar(select(func.count()).select_from(m)) == 0
    foreign = {"X-Family-ID": "other-family"}
    assert client.get(path + "/edit-draft", headers=foreign).status_code == 404
    assert put(client, path, foreign, body).status_code == 404
    changed = deepcopy(body)
    changed["content"]["summary"] = "另一个设备修改"
    assert put(client, path, family_headers, changed).status_code == 409
    assert put(client, path, family_headers, changed, "other-device").status_code == 409
    changed.update(expected_draft_revision=1)
    assert put(client, path, family_headers, changed, "other-device").json()["draft_revision"] == 2
    assert put(client, path, family_headers, body).status_code == 409
    assert (
        client.get(path + "/edit-draft", headers=family_headers).json()["content"]["summary"]
        == "另一个设备修改"
    )
    confirm = {"proposal": original["proposal"]}
    assert client.post(path + "/confirm", headers=family_headers, json=confirm).status_code == 409
    assert client.post(path + "/cancel", headers=family_headers).status_code == 409
    assert (
        client.post(
            path + "/cancel", headers=family_headers, json={"draft_revision": 2}
        ).status_code
        == 200
    )
    assert put(client, path, family_headers, changed, "after-cancel").status_code == 409
    with app.state.database.session_factory() as db:
        from push_kids.learning.intake_models import EditedDraft

        assert db.scalar(select(func.count()).select_from(EditedDraft)) == 0


@pytest.mark.parametrize(
    "invalid",
    [
        {"create_subject": True},
        {"raw_image": "x"},
        {"todo_indexes": [6]},
        {"points": [{"name": "测试", "original_index": 17}]},
        {"points": [{"name": "任意", "existing_knowledge_id": "foreign"}]},
        {"points": [{"name": "x" * 121}]},
        {"points": [{}] * 21},
    ],
)
def test_untrusted_references_are_rejected(client, app, child, family_headers, invalid):
    path, original = legacy(client, app, child, family_headers)
    command = payload(original)
    command["content"].update(invalid)
    assert put(client, path, family_headers, command).status_code in (409, 422)
    assert client.get(path + "/edit-draft", headers=family_headers).json()["draft_revision"] == 0


def test_draft_byte_limit_and_constant_query_count(client, app, family_headers, child):
    from sqlalchemy import event

    path, original = legacy(client, app, child, family_headers)
    command = payload(original)
    engine = app.state.database.engine
    reads = []

    def count(_conn, _cursor, sql, *_args):
        if sql.lstrip().upper().startswith("SELECT"):
            reads.append(sql)

    event.listen(engine, "before_cursor_execute", count)
    try:
        totals = []
        for index, size in enumerate([1, 20, 1]):
            command["expected_draft_revision"] = index
            command["content"]["points"] = [{"name": "合" * 120} for _ in range(size)]
            reads.clear()
            saved = put(client, path, family_headers, command, f"budget-test-{size}-{index}")
            assert saved.status_code == 200 and len(saved.content) < 65536
            totals.append(len(reads))
        assert totals[1] == totals[2] and 0 < totals[2] < 20
    finally:
        event.remove(engine, "before_cursor_execute", count)
    point = {"kind": "concept", "goal": "字" * 300, "boundary": "字" * 300, "focus": "字" * 300}
    command["content"] = {
        "mode": "pending",
        "edits": [{"slot_id": str(i), "form": point} for i in range(20)],
    }
    assert put(client, path, family_headers, command, "invalid-size").status_code == 422
    assert client.get(path + "/edit-draft", headers=family_headers).json()["draft_revision"] == 3


@pytest.mark.parametrize("all_slots", [True, False])
def test_only_remaining_managed_slots_survive(client, app, child, family_headers, all_slots):
    body = auto(setup(client, app, family_headers, child))
    body["input_text"] = "数学，学习了6的分与合，测量树的高度，估算操场面积"
    sid = post(client, family_headers, body).json()["id"]
    assert app.state.worker.process_one()
    path = URL + "/" + sid
    original = client.get(path, headers=family_headers).json()
    assert original["saved_count"] == 1 and len(original["resolutions"]) == 2
    slots = [s["slot_id"] for s in original["resolutions"]]
    edits = [dict(slot_id=s, form=dict(name=f"编辑{i}", kind="math")) for i, s in enumerate(slots)]
    data = dict(
        source_version=original["edit_draft_source"],
        expected_draft_revision=0,
        content={"mode": "pending", "edits": edits, "active_slot_id": slots[0]},
    )
    if not all_slots:
        data["content"]["edits"] = edits[:1]
    malformed = deepcopy(data)
    malformed["content"]["edits"][0]["form"]["confirmed"] = True
    assert put(client, path, family_headers, malformed).status_code == 422
    assert put(client, path, family_headers, data).status_code == 200
    assert (
        client.get(path, headers=family_headers).json()["commit_receipts"]
        == original["commit_receipts"]
    )
    choice = {
        **version(original),
        "slot_id": slots[0],
        "supplement": {
            "kind": "math",
            "name": "测量树高",
            "evidence": "用影长测量树高",
            "independent_from": "本题依据相似三角形",
            "confirmed": True,
            "structured_identity": {"method_code": "shadow", "boundary": "影长比例"},
        },
    }
    action = f"/{sid}/knowledge-resolutions"
    assert post(client, family_headers, choice, action, "old-confirm").status_code == 409
    choice["draft_revision"] = 1
    result = post(client, family_headers, choice, action, "new-confirm")
    assert result.status_code == 200, result.text
    draft = client.get(path + "/edit-draft", headers=family_headers).json()
    assert draft["draft_revision"] == 2
    assert draft["source_version"] == result.json()["edit_draft_source"] != data["source_version"]
    if all_slots:
        assert [e["slot_id"] for e in draft["content"]["edits"]] == slots[1:]
    else:
        assert draft["content"] is None
        next_edit = {
            "source_version": draft["source_version"],
            "expected_draft_revision": draft["draft_revision"],
            "content": {"mode": "pending", "edits": edits[1:]},
        }
        saved = put(client, path, family_headers, next_edit, "save-new-slot")
        assert saved.status_code == 200 and saved.json()["draft_revision"] == 3
        stale = client.post(path + "/cancel", headers=family_headers, json={"draft_revision": 1})
        assert stale.status_code == 409
        assert client.get(path + "/edit-draft", headers=family_headers).json() == saved.json()
        untouched = client.get(path, headers=family_headers).json()
        assert untouched["saved_count"] == 2 and untouched["unresolved_count"] == 1
    with app.state.database.session_factory() as db:
        db.get(LearningIntent, sid).expires_at = utcnow() - timedelta(days=1)
        db.commit()
    assert client.get(path + "/edit-draft", headers=family_headers).status_code == 409


def test_takeover_clears_stale_fields_without_reusing_their_revision(
    client, app, child, family_headers
):
    base = setup(client, app, family_headers, child)
    data = auto(base)
    data["input_text"] = "数学，测量树的高度"
    sid = post(client, family_headers, data).json()["id"]
    assert app.state.worker.process_one()
    path = URL + "/" + sid
    first = client.get(path, headers=family_headers).json()
    keep = {
        "source_version": first["edit_draft_source"],
        "expected_draft_revision": 0,
        "content": {"mode": "pending", "edits": [], "manual_text": "之前的编辑"},
    }
    assert put(client, path, family_headers, keep).status_code == 200
    takeover = {
        **version(first),
        "subject_id": base["subject_id"],
        "draft_revision": 1,
        "input_text": "估算操场面积",
    }
    result = post(client, family_headers, takeover, "/" + sid + "/manual-learning", "takeover-body")
    assert result.status_code == 200 and result.json()["unresolved_count"] == 1, result.text
    current = client.get(path + "/edit-draft", headers=family_headers).json()
    assert current["draft_revision"] == 2 and current["content"] is None
    assert (
        client.post(
            path + "/cancel", headers=family_headers, json={"draft_revision": 1}
        ).status_code
        == 409
    )
    assert client.get(path + "/edit-draft", headers=family_headers).json() == current


def test_replaced_proposal_does_not_accept_old_edits(client, app, child, family_headers):
    path, original = legacy(client, app, child, family_headers)
    with app.state.database.session_factory() as db:
        sub = db.get(LearningSubmission, original["id"])
        sub.proposal_json = str(sub.proposal_json) + " "
        db.commit()
    assert put(client, path, family_headers, payload(original)).status_code == 409


@pytest.mark.parametrize("whole_family", [False, True])
def test_deletion_purges_saved_edits_and_retry_keys_in_scope(client, app, whole_family):
    from push_kids.learning.intake_models import EditedDraft, LearningIntakeRequest

    from tests.integration.test_data_deletion import _actor, _child, _family

    actor = "edited-draft-owner"
    _family(client, actor, "测试家庭")
    child = _child(client, actor, "孩子甲")
    sibling = _child(client, actor, "孩子乙")
    for i, profile in enumerate([child, sibling]):
        path, original = legacy(client, app, profile, _actor(actor))
        assert (
            put(client, path, _actor(actor), payload(original), f"kept-child-draft-{i}").status_code
            == 200
        )
    target = "families/current" if whole_family else "children/" + child["id"]
    request = client.post(
        f"/api/v1/{target}/deletion-requests",
        headers=_actor(actor, "delete-edited-draft"),
        json={"confirmation_name": "测试家庭" if whole_family else "孩子甲"},
    )
    assert request.status_code == 202, request.text
    assert app.state.deletion_worker.process_one()
    with app.state.database.session_factory() as db:
        drafts = db.scalars(select(EditedDraft.child_id)).all()
        assert drafts == ([] if whole_family else [sibling["id"]])
        keys = db.scalar(
            select(func.count())
            .select_from(LearningIntakeRequest)
            .where(LearningIntakeRequest.command == "keep-edits")
        )
        assert keys == len(drafts)


def test_member_scope_is_checked_for_both_read_and_replay(client, app):
    from tests.integration.test_family_onboarding import _actor, _idempotent

    manager = "draft-manager"
    family = client.post(
        "/api/v1/families",
        headers=_idempotent(manager, "draft-family"),
        json={
            "display_name": "测试家庭",
            "relationship_label": "家长",
            "child": {"name": "测试孩子", "daily_budget_minutes": 15},
        },
    )
    assert family.status_code == 201
    child = family.json()["children"][0]
    path, original = legacy(client, app, child, _actor(manager))
    data = payload(original)
    url = path + "/edit-draft"
    assert put(client, path, _actor(manager), data).status_code == 200
    for role in ("viewer", "editor"):
        person = "draft-" + role
        invite = client.post(
            "/api/v1/families/current/invites",
            headers=_idempotent(manager, "invite-draft-" + role),
            json={},
        ).json()
        application = client.post(
            "/api/v1/family-requests",
            headers=_idempotent(person, "draft-request-" + role),
            json={"token": invite["token"], "relationship_label": "家人"},
        ).json()
        member = client.post(
            f"/api/v1/family-requests/{application['id']}/approve",
            headers=_idempotent(manager, "approve-draft-" + role),
            json={"role": role},
        ).json()
        assert client.get(url, headers=_actor(person)).status_code == (
            403 if role == "viewer" else 200
        )
        data["expected_draft_revision"] = 1
        assert put(client, path, _actor(person), data).status_code == (
            403 if role == "viewer" else 200
        )
        assert (
            client.delete(
                f"/api/v1/families/current/members/{member['id']}", headers=_actor(manager)
            ).status_code
            == 204
        )
        assert put(client, path, _actor(person), data).status_code == 403
        assert client.get(url, headers=_actor(person)).status_code == 403
