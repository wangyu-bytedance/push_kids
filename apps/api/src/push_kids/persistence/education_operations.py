"""Short-transaction idempotency ledger. Each caller owns authorization and commit."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Session

from push_kids.persistence.models import Base, Child, Family, new_id
from push_kids.persistence.types import UTCDateTime
from push_kids.platform.errors import ConflictError, GoneError, NotFoundError
from push_kids.platform.time import utcnow

_COMMANDS = {
    "startLearning",
    "startMistake",
    "finalizeLearning",
    "recognizeMistakes",
    "retryPending",
    "cancelPending",
    "editQuestion",
    "editAggregate",
    "confirmLearning",
    "continueSaving",
    "decideMistake",
    "actOnAttempt",
    "decideProgress",
    "selectBackfill",
    "confirmBackfill",
    "cancelSelection",
}
_SCOPE = ("family_id", "child_id")
_OPERATION = sa.String(100).with_variant(
    mysql.VARCHAR(100, charset="ascii", collation="ascii_bin"), "mysql"
)


def _columns(name: str) -> list[Any]:
    return [
        sa.Column("id", sa.String(36), primary_key=True, default=new_id),
        sa.Column("family_id", sa.String(80), nullable=False),
        sa.Column(
            "child_id",
            sa.String(36),
            sa.ForeignKey("children.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("created_at", UTCDateTime(), nullable=False, default=utcnow),
        sa.UniqueConstraint(*_SCOPE, "id", name=f"uq_{name}_scope"),
        sa.Index(f"ix_{name}_child", "child_id"),
    ]


_operations = sa.Table(
    "edu_operations",
    Base.metadata,
    *_columns("edu_operations"),
    sa.Column("actor_id", sa.String(36), nullable=False),
    sa.Column("operation_id", _OPERATION, nullable=False),
    sa.Column("command", sa.String(48), nullable=False),
    sa.Column("resource_id", sa.String(36), nullable=False),
    sa.Column("digest", sa.CHAR(64), nullable=False),
    sa.Column("state", sa.String(16), nullable=False),
    sa.Column("revision", sa.Integer, nullable=False),
    sa.Column("next_chunk", sa.Integer, nullable=False),
    sa.Column("request_digest", sa.CHAR(64), nullable=False),
    sa.Column("response_status", sa.Integer, nullable=False),
    sa.Column("expires_at", UTCDateTime(), nullable=True),
    sa.UniqueConstraint("family_id", "operation_id", name="uq_edu_operation_key"),
    sa.Index("ix_edu_operations_actor", *_SCOPE, "actor_id", "created_at", "id"),
    sa.Index(
        "ix_edu_operations_batch_actor",
        *_SCOPE,
        "actor_id",
        "command",
        "resource_id",
        "created_at",
        "id",
    ),
)

_parts = sa.Table(
    "edu_operation_parts",
    Base.metadata,
    *_columns("edu_operation_parts"),
    sa.Column("operation_row_id", sa.String(36), nullable=False),
    sa.Column("role", sa.String(16), nullable=False),
    sa.Column("part", sa.Integer, nullable=False),
    sa.Column("fragment", sa.Text, nullable=False),
    sa.ForeignKeyConstraint(
        [*_SCOPE, "operation_row_id"],
        ["edu_operations.family_id", "edu_operations.child_id", "edu_operations.id"],
        ondelete="CASCADE",
        name="fk_edu_operation_parts_parent",
    ),
    sa.UniqueConstraint(*_SCOPE, "operation_row_id", "role", "part", name="uq_edu_operation_part"),
)


def purge_education(db: Session, family_id: str, child_id: str | None) -> None:
    """Only the existing deletion worker calls this after locking its authorized request."""
    if db.info.get("education_schema_ready") is not True:
        return
    if child_id is None:
        frozen = (
            db.scalar(
                sa.select(Family.id)
                .where(Family.id == family_id, Family.status == "deleting")
                .with_for_update()
            )
            == family_id
        )
    else:
        frozen = db.execute(
            sa.select(Child.family_id, Child.id)
            .where(Child.family_id == family_id, Child.id == child_id, Child.deleting.is_(True))
            .with_for_update()
        ).one_or_none() == (family_id, child_id)
    if not frozen or not family_id or child_id == "":
        raise ConflictError("清理范围尚未冻结")
    op = _operations.c
    query = _operations.delete().where(
        op.family_id == family_id, sa.cast(op.family_id, sa.LargeBinary) == family_id.encode()
    )
    if child_id is not None:
        query = query.where(
            op.child_id == child_id, sa.cast(op.child_id, sa.LargeBinary) == child_id.encode()
        )
    # Request/response fragments use the matching composite CASCADE.
    db.execute(query)


class _Conflict(ConflictError):
    code = "idempotency_conflict"


def _encode(value: object) -> bytes:
    return json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()


def _protected(value: Any) -> Any:
    if isinstance(value, list):
        return [_protected(item) for item in value]
    if not isinstance(value, dict):
        return value
    protected = {}
    for key, item in value.items():
        if key == "selection_token":
            protected["token_digest"] = hashlib.sha256(item.encode("ascii")).hexdigest()
        else:
            protected[key] = _protected(item)
    return protected


def _serialize(payload: dict) -> bytes:
    if len(_encode(payload)) > 65536:
        raise ValueError("education command too large")
    body = _encode(_protected(payload))
    if len(body) > 65536:
        raise ValueError("education projection too large")
    return body


def _fragments(body: bytes) -> list[str]:
    result = []
    while body:
        end = min(32768, len(body))
        while end < len(body) and body[end] & 0xC0 == 0x80:
            end -= 1
        result.append(body[:end].decode())
        body = body[end:]
    return result


@dataclass(frozen=True)
class Receipt:
    row_id: str
    family_id: str
    child_id: str
    actor_id: str
    command: str
    operation_id: str
    resource_id: str
    digest: str
    revision: int
    next_chunk: int
    state: str
    status: int
    replayed: bool
    response: dict | None = field(repr=False)
    _owner: object = field(repr=False)


def _save_parts(db: Session, receipt: Receipt, role: str, data: bytes) -> None:
    db.execute(
        _parts.insert(),
        [
            dict(
                family_id=receipt.family_id,
                child_id=receipt.child_id,
                operation_row_id=receipt.row_id,
                role=role,
                part=i,
                fragment=part,
            )
            for i, part in enumerate(_fragments(data), start=1)
        ],
    )


def _response_scope(receipt: Receipt) -> sa.ColumnElement[bool]:
    return sa.and_(
        _parts.c.family_id == receipt.family_id,
        _parts.c.child_id == receipt.child_id,
        _parts.c.operation_row_id == receipt.row_id,
        _parts.c.role == "response",
    )


@dataclass(frozen=True)
class ReceiptRoot:
    row_id: str
    operation_id: str
    resource_id: str
    revision: int
    state: str
    created_at: datetime


class Operations:
    """Bind commands at assembly. Authority, row locks and payload shape stay with callers."""

    def __init__(self, commands: Collection[str]):
        self._commands = frozenset(commands)
        if not self._commands or not self._commands <= _COMMANDS:
            raise ValueError("unregistered education operation")

    def page_roots(
        self,
        db: Session,
        *,
        family_id: str,
        child_id: str,
        actor_id: str,
        batch_id: str,
        limit: int,
        before: tuple[datetime, str] | None = None,
        row_ids: Sequence[str] | None = None,
    ) -> list[ReceiptRoot]:
        """Caller validates live access and cursor filters. Verify the actual anchor here."""
        if (
            "confirmLearning" not in self._commands
            or type(limit) is not int
            or not 1 <= limit <= 50
        ):
            raise ValueError("invalid receipt scope")
        op = _operations.c
        stmt = sa.select(
            op.id,
            op.operation_id,
            op.resource_id,
            op.revision,
            op.state,
            op.created_at,
            op.family_id,
            op.child_id,
            op.actor_id,
            op.command,
        ).where(
            op.family_id == family_id,
            op.child_id == child_id,
            op.actor_id == actor_id,
            op.command == "confirmLearning",
            op.resource_id == batch_id,
            op.revision > 1,
            sa.or_(op.expires_at.is_(None), op.expires_at > utcnow()),
        )
        if row_ids is not None:
            # Cancellation already holds the batch and its pending lines. Never scan
            # the actor's history to reconstruct those roots, or combine with a cursor.
            if (
                before is not None
                or isinstance(row_ids, (str, bytes))
                or not 1 <= len(row_ids) <= limit
                or any(
                    not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,36}", key)
                    for key in row_ids
                )
                or len(set(row_ids)) != len(row_ids)
            ):
                raise ValueError("invalid receipt selection")
            stmt = stmt.where(op.id.in_(row_ids))
        if before is not None:
            instant, row_id = before
            if instant.utcoffset() is None or not re.fullmatch(r"[A-Za-z0-9._:-]{1,36}", row_id):
                raise ValueError("invalid receipt anchor")
            anchor = db.execute(stmt.where(op.id == row_id, op.created_at == instant)).one_or_none()
            if anchor is None or (
                anchor.family_id,
                anchor.child_id,
                anchor.actor_id,
                anchor.resource_id,
                anchor.command,
                anchor.id,
                anchor.created_at,
            ) != (family_id, child_id, actor_id, batch_id, "confirmLearning", row_id, instant):
                raise ValueError("invalid receipt anchor")
            stmt = stmt.where(
                sa.or_(op.created_at < instant, sa.and_(op.created_at == instant, op.id < row_id))
            )
        roots = []
        for row in db.execute(stmt.order_by(op.created_at.desc(), op.id.desc()).limit(limit + 1)):
            if row_ids is not None and row.id not in row_ids:
                # Case-insensitive SQL matches do not authorize a different ID.
                continue
            if (row.family_id, row.child_id, row.actor_id, row.resource_id, row.command) != (
                family_id,
                child_id,
                actor_id,
                batch_id,
                "confirmLearning",
            ):
                raise NotFoundError("操作不存在")
            roots.append(
                ReceiptRoot(
                    row.id,
                    row.operation_id,
                    row.resource_id,
                    row.revision,
                    row.state,
                    row.created_at,
                )
            )
        return roots

    def _read(self, db: Session, family_id: str, operation_id: str, *, lock: bool):
        query = sa.select(_operations).where(
            _operations.c.family_id == family_id,
            _operations.c.operation_id == operation_id,
        )
        if lock:
            query = query.with_for_update()
        return db.execute(query).mappings().one_or_none()

    def _snapshot(self, db: Session, row: Mapping, *, replayed: bool) -> Receipt:
        if row["expires_at"] is not None and row["expires_at"] <= utcnow():
            raise GoneError("操作已过期")
        receipt = Receipt(
            row["id"],
            row["family_id"],
            row["child_id"],
            row["actor_id"],
            row["command"],
            row["operation_id"],
            row["resource_id"],
            row["digest"],
            row["revision"],
            row["next_chunk"],
            row["state"],
            row["response_status"],
            replayed,
            None,
            self,
        )
        if receipt.revision == 1:
            return receipt
        rows = db.execute(
            sa.select(_parts.c.part, _parts.c.fragment)
            .where(_response_scope(receipt))
            .order_by(_parts.c.part)
            .limit(4)
        ).all()
        if not 1 <= len(rows) <= 3 or any(
            part != i or len(text.encode()) > 32768 for i, (part, text) in enumerate(rows, 1)
        ):
            raise RuntimeError("invalid receipt parts")
        return replace(receipt, response=json.loads("".join(row.fragment for row in rows)))

    def request_payload(self, db: Session, receipt: Receipt) -> dict:
        """Recover only the protected request of an authorized, exact operation."""
        if receipt._owner is not self or receipt.command not in self._commands:
            raise NotFoundError("操作不存在")
        op = _operations.c
        part = _parts.c
        rows = db.execute(
            sa.select(op.request_digest, part.part, part.fragment)
            .select_from(_operations.join(_parts))
            .where(
                op.family_id == receipt.family_id,
                op.child_id == receipt.child_id,
                op.actor_id == receipt.actor_id,
                op.id == receipt.row_id,
                op.operation_id == receipt.operation_id,
                op.command == receipt.command,
                op.resource_id == receipt.resource_id,
                op.digest == receipt.digest,
                sa.or_(op.expires_at.is_(None), op.expires_at > utcnow()),
                part.role == "request",
            )
            .order_by(part.part)
            .limit(4)
        ).all()
        if not rows:
            raise NotFoundError("操作不存在")
        if len(rows) > 3 or any(
            row.part != i or len(row.fragment.encode()) > 32768
            for i, row in enumerate(rows, start=1)
        ):
            raise RuntimeError("invalid request parts")
        body = "".join(row.fragment for row in rows).encode()
        if len(body) > 65536 or hashlib.sha256(body).hexdigest() != rows[0].request_digest:
            raise RuntimeError("invalid request digest")
        data = json.loads(body)
        if not isinstance(data, dict):
            raise RuntimeError("invalid request shape")
        return data

    def selection_scope(
        self,
        db: Session,
        *,
        family_id: str,
        child_id: str,
        actor_id: str,
        resource_id: str,
        operation_row_id: str,
        selection_id: str,
    ) -> dict:
        """Return the original scope only for the caller's locked selection."""
        if "selectBackfill" not in self._commands:
            raise NotFoundError("操作不存在")
        binding = dict(
            family_id=family_id,
            child_id=child_id,
            actor_id=actor_id,
            resource_id=resource_id,
            id=operation_row_id,
            command="selectBackfill",
            state="committed",
        )
        row = db.execute(sa.select(_operations).filter_by(**binding)).mappings().one_or_none()
        if not row or any(row[k] != v for k, v in binding.items()):
            raise NotFoundError("操作不存在")
        op = self._snapshot(db, row, replayed=True)
        if not op.response or op.response.get("selection_id") != selection_id:
            raise NotFoundError("操作不存在")
        payload = self.request_payload(db, op)
        path = f"/api/v1/children/{child_id}/education/progress/{resource_id}/selections"
        digest = hashlib.sha256(_encode(["edu.2", "POST", path, actor_id, payload])).hexdigest()
        if digest != op.digest or not isinstance(payload.get("scope"), dict):
            raise RuntimeError("invalid selection binding")
        return payload["scope"]

    def lookup(
        self, db: Session, *, family_id: str, child_id: str, actor_id: str, operation_id: str
    ) -> Receipt | None:
        row = self._read(db, family_id, operation_id, lock=False)
        if (
            not row
            or row["command"] not in self._commands
            or (row["family_id"], row["child_id"], row["actor_id"], row["operation_id"])
            != (family_id, child_id, actor_id, operation_id)
        ):
            return None
        return self._snapshot(db, row, replayed=True)

    def claim(
        self,
        db: Session,
        *,
        family_id: str,
        child_id: str,
        actor_id: str,
        operation_id: str,
        command: str,
        resource_id: str,
        method: str,
        path: str,
        payload: dict,
    ) -> Receipt:
        if (
            command not in self._commands
            or not re.fullmatch(r"[A-Za-z0-9._:-]{8,100}", operation_id)
            or method not in {"POST", "PATCH", "PUT"}
            or not path.startswith("/api/v1/children/")
            or any(
                not re.fullmatch(r"[A-Za-z0-9._:-]{1,36}", v)
                for v in (actor_id, child_id, resource_id)
            )
        ):
            raise ValueError("invalid operation binding")
        body = _serialize(payload)
        digest = hashlib.sha256(_encode(["edu.2", method, path, actor_id, payload])).hexdigest()
        # The domain already holds the parent locks. Recheck exact IDs on case-insensitive DBs.
        child = db.execute(
            sa.select(Child.id, Child.family_id)
            .where(Child.id == child_id, Child.family_id == family_id)
            .with_for_update()
        ).one_or_none()
        if child is None or tuple(child) != (child_id, family_id):
            raise NotFoundError("档案不存在")
        values = dict(
            family_id=family_id,
            child_id=child_id,
            operation_id=operation_id,
            actor_id=actor_id,
            command=command,
            resource_id=resource_id,
            digest=digest,
        )
        row = self._read(db, family_id, operation_id, lock=True)
        if row:
            if any(row[key] != value for key, value in values.items()):
                raise _Conflict("操作键已用于不同请求")
            return self._snapshot(db, row, replayed=True)
        new = dict(
            **values,
            id=new_id(),
            state="processing",
            next_chunk=1,
            revision=1,
            request_digest=hashlib.sha256(body).hexdigest(),
            response_status=202,
            expires_at=None,
        )
        db.execute(_operations.insert().values(**new))
        receipt = self._snapshot(db, new, replayed=False)
        _save_parts(db, receipt, "request", body)
        return receipt

    def advance(
        self, db: Session, receipt: Receipt, *, state: str, response: dict, status: int = 200
    ) -> Receipt:
        if (
            receipt._owner is not self
            or receipt.command not in self._commands
            or receipt.state not in {"processing", "partial"}
            or state not in {"processing", "partial", "failed", "committed", "cancelled"}
            or (state == "processing" and receipt.revision != 1)
            or status not in {200, 201, 202}
        ):
            raise _Conflict("收据状态不可变更")
        body = _serialize(response)
        new = replace(
            receipt,
            state=state,
            status=status,
            response=json.loads(body),
            revision=receipt.revision + 1,
            next_chunk=receipt.next_chunk + int(state != "processing"),
        )
        op = _operations.c
        changed = db.execute(
            _operations.update()
            .where(
                op.family_id == receipt.family_id,
                op.child_id == receipt.child_id,
                op.id == receipt.row_id,
                op.actor_id == receipt.actor_id,
                op.command == receipt.command,
                op.digest == receipt.digest,
                op.revision == receipt.revision,
                op.state == receipt.state,
            )
            .values(
                revision=new.revision,
                next_chunk=new.next_chunk,
                state=state,
                response_status=status,
            )
        )
        if not isinstance(changed, sa.CursorResult) or changed.rowcount != 1:
            raise _Conflict("收据已变更")
        db.execute(_parts.delete().where(_response_scope(receipt)))
        _save_parts(db, new, "response", body)
        return new
