# EDU-02 — 知识粒度、特殊内容模板与有序字词表

- Status: APPROVED
- Spec revision: EDU-02-SPEC-02
- Revision 02：按用户新增真实图片/PDF/历史材料要求，增补[核心Skill测试合同 EDU-CORE-TEST-01](../education/EDU-CORE-SKILL-TEST-PLAN-01.md)。素材登记已执行，完整金标待复核、模型效果与原生NOT_RUN；当前研发批准包含本测试门槛，本地范围和未验项见 §16。
- Architecture revision: EDU-MP-ARCH-01，采用已批准并冻结的[公共合同 EDU-CONTRACTS-02 / ADR-EDU-00-02](../education/EDU-CONTRACTS-01.md)。
- Risk: R2；Created / Last updated: 2026-12-12。
- Spec owner / approver: 产品负责人；Implementer: 02知识内容session；knowledge/content_*、有序表模型/服务与自身read projections；公共DTO归00，UI renderer归07。
- Reviewer: reviewer独立上下文；Verifier: 该session执行定向验证，10汇总真实链及内容/原生/交付证据。
- User confirmation: 用户于2026-12-12明确要求“你可以在codex中创建这些spec 的 session 并且并发研发吗？使用6.3 Astar high”，批准当前具名修订及EDU-MP-ARCH-01的主范围研发；[授权与就绪边界](../education/EDU-SESSION-EXECUTION-20261212.md)。不授权未来Spec修订、未冻结合同、新DREV或发布。
- Implementation readiness: 2026-12-12 产品负责人在主会话对集中包明确“全部同意，你来协调 并完成整个工作。 但前还有一个session正在改UI。” 见[审批记录](../education/EDU-SESSION-EXECUTION-20261212.md)及[冻结清单](../evidence/education-20261212/EDU-00/FROZEN-02.sha256)。允许按 §9 路径接续本地实施，不扩大权限。
- Affected Feature IDs: FEAT-001、FEAT-014、FEAT-017
- Feature baseline: FEAT-001-20261212-3456-01 / INTAKE-01，FEAT-017-20261212-3456-01 / STATE-02，FEAT-014-20261212-3456-01，FEAT-016-STATE-20261212-INTAKE-01；仅适用本Spec列出的Feature。
- Feature current-state documents: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md)、[FEAT-017](../../docs/domain/features/FEAT-017-mistake-notebook.md)、[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md)、[FEAT-016](../../docs/domain/features/FEAT-016-learning-photo-crop.md)；[版本绑定发现基线](../references/education-20261212/DISCOVERY-BASELINE.json)。
- Feature merge owner: 协调session；本session回传替换旧正文/新事实/证据清单。
- Target release: 未定，本轮没有发布授权。已进入本地实施，云交付 NOT_DELIVERED。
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

**问题：**当前TargetKind含hanzi/word/sentence/math/concept，诗词没有独立类型；有限注册规则和自由文本难稳定表达不同内容，展示组与永久身份容易混淆。

**可观察结果：**同一内容在知识列表、复习和错题中使用可校验结构，汉字/词义/诗篇/句式/数学方法按一致粒度处理，未知类型仍有有据的general路径。

**依赖：**00身份/内容合同；不依赖UI和真实MCP，纯数据夹具先行。

## 1. 事实、决定、假设与未决

- 事实入口：knowledge/catalog_contracts.py TargetKind；identity.py各kind解析；review_material_contracts.py；参考wrong-r2 study的hanzi/word/sentence/general结构。
- 当前事实：来源包是Web迁移参考；两个r2均处验证阶段，未证明在本项目实际模型/数据库/小程序可用。
- 已确认决定：原始风格先验证；保留当前错题正常复习、独立五轮另议；教材缺记录只由家长确认补录，默认未选/不复习。见总方案用户Q1/Q2答复记录。
- 本Spec当前具名修订主范围已获上述用户研发批准，实现绑定已批准的 EDU-CONTRACTS-02 与 ADR-EDU-00-02，03 增量沿用本域三项 GET 和六类模板；新增边界或范围变化须新修订，不追认未给出的细节。
- 假设：保持现有FastAPI、SQLAlchemy、SQLite开发与MySQL5.7兼容、原生小程序；换栈不在范围。实际Schema/配置由10盘点。
- 未决及阻断：已按冻结合同区分语义键和定义签名。当前只有服务端有界取材和已核选项回放，缺少持久取材请求入口，交 10 协调。取材不变更正式排期。
- 与并行任务：收尾观察UI-INTERACTION-SPEC-04 / ARCH-02已独立APPROVED并实施中，其批准只覆盖自己的范围。本session保留并复用其最终教材目录/学期/普通录入交互，交叉修改由协调session合并；Education主范围已获本轮研发批准，00具体合同和集中包内DREV已获批准，包外变更另行确认。普通新录入默认今天、教材只在设置逐科配置；历史补录的日期和章节进度是独立流程。

## 2. 当前行为和证据

当前运行/本地/交付的区别及逐文件哈希见总方案§3和发现基线。旧源码只证明既有数据形状和调用边界。本轮新增模板和有序表的本地测试及未接入范围见 §16，不据此宣称已上线。

本Spec入口调用链：

```mermaid
flowchart LR
  Input[有来源目标] --> Service[类型模板服务]
  Service --> Policy[纯粒度及结构校验]
  Service --> Data[内容版本和有序表]
```

## 3. 目标行为与顺序

1. 实现hanzi/word/poem/sentence/math/general模板注册与版本校验；模型只填数据，缺字段留未知或请求核对，不由客户端猜补。
2. 单字身份下区分认读、书写、听写考点；规范字、原答易混字和手写截图分列。多音/形近证据不足不生成结论。
3. 词条按lemma+必要义项；维护孩子/教材册次/单元/主题有序词表和字表，复现只追加证据，保留首录顺序。
4. 诗篇按篇名+作者+版本消歧，每篇一个点，默写/补句/理解归为可独立考点；无来源不补全诗文。
5. 英语句式按功能与结构分清能力/许可等，segments与已核句子拼接一致；例子变化不新建身份。
6. 数学鸡兔同笼、相遇、追及、数三角形、数线段等有明确关系/条件/图源；类型注册是内容结构而非可识别题型白名单。图形不清时不生成确定计数或虚构结构。
7. 词表抽取连续同主题片段只用于复习材料，不修改独立知识点进度、到期或完成状态。

```mermaid
sequenceDiagram
  participant U as 识别session
  participant S as 模板服务
  participant P as 知识存储
  U->>S: 传目标与来源
  S->>P: 校验字段/范围/版本
  P-->>S: 追加合规内容及有序关系
  S-->>U: 返回内容或具体未决字段
```

## 4. 范围、不变量和消费边界

- 非目标：不新建运行时UI框架、不保存HTML模板、不由模型判断掌握；不改变正常复习算法；不在本Spec做批次确认或相似自动合并。
- 必须保留：家庭/孩子服务端scope、当前权限与归档/清理守卫；AI只是提案；判题仅既有主动assisted例外；不判断掌握/打分；模型不定日期；手动录入/反馈；occurred_at和created_at分开。
- 知识定义确认、错题收录、已学确认和复习反馈各有独立语义；一次操作不能隐式授予其他写权。
- 本session不是唯一工作者，不回退他人改动。公共DTO归00、迁移/全局装配归10、records主宿主和共享组件归07，其余仅按§9拥有路径改动。

## 5. 领域、数据和状态

扩展类型不重算旧签名；poem及typed content独立version，由00定义legacy映射、10实施迁移。有序表不复制知识主记录，不跨孩子生成已学。

```mermaid
stateDiagram-v2
  [*] --> proposed
  proposed --> validated: 结构与来源一致
  proposed --> needs_review: 结构或来源存疑
  needs_review --> validated: 家长或来源补齐后再校验
```

此图表示本能力的主要状态，任务终态/重试/取消/冲突以及题、提案、正式记录的分离遵守公共合同§7。实施前在各自严格枚举中覆盖所有非法转换；已正式提交的数据不被未确认提案修改。

## 6. 接口、失败与重试

输入有来源TargetProposal，输出经校验的TypedContent/可复用身份结构，不创建LearningOccurrence。公开投影只给当前需要字段，不下发全部字词历史。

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

- 推荐：02知识内容session；knowledge/content_*、有序表模型/服务与自身read projections；公共DTO归00，UI renderer归07。数据/接口方向见公共合同§1，跨域只走合同/服务，具体实现不进router。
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
- Architecture confirmation: EDU-MP-ARCH-01，按上述用户研发指令获批主范围。00/10 的具体修订与 ADR 已按集中包确认，超出该包的边界仍须按原门禁另批。

## 9. 预期文件变更、替换与所有权

本轮按下表在本地新增六个文件，修改一个文件。依据[同版装配及有界读文件拆分](../education/EDU-SESSION-EXECUTION-20261212.md)承接三条已批 GET。公共 DTO 和迁移注册继续分别归 00 和 10。原有档案和家庭清理只在 10 已授权并冻结的 DeletionRequest 事务中参与，按同一执行记录的分工，不另增删除入口或权限。

| 文件/路径 | 动作 | 原因/职责 |
|---|---|---|
| `apps/api/src/push_kids/knowledge/content_templates.py` | add | 类型注册与纯数据校验 |
| `apps/api/src/push_kids/knowledge/education_router.py` | add | 仅适配 readContent、readOrderedLists、readOrderedEntries，开关和注册归 10 |
| `apps/api/src/push_kids/knowledge/content_models.py` | add | 内容版本与有序字词关系（按00 ER） |
| `apps/api/src/push_kids/knowledge/ordered_collections.py` | add | 有界字词表/主题顺序读取与去重追加，按执行记录参与已冻结整档或整户清理，仅处理本域五表 |
| `apps/api/src/push_kids/knowledge/review_material_contracts.py` | modify via owned adapter | 类型化复习材料向旧只读结构兼容 |
| `tests/unit/test_knowledge_content_templates.py` | add | 粒度/字段/拼接/数学条件反例 |
| `tests/integration/test_ordered_knowledge_collections.py` | add | 顺序、并发、孩子/教材隔离与查询预算 |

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
| 02-TP-01 / AC-01 | 汉字 | 清/晴/情三个身份；清的认读/听写同身份不同观察；无依据笔顺不生成。 | unit | tests/unit/test_knowledge_content_templates.py |
| 02-TP-02 / AC-02 | 词义句式 | apple水果义与专名分开；I can swim/run复用，Can I请求另点；分段串起错误被拒。 | unit | 词义/动作/条件正反例 |
| 02-TP-03 / AC-03 | 诗篇 | 同诗补句/默写聚合一身份；同名作者/异文冲突不能自动合并或改原文。 | unit | poem fixtures |
| 02-TP-04 / AC-04 | 数学 | 鸡兔/相遇/追及/数三角形/数线段分别保留边界；例子数字变化不增身份；缺图不确定计数。 | unit | 独立关系/拓扑夹具 |
| 02-TP-05 / AC-05 | 有序表 | 同单元新词追加、复现顺序不变；并发唯一、不同孩子/版本隔离；列表有界。 | integration/MySQL | tests/integration/test_ordered_knowledge_collections.py |
| 02-TP-06 / AC-06 | 兼容隐私 | 未知kind/version安全回退，外部HTML/URL/脚本拒绝；旧材料与题单可读。 | contract/integration | 旧review材料与新模板适配 |
| 02-TP-07 / AC-07 | 真实类型与粒度 | K-01..10、P-01..03、H-02..04、B-06：单字身份/词义/诗篇与节选/谚语/句型/题型逐项核证；原手写与规范文本分开，不判掌握，不误并。 | live/content | [EDU-CORE-TEST-01](../education/EDU-CORE-SKILL-TEST-PLAN-01.md)；人工金标与三次运行 |

- 定向命令为 `uv run --no-sync pytest -p no:cacheprovider -q --tb=short tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py`。MySQL 隔离运行、首败、重试与结果按 §16 分开记录。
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

- 2026-12-12 首轮仅做发现、已有行为 Baseline、内容设计与标注准备。两组隔离测试分别为 144 passed / 2 skipped 和 97 passed，存在重叠。当时新行为 Red/Green、02-TP-01..07、真实模型/MCP、MySQL、原生、真机与发布均 NOT_RUN。
- [首轮证据与交接](../evidence/education-20261212/EDU-02/EVD-02-BASELINE-01.md)包含规则建议、合成对照、待独立复核的标注清单与版本。首轮未改生产代码、测试或金标。首轮正文的[存档](../evidence/education-20261212/EDU-02/EDU-02-SPEC-02-before-contract.txt)与原清单中该修订的 SHA-256 一致。
- 当前事实合并计划：协调session按实际diff核对并修改受影响Feature正文、Behavior Catalog、Architecture、UI current-state、API、EVD与发布文档；删除被替代的当前描述，保留历史证据及原批准快照。
- 本地实现与逐项验证见[第二轮证据](../evidence/education-20261212/EDU-02/EVD-02-IMPLEMENTATION-02.md)和[源码快照](../evidence/education-20261212/EDU-02/IMPLEMENTATION-02.sha256)。02-TP-01..06 已有合成及数据库定向验证。02-TP-07 仍待独立金标、实材三轮评测。取材请求持久复用、全局迁移、正式确认和撤销调用链、跨域长诗与兼容读接线仍须协调核验。
- 后续实施证据继续按 EVIDENCE-TEMPLATE 存入 `specs/evidence/education-20261212/EDU-02/`，逐条绑定 spec_revision 和 subject_revision。
- 00/03 的独立审查转交了 EDU00-I01/I04、EDU03-R1-02/03 的本域修复，已按原语义核验词义直接引文、考点逐组来源集合，统一 DTO 与重组文本校验。结果与待复评范围见第二轮证据。
- 02 [独立 R1](../evidence/education-20261212/REVIEW-EDU-02-IMPLEMENTATION-R1.md) 后的本地修复见[后续证据](../evidence/education-20261212/EDU-02/EVD-02-REVIEW-FIX-04.md)和[原版保全](../evidence/education-20261212/EDU-02/REVIEW-04-ARCHIVE.sha256)。[独立 R2](../evidence/education-20261212/REVIEW-EDU-02-IMPLEMENTATION-R2.md) 仍要求修改。长诗完整存取与正文来源核实分别验证。
- 2026-12-13 依据[共同前提诊断](../evidence/education-20261212/EDU-02/EVD-02-R2-PROPOSAL-06.md)及主会话对已有核验职责的确认，在原 §9 内补充[汇总查询双库测试](../evidence/education-20261212/EDU-02/EVD-02-TP-05-07.md)和[语义核验](../evidence/education-20261212/EDU-02/EVD-02-REVIEW-FIX-08.md)。MySQL 跨科目临时排序、共享 EDU00-I01、联合版本复验仍需跟进。未新增接口、权限或发布事实。
- EDU-02 独立 Review / deployment / client upload: REQUEST_CHANGES，待联合版本独立复评 / NOT_DELIVERED / NOT_UPLOADED。
- 模型/档位/速度与用量：本轮主会话元数据以客户端为准，未派实施子代理；token明细未提供，收益NOT_MEASURED。

## 17. 完成门禁与生命周期

当前 APPROVED，已在本地按 §9 实施，仍有集成、独立 Review、实材及交付缺项。保持 specs/active，未云交付。
实施后须逐TP真实记录、必要独立Review、文档冲突核对和旧路径清退；对应端经匹配源码的云交付才DONE并迁completed。两端分别核对，验收缺项独立保留；取消则写理由迁rejected，不把本地通过当DONE。

## 18. 修订历史

| 日期 | Revision | 变更 | 批准 |
|---|---|---|---|
| 2026-12-12 | EDU-02-SPEC-01 | 依据Education迁移参考、当前本地事实与本轮Q1/Q2决定拆分 | DRAFT，未批准实施 |
| 2026-12-12 | EDU-02-SPEC-02 | 绑定 EDU-CORE-TEST-01 与 02-TP-07，准备和本地验证证据见 §16 | 主范围和 EDU-CONTRACTS-02 已获批准 |
