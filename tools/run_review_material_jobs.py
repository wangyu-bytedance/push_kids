"""Process a bounded batch from the review material queue and age out old picks."""

import argparse
import asyncio
from time import monotonic

from push_kids.agent_processing.review_material_worker import ReviewMaterialWorker
from push_kids.platform.config import Settings
from push_kids.platform.database import Database
from push_kids.platform.time import local_date
from push_kids.review_worksheets.bank import sweep_expired


async def run(max_steps: int, timeout_seconds: int) -> None:
    settings = Settings()
    if not settings.review_materials_enabled:
        raise SystemExit("须启用 PUSH_KIDS_REVIEW_MATERIALS_ENABLED")
    database = Database(settings)
    if settings.is_cloud:
        settings.validate_cloud_runtime()
        database.verify_cloud_schema()
    worker = ReviewMaterialWorker(database, settings)
    deadline = monotonic() + timeout_seconds
    processed = 0
    while processed < max_steps and monotonic() < deadline:
        try:
            async with asyncio.timeout(max(0, deadline - monotonic())):
                if not await worker.process_one():
                    break
        except TimeoutError:
            break
        processed += 1
    with database.session_factory() as db:
        expired = sweep_expired(db, local_date())
    print(f"review_material_steps={processed} expired_worksheet_picks={expired}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-steps", type=int, default=20, choices=range(1, 101))
    parser.add_argument("--timeout-seconds", type=int, default=120, choices=range(1, 601))
    args = parser.parse_args()
    asyncio.run(run(args.max_steps, args.timeout_seconds))


if __name__ == "__main__":
    main()
