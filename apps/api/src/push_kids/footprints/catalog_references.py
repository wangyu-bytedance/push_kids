"""Read-only global storage-reference guard for approved catalog maintenance."""

from sqlalchemy import ColumnElement, or_, select
from sqlalchemy.orm import Session

from push_kids.footprints.models import FootprintPhoto


def has_catalog_storage_reference(db: Session, paths: list[str], refs: list[str]) -> bool:
    """Never expose album data; reject any protected reference, including uploads.

    This maintenance-only global query intentionally crosses family boundaries
    to protect every album. Inputs have a 5,000-path cap and queries return at
    most one row, in batches of 50 paths.
    """
    if len(paths) > 5000 or len(refs) > 10000:
        raise ValueError("catalog_media_reference_limit")
    columns = (
        FootprintPhoto.upload_path,
        FootprintPhoto.original_ref,
        FootprintPhoto.display_ref,
        FootprintPhoto.thumbnail_ref,
    )
    for offset in range(0, len(paths), 50):
        batch = paths[offset : offset + 50]
        matches: list[ColumnElement[bool]] = [column.in_(batch) for column in columns]
        matches.extend(
            column.endswith("/" + path, autoescape=True) for column in columns for path in batch
        )
        if db.scalar(select(FootprintPhoto.id).where(or_(*matches)).limit(1)):
            return True
    return False
