# Education 本地事实合并清单 04

2026-12-12 · 对应 [EDU-10-SPEC-03](../../../active/EDU-10-MIGRATION-INTEGRATION-ROLLOUT.md)，仅限隔离联调。[UI05 宿主交接](../../UI05-EDUCATION-HANDOFF-20261212.md)后已合并下列本地事实。交接前的验证只覆盖当时版本，未将 UI05 的原生、评审或云端状态转作 Education 验收。

| 文档与定位 | 已合入的当前事实 | 仍须保留 |
|---|---|---|
| [FEAT-001](../../../../docs/domain/features/FEAT-001-push-kids-mvp.md) 录入与确认 | 本地 edu.2 按批、输入、提案、家长决定和取消时钟核对。家长显式确认后可用同一操作键找回唯一收据。按批查看只返回当前家长有权读取的根操作，已学来源分页保留题号之外的逻辑题键和真实来源。 | 原手填、发生日、恢复与复习政策。受限自动保存未接，未交付。 |
| [FEAT-017](../../../../docs/domain/features/FEAT-017-mistake-notebook.md) 错题录入与订正 | 原版单科输入及旧回执仍用于旧批次。新版记录作答次序、证据及独立题来源。标已订正和撤回一次作答不改变学习、队列或复习，保留同页其他作答。 | 05 独立评审已发现重号消歧、父题继承和空白批注问题。主动辅助判题和新版识别均未启用。 |
| [行为目录](../../../../docs/domain/BEHAVIOR-CATALOG.md) 现有学习与 BHV-048 | 收据重放前重验权限。双能力协商后以原视图四版取消，过期视图冲突时未改作业。错题订正和撤回不触发学习，后续家长独立确认另走正式事务。 | UI05 的当天操作、草稿保护和交互不在此次后端实测范围。 |
| [架构](../../../../docs/architecture/ARCHITECTURE.md) 0033–0035 段 | 将原 result_json 和单科约束限定于旧版。新增 0036 的 33 表与错题兼容列，包含 edu_mistake_entries、edu_attempt_details、edu_attempt_sources。0037 增加取消时钟和按家长提取批收据的索引。bootstrap/education.py 受限注入，数据清理由原 worker 调领域端口。 | 0035 旧库不启用新表，半迁移不得启动新能力。正式工厂已注册路由，默认不开放读写。 |

已直接更新 [006](../../../../docs/domain/features/FEAT-006-data-cleanup-and-family-reset.md)、[014](../../../../docs/domain/features/FEAT-014-daily-review-worksheet.md)、[016](../../../../docs/domain/features/FEAT-016-learning-photo-crop.md) 和[发布手册](../../../../docs/deploy/README.md)。10 只改小程序传输和无损资源存储，无新原生或设计证据。九个已登记问题入口见[问题索引](../../../../docs/quality/issues/README.md)。[回归索引](../../../../docs/quality/regressions/README.md)已补核心边界草案，不在本轮关闭。


## 2026-12-13 补核

- [UI-001](../../../../docs/design/frontend/ui/UI-001-parent-miniapp.md)和[UI-019](../../../../docs/design/frontend/ui/UI-019-mistake-notebook.md)分别按 07/08 当前本地接线补写。[包体与主题](PACKAGE-04.md)记录 233 个文件的同版静态复核，UI05 原生验收不转移。现有学习提交、手填、草稿和关闭状态保留。新增批次与真实媒体尚未放开。
- FEAT-017 和 BHV-048 将原列表及详情限定为旧作答或能力关闭，补入题流内知识点标题、时间排序、指定作答和本批另行确认的资格核对。实际 API 未开放识别。ARCH-EDU 记录同代际计划与目标终结、归档历史和取消原根。主方案和索引同步 UI05 已交接，未改 UI05 本身交付认定。
- FEAT-001 既有学习正式确认案例在内容校验收紧后曾返回 409。新合成题保留两题各自的图示原文和位置，重查通过。服务资格和功能开放均不以旧回归结果为准，详见[滚动集成记录](INTEGRATION-04.md)。学习生成、自动保存、错题新收录、进度补录、旧卡来源和取材仍不可作为生产就绪功能。


- [设计索引](../../../../docs/design/frontend/FRONTEND-DESIGN.md)补入两份获批的原始风格设计和清单。UI-019 明确 UI05 的 708 组已验记录与新版本的待验范围，保留[错题前端五项问题](../../../../docs/quality/issues/ISS-20261213-EDUCATION-MISTAKE-FRONTEND.md)。未改批准清单。时间模式缺上海日标题和全日计数，知识点模式缺组入口和组内分页，页面内条数不能当作组总数。
- [补录 R2](../REVIEW-EDU-06-IMPLEMENTATION-R2.md)确认本域四项修复，仍为 REQUEST_CHANGES。共享数学原文问题、真实目录、全部覆盖写入者、2,000 行容量、双家长 MySQL、宿主完整聚合和取消后提示另验。
