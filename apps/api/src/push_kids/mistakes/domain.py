"""Content similarity is a review hint, never proof of an occurrence."""

import hashlib
import json
import re
import unicodedata
from datetime import datetime

from push_kids.platform.time import local_date


def decisions_allowed(phase: str, failed: bool) -> bool:
    # Worker failure is terminal on the submission. The input still records
    # processing so a retry can resume the same receipt.
    return phase in {"partial", "needs_material", "saved"} or (phase == "processing" and failed)


def canonical(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value: object) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def stem_key(question: str) -> str:
    return digest(re.sub(r"\s+", "", unicodedata.normalize("NFKC", question)).casefold())


def material_key(subject: str, when: datetime, content: object, nonce: str | None) -> str:
    return digest(["mistake", subject, local_date(when).isoformat(), content, nonce])
