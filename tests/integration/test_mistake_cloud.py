"""Exercise the cloud ticket/claim/materialization contract without external transfer."""

from tests.integration.test_cloud_runtime import (
    FakeWeChatCloudMediaStore,
    _bind_family,
    _cloud_headers,
    _cloud_settings,
)
from tests.integration.test_mistake_notebook import command, run_sheet, sheet, subject


def test_claimed_notebook_photo_is_private_scoped_and_reclaimed(client, app, family_headers, child):
    cid = child["id"]
    sid = subject(client, family_headers, cid)
    settings = _cloud_settings()
    with app.state.database.session_factory() as db:
        _bind_family(db, family_headers["X-Family-ID"])
    store = FakeWeChatCloudMediaStore(settings, "openid-parent-a")
    app.state.settings = settings
    app.state.media_store = store
    app.state.worker.media_store = store
    h = _cloud_headers()
    path = f"/api/v1/children/{cid}/mistake-inputs"
    draft = client.post(
        path,
        headers=command(h, "picture-0001"),
        json={
            "subject_id": sid,
            "occurred_at": "2026-01-02T09:00:00+08:00",
            "expected_media_count": 1,
        },
    )
    assert draft.status_code == 201, draft.text
    ident = draft.json()["id"]
    link = f"/api/v1/mistake-inputs/{ident}"
    ticket = client.post(
        "/api/v1/media/upload-tickets",
        headers=command(h, "ticket-mistake-01"),
        json={
            "submission_id": ident,
            "content_type": "image/png",
            "byte_size": len(store.client.content),
        },
    )
    assert ticket.status_code == 201, ticket.text
    store.expected_path = ticket.json()["cloud_path"]
    for _ in range(2):
        claim = client.post(
            "/api/v1/media/claims",
            headers=h,
            json={
                "ticket_id": ticket.json()["ticket_id"],
                "file_id": "cloud://prod-test/" + store.expected_path,
            },
        )
        assert claim.status_code == 200, claim.text
    assert len(client.get(link, headers=h).json()["media_ids"]) == 1
    assert client.post(f"/api/v1/submissions/{ident}/finalize", headers=h).status_code == 404
    result = run_sheet(app, client, h, link, sheet({}))
    assert result["phase"] == "saved", result
    qpath = "/api/v1/mistakes/" + result["saved_ids"][0]
    q = client.get(qpath, headers=h)
    assert "cloud://" not in q.text
    src = q.json()["sources"][0]["id"]
    store.preview_url = lambda ref: "https://example.invalid/synthetic"
    preview = f"/api/v1/mistake-sources/{src}/preview?child_id={cid}"
    r = client.get(preview, headers=h)
    assert r.json()["expires_in"] == 60 and r.headers["cache-control"] == "no-store"
    assert client.delete(qpath + "?confirmed=true", headers=h).status_code == 204
    assert client.get(preview, headers=h).status_code == 404
    app.state.worker._cleanup_expired_media()
    assert store.client.deleted_keys == [store.expected_path]
