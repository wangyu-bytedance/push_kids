# 归档草稿、降权与错题图证定向复验

2026-12-13，基线 25412ff2605562e52ea65b0aff6e299669c12f8b。[当前 306 项输入](PRIMARY-SQLITE-02.sha256)按[第一组](PRIMARY-SQLITE-01.md)的收集命令生成，运行前后逐字相同，摘要 90955bd5361a37ccb7c5f07c0e2d833551f373d8aaca6fd42702504c94bcd874。两组有共同的降权场景，不累加。

~~~sh
env -u PUSH_KIDS_TEST_MYSQL_URL PYTHONDONTWRITEBYTECODE=1 PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false PYTHONPATH=.:apps/api/src .venv/bin/python -B -m pytest -p no:cacheprovider tests/integration/test_education_confirmation.py tests/integration/test_education_mistakes.py -k 'test_locator_chain_verified_reference_requires_complete_diagram or same_physical_parent_and_cell_across_uploads or required_illustration_uses_original_prompt or explicit_separate_event_keeps_same_parent_cell or test_parent_content_overlay_survives_exclusion_and_confirm or viewer_cannot_reopen_a_parent_edit' -q --tb=short
~~~

退出 1。13 passed、2 failed、117 deselected，一个 Starlette TestClient 弃用警告。合成缺图、重复父子题、独立另记、在用档编辑和降权后聚合读取的选中场景均通过。保留两项真实失败。

1. test_parent_content_overlay_survives_exclusion_and_confirm[True] 在 save_draft → edited_member → store_content → ordered_collections.py 第 70 行抛出 NotFoundError。归档前已存在的普通草稿改正文仍被拒。不能将此路径改为允许所有归档写入。
2. test_locator_chain_verified_reference_requires_complete_diagram[False] 在 test_education_mistakes.py 第 833 行发现合法普通算式已收录，但角色只有 student_answer 和 teacher_annotation，缺少 ai_reference。不能借用家长错因或卷面参考答案。

对应[第二次集中包](REVIEW-PACKAGE-02.md)第 4 及第 1 项，未以测试代替批准。权限与正文分片仍单独核对。未运行真实模型、MySQL、原生或交付。
