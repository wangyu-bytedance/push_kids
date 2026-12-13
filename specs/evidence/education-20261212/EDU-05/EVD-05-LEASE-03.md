# EDU-05 租约夹具回归 03

2026-12-12，基线 `25412ff2605562e52ea65b0aff6e299669c12f8b`，EDU-05-SPEC-02 TP-04..06。仅调整合成测试租约，不改变业务和验收条件。

- EDU-10 反馈标准迁移 MySQL 5.7.44 下，旧版 located 在 test_education_mistakes.py 第 529 行 reserve_shard 进入 access._lease 第 209 行报 StaleRevision，同链 SQLite 通过。旧测试原件保存在 `test_education_mistakes-02.py.txt`，与 REVIEW-02 中测试哈希 3b24d886 一致。
- 原始领取、重试领取均在提交后执行 `db.refresh(job, attribute_names=["lease_until"])`，再从库中读取租约，匹配 worker 的 DATETIME 秒精度。没有改动严格相等、过期判断或授权。差异由旧原件与当前测试逐行对照。
- `uv run --frozen pytest tests/integration/test_education_mistakes.py -q --tb=short` 退出 0，28 passed，1 条 Starlette 测试客户端弃用提示。此前 82 项属 02 版本。
- `uv run --frozen ruff check tests/integration/test_education_mistakes.py && uv run --frozen ruff format --check tests/integration/test_education_mistakes.py` 退出 0。
- EDU-10 在收到新哈希 6a9557d8 后反馈标准迁移 MySQL 5.7.44 与 SQLite 两链 HTTP 4 passed，覆盖回看、标记、撤回、重放和零复习写入。双库命令与原始证据归 EDU-10，此处未自行跑 MySQL。
- 本次不改变 Feature、BHV、架构、UI、发布事实和 Spec，保留原批准与旧证据。EDU-05-SPEC-02 仍 APPROVED，留 active。R1 已反馈逐题范围和共享证据缺陷，另版处理。全库、真实模型、66 图、真机及云交付未执行，独立复评归主会话。
