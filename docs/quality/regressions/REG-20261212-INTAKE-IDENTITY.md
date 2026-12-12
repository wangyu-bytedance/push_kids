---
id: REG-20261212-INTAKE-IDENTITY
type: regression
created: "2026-12-12"
updated: "2026-12-12"
status: active
kind: behavior
owner: FEAT-001
issue: docs/quality/issues/ISS-20261212-INTAKE-IDENTITY.md
bad_revision: specs/evidence/design-intake-20261212/implementation-02.json
fixed_revision: specs/evidence/design-intake-20261212/implementation-05.json
test_path: tests/integration/test_intake_guards.py
command: "uv run pytest -q tests/integration/test_intake_guards.py tests/integration/test_canonical_knowledge_intake.py tests/integration/test_knowledge_catalog.py tests/integration/test_canonical_knowledge_migration.py tests/unit/test_knowledge_identity.py"
red_evidence: specs/evidence/design-intake-20261212/REVIEW-01.md
green_evidence: specs/evidence/EVD-20261212-INTAKE-01.md
reviewer_fixture: "N/A: behavior only"
reviewer_evidence: "N/A: behavior only"
quarantine_reason: N/A
quarantine_until: N/A
retirement_reason: N/A
---

# 跨端身份、单字证据及分段保存回放

使用内存或临时 SQLite，运行页头命令。通过授权的隔离测试环境变量启用 MySQL 5.7 时，另跑 `tests/integration/test_canonical_knowledge_mysql.py`、`test_automatic_intake_mysql.py` 和 `test_focused_review_mysql.py`。迁移测试从临时旧库开始，不逆迁移后续功能的数据库。

- R124-01 用新版与旧版分别保存 apple，检查原知识 ID、复习 ID 唯一且无自动反馈，未登记对象不落库。
- R124-02 两义 bank 分开保存，第三次只有名称时待核。选择河岸只复用对应 ID。旧库保留所有历史列、引用、原触发器和检索计划。
- R124-03 “清和晴认读，和书写”应得到两个认读、一个书写。显式“清、和、晴认读”三个字都要保留。动作之间、标签之前、含歧义的叙述和无对象描述均需反例。用 320 个组合及报表验证动作扩充不增加知识数。
- R124-04 在 22 个字先保存 20 个后，用旧接口提交并重放。完整结果始终两条学习记录、22 个知识和 22 个进度，取消或失败不能改变已有收据。11 种实际 INSERT 后故障分别验证整段回滚与重试。

[问题处置](../issues/ISS-20261212-INTAKE-IDENTITY.md)与[运行记录](../../../specs/evidence/EVD-20261212-INTAKE-01.md)保留各轮结果。快照是路径和哈希清单，不能单独当成可执行的历史版本。
