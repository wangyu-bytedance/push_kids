# EDU-00 · R2 实现复评候选

日期 2026-12-12。基线 `25412ff2605562e52ea65b0aff6e299669c12f8b`，分支 `codex/feat-001-kebiao-mcp`。范围为 [EDU-00-SPEC-03](../../../active/EDU-00-CONTRACTS-AND-DATA.md)、[EDU-CONTRACTS-03](../../../education/EDU-CONTRACTS-01.md)、ADR-EDU-00-03 下的 [R1](../REVIEW-EDU-00-IMPLEMENTATION-R1.md) 四项缺陷。报告 SHA-256 `92e22e435260b6ae40f3ea740ab9162d0643dba7d0779d5aa11392276365354f)。[Issue](../../../../docs/quality/issues/ISS-20261212-EDUCATION-DTO-VALIDATION.md) 仍 open。R1 REQUEST_CHANGES，R2 等待主会话派发，本文不替独立审查裁决。

## 快照与兼容

- [R1 原清单](implementation-03.sha256) SHA-256 `8148bc4613098245db1f77899a1bb95c7d19b12da77c469bbb8cc736743061b5` 未改。修复前 33/33 核符。保存本轮修改的三个生产文件、合同测试与活动 Spec 五份原件到 reviewed-implementation-r1，未改的 28 项仍取原路径。[可重核 R1 清单](preserved-r1.sha256) 逐行摘要与旧清单相同，仅五处路径不同。`shasum -a 256 -c specs/evidence/education-20261212/EDU-00/preserved-r1.sha256` exit 0，33/33。原 02、03 冻结字节不变。
- [R2 任务清单](implementation-03-r2.sha256) 包含全部 00 本地与未跟踪路径、旧证据、修订后源文件、测试、文档和依赖清单，清单自身另报 SHA。[最终消费者版本](consumers-262-r2.sha256) 是该快照中的外部依赖索引，覆盖 6 个 DTO 模块、合同测试、02 内容重组、05 查询/录入/路由、06 服务/路由、10 装配及 02/05/06 三个测试文件。17 项在 262 项联合测试执行前后完全相同，索引 SHA-256 `36e806fd6332f0772c95fb7546cb8b2fe34bf06358209bcce5f66b4219836dab`。并行开发继续，复评应先核对依赖差异。外域文件仍归原 owner。
- 局部实现变更不更改公开字段、旧协议、身份授权、费用、排期、发布或用户界面。原 [R1 阶段证据](IMPLEMENTATION-03.md) 及其 NOT_RUN 仅反映当时状态。已核当前 Feature、Behavior、Architecture、UI 和部署文档，未发现本次输入校验与已交付事实冲突。当前仅修正未发布的边界，跨域事实仍由主会话和 10 整合。Spec 保持 APPROVED / active，未云交付。

## 缺陷、修复与消费者

| Finding | 本轮局部修复与测试 |
|---|---|
| EDU00-I01 | knowledge/content_contracts.py 的 validate_plain_text 按标签、远程资源和控制符判定。单变量被左右操作数包围时识别为比较式，判断用的副本不写回原文。02 已在 content_templates.py 改用相同规则。经 decode_request(DraftChange) 与 validate_content 重组，逐字保留 a&lt;b，c&gt;d、a&lt;b&gt;c、带空格和数字版本。另测真实标签、闭合、属性、注释、脚本、协议与无协议远程资源。02 另测内容片写读。只用于纯文本，不授权富文本执行。 |
| EDU00-I02 | material_analysis/contracts.py 对字符串与 datetime 均校验 UTC 可表示性，转换越界抛不含原输入的 invalid_input，保留合法原始偏移。前后年界、合法边界、BackfillConfirm 与 MistakeStart 原始请求均测。06 实际路由验证两端溢出 422 invalid_input。普通未来日期仍由业务守卫判断。05 拒绝测试覆盖请求解码，未宣称完整线上错误封套。 |
| EDU00-I03 | mistakes/education_contracts.py 的 Observation 拒绝所有非 saved 状态下的 mistake_id、attempt_id 或 attempt_revision。保留内部 saved 暂无 ID 和 legacy 缺作答版本。测试跨三个状态及三个字段，含实际 05 entry_summary、持久化后详情/摘要与旧读。 |
| EDU00-I04 | EducationValue 与 KnowledgeValue 均拒绝 C0 除 LF、DEL 与 C1。验证 input_text、Math 字符串数组的两侧边界和正文换行，02 重组入口复用。 |

## 复现与执行

使用 [R1 环境](IMPLEMENTATION-03.md) 与当前共享工作区，隔离 SQLite、测试 provider 和合成数据。未改其他 owner 文件。正常 pytest 有一条现有 Starlette/httpx 弃用 warning。

1. `uv run --no-sync pytest tests/contract/test_education_contracts.py -q --tb=line --noconftest -k 'comparisons or utc_ or unsaved_observation or control_characters'`，[修前摘要](red-03-r2.sha256)。真实 Red 为 29 failed、24 passed、108 deselected，exit 1。比较式误拒、应拒语法被放行、UTC 溢出、非 saved 引用及 C1 反例失败。修复后 53 passed、108 deselected，exit 0。随后扩展为实际 DraftChange、重组、摘要及两类日期解码入口。
2. 四文件联合命令见下。并行开发中前两次分别 255 passed、257 passed，均 exit 0，05 或 06 测试文件在执行期间变化。之后新增清理测试出现 257 passed、2 failed，exit 1，06 purge_education 尚未导入，未计为 00 业务 Red。06 补齐后出现 261 passed、1 failed，exit 1，05 新增 retry_rechecks_only_authorized_missed_unit_with_original_sources 在 education_checks.py 重核时触发 StaleRevision，已报 10 与主会话。后续同命令实际 **262 passed，1 warning，exit 0**，包括前述失败项。执行前后对上述 17 文件各取一次 shasum -a 256，比较一致，exit 0。本轮只对列明范围作证。
3. 中间定向测试使用第二条命令。删去旧作答及摘要两个新增 node 时 207 passed，首次版本比较漂移，复跑 [207 同版](consumers-03-r2.sha256) exit 0。纳入两个新增 node 后 [209 同版](consumers-final-03-r2.sha256) exit 0。两者为阶段记录，05 测试文件其后发生变化，统一采用最终 262 项清单。
4. 下列静态检查 exit 0，Ruff check/format 7 文件、mypy 6 文件、架构 5 policies / 297 modules。未跑全库测试、真实模型/MCP、实际教学资料、双库整链、原生、生产清理或发布。C01–04 整链与授权门禁维持原分工。

```bash
uv run --no-sync pytest tests/contract/test_education_contracts.py tests/unit/test_knowledge_content_templates.py tests/integration/test_education_mistakes.py tests/integration/test_textbook_backfill.py -q --tb=line
uv run --no-sync pytest tests/contract/test_education_contracts.py tests/unit/test_knowledge_content_templates.py tests/integration/test_education_mistakes.py::test_start_is_scoped_optional_and_replayable tests/integration/test_education_mistakes.py::test_counts_decide_and_stale_projection tests/integration/test_education_mistakes.py::test_readback_exact_role_and_graded_routes tests/integration/test_education_mistakes.py::test_legacy_null_original_is_not_new_blank_or_correction tests/integration/test_education_mistakes.py::test_current_observation_and_summary_never_expose_non_saved_formal_ids tests/integration/test_textbook_backfill.py::test_router_dual_capability_budgets_and_disabled_corrections tests/integration/test_textbook_backfill.py::test_exact_exclusion_freezes_only_the_verified_remainder -q --tb=line
uv run --no-sync ruff check apps/api/src/push_kids/material_analysis/contracts.py apps/api/src/push_kids/knowledge/content_contracts.py apps/api/src/push_kids/knowledge/curriculum_directory_contracts.py apps/api/src/push_kids/learning/education_contracts.py apps/api/src/push_kids/mistakes/education_contracts.py apps/api/src/push_kids/curriculum_progress/contracts.py tests/contract/test_education_contracts.py --output-format concise
uv run --no-sync ruff format --check apps/api/src/push_kids/material_analysis/contracts.py apps/api/src/push_kids/knowledge/content_contracts.py apps/api/src/push_kids/knowledge/curriculum_directory_contracts.py apps/api/src/push_kids/learning/education_contracts.py apps/api/src/push_kids/mistakes/education_contracts.py apps/api/src/push_kids/curriculum_progress/contracts.py tests/contract/test_education_contracts.py
uv run --no-sync python tools/check_architecture.py
uv run --no-sync mypy apps/api/src/push_kids/material_analysis/contracts.py apps/api/src/push_kids/knowledge/content_contracts.py apps/api/src/push_kids/knowledge/curriculum_directory_contracts.py apps/api/src/push_kids/learning/education_contracts.py apps/api/src/push_kids/mistakes/education_contracts.py apps/api/src/push_kids/curriculum_progress/contracts.py
```

主会话独立 R3 复评后决定 issue 状态。无新增模型委派，未暂存、提交、推送或部署。客户端登记 gpt-6.3-astra / high，速度与 token 明细不可见，成本收益 NOT_MEASURED。
