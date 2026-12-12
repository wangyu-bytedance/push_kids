# TODAY-SCHEDULES-SPEC-01 独立 R2 评审

2026-12-12，独立只读 reviewer，按 REVIEW-20261028-01 与现行设备矩阵执行。基线 960bb9e2b0c1cc1ca9cf369910f4659749b8294d。评审[初始快照](review-snapshot-01.json) SHA-256 d566fc5b463f3339aa52faecc6df03b22d90bbbfc6ce0daa17800c2af4cbad78，另核对 UI-001 修正及最终原生矩阵。主会话根据评审者回传归档。

**APPROVE / scoped local PASS**。0 个未解决问题，0 BLOCKER、0 MAJOR，1 项 MINOR 已修复。范围内代码评审信心较高，未批准发布。

## 范围与必要性

[Spec 与架构](../../active/FEAT-001-TODAY-SCHEDULES.md)及 DREV-20261212-TODAY-SCHEDULES-01，适用 FEAT-001/007/010 与 UI-001/017。按快照逐路径核对，生成物按来源与摘要核验。第 1、2、4 项复习、上传等并发增量及既有 6A 在本轮范围外。

| 文件 | 核对结论 |
|---|---|
| components/schedule-panel 的 JS、JSON、WXML、WXSS | 两处宿主共用日期、编辑、生命周期、触控与主题，避免双份控制器 |
| pages/calendar、pages/today 两处 index 的四种文件 | 宿主管理选中档案、意图、刷新和独立读取，保留通知路由，移除旧活动重复区 |
| custom-tab-bar/index.wxml、pages/activity/edit.js 与 WXML、utils/schedule-date.js | 遮罩收起导航，历史补记，上海日期校验与跨日定时 |
| schedule-panel、today-schedules、travel-calendar、workday-schedules、daily-tasks、config-and-copy 测试及投影集成测试 | 主流程及禁止副作用的可执行断言，静态接线作为补充 |
| 两份原生工具、DREV 源与快照、诊断、复测及控制器证据 | 可复现且说明模拟器边界，未把注入的弹层状态当成系统操作 |
| 架构、行为、Feature、UI、设计、策略、Spec、索引与执行记录 | 当前事实和证据闭合。TS-R5-001 已更正 |

上述文件位置与职责匹配，无额外排期器、反向模块调用或未使用的公共抽象。现有 API、家庭归属、冲突、通知、报表、写入与删除政策不变，无服务端迁移。回退可撤回今日接入，原入口保留。

## 发现与复核

TS-R5-001 / MINOR。UI-001 原 173、249、332 行仍称浮动加号和四栏折叠，会误导维护者。主会话改为标题行添加、三个独立折叠区和常驻日程。评审者复核修正 SHA-256 ca645ff9c0af7201bfd613c24bf69f575efd09404bc09f214acc4e6bfe95e43c，已关闭。

## 验证与限制

- 首次检查因评审会话额度中断，恢复后完成。826/826 路径摘要一致。独立重跑前端六文件 59 项及 SQLite 投影 6 项通过，1 条 Starlette 依赖警告。设计校验、架构 5 项策略 / 224 模块、20 页 1,486,757 字节及定向 diff 检查通过。
- 两档均 120 组、各 5,904 个节点，264 张 PNG 校验一致。原始正常、深海冲突、海洋表单、星际长名称抽查符合预期。已核对[390](native-final/390/matrix.json)和[430](native-final/430/matrix.json)两份矩阵与生产源码。两份 matrix SHA-256 分别为 8e5da8c5d8c4be17b5138d87a26eaf5fa0471aa5101c8a11446e68bb70d0292d、b31c34c03334a0b536881e5620ba50475f3189b47acfb17209e7517eb3440b23。
- T01–T05 和 T08 在约定层通过。评审时 T06 未覆盖全组 MySQL 投影，主会话后补结果见[执行记录](../EVD-20261212-TODAY-SCHEDULES-01.md)。T07 真机键盘、焦点、平台确认、系统字号、读屏及真机跨日未验。真实数据和发布不在本轮授权内。
