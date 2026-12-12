# EVD-20261212-TODAY-SCHEDULES-01 · 日程并入今日

2026-12-12，R2。[Spec 01 和架构 01](../active/FEAT-001-TODAY-SCHEDULES.md) · [设计批准](../../docs/design/frontend/snapshots/UI-001/DREV-20261212-TODAY-SCHEDULES-01/APPROVAL.md) · [交互稿](../../docs/design/frontend/prototypes/DREV-20261212-TODAY-SCHEDULES-01/index.html)。用户先指定执行第 5 项，随后批准该设计并要求实施。当前为本地 VERIFYING。未提交、上传、设体验版、提审或正式发布。

## 范围和版本

基线 960bb9e2b0c1cc1ca9cf369910f4659749b8294d。独立评审以本目录 today-schedules-20261212 下的 review-snapshot 绑定内容，含新增文件。工作区还包含 6A 和其他会话的 1、2、4 及集成复核改动。今日页面中复习材料、feedback、focused-review 及上传页、API 实现不归本项。以共享文件当时完整哈希为复核依据，不归并他人改动。

- 今日管理孩子、面板显隐、换日刷新和当日事实。原日程保留第二个 Tab 和通知落点。服务端继续沿用按日 schedule、calendar-events、activity-records、dashboard 和设置来源。没有新表、写入协议、后台任务或导航替换。
- 面板展示当天时间线并按 source、id、day 去重。日程读取随孩子可用即启动，dashboard 返回后补充服务端上海日期、完成标记和建议。家长指定日期和正在输入的内容不被迟到的元数据覆盖。跨日重查，后台回执不唤醒隐藏页面。保存成功后失效周缓存。
- 先验基线 npm test 442 通过，相关 pytest 71 通过。新增今日测试首跑 6 失败，其中 4 项覆盖独立加载、日期与写入边界，缺失方法和模块的另两项只作为接线证据。抽取前 5 项无组件可测。迁移中全量前端曾有 18、11 项失败，逐项核对旧页入口和折叠断言后恢复。没有以删除旧合同回避测试。
- 后续 Red 包括同代次元数据引起周读取从 7 升到 11，外部切换孩子后保留原面板，归档同步通知导致 dashboard 丢失，设备日覆盖服务器日，同一深链再次进入未响应，原日程冷启动档案回落读取两次。均有修复和定向复跑。首轮微信 [诊断](today-schedules-20261212/diagnostic/430/) 检出练习入口高 41、重试宽 26 及原日程缺少定位 ID。修正后 [抽查](today-schedules-20261212/probe/430/) 4 组通过。

## 验收与命令

| TP | 结果与范围 |
|---|---|
| T01 | PASS。6 项新增 SQLite 集成基线覆盖同名跨来源、重复日、跨家庭权限、归档、冲突、系列修改、计数上限和通知。服务端现有接口可用，保留实现。 |
| T02 | PASS。今日前端、练习页面与[原生控制器联动](today-schedules-20261212/native-lifecycle.json)核对日期隔离。未来入口不出现，提交再次校验，历史保留所选孩子、科目和上海日期。 |
| T03 | PASS（VM、SQLite）。新建、编辑、删除系列、取消、失败留稿、工作日模式、来源归属与过期回执。微信系统删除确认框未实点。 |
| T04 | PASS。原工作日、调休日、缺覆盖、半开区间冲突及容量回归。 |
| T05 | PASS（VM、集成和模拟器分层）。切换孩子和权限、快速切日、旧请求失效、归档回落、跨日保留、隐藏恢复。零点以注入时钟验证，未在实体机跨夜。 |
| T06 | PASS。通知、报表、周缓存和并发上限、SQLite 查询数通过。隔离 MySQL 5.7.44 的通知回收和计划器 3 项通过，12 未选中。完整投影 6 项也已在独立 MySQL 5.7.44 复跑通过。未触碰线上库。 |
| T07 | PARTIAL。自包含 HTML 和批准稿 240 项，开发者工具六主题各 20 态 × 两档 240 组呈现检查通过。真机键盘、平台确认框、读屏和系统放大未执行。 |
| T08 | 路由、意图、源码、主题、架构检查通过。[独立 R2 评审通过](today-schedules-20261212/REVIEW.md)，1 项文档问题已修复并复核。6B 不在本次范围。 |

~~~sh
npm test
npm run lint:miniapp
uv run --no-sync pytest tests/integration/test_{activities_and_reports,travel_arrangements,daily_tasks,china_workday_schedules,china_workday_notifications,notification_channel,bounded_read_apis}.py tests/unit/test_calendar_*.py -q tests/integration/test_today_schedule_projection.py
uv run --no-sync pytest -q tests/integration/test_notification_resilience.py -k 'mysql_reclaim or mysql_planner'
uv run --no-sync python tools/validate_design_evidence.py --manifest docs/design/frontend/snapshots/UI-001/DREV-20261212-TODAY-SCHEDULES-01/APPROVAL.md --check-current-policy
node tools/check_themes.js --baseline=960bb9e2b0c1cc1ca9cf369910f4659749b8294d --output=specs/evidence/today-schedules-20261212/contracts.json
uv run --no-sync python tools/validate_miniprogram.py
uv run --no-sync python tools/check_architecture.py
f='tests/integration/test_today_schedule_projection.py tools/prepare_schedule_native.py docs/design/frontend/prototypes/DREV-20261212-TODAY-SCHEDULES-01/render.py'; uv run --no-sync ruff check $f && uv run --no-sync ruff format --check $f && node --check tools/schedule_native.js
~~~

前端全量 488 通过、0 跳过。相关后端 77 通过，保留 1 条 Starlette 测试客户端依赖弃用警告。ESLint、增量 Ruff、Node 语法、设计当前策略、5 项架构策略 / 223 模块、定向 diff 空白检查通过。小程序 20 页，源码 1,486,757 / 1,500,000 字节，[六主题检查](today-schedules-20261212/contracts.json)资产 141,499 字节，全工作区较基线净增 41,460 字节，含并行改动。日程未新增资产或运行时依赖。未运行无改动后端的全仓回归和全仓类型检查。

补充 MySQL 投影实测使用本机 public.ecr.aws/docker/library/mysql:5.7.44，临时目录复制原测试并 cmp 核对。client、child 和 family_headers 保持原 fixture，app 及 notification_app 改用 test_notification_resilience.mysql_notification_app，逐项空库迁移到 head。首次 Docker 内部网络未映射端口，未执行测试。改用独立网络仅向 127.0.0.1 随机端口发布，在该临时目录运行 pytest，6 passed / 19.72s，1 条同源警告。临时库、容器、网络已清理。

## 原生证据

- 最终[390×844](today-schedules-20261212/native-final/390/matrix.json) 和 [430×932](today-schedules-20261212/native-final/430/matrix.json) 每档 120 组，含每例节点和截图以及两个宿主页头。每档 5,904 个节点、132 张 PNG，受影响的生产源码与最终来源摘要一致。热区最小边 44 像素。保留原 native 目录作为首轮快照。使用开发者工具逻辑尺寸，390 档为该工具的 iPhone 12/13 Pro 预设，430 为 14/15 Pro Max。不是 iPhone 14 真机。
- 运行 tools/prepare_schedule_native.py 在仓库外创建禁网合成副本。tools/schedule_native.js 接受宽度、自动化端口、--project 和 --output。保留每次 source-manifest，校验源码和副本哈希，渲染工具暂停业务监听并注入状态。键盘、删除、跨日仅能证明面板状态。暗色冲突、长名称、表单另行抽查。
- 首轮呈现结束后只调整日期、链接和权限控制器，另一个会话修改今日复习反馈和来源弹层字号。最新控制器另用隔离项目执行 onShow、切明天、打开和取消、选昨天、补记、返回、回今天及两个 Tab 往返 10 个检查点。由自动化调用实际方法，网络层替换为合成应答，未写入。首次进入 7 次日程读取、1 次 dashboard，切日未重读 dashboard。首次临时副本曾遇并行上传页 WXML 实体编译错误，最终使用工作区已修复模板。

## 事实闭合

已核对 FEAT-001、007、010，BHV-009、009a、010、025 和 035，UI-001、017，前端设计、架构、测试策略、六项计划及 Spec 索引。原“出行不进今日”限于 dashboard 及非日程统计，独立日程区读取接送。普通主卡和引导不再创建日程，日程常驻且不计入三个折叠区。提醒仍落在 /pages/calendar/index，发布文档没有新步骤，历史基线不改。仅本地，待开发版交付覆盖后执行归档。

主会话统筹和联调，独立切片分别验证面板、后端投影和原生工具。主会话实际档位、速度及分项令牌计量未提供。无同范围对照，收益 NOT_MEASURED。
