# OPS-20261207 — 126项目录复习计划从今天开始

- Status: DONE
- Delivery / acceptance: 生产限定维护已交付，日期/队列/保护摘要/幂等/真实微信页面数据及3道题返回PASS；本次目标窗口截图和真机NOT_RUN，完整题库内容PARTIAL。
- Spec revision: `SPEC-20261207-REVIEW-START-TODAY-01`
- Architecture revision: `ARCH-20261207-REVIEW-START-TODAY-01`（沿用现有领域边界的一次性维护设计）。
- Risk: R2，限定生产复习日期和派生队列调整；没有删除学习事实、媒体或修改身份权限。
- Created / Last updated: 2026-12-07（上海时间）。
- Owner / Implementer / Verifier / Feature merge owner: 主会话；适用的独立评审为新上下文 reviewer。
- User request: “最新生成的条目没有生成复习计划，今天没有任何需要复习的内容。你来重新安排复习计划”。
- Approval: 2026-12-07，产品负责人在主会话展示本修订后回复“修改一下不要今天为空，从今天开始”，明确批准本Spec01及Architecture01的今日启动调整。批准依据为此次答复，不追认旧清理重建02授权改变T0。
- Affected Features: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md) `FEAT-STATE-20261207-CATALOG-02`、[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md) `FEAT-014-CURRENT-20261207-CATALOG-02`；相关行为BHV-005/006/032/034。
- Baseline: `566d3d257f569aa715f6a985faddc3c9bfe43cc7`，调查开始工作区干净。
- Frontend impact / Frontend engineering impact: no / no。复用现有页面和API，调整业务数据；UI/Design/FEC新修订及六主题视觉矩阵N/A，无前端diff。真实微信读取仍为验收要求。
- Related: [原清理重建02](../completed/OPS-20261207-CLEAN-REBUILD-LEARNING-CATALOG.md)、[调查证据](../evidence/EVD-20261207-REVIEW-START-TODAY.md)。

## 1. 当前行为、证据与目标

2026-12-07通过MySQL显式READ ONLY事务核验：126份Review均存在、零进度、反馈0、手动预约0。首检日期为12月8日至2027年1月24日，今天到期0项。今日已有`provisional_empty`计划，库存revision匹配且计划项0；题单及bank picks均0。问题是旧02默认次日启动，不能称为“126项没有排期”。题库采样118 ready、5 needs_confirmation、3 failed；备题未全就绪与日期问题分别处理。

建议仅把原固定首检蓝图整体提前一天：T0从2026-12-08调整为2026-12-07，末批从2027-01-24调整为2027-01-23。保持126项身份、学科52/19/55、原先的基础到综合顺序。42个首检日各3项，7周每周第7天不释放新首检项；今日首检3项，估时15分钟。普通日为首检和到期返场共用30分钟上限，实际入选仍由现有公平选择及真实反馈决定，不保证每日恰好3＋3。

不预写未来复习反馈或“掌握”。今天完成后按`curve_heat_v1`真实反馈安排后续复习，不预生成无限未来待办。保持真实学习登记的occurred_at/created_at、已确认范围和素材不变。此次不重跑清理重建、不重建知识身份、不修改原02历史回执或批准快照。

## 2. 推荐方案、替代方案和边界

推荐由planning拥有闭合的126项目录改期事务，维护CLI只读取原私有manifest/蓝图和既有verified回执进行作用域与身份绑定。复用纯函数`first_review_dates`、队列投影检查及孩子库存失效合同；不调用有“必须晚于登记日”约束的初始化入口，不放松普通确认或原重建入口的日期规则。

| 方案 | 收益 | 代价/结论 |
| --- | --- | --- |
| 全批按固定蓝图提前一天 | 今天启动，保持126项覆盖与原先释放节奏 | 需限定改期事务、冲突检查及重建空计划；推荐 |
| 只提前今天3项，其余不变 | 修改数较少 | 原首周节奏断开且明天失去该批首检；不采用 |
| 一次把126项全部设今天 | 全部立即到期 | 制造积压，违背分批和30分钟目标；不采用 |
| 修改全局普通学习/提前复习规则 | 可覆盖更多场景 | 超出此次目录改期，需独立产品决定；deferred |

无新增Schema、公开API、依赖、模块边界或共享抽象。扩展点closed：仅绑定原verified目录的126项、固定蓝图和本次批准的T0；任意家庭、任意目录、任意日期的通用批量改期deferred。ADR N/A：未改变长期依赖或领域职责，具体一次性设计以本修订为权威。

### 调用图与架构/信任边界

```mermaid
flowchart LR
  M[原私有清单和verified回执] --> C[限定维护CLI]
  C --> P[planning目录改期事务]
  P --> D[纯首检日期政策]
  P --> Q[队列及库存失效合同]
  P --> DB[(家庭及孩子限定MySQL)]
  WX[既有微信授权入口] --> API[既有dashboard和题单API]
  API --> S[既有日计划及选题服务]
  S --> DB
```

### 时序

```mermaid
sequenceDiagram
  participant U as 家长
  participant C as 维护CLI
  participant P as planning
  participant D as MySQL
  participant W as 微信页面
  U->>C: 批准本Spec修订及从今天开始
  C->>P: 固定清单、蓝图、原回执与摘要
  P->>D: Family→Child→目标Review持锁重验
  P->>D: 原子改日期、版本、队列、库存revision及无内容改期审计
  P->>D: 逐项断言，通过才commit
  C->>D: 独立连接核验126日期和保护摘要
  W->>D: 既有API重评provisional_empty并固定今日3项
  W-->>U: 今日复习内容与可用题目
```

### 状态机

```mermaid
stateDiagram-v2
  [*] --> proposed
  proposed --> approved: 家长批准具体修订
  approved --> preflighted: 同上海日且原状态/摘要匹配
  preflighted --> applied: 单事务成功
  preflighted --> rejected: 日期或事实漂移，零写入
  applied --> verified: 独立连接和微信读取通过
  applied --> verification_pending: 外部验证失败，保持真实已提交事实
  verification_pending --> verified: 只重试验证
  verified --> verified: 幂等重跑不再次移日
```

## 3. 数据、并发、失败与恢复合同

1. 只允许原manifest的family/child与verified回执中的126对knowledge/review，重验科目和家庭/孩子归属、准确数量和原蓝图逐项日期。每次查询有scope及固定上限，超出拒绝。不按显示名选孩子。
2. 执行基准日必须仍为2026-12-07（上海）；跨日重新制定并批准明确T0，不悄悄继续使用“今天”。原目录确认时间及旧回执保持不可变。
3. 执行前和事务持锁后重验零反馈、零进度、无手动安排、无新学习、无活动日计划项和题单/选题。若出现任何变化则停止批次并报告，不能覆盖家长操作、删除真实反馈或替换稳定非空计划。Family→Child→Review锁序与既有写入口一致；不得以关闭身份校验或伪造微信身份执行。
4. 只改due_date、queue_eligible_on、初次interval_days及state_version/updated_at，并写无孩子内容的固定幂等改期审计。interval按真实目录确认日与新首检日之差计算，保持合法下限1；stage/count/heat/lapse/last_reviewed/last_feedback及学习事实不变。不能用学习事件冒充改期。
5. 复用队列owner合同校验/重建当前孩子投影，库存revision在同事务失效。今日`provisional_empty`保留，由现有服务发现revision变化后重评；不直接改成非空状态、不在CLI写计划项、不调用内部会commit的方法伪造原子事务。未来若已有非空计划或旧端固定空计划则先回本Spec核对，不静默删计划。
6. 提交前核对126新due/queue、预算和跨租户保护摘要。提交失败完整回滚；提交后独立连接重验，失败如实记verification_pending，不重新移一天、不重跑原清理重建CLI。原02回执仍只证明原操作，后续日期变化必须追溯本次独立审计。
7. 提交前保留私有日期/版本前像及摘要，权限0600，不复制孩子内容到仓库。回退只能在新日期、版本、零反馈、无新预约及未执行计划的前提下经planning合同恢复旧日期/队列并失效缓存；若已有真实家长操作，停止自动回退并提交新的精确调整方案。不得用旧快照覆盖新事实。
8. 秘密从既有本地受控配置读取，不回显/写参数/要求用户粘贴。CLI错误只输出安全分类。题库worker正常备题允许继续；其内容状态不当作日期漂移，也不能把ready数量当成家长内容验收通过。failed/needs_confirmation保持真实状态，不自动造题图或称全部可用。

## 4. 实施范围、删除替换与交付

| 路径 | 动作及责任 |
| --- | --- |
| `apps/api/src/push_kids/planning/catalog_reschedule.py` | 批准后新增闭合日期调整/前置与幂等检查，不承担知识/媒体删除，不扩成公共服务 |
| `tools/reschedule_catalog_reviews.py` | 批准后新增prepare/dry-run/apply/verify入口，私有参数和安全回执，不承载业务SQL |
| `tests/integration/test_catalog_reschedule.py`、`test_catalog_reschedule_mysql.py`、`test_catalog_reschedule_cli.py` | 验证真实服务事务、MySQL投影触发器/锁、CLI保护漂移与失败恢复；CLI测试细化既定TP-03/07，无行为范围扩大 |
| 本Spec、新EVD、`specs/README.md` | 当前只登记调查和待批准方案，执行后记录实际阶段及归档 |
| Feature001/014、Behavior Catalog、Architecture、部署维护记录 | 执行后用验证事实替换当前12月8日启动的正文，保留旧02历史执行证据及链接 |

替换的是本批126份尚未执行的首次日期；保留原固定顺序及政策，不新增并行日常算法。现有服务、公开API、客户端和Schema不变；本次维护CLI运行成功仅证明对应生产维护交付，不能称新runtime已部署。若实际需要新增运行时行为，则重新审批并执行既有发布门禁。

## 5. 验收和必需验证

| ID | 验收及方法 | 当前结果 |
| --- | --- | --- |
| TP-01 | 只读现状：126原due匹配原蓝图、零反馈、今日空计划；本地新表126唯一覆盖、42日各3项、今日3项、全批提前1天 | PASS，原/新126日期逐项核对 |
| TP-02 | 新行为诚实Red→Green：日期从12月8日改12月7日且旧初始化合同不变；后续间隔由原政策产生，不增加历史债务 | PASS，真实complete沿原政策+3天，普通曲线未改 |
| TP-03 | SQLite与真实隔离MySQL：同scope事务/触发器、队列零漂移、兄弟孩子/他家庭逐字段保持、非法ID/数量/日期拒绝、事务中注入异常回滚 | PASS，SQLite20、CLI3、真实MySQL3项，无skip |
| TP-04 | 并发家长反馈/新学习/预约/题单或非空计划拒绝覆盖；幂等仅复验；跨上海日拒绝；回退版本漂移拒绝 | PASS，含真实MySQL预存RR快照后等待锁重读，以及生产already_applied |
| TP-05 | 原生微信同授权路径刷新dashboard及题单：今日三项、15分钟且≤30，126库存保持；明日预览遵循现有政策；失败/待确认材料如实显示 | 原生390×844实际API/页面controller数据和3题PASS；截图/真机NOT_RUN，完整题目内容仍PARTIAL |
| TP-06 | 定向ruff/mypy、架构及现有目录初始化/空日/题单/复习政策回归；固定完整任务快照独立只读R2评审 | PASS，原回归55项，架构201模块；snapshot02复评APPROVE。联合mypy旧helper缺陷单列EVD，CLI限定入口检查通过 |
| TP-07 | 生产单事务写前/后逐项核验及独立连接复验、无变化重跑；保护学习时间、媒体、反馈和其他scope；私有前像可定位 | PASS，dry-run回滚、apply、独立verify及重复apply，71表保护摘要匹配 |

执行顺序：批准→定向Red/Baseline→最小实现及隔离SQLite/MySQL→固定快照独立review及修正→生产dry-run/漂移校验→限定apply→独立连接和真实微信复验→文档收尾。未运行点保留NOT_RUN，不用旧02证据冒充此次通过。

## 6. 当前状态与收尾条件

2026-12-07 16:21上海时间，限定维护已提交并独立复验。126份首检日期整体提前1天，T0=12月7日、末批2027年1月23日，projection_drift=0，学习事实与71表保护摘要保持。原02回执未改；新增126份独立改期审计。真实微信dashboard/题单/明日预览均200，今日计划3项/15分钟、题单3题succeeded，原生页面controller显示3项/15分钟；明日预览6项包含今天尚未反馈的3项和下一批3项，并非已复习。生产重复apply返回already_applied，未重复移动日期。

本次交付物为维护代码执行及生产数据调整，没有新runtime/Schema/客户端或微信发布阶段变更。依据GOV-002设DONE并迁移completed；原02保持历史DONE。Feature001/014、Behavior、Architecture、UI数据说明、测试策略、部署维护和索引按实际结果同步，代码与当前事实核对无冲突。调查脚本、逐日表、前像和原生详细数据留私有产物；[脱敏回执](../evidence/review-start-today-20261207/production-verified.json)与[EVD](../evidence/EVD-20261207-REVIEW-START-TODAY.md)可追溯。

截图API明确unimplemented，CUA选中的是旧probe窗口且随后noWindowsAvailable，未将旧页面截图当作本次目标证据。真实运行态的390×844节点几何及已刷新的controller数据已保存。目标窗口截图、真机、完整126项题目内容仍NOT_RUN/PARTIAL；这些缺项不改写为通过，不阻止已交付开发DONE。
