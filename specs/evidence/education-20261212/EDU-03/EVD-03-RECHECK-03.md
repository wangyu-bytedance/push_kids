---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: partial
owner: EDU-03
---

# EDU-03 实现 R1 修复与 R2 复评输入

2026-12-12 上海时间。EVD-20261212-EDU-03-RECHECK-03。R3 [首轮意见](../REVIEW-EDU-03-IMPLEMENTATION-R1.md) REQUEST_CHANGES，R2 未执行。本记录是实施者验证，不关闭独立评审意见。

## 版本和复原

- spec_revision 为 [EDU-03-SPEC-02](../../../active/EDU-03-CURRICULUM-RESOLUTION.md)、EDU-MP-ARCH-01、EDU-CONTRACTS-02 及 03 批准增量、EDU-CORE-TEST-01。00 冻结清单分别复核 6/6 和 7/7。教材准入、产品政策和预算不变。Spec 最新说明 SHA-256 `de011c8f202a4f4651b03f8dc84a03486602fc1c4056ff898cec4c081374234d`。
- subject_revision 为基线 `25412ff2605562e52ea65b0aff6e299669c12f8b` 加 [03b 六文件](implementation-local-03b.sha256)，清单 SHA-256 `1d4d6093ab0fc286de1d8e325efe9a82bdb08a7a7226540b667322147d49af1b`。包括未跟踪的 education_targets.py、合同和集成测试。review-local-03.sha256 含当前代码、Spec 及 03 证据。仅主会话操作 Git 和安排 R2。
- 01 首次评审版本的[复原清单](replay-01-after-r1.sha256) 25/25，02 分页版本的[复原清单](reviewed-local-02/replay.sha256) 16/16。修改前原 02 清单逐项通过，原六份代码与 Spec 均复制为原文 txt。保留旧清单原始字节。01 用 01 存档以及当时未变、此次有改动的 02 存档还原。R2 还须覆盖 [02 分页](EVD-03-PAGING-02.md)，原审查范围不含该增量。
- 相对 02 本地归属变更为 textbook_chapter.py +69/-3、textbook_definitions.py +43/-6、education_targets.py +95/-23、合同测试 +155/-1、集成测试 +208/-2、Spec +7/-6。curriculum_kebiao.py 不变。01、02、04、06 和全局注册由各自会话维护。

## 稳定意见与修复范围

| ID | 改动及定向反例 |
|---|---|
| EDU03-R1-01 / MAJOR | 03-TP-02/03。对每题经 01 核验的题干、说明、图示和允许的家长编辑检查教材明示信息，包括未被目标选中的同题说明。沿用原版别解析，核对年级、册次、起点和修订。冲突返回 scope_conflict，无出处、规范 ID 或覆盖资格。其他题继续。06 自有联验覆盖选中和未选中冲突说明两种情况。 |
| EDU03-R1-02 / MAJOR | 03-TP-03/05。查证与首次确认使用 02 的 word_target_supported。Word 的 prepare 和 confirm 均要求 04 从 01 取回的 word_sources，按 source_id 到题键与直接引文逐题重核，不依赖建议中的释义。复数、造句、无据义项、错题键、错误来源及无来源均拒绝。正例允许同家庭不同孩子复用，重复新增被拒，定义服务无学习、反馈或排期写入。 |
| EDU03-R1-03 / MAJOR | 03-TP-03/05。查证、首次定义和 04 聚合均使用 02 的 same_observed_points。按 code、support_group、名称、规则和每组来源集合核验，读取时保留登记顺序，组内来源逆序可通过。重复、缺组、换源和换规则拒绝。 |
| EDU03-R1-04 / MINOR | 03-TP-05。合法 v2 同名定义不含可无损投影为 v1 的目标和边界，旧建议返回 client_upgrade_required 且无新增建议。旧确认重查并抛既有 ClientUpgradeRequiredError，不把 v2 当作缺失。旧版未登记、真实存储故障、候选、首次建议和重放另由既有回归覆盖。 |

04 另请求已学来源的有界投影 read_occurrence_support。04 校验正式发生、学习记录、项目、事件、收据、聚合和成员，再按最多 50 个唯一支持 ID 调用。03 只读同家庭、孩子和科目下的物理边，校验摘要、题序和 ID，返回所属输入、目标、物理题行、来源 ID、顺序、考点与组。01 还原历史题键和页序。03 的查询复用分页作用域谓词，1 条 SQL，不取原文或 resolution。无新增工具、DTO、表或反向材料域依赖。

## 实际验证

本地 Python 3.12、uv --frozen、pytest、SQLite 内存和受控 HTTP。所有 pytest 各有一条 Starlette TestClient 的 httpx 弃用提示。以下各轮有包含关系，不相加。

```bash
shasum -a 256 -c specs/evidence/education-20261212/EDU-00/FROZEN-0{2,3}.sha256
uv run --frozen pytest tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py -q --tb=short -k 'same_question_book or point_order_is or unproved_word or legacy_same_name_meets'
uv run --frozen pytest tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py -q --tb=short
uv run --frozen pytest tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py tests/integration/test_education_confirmation.py::test_aggregate_source_edges_and_draft_clock -q --tb=short tests/integration/test_education_confirmation.py::test_confirm_one_new_definition_links_exact_occurrence_and_receipt
uv run --frozen pytest tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py tests/integration/test_education_confirmation.py::test_aggregate_source_edges_and_draft_clock -q --tb=short tests/integration/test_education_confirmation.py::test_confirm_one_new_definition_links_exact_occurrence_and_receipt tests/integration/test_textbook_backfill.py::test_explicit_conflict_from_resolver_cannot_offer_backfill
uv run --frozen pytest tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py tests/unit/test_textbook_chapter.py tests/unit/test_curriculum_kebiao.py tests/contract/test_mcp_client.py tests/contract/test_textbook_chapter_mcp.py tests/integration/test_textbook_chapter_worker.py tests/integration/test_textbook_definitions.py tests/integration/test_textbook_intake.py tests/integration/test_textbook_backfill.py tests/integration/test_education_confirmation.py::test_aggregate_source_edges_and_draft_clock tests/integration/test_education_confirmation.py::test_confirm_one_new_definition_links_exact_occurrence_and_receipt -q --tb=short
uv run --frozen ruff check apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py && uv run --frozen ruff format --check apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py && uv run --frozen mypy apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py --follow-imports=silent && uv run --frozen python tools/check_architecture.py && git diff --check -- apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py specs/active/EDU-03-CURRICULUM-RESOLUTION.md
```

- [Red](red-r1.sha256) 退出 1，10 failed、3 passed、40 deselected，1.23 s。5 类书目冲突、1 个逆序、3 个无据词义和 1 个旧版同名项失败。旧建议最初断言 ambiguous_identity，结合合同 §9 的无损投影与 04 反馈后收紧为明确升级，补充旧确认即使填写区别也禁止创建的断言。[首次 Green](green-r1.sha256) 退出 0，13 passed、40 deselected，1.22 s。扩充正反例后两份 03 测试 61 passed，3.63 s。
- 初次 03→06 合成探针中，冲突说明无论是否进入目标均无资格、没有章节，06 当时仍报 ambiguous。无冲突一年级全一册均保留 proposed，未确认。随后 [03 初版](implementation-local-03.sha256) 联跑退出 1，298 passed、2 failed，15.60 s。06 新增 test_explicit_conflict_from_resolver_cannot_offer_backfill 的 True/False 均在下游 scope_conflict 与 complete 断言失败，03 前置禁止资格断言已通过。[当时依赖](dependencies-r2-01.sha256)随后 material_analysis/service.py 有并行增量。
- 03b 合并已学来源查询并接 04 现有聚合、正式确认、收据和分页，63 passed，8.16 s，退出 0。[依赖 02](dependencies-r2-02.sha256)中的 06 domain.py 和 backfill 测试随后更新。06 修复后，相邻回归退出 0，300 passed，27.97 s。[依赖 03](dependencies-r2-03.sha256)后验有 5 处并行改动，组合命令因 SHA 校验退出 1，涉及 content_contracts、content_templates、material_analysis/contracts、04 确认及 06 补录测试。
- [依赖 04](dependencies-r2-04.sha256) SHA-256 `9128bcf90b42ab21e0eb8ad38d974045c2a64b216e356e607711bf351b502043`。含 03 全部定向、04 聚合与正式收据、06 两个冲突分支的 65 项复测退出 0，6.97 s，运行前后 33/33 一致。06 断言冲突时 issue=scope_conflict、complete=false、无建议章节、不创建进度、候选、选择、学习或复习。
- Ruff 和格式 6 个文件、mypy 4 个源码、架构检查 5 policies / 293 modules、git diff --check 联合退出 0。未跟踪文件另有内容 SHA 与 Ruff。探索时 grep 查无匹配的退出和 git diff --no-index 比较有变化的退出均未作为 Red。

- [依赖 05](dependencies-r2-05.sha256)与 04 起始摘要相同。再次大回归退出 0，300 passed，23.63 s。复核时 01 service.py 和 04 确认测试已继续变化，31/33 保持一致，组合命令因 SHA 校验退出 1。保留此次事实，不将历史结果转算为后续增量。

## 剩余门禁与文档

- FEAT-001 的有效教材、真实目标、首次确认、同家庭不同孩子复用边界一致。BHV 和 Architecture 合并请由 10 补记同题教材冲突禁覆盖、同组乱序与词义核对、不可投影时原端提示升级，以及已学来源只取核准 ID。FEAT-017、UI05、教材选项、工具白名单和发布流程均无新边界。未改其他 session 的正文或门槛。
- 未运行真实模型、MCP、儿童材料、MySQL 5.7、全库规模和原生验收。R2、云部署和上传均未执行。保持 active。
