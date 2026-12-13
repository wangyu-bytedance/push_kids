---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: draft
owner: EDU-06
---

# EDU-06 原有整档案与整户清理兼容

- Evidence ID: EVD-20261212-EDU-06-PURGE-04
- spec_revision: [EDU-06-SPEC-02](../../../active/EDU-06-TEXTBOOK-PROGRESS-BACKFILL.md) §9、10-TP-03、EDU-CONTRACTS-02 §9.3 与[原清理分工](../../../education/EDU-SESSION-EXECUTION-20261212.md)。04 是本地证据序号。
- subject_revision: HEAD 25412ff2605562e52ea65b0aff6e299669c12f8b，[本域实现与活动 Spec](implementation-04.sha256) `0e888af5ea711a6f06b4b0b138eb62d47fe9d65a0b90d375f9a5ac105fdcfc8f`，[依赖抽样](dependencies-04.sha256) `61557bda8ea5d45e82f59bb8b2e16d558e29120eed12f2a408df69acce20fba4`。测试运行时活动 Spec 为 be42d2f2，复测后只补 FEAT-006 文件引用。五个源码/测试文件不变。[前一轮](EVD-06-INTEGRATION-03.md)之后变更的三个原件以原 SHA-256 置于 reviewed-local-03/，其他文件不变。历史快照不覆盖当前结果。
- result: passed，限 06 本地事务参与和下列回归。北京时间 2026-12-12 23:10–23:12，Python 3.12.11，SQLite 专用合成资料。无真实删除、外部 I/O 或发布。gpt-6.3-astra / high，速度未指定，未派子代理，收益 NOT_MEASURED。

## Baseline 与验证

```bash
uv run --no-sync pytest -q -p no:cacheprovider --tb=short tests/integration/test_textbook_backfill.py -k foreign_keys_protect
uv run --no-sync pytest -q -p no:cacheprovider --tb=short tests/integration/test_textbook_backfill.py -k 'foreign_keys_protect or frozen_scope_rollback'
uv run --no-sync pytest -q -p no:cacheprovider --tb=short tests/integration/test_textbook_backfill.py
uv run --no-sync ruff check apps/api/src/push_kids/curriculum_progress/{models,domain,service,router}.py tests/integration/test_textbook_backfill.py
uv run --no-sync ruff format --check apps/api/src/push_kids/curriculum_progress/{models,domain,service,router}.py tests/integration/test_textbook_backfill.py
uv run --no-sync mypy --follow-imports=silent apps/api/src/push_kids/curriculum_progress/{models,domain,service,router}.py
uv run --no-sync python tools/check_architecture.py
shasum -a 256 -c specs/evidence/education-20261212/EDU-06/implementation-04.sha256
shasum -a 256 -c specs/evidence/education-20261212/EDU-06/dependencies-04.sha256
```

- 本次在原删除事务增加依赖表清理，先确认既有约束。service.py 322af168，测试 SHA-256 `9fd90ddb73f512dd2e94bc0a6b47575977e41bf8e681cdf2ac58ce62ef84ddb1`。SQLite 有教材进度时直接删合成科目触发预期外键保护，回滚。首条命令 exit 0，1 passed、30 deselected。未把缺少新函数或预期的 FK 拒绝记成行为 Red。
- 新端口定向 3 passed、30 deselected。06 文件重跑 33 passed、1 个 TestClient 弃用警告，5.50s。Ruff 检查与 5 文件格式、mypy 4 文件、架构 5 policies / 297 modules / runtime/lazy DAG 通过。清单实核 6/6、18/18。各项 exit 0。
- 两家庭三个孩子均有目录、条目、进度、候选、选择及选择项。未冻结、错家庭、大小写错配及空范围均拒绝。旧 schema 标记关闭时观察 SQL 为零。已冻结目标按 selection_items → selections → candidates → progress → entries → directories 删除。逐表比对剩余 family_id、child_id、id 集合。外层 rollback 恢复六表，重试两次状态一致。孩子主行保留给原流程处理。

## 交接与未验

10 的原 worker 先校验 DeletionRequest、权限、锁与冻结范围，完成 04、05 的前置清理，再调用 curriculum_progress.service.purge_education(db, family_id, child_id)。None 仅整户。06 再核冻结与范围，不提交、不改其他域数据，无新入口。已读 10 的调用位置，完整 worker、作业取消和 MySQL 5.7 由 10 集成验证，本会话 NOT_RUN。

对照 [FEAT-006](../../../../docs/domain/features/FEAT-006-data-cleanup-and-family-reset.md) 原删除、归档与限定学习清理的不同边界，此处只承接原整档案/整户受控流程。其余 Feature、行为、架构、UI 与发布核对沿用[本轮记录](EVD-06-IMPLEMENTATION-02.md)。未发现与当前开放行为冲突。协调方需在 FEAT-006 和架构正文补充仅本地的六表顺序及同事务责任。已写补偿和真实目录仍关闭，先前 NOT_RUN 继续有效。未独立 Review，未交付，Spec 保留 APPROVED / active。
