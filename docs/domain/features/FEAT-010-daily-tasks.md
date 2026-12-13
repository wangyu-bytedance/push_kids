# FEAT-010 — 每日任务与今日默认折叠

2026-12-12 · `FEAT-010-STATE-20261212-UI-INTERACTION-05-LOCAL` · [Spec05 / Architecture02](../../../specs/active/UI-20261212-INTERACTION-SIMPLIFICATION.md)及[DREV05](../../design/frontend/prototypes/DREV-20261212-UI-INTERACTION-05/FRONTEND-SPEC.md)已批准，本地验证完成，未上传；今日300组、全任务708组六主题双视口原生呈现及全局检查通过，独立第三轮APPROVE，见[整合证据](../../../specs/evidence/EVD-20261212-UI-INTERACTION-05.md)；真实系统/设备未验。

2026-12-12 · `FEAT-STATE-20261212-TODAY-SCHEDULES-01` · 每日任务排在日程区之后。日程选日独立，完成和撤销始终针对上海当日。[第 5 项 Spec](../../../specs/active/FEAT-001-TODAY-SCHEDULES.md) · [本地验证，未上传](../../../specs/evidence/EVD-20261212-TODAY-SCHEDULES-01.md)

2026-10-26开发归档：已交付037后端/0.1.16客户端所覆盖的需求按用户批准规则标记开发DONE，验收缺项独立保留；后续BUG-035和旅行导入精简尚未交付，继续active。当前归档和待验入口见[Spec状态清单](../../../specs/STATUS.md)，依据为[治理Spec](../../../specs/completed/GOV-002-CLOUD-DELIVERY-DEVELOPMENT-COMPLETION.md)。本轮不改产品合同、测试结论、设计或发布阶段。

- Status: `SPEC05_LOCAL_IMPLEMENTING / NOT_UPLOADED / NATIVE_INTEGRATION_PENDING`；原已交付范围仍为`CLIENT_0.1.16_DEVELOPMENT_UPLOADED / BACKEND_037_DEPLOYED / SCHEMA_0025 / DEVICE_ACCEPTANCE_PENDING`。
- 2026-10-13历史设置增量：SPEC-20261013-SETTINGS-CONSISTENCY-01 / DREV-20261013-SETTINGS-CONSISTENCY-01批准并实现；每日任务当时在活动下方，独立书本/时钟装饰、整行编辑、底部候选半屏，阅读20/跳绳10/练字20/户外运动20分钟仅预填并需保存。取代常驻预设/独立编辑/内联表单；API、校验和权限不变。239项测试、静态与430原生八态通过；源码5837d59随0.1.15开发上传成功，未体验/提审/正式发布；320/390原生、完整截图及真机待验收。证据docs/quality/evidence/SETTINGS-CONSISTENCY-20261013.md。当前三折叠呈现以上方Spec05及下文当前行为为准。
- Current-state revision: `FEAT-010-STATE-20261212-UI-INTERACTION-05-LOCAL`
- Last verified: 本轮defaultSections/独立toggle与原完成/撤销调用代码核对完成，原生及完整整合证据由主会话继续登记；不将以前的243项测试扩大为本轮通过。原2026-10-15按钮增量243项前端、430宽五态部分原生及2026-10-13后端510通过/19跳过保留为历史事实，见ACTION-PAGER-CONSISTENCY-20261015.md。旧0.1.16/037交付不覆盖Spec05增量。
- Approved Spec / Design / Architecture: `UI-INTERACTION-SPEC-05` / `DREV-20261212-UI-INTERACTION-05` / `UI-INTERACTION-ARCH-02`；每日任务领域/API原批准`SPEC-20261012-DAILY-TASKS-01`继续保留。
- Source: `apps/api/src/push_kids/daily_tasks/`；设置与今日原生页面。
- Evidence: `docs/quality/evidence/DAILY-TASKS-20261012.md`。
- Change reference: `specs/completed/FEAT-010-DAILY-TASKS.md`，开发DONE、验收待补；前端已开发上传，后端030与0019已发布。发布修订见`specs/completed/BUG-20261013-DAILY-TASK-RELEASE-COMPATIBILITY.md`，实际阶段见`docs/deploy/releases/20261013-fullstack-diff.md`。

## 当前行为

本地视觉增量 `FEAT-VISUAL-20261021-HERO-ARC-01`：设置每日任务卡随共享样式删除细弧线，插画与任务配置/
完成合同保留。[Spec01](../../../specs/completed/BUG-030-HERO-BACKGROUND-ARC.md) /
DREV-20261021-HERO-ARC-REMOVAL-01已批准；验证边界见[本轮证据](../../quality/evidence/HERO-ARC-REMOVAL-20261021.md)，
该增量已随0.1.16开发上传，验收缺项独立保留。

2026-10-15本地样式：今日完成/撤销采用既有无阴影胶囊，与复习完成统一。SPEC-20261014-ACTION-PAGER-CONSISTENCY-02 / DREV-20261014-ACTION-PAGER-CONSISTENCY-02已批准；243项前端测试及静态检查通过，430宽原生五态部分验证；320/390、截图及真机待补。本增量已包含在后续0.1.16开发上传中，未体验/审核/正式发布。证据：docs/quality/evidence/ACTION-PAGER-CONSISTENCY-20261015.md。

设置中的每日任务按家庭和孩子独立保存。阅读、跳绳、练字、户外运动是快捷候选，点击后仍需保存；不自动启用。
允许自定义、编辑和删除。名称去首尾空白后为1～30字符；目标时长为1～180整数分钟；最多20个启用任务，启用名称不能重复。
保存失败保留表单，pending禁止重复请求。manager/editor可写，viewer只读；归档孩子禁止每日任务写入。

今日在日程安排下方显示每日任务，未完成在前，同组按创建时间和ID稳定排序。完成/撤销是当天的幂等命令，
不计时、不记录实际耗时。日期由服务端Asia/Shanghai确定，次日重新开始，历史未完成不形成债务。
当天修改配置影响当前展示，已完成事实保留当时名称和分钟快照；软删除移除今日条目，保留完成历史。

今日保留复习、日程、每日任务三个独立折叠区，今天记录的学习摘要分区已删除。每日任务标题复用复习/日程的行内标题、数量、独立aria-expanded与fold交互；折叠切换不请求服务、不修改完成事实，也不影响其他区。[UI05-R1-03正文复核](../../quality/issues/ISS-20261212-UI05-NATIVE-AND-RECOVERY.md)修正旧“学习分区/日程常驻”描述，不改变本域API或完成/撤销合同；最终复评、原生与交付另记。
复习/每日任务有未完成条目展开，空或全完成收起；每日任务严格消费完整服务端daily_tasks.remaining_count>0，不按total_count或截取后的可见数判断。全部完成后仍可手动展开并按原合同撤销；viewer不显示写按钮。
复习使用稳定当日计划剩余数，不能按首页前三条或预算外积压判断；未来安排不会强制展开今天。
活动必须有当天实际活动记录才算已记录，时间已过不算完成，候选建议仍未完成。
本次浏览手动展开/收起保留到离开、刷新、切孩子/家庭/跨日；不再读取持久化todaySections旧偏好。
请求失败不改变完成事实，离开/切换后废弃迟到响应。

## API、存储与生命周期

路径前缀 `/api/v1/children/{child_id}/daily-tasks`：GET列表、POST配置、PATCH/DELETE `/{task_id}`、
GET `/today`、PUT `/{task_id}/today-completion`（严格布尔completed，不接受客户端日期）。
422非法字段/空值；404范围外或不存在；403只读/归档；409名称/容量冲突或清理中。

`daily_tasks`拥有配置和软删除状态；`daily_task_completions`拥有日期、完成时快照与occurred_at/created_at。
完成事实以家庭+孩子+任务+日期唯一。配置与完成写入按Child→Task顺序锁定，SQLite先获得写锁，MySQL使用当前锁定读。
迁移`20261012_0019`仅新增两表与tenant-leading索引，不填入默认配置，不修改原有学习数据；有任务事实时拒绝降级丢表。
daily_tasks owner提供purge_data，孩子/家庭永久清理先删除完成事实再删除配置，保留其他孩子/家庭的数据。

今日读取最多20任务，历史不随响应加载，单个任务查询与历史条数无关；10000历史验证2次SELECT（含孩子鉴权）、响应≤16KiB。
reporting通过DailyTasksService聚合；planning/AI/报告指标不依赖该域，目标分钟不扣复习预算。
提醒、星期安排、连续打卡及实际耗时统计均deferred。

## 验证边界

SQLite API、权限、清理、迁移、并发和大历史查询，以及前端状态回归已通过；三视口基础原生节点几何已通过。
真实MySQL5.7迁移及服务合同、生产0019迁移与小程序读取链路已通过。生产写流程/多账号验收、原生全部状态矩阵、iOS/Android真机键盘与读屏未完成，不把部署及读取smoke视为完整产品验收。
