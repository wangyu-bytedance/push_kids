"""Two repeatable-read confirmation transactions must share one mathematical identity."""

import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from push_kids.knowledge.normalization import normalize_knowledge_name
from push_kids.learning.schemas import ConfirmSubmission
from push_kids.learning.service import LearningService
from push_kids.persistence.models import KnowledgeItem, KnowledgeOccurrence, ReviewItem
from sqlalchemy import func, select

from tests.integration import test_supersession_mysql as mysql
from tests.integration.test_math_decomposition_identity import confirm_math
from tests.integration.test_review_materials import _submission

app = mysql.app
client = mysql.client
family_headers = mysql.family_headers


@pytest.mark.skipif(not os.getenv("PUSH_KIDS_TEST_MYSQL_URL"), reason="isolated MySQL 5.7 required")
@pytest.mark.parametrize(
    "title",
    [
        "6和7的分解",
        "六、七的数的分与合",
        "数的分与合：7的分解与组成",
        "7的分解与组成：数的分与合",
        "数的分与合:7的分解与组成",
        "7的分解与组成:数的分与合",
        "数的分与合：７的分解与组成",
    ],
)
def test_mysql_reuses_parallel_legacy_titles(client, app, child, family_headers, title):
    _, first = confirm_math(client, family_headers, child, ["6的分解"])
    assert first.status_code == 200, first.text
    with app.state.database.session_factory.begin() as db:
        row = db.get(KnowledgeItem, first.json()["knowledge_item_ids"][0])
        row.name = title
        row.normalized_name = normalize_knowledge_name(title)
    _, later = confirm_math(client, family_headers, child, ["8的分解"])
    assert later.status_code == 200, later.text
    assert first.json()["review_item_ids"] == later.json()["review_item_ids"]


@pytest.mark.skipif(not os.getenv("PUSH_KIDS_TEST_MYSQL_URL"), reason="isolated MySQL 5.7 required")
def test_overlapping_confirmations_from_old_snapshots_create_one_math_review(
    client, app, child, family_headers
):
    family = family_headers["X-Family-ID"]
    titles = ("6以内的分解", "7以内的分解")
    submissions = [_submission(client, family_headers, child, title) for title in titles]
    both_read = Barrier(2, timeout=10)
    topics = select(KnowledgeItem).where(
        KnowledgeItem.family_id == family, KnowledgeItem.child_id == child["id"]
    )

    def confirm(source):
        sid, title = source
        command = ConfirmSubmission.model_validate(
            {
                "manual_entry": True,
                "proposal": {
                    "summary": title,
                    "subject_name": "数学",
                    "knowledge_points": [{"name": title, "category": "数的分与合"}],
                },
            }
        )
        with app.state.database.session_factory() as db:
            assert db.scalar(topics) is None
            both_read.wait()
            return LearningService.confirm(db, family, sid, command)

    with ThreadPoolExecutor(max_workers=2) as pool:
        six, seven = pool.map(confirm, zip(submissions, titles, strict=True))
    assert len(six.knowledge_item_ids) == len(six.review_item_ids) == 1
    assert six.knowledge_item_ids == seven.knowledge_item_ids
    assert six.review_item_ids == seven.review_item_ids
    with app.state.database.session_factory() as db:
        assert db.scalars(topics).one().name == "数的分与合"
        assert (
            db.scalar(select(func.count(ReviewItem.id)).where(ReviewItem.family_id == family)) == 1
        )
        assert (
            db.scalar(
                select(func.count(KnowledgeOccurrence.id)).where(
                    KnowledgeOccurrence.knowledge_item_id == six.knowledge_item_ids[0],
                    KnowledgeOccurrence.family_id == family,
                )
            )
            == 2
        )
