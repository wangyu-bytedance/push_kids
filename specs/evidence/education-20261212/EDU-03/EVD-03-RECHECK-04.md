---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: partial
owner: EDU-03
---

# R2 复评清单 04 · 目标原序和清理兼容

2026-12-12 上海时间，EVD-20261212-EDU-03-RECHECK-04。R3，独立 R1 REQUEST_CHANGES，[四项修复和已学来源](EVD-03-RECHECK-03.md)以及[分页](EVD-03-PAGING-02.md)都纳入本版，R2 等待主会话派发。未改评审报告、门槛、金标或共享文档。

## 快照和归属

- spec_revision [EDU-03-SPEC-02](../../../active/EDU-03-CURRICULUM-RESOLUTION.md)，SHA-256 `667b4b8a693ac29fbd48b740b2279d0d9a19cf983c0aca7b8fe16d9a746576a1`。依据 EDU-CONTRACTS-02/03 的 §8、§9.1、§9.3 及 [EXEC 原档案和家庭清理分工](../../../education/EDU-SESSION-EXECUTION-20261212.md#原有档案和家庭清理的兼容落点)。
- subject_revision 基线 `25412ff2605562e52ea65b0aff6e299669c12f8b` 加 [04 的六文件清单](implementation-local-04.sha256) SHA-256 `4bd2008afaf784eb74304af478f352f03f4e8b27582904f77f2adfd6b12530f5`。review-local-04.sha256 覆盖 03 归属的全部六文件、Spec、原件、历史证据及依赖清单。未跟踪包括 education_targets.py、两个新测试、Spec 与 03 证据目录。外部依赖清单独立列明 02、04 的实际文件和 SHA。
- 修改前完成[03 原清单](review-local-03.sha256) 57/57 核验。按 [01](replay-01-after-r1.sha256)、[02](reviewed-local-02/replay.sha256)、[03](reviewed-local-03/replay.sha256) 复原分别为 25/25、16/16、57/57，旧原件均不改写。相对 03b 增量为 education_targets.py +83/-11、test_education_textbook_resolution.py +112/-9 和本 Spec 的落点、进度及本 EVD。其余四个代码及测试路径不变。

## 已批增量

1. read_ordinals 用同学科、同家庭、孩子、输入和提案版核验 1..400 个目标，1 条查询按 ordinal、id 返回批次原序，不读取正文。倒序传入 400 项仍完整还原，跨片只选第 6、400 项保持这两个原序。拒绝重复、错版与跨家庭。04 的编辑、拆分和合并最终顺序仍须由 04 在调用处验证。
2. purge_education 仅由 10 在已核 DeletionRequest 的原事务内调用。0035 由 worker 的 readiness 门禁跳过，域端显式 False 时零 SQL。子档须已冻结且属于指定家庭，整户限定 child_id=None 且家庭正在删除。逐表 tenant 谓词和字节核对，先 edu_support 后 edu_targets。没有独立提交、媒体或外部 I/O，也不写其他域表。
3. 03-TP-03/05 与 10-TP-03 只运行隔离合成 SQLite。两户三名孩子，跨户、未冻结、空标识拒绝，重复清理相同范围不越界，子档保留同户其他孩子，整户保留另一户。故障注入发生于支持边删除后、目标删除前，外层回滚恢复全部行。原材料输入和来源行保持不动。10 的现有 SQLite worker 用例另验既有冻结流程。

## 命令和实际结果

```bash
uv run --frozen pytest tests/integration/test_education_textbook_resolution.py -q --tb=short -k purge
uv run --frozen pytest tests/integration/test_education_textbook_resolution.py -q --tb=short -k 'purge or member_pages'
uv run --frozen pytest tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py tests/integration/test_education_confirmation.py::test_aggregate_source_edges_and_draft_clock -q --tb=short tests/integration/test_education_confirmation.py::test_confirm_one_new_definition_links_exact_occurrence_and_receipt tests/integration/test_textbook_backfill.py::test_explicit_conflict_from_resolver_cannot_offer_backfill 'tests/integration/test_education_migration.py::test_frozen_deletion_cleans_only_owned_education_rows[sqlite]'
uv run --frozen pytest tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py tests/unit/test_textbook_chapter.py tests/unit/test_curriculum_kebiao.py tests/contract/test_mcp_client.py tests/contract/test_textbook_chapter_mcp.py tests/integration/test_textbook_chapter_worker.py tests/integration/test_textbook_definitions.py tests/integration/test_textbook_intake.py tests/integration/test_textbook_backfill.py tests/integration/test_education_confirmation.py::test_aggregate_source_edges_and_draft_clock tests/integration/test_education_confirmation.py::test_confirm_one_new_definition_links_exact_occurrence_and_receipt -q --tb=short 'tests/integration/test_education_migration.py::test_frozen_deletion_cleans_only_owned_education_rows[sqlite]'
uv run --frozen ruff check apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py && uv run --frozen ruff format --check apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py && uv run --frozen mypy apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py --follow-imports=silent && uv run --frozen python tools/check_architecture.py && git diff --check -- apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py specs/active/EDU-03-CURRICULUM-RESOLUTION.md
```

- 承接既有结构性基线。清理专项首次退出 1，2 失败，15 排除。首例仅创建 app 未启动 TestClient 生命周期，未建立 families，另有旧用例的回滚断言放到旧库守卫测试末尾。启用 client 并将断言归还后，清理两例通过，合跑原序与分页仍退出 1，1 失败、2 通过、14 排除。原序查询捕获的变量与分页 SQL 字符串同名。改为具名监听并在读完时解除。均为夹具问题，不记作功能 Red。
- [依赖 06](dependencies-r2-06.sha256) SHA-256 `a4677f55c4ded2a5b64d0c3c3abdf12bebad49303829b6b3b605193d1695d94e`。03 两份测试与 04 两份联验、06 冲突双分支和 10 SQLite worker 联跑，68 passed，4.75 s，退出 0，36/36 依赖运行前后一致。
- [依赖 07](dependencies-r2-07.sha256)复测相邻回归，306 passed，15.06 s，pytest 退出 0，01 material_analysis/service.py 并行变化导致后验 35/36，组合命令退出 1。各轮 pytest 同一条 Starlette TestClient 的 httpx 弃用提示。各轮用例有交集，不相加。
- 最后 Ruff 与格式 6 文件、mypy 4 源文件、架构 5 policies / 297 modules、git diff --check 联合退出 0。未跟踪文件另核 SHA。

- [依赖 08](dependencies-r2-08.sha256)重复相邻回归，306 passed，13.93 s。运行后 10 的 test_education_migration.py 有变化，35/36 仍一致。pytest 退出 0，SHA 后验令组合命令退出 1。稳定的联合证据仍以 06 清单下的 68 项为准。

## 待复评和交付

原 R1 四项、成员和考点分页、来源读取、原序与两表冻结清理一并交 R2。10 统一合并 FEAT-001、BHV、Architecture 及清理规则的兼容落点。无新增清理权限、触发路径、UI 或发布变更。旧 UI、MCP 和 FEAT-017 边界不变。MySQL 5.7 实库、全量规模、真实资料、付费服务及发布未执行，未清理真实数据。Spec 保持 active，未云交付。
