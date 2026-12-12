# BUG-20261212-REPORT-CONSISTENCY — 报表日期、数据与图例一致

- Status: APPROVED
- Spec revision: REPORT-CONSISTENCY-01
- Severity: P2，家长可能按错误时间窗或把学习发生量当成当天到期量来安排复习。
- Risk: R2，前端状态、旧版数据兼容、可访问性和图表语义。无统计口径、排期、API 或数据库变更。
- Owner / Feature merge owner: FEAT-001 报表维护者。Implementer: 本会话。Reviewer / Verifier: 独立 reviewer、工程验证者和家长。
- First observed / Related incident: 2026-12-12 本地工作区，上轮评审 P2-02、P2-03、P2-06。基线、局限和前置条件见[交接计划](REVIEW-20261212-POST-INTEGRATION.md)。
- User confirmation: APPROVED。项目用户于 2026-12-12 在本会话清单后回复“按照你列的spec 按照顺序落地”，批准 REPORT-CONSISTENCY-01。执行状态为 WAITING_FOR_HANDOFF。交接后按综合报告确认剩余范围，不改变 4、5、6 的报表指标约束。
- Feature baseline: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md) FEAT-ENG-20261211-UNUSED-CODE-01 / FEAT-STATE-20261207-REUSE-DETAILS-02，[FEAT-005](../../docs/domain/features/FEAT-005-multi-child-profiles.md) FEAT-STATE-20261124-CHILD-PATCH-01。[行为目录](../../docs/domain/BEHAVIOR-CATALOG.md) BHV-010/011/019/033/046。实施前替换为交接基线。

## Frontend Design Impact and Repository-native Approval

- Frontend impact: yes。报表时间选择、请求过渡、失败恢复、学习日图例和读屏描述会改变。
- Frontend engineering impact: yes。影响状态、图表、主题、可访问性、隐私、性能、偏好恢复、长文案与错误观测。
- Affected UI: [UI-001](../../docs/design/frontend/ui/UI-001-parent-miniapp.md) UI-ENG-20261211-UNUSED-CODE-01 / UI-STATE-20261207-REUSE-DETAILS-02。当前参照 DREV-20261108-CHILD-SWITCH-01、DREV-20261106-UI-CONSISTENCY-08，最终以 6B 合入后的报表设计为准。
- Approved baselines: [FDB-20261107-05](../../docs/design/frontend/FRONTEND-DESIGN.md)、[FEC-20261107-AGENT-DEVICE-MATRIX-03](../../docs/design/frontend/FRONTEND-ENGINEERING-CONSTRAINTS.md)。适用 FEC-PERF-READ-001～004、原生几何和主题约束。无偏离，无外部设计依赖。
- Proposed Design Revision: DREV-20261212-REPORT-CONSISTENCY-01（仅预留）。拟用 `docs/design/frontend/prototypes/DREV-20261212-REPORT-CONSISTENCY-01/index.html` 和 `docs/design/frontend/snapshots/UI-001/DREV-20261212-REPORT-CONSISTENCY-01/APPROVAL.md`。
- Prototype / SHA-256 / exports: NOT_CREATED。最终宿主未知，复核后再出可编辑稿并逐项登记哈希。Approved Task Spec: REPORT-CONSISTENCY-01。Design / approval evidence: PENDING。设计获批后实施可见变更。UI-001 合并人为报表维护者，变更引用、原生及工程证据待验证后写入。
- Required exports: 原始风格、成长花园、星际探索、深海夜色、海洋风格、科技风格，从同一注册表派生。每种均覆盖 390×844、430×932，状态包括有数据、无记录、无在排项、长标签、多屏末页、加载、切换失败、重试、无档案和只读。原生验收详见 §7。

## 1. 现象与影响

家长切到近 100 天时可能仍看到 7 天的数字。图表按学习日期组织，旧标题“接下来的复习压力”、图例“当天待复习”“已全部通过”和读屏表述容易被理解成到期预测或学习结论。日期、图例等辅助信息在深浅背景可读性不足。首个好坏版本和线上频率未知。临时核对可返回原时间窗重新加载，按今日计划查看实际安排。无历史数据修复。

## 2. 复现与期望

隔离时钟固定上海日期 D。两户、孩子 A/B，成员有读权限。用合成记录和拦截响应，不请求外部服务。保留请求顺序、响应窗口、显示状态、无障碍文本及最终跳转筛选的脱敏摘要。

| 用例 | 输入与上轮观察 | 最终合同与判断依据 |
|---|---|---|
| R1 / P2-02 | D 学习一次，首次到期 D+7，正常参与排期。旧窗口 D 的 pending_count 为 1。再加同一知识的另一次发生、仅历史项与空白日 | 保留按上海学习日聚合的发生次数。示例可显示“按学习日看复习状态”“数字表示当天所学中仍在复习计划内的记录次数”。不能标为今天到期、去重知识数或掌握程度。重复发生按现有结果展示 |
| R2 / P2-03 | 已载 7 天，点 100 天，注入失败。旧窗口仍在，新标题已生效。再测 7→100→30、A→B→A、切家庭、切后台重进 | 同一作用域失败仍选中 7 天并保留 7 天整套数据，明确“近 100 天加载失败，可重试”。重试成功才切换。换作用域先清空旧内容，不得闪现他人数据或复用游标 |
| R3 / P2-06 | 核对实际日期、图例、无数据与置灰色。上轮样式含 10px 小字，ink-4 在页头底色上的六组静态估算均不足 4.5:1 | 在最终背景和叠图上复测实际配对。普通信息文字对比度目标至少 4.5:1，正文及承担说明的文字至少 14px。状态有数字、符号或文字的第二种表达。真实操作区域至少 44×44 逻辑像素 |

示例文案为待验证提案。最终措辞须让家长能回答“哪天学的、现在是否还在排期、数字按什么单位”。复习活跃度仍为按反馈日统计的反馈条数，独立保留。承接旧版响应时区分“没有数据”和“未知”，不得捏造完成状态。

## 3. 分诊及调用链

~~~text
时间窗/孩子 → pages/reports/index.js → GET /children/{childId}/report?days=…
    → reporting/service.py 聚合 → reportPages / metricTrend → 图、分页、读屏
    → openSubjectHistory → 已接受窗口日期 → 历史筛选
主题 registry → 语义角色 → 实际宿主背景与日期、图例、缺省态
~~~

旧定位均在上轮基线上。服务端按 KnowledgeOccurrence.occurred_at 划日，计算关联 ReviewItem 活跃且 scheduling_eligible 的发生次数。判定 pending_count 不要求 due_date 已到。has_items 为真且 pending_count 为零时 passed 为真。旧 changeRange 先换标签与偏好，失败分支保留旧统计。旧主题检查覆盖面与图表实际底色不同。交接后若接口、颜色配对或状态链改变，按新事实改写或撤销对应小项。

## 4. 失效机制与证据边界

旧页面把请求目标等同于成功展示的范围，把“没有仍纳入排期的记录”解释为全部通过。正常返回和单一底色样例难以发现这些问题。定位于 `pages/reports/index.js` 的 reportPages、load、changeRange，`index.wxml` 图例，`styles/atoms.wxss`、`pages/reports/index.wxss` 和 `tools/check_themes.js`。R1 要用固定结果与家长实际读到的语义作对照，R2 要模拟失败与迟到，R3 需实测渲染。最终版 Red、原生结果和复现率均待取得。

## 5. 修复合同

1. 仅当前家庭、成员权限、孩子、窗口及加载代次匹配的完整响应可以替换报表。等待或失败时，已显示内容、选中窗口、标题、历史筛选、分页和读屏同源。可另示目标加载进度。初载失败给出重试，不能当空数据。失败不覆盖已成功偏好。原有独立历史筛选只在其合同要求时重置。
2. 有记录且仍在排期时显示次数及现有紧迫度，零在排项可读作“当天所学目前没有在排的复习”，无记录读作“当天没有学习记录”。不推断全部通过。交接时核对新知识去重关系，不改查询或前端二次聚合。错题保存不凭空增加已学次数。
3. 使用现有语义角色，必要时由主题维护者统一提供新角色。不得逐页硬编码六套颜色、引入图表库或改全局弱文字颜色来解决局部配对。
4. 不改变学习、反馈、排期、页签、跳转目的地和只读授权。涉及新指标、服务端字段或全局主题变化则暂停对应项，另行评估修订。

## 6. 方案、取舍与预期文件

保留最后成功的同作用域内容能支持弱网阅读，代价是分别维护请求目标和已展示结果。切换后立即清空整页较简单，但会丢失上个可读窗口。重新定义为“未来到期量”会改变产品指标，排除在本次范围外。

~~~mermaid
sequenceDiagram
  actor P as 家长
  participant V as 报表
  participant S as 既有报表接口
  P->>V: 从已加载7天选择100天
  V->>S: 请求100天并记录作用域和代次
  alt 已切换孩子或已有新请求
    S-->>V: 迟到的成功或错误
    V->>V: 丢弃且不落偏好
  else 当前请求失败
    V-->>P: 仍显示7天和100天重试入口
  else 当前请求成功
    V->>V: 整体替换数据并保存成功偏好
    V-->>P: 100天图表、摘要与筛选
  end
~~~

~~~mermaid
stateDiagram-v2
  [*] --> Empty
  Empty --> Loading: 首次或切换身份
  Loading --> Error: 无可用快照
  Error --> Loading: 重试
  Loading --> Ready: 当前成功
  Ready --> Switching: 同一孩子换范围
  Switching --> Ready: 当前成功或保留原范围并提示错误
  Switching --> Loading: 切换身份并丢弃旧内容
  Switching --> Switching: 新意图替换旧意图
~~~

~~~mermaid
flowchart LR
  API[既有只读 API] --> V[报表页状态与展示映射]
  V --> C[图例和读屏]
  V --> H[科目历史筛选]
  V --> P[既有范围偏好]
  T[主题配置] --> C
~~~

| 预计路径 | 动作及边界 |
|---|---|
| `apps/miniprogram/pages/reports/index.{js,wxml,wxss}` | 修改窗口提交、失败状态、可读名称与局部语义角色。移除提前记成功和误导性说明 |
| `apps/miniprogram/presentation/theme/registry.js`、`tools/check_themes.js` | 仅在现有角色不足时由唯一维护者补角色。为最终实际背景组合增加检查。共享样式默认不改 |
| `tests/frontend/reports-metrics.test.js`、`reports-pagination.test.js`、`report-panel-geometry.test.js` | 扩展最终渲染、失败乱序、翻页边界和筛选行为，避免逐字镜像测试 |
| UI-001、FEAT-001、行为目录、设计和验证证据 | 验证后同步新旧状态差异和 Change Reference。FEAT-005 仅核对，不改档案规则 |

## 7. 回归验证

| 测试点 | 命令或环境 | 通过条件 | 当前 |
|---|---|---|---|
| R1 | `uv run pytest tests/integration/test_activities_and_reports.py tests/unit/test_reporting_trends.py -q` 及前端映射用例 | 上海零点、7/30/100 天首末日、有无排期、人工覆盖、重复发生、仅错题、空白日，原数值不变。标题、图例和读屏解释一致 | NOT_RUN |
| R2 | `node --test tests/frontend/reports-metrics.test.js tests/frontend/reports-pagination.test.js tests/frontend/report-disclosures.test.js` | 首次失败、旧成功新失败、乱序、旧翻页回调、切换身份和重试，分屏索引合法，科目历史仅取同一窗口 | NOT_RUN |
| R3 | `node tools/check_themes.js`、`node --test tests/frontend/report-panel-geometry.test.js`、微信原生及真机 | 六主题双视口实际底色、文本、节点、截图、触控和读屏。含深色、长文案、放大、翻页、图例非颜色辨识和键盘适用路径 | NOT_RUN |
| 综合 | `npm test`、`npm run lint:miniapp`、`uv run python tools/validate_design_evidence.py --check-current-policy`、`uv run python tools/validate_miniprogram.py` | 源码 ≤1,500,000 字节，主题插画预算 ≤150,000 字节，主题展示载荷 ≤32,000 字节，偏好 ≤256 字节。不得把全历史下载到客户端，不增加无界节点 | NOT_RUN |

未执行原因均为上游未交接。每个残留项先在最终宿主保留失败用例或诚实 Baseline，设计批准并实施后再验证修复。证据分版本记录命令、数据摘要、原生几何、图像哈希和未覆盖项，日志不带学习内容、身份信息或原始响应。

## 8. 评审与回退

独立 reviewer 逐条核对 R1–R3、行为与最终获批稿，检查历史、错题和编辑计划没有被改写，测量实际背景和操作区。按[发布流程](../../docs/deploy/README.md)走前端发布，保持原 API、偏好格式和旧客户端兼容。出现串孩子、错窗、读屏语义回退或包体超限则停止推进，回到上一已验证包。无迁移或数据修复。

## 9. 闭合

实施后合并 FEAT-001、UI-001、行为目录与测试事实，核对架构和发布文档。按[评审规则](../../REVIEW.md)记录独立结论与缺项。开发上传证据覆盖最终版本后才可移入 completed，原生、真机、体验、审核及正式发布分列。若三项都在上游解决则凭证据取消本任务。
