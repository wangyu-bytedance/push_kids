# REFACTOR-20261211 — 前后端确定无调用代码清理

- Status: VERIFYING
- Date: 2026-12-11
- Risk: R2（跨多个代码模块、删除内部导出及旧测试；不修改业务边界）
- Owner: 产品负责人（用户）
- Implementer: 主会话 Codex
- Reviewer: 新上下文只读`cleanup_review`完成首轮；桌面更新后由`cleanup_review_recovered`于2026-12-12完成诊断增量复评，APPROVE / scoped PASS，0已确认增量缺陷。仅证据缺口解除，夹具ISS仍OPEN。
- Spec revision: CLEANUP-20261211-01
- Architecture revision: CLEANUP-ARCH-01（仅收缩无消费者的内部接口）
- User confirmation: APPROVED，产品负责人（用户），2026-12-11。本聊天在明确请求“批准 Spec01，执行删除”后用户回复“确认”，唯一对应 `CLEANUP-20261211-01` / `CLEANUP-ARCH-01`；前序“删除”仅为范围授权，本次答复是具体修订批准。
- Baseline: `4d26b5056eeebcbbbadb3241a578b1e89872f555`，开始时工作区干净。
- Affected Feature IDs: FEAT-001；涉及通用依赖残留，不改变其他 Feature 行为。
- Feature current-state: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md)，基线 `FEAT-STATE-20261207-REUSE-DETAILS-02`，并保留其 2026-12-08 已交付数据修订。
- Feature merge owner: 主会话 Codex。
- Related behaviors: [Behavior Catalog](../../docs/domain/BEHAVIOR-CATALOG.md) 中家长确认、确定性复习及家庭隔离合同全部保持；不创建新业务行为 ID。
- Workflow: 已退出上一轮 `code-review` 只读流程，本任务采用开发协议的纯重构 Baseline 分支。

## 1. Objective and preservation contract

清除上一轮审查 CR-006 中确定没有生产、工具、测试或模板消费者的残留，以及仅由旧兼容规则测试消费的废弃策略。减少并存概念，不拆服务、不新增抽象、不增加包装层。

对外 API、路由注册、响应、错误、分页、身份、家庭/孩子范围、确认、反馈、排期、worker 启停、数据库及配置全部保持。现有产品能力、手动输入与手动反馈保留；不操作业务数据。

### Current evidence

- `_legacy_daily_review_selection` 仅有定义，现役入口为 `daily_review_selection` / `_create_daily_review_plan`。
- `LearningService.list_views` 仅有定义，学习列表路由直接调用 `list_page`。
- `get_analysis_provider` 无调用；`app.state.analysis_provider` 仅由该废弃依赖读取。provider 的创建和 worker 注入仍有消费者，保留。
- `ReviewStateChangedError` 无调用。
- `utils/family.js` 无导入，其 `configuredFamilyId` 仍读取已替代的 `config.familyId`。
- `openReviewSource`、`openCalendar`、`openReviewInventory`、`closePicker` 无 JS 调用或 WXML 事件绑定。`openCalendarCreate` 是不同的现役状态，不删除。
- `planning.domain` 的 `REVIEW_INTERVALS`、`FeedbackAction`、`ReviewTransition`、`initial_review_date`、`apply_feedback` 仅供旧包装及其测试使用。真实状态转换为 `policies.initial_review_state/apply_review_event`，现役测试包括 `tests/unit/test_review_policy.py`。
- Todo 卡注释仍引用旧包装，需改为现役策略来源；不改 `MORE_ACTIONS`、效果文案或操作含义。

每项实施前重新检查全仓引用、动态字符串、模板事件和工具消费者。发现真实消费者则保留该项，回到 Spec 修订，不迁移或暗改调用方来凑删除数量。

### Non-goals and retained paths

- 不修复审查 CR-001 页面反馈竞态、CR-002 健康检查、CR-003 删除批次、CR-004 主题检查工具；这些需要各自行为修订。
- CR-005 Feature 总索引的题单交付冲突单独保留为已知问题，不扩展为本轮题单文档改写。
- 保留 `planning/selection.py`、现役候选选择、分组/日期帮助函数、题单 worker 回退、旧 Ark provider 的评估工具消费者、独立复习清单路由、迁移与历史兼容读取。
- 不删除图片、主题资源、设计源、配置、Feature Flag、依赖或发布工具；不发布、上传或提交 Git。

## 2. Frontend engineering and design impact

- Frontend impact: no；只删除无消费者 JS 及纠正注释，不改页面模板、样式、节点、文案、导航、表单或操作状态。
- Frontend engineering impact: yes；入口引用、控制器边界、六主题共享逻辑及源码预算需核对。
- Affected UI IDs/current state: [UI-001](../../docs/design/frontend/ui/UI-001-parent-miniapp.md)，现有 `UI-STATE-20261207-REUSE-DETAILS-02` 保持。
- Approved baseline: FDB-20261107-05；FEC: [FEC-20261107-AGENT-DEVICE-MATRIX-03](../../docs/design/frontend/FRONTEND-ENGINEERING-CONSTRAINTS.md)。
- Design Revision/source/hash/exports/new snapshot: N/A，无可见设计或交互变更，继承现有批准设计，不改批准 manifest。
- Task Spec approval: CLEANUP-20261211-01，2026-12-11 用户“确认”；新设计批准 N/A；无工程规则例外。
- Quality scope: 无调用证明、页面/组件实际消费者、业务及错误状态保持、资源/源码不增长、无新请求/存储/身份路径。
- 六主题保持同一业务控制器；引用扫描须覆盖所有 WXML 与组件注册，不以默认主题代替其他主题。
- 视口合同保持 390×844、430×932。没有新 UI 状态或几何预期；新原生六主题/双视口截图、真机及可访问性结果如未执行须记 NOT_RUN，不用静态测试或历史证据替代。
- UI closure: 修正文档中“全部 209 文件匹配旧上传包”的时态，明确它是此前核验事实；本次本地 JS 清理不是新云交付，不能继续声称当前源码逐文件匹配旧包。

## 3. Required design views

### Link/call graph — preserved live paths

```mermaid
flowchart LR
  HTTP[现有 HTTP 路由] --> Learning[LearningService.list_page]
  HTTP --> Planning[PlanningService.daily_review_selection]
  Planning --> Plan[_create_daily_review_plan / selected_candidates]
  Plan --> Selection[planning.selection]
  Feedback[反馈服务] --> Policy[planning.policies.apply_review_event]
  Bootstrap[bootstrap provider 创建] --> Worker[worker 构造注入]
  WXML[现有模板绑定] --> Live[现役页面与组件方法]
```

被删节点没有上述活跃入口的入边。仅旧策略有旧测试入边，移除该测试切片及旧注释，保留实际策略测试。

### Architecture diagram and dependency DAG

```mermaid
flowchart TB
  Miniapp[原生小程序页面/组件] --> API[现有 API 传输边界]
  API --> Services[现有领域服务]
  Services --> Policies[现有纯策略与选择器]
  Services --> Persistence[现有持久化]
  Tools[现有工具与测试] --> LiveContracts[保留的运行时及工具合同]
```

领域划分、文件 owner、依赖方向、事务及部署拓扑保持；只移除无消费者节点和随之失效的导入。用 `check_architecture.py` 验证 DAG。不新增 shared/common、扩展点或跨域访问。

### Sequence diagram

N/A：不修改任何可达请求或操作的时序和副作用；活跃调用关系如上。反馈竞态不在本轮修复。

### State machine

N/A：不修改持久化、页面、任务或主题状态机；删除的是不可达方法，旧 `ReviewTransition` 也不是现役持久化状态机。

### Alternatives and trade-offs

| 方案 | 收益 | 成本/风险 | 选择 |
| --- | --- | --- | --- |
| 仅删除已证明无消费者项，并清理旧测试/注释 | 可回退，范围可核验，减少旧事实源 | 精简量有限 | 推荐 CLEANUP-ARCH-01 |
| 删除整个旧 provider、题单 worker、复习页 | 减少更多代码 | 破坏工具、回退及注册路由消费者 | 排除 |
| 顺便拆分大 service、修复竞态及健康检查 | 可处理其他问题 | 引入行为和边界变更，影响本轮保持契约 | 延后单独设计 |

共享抽象：不新增；现有选择器、策略及控制器 owner 保持。扩展政策：现有扩展点保持，本轮清理范围 closed；服务拆分 deferred。批准本 Spec 同时确认该推荐架构修订。

## 4. Expected file changes and deletion plan

以下路径均相对于仓库根；仅清理本表符号及因删除直接失效的导入/说明，不扩展为全文件重写。

| File/path | Action | 精确范围及理由 |
| --- | --- | --- |
| `apps/api/src/push_kids/planning/service.py` | modify | 删除 `_legacy_daily_review_selection` 及其专属失效导入；保留现役计划和来源证据函数 |
| `apps/api/src/push_kids/learning/service.py` | modify | 删除 `list_views`；保留 `list_page` |
| `apps/api/src/push_kids/platform/dependencies.py` | modify | 删除 `get_analysis_provider`；保留 `get_db` |
| `apps/api/src/push_kids/bootstrap/app.py` | modify | 仅删除 `app.state.analysis_provider = provider`，不改 provider 构造、worker 或健康检查 |
| `apps/api/src/push_kids/platform/errors.py` | modify | 仅删除 `ReviewStateChangedError` |
| `apps/api/src/push_kids/planning/domain.py` | modify | 删除上列五个旧策略符号及直接失效导入，保留其他策略/数据类 |
| `tests/unit/test_planning_domain.py` | modify | 仅删除专测旧包装的测试和失效导入；保留分组、间隔等现役测试；实际策略测试不可删减 |
| `apps/miniprogram/utils/family.js` | delete | 整个孤立工具模块 |
| `apps/miniprogram/pages/today/index.js` | modify | 仅删除 `openReviewSource`、`openCalendar` |
| `apps/miniprogram/pages/reports/index.js` | modify | 仅删除 `openReviewInventory`；保留内嵌清单及独立路由 |
| `apps/miniprogram/pages/review-inventory/controller.js` | modify | 仅删除 `closePicker` |
| `apps/miniprogram/components/todo-card/index.js` | modify | 只纠正旧策略来源注释，不改任何可见文本/动作 |
| `docs/domain/features/FEAT-001-push-kids-mvp.md` | modify | 记录已验证的本地代码清理事实及引用，209 文件旧包匹配改为历史核验时态 |
| `docs/design/frontend/ui/UI-001-parent-miniapp.md` | modify | 明确旧包精确匹配为此前核验，本地清理未上传，界面合同及未验收项保持 |
| `docs/architecture/ARCHITECTURE.md` | modify if needed | 仅更新受删符号影响的来源映射；正文无冲突则记录核对 N/A，不强加段落 |
| `docs/domain/BEHAVIOR-CATALOG.md` | inspect / modify if needed | 不变行为无需新条目；若指向旧符号则修正引用，否则在 EVD 记录无冲突 |
| 本 Spec、`specs/STATUS.md` | add / modify | 任务索引、批准、验证及最终状态 |
| `specs/evidence/EVD-20261211-UNUSED-CODE-CLEANUP.md` | add after approval | 使用证据模板保存 Baseline、候选证明、实际检查和完整快照索引 |
| `specs/evidence/REVIEW-20261211-UNUSED-CODE-CLEANUP.md` | add after implementation | 独立 reviewer 只读结论由主会话落盘 |
| `docs/quality/issues/ISS-20261211-MEMORY-SQLITE-NOTIFICATION-TEST-RACE.md`、issues/README | add / index | 实际验证失败按REVIEW第4节记录和索引；仅跟踪诊断事实，不批准夹具或业务修复，不扩大删除清单 |

预期减少生产代码约 200 行以上，不承诺以行数验收；不新增生产模块、不删除公共路由/配置/持久化数据。若发现额外死代码，留下一轮，不静默纳入。

## 5. Acceptance and verification

- AC-001：本表代码符号及其运行时/测试/工具残留引用移除；历史 Spec/证据引用允许保留，不篡改历史。
- AC-002：所有现役接口、确认/复习规则、路由、模板和主题行为保持，既有行为测试通过；旧包装测试数量减少单独记账。
- AC-003：架构 DAG、类型、格式、前端 lint、包体和设计证据政策检查通过；源码和资源体积不增长。
- AC-004：代码/Feature/Behavior/Architecture/UI/测试/发布事实逐项核对，明确本地实现与旧云交付区别。

### Baseline branch

同一基线在上一轮审查中实际运行：后端 unit/integration/contract 1492 PASS / 146 SKIP；前端 435 PASS；performance 17 PASS / 4 SKIP；Ruff、Mypy、ESLint、架构、小程序、设计证据检查通过。这些是本次删除前的 Baseline，不是删除后的验证。正式 EVD 复用时绑定完整 SHA、实际命令及原 skip 限制；不制造假 Red。

| TP | AC / 检查 | 批准后必须执行的命令/核对 | 通过标准 |
| --- | --- | --- | --- |
| TP-001 | AC-001 无调用与残留 | `rg` 全仓查本表符号，另查 require/import、WXML、注册、工具及测试；逐项记录消费者 | 删除前无未知消费者；删除后仅历史材料可残留 |
| TP-002 | AC-002 后端行为 | `uv run pytest tests/unit tests/integration tests/contract -q` | 无新增失败；skip 如实记录；仅旧包装用例被删除 |
| TP-003 | AC-002 前端行为 | `npm test`；`npm run lint:miniapp` | 全部现役前端用例及 lint 通过 |
| TP-004 | AC-003 静态与架构 | `uv run ruff check .`；`uv run ruff format --check .`；`uv run mypy apps/api/src`；`uv run python tools/check_architecture.py` | 全部通过，无新循环/越界 |
| TP-005 | AC-003 设计政策与预算 | `uv run python tools/validate_design_evidence.py --check-current-policy`；`uv run python tools/validate_miniprogram.py`；主题检查必须显式 `--baseline=4d26b5056eeebcbbbadb3241a578b1e89872f555 --output=<本任务新证据路径>` | 六主题静态检查通过，源码不增长，资源不变；不覆盖历史证据 |
| TP-006 | AC-004 文档/范围 | `git diff --check`，逐文件 diff、相关相对链接存在性、路由/模板/资源不变核对 | 只有获批范围；修正文档受影响正文，不伪写发布/验收 |
| TP-007 | AC-002/003 独立评审 | 固定完整内容快照（基线、路径、SHA-256及任务新增 untracked），交新上下文 reviewer 审查本 Spec、diff、证据 | 无本次增量引入的阻塞；已知无关问题独立保留 |

性能套件不重复要求：生产可达路径/SQL/数据及资源不变，已有规模 Baseline 保留；如发现可达改动，停止并修订范围/验证。真实 MySQL、新原生六主题矩阵、真机/读屏及云发布不在本地清理验证中冒称完成，未执行项明确 NOT_RUN。主题脚本原有副作用不在本轮修复。

## 6. Plan, risks and rollback

1. 批准具体 Spec01/Architecture01，设 APPROVED，复核基线和引用；如工作区变化，保留用户修改并重新核验受影响项。
2. 用 `apply_patch` 分片删除后端无调用项、旧包装与专属测试，再删除前端无绑定项，定向验证；不生成替代实现。
3. 执行 TP-001..006，记录命令、PASS/FAIL/SKIP/NOT_RUN及实际测试数量。旧测试减少不可作为运行时正确性的证据。
4. 同步当前文档和证据，固定任务快照，按 R2 做独立评审；只修本次获批范围，行为问题单独留项。
5. 记录本地状态和交付缺口。本轮不自动发布；未有匹配云部署/开发上传，Spec 留 `specs/active/`，状态 VERIFYING（本地通过不写 DONE）。以后匹配交付再按 GOV-002 归档。

| 风险 | 缓解/检测 |
| --- | --- |
| 动态/工具消费者漏检 | 全仓字符串、模板和模块图共同核对；发现消费者保留并回 Spec，不强删 |
| 误删真实策略、路由或测试 | 精确符号删除；现役 policy/selection 和真实测试保持；diff + 独立评审 |
| 文档继续宣称本地源码等于旧包 | 修正 209 文件匹配的历史时态，记录本地未交付增量 |
| 检查覆盖历史证据 | 主题脚本显式新 output；不改旧 manifest、快照或 EVD |
| 原有 P1 混入本轮结论 | 页面竞态仍为已知未修复；本次清理通过不等于全产品或发布门禁通过 |

回退只恢复本任务删除的符号/文件/测试及相关文档片段；原始内容可从基线 Git 对象恢复。禁止 `reset --hard` 或覆盖无关修改。无业务数据、Schema、配置或云端变更，无数据恢复动作。

## 7. Approval and completion record

- Requested decision: 批准 `CLEANUP-20261211-01` / `CLEANUP-ARCH-01`，按本表删除范围实施及验证。
- Approval: APPROVED，产品负责人（用户），2026-12-11，本聊天用户“确认”，明确对应上一条批准请求中的 Spec01 / Architecture01。
- Production code changes: 已按第4节删除清单实施，本地验证及独立复评完成；生产净减265行、旧测试净减37行，现役业务路径保持。
- Validation after changes / independent review: 定向13PASS、前端435PASS、静态/DAG/预算检查PASS；原配置两轮均1FAIL/1484PASS/146SKIP，保留原始FAIL。随后捕获孩子不存在及通知调度/内存StaticPool事务交错，受控基线和当前均复现；进程隔离默认通知通道后全量1485PASS/146SKIP/exit0，未改源码/断言或产品默认值，专门通知夹具显式通道仍验证。TP-002/AC-002仅在明示隔离环境下通过；夹具ISS OPEN。独立首轮0增量缺陷、因证据缺口INCOMPLETE；2026-12-12增量复评APPROVE / scoped PASS，CLEANUP-GAP-001仅证据缺口fixed，不是夹具修复。原配置及发布不写为PASS；详见[评审](../evidence/REVIEW-20261211-UNUSED-CODE-CLEANUP.md)。
- Feature/UI/Architecture/Behavior documentation closure: FEAT-001及UI-001已同步本地清理和旧包匹配的历史时态；Architecture/Behavior正文无受删符号引用且现役边界/行为不变，无需改正文。Spec/STATUS/EVD/Review/ISS已同步实际结果，相关本地文档链接及diff检查通过；本轮范围无新增冲突，既存CR-005索引冲突仍单列，未写新云交付。
- Delivery: NOT_RUN；无后端部署或小程序上传授权请求，本地清理不等于云交付。
- Final Spec status/location: 当前 VERIFYING / `specs/active/REFACTOR-20261211-UNUSED-CODE-CLEANUP.md`；本地验证与匹配云交付分别记录，未云交付不归档 DONE。
