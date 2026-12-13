# EDU-03 — 开放题型的教材MCP查证与个人知识补充

- Status: APPROVED
- Spec revision: EDU-03-SPEC-02
- Revision 02：按用户新增真实图片/PDF/历史材料要求，增补[核心Skill测试合同 EDU-CORE-TEST-01](../education/EDU-CORE-SKILL-TEST-PLAN-01.md)。素材登记已执行，完整金标待复核、模型效果与原生NOT_RUN；当前研发批准包含本测试门槛，生产实施仍受下面就绪前置约束。
- Architecture revision: EDU-MP-ARCH-01；[公共合同](../education/EDU-CONTRACTS-01.md) EDU-CONTRACTS-02 / ADR-EDU-00-02 及[冻结增量 03](../evidence/education-20261212/EDU-00/FROZEN-03.md)（APPROVED，FROZEN）。03 未扩展教材准入或预算。
- Risk: R3；Created 2026-12-12，Last updated 2026-12-13。
- Spec owner / approver: 产品负责人；Implementer: 03教材session；agent_processing/curriculum*、textbook_chapter.py、mcp_client.py及knowledge/textbook_definitions.py。身份主解析归04，目录进度归06。
- Reviewer: critical_reviewer独立上下文；Verifier: 该session执行定向验证，10汇总真实链及内容/原生/交付证据。
- User confirmation: 用户于2026-12-12明确要求“你可以在codex中创建这些spec 的 session 并且并发研发吗？使用6.3 Astar high”，批准当前具名修订及EDU-MP-ARCH-01的主范围研发；[授权与就绪边界](../education/EDU-SESSION-EXECUTION-20261212.md)。不授权未来Spec修订、未冻结合同、新DREV或发布。
- 2026-12-12 产品负责人于主会话批准[集中包](../education/EDU-SESSION-EXECUTION-20261212.md#用户批准集中审阅包并授权持续统筹)，含合同 02 与教材预算。保留[原批准文本](../evidence/education-20261212/EDU-03/approved-03-spec-02.txt)。Implementation readiness: 可实施现有准入、冻结快照及合成查证。新工具、真实全目录、付费评测与发布未获准。
- Affected Feature IDs: FEAT-001、FEAT-017
- Feature baseline: FEAT-001-20261212-3456-01 / INTAKE-01，FEAT-017-20261212-3456-01 / STATE-02，FEAT-014-20261212-3456-01，FEAT-016-STATE-20261212-INTAKE-01；仅适用本Spec列出的Feature。
- Feature current-state documents: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md)、[FEAT-017](../../docs/domain/features/FEAT-017-mistake-notebook.md)、[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md)、[FEAT-016](../../docs/domain/features/FEAT-016-learning-photo-crop.md)；[版本绑定发现基线](../references/education-20261212/DISCOVERY-BASELINE.json)。
- Feature merge owner: 协调session；本session回传替换旧正文/新事实/证据清单。
- Target release: 未定，本轮没有发布授权。Development / verification / cloud delivery: LOCAL_PARTIAL / PARTIAL / NOT_DELIVERED。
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

**问题：**已批准教材匹配存在受控公开查询词表；换r2提示词不会自动解除宿主准入或证据校验限制。未知题型、无结果、服务错误与材料缺失必须分清。

**可观察结果：**有依据的新题型可以按学科/范围查公开目录并核对具体要点；查不到时给可编辑、标来源的个人建议，不伪造教材覆盖。

**依赖：**00公共合同；01/02可用冻结夹具先替代，真实接线后必须集成复验。

## 1. 事实、决定、假设与未决

- 事实入口：已批TEXTBOOK-MCP-KNOWLEDGE-SPEC-01/ARCH-01；agent_processing/textbook_chapter.py _PUBLIC_WORDS/_public_query；curriculum_*、mcp_client.py；knowledge/textbook_definitions.py。
- 当前事实：来源包是Web迁移参考；两个r2均处验证阶段，未证明在本项目实际模型/数据库/小程序可用。
- 已确认决定：原始风格先验证；保留当前错题正常复习、独立五轮另议；教材缺记录只由家长确认补录，默认未选/不复习。见总方案用户Q1/Q2答复记录。
- 本 Spec 使用 00 已批准的冻结合同 02。新增边界或范围变化须新修订。
- 假设：保持现有FastAPI、SQLAlchemy、SQLite开发与MySQL5.7兼容、原生小程序；换栈不在范围。实际Schema/配置由10盘点。
- 未决及阻断：真实联网/模型与费用按实施授权执行。无获准全册来源时只报不可用，不能靠放开任意查询修复新题型。
- 与并行任务：UI04 的教材选项、学期、普通录入交互继续由既有 owner 维护，UI05 收尾及 07/08 已批 DREV 均不在 03 修改范围。交叉修改由协调 session 合并。普通新录入默认今天、教材只在设置逐科配置。历史补录的日期和章节进度是独立流程。

## 2. 当前行为和证据

当前运行/本地/交付的区别及历史逐文件哈希见总方案§3和发现基线。新行为的定向验证见 §16。下图为目标链路，当前新增目录端口只读已核快照，默认为不可用。原获准 MCP 课次查证仍走独立路径。

本Spec入口调用链：

```mermaid
flowchart LR
  Target[逐题目标与范围] --> Service[教材匹配宿主]
  Service --> Policy[术语及证据核验]
  Service --> Data[MCP公开目录及个人建议]
```

## 3. 目标行为与顺序

1. 按每题实际学科和本批冻结孩子教材/明确学段范围查询，未知年级留未知，不按难度猜。父目录→具体要点→出处回查，保留目标ID。
2. 新题型不设可识别白名单；优先从公开目录发现可查询术语/候选，再在本题候选集选择。不能把任意家长文字作为查询词来绕过现有隐私保护。
3. 阶段按version+skill+stage绑定完整提示/背景/Schema；兼容$defs/$ref/anyOf/null需实际供应商验证，不能把两套locate混用。
4. 候选ID与本题target绑定，核对subject/教材版/年级册次、object/action/condition、同题quote与公开objective；同名/同课标编号不证明等价。
5. no_reference_match、lookup_unavailable、lookup_budget_exhausted、missing_material、ambiguous分列；保留现有外部不可用时基于材料给AI建议的已批能力，但来源始终ai_personal，不记为教材缺项。
6. AI建议按02模板拆分，给名称/目标/边界/考点/本题依据/相近差异，首次编辑确认才建立可复用私有定义；与04分工：本Spec产建议及定义确认领域服务，04拥有本批授权与记录事务。
7. 缓存按公开范围/目录版本隔离；不把私有定义/题干/学生信息/作答/图片随MCP发送；工具/域名/来源由宿主控制。

```mermaid
sequenceDiagram
  participant U as 分析编排
  participant S as 教材适配器
  participant P as MCP公开服务
  U->>S: 提交目标与冻结范围
  S->>P: 用公开目录范围发起查询
  P-->>S: 返回候选及具体出处
  S-->>U: 逐题核验后返回匹配或AI建议
```

## 4. 范围、不变量和消费边界

- 非目标：不提前预录整册、不把参考包八学科枚举原样扩成产品范围；不为匹配自动写学习、复习、教材覆盖或掌握。
- 必须保留：家庭/孩子服务端scope、当前权限与归档/清理守卫；AI只是提案；判题仅既有主动assisted例外；不判断掌握/打分；模型不定日期；手动录入/反馈；occurred_at和created_at分开。
- 知识定义确认、错题收录、已学确认和复习反馈各有独立语义；一次操作不能隐式授予其他写权。
- 本session不是唯一工作者，不回退他人改动。公共DTO归00、迁移/全局装配归10、records主宿主和共享组件归07，其余仅按§9拥有路径改动。

## 5. 领域、数据和状态

复用冻结教材配置、规范定义和来源字段；新查询/目录快照按00定义，不把全部MCP原始payload持久化或写日志。私有定义不计教材覆盖。

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> verified: 有可回查的同题对应证据
  pending --> unresolved: 无匹配/服务失败/歧义分别保留
```

此图表示本能力的主要状态，任务终态/重试/取消/冲突以及题、提案、正式记录的分离遵守公共合同§7。实施前在各自严格枚举中覆盖所有非法转换；已正式提交的数据不被未确认提案修改。

## 6. 接口、失败与重试

RESOLVE-TARGETS和knowledge拥有的公开目录read port；返回每target独立resolution与Origin。agent_processing实现knowledge/curriculum_directory_contracts.py的port，不导入curriculum_progress；bootstrap注入给06。03不调用learning确认事务；保留现有prepare/confirm领域服务供04调用。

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

- 推荐：03教材session；agent_processing/curriculum*、textbook_chapter.py、mcp_client.py及knowledge/textbook_definitions.py。身份主解析归04，目录进度归06。数据/接口方向见公共合同§1，跨域只走合同/服务，具体实现不进router。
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
- Architecture confirmation: EDU-MP-ARCH-01、EDU-CONTRACTS-02 和 ADR-EDU-00-02 按上述批准记录实施。真实全目录工具和新来源仍需具名修订。

## 9. 预期文件变更、替换与所有权

下表记录已批操作的本地落点。实际修改与新增共六份代码和测试文件，见[当前复评清单 04](../evidence/education-20261212/EDU-03/implementation-local-04.sha256)。[首次送审 01](../evidence/education-20261212/EDU-03/review-local-01.sha256)不含[分页增量 02](../evidence/education-20261212/EDU-03/implementation-local-02.sha256)和后续修复。

| 文件/路径 | 动作 | 原因/职责 |
|---|---|---|
| `apps/api/src/push_kids/agent_processing/curriculum_search.py` | 保留 | 旧网页搜索，不复制 MCP、不回退网页 |
| `apps/api/src/push_kids/agent_processing/mcp_client.py` | 未改 | 03-TP-04 既有工具和白名单够用，不增加准入 |
| `apps/api/src/push_kids/agent_processing/curriculum_kebiao.py` | modify | 03-TP-01/02/04，knowledge 公开目录 port 的本地快照实现及完整性校验，沿用 00 纯文本校验并拒绝指令和隐私诱导，不联网 |
| `apps/api/src/push_kids/agent_processing/textbook_chapter.py` | modify | 03-TP-01..04，收紧旧课次引文，同题或直接父题共享题干和图示与教材冲突时阻断。10 按片取得 01 受限题源，03 核对父边、同题任务来源完整性及图源角色，保留来源 ID、题键和原文一起交 02 校验，再查目录 |
| `apps/api/src/push_kids/knowledge/textbook_definitions.py` | modify | 03-TP-05，预检与首次确认同事务分别重查 02 完整内容、04 提供的直接来源全映射和身份映射。兼容旧 Word 依据仅限该类型。旧端无法无损表示 v2 时须升级 |
| `apps/api/src/push_kids/knowledge/education_targets.py` | add | [第二批已核落点](../education/EDU-SESSION-EXECUTION-20261212.md#已批操作的必要实现落点核对)，合同 §8、§9.1 edu_targets / edu_support 有界读写、批次原序、成员和考点分页、已学来源，03-TP-03/05。[全目标发布细化](../education/EDU-SESSION-EXECUTION-20261212.md#全目标发布与既有根取消的必要细化)允许在已授权和锁定的输入中一次读出本版所有已登记目标，04 比对发布和自动提交，10 校验全部预期阶段产出。§9.3 [原清理兼容](../education/EDU-SESSION-EXECUTION-20261212.md#原有档案和家庭清理的兼容落点)由 10 冻结和授权，03 仅在原事务先清边再清目标 |
| `tests/contract/test_education_curriculum_resolution.py` | add | 03-TP-01..04，未知题型、ID、隔离、出站隐私、比较式与 06 目录证明、图示原文和遗漏任务来源 |
| `tests/integration/test_education_textbook_resolution.py` | add | 03-TP-03/05，父题与跨片共享、任务错配与相反指令、诗行次序和实际来源、长诗缺片及损坏、逐题依据、分科/版本、补充首次确认、400 目标分页和原序、全科目标清单与越界探测，10-TP-03 冻结清理隔离与回滚、独立 0035 旧库零 SQL 验证 |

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
| 03-TP-01 / AC-01 | 新题型 | 连词成句/数线段等未在旧词表的有据目标仍走公开目录；实际请求数>0且证据可核对。 | contract/integration | tests/contract/test_education_curriculum_resolution.py |
| 03-TP-02 / AC-02 | 失败分类 | 目录空、错版、超时、预算耗尽、材料缺失各自原因；超时不能记教材缺项。 | unit/integration | 故障注入与原因断言 |
| 03-TP-03 / AC-03 | 证据归属 | 伪造candidate/跨题quote/跨科父项/只有宽泛目录被拒，其他有效目标保留。 | contract | target-scoped恶意夹具 |
| 03-TP-04 / AC-04 | 隐私注入 | 所有MCP出站只含公开术语与必要范围；题面姓名/原答/任意URL、工具切换指令均不出站执行。 | contract | 真实适配transport捕获；不依赖只assert mock call |
| 03-TP-05 / AC-05 | 补充 | 无匹配/服务不可用建议按类型拆分并标原因；未确认不创建定义/学习/复习；首次确认后才能复用。 | integration/MySQL | tests/integration/test_education_textbook_resolution.py |
| 03-TP-06 / AC-06 | 实际配置 | 实际模型结构化输出、真实MCP最小公开目录端到端；原图和儿童材料不发MCP。 | live | 既有tests/live/test_mcp_curriculum.py + 授权合成材料评测 |
| 03-TP-07 / AC-07 | 真实目标与出处 | K-05/K-08、P-04、H-03/04、B-05/07：章名不推出教材版本，实例不全变目标；无匹配/超时/目录缺页分因，AI建议粒度一致，实际MCP只含公开术语。 | live/contract/content | [EDU-CORE-TEST-01](../education/EDU-CORE-SKILL-TEST-PLAN-01.md)；固定证据与真实适配分别报告 |

- 定向命令 `uv run --frozen pytest tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py -q --tb=short`。本地 01 版 37 项通过，02 版增加 3 项并联合 04 的成员页测试运行，实际命令及范围见 §16。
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

- 本地已实现冻结快照查证、严格同题与独立引文核对、目标及支持边持久化、家庭私有定义首确认。四轮行为 Red/Green、合成目录与隔离 SQLite、旧 MCP 受控 transport、06 双科本地探针和静态检查见[实施 EVD](../evidence/education-20261212/EDU-03/EVD-03-IMPLEMENTATION-01.md)。
- [分页增量 EVD](../evidence/education-20261212/EDU-03/EVD-03-PAGING-02.md)记录 04 请求的已批成员与考点读取。04 负责游标权限、字节裁切和题键校验。仅用于展示，写前仍完整复核。02 增量需另行独立审查。
- 仅处理可严格确定的目标，需模型消歧的 indicator/align、真实全目录、真实评测、同批跨分片和重试预算接线、双库并发和正式学习链仍待各自前置。未运行项不计入通过。
- 当前事实合并计划：协调session按实际diff核对并修改受影响Feature正文、Behavior Catalog、Architecture、UI current-state、API、EVD与发布文档；删除被替代的当前描述，保留历史证据及原批准快照。
- 与当前文档关系：既有受控课标及课次工具、家长确认和 UI04 逐册书目边界保留。新增服务不构成线上或端到端功能声明。共享事实合并由 10 统一处理。
- EVD位置：`specs/evidence/education-20261212/EDU-03/`。首轮草案阻断保留为历史，冻结合同 02 下的实施结论见上述实施 EVD。
- [独立 R1](../evidence/education-20261212/REVIEW-EDU-03-IMPLEMENTATION-R1.md) 后仅修复已知样例。[已学来源查询及 R1 修复](../evidence/education-20261212/EDU-03/EVD-03-RECHECK-03.md)与[目标原序和冻结清理兼容](../evidence/education-20261212/EDU-03/EVD-03-RECHECK-04.md)均为历史版本。
- [独立 R2](../evidence/education-20261212/REVIEW-EDU-03-IMPLEMENTATION-R2.md) 确认 R1-03 考点等价和 R1-04 旧版识别局部修复。R1-01 父题跨片、R1-02 词义任务、R2-01 同类错配、R2-02 比较式仍须复核。[05 增量](../evidence/education-20261212/EDU-03/EVD-03-RECHECK-05.md)记录 01/02/03/04/06/10 消费关系与长诗完整性，ISS-20261212-EDUCATION-RESOLUTION-EVIDENCE 保持 open。
- [06 目标清单增量](../evidence/education-20261212/EDU-03/EVD-03-MANIFEST-06.md)只证明已登记目标，可识别漏传科目和目标。尚未入库的末片须由 10 对照预期阶段核验，在此之前不能据此开放执行或把局部结果交给 06 作为全批。00 纯文本与 02 教学依据的共同前提仍待对应 owner 完成独立验证。
- [07 零行区分](../evidence/education-20261212/EDU-03/EVD-03-EMPTY-07.md)沿用 §9 的 education_targets.py 与对应集成测试。10 先锁定并验证输入，仅暂存前与全批明确无学习目标时可显式允许空。04 保持默认要求。原始标识字节不符不再由宿主吞为空。父题共享来源只作为上下文，不能替代独立题证据。
- [08 完整来源核验](../evidence/education-20261212/EDU-03/EVD-03-SOURCES-08.md)替代 05 按题丢弃来源键的旧调用和长诗语义结论。题名只能证明题名任务。05 的 80 行两片仅验证存取完整性，不能凭题名确认正文。解析、预检和首次确认保留原始来源键，由 02 统一核对每题和诗行的证据。相反指令全选与省略分别验证，覆盖范围及依赖缺口见 08。
- [09 联合补验](../evidence/education-20261212/EDU-03/EVD-03-JOINT-09.md)覆盖同题多个目标、逐题图诗与编辑后正式保存。两个目标复用两个来源时，四条支持边在 04 已学来源页仅有两种不同投影，已反馈协调会话。
- [10 旧库清理基线](../evidence/education-20261212/EDU-03/EVD-03-LEGACY-10.md)在隔离的 0035 旧库核对两个清理分支均零 SQL、零事务。旧库证明不再依赖未启动的应用工厂，工厂就绪门禁由 10 验证。
- Review / deployment / client upload: REQUEST_CHANGES（R3 待依赖稳定后独立复评） / NOT_DELIVERED / NOT_UPLOADED。
- 模型/档位/速度与用量：本轮主会话元数据以客户端为准，未派实施子代理；token明细未提供，收益NOT_MEASURED。

## 17. 完成门禁与生命周期

当前 APPROVED。已完成部分本地实现与定向验证，仍需集成及独立审查，保持 specs/active。没有云交付，不得记 DONE。
实施后须逐TP真实记录、必要独立Review、文档冲突核对和旧路径清退；对应端经匹配源码的云交付才DONE并迁completed。两端分别核对，验收缺项独立保留；取消则写理由迁rejected，不把本地通过当DONE。

## 18. 修订历史

| 日期 | Revision | 变更 | 批准 |
|---|---|---|---|
| 2026-12-12 | EDU-03-SPEC-01 | 依据Education迁移参考、当前本地事实与本轮Q1/Q2决定拆分 | DRAFT，未批准实施 |
| 2026-12-12 | EDU-03-SPEC-02 | 纳入真实材料测试合同，记录冻结合同 02、已批路径落点及局部实施证据 | APPROVED，原批准文本保留，验收 PARTIAL |
