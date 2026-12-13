# 协调会话的 SQLite 定向复验

2026-12-13，基线 25412ff2605562e52ea65b0aff6e299669c12f8b 加并行工作树。[运行日志](PRIMARY-SQLITE-01.log)记录 20 passed、87 deselected，退出 0。一个 Starlette TestClient 弃用警告。使用测试供应商和本地隔离库，未启动 MySQL、真实后台任务或外部服务。

覆盖匿名评测七个检查、查看者降权后的聚合与草稿、家长确认后重开、取消未完成确认、预算不足与超时不得自动确认、清单漏尾及显式无目标、批次读取与并发确认或取消。未包含独立正文分片、归档正文改写、错题判定、真实计费、原生和云交付。已通过的查看者场景不能覆盖[直接读取已知 ID 的缺口](EDU-02/EVD-02-CONTENT-READ-09.md)。

~~~sh
env -u PUSH_KIDS_TEST_MYSQL_URL PYTHONDONTWRITEBYTECODE=1 PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false PYTHONPATH=.:apps/api/src .venv/bin/python -B -m pytest -p no:cacheprovider tests/integration/test_education_confirmation.py tests/integration/test_education_end_to_end.py -k '(test_evaluation_ or viewer_cannot_reopen or learning_http_parent_commit or cannot_leave_unreachable or partial_analysis_is_never or target_plan or read_batch_cannot_mix) and not mysql57' -q --tb=short
~~~

运行前后以下命令产生的清单经 cmp 完全相同。[306 项输入](PRIMARY-SQLITE-01.sha256) SHA-256 为 4142db82d9c428095ad3114860be0572d3b81cf2378f6c3040aad852a39ffd64。覆盖应用 Python 源码、评测器和列出的测试与夹具，不含工具环境或整仓。此后并行修改需另测。

~~~sh
{ find apps/api/src/push_kids -type f -name '*.py'; printf '%s\n' tools/evaluate_education.py tests/conftest.py tests/integration/test_education_{confirmation,end_to_end,mistakes,textbook_resolution}.py tests/contract/test_education_curriculum_resolution.py; } | LC_ALL=C sort | xargs shasum -a 256
~~~
