"""Run catalog conformance on the same disposable MySQL 5.7 fixture as production migrations."""

import os

import pytest

from tests.integration import test_supersession_mysql as mysql
from tests.integration.test_catalog_refresh import (
    test_refresh_keeps_feedback_with_source_and_reverses as refresh_case,
)
from tests.integration.test_catalog_refresh import (
    test_refresh_rejects_changed_feedback_before_writing as drift_case,
)
from tests.integration.test_catalog_refresh import (
    test_refresh_uses_only_confirmed_image_and_waits_for_active_worksheet as image_case,
)

app = mysql.app
client = mysql.client
family_headers = mysql.family_headers

pytestmark = pytest.mark.skipif(
    not os.getenv("PUSH_KIDS_TEST_MYSQL_URL"), reason="isolated MySQL5.7 not configured"
)


@pytest.mark.parametrize("case", [refresh_case, drift_case, image_case])
def test_catalog_refresh_on_mysql(case, app, family_headers, child):
    case(app, family_headers, child)
