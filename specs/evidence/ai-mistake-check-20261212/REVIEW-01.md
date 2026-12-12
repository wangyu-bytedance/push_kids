# 判题和导航 6B · 第 1 轮独立评审汇总

2026-12-12。主会话按两份只读报告归档。评审规则 REVIEW-20261028-01，基线 fdd14d497ec69dd7dabdb6dd25223e04a6b12d16。[快照 01](review-snapshot-01.json) 共 4368 项，SHA-256 7993d78626a46fe22a85ce33657ef1bbb4dc11cc82352018c895790c0527ba07。仅审本次批准范围及其调用者。两个评审均为中高置信，均要求修复后复评。

| 审查 | 批准修订 | 首轮结论 | 评审者独立运行 |
| --- | --- | --- | --- |
| R2 reviewer | NAV-SIMPLIFICATION-SPEC-01、ARCH-01 及 DREV-20261212-NAVIGATION-01 的 6B | REQUEST_CHANGES，1 MAJOR | 核对全快照、导航批准清单及两档截图和源码，navigation-6b、navigation-simplification、record-types 三套共 31 通过。另以真实 onShow 和 load 复现 NAV-R1 |
| R3 critical_reviewer | AI-MISTAKE-CHECK-SPEC-01、ARCH-01 及 DREV-20261212-AI-MISTAKE-CHECK-01 | REQUEST_CHANGES，1 MAJOR、1 MINOR | 核对快照和核心路径，校验设计源及 216 张导出、336 张原生 PNG。运行判题策略、assisted worker、assisted 输入共 17 通过，前端判题 4 通过。另用 TestClient、Worker 和 SQLite 复现 AI-R3-01 |

## 三项已确认问题

零 BLOCKER。下表描述快照 01 的缺陷。修复对应[新证据](../EVD-20261212-AI-MISTAKE-AND-NAV-01.md)，首轮结论不变。

| 编号与归属 | 首轮观察和首败 | 主会话修复与复评要求 |
| --- | --- | --- |
| [NAV-R1](../../../docs/quality/issues/ISS-20261212-NAV-LEARNING-ENTRY.md) · MAJOR，FEAT-001 | records/index.js 92–100 和 history.js 64–68 消费了今日或报表的新建学习意图，却仍停在错题模式。N04/N08 失败，[2 个失败](nav-return-red.log) | 记录页明确区分新建学习、重选 Tab 和添加错题。检查两边草稿、忙态、迟到确认、切换档案和真实生命周期 |
| [AI-R3-01](../../../docs/quality/issues/ISS-20261212-MISTAKE-RETRY-DECISIONS.md) · MAJOR，FEAT-017 | mistakes/intake.py 56、319，queries.py 284 及 worker.py 590。部分收录再重试失败，回执显示失败，逐项决定和已收录纠正均 409。AI03 失败，[首败](terminalred.log) | 领域判断同时核对提交终态与输入阶段，读写一致。重验处理中保护、最终失败恢复、权限、版本和迟到写 |
| [AI-R3-02](../../../docs/quality/issues/ISS-20261212-MISTAKE-HISTORY-BASIS.md) · MINOR，FEAT-017 | mistakes/detail.wxml 45 将 AI 和家长确认误显为家长指定。原 history 只展示单次作答。AI05 部分覆盖，[首败](historyred.log) | 列表和单次详情共用来源映射，增加 historyList 实际面板和多来源断言 |

## 审查范围和限制

- 6B 按文件核对 app.json、自定义底栏、日程兼容页、错题集、记录、今日、报表、设置、主题图标和生成源、验证工具、导航及原调用者回归。N01、N02、N05、N07 所测通过。N03、N06 实机部分待验。日程编辑由今日面板承接，保留旧链接与仍被面板消费的日历图形。通用 theme_native 的旧日程场景不作为本次证据。
- 判题按文件核对 agent_processing 的转录、证据、求解复核，平台开关，mistakes 的逐题保存、请求、权限、查询、删除和重放，两个页面的操作、状态、样式及测试夹具。AI01、AI02、AI04 所审路径无其他确认问题。保留旧模式、0033、家长另行确认学习及原媒体边界。未发现自动学习写入、评分、判定掌握或改动复习日期的通路。
- 两名评审未发现范围内多余或错放文件。核对了适用的 MISTAKE-EVIDENCE、MISTAKE-PARTIAL-DELETE、DIARY-SYSTEM-BACK 记录、相关 FEAT、BHV-041/048、UI、FDB-20261107-05、FEC-20261107-AGENT-DEVICE-MATRIX-03、架构和发布说明。快照内既有并行工作不据此验收。
- 原生证据为两档六主题静态呈现。评审者没有重跑全量、MySQL 或原生渲染，也未接触真实模型、真机与云端。人工验收、独立复评和发布分别记录。
