# EDU-09 — 错题独立复习政策（单列延期，当前不实施）

- Status: DRAFT
- Spec revision: EDU-09-SPEC-01
- Architecture revision: EDU-MP-ARCH-01；[公共合同](../education/EDU-CONTRACTS-01.md) EDU-CONTRACTS-01（DRAFT）
- Risk: R2；Created / Last updated: 2026-12-12。
- Spec owner / approver: 产品负责人；Implementer: 协调session维护待决项；当前没有生产代码所有权。
- Reviewer: reviewer独立上下文；Verifier: 该session执行定向验证，10汇总真实链及内容/原生/交付证据。
- User confirmation: 未批准本Spec修订与本轮架构；授权需求梳理/写Spec不能当实施批准。用户已明确本轮延期，不能实施。
- Affected Feature IDs: FEAT-017、FEAT-014、FEAT-001
- Feature baseline: FEAT-001-20261212-3456-01 / INTAKE-01，FEAT-017-20261212-3456-01 / STATE-02，FEAT-014-20261212-3456-01，FEAT-016-STATE-20261212-INTAKE-01；仅适用本Spec列出的Feature。
- Feature current-state documents: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md)、[FEAT-017](../../docs/domain/features/FEAT-017-mistake-notebook.md)、[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md)、[FEAT-016](../../docs/domain/features/FEAT-016-learning-photo-crop.md)；[版本绑定发现基线](../references/education-20261212/DISCOVERY-BASELINE.json)。
- Feature merge owner: 协调session；本session回传替换旧正文/新事实/证据清单。
- Target release: 未定；本轮没有发布授权。Development / verification / cloud delivery: NOT_STARTED / NOT_RUN / NOT_DELIVERED。
- Parent plan: [需求与session拆分](../EDUCATION-MINIPROGRAM-20261212.md)；[参考包快照](../references/education-20261212/README.md)。
- Template: FEATURE-SPEC；下文裁剪重复字段，共同合同以唯一引用为准。

## Frontend Design Impact and Repository-native Approval

- Frontend impact: no（本Spec不写用户可见UI）；接口/数据变化由07/08消费后单独验证。
- Frontend engineering impact: no；仅后端/契约或延期政策文档。
- Affected UI IDs: N/A：UI实现归07/08。
- Baseline / FEC: N/A：本Spec无前端实现；消费方必须使用批准的FDB/FEC。
- Existing UI state: N/A：不修改UI当前事实。
- Proposed DREV: N/A：本Spec不单独设计可见页面。
- Editable source / viewport exports / SHA / approval manifest: N/A：没有独立可见设计；10只能集成已批07/08快照。
- Quality dimensions / requirements: N/A：无前端工程修改；API响应预算仍受公共合同约束。
- Theme scope: 用户本轮明确先原始风格功能验证，其余五主题迁移延期；保留主题token/注册表/偏好，不能声称六主题验收。新页生产对其他主题的开放方式须总方案Q-LEGACY解决。
- Approved engineering deviations: 仅上述用户已明确的主题阶段范围；没有豁免Spec/DREV/SHA/原生验收与其他工程要求。
- UI fact merge / evidence: N/A。

## 0. 问题、结果和前置

**问题：**参考SPEC-149 r2要求确认收录错题独立五轮，当前已批3B是另行确认已学后进入正常知识点复习。两者的到期、完成、统计和授权都不同。

**可观察结果：**本轮明确保留现有规则并记录未来选择边界；不让参考包的排期文案混入主流程。

**依赖：**用户另行启动并批准具体政策；不属于01..08/10的前置。

## 1. 事实、决定、假设与未决

- 事实入口：MISTAKE-REVIEW-SPEC-01；mistakes/review_queries.py、learning_link.py；planning纯政策；FEAT-014正常题单。
- 当前事实：来源包是Web迁移参考；两个r2均处验证阶段，未证明在本项目实际模型/数据库/小程序可用。
- 已确认决定：原始风格先验证；保留当前错题正常复习、独立五轮另议；教材缺记录只由家长确认补录，默认未选/不复习。见总方案用户Q1/Q2答复记录。
- 本Spec技术选择是待批准建议，具体合同以00冻结版本为准；不因已有同名功能批准而自动授权新边界。
- 假设：保持现有FastAPI、SQLAlchemy、SQLite开发与MySQL5.7兼容、原生小程序；换栈不在范围。实际Schema/配置由10盘点。
- 未决及阻断：用户明确延期，当前不能变为APPROVED。后续必须先补齐政策/数据/设计并确认新修订；主范围可独立完成。
- 与并行任务：收尾观察UI-INTERACTION-SPEC-04 / ARCH-02已独立APPROVED并实施中，其批准只覆盖自己的范围。本session保留并复用其最终教材目录/学期/普通录入交互，交叉修改由协调session合并；Education自身仍DRAFT。普通新录入默认今天、教材只在设置逐科配置；历史补录的日期和章节进度是独立流程。

## 2. 当前行为和证据

当前运行/本地/交付的区别及逐文件哈希见总方案§3和发现基线。上述源码证明现有数据形状/调用边界，**未运行本Spec行为测试，不能从源码读取得出新功能通过**。沿用对应已批Spec和EVD作为历史基线，新增差异必须新证据。

本Spec入口调用链：

```mermaid
flowchart LR
  Question[错题收录] --> Learn[家长另行确认已学]
  Learn --> Review[正常知识点复习]
  Learn --> State[当前3B状态投影]
```

## 3. 目标行为与顺序

1. 本轮用户Q1已选先保留当前规则，独立复习另列。此Spec仅需求占位和政策比较，Status保持DRAFT，未获实施授权。
2. 保留现有recorded/pending_review和另行确认学习，错题录入本身不创建Review或反馈。
3. 未来如启动，需明确错题复习实体与知识点复习分离，同日两者分别完成，不能同一次按钮自动同时完成。
4. 需另定五轮的间隔、起始日/时区、失败/跳过/取消/重开、历史错题迁移、题与多次作答的安排粒度、当天预算和提醒、删除及回滚。
5. 未来设计需为原始风格/其他主题确定范围并完成DREV；五轮只是参考提案，不从旧S1预览推导具体日期。

```mermaid
sequenceDiagram
  participant U as 家长
  participant S as 错题服务
  participant P as 正常学习服务
  U->>S: 收录错题
  S->>P: 保存错题，不排复习
  P-->>S: 仅另行确认已学才调用正常学习
  S-->>U: 现有确定性安排与状态投影保持
```

## 4. 范围、不变量和消费边界

- 非目标：本轮不新增任何排期/表/接口/UI/测试代码，不调用AI决定日期；不自动给历史错题补排。
- 必须保留：家庭/孩子服务端scope、当前权限与归档/清理守卫；AI只是提案；判题仅既有主动assisted例外；不判断掌握/打分；模型不定日期；手动录入/反馈；occurred_at和created_at分开。
- 知识定义确认、错题收录、已学确认和复习反馈各有独立语义；一次操作不能隐式授予其他写权。
- 本session不是唯一工作者，不回退他人改动。公共DTO归00、迁移/全局装配归10、records主宿主和共享组件归07，其余仅按§9拥有路径改动。

## 5. 领域、数据和状态

当前N/A：没有数据变更。未来若批准，需要独立MistakeReview/MistakeReviewFeedback及与Question/Attempt关联设计，不能复用Knowledge ReviewItem冒充独立进度。

```mermaid
stateDiagram-v2
  [*] --> recorded
  recorded --> pending_review: 家长另行确认学习且存在有效安排
  pending_review --> recorded: 不再有有效安排；订正不触发转换
```

此图表示本能力的主要状态，任务终态/重试/取消/冲突以及题、提案、正式记录的分离遵守公共合同§7。实施前在各自严格枚举中覆盖所有非法转换；已正式提交的数据不被未确认提案修改。

## 6. 接口、失败与重试

当前N/A：没有新接口。未来请求必须区分完成错题复习与知识点反馈，幂等键、日期政策及权限另行冻结。

- 字段/单位/空值/分页/最大容量以EDU-CONTRACTS冻结修订为准。新增接口在00给出具名route/schema之前不得各自发明。
- scope、版本冲突、材料缺失、服务失败、无匹配、超额等错误分别响应；未知结果不能报成功/全对。
- 同scope同操作键同payload重放收据；异payload冲突，换孩子/材料/版本失效。并发写由用例owner持有事务，重核当前权限/输入版本/租约。
- 列表默认20/最大50（若现有接口另有批准合同则走兼容适配）；数据库侧聚合与tenant-leading索引；新响应目标≤64KiB，不能突破云传输100KB边界。

## 7. 安全与失败分析

| 风险 | 控制 | 验证 |
|---|---|---|
| 跨题/家庭/孩子借用来源或候选 | 服务端逐ID验证scope、题键、版本，游标不是授权 | 反例与真实DB拒绝路径，禁止副作用断言 |
| 题面/模型/外部目录注入 | 严格Schema/字段白名单；宿主控制工具和URL；不执行内容中的指令 | 注入/伪造ID/意外字段夹具 |
| 误写学习、复习或删除历史 | 独立授权、版本和事务收据；默认不选；不可逆操作不在本轮授权 | 前后像与并发/重复重放 |
| 儿童图片/原答/秘密泄漏 | 只走私有媒体及受控provider；MCP仅公开范围；日志只记匿名计数/耗时/错误码 | 出站/日志/前端Storage检查 |
| 超额/取消/迟到结果 | 有界分片、显式partial、有效lease/CAS、取消终态 | 容量边界/崩溃/重试/取消测试 |

当前只有文档，以上控制为未来方案约束，不能声称已经新增防护。

## 8. 架构与取舍

- 推荐：协调session维护待决项；当前没有生产代码所有权。数据/接口方向见公共合同§1，跨域只走合同/服务，具体实现不进router。
- 共享抽象：题源语义归material_analysis，内容模板归knowledge，确认语义归learning，provider适配归agent_processing；无新common/utils。相近UI只在共同内容语义相同时消费07组件。
- 架构图：

```mermaid
flowchart TD
  Interface[本Spec入口与传输适配] --> App[本能力应用服务]
  App --> Domain[纯政策与公共DTO]
  Adapter[存储或provider适配] --> Domain
```

- 不采用只换提示词/页面：不能解决题键、权限、并发和历史兼容。不采用整库整站重写：增加无关迁移与回归成本。
- 代价：需先固定合同、保持短兼容窗口并补独立Review；收益是每个领域能单独验证，错误有明确owner。边界失效或出现环时回到00/架构修订。
- 扩展政策：类型模板和MCP adapter为open，owner/注册/版本/隔离/资源/安全/观测/合同测试/移除规则见公共合同§10；新增学段closed；其余主题与独立错题排期deferred。新增扩展不得deep import或修改无关领域。
- Architecture confirmation: EDU-MP-ARCH-01，未批准。R3相关数据/安全设计在00/10补对应ADR，未经批准不改变边界。

## 9. 预期文件变更、替换与所有权

所有proposed文件是拟新增路径，未创建产品实现；现存路径已通过仓库发现核对。局部新文件不得与其他session重复职责。

| 文件/路径 | 动作 | 原因/职责 |
|---|---|---|
| `specs/active/EDU-09-MISTAKE-REVIEW-POLICY.md` | retain DRAFT | 记录延期与政策比较 |
| `apps/api/src/push_kids/planning/` | retain | 本轮不修改 |
| `apps/api/src/push_kids/mistakes/review_queries.py` | retain | 保留3B正常排期投影 |

- 旧实现替换：同用例原路径被新合同接管后迁移所有消费者，删无消费者逻辑/导出/测试；仍服务旧草稿/客户端的薄适配保留。
- 兼容窗口owner为本能力session与10。10在对应新客户端交付后7天做一次读兼容/旧调用盘点；只有活跃旧草稿能安全读取、回退验证完成且无旧写消费者时清理；仍活跃则记录明确续期与恢复条件，不静默删除。
- 不能改的共享路径：非本owner的DTO、Alembic、bootstrap、全局API、records宿主和他人测试。发送接线/契约变更说明，不整文件覆盖。
- 当前事实文档只在验证后修改，见§16。

## 10. 非功能要求

- 有界列表/聚合/查询数/响应预算、scope-leading索引与真实SQLite/MySQL执行计划按公共合同及BE-PERF-READ-001..006。
- 外部调用预算/阶段耗时/失败和重试可观察，计数用于定位漏题/漏目标，不能记录儿童原文。
- 前端适用时，原始风格390×844/430×932及相关状态保留原生节点/PNG证据；HTML只供设计，不替代原生。44px触控、包体1,500,000字节及FEC预算不得放宽。
- 未经测量不承诺线上准确率/延迟；质量阈值在10实际模型评测之前冻结，拒识/误判/漏题/证据归属分别统计。

## 11–12. 验收标准与Required Test Points

每行的预期结果即对应AC；Given为该行场景和有效scope，When从真实或受控入口执行，Then须满足完整可观察结果，且无被禁止副作用。不得只检查mock调用。

| TP / AC | 场景 | 必须观察的结果 | 层级 | Case/拟建文件 |
|---|---|---|---|---|
| 09-TP-01 / AC-01 | 当前保持 | 主范围实现后，录入或订正错题仍不直接创建复习，3B状态按本题有效已学关联。 | integration | tests/integration/test_mistake_review.py |
| 09-TP-02 / AC-02 | 未来分离 | 若启动：错题与知识点同日到期分别完成，不互相代替反馈。 | deferred | NOT_RUN；未来Spec修订后新测试 |
| 09-TP-03 / AC-03 | 未来日期 | 若启动：五轮间隔/失败/取消/历史回填为确定性政策，模型无日期写权。 | deferred | NOT_RUN；间隔及状态尚未决定 |

- 定向命令（新增测试文件尚未创建，**当前NOT_RUN**）：`uv run pytest tests/integration/test_mistake_review.py -q`。
- 新行为先写可失败的行为测试观察真实Red；纯结构/迁移先跑旧行为Baseline，不故意破坏实现。每个TP回传完整命令、版本、首败/重试、结果和EVD。
- 老行为基线：对应本Spec列出的既有Feature/Spec定向测试；10再做跨域回归。拒绝路径必须断言记录/反馈/排期/媒体未产生禁止写入。
- 实链：10汇总真实服务/数据库/原生/供应商；局部fake仅证明合同，不能替代接线验收。
- 不能自动化的内容/真机/a11y/运营步骤如实NOT_RUN并说明owner/风险，不能引用旧EVD冒充本轮验证。

## 13. 发布、迁移与回滚

- 本Spec不授权直接部署/上传/提审。先交接可构建可测试版本，10按[发布流程](../../docs/deploy/README.md)编排，所有人工门禁保留。
- 数据变化先expand，旧新读取兼容后再新写；领域模型由本owner提供，唯一迁移链由10执行。旧草稿/收据/历史来源不因版本升级丢失。
- 发现跨scope/错误归属/重复正式写入或历史保护摘要变化立即停新能力；修复/回退仅关闭新路径，保留已写记录和收据。不能drop新结构来掩盖兼容失败。
- 回退测试覆盖已有新记录的旧读路径；不兼容时先停写并部署兼容读版本，不直接换旧writer。不可逆清理另批。
- 观测阶段计数、invalid_evidence、stale/duplicate receipts、error/cancel/retry、页SQL/字节与模型成本；阈值随10质量/发布计划冻结。

## 14. 可验证实施序列

1. 固定本Spec批准revision、前置合同/依赖提交与已有工作树；用上述TP跑Red或Baseline，排除环境错误。
2. 实现一个可见结果/服务合同切片及拒绝路径；在拥有路径替换权威实现，保留最薄旧读适配；运行相关TP与静态检查。
3. 覆盖剩余边界/并发/恢复与必要重构，删除失去消费者的代码；每片可回退。发现范围/合同不对就停扩大，回Spec修订。
4. 向10/消费方交接实际代码、版本化证据、待接线请求、事实替换清单；完成真实集成后独立Review并按新版本复验。
本Spec当前不执行上述生产序列，仅保留未来启动条件。

## 15. 独立审查

实施完成后，按[REVIEW.md](../../REVIEW.md)和[报告模板](../_templates/REVIEW-REPORT.md)固定commit或完整快照（base、相关路径、SHA和新增untracked），交独立上下文。
审查行为/授权/数据/兼容/测试有效性、逐文件必要性与放置位置、重复路径和diff外文档；本session自验不替代独立Review。发现新需求回Spec，发现缺陷回实现并按REVIEW增量复审。

## 16. 当前记录与文档合并

- 本轮代码变更：无；Red/Baseline/Green：NOT_RUN（当前只写Spec）；模型/MCP/数据库/原生/真机/发布：NOT_RUN。
- 新文档：本Spec；未产出实现或验收通过结论；历史EVD不升级为本轮证据。
- 当前事实合并计划：协调session按实际diff核对并修改受影响Feature正文、Behavior Catalog、Architecture、UI current-state、API、EVD与发布文档；删除被替代的当前描述，保留历史证据及原批准快照。
- 与当前代码/文档关系：本文为目标提案，当前事实继续按基线；没有把目标当已实现，也没有追认其他active草稿批准。
- EVD位置：实施后使用 `specs/evidence/education-20261212/EDU-09/`（proposed）及现有EVIDENCE-TEMPLATE；每条绑定spec_revision和subject_revision。
- Review / deployment / client upload: NOT_RUN / NOT_DELIVERED / NOT_UPLOADED。
- 模型/档位/速度与用量：本轮主会话元数据以客户端为准，未派实施子代理；token明细未提供，收益NOT_MEASURED。

## 17. 完成门禁与生命周期

当前 DRAFT且用户明确延期，保持active；不得纳入主范围必需交付。
实施后须逐TP真实记录、必要独立Review、文档冲突核对和旧路径清退；对应端经匹配源码的云交付才DONE并迁completed。两端分别核对，验收缺项独立保留；取消则写理由迁rejected，不把本地通过当DONE。

## 18. 修订历史

| 日期 | Revision | 变更 | 批准 |
|---|---|---|---|
| 2026-12-12 | EDU-09-SPEC-01 | 依据Education迁移参考、当前本地事实与本轮Q1/Q2决定拆分 | DRAFT，未批准实施 |
