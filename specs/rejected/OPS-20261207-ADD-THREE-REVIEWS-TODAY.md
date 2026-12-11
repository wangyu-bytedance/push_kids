# FEAT-001 / FEAT-014 — 指定孩子今天补入三条复习

- Status: CANCELLED
- Spec revision: ADD-THREE-TODAY-SPEC-01
- Architecture revision: ADD-THREE-TODAY-ARCH-01
- Risk: R2（生产复习日期及已固定非空日计划的限定调整）。
- Created / updated: 2026-12-07 Asia/Shanghai。
- Owner / Implementer / Verifier / Feature merge owner: 主会话；实施后独立reviewer。
- User intent: 本聊天“帮我提前几条放在今天，我来review”。
- Approval: 产品负责人（用户），2026-12-07，本聊天在明确三条、保留原completed项、追加15分钟及“批准今日追加Spec01”的具体请求后回复“确认”；唯一对应本ADD-THREE-TODAY-SPEC-01 / ARCH-01，实施前记录批准。仅授权此封闭范围，不授权其他改期、前端或公开API变更。
- Feature baselines: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md) FEAT-STATE-20261207-REUSE-DETAILS-02；[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md) FEAT-014-CURRENT-20261207-REUSE-DETAILS-02。相关BHV-005/006/032/034/047。
- Related: [保留旧前端/旧接口](../completed/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS.md)、[早前整批今日启动](../completed/OPS-20261207-REVIEW-PLAN-START-TODAY.md)。后者不授权覆盖已完成的固定计划，也不适用于当前124材料子集。
- Frontend impact / engineering impact: no / no；旧页面新增业务数据，代码、字段语义、六主题/FEC/DREV和上传阶段不变。新设计及视口导出N/A，已有微信页面读取须独立核验。

## 1. 当前事实和精确目标

生产显式READ ONLY核对（上海日2026-12-07）：今日固定计划实际只有1条、5分钟，状态complete；30分钟预算。不能借早先3条/15分钟的历史采样作为当前事实，也不能清空重建今日计划。

推荐补入3条：语文、数学、英语各1条，均有ready材料及可读题目，无手动预约；原到期日分别为12月8日、9日、8日。精确知识/复习身份与版本在仓库外本聊天no-frontend/today-candidates.private.json中，文件0600，SHA256 `ebe8187a5a79b0eda7cebd553ad5067b27c8f1d16b598e740dd30fe25f293633`；具体名称已在聊天展示，不复制儿童身份和内容到仓库。候选公开汇总见[只读调查](../evidence/add-three-today-20261207/discovery.json)。

目标：只把这3条提前到2026-12-07并追加为今日pending项，每条约5分钟，共追加15分钟；保留已有completed项及全部真实反馈，今天总量约20分钟、不超过30分钟。供家长通过旧复习卡和“查看题目”入口核验内容；不自动记录已复习、掌握或正式学习。

事实限制：现有ScheduleReviewRequest仅支持tomorrow/day_after，base_day必须是真实今天；今日fixed_due不会因inventory变动自动补条目。仅修改due_date不能让固定计划自动追加。禁止伪造base_day或反馈、重跑整批126项改期、重置已完成计划。

## 2. 推荐设计、替代方案与边界

推荐在planning owner内新增闭合的三条一次性维护合同，CLI仅编排私有封套/事务/回执，复用现有队列投影、库存失效和计划估时合同。无公开API、Schema、设置或客户端修改，不改普通排期/提前复习政策。

| 方案 | 取舍 |
| --- | --- |
| 推荐：限定三条改期并追加原计划 | 保留真实completed项、稳定已选题；一次事务保证日期/计划一致，需要本次R2批准及维护验证 |
| 只改三条due_date | fixed_due计划不会自动补入，不能达到可见目标，不采用 |
| 现有接口伪造昨天/重置今日固定计划 | 绕过日期规则或覆盖真实反馈，不采用 |
| 新增通用“加入今天”API/前端按钮 | 长期产品扩展，超出本次；deferred |

扩展点closed：只有私有封套绑定的孩子、这3份Review和2026-12-07。跨日、目标被用户修改、原计划或题目选择漂移时必须拒绝并重新准备；不自动换选目标或改成次日。ADR N/A，无长期边界/依赖或公开协议变化，具体一次性设计由本Spec记录。

## 3. 调用图、架构、顺序与状态

```mermaid
flowchart LR
  P[家长批准固定三条] --> C[维护CLI/私有封套]
  C --> O[planning三条今日维护合同]
  O --> Q[已有queue/库存/估时合同]
  O --> DB[(限定家庭孩子/MySQL事务)]
  W[旧微信今日卡/题目入口] --> S[原dashboard/题单服务]
  S --> DB
```

```mermaid
sequenceDiagram
  actor U as 家长
  participant C as 维护工具
  participant P as planning
  participant D as MySQL
  U->>C: 批准Spec01/Architecture01及固定三条
  C->>D: 只读prepare/私有前像与保护摘要
  C->>P: dry-run三条合同
  P->>D: 持锁核对三条、原计划与保护摘要，完整执行后rollback
  C->>P: 独立评审通过后apply
  P->>D: 同事务改三条日期/队列并追加pending计划项
  C->>D: 新连接独立复验、幂等
  U->>D: 原微信今日入口刷新/读取题目
```

```mermaid
stateDiagram-v2
  [*] --> Proposed
  Proposed --> Approved: 明确批准本修订
  Approved --> Prepared: 同日且范围/前像满足
  Prepared --> DryRun: 完整执行后回滚
  DryRun --> Reviewed: 独立reviewer通过
  Reviewed --> Applied: 原子提交
  Applied --> Verified: 新连接逐项核验
  Applied --> VerificationPending: 外部验证未完成
  VerificationPending --> Verified: 只重试验证
  Prepared --> Rejected: 任何前像/日期/范围漂移
  Verified --> Verified: 同封套幂等，不重复追加
```

## 4. 数据合同、不变量及失败处理

1. Family→Child→目标Review→今日plan/plan items持锁，current-read重验家庭/孩子活动且未删除、三科目有效、目标knowledge正常、材料ready且题目可读、无新预约/反馈/未来固定计划占用。不能覆盖并发的家长操作。
2. private prepare固定原计划及所有原条目/反馈/今日题单选择、目标日期/版本/队列前像与全库保护摘要。现有complete项保持逐字段相同。若当前计划不是已核对的fixed_due、存在冲突/预算不符或时间跨日，则零写入拒绝。
3. 只调整三条due_date、queue_eligible_on、按既有首次复习合同计算的interval_days及state_version/updated_at；step、review_count、heat、lapse、last_reviewed/feedback保持。无学习记录、确认或复习反馈写入。
4. 在同一原计划后追加3个唯一pending项，ordinal递增、selection_kind=due（父母明确将日期移到今天，不伪装自动early）；selected_review_version与新版本一致。按现有owner更新计划预算统计/状态，保留所有旧条目与已选题，不能删除/替换原计划。
5. 新增无儿童正文的幂等操作回执/日期变动审计，复用现有存储合同，禁止增加Schema。相同封套重跑只返回already_applied；提交失败完整回滚。复用库存revision失效、queue投影校验，所有读取/列表有界，目标3条硬上限，孩子库存cap124。
6. 今日题单沿原服务填充空位/既有稳定选题，不清空题单或旧picks；若原服务不能接受该状态，则停止扩展并回Spec，不能直写其他domain表来强迫成功。
7. 私有前像0600保留；无后续反馈/改期时可经同owner合同撤销新增计划项并恢复目标日期/队列，保留原completed项。已有家长操作则停止自动回退，给出新的精确方案。不得删真实反馈。
8. 凭据只从现有批准配置读取，日志/仓库仅存脱敏范围/数量/哈希。执行前按deploy数据库playbook核验Schema/触发器与适用门禁；无runtime部署或小程序上传要求。

## 5. 预计文件与验证点

| 文件 | 作用 |
| --- | --- |
| planning/catalog_today_arrangement.py | 闭合三条维护，planning拥有日期/计划/投影/事务合同，不修改整批reschedule服务 |
| tools/arrange_catalog_reviews_today.py | prepare/dry-run/apply/verify/受限rollback编排，私有封套与脱敏结果 |
| 定向SQLite/MySQL集成测试 | 真实边界/回滚/幂等/并发及已完成项保护 |
| Feature001/014、Behavior、Architecture、UI数据状态、Spec索引、数据库执行EVD | 仅将真实交付结果合并，未做的微信/真机不记PASS |

| TP | 必需可失败验证 |
| --- | --- |
| A-01 精确追加 | 1条complete保持+3条pending/15分钟，约20/30分钟；3科目及题目可读，ordinal/版本/统计一致 |
| A-02 拒绝保护 | 跨家庭/孩子、失效/改名/修改、已反馈/预约/未来计划、跨日/超预算/原计划漂移均拒绝且业务表无写 |
| A-03 原子/幂等/回退 | 干跑完整回滚、故障中断回滚、重复apply不新增、后续真实反馈后不得自动rollback；原completed/旧反馈/题单picks及其他家庭摘要保持 |
| A-04 双库/并发/有界 | SQLite及隔离MySQL5.7验证锁等待后current-read、唯一约束、queue投影/库存失效、固定上限与响应预算 |
| A-05 质量/评审 | Ruff/format、mypy定向、architecture、相邻planning/题单测试；固定完整快照新上下文R2只读评审后才生产apply |
| A-06 生产交付 | 生产prepare/dry-run/apply及独立新连接逐项验证/幂等；旧dashboard/题单读取及用户真机review分开记录，缺项不追认PASS |

先写A-01行为测试观察新合同缺失的诚实Red，按获批设计最小实现。已有本地实现及定向验证，尚无生产提交。只有精确三条维护实际交付后才DONE/completed；验收单独保留。

## 6. 当前结果与恢复条件

只读发现与候选准备已完成，生产writes0。首次两次诊断因读取不存在的override.id属性失败，均为READ ONLY事务、无写入；按实际模型主键修正后得到上方当前状态，不作为行为Red。

批准已收到并在编码前记录。本地闭合维护合同、CLI及测试已实现；生产prepare与完整dry-run后回滚成功，提交0次。执行未赶在限定日内完成，生产上海日已跨至12月8日，旧封套禁止继续apply。另一次旧封套dry-run先命中protected_drift，database_committed=false；该次不能冒称已经运行到day_changed门禁。

随后生产只读查询为3条complete、15分钟，不能继续引用12月7日的1条/5分钟作为当前前像。恢复须重新明确日期、三条候选和保留的计划项，取得新修订批准；不得自动改DAY或重建原计划。[Spec02替代方案](../completed/OPS-20261208-ADD-THREE-REVIEWS-TODAY.md)已获用户明确批准并独立交付，本Spec01的零提交/过期事实不变。

本修订从未交付，限定日已过且由用户明确批准的新Spec02替代执行，因此CANCELLED并归档rejected，原批准历史保留，不追认DONE。旧定向65PASS、隔离MySQL13PASS的版本限制及默认全量失败见[历史执行证据](../evidence/EVD-20261207-ADD-THREE-TODAY.md)。本Spec01没有生产apply或独立R2通过结论，旧微信/真机NOT_RUN；Spec02的交付及评审不追认此旧日期范围。
