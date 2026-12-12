# FEAT-001 / FEAT-007 / FEAT-010 — 日程内容并入今日

- Status: VERIFYING
- Risk: R2（跨今日/活动/日程聚合与客户端入口兼容，不改排期/提醒政策）。
- Spec revision: TODAY-SCHEDULES-SPEC-01
- Architecture revision: TODAY-SCHEDULES-ARCH-01
- Created / Last updated: 2026-12-12；Owner / Implementer / merge owner: 主会话；Reviewer: 独立reviewer；Verifier: 工程验证者/家长。
- User confirmation / Additional R2 approval: APPROVED。项目用户于 2026-12-12 在 6A 后指示“在执行5”，对应清单第 5 项 TODAY-SCHEDULES-SPEC-01 和 TODAY-SCHEDULES-ARCH-01。日程留在第二个 Tab 至 6B。另已批准 DREV-20261212-TODAY-SCHEDULES-01。
- Features / baselines: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md) FEAT-ENG-20261211-UNUSED-CODE-01、FEAT-STATE-20261207-REUSE-DETAILS-02；[FEAT-007](../../docs/domain/features/FEAT-007-travel-arrangements.md) FEAT-STATE-20261026-04-DEVELOPMENT-DONE；[FEAT-010](../../docs/domain/features/FEAT-010-daily-tasks.md)当前每日任务与折叠合同；提醒消费FEAT-003。
- Dependencies: 可与1～4分开设计，实施遵守[六项顺序](../PRODUCT-REFACTOR-20261212.md)；本Spec交付前不撤日程Tab。Target release待批准验证。

## Frontend Design Impact and Repository-native Approval

- Impact / engineering: yes / yes；UI-001今日/原日程、[UI-017](../../docs/design/frontend/ui/UI-017-travel-arrangements.md)出行投影。
- Approved baselines FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03；当前六主题，原calendar日期/表单、活动edit与今日流程为来源。
- Approved DREV DREV-20261212-TODAY-SCHEDULES-01；source为 docs/design/frontend/prototypes/DREV-20261212-TODAY-SCHEDULES-01/index.html；snapshot为 docs/design/frontend/snapshots/UI-001/DREV-20261212-TODAY-SCHEDULES-01/APPROVAL.md。
- Source/SHA/exports/approval 均已完成。用户于 2026-12-12 明确回复“批准该设计，实施第 5 项”。六主题×390×844/430×932：今日/其他日期/无安排/冲突/工作日覆盖不足/编辑创建/删除重复系列/只读/保存错误/长名称/键盘和跨日。
- State/form/timezone、focus/对比、cursor/竞态、性能/隐私/提示观测；沿FEC-PERF-READ-001～004、1,500,000-byte源码包和原主题预算；无工程例外。
- Approved Spec / DREV，UI merge owner 主会话。已本地接入，工程和模拟器证据见[执行记录](../evidence/EVD-20261212-TODAY-SCHEDULES-01.md)。真机 NOT_RUN。

## 0. 目标、事实和不变量

原日程的查看/增改入口归到今日，家长无需在两个主Tab找安排。保留单次/周重复/国家工作日、分星期时段、冲突、来源跳转和提醒。**旅游照片日记（footprints）与上学/接送出行安排（travel）不同**，本Spec迁移后者日程投影，不因弱化旅游删接送安排。

事实：activities/service.py events_for_day已支持include_travel，原calendar含一周日期、冲突和编辑；today已有活动/每日任务，不是完全空白页。重复能力由原owner维护，不复制一个今日排期器。

已批准交互为今日保持当日复习/每日任务/学习，日期切换只控制“日程安排”区，不把未来日期的内容展示为今日复习或允许提前提交未来反馈。

## 1. 交互

~~~text
今日                          [孩子]
复习（本日）...
日程安排                       [添加]
[一 二 三 四 五 六 日]          [选日期] [回到今天]
11月某日 周x 的安排
08:00–08:30 上学接送（出行）
17:00–18:00 课外活动  → 记录练习
17:30–18:30 其他安排  ⚠ 与xx重叠30分钟
每日任务（本日）...
~~~

1. 今日默认日程日期为服务器上海当日，周条和原生日期picker复用原calendar行为；切周/选其他日期只刷新日程区，其标题显式显示日期。返回今日按钮只恢复此区日期。
2. 日程区按实际开始时间与稳定ID排序；课外活动、自主活动、其他安排、上学接送保留类型，来源label不能混成旅游。与原今日课外活动重复的同一occurrence只显示一次。
3. 当日/历史活动的“记录这次练习/补记”沿原路径；只查看未来安排不能创建已完成练习。出行只读来源跳转到现有设置的出行安排，不能进入活动练习。
4. “添加”打开原日程编辑语义：名称/日期/类型/开始结束、单次/每周/国家工作日模式；字段校验与选择互斥保持。保存按钮显示pending，失败保留输入，取消零写。
5. 点击自有日程进入编辑；固定活动跳其owner编辑，接送跳出行设置。新入口传事件ID/来源，不靠名称寻找或跨域写表。
6. 删除重复日程明确“删除整个重复系列，已有练习不受影响”；取消零写。仍不新增“仅删除本次”能力，不能默认改原重复合同。
7. 冲突用文字与主题语义色同时表达，对所有交叠项标记；端点相接不冲突，重复安排重算沿原规则。过长冲突列表按原domain cap或分页，不能展开全部历史。
8. 工作日覆盖不足显示一次“工作日安排待更新”，保留已知安排，不显示假空态；不通过联网临时猜补假期。
9. 日程独立loading/error/retry；不能因日程失败挡住已加载复习，也不能因复习失败显示无日程。快速切日/孩子后废弃旧响应。前台跨上海零点刷新本日日程/今日内容，已打开编辑表单保留输入并在保存时重验日期。
10. 当进入其他Tab再返回，日程选择可在当前页面生命周期保留；冷启动默认今天，分享/deep link明确日期可覆盖。偏好不保存孩子日程正文。
11. viewer只读可选日期和来源查看；归档按原读写合同，不新建安排。未配置日程用一处添加入口，避免hero/空态/列表重复三个按钮。

## 2. 状态、调用与架构

~~~mermaid
stateDiagram-v2
  [*] --> LoadingDay
  LoadingDay --> DayReady
  LoadingDay --> DayError
  DayError --> LoadingDay: 重试
  DayReady --> LoadingDay: 换日或孩子
  DayReady --> Editing: 创建或编辑
  Editing --> DayReady: 取消
  Editing --> Saving: 校验通过
  Saving --> Editing: 失败保留
  Saving --> LoadingDay: 保存回执后刷新
  DayReady --> ConfirmDelete
  ConfirmDelete --> DayReady: 取消
  ConfirmDelete --> LoadingDay: 删除成功
~~~

~~~mermaid
sequenceDiagram
  participant U as 家长
  participant UI as 今日日程区
  participant R as 原日程读取入口
  participant A as activities
  participant T as travel
  U->>UI: 选日期
  UI->>R: family/child/day
  R->>A: 同一occurrence政策
  A->>T: 需要时读出行投影
  A-->>UI: 有界条目/冲突/工作日warning
  U->>A: 原日程保存命令
  A-->>UI: 回执后定向刷新
~~~

~~~mermaid
flowchart LR
  Today[今日宿主] --> Schedule[日程呈现组件]
  OldRoute[兼容原日程路由] --> Schedule
  Schedule --> API[原日程API]
  API --> Activities[activities服务和工作日政策]
  Activities --> Travel[travel投影合同]
  Notify[notifications原计划器] --> Activities
~~~

推荐将原calendar的日期/列表/编辑呈现抽到有owner的组件，而非复制整段controller进today。今日拥有child/宿主显隐，组件拥有selected_day/表单，请求共用api；组件不维护第二份全局孩子或计划。

## 3. 数据、接口和兼容

不新增事件/任务/排期表，写沿原calendar-events/activity-schedules/travel contracts；服务端occurrence ID + source_kind + day区分来源，合并时按稳定身份去重，不按名称。已有固定活动与calendar事件不因同名误合。

优先复用当前按日/有界周读取；确需today新投影时在reporting/application组合既有activities合同，不直接读写其他表。include_travel只在日程区启用，不能把接送写成Todo或计入活动报表。原日程事件变更仍由notifications感知，同key不重复提醒；不随每次打开今日排新通知。

日期ISO day、Asia/Shanghai计算，时段沿现有禁止跨午夜/结束>开始规则，不趁迁移新增时区或跨天事件。周标记只读固定7天，最多原3并发请求且有取消/缓存失效；每日日程按既有cap/分页与exact count返回，不无限加载年度日历。子页编辑成功使相关day/week cache失效。

来源API保留、旧客户端不受Tab改变影响。Spec6移除Tab后原calendar路由改为非Tab兼容入口：跳今日并带schedule_intent(day/event/source)，消费一次后清除；所有内部wx.switchTab到calendar的调用必须迁移，不能在非Tab继续调用switchTab。

## 4. 取舍、文件与替代

| 路径 | 动作 |
|---|---|
| apps/miniprogram/pages/calendar/index.js/index.wxml/index.wxss/index.json | 抽取原呈现/交互，保留兼容壳；删除被迁移的重复业务状态 |
| apps/miniprogram/components/schedule-panel/index.js/index.wxml/index.wxss/index.json | 拟新增窄呈现组件，用同一来源编辑合同；只封装已存在语义 |
| apps/miniprogram/pages/today/index.js/index.wxml/index.wxss/index.json、apps/miniprogram/pages/activity/edit.js | 修改宿主/意图/来源刷新；activity编辑路径已只读核实 |
| apps/api/src/push_kids/reporting/service.py、activities/service.py、travel/service.py | 原政策保持；仅必要投影/有界读取修订，不能泛化重写 |
| tests/frontend/today-schedules.test.js、tests/integration/test_today_schedule_projection.py | 拟新增来源/去重/交互/范围回归 |
| tests/frontend/travel-calendar.test.js、tests/unit/test_calendar_conflicts.py、test_calendar_capacity.py、tests/integration/test_activities_and_reports.py | 复验冲突/容量/报告及工作日/通知现役case |

复制日历页最初较快但会重复写入与状态；完全删日程能力达不到保留安排目的。推荐原组件接管，两宿主暂时共存只为回退窗口，Spec6交付后旧calendar仅壳不含第二套业务。open现有日程类型/重复政策不扩；closed工作日、冲突、通知、数据owner；deferred跨天/新提醒/全局拖拽日历。无新领域/部署边界，独立ADR N/A（此节完整记录呈现分解与DAG）。

## 5. 验收与required test points

| TP / AC | 结果 | 计划 |
|---|---|---|
| T01 | 原calendar每个来源/日期迁入今日，同一活动不重复显示 | 原/新characterization Baseline + projection integration |
| T02 | 切日只改日程区；当日复习/每日任务无日期串位或未来反馈 | frontend+规划接口 |
| T03 | 增改删/取消/失败重试、重复系列和来源跳转保持；接送不变活动 | npm test；真实API集成 |
| T04 | 工作日/调休/未知覆盖、端点不冲突与重叠计数一致 | 原workday/conflicts/capacity测试 |
| T05 | viewer/跨家庭/归档/快速切日/孩子/零点/编辑中返回 | integration+native |
| T06 | 通知无重复，报表活动统计无变化，7天请求及列表查询有界 | 通知/报表回归、SQLite/MySQL5.7 |
| T07 | 两档六主题所有§1态、深色冲突/长名称/弹层/键盘、节点与截图 | DREV/native/真机单列 |
| T08 | 旧链接/路由意图消费一次、包/性能预算、架构无环 | contract/frontend/validators/独立R2review |

实施前 npm test 442 通过，pytest 相关 71 通过。纯迁移先跑原行为Baseline，不人为破坏代码制造Red；新增投影行为另做诚实Red。命令用现有uv run pytest相关路径、npm test、architecture/design/miniprogram校验，EVD按实际版记录。

## 6. 发布、回退、文档闭合

先原组件抽取且原Tab仍在→今日宿主接入/验证→两入口同数据→独立review与开发上传；Spec6最后替换Tab。回退今日新宿主，原页/原API仍可服务；无数据回退、无重复事件清理需要。

实施后合并FEAT-001/007/010、BHV-009/009a/010及出行相关行为（保留目录内重复BHV编号历史，不趁本任务重编号）、UI-001/UI-017、Architecture及通知/部署说明。明确“接送只出现日程Tab”替换为“今日的日程区”，不能保留矛盾正文。未改通知发送语义和报表。

当前 VERIFYING / active。第 5 项本地实施，review 结果和 T01–T08 记录在[执行证据](../evidence/EVD-20261212-TODAY-SCHEDULES-01.md)。本轮不做云端上传。开发版交付覆盖后再转 DONE/completed，真机及其他验收独立记录。旧客户端和提醒路径均保持，6B 未实施。

## 7. 修订记录

2026-12-12 初稿获编写授权。随后用户按编号指示执行第 5 项，批准当前 Spec 和架构，具体设计于同日另获批准。

2026-12-12 本地执行记录。抽取原日程组件，两个页面均接入。原服务端按日投影满足需求，未修改后端、排期和存储。实现补充上海日期工具、练习日期边界、底栏遮罩以及离线原生验证工具，未扩展交互范围。
