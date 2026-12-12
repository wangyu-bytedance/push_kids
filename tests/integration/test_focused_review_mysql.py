"""Observed-scope reads on an explicitly configured disposable MySQL 5.7 database."""

import os

import pytest

from tests.integration.test_focused_review import (
    test_fifty_thousand_points_use_bounded_prefix_reads_and_tenant_indexes as scale_case,
)
from tests.integration.test_focused_review import (
    test_observed_point_pages_are_bounded_with_version_guard as pagination_case,
)
from tests.integration.test_focused_review import (
    test_observed_points_are_read_only_and_parent_scope_is_enforced as read_only_case,
)
from tests.integration.test_focused_review import (
    test_real_dashboard_cards_share_observed_scope_without_preparing_questions as dashboard_case,
)
from tests.integration.test_supersession_mysql import app as mysql_app

pytestmark = pytest.mark.skipif(
    not os.getenv("PUSH_KIDS_TEST_MYSQL_URL"), reason="isolated MySQL5.7 not configured"
)


@pytest.fixture
def app(tmp_path, monkeypatch):
    yield from mysql_app.__wrapped__(tmp_path, monkeypatch)


def test_mysql_observed_points_are_read_only(app, client, child, family_headers):
    read_only_case(app, client, child, family_headers)


def test_mysql_observed_pagination_and_revision_guard(app, client, child, family_headers):
    pagination_case(app, client, child, family_headers)


def test_mysql_real_dashboard_preview(app, client, child, family_headers):
    dashboard_case(app, client, child, family_headers)


def test_mysql_fifty_thousand_observed_points_and_explain(app, client, child):
    scale_case(app, client, child)
