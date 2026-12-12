---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: verified-local
owner: FEAT-001
---

# FEAT-001 学习分析通过 MCP 查询课标的实施证据

- Evidence ID: EVD-20261212-MCP-IMPLEMENTATION-01
- Requirement / acceptance: [获批 Spec](../active/FEAT-001-MCP-CURRICULUM.md) AC-01 至 AC-06、TP-01 至 TP-08。外部探针另见 [TP-00](EVD-20261212-MCP-KEBIAO-01.md)。
- spec_revision: SPEC-20261212-MCP-01 / ARCH-20261212-MCP-01。产品负责人于 2026-12-12 明确批准本地实现并声明非商用。
- subject_revision: b5f8ef8e10a5a7b50e078b85720baf622d3a4010 上的未提交工作区。[评审快照 01](mcp-20261212/snapshot-01.sha256) 前 15 项配置示例、实现与测试的 SHA-256 清单摘要 `a22a250385f5f53fc3774419f53301da5cbf08bb34bdc176e74de7c90057c216`。清单按行保留换行，排除后续证据和文档。共享索引只评审 MCP 条目，另行起草的产品重构任务不在本次范围。
- 方法/命令: 下表。2026-12-12 上午，开发机 Python 3.12.11、pytest 8.4.2，独立 SQLite 和临时 MySQL 5.7.44。输出只保留匿名数量、固定类别和命令，无请求响应正文或配置秘密。
- result: passed（仅下列已实测的本地接入、定向回归和隔离实网范围）。未发布。内容验收、交付与完整发布验证另列。

## 分步证据

| 切片 | Red / Baseline 和初始结果 | Green 和回归 |
| --- | --- | --- |
| TP-01 工厂、任务和草稿 | b5f8ef8e 上新增行为用例，`uv run pytest tests/integration/test_mcp_curriculum.py -q --tb=short` 1 failed。无网页凭据时真实 Worker 已产生待确认草稿，预期 4 次协议请求，实际 0 | 完成来源装配和适配器后与 test_curriculum_research、test_curriculum_learning 联跑 37 passed，核对出站及引用。后续联收集发现同名 live 文件导入冲突，属收集错误，补 tests/live/__init__.py 后联合运行 18 passed、3 skipped，另验数据库和实网 |
| TP-02 传输 | 初版 `uv run pytest tests/contract/test_mcp_client.py -q -k 'expired_budget or reentered'` 2 failed，缺少截止检查和重复进入保护。增加取消场景发现批次可重用。最后单跑 `-k stuck_dns` 1 failed，预算 0.25 秒却等了约 1.58 秒，事件循环退出等待默认线程池 | 修正后依次 61、70 passed。DNS 复用有界 stage_io 后 71 项协议测试通过。覆盖 ID、协商、会话、JSON/SSE、清理、超量、取消、目标地址与出站头 |
| TP-03/04 要点与引用 | 首版 `uv run pytest tests/unit/test_curriculum_kebiao.py -q` 7 failed、48 passed，4 种主题误判、页码和非布尔 isError。另在 `uv run pytest tests/unit/test_curriculum_research.py -q -k shared_standard` 复现共用同一标准的不同目标互借不适用证据，预期 4 个可摘要目标，实际 6 个 | 修复后先 55 passed、与原研究用例共 79 passed。补逐目标验证后共 80 passed，覆盖百分数、约分、声调、字母表与时态反例，回归网页来源。初次 Ruff 行宽问题已修正 |

## 首轮验证结果（仅快照 01）

| 测试点与方法 | 观察结果和边界 |
| --- | --- |
| TP-01 至 05 `uv run pytest tests/unit/test_curriculum_research.py tests/unit/test_curriculum_kebiao.py tests/contract/test_mcp_client.py tests/integration/test_curriculum_learning.py tests/integration/test_mcp_curriculum.py -q --tb=short` | 186 passed、1 skipped。跳过的是需要隔离 MySQL 的用例，另行实跑。覆盖配置、去重、共享槽、逐目标证据、错误降级与家庭权限、无额外 SQL |
| TP-05 `uv run pytest tests/integration/test_curriculum_learning.py tests/integration/test_curriculum_mysql.py tests/integration/test_mcp_curriculum.py -q --tb=short --show-capture=no` | 两轮均 40 passed，最后 29.07 秒。通过本机回环临时端口和独立 Docker MySQL 5.7.44 测试库执行，完成后销毁。含 SQLite、文字与照片、父母编辑确认与重放、旧快照、取消和失租、20 项容量及手填回归 |
| TP-06 `PUSH_KIDS_RUN_MCP_LIVE=1 uv run pytest -m live tests/live/test_mcp_curriculum.py -q -s --tb=short --show-capture=no` | 三轮各 2 passed（26.47、22.88、22.82 秒）。使用用户原配置，四个合成查询依次保留 1、1、0、0 条可用要点（分数、拼音声调、字母表、一般现在时）。独立 FastAPI 提交五年级分数材料，真实 Worker → Ark → kebiao → 通用参考，确认前正式记录为零，确认后回看通过。未传真实儿童资料。仅分数执行完整模型往返，三科来源和署名尚待家长独立验收 |
| TP-07 `uv run ruff check . && uv run ruff format --check . && uv run mypy apps/api/src && uv run python tools/check_architecture.py && git diff --check` | PASS。初次格式检查覆盖 1333 个文件，架构图 207 模块。mypy 既有 footprints/reads.py 注解提示及 pytest Starlette 弃用警告保留 |
| TP-07 `uv run pytest tests/unit tests/integration tests/contract -q --tb=short --show-capture=no` | 初次 1634 passed、147 skipped、128 warnings（279.59 秒），开始时尚未落入最后的 DNS 调整，需看复跑。快照 01 复跑 1635 passed、147 skipped、128 warnings（291.09 秒）。隔离通知线程的复跑设 `PUSH_KIDS_NOTIFICATION_CHANNEL=disabled`，见[既有测试竞态](../../docs/quality/issues/ISS-20261211-MEMORY-SQLITE-NOTIFICATION-TEST-RACE.md) |
| TP-08 | 配置切换回归 PASS。关闭时无 MCP 外呼，缺省根据原搜索凭据走网页或无来源，错误配置启动失败，已保存快照仍可读取。实际云端切换、版本回滚与发布观察 NOT_RUN。首轮独立审查发现 MCP-R3-001，处置见下表 |

## 复评增量与最终验证

- subject_revision: [快照 02](mcp-20261212/snapshot-02.sha256) 前 15 项的 SHA-256 清单摘要 `6ff4c6ae12e0b8c9cb1f5f04e539df2c7c212859aad9c9e75ea54a67ac798e36`。首轮实施证据不追认为本轮验证。两轮实际改动限传输、计数与相应测试、文档及问题记录。
- [独立 R3 审查](REVIEW-20261212-MCP-01.md)首轮 REQUEST_CHANGES，1 MAJOR。[问题记录](../../docs/quality/issues/ISS-20261212-MCP-HTTP-LOGS.md)及[回归用例](../../docs/quality/regressions/REG-20261212-MCP-HTTP-LOGS.md)已关联。主会话和审查者各自初次独立脚本均遇模块路径问题，设置 PYTHONPATH 后完成复现，环境错误未计作 Red。

| 项目 | 方法、首次结果与修复后结果 |
| --- | --- |
| TP-02/03 MCP-R3-001 | 快照 01 实现加 `uv run pytest tests/contract/test_mcp_client.py -q -k http_status_text`，1 failed，httpx INFO 记录自定义状态短语。改为每请求直接调用 transport 后，联跑协议和集成 90 passed、1 skipped。进一步用 `-k debug_logging` 和模拟 TCP 实测 httpcore DEBUG 仍输出会话头与状态短语，1 failed。对本次请求的 trace 回调删除诊断副本的结果与异常。最终 `-k 'http_status_text or debug_logging or connection_failure'` 3 passed，保留应用固定原因。修复期间 Ruff 检出两次行宽问题，最终已清理 |
| TP-01/08 指标 | 补 `uv run pytest tests/integration/test_mcp_curriculum.py -q -k handshake_failure` 复现初始化 503 时逻辑失败被汇总成 1 次检索请求，1 failed。移除按对象身份推断数量的逻辑。编排统计结果项，各适配器在实际传输边界记录请求。以 Worker 验证握手失败只有一次控制请求，草稿仍待核对 |
| TP-01 至 05 | 初次并发运行 187 passed、1 skipped、1 failed，卡住 DNS 用例 0.25 秒内未进入解析。隔离证书构建开销，将解析等待上界调整为 4 秒，要求 0.5 秒预算下 2 秒内结束且确实进入解析。单独 DNS 与两条日志测试 3 passed。按上表原定向命令并加 `--show-capture=no`，189 passed、1 skipped（独立 MySQL），18.37 秒 |
| TP-05 MySQL | 按原命令在计数修正后复跑 41 passed，51.53 秒。最后日志调整后另跑独立 MySQL，41 passed（37.04 秒） |
| TP-06 实网 | 实现中间态有一轮 1 passed、1 failed，直接适配器仍为 1、1、0、0，真实模型样例草稿只获得 unverified。该次未采集阶段分类，不能断言模型内容或超时是哪一项原因。保留原断言，以原命令加 `--log-cli-level=INFO` 仅核对匿名阶段计数，最终版本 2 passed（23.32 秒）。该轮三次控制、一次查询，课标阶段 7557 毫秒、两次模型请求，通过引用及历史断言。服务和模型结果有波动，不承诺每次均有引用 |
| TP-07 | 同上静态命令全部 PASS，1339 个文件格式已符合，mypy 207 个源文件无错误，架构 5 条策略、207 个模块通过，既有警告如上。日志与计数修复中间态全量 1637 passed、147 skipped、128 warnings（428.40 秒）。最终快照 02 的实现以相同隔离设置并加 `-rs` 运行全量，1638 passed、147 skipped、128 warnings（400.63 秒，退出码 0）。其中 145 项与 MySQL 环境相关，另 2 项依赖题库开关，未将跳过项记为通过。相关数据库场景已按 TP-05 独立执行。文档收尾复验 Ruff 格式覆盖 1342 文件，mypy、架构与 `git diff --check` 通过 |
| TP-08 | 配置开关与兼容场景随集成测试复跑。按示例文件取消注释、打开总开关，以及直接读取云手册示例，两份内容均以 dotenv_values 和合成凭据构造 Settings，核实无网页 Key 时工厂选中 KebiaoSearch，未触发出站。R3 第二轮 APPROVE，仅本地范围。仍无生产流量或版本回退演练 |

## 文档、未覆盖项与责任

- [收尾清单](mcp-20261212/snapshot-final.sha256)按提交内容生成。相比快照 02，补记评审报告、Spec 门禁、EVD 结果及清单，两个共享索引仅纳入 MCP 相关改动。评审快照保留当时工作区的哈希，生产实现、配置和测试哈希未变。全量回归、文档复核与 ISS/REG 仅覆盖 MCP 任务。同期其他会话新增的产品重构草案与前端设计材料另行管理。

- 按实际变更核对并更新 FEAT-001、行为目录、架构与 ADR、测试策略、后端发布与云托管手册、Spec 及索引。原网页约束保留，新增显式二选一。沿用现有通用参考字段、确定性复习和家长确认。无对外 API、数据库或前端变化，UI-001、设计与六主题验证不适用。
- 用户授权本地非商业实现。产品负责人在真实启用前核对第三方署名、原文使用范围与披露，家长独立验收三科内容。发布负责人另行执行发布固定 40、复杂照片、多图与原教材发布质量集（NOT_RUN，本轮未请求发布，未导出样本），依发布手册核对环境和回退。不得把本次合成联调外推为实际业务质量或云端交付。
- 分工为主会话集成和验证，两个 boundary_implementer 分别负责传输与课标映射，独立 critical_reviewer 复核。角色按项目配置 gpt-6.1-sol / high。主会话实际模型、速度、各角色缓存与非缓存用量、独立墙钟分摊未提供。返工点见分步证据。无等价成本对照，收益 NOT_MEASURED。
