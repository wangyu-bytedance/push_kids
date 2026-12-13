---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: draft
owner: EDU-06
---

# EDU-06 同题教材冲突与日期边界联验

- Evidence ID: EVD-20261212-EDU-06-INTEGRATION-03
- spec_revision: [EDU-06-SPEC-02](../../../active/EDU-06-TEXTBOOK-PROGRESS-BACKFILL.md)，06-TP-01..06、03-TP-02。沿用已批准合同 02 + 03 和 [上一轮实现记录](EVD-06-IMPLEMENTATION-02.md)的验收范围。没有修改公共 DTO、表结构、路由或测试门槛。
- subject_revision: HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b` 加[本域快照](implementation-03.sha256) `c640b434f8cc089b1c85c420531fe941e22ceea87a661c52b19a92eaf0615f94`，[联测依赖快照](dependencies-03.sha256) `0d4de39ca1cd6a4621a896e5e355ae2751d6dd8ebf8ef96e01f10d8cea7892cd`。所有 §9 新增文件均未跟踪，主会话独占 Git index。前一清单固定当时版本，04 后续并行变更及本轮增量以这两份新清单核对。
- result: passed，仅限合成联验。2026-12-12 北京时间 23:07–23:09，Python 3.12.11，隔离内存和 tmp_path SQLite。无私有资料、外呼或付费。gpt-6.3-astra / high，速度未显式设置，用量未知，收益 NOT_MEASURED。

## 首次失败和修正

以下 T 指 `uv run --no-sync pytest -q -p no:cacheprovider --tb=short tests/integration/test_textbook_backfill.py`。早期服务 / 领域版本见 [02 清单](implementation-02.sha256)。

1. [03 R1-01](../REVIEW-EDU-03-IMPLEMENTATION-R1.md)。T -k explicit_conflict，exit 1，2 failed、28 deselected。测试 SHA-256 `135874a23712b2119174cb5f879ab68c222789ba11e1951a6319a3d4460302b1`，03 解析器文件 `114afa1fab772bb81c16ae630ecf22fb2fd2f51c81ff8d0b294139c3c15b0827`。03 已将同题「人教版数学五年级下册」与冻结一年级全一册的冲突输出为 scope_conflict。06 原先丢失原因，返回 ambiguous 且 complete 为真。现在无其他有效目标时保留冲突、complete 为假、无进度建议，发布前拒绝。题目是否选中标注来源两种情况都验证了 03 不调用目录、无覆盖资格、06 不查询覆盖、无目录/进度/候选/选择/学习/复习写入。合法的同批其他目标仍能独立形成进度。
2. [00 I02](../REVIEW-EDU-00-IMPLEMENTATION-R1.md)。T -k router_dual，exit 1，1 failed、29 deselected。测试 `cffb930c94248dedc931643dde85636ab187e066540251c6e97ba1b1ad21007d`，公共时间校验文件 `e0035f49546e1af2af0287eda59f4edba8fc3c3c4ac0ccb53f0397e6c182c4de`。年份 0001 的 +08:00 转换溢出，实测 HTTP 500。06 在生成 UTC 命令摘要前捕获转换失败并拒绝，不写学习。年份 0001 的正偏移和 9999 的负偏移均验证 HTTP 422 invalid_input。普通 +08:00 跨日期转换到前一日 UTC 成功。
3. T -k 'explicit_conflict or router_dual'，exit 0，3 passed。首次联跑 37 passed、57 deselected，运行期间 00 补公共校验、04 新增测试，因此重新固定依赖并执行下列命令。最终 00 公共校验文件 SHA-256 以 51fa588f 开头，03 解析器以 d7c5f3f0 开头。06 未编辑上述依赖。

## 最终命令与结果

```bash
uv run --no-sync pytest -q -p no:cacheprovider --tb=short tests/integration/test_textbook_backfill.py tests/integration/test_education_confirmation.py tests/contract/test_education_curriculum_resolution.py -k 'backfill or same_question_book_conflict'
uv run --no-sync ruff check apps/api/src/push_kids/curriculum_progress/{models,domain,service,router}.py tests/integration/test_textbook_backfill.py
uv run --no-sync ruff format --check apps/api/src/push_kids/curriculum_progress/{models,domain,service,router}.py tests/integration/test_textbook_backfill.py
uv run --no-sync mypy --follow-imports=silent apps/api/src/push_kids/curriculum_progress/{models,domain,service,router}.py
uv run --no-sync python tools/check_architecture.py
shasum -a 256 -c specs/evidence/education-20261212/EDU-06/implementation-03.sha256
shasum -a 256 -c specs/evidence/education-20261212/EDU-06/dependencies-03.sha256
```

各命令 exit 0。pytest 37 passed、58 deselected、1 个 Starlette TestClient 弃用警告，6.74s。含 06 全部 30 项、04 补录 2 项、03 章节冲突 5 项。跨学年同目录两进度、旧操作重放、锁中变更、证明篡改、完整差集、124−1 与 100+23、真实写入中断重试、双家长并发、既有复习不变均随本次重跑。Ruff 检查与 5 文件格式通过，mypy 限 4 个生产文件，架构 5 policies、293 modules、runtime/lazy DAG。哈希复核 6/6 与 16/16。

## 交接与门禁

[上一轮](EVD-06-IMPLEMENTATION-02.md)的接线、公共文档合并清单及未验项继续有效。对照 FEAT-001/014、行为目录、架构、UI-001 和发布说明，本轮仅落实已有拒绝语义，没有改变当前开放功能或发布事实。06 更新自身 Spec 与证据，公共事实合并和能力开关归 10 / 主会话。真实目录、覆盖写入方全链及已写补偿未开放。06-TP-07、独立金标和真实评测、MySQL 规模与并发、完整宿主、原生、云交付及独立 R3 实现复核仍 NOT_RUN。本结果不关闭 00/03 finding。Spec 留 active / APPROVED，未提交、部署或发布。
