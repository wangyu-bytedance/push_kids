"""Database UTC clock for worksheet lease and same-day boundaries."""

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session


def database_now(db: Session) -> datetime:
    clock = (
        func.utc_timestamp() if db.get_bind().dialect.name == "mysql" else func.current_timestamp()
    )
    value = db.scalar(select(clock))
    assert isinstance(value, datetime)
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
