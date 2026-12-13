# EDU-10 启动、历史迁移及旧功能回归

2026-12-13，主会话在 25412ff2605562e52ea65b0aff6e299669c12f8b 加 [07 清单](EDU-10/REVIEW-07.sha256) e2511e3c 和 [07d 依赖](EDU-10/PRE-R3-07d.sha256) ba3ecd36 上串行运行。两次开始和结束分别核对 121/121 和 74/74。评审后仅对清单内的 EDU-10 Spec 和问题索引更新结论，[原件复验清单](EDU-10/reviewed-07/replay.sha256) 6353610d 使用相同顺序和摘要。

~~~sh
env -u PUSH_KIDS_TEST_MYSQL_URL -u PUSH_KIDS_RUN_WORKER PYTHONDONTWRITEBYTECODE=1 PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false PYTHONPATH=.:apps/api/src .venv/bin/python -B -m pytest -q -p no:cacheprovider --tb=short -rs tests/contract/test_worker_readiness.py tests/integration/test_{data_deletion,weekday_time_slots_migration,canonical_knowledge_migration,mistake_notebook,education_end_to_end,education_migration,education_operations}.py
~~~

退出 0，101 passed、23 skipped、97 warnings，94.72 秒。23 项均为 MySQL 环境或专属方言，本轮未连接 MySQL。上述命令保留测试自己的后台任务设置。输出摘要 898be16cbe8bd7f52c49b3bb863946784a2b626ed545172bf52b54ffd3ee13c5。

首轮错误地将上述命令的 `-u PUSH_KIDS_RUN_WORKER` 替换为显式环境值 `PUSH_KIDS_RUN_WORKER=false`，退出 1，99 passed、2 failed、23 skipped、97 warnings，89.81 秒，输出摘要 7040573311ef4a76ba4600dadde641e478004e6b8d79d18ebeafe0eb313ff5b1。仅 test_cloud_review_step_yields_to_analysis 的两个参数超时。它用临时文件 SQLite 和替身模拟后台调度，必须实际启动该替身。去掉全局覆盖后原集合通过，未修改代码、断言或用例选择。

[07c 的三项历史失败](EDU-10/EVD-10-BACKEND-R2-07.md)均在本轮覆盖。带旧版本戳的库先拒绝启动，再按显式迁移路径核验。未带版本戳的本地库单独验证自动升级。另有[独立后端复评](REVIEW-EDU-10-BACKEND-R3.md)。本组不覆盖[归档草稿改正文和判错参考依据](PRIMARY-SQLITE-02.md)，不累加各轮通过数，未运行原生、生产维护或发布。
