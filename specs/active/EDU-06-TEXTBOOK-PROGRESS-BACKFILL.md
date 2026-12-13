# EDU-06 — 教材进度提案与此前知识的家长确认补录

- Status: APPROVED
- Spec revision: EDU-06-SPEC-02
- Revision 02：按用户新增真实图片/PDF/历史材料要求，增补[核心Skill测试合同 EDU-CORE-TEST-01](../education/EDU-CORE-SKILL-TEST-PLAN-01.md)。素材登记已执行，完整金标待复核、模型效果与原生NOT_RUN；当前研发批准包含本测试门槛，生产实施仍受下面就绪前置约束。
- Architecture revision: EDU-MP-ARCH-01，ADR-EDU-00-02 / 03。[冻结合同 02](../education/EDU-CONTRACTS-01.md)与[03 增量](../evidence/education-20261212/EDU-00/FROZEN-03.md)共同生效。
- Risk: R3；Created / Last updated: 2026-12-12。
- Spec owner / approver: 产品负责人；Implementer: 06教材进度session；新curriculum_progress领域；只调用03目录port与04学习公共命令，不写其他域表。
- Reviewer: critical_reviewer独立上下文；Verifier: 该session执行定向验证，10汇总真实链及内容/原生/交付证据。
- User confirmation: 用户于2026-12-12明确要求“你可以在codex中创建这些spec 的 session 并且并发研发吗？使用6.3 Astar high”，批准当前具名修订及EDU-MP-ARCH-01的主范围研发；[授权与就绪边界](../education/EDU-SESSION-EXECUTION-20261212.md)。不授权未来Spec修订、未冻结合同、新DREV或发布。
- Implementation readiness: LOCAL_PARTIAL。2026-12-12 用户在主会话批准集中包，另明确“批准上述03修订及对应接线，继续实施”。[执行记录](../education/EDU-SESSION-EXECUTION-20261212.md)覆盖 03-TP-02 排除选择。真实整册来源与正式补偿未获准开放。
- Affected Feature IDs: FEAT-001、FEAT-014。按 10-TP-03 同步核对 [FEAT-006](../../docs/domain/features/FEAT-006-data-cleanup-and-family-reset.md) 的既有整档案与整户清理兼容性，基线 FEAT-006-20261212-3456-01。
- Feature baseline: FEAT-001-20261212-3456-01 / INTAKE-01，FEAT-017-20261212-3456-01 / STATE-02，FEAT-014-20261212-3456-01，FEAT-016-STATE-20261212-INTAKE-01；仅适用本Spec列出的Feature。
- Feature current-state documents: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md)、[FEAT-017](../../docs/domain/features/FEAT-017-mistake-notebook.md)、[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md)、[FEAT-016](../../docs/domain/features/FEAT-016-learning-photo-crop.md)；[版本绑定发现基线](../references/education-20261212/DISCOVERY-BASELINE.json)。
- Feature merge owner: 协调session；本session回传替换旧正文/新事实/证据清单。
- Target release: 未定。本轮无发布授权。Development / verification / cloud delivery: LOCAL_PARTIAL / 合成目录与隔离 SQLite 定向验证 / NOT_DELIVERED。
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

**问题：**上传记录不等于学习全貌。可定位的最远章节不能证明此前全学；AI补充也不能当教材目录或覆盖。

**可观察结果：**按每科教材建议学习进度，家长可调整，看到此前已核章节没有记录的项目并选择补录。日期和是否加入复习明确可选，默认无写入。

**依赖：**00、03可靠公开目录port、04补录公共命令。已确认产品规则见总方案Q2。

## 1. 事实、决定、假设与未决

- 事实入口：children/curriculum_preferences.py、curriculum_models.py；agent_processing/textbook_chapter.py冻结匹配；learning已有Occurrence与历史回填政策。完整补录闭环尚未在本轮发现中证明已有。
- 当前事实：来源包是Web迁移参考；两个r2均处验证阶段，未证明在本项目实际模型/数据库/小程序可用。
- 已确认决定：原始风格先验证；保留当前错题正常复习、独立五轮另议；教材缺记录只由家长确认补录，默认未选/不复习。见总方案用户Q1/Q2答复记录。
- 本Spec当前具名修订主范围已获上述用户研发批准，具体合同仍以00另行完成并获批的冻结版本为准；新增边界或范围变化须新修订，不追认未给出的细节。
- 假设：保持现有FastAPI、SQLAlchemy、SQLite开发与MySQL5.7兼容、原生小程序；换栈不在范围。实际Schema/配置由10盘点。
- 03 已提供公开目录端口，未注入可核整册时返回 lookup_unavailable。04 覆盖查询与补录命令已用合成资料联测。真实来源、覆盖时钟全写入方与已写补偿仍有限制，见 §16。
- UI04 / UI05 的设置、普通录入与本域分开。07 交互设计按其批准版本实施。本域仅实现后端，普通新录入日期和设置页教材配置保持现状。

## 2. 当前行为和证据

当前运行/本地/交付的区别及逐文件哈希见总方案§3和发现基线。新增本地证据见[实施记录](../evidence/education-20261212/EDU-06/EVD-06-IMPLEMENTATION-02.md)。未验证线上与原生行为。

本Spec入口调用链：

```mermaid
flowchart LR
  Progress[已核教材与家长进度] --> Service[进度补录服务]
  Service --> Policy[有界目录差集及选择]
  Service --> Data[04学习命令与回执]
```

## 3. 目标行为与顺序

1. 按科目/教材版本/年级/册次/学年/目录revision冻结进度；只从本批实际匹配的最远章提出建议，未知教材/章标待核。
2. 家长调整进度只改进度事实/提案，不写学习、不撤销历史记录，不因历史空白认定未学。
3. 缺项只来自确认进度之前可靠已核目录，按身份与已有正式学习做DB侧差集；AI个人点不计教材覆盖，无完整目录时明确partial和查证不可用。
4. 按项、章、全部勾选；默认不选。全选绑定服务端快照与范围摘要，分页不全也不能偷换成仅本页，确认前重查最新学习。
   双能力协商下按 [EDU-CONTRACTS-03 §3](../evidence/education-20261212/EDU-00/EDU-00-SPEC-03.md)接受整册或章内 1..100 项排除，完整去重、校验后只冻结余集。旧 02 请求保持原形状。
5. 家长确认已学、选择occurred_at和复习独立选项（默认false）；可按同次选择应用统一日期，日期不确定时须由家长明确选定，不能后台编造过去日期。
6. 04补录命令负责正式事务：仅建所选学习/Occurrence；opt_in=false不新排期或删除旧排期，true历史日期生成当前检查，不造过去Todo。
7. 已学集合/目录/教材变化使选择令牌过期；并发补录复用已有身份和收据；撤销仅本操作新增范围，若已有后续独立使用须拒绝或走纠正流程，不级联抹历史。

```mermaid
sequenceDiagram
  participant U as 家长
  participant S as 进度服务
  participant P as 学习确认服务
  U->>S: 调整进度并查看候选
  S->>P: 生成有版本的缺记录快照
  P-->>S: 确认选择/日期/复习选项后调用补录
  S-->>U: 返回已保存/已存在/过期与余量
```

## 4. 范围、不变量和消费边界

- 非目标：不推断孩子未学/掌握、不自动补全整册、不将目录所有目标当材料已学、不改年级升级与正常排期政策。
- 必须保留：家庭/孩子服务端scope、当前权限与归档/清理守卫；AI只是提案；判题仅既有主动assisted例外；不判断掌握/打分；模型不定日期；手动录入/反馈；occurred_at和created_at分开。
- 知识定义确认、错题收录、已学确认和复习反馈各有独立语义；一次操作不能隐式授予其他写权。
- 本session不是唯一工作者，不回退他人改动。公共DTO归00、迁移/全局装配归10、records主宿主和共享组件归07，其余仅按§9拥有路径改动。

## 5. 领域、数据和状态

新表按00 ER，进度与正式学习集合分开。教材切换不改历史快照，目录/选择过期可恢复。媒体来源标parent_textbook_backfill，无原题不能构造image source。

```mermaid
stateDiagram-v2
  [*] --> suggested
  suggested --> selected: 家长核对进度及勾选
  selected --> confirmed: 日期/版本/权限有效后补录
```

此图表示本能力的主要状态，任务终态/重试/取消/冲突以及题、提案、正式记录的分离遵守公共合同§7。实施前在各自严格枚举中覆盖所有非法转换；已正式提交的数据不被未确认提案修改。

## 6. 接口、失败与重试

PROGRESS-PREVIEW/BACKFILL-CONFIRM；20/50游标、全选token、每次≤100选项、有界分片回执；有效选择绑定scope/教材/目录/进度/学习快照。公开目录port/DTO由knowledge拥有，bootstrap将03适配器注入本服务；本域不导入agent_processing实现，适配器不反向导入本域，避免经learning形成包级环。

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

修改provider、云执行或媒体前必须读WECHAT-CLOUD-HOSTING强制条款；不新增响应后持续运行的业务承诺。

## 8. 架构与取舍

- 推荐：06教材进度session；新curriculum_progress领域；只调用03目录port与04学习公共命令，不写其他域表。数据/接口方向见公共合同§1，跨域只走合同/服务，具体实现不进router。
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
- Architecture confirmation: EDU-MP-ARCH-01 与上方具名合同、ADR、对应接线已确认。真实来源和超出既有合同的变更需另批。

## 9. 预期文件变更、替换与所有权

以下五个新增路径已在本地实施，DTO 归 00，公共装配、选择签名、操作登记与迁移归 10。

| 文件/路径 | 动作 | 原因/职责 |
|---|---|---|
| `apps/api/src/push_kids/curriculum_progress/models.py` | add | 目录、条目、进度、候选、选择和选择项六表 |
| `apps/api/src/push_kids/curriculum_progress/domain.py` | add | 目录完整性、同批出处、进度提议和决定 |
| `apps/api/src/push_kids/curriculum_progress/service.py` | add | 候选查询、冻结选择、调用 04 命令及同事务推进。按原有已冻结整档案或整户清理请求处理本域六表 |
| `apps/api/src/push_kids/curriculum_progress/router.py` | add | 传输校验、双能力协商与委托 |
| `tests/integration/test_textbook_backfill.py` | add | 快照、目录差集、授权、并发、分片回填和重放 |
| `apps/miniprogram/` | retain; handoff07 | 本Spec不改页面；07消费进度及候选API |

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
| 06-TP-01 / AC-01 | 进度非学习 | 上传定位第4章/调整到第5章，不自动把前章记已学；不存在记录不能显示未学结论。 | integration | tests/integration/test_textbook_backfill.py |
| 06-TP-02 / AC-02 | 可靠目录 | 错版本/目录分页未完/服务失败不返回假全量缺项；AI个人点不计教材覆盖。 | contract/integration | 03port失败/partial夹具 |
| 06-TP-03 / AC-03 | 选择范围 | 按章/全选跨页token绑定快照，新增历史学习或改教材使旧token失效；不静默限本页。 | integration | 20/50/100+选择边界 |
| 06-TP-04 / AC-04 | 默认关闭 | 未勾不写、确认后opt_in=false无新增排期；已存在Review保持。 | integration | 数据库前后像断言 |
| 06-TP-05 / AC-05 | 历史回填 | occurred_at家长指定，created_at当前；opt_in=true只有当前检查，无过去Todo。 | integration | 确定性时钟及Planning真实服务 |
| 06-TP-06 / AC-06 | 并发撤销 | 同key重放/双家长补录不重复；撤销不删除此前历史/后来独立发生；跨孩子拒绝。 | integration/MySQL | 真实并发/撤销保护 |
| 06-TP-07 / AC-07 | 真实卷与补录 | P-04/B-05/08：仅“第六单元”或某篇课文不足以确定此前完整目录/已学；缺记录只列候选，默认未选/不复习，确认日期后才补录，无过去Todo。 | live/content/integration | [EDU-CORE-TEST-01](../education/EDU-CORE-SKILL-TEST-PLAN-01.md)；真实材料+受控目录+DB保护 |
| 03-TP-02 / C02 | 124 项中跨页取消勾选、排除数量与归属、断片重放 | 仅冻结剩余 123 项，100 后只余 23。排除项及其重复身份不进入任一片，旧收据不复活令牌。 | integration | tests/integration/test_textbook_backfill.py |

- 定向命令见 §16 EVD。03-TP-02 的原生与跨域验收由 07、10 汇总。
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


## 15. 独立审查

实施完成后，按[REVIEW.md](../../REVIEW.md)和[报告模板](../_templates/REVIEW-REPORT.md)固定commit或完整快照（base、相关路径、SHA和新增untracked），交独立上下文。
审查行为/授权/数据/兼容/测试有效性、逐文件必要性与放置位置、重复路径和diff外文档；本session自验不替代独立Review。发现新需求回Spec，发现缺陷回实现并按REVIEW增量复审。

## 16. 当前记录与文档合并

- 首轮既有行为基线两次各 155 passed。第二轮记录[本地 Red / Green、重试和未验项](../evidence/education-20261212/EDU-06/EVD-06-IMPLEMENTATION-02.md)，含 04 真实命令的隔离数据库联测。[增量联验与最新快照](../evidence/education-20261212/EDU-06/EVD-06-INTEGRATION-03.md)覆盖 03 同题教材冲突传递及 00 时间越界回归。未将合成结果计作 06-TP-07 实材验收。
- [原有清理兼容的验证与后续快照](../evidence/education-20261212/EDU-06/EVD-06-PURGE-04.md)对应[清理分工](../education/EDU-SESSION-EXECUTION-20261212.md)及合同 §9.3。仅在 10 的原有授权、冻结与事务内参与 10-TP-03，不增加删除入口、权限或已写补偿。[隔离 worker 联测](../evidence/education-20261212/EDU-06/EVD-06-WORKER-05.md)实测 13 张表回滚、重试和家庭隔离。
- [独立评审反馈后的定向修正与快照](../evidence/education-20261212/EDU-06/EVD-06-RECOVERY-06.md)覆盖 06-TP-01、03、06。已保存片在同一事务刷新覆盖快照，外部变更后等待可信发布重建。撤回后可按当前版本阅读章节并明确重新确认，旧凭据不复用。写入时按原签发方式与全部冻结项重算摘要。上述本地修正需独立复评。
- [R1 完整反馈与取消余量联验](../evidence/education-20261212/EDU-06/EVD-06-RECHECK-07.md)记录数学比较式跨页读取、选择行缺失或换序、输入和覆盖变化、撤回重放及中断取消。取消返回实际关闭的选择版本，保留已保存片及历史收据。真实宿主须聚齐同一批次、版本和教材的全部分片才可发布，仍未启用。
- [首轮基线、合成样例及合同交接](../evidence/education-20261212/EDU-06/EVD-06-BASELINE-01.md)仅证明声明范围，未将本地 UI04 后端当作完整章节目录或补录能力。
- 当前事实合并计划：协调session按实际diff核对并修改受影响Feature正文、Behavior Catalog、Architecture、UI current-state、API、EVD与发布文档；删除被替代的当前描述，保留历史证据及原批准快照。
- 本地进度能力默认关闭。无可靠整册来源或覆盖版本写入方不齐时不开放。跨学期可共用同版完整公开目录，进度按教材、学年、学期和偏好版分别持有。新写核当前教材，旧已提交操作按原收据只读重放。已写补偿仍关，允许取消尚未写入的余量。FEAT-001/014、行为、架构、UI 与交付事实核对及协调交接见本轮 EVD。
- EVD位置：`specs/evidence/education-20261212/EDU-06/`，每条绑定 spec_revision 和 subject_revision。
- Review / deployment / client upload: 独立 R1 已提出修改，修复待复评 / NOT_DELIVERED / NOT_UPLOADED。
- EDU-06 会话注册为 gpt-6.3-astra / high，未显式指定速度，未派子代理。用量明细未提供，收益 NOT_MEASURED。

## 17. 完成门禁与生命周期

当前 APPROVED，保留在 specs/active。已完成部分本地实现及定向验证。仍缺真实资料与目录前置、跨域集成、独立复核及云交付。
实施后须逐TP真实记录、必要独立Review、文档冲突核对和旧路径清退；对应端经匹配源码的云交付才DONE并迁completed。两端分别核对，验收缺项独立保留；取消则写理由迁rejected，不把本地通过当DONE。

## 18. 修订历史

| 日期 | Revision | 变更 | 批准 |
|---|---|---|---|
| 2026-12-12 | EDU-06-SPEC-01 | 依据Education迁移参考、当前本地事实与本轮Q1/Q2决定拆分 | DRAFT，未批准实施 |
| 2026-12-12 | EDU-06-SPEC-02 | 绑定 EDU-CORE-TEST-01，记录基线与 02、03 合同对应实现及验收状态 | 主范围与合同增量 APPROVED，授权原文见顶部引用 |
