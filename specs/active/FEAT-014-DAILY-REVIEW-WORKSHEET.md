# FEAT-014 — 今日复习题单

- Status: VERIFYING
- Risk: R3（儿童学习内容的外部处理、有成本的后台任务、家庭数据和新增 Schema）
- Spec revision: FEAT-014-SPEC-01
- Architecture revision: ARCH-20261114-REVIEW-WORKSHEET-01
- Created / last updated: 2026-11-14
- Spec owner / approver: 产品负责人（用户）
- Implementer: Codex
- User confirmation / architecture approval: 产品负责人（用户），2026-11-14。用户在本对话紧接列出 FEAT-014-SPEC-01 / ARCH-20261114-REVIEW-WORKSHEET-01 / DREV-20261114-REVIEW-WORKSHEET-01 的方案回复「落地这个方案」。
- Target: 本地功能实现与验证。云端版本待单独授权。
- Development / acceptance: 本地实现；总体验收 PARTIAL，实际验收项依据下文及[验证证据](../evidence/EVD-20261114-FEAT014-IMPLEMENTATION-01.md)。未云交付。

## 前端设计与工程

- Frontend impact / engineering impact: yes。今日复习区增加入口，题单详情增加题干、答案、来源与本次编辑交互。
- Affected UI: [UI-001](../../docs/design/frontend/ui/UI-001-parent-miniapp.md)，既有 UI-STATE-20261108-CHILD-SWITCH-01；本地增量 UI-STATE-20261114-REVIEW-WORKSHEET-01。
- Approved baseline / engineering: FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03。
- Design Revision: DREV-20261114-REVIEW-WORKSHEET-01，APPROVED。
- [前端规格](../../docs/design/frontend/prototypes/DREV-20261114-REVIEW-WORKSHEET-01/FRONTEND-SPEC.md) / [可编辑离线原型](../../docs/design/frontend/prototypes/DREV-20261114-REVIEW-WORKSHEET-01/index.html) / [源码与导出 SHA-256](../../docs/design/frontend/snapshots/UI-001/DREV-20261114-REVIEW-WORKSHEET-01/APPROVAL.md)。清单包含两视口、全部六主题及状态。
- Approved Task Spec / Design Revision / approver / date / message: FEAT-014-SPEC-01 / DREV-20261114-REVIEW-WORKSHEET-01，产品负责人（用户），2026-11-14，本对话「落地这个方案」。
- 工程沿用语义 token、原生控件、14px 正文、44px 触区、单列安全区。题单状态与编辑草稿归属当次页面，业务权限由服务端决定。中文和外部文本允许换行；纯文本渲染；轮询有界；无额外框架、媒体或新主题资源。沿用 1,500,000 字节小程序源码上限。具体原生状态、交互、可访问性和证据见 TP-06、TP-07；工程偏差无。

## 0. 问题与目标

家长看到当天要复习的知识点，却缺少可以马上拿来问孩子的题目。打开「今日」看到复习安排时，后台围绕当天已选中的知识点准备一份题单。家长先看题，按需展开参考答案和解析，仍由家长在复习安排中记录实际反馈。

## 1. 已知事实与批准范围

- [FEAT-001 当前行为](../../docs/domain/features/FEAT-001-push-kids-mvp.md)已由服务端固定当日复习计划，包含到期、人工安排和合规提前复习。今日页消费 dashboard.review_selection 的科目组，现有提醒跳转今日页。
- [BUG-023](../completed/BUG-023-TODAY-REVIEW-SOURCE-MATERIAL.md)已从今日页移除学科套话式「带练提示」，保留 /practice-materials 兼容接口与单项「查看原始内容」入口。
- 并行的[教材校准提案](FEAT-001-TEXTBOOK-GROUNDED-KNOWLEDGE.md)覆盖学习录入时的知识整理。题单消费已确认的今日计划，无需该提案的接口或 Schema。两项如果获批后共同实施，届时核对 Alembic 下游编号以及公共词查询/引用 DTO 是否已经有可复用的已批准实现。
- 本机使用项目配置的 Ark 模型完成普通推理和真实联网检索。带结构化输出的搜索探针也返回了 1 次工具调用、3 条网页引用及 1 条与引用精确匹配的参考。数据为通用小学分数题。云托管运行身份、开关启用后成功率和题目质量尚待验收。[检查记录](../evidence/EVD-20261114-FEAT014-DISCOVERY-01.md)
- 批准默认：有待复习内容且家长首次打开今日页后自动启动，按孩子和上海日期共享；每个覆盖的知识点一道，最多六道；本次编辑只保留在题单页面。云端搜索验证是启用验收点。

## 2. 当前调用链

    已有微信提醒 / 今日 Tab → 今日 dashboard → reporting → PlanningService.daily_review_selection
      → 当天稳定日计划 / 待完成项 → Todo 卡 / 看原始内容 / 家长手动反馈

证据见 [reporting](../../apps/api/src/push_kids/reporting/service.py)、[PlanningService](../../apps/api/src/push_kids/planning/service.py)、[今日页](../../apps/miniprogram/pages/today/index.wxml)及 [现有复习来源用例](../../tests/frontend/today-source-material.test.js)。

## 3. 用户流程与目标行为

~~~mermaid
sequenceDiagram
    actor P as 家长
    participant T as 今日页 / 题单页
    participant B as Review worksheet service
    participant D as Planning read contract
    participant W as 题单 worker
    participant A as 火山方舟
    P->>T: 打开今日页（也可从已有提醒进入）
    T-->>P: 显示当天的复习安排
    T->>B: 异步确认当前日计划的题单
    B->>D: 核对孩子、日期和当天计划项
    B-->>T: 返回框架内的当前题单状态
    W->>B: 领取同一孩子和日期的任务
    opt 命中公共词条且搜索配置启用
        W->>A: 使用公共词条检索题型参考
        A-->>W: 返回参考摘要和网页引用
    end
    W->>A: 按已确认的复习知识点拟题
    W->>B: 核对有效租约和计划项，写入校验后的题目
    P->>T: 查看今日复习题
    T->>B: 读取同一份题单
    T-->>P: 显示题干，按题展开参考答案和解析
~~~

| 情形 | 首版行为 |
|---|---|
| 今日有待复习内容 | 今日先正常呈现。可以生成的家长打开后异步确保一份题单，复习区顶部提示「正在准备」，可进入详情看进度。首次生成的选项来自当时待复习的正式计划。 |
| 当天未安排复习或到期项未被选进今日 | 没有题单入口和生成调用。仅提前、手工预约或到期而被实际选入当天的合规学习知识参与。 |
| 一到六个合格知识点 | 每个知识点一道。先按计划顺序从不同科目各取一项，再按计划顺序取剩余项。同一科目的展示顺序稳定。 |
| 超出六项 | 显示题目数和实际覆盖数，详情显示「覆盖 X / N 项」，N 为查询时今日仍有效的计划项数。剩余知识仍按原复习安排处理。 |
| 题单完成 | 题干自包含，只给解题所需条件，解法和答案在独立字段。支持计算、填空、简答或口述，按已确认学段和知识范围选择。适合时请孩子说明理由或在新情境应用。答案和简短解析分题默认收起。 |
| 有经验证的联网参考 | 仅在题目关联到请求的知识点、以及可核验的 provider 引用时显示参考资料；显示标题/域名并可显式复制链接。题目采用原创改写的题面。 |
| 未匹配公共词条、搜索不可用或引用无法核验 | 继续用 AI 出题；有实际搜索失败时，题单用一句短状态说明。缺少可信出处的题目不显示来源。 |
| 正常反馈或当天全部完成 | 已预订的题目可以在当天回看。「复习安排」默认折叠规则继续由已有流程决定，展开后可以进入已有题单。 |
| 已移出当日、延期、科目停用、知识删除或替代 | 该项目从题单生成输入和读取结果中剔除。保留其余有效题目，已有题单不补入未选项目。全失效时显示「今天没有可用的复习题」。 |
| 只读成员或归档档案 | 同家庭 viewer 可看正常档案已有的题目和答案。归档及删除中的档案不启动生成，入口关闭。viewer 可展开答案和复制来源，生成、重试生成和编辑留给有写权限的家长。 |
| AI 拟题失败 | 允许一次有限的后台瞬时重试。仍失败时提供一次家长显式重试；达到上限或错误不可恢复时给出返回复习安排的路径。 |
| 家长临时改题 | editor / manager 可编辑题干、答案和解析，在当前题单页点「应用本次」立即使用；取消保留原内容。关闭或离开当天上下文后回到服务器原题。已修改的题隐藏该题原有网页来源，避免来源归错。 |

## 4. 范围与 Feature 合并

- 属于本次：当日一份题单、按题答案与解析、可追溯的可选联网参考、家长本次编辑、状态恢复、权限与删除。用户直接从原有提醒到达今日页。
- 范围外：在线作答、判分、掌握度、错题本、跨日题单历史、导出与分享、独立题库、额外提醒或更改通知正文。
- 不变量：复习选择、计划版本、分钟、排期、完成反馈、原始内容、正式学习数据继续由现有路径维护。题单生成、阅读或编辑没有正式学习写入或调度副作用。

| Feature 基线 | 合并计划 |
|---|---|
| FEAT-014（新） | 验证后新建 FEAT-014 current-state，写实际覆盖、出处、降级和权限及独立验收状态。 |
| [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md)，FEAT-STATE-20261105-KNOWLEDGE-SUCCESS-12 及当前 0.1.20 文档增量 | 今日安排引用新 Feature；原材料与反馈由已有行为拥有。 |
| [FEAT-002](../../docs/domain/features/FEAT-002-family-collaboration.md)，FEAT-STATE-20261105-FAMILY-SCOPE-CLOSURE-03 | 核对既有成员权限应用到新读写边界。 |
| [FEAT-005](../../docs/domain/features/FEAT-005-multi-child-profiles.md)，FEAT-STATE-20261106-CHILD-ARCHIVE-UI-05 | 核对切换和归档阻止新出题，独立记录验证。 |
| [FEAT-006](../../docs/domain/features/FEAT-006-data-cleanup-and-family-reset.md)，FEAT-STATE-20261026-DATA-CLEANUP-05-DEVELOPMENT-DONE | 将题单及在途任务合并到 owner purge 范围，验证删除后不可复活。 |
| [FEAT-013](../../docs/domain/features/FEAT-013-annual-grade-promotion.md)，FEAT-STATE-20261026-ANNUAL-GRADE-DEVELOPMENT-DONE-12 | 只复用正式年级的读取；未知或历史非标准值按已确认知识难度拟题。 |

### Link / call graph

    今日 / 题单详情 → utils/api → worksheets.router → worksheets.service → PlanningService 计划读取
    worksheets.worker → worksheets.service 事务 → agent_processing 题单 provider / DTO
    data_management.worker → worksheets.service.purge_data
    bootstrap → route / worker / provider；reporting → dashboard 能力字段

## 5. 数据、状态与并发

- 唯一题单键为 (family_id, child_id, plan_date)。父行保存计划引用、终态、尝试与租约、实际搜索状态、受控失败码和时间。子行按序保存最多六个 plan_item_id 关联，生成成功时分别保存校验后的题面、答案、解析和可选来源。原始模型输出、搜索正文和原用户学习材料不入表。
- 稳定计划初始待复习集合只能由规划 owner 的有界查询读取（最多 120 行）。查询显式核对 plan/day/family/child，排除 deferred、rescheduled、已替代知识及失效科目。预订后正常完成、巩固或部分完成保留可用，同日不自动换题。领取与提交结果前核对仍有效的计划项；生成过程中的新增、过期、临时离开和权限变化分别按当前合同处理。
- 新增两张表，迁移候选 0028 接 0027。题单行通过 scope 唯一约束防重；子行唯一题序和计划项，外键引用计划项，删除计划项时级联清除对应题目。题单 owner 提供孩子和家庭清理接口，并在 Planning 删除这些行之前调用。
- MySQL 先锁孩子再读/写题单及关联，继承已有家长写入的家庭冻结顺序。必要的当前读用锁定查询。SQLite 用唯一约束与条件更新证明单领取/单重试成功。仅在租约有效时提交结果，请求 Ark 期间不持数据库事务。领取过期或同一时刻恢复通过旧 token/条件保护。
- 子行有题单内部的稳定 ordinal；列表固定上限六，单行读取同一 scope 下最多六题，不分页。稳定计划读取和组装使用固定查询次数。索引覆盖日唯一键、题单关联、领取顺序和过期清理。
- 题单只在上海当天可读。次日过期且在途取消。worker 小批清理过期题单，每轮最多 50 行，正常运行目标为到期后 24 小时内清除。归档、删除、计划变化或开关关闭后迟到结果不可恢复题单。退出页面只停止客户端读取。

~~~mermaid
stateDiagram-v2
    [*] --> queued: 首次合格请求
    queued --> running: 领取有效租约
    running --> succeeded: 生成与引用校验后提交
    running --> queued: 瞬时错误或租约失效，仍有后台尝试
    running --> failed: 尝试耗尽或不可恢复
    failed --> queued: 一次家长重试，匹配失败版本
    queued --> cancelled: 跨日 / 关闭 / 档案或全部计划项失效
    running --> cancelled: 跨日 / 关闭 / 档案或全部计划项失效
    succeeded --> [*]: 过期或删除清理
    cancelled --> [*]: 过期或删除清理
    failed --> [*]: 过期或删除清理
~~~

## 6. 接口、资源与异常

接口位于 /api/v1/children/{child_id}/review-worksheets 下。能力通过 dashboard.review_worksheet_enabled 下发，旧后端缺该字段时视为关闭。

| 接口 | 合同 |
|---|---|
| POST /today | body 含 day 和 plan_id。限 editor / manager。校验当前日、计划和档案。重复、并发或延迟网络请求返回同一题单状态，失败结果不会因刷新再入队。 |
| GET /today | query 含 day、plan_id，详情显式请求 include_questions=true；默认只返回有界摘要。家庭成员可读。0 题时由状态解释，不返回空题面。 |
| POST /today/retry | body 额外含 failed_attempt。仅可恢复失败且剩余一次显式重试时原子入队。用当前失败版本防止重复消耗。 |

- 响应包含 day、plan_id、state、question_count、eligible_count、available_retry、search_status；需要题面时最多六个条目。返回顺序为已存题序及服务端科目名。搜索状态区分 used、no_reference、unavailable、not_requested；可选出处来自单独受控结构。
- 跨家庭或错误时点不可枚举题面，按现有业务错误风格映射 404/409；viewer 写入由 request_context 返回 403；输入非法 422。开关关闭、空计划/状态无可用范围、预约准备、读取故障和终止失败有不同提示与恢复动作。返回公开稳定错误码，不返回 provider 错误消息。
- 每孩子当日首次生成最多两次后台尝试，只有瞬时错误使用第二次；失败后家长可发起一次额外尝试。每次尝试最多一个搜索请求和一个拟题请求，每个请求无 SDK 自动重试；单次租约 90 秒，单次尝试网络及排队合计不超过 45 秒。每进程一个题单任务，沿用现有 Ark 共享请求并发槽。超过预算或取消交给当前状态恢复。
- 题干、答案、解析上限分别 240 / 120 / 240 个字符；最多一个可核验 HTTPS 引用作为该题的改写参考。整体详情 JSON 不超过 24 KiB，客户端仅活跃路由轮询。3 秒一次、同一前台批次最多 10 次，之后可以点「刷新进度」。切换/离开/隐藏/换家庭使旧响应失效，恢复读取状态后再继续。

## 7. 家庭授权、模型与外部搜索

| 边界 | 控制与证据 |
|---|---|
| 身份/家长权限 | 沿用平台身份、Family/Child scope 和 manager/editor 写、viewer 读。服务端核对每次读取、入队、领取及回写；共享题单、跨家庭与兄弟档案越权均测试。 |
| 公开搜索输入 | 检索调用只接收固定公共科目/知识词条和规范小学年级。服务端将已确认复习标题匹配预置公共主题（例如分数大小比较、按部首查字典、名词复数），只发送预置词条，不发送匹配原文。未匹配、非小学学段、未知或自定义内容走纯 AI 拟题。最多 2 个关键词、6 条返回、1 轮调用。同一模型的拟题请求不配置搜索工具，使用实际规范年级或中性未知值。 |
| 拟题输入 | 应用侧组装短别名、科目、确认知识标题/动作、正式年级。长度有界，移除已知姓名和可识别联系方式，遮蔽后无法表达知识对象则跳过该项。输入不含 OpenID、家庭/孩子/记录 ID、历史正文、图片或原题证据。搜集到的题型摘要作为不可信引用资料，不能改变生成规则。 |
| 输出校验和出处 | 仅接受受限 DTO、现有计划项别名和受支持题型。拒绝越界和重复别名、无题干/答案、不可用链接、答案矛盾的可测样例及不适龄指令。引用同时需要真实 search 调用与完成的 HTTPS url_citation，URL 与摘要精确匹配，练习题只引用同知识点的候选；前端不自动请求外链。只复制安全链接，公网域名、长度、credentials/端口/控制字符等字段要校验。 |
| 安全记录 | Ark store=false；保留安全操作状态、耗时、次数、失败码和引用数。禁止将提示、请求/响应正文、检索原文、儿童数据或密钥写到日志、本机持久化或仓库。 |
| 家长编辑 | 编辑只在当前页面临时生效，不调用写接口。字段在页面内限长展示，隐藏该题原引用。家长仍使用现有手动复习反馈。 |

## 8. 架构、取舍与扩展

已批准的 [ADR](../../docs/architecture/decisions/ADR-DAILY-REVIEW-WORKSHEET.md)记录设计选项与批准范围。新领域 review_worksheets 拥有题单/任务，planning 保持日计划权威并提供窄计划投影。agent_processing 拥有有界 DTO 与复用现有方舟客户端设置的 adapter。两次独立请求确保搜索只看到公共词，第二次按实际上下文出题并可降级。复用现有时钟、鉴权、ORM、共用请求槽与主题系统。已有学习建议 worker 对应另一套 proposal/task 合同，没有共享可变状态。

~~~mermaid
flowchart TD
    C[微信小程序] --> R[题单 transport / FastAPI]
    R --> W[review_worksheets service / worker]
    W --> P[planning 有界选中项读取]
    W --> H[children 现有权威与冻结]
    W --> A[agent_processing 题单 provider]
    W --> D[(题单 / 计划项关联)]
    A --> S[Ark 公开主题搜索]
    A --> G[Ark 拟题]
    X[data_management] --> W
~~~

- 采用打开今日后异步生成。提醒下发前预生成会给当天未打开的人也消耗调用并耦合通知调度；显式点「生成」才出题更省成本，但家长进入题单时才起等。同步在 dashboard 出题会让复习清单受外部超时影响。
- provider adapter 为 closed，当前绑定 Ark + 测试替身，变更搜索商或接口需新修订；无需注册框架。公共词库为 closed 版本化表，由题单 provider 的输入适配拥有。跨日期、多套、题库、跨主题布局变体为 deferred。
- Scope / ADR / DREV 确认：APPROVED，依据见页首。FEC 复用已批准版本。

## 9. 预期 Diff

| 路径 | 变更目的 |
|---|---|
| apps/api/src/push_kids/review_worksheets/ | 拆分 transport、服务/持久模型、worker。唯一管理题单生命周期及对外数据。 |
| apps/api/src/push_kids/planning/ | 窄的 scope 计划项投影，复用已选定的日计划，不重复选择/反馈逻辑。 |
| apps/api/src/push_kids/agent_processing/worksheet_contracts.py、worksheet_provider.py | 出题 DTO、公开词条与 Ark 查询/拟题适配。词库在同域独立文件仅当数据量需要。 |
| apps/api/src/push_kids/{bootstrap,platform,reporting,data_management}/ | 生命周期/配置与 readiness、dashboard 能力字段、owner purge 调用。 |
| apps/api/migrations/ | 新增两张表与索引登记；适配 SQLite 及 MySQL 5.7。 |
| apps/miniprogram/pages/today/、pages/review-worksheet/、app.json | 今日入口、题单详情与页面生命周期。复用 utils/api、原生导航和 withThemePage。 |
| tests/{unit,integration,contract,frontend}/ | 支持下节 TP 的行为先行用例，新增及调整必要的不变量测试。 |
| docs/domain/features/、Behavior Catalog、Architecture、UI-001、Spec、测试及发布文档 | 核对正文，合并已核实的行为、架构、测试和发布阶段。 |

无先行删除。旧 /practice-materials 继续兼容既有调用者，当前新入口只走题单合同。

## 10. 非功能与验收

- AC-01 已选待复习内容中产生实际可提问的题。符合活动排除、预算范围、跨科优先和最多六题规则。家长能看出每题对应的知识点并按题展开答案。题干给出独立作答所需的条件，答案和解析分别呈现。
- AC-02 同孩子同上海日只有一份。并发和重试不能创建第二份或误推进复习，正常完成后题单当天可复看。次日、移出计划、删除/替代和归档安全收敛。
- AC-03 联网结果以工具调用和匹配引用为准，可查看参考来源。联网不可用时依然能出题并显示真实状态。题目与适龄内容核对采用通用样例和家长确认。
- AC-04 今日渲染不等搜索。读写权限、租约与失败可重试，原生两视口六主题用可辨识状态、安全内容与触控，全部符合既有反馈与录入路径。

| Test point | 验证点与命令/环境 | 当前结果 |
|---|---|---|
| TP-01 / AC-01–02 | pytest：真实路径由今日已选计划出题；到期/提前/手动安排、空/历史日期、预订时完成/改期/替代/归档、科目分配与上限、同日复看、无反馈/正式记录副作用。红/绿记录。 | 本地 PASS；真实今日计划、权限/API 及保持反馈用例见 EVD。 |
| TP-02 / AC-02–04 | SQLite + 隔离真实 MySQL 5.7：并发创建/领取/重试、进程重启、过期 token、双角色/跨家庭/跨孩子、删除级联与 owner purge、旧版客户端、迁移/CRUD readiness；规模数据 EXPLAIN/SQL 次数与 24 KiB 预算。 | 本地 PASS：MySQL 12 项、SQLite 8 个授权竞态、独立 app/引擎接手、最大字段字节、旧客户端与权限；云 CRUD 身份未验。 |
| TP-03 / AC-03 | provider mock/contract：词条白名单、敏感字段排除、搜索与拟题请求隔离、引用证据、异常与超时纯 AI 降级、损坏输出、健康信号与次数。首次能力探针用现有 Ark + 合成公共知识，真实集成在获批实现后重测。 | PASS；合成真实链路验证工具开启、关闭和搜索失败后拟题。 |
| TP-04 / AC-03 | 本地真实拟题预设 12 个合成样例（数学、语文、英语及自定义/未知年级）。家长核对题目可做、范围和难度、参考答案/解析正确、来源确与题型相关。至少实测一次题级引用实际落地、一次纯 AI 降级，并核对题干未包含答案或解法。 | PARTIAL；本机 12/12 成题、引用及降级已验证；语义抽查记录于 EVD，家长接受 PENDING，生产成功率 NOT_MEASURED。 |
| TP-05 / AC-04 | uv run pytest tests/unit tests/integration tests/contract -q；Ruff、mypy、tools/check_architecture.py 与数据库迁移检查。 | PARTIAL；最终标准全量 1,124 PASS / 72 条件跳过，迁移、类型、架构和改动范围 Ruff 通过；仓库根 Ruff 有历史原型脚本失败，先前全量失败和补验见 EVD。 |
| TP-06 / AC-04 | npm test、npm run lint:miniapp、tools/validate_miniprogram.py、tools/check_themes.js；今日防阻塞、角色、切孩子/家庭、前后台、网络超时/取消、去重、题面折叠和本次编辑。记录源码/包体增量，主题切换和偏好恢复。 | PASS；416 项前端用例及本地工程检查，源码 1,371,661 B；上传包体未测。 |
| TP-07 / AC-04 | Chromium 候选只验设计。DevTools 两视口六主题按设计图状态采集原生节点和截图。真机 iOS/Android 验证返回、滚动、放大字、输入键盘、读屏、44px、弱网、双账号和恢复。 | PARTIAL；Chromium 240 张设计导出、12 组流程；DevTools 最终 288 场景，含权限撤回和跨日定时器，216 个详情的实际标题与返回检查通过；真机/系统无障碍 NOT_RUN。 |
| TP-08 / AC-03–04 | 独立 Review；经实际云端发布授权后，在目标云托管使用同模型和凭据以公共知识验证真实工具调用、引用、关闭/降级和 Ready/日志。未经实测保持独立状态。 | 本地独立定向复核 APPROVE，前台跨日及 SQLite 授权修复已复验；云环境启用、Ready、真实凭据及日志 NOT_RUN。 |

## 11. 实施顺序、发布与回退

1. 记录批准，按行为先行给计划范围、访问权限和 durable jobs 留 Red。完成域读写边界和 Schema，验证本地与真实 MySQL 的写、读、迁移/兼容。失败时修复本切片并复跑，涉及规划合同变化则返回 Spec。
2. 通过合成固定题目验证本地链路，接入 Ark 搜索/拟题 DTO 与真实样例，覆盖引用硬验证及失败降级。累积保留版本化 Evidence，核对无正文日志。
3. 按批准 DREV 接入今日和题单，验证原生及竞态；独立 Review 后同步当前事实和证据。发布单独按仓库指引授权。

本修订的 Worker 仅运行于本地。微信云托管[运行约束 §2.1](../../docs/operations/WECHAT-CLOUD-HOSTING.md#21-编写代码时的强制注意事项)不保证请求返回后的 CPU；现有单实例 Worker 的历史例外不用于此功能。增量 Schema 与关闭功能的兼容版可在另外授权后按发布手册验证。实际云端启用前须另行批准并验证受支持的任务执行器、清理与真实联网探针，不能靠开启本地开关交付。支持独立关闭搜索并继续拟题。恢复优先用 Schema 兼容版本和关闭开关；不以降级 DDL 作为日常回滚。

## 12. Review、证据与完成状态

- Review 按 [REVIEW.md](../../REVIEW.md) 独立检查选择权威、角色、删除、时钟和迟到写入、验证、代码与文档一致性。报告绑定实际 diff 和对应测试。
- [Discovery 记录](../evidence/EVD-20261114-FEAT014-DISCOVERY-01.md)覆盖本机 Ark 常规、联网、结构化引用实测，不覆盖新功能实现。[本地实施证据](../evidence/EVD-20261114-FEAT014-IMPLEMENTATION-01.md)保留各版本实际测试、真机和云验收缺项；第[一](../evidence/review-worksheet-20261114/REVIEW-ROUND-1.md) / [二](../evidence/review-worksheet-20261114/REVIEW-ROUND-2.md) / [三](../evidence/review-worksheet-20261114/REVIEW-ROUND-3.md)轮结果保留，追加定向复核只覆盖[两个反例](../evidence/review-worksheet-20261114/SUPPLEMENTAL-REPLAY-SCOPE.md)。后续从[接续记录](../evidence/review-worksheet-20261114/HANDOFF.md)继续。
- 2026-11-14 Spec01 / Architecture01 / DREV01：用户批准本地实施。开发保留在 active，只有匹配的前后端云交付后按 GOV-002 转 DONE，验收独立记录。
