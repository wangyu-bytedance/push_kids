"""Narrow knowledge/notification cleanup keeps unrelated business ownership intact."""

from datetime import timedelta

import pytest
from push_kids.knowledge.catalog_cleanup import (
    preflight_catalog_cleanup as preflight_knowledge,
)
from push_kids.knowledge.catalog_cleanup import purge_catalog_cleanup as purge_knowledge
from push_kids.knowledge.historical_models import HistoricalReviewBatch
from push_kids.knowledge.learning_context import KnowledgeInputClock
from push_kids.notifications.catalog_cleanup import (
    preflight_catalog_cleanup as preflight_notifications,
)
from push_kids.notifications.catalog_cleanup import purge_catalog_cleanup as purge_notifications
from push_kids.persistence.models import (
    Child,
    Family,
    FamilyMember,
    NotificationDelivery,
    NotificationDeliveryChild,
    WeChatActorBinding,
)
from push_kids.platform.errors import ConflictError, NotFoundError
from push_kids.platform.time import local_date, utcnow
from sqlalchemy import select


def other_child(client, family_headers):
    return client.post(
        "/api/v1/children", headers=family_headers, json={"name": "独立档案", "grade": "小学二年级"}
    ).json()["id"]


def freeze(app, child_id):
    with app.state.database.session_factory.begin() as db:
        db.get(Child, child_id).deleting = True


def add_member(db, family):
    db.add(Family(id=family, display_name="测试家庭"))
    actor = WeChatActorBinding(app_id="test-app", subject_hmac=family)
    db.add(actor)
    db.flush()
    member = FamilyMember(family_id=family, actor_binding_id=actor.id, relationship_label="家长")
    db.add(member)
    db.flush()
    return member.id


def delivery(db, family, member_id, kind, children, key, *, leased=False):
    row = NotificationDelivery(
        family_id=family,
        member_id=member_id,
        type=kind,
        dedupe_key=key,
        payload_json='{"title":"测试提醒"}',
        scheduled_at=utcnow(),
        state="sending" if leased else "pending",
        lease_until=utcnow() + timedelta(minutes=5) if leased else None,
    )
    db.add(row)
    db.flush()
    for child_id in children:
        db.add(NotificationDeliveryChild(delivery_id=row.id, child_id=child_id))
    db.flush()
    return row.id


def test_knowledge_removes_private_journal_and_context_only_for_target(
    app, client, family_headers, child
):
    family, cid = family_headers["X-Family-ID"], child["id"]
    sibling = other_child(client, family_headers)
    foreign = other_child(client, {"X-Family-ID": "other-family"})
    with app.state.database.session_factory.begin() as db:
        for i, (fid, target) in enumerate(
            ((family, cid), (family, sibling), ("other-family", foreign))
        ):
            db.add(
                HistoricalReviewBatch(
                    id=str(i),
                    family_id=fid,
                    child_id=target,
                    state="applied",
                    rollback_json='{"private":"old learning"}',
                )
            )
            db.add(
                KnowledgeInputClock(
                    family_id=fid, child_id=target, observed_since=local_date(), input_revision=5
                )
            )
    with app.state.database.session_factory() as db:
        preflight_knowledge(db, family, cid)
        with pytest.raises(ConflictError, match="catalog_maintenance_required"):
            purge_knowledge(db, family, cid)
        with pytest.raises(NotFoundError):
            preflight_knowledge(db, "wrong-family", cid)
    freeze(app, cid)
    with app.state.database.session_factory() as db:
        purge_knowledge(db, family, cid)
        assert db.get(HistoricalReviewBatch, "0") is None
        db.rollback()
    with app.state.database.session_factory.begin() as db:
        assert db.get(HistoricalReviewBatch, "0") is not None
        purge_knowledge(db, family, cid)
    with app.state.database.session_factory() as db:
        assert set(db.scalars(select(HistoricalReviewBatch.id))) == {"1", "2"}
        clocks = list(db.scalars(select(KnowledgeInputClock)))
        assert {row.child_id for row in clocks} == {sibling, foreign}
        assert all(row.input_revision == 5 for row in clocks)


def test_notifications_preserve_activity_sibling_family_and_rollback(
    app, client, family_headers, child
):
    family, cid = family_headers["X-Family-ID"], child["id"]
    sibling = other_child(client, family_headers)
    foreign = other_child(client, {"X-Family-ID": "other-family"})
    with app.state.database.session_factory.begin() as db:
        member, outsider = add_member(db, family), add_member(db, "other-family")
        target = delivery(db, family, member, "review_digest", [cid], "target")
        preserved = {
            delivery(db, family, member, "schedule_reminder", [cid], "activity"),
            delivery(db, family, member, "review_digest", [sibling], "sibling"),
            delivery(db, "other-family", outsider, "review_digest", [foreign], "foreign"),
            delivery(db, family, member, "member_application", [], "application"),
        }
    with app.state.database.session_factory() as db:
        assert preflight_notifications(db, family, cid) == [target]
    freeze(app, cid)
    with app.state.database.session_factory() as db:
        purge_notifications(db, family, cid)
        assert db.get(NotificationDelivery, target) is None
        db.rollback()
    with app.state.database.session_factory.begin() as db:
        assert db.get(NotificationDelivery, target) is not None
        purge_notifications(db, family, cid)
    with app.state.database.session_factory() as db:
        assert set(db.scalars(select(NotificationDelivery.id))) == preserved
        assert len(list(db.scalars(select(NotificationDeliveryChild)))) == 3
        assert preflight_notifications(db, family, cid) == []


@pytest.mark.parametrize("case", ["mixed", "unscoped", "lease", "foreign"])
def test_notification_preflight_refuses_ambiguous_or_active_delivery(
    app, client, family_headers, child, case
):
    family, cid = family_headers["X-Family-ID"], child["id"]
    sibling = other_child(client, family_headers)
    with app.state.database.session_factory.begin() as db:
        fid = "other-family" if case == "foreign" else family
        member = add_member(db, fid)
        children = [cid, sibling] if case == "mixed" else ([] if case == "unscoped" else [cid])
        target = delivery(
            db, fid, member, "review_digest", children, "test", leased=case == "lease"
        )
    with app.state.database.session_factory() as db:
        with pytest.raises(ConflictError, match="catalog_notification_"):
            preflight_notifications(db, family, cid)
        assert db.get(NotificationDelivery, target) is not None
    freeze(app, cid)
    with app.state.database.session_factory() as db:
        with pytest.raises(ConflictError, match="catalog_notification_"):
            purge_notifications(db, family, cid)
        assert db.get(NotificationDelivery, target) is not None


def test_knowledge_preflight_rejects_cross_family_journal(app, family_headers, child):
    family, cid = family_headers["X-Family-ID"], child["id"]
    with app.state.database.session_factory.begin() as db:
        db.add(
            HistoricalReviewBatch(
                id="foreign",
                family_id="other-family",
                child_id=cid,
                state="applied",
                rollback_json="{}",
            )
        )
    freeze(app, cid)
    with app.state.database.session_factory() as db:
        for check in (preflight_knowledge, purge_knowledge):
            with pytest.raises(ConflictError, match="catalog_knowledge_cross_scope_reference"):
                check(db, family, cid)
        assert db.get(HistoricalReviewBatch, "foreign") is not None


def test_owner_caps_reject_without_deletion(app, family_headers, child, monkeypatch):
    family, cid = family_headers["X-Family-ID"], child["id"]
    with app.state.database.session_factory.begin() as db:
        db.add(
            HistoricalReviewBatch(
                id="target", family_id=family, child_id=cid, state="applied", rollback_json="{}"
            )
        )
        member = add_member(db, family)
        target = delivery(db, family, member, "review_digest", [cid], "target")
    freeze(app, cid)
    monkeypatch.setattr("push_kids.knowledge.catalog_cleanup._JOURNAL_CAP", 0)
    monkeypatch.setattr("push_kids.notifications.catalog_cleanup._DIGEST_CAP", 0)
    with app.state.database.session_factory() as db:
        for check in (preflight_knowledge, purge_knowledge):
            with pytest.raises(ConflictError, match="catalog_knowledge_scope_limit"):
                check(db, family, cid)
        for check in (preflight_notifications, purge_notifications):
            with pytest.raises(ConflictError, match="catalog_notification_scope_limit"):
                check(db, family, cid)
        assert db.get(HistoricalReviewBatch, "target") is not None
        assert db.get(NotificationDelivery, target) is not None
