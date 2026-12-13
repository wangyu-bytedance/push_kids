"""Versioned selection HMAC adapter. The progress service owns consumption and scope."""

import base64
import hmac
import json
import re
from datetime import UTC, datetime, timedelta
from typing import TypedDict, Unpack

from push_kids.platform.config import Settings


class SelectionFields(TypedDict):
    key_version: str
    selection_id: str
    family_id: str
    child_id: str
    actor_id: str
    progress_revision: int
    coverage_revision: int
    selection_revision: int
    range_digest: str
    expires_at: datetime
    now: datetime


class SelectionSigner:
    """Only reconstruct the exact still-valid selection using its recorded key version."""

    def __init__(self, settings: Settings):
        secret = settings.education_selection_keys
        bundle = json.loads(secret.get_secret_value()) if secret else {}
        self._keys = {k: bytes.fromhex(v) for k, v in bundle.get("keys", {}).items()}
        self._version = bundle.get("active")

    @property
    def active_version(self) -> str:
        if not self._version:
            raise RuntimeError("selection signing unavailable")
        return self._version

    def sign(self, **fields: Unpack[SelectionFields]) -> str:
        key = self._keys.get(fields["key_version"])
        if not key:
            raise RuntimeError("selection signing unavailable")
        now = fields["now"]
        expires = fields["expires_at"]
        if (
            now.utcoffset() is None
            or expires.utcoffset() is None
            or expires.microsecond
            or not now < expires <= now + timedelta(minutes=15)
            or not re.fullmatch(r"[a-f0-9]{64}", fields["range_digest"])
        ):
            raise ValueError("invalid selection binding")
        binding = [
            "edu-selection-2",
            fields["selection_id"],
            [fields["family_id"], fields["child_id"]],
            fields["actor_id"],
            fields["progress_revision"],
            fields["coverage_revision"],
            fields["selection_revision"],
            fields["range_digest"],
            expires.astimezone(UTC).isoformat().replace("+00:00", "Z"),
        ]
        payload = json.dumps(binding, ensure_ascii=False, separators=(",", ":")).encode()
        return base64.urlsafe_b64encode(hmac.digest(key, payload, "sha256")).decode().rstrip("=")

    def verify(self, token: str, **fields: Unpack[SelectionFields]) -> bool:
        if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
            return False
        try:
            return hmac.compare_digest(self.sign(**fields), token)
        except ValueError:
            return False
