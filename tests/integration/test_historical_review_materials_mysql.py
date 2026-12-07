"""Run the historical recovery scenarios against isolated Alembic MySQL."""

import os

import pytest

from tests.integration import test_supersession_mysql as mysql
from tests.integration.test_historical_review_materials import (
    test_apply_and_rollback_keep_oldest_progress_plan_and_source as merge_case,
)
from tests.integration.test_historical_review_materials import (
    test_archived_stale_and_failed_batches_leave_no_partial_changes as batch_case,
)
from tests.integration.test_historical_review_materials import (
    test_exact_point_evidence_is_reviewable_without_using_a_shared_summary as evidence_case,
)
from tests.integration.test_historical_review_materials import (
    test_family_deletion_freezes_scan_apply_and_recovery as freeze_case,
)
from tests.integration.test_historical_review_materials import (
    test_record_paging_and_ambiguous_scope_remain_reviewable as pending_case,
)
from tests.integration.test_historical_review_materials import (
    test_rollback_restores_existing_parent_created_overbudget_plan as budget_case,
)
from tests.integration.test_historical_review_materials import (
    test_scan_is_bounded_and_reads_archived_confirmed_scope as scan_case,
)

app = mysql.app
client = mysql.client
family_headers = mysql.family_headers

pytestmark = pytest.mark.skipif(
    not os.getenv("PUSH_KIDS_TEST_MYSQL_URL"), reason="isolated MySQL5.7 not configured"
)


@pytest.mark.parametrize(
    "case", [merge_case, scan_case, pending_case, evidence_case, freeze_case, budget_case]
)
def test_historical_review_batches(case, app, family_headers, child):
    case(app, family_headers, child)


def test_historical_review_batch_atomicity(app, family_headers, child, monkeypatch):
    batch_case(app, family_headers, child, monkeypatch)
