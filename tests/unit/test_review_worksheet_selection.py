from push_kids.planning.worksheet_projection import WorksheetPlanItem
from push_kids.review_worksheets.service import first_six_across_subjects


def test_first_six_cover_subjects_then_keep_original_order():
    subjects = ["数学", "数学", "语文", "英语", "语文", "数学", "英语", "科学"]
    rows = [
        WorksheetPlanItem(
            id=str(index),
            subject_id=name,
            subject_name=name,
            knowledge_name=f"知识{index}",
            review_method="口述",
            state="pending",
            ordinal=index,
        )
        for index, name in enumerate(subjects)
    ]
    rows[4] = WorksheetPlanItem(
        id="4",
        subject_id="语文",
        subject_name="语文",
        knowledge_name="已完成",
        review_method="口述",
        state="complete",
        ordinal=4,
    )
    assert [item.id for item in first_six_across_subjects(rows)] == ["0", "2", "3", "7", "1", "5"]
