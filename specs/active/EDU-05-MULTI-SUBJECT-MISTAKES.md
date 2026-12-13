# EDU-05 — 多学科错题核对、首错证据与可纠正收录

- Status: APPROVED
- Spec revision: EDU-05-SPEC-02
- Revision 02：按用户新增真实图片/PDF/历史材料要求，增补[核心Skill测试合同 EDU-CORE-TEST-01](../education/EDU-CORE-SKILL-TEST-PLAN-01.md)。素材登记已执行，完整金标待复核、模型效果与原生NOT_RUN；当前研发批准包含本测试门槛，生产实施仍受下面就绪前置约束。
- Architecture revision: EDU-MP-ARCH-01；[公共合同](../education/EDU-CONTRACTS-01.md) EDU-CONTRACTS-02 / ADR-EDU-00-02 及 [03 的 C01](../evidence/education-20261212/EDU-00/EDU-00-SPEC-03.md) / ADR-EDU-00-03。保留 [05 原批准快照](../evidence/education-20261212/EDU-05/EDU-05-SPEC-02-approved.txt)。
- Risk: R3；Created 2026-12-12，Last updated 2026-12-13。
- Spec owner / approver: 产品负责人；Implementer: 05错题session；mistakes/及agent_processing/mistake*；消费公共题与内容合同，不修改07共享组件。
- Reviewer: critical_reviewer独立上下文；Verifier: 该session执行定向验证，10汇总真实链及内容/原生/交付证据。
- User confirmation: 用户于2026-12-12明确要求“你可以在codex中创建这些spec 的 session 并且并发研发吗？使用6.3 Astar high”，批准当前具名修订及EDU-MP-ARCH-01的主范围研发；[授权与就绪边界](../education/EDU-SESSION-EXECUTION-20261212.md)。不授权未来Spec修订、未冻结合同、新DREV或发布。
- Implementation readiness: 2026-12-12 用户在主会话批准集中审阅包“全部同意，你来协调 并完成整个工作。 但前还有一个session正在改UI。”，[后续确认及实现落点](../education/EDU-SESSION-EXECUTION-20261212.md)。00 合同六项冻结摘要已复核，独立切片实施中。01 题源、02–04 内容与身份、10 注册迁移及实际接线分项核对，不改 UI05。
- Affected Feature IDs: FEAT-017、FEAT-001、FEAT-016
- Feature baseline: FEAT-001-20261212-3456-01 / INTAKE-01，FEAT-017-20261212-3456-01 / STATE-02，FEAT-014-20261212-3456-01，FEAT-016-STATE-20261212-INTAKE-01；仅适用本Spec列出的Feature。
- Feature current-state documents: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md)、[FEAT-017](../../docs/domain/features/FEAT-017-mistake-notebook.md)、[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md)、[FEAT-016](../../docs/domain/features/FEAT-016-learning-photo-crop.md)；[版本绑定发现基线](../references/education-20261212/DISCOVERY-BASELINE.json)。
- Feature merge owner: 协调session；本session回传替换旧正文/新事实/证据清单。
- Target release: 未定；本轮没有发布授权。Development / verification / cloud delivery: IN_PROGRESS / PARTIAL / NOT_DELIVERED。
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

**问题：**旧错题批次 subject_id 固定，原作答、过程与教师订正表达不足。迁移需避免串题、反推错因或引入未经批准的薄弱及五轮复习语义。

**可观察结果：**同一批多科错题逐题准确对应原题、原答和教师标记；核实错误或家长指定按既有规则收录，存疑可核对，原答/错处可回看，纠正不破坏学习历史。

**依赖：**00、01、02、03；04公共身份读服务稳定。05与04可以用冻结合同并行。

## 1. 事实、决定、假设与未决

- 事实入口：MISTAKE-NOTEBOOK-SPEC-01、AI-MISTAKE-CHECK-SPEC-01/ARCH-01、MISTAKE-REVIEW-SPEC-01；mistakes/intake.py、models.py、assisted.py；agent_processing/mistake_extraction.py、mistake_evidence.py、mistake_verification.py。
- 当前事实：来源包是Web迁移参考；两个r2均处验证阶段，未证明在本项目实际模型/数据库/小程序可用。
- 已确认决定：原始风格先验证；保留当前错题正常复习、独立五轮另议；教材缺记录只由家长确认补录，默认未选/不复习。见总方案用户Q1/Q2答复记录。
- 用户已批准本具名修订、02 合同集中包和“批准上述03修订及对应接线，继续实施”。05 按 C01 接入四版本取消及同事务时钟，C02、C03 归其他 owner。新增边界或范围变化须新修订。
- 假设：保持现有FastAPI、SQLAlchemy、SQLite开发与MySQL5.7兼容、原生小程序；换栈不在范围。实际Schema/配置由10盘点。
- 未决及阻断：不扩展AI判题已有例外；真实儿童材料外发需相应授权。09延期不阻塞05，薄弱/偶发标签不在批准目标。
- 与并行任务并存。UI05 的在途页面、教材、导航、样式和测试由其 owner 维护，Education 的 07/08 设计按各自已批 DREV 执行，本实现只改错题后端。

## 2. 当前行为和证据

当前运行、本地和交付的区别及逐文件哈希见总方案§3和发现基线。旧行为基线及新增行为的本地定向证据分别见 §16。合成脚本覆盖受控服务与路由，实际模型效果仍待测。

本Spec入口调用链：

```mermaid
flowchart LR
  Questions[多科题目与原图] --> Service[错题用例服务]
  Service --> Policy[独立核对及授权]
  Service --> Data[错题 作答 来源 收据]
```

## 3. 目标行为与顺序

1. 错题输入改为逐题subject，批次学科只是可选提示；未知/未配置学科请家长选择，不因整批科目错误拒绝其他有效题。
2. 消费01题层，按source mode隔离parent指定、teacher批注、主动assisted；不把普通学习材料隐式送去独立判题。
3. 独立抄读statement/answer/working/teacher_annotation/correction与原图，缺失not_present和模糊uncertain分开。老师覆盖原答不得伪造原答，邻题叉号不归本题。
4. answer/process verdict分列；教师判断与独立验算冲突进入待核，不悄悄覆盖教师。保留原assisted默认关闭与权限/租约写回检查。
5. 输出可核首错/小问继承/内容块；数学只见错答案则first_error=null/error_kind=unknown；不生成粗心、薄弱、偶发、掌握判断。
6. 以同一规范知识身份归类，未匹配仍保留独立错题与来源；02模板可提供分栏study，但不能冒充学生原答。
7. 同图复现不增加独立证据；Question/Attempt分离、重试仅未决、人工纠正仅指定作答，已确认学习/复习不回滚。
8. 家长订正作为独立事实（与08配合），不等于掌握或复习完成。旧整理字段不重释；默认review_state继续现有3B正常排期投影。

```mermaid
sequenceDiagram
  participant U as 主动提交家长
  participant S as 错题服务
  participant P as 独立核对适配
  U->>S: 按指定/错标/assisted提交
  S->>P: 只向允许范围发起独立抄读/求解
  P-->>S: 核验题键、原答、冲突与租约
  S-->>U: 逐题收录/待核/补图/排除回执
```

## 4. 范围、不变量和消费边界

- 非目标：不增加整卷评分/正确率/排名/薄弱画像、不对历史材料补判；不独立五轮排期、不直接创建已学或反馈。
- 必须保留：家庭/孩子服务端scope、当前权限与归档/清理守卫；AI只是提案；判题仅既有主动assisted例外；不判断掌握/打分；模型不定日期；手动录入/反馈；occurred_at和created_at分开。
- 知识定义确认、错题收录、已学确认和复习反馈各有独立语义；一次操作不能隐式授予其他写权。
- 本session不是唯一工作者，不回退他人改动。公共DTO归00、迁移/全局装配归10、records主宿主和共享组件归07，其余仅按§9拥有路径改动。

## 5. 领域、数据和状态

保留Question/Attempt/Source/KnowledgeLink/Receipt；旧单科批次适配旧subject_id，新批按题记录。旧null不能迁成“确认空白”；首错等未知保持legacy_unknown。模型变更与迁移脚本由10串接。

```mermaid
stateDiagram-v2
  [*] --> transcribed
  transcribed --> recorded: 错标/指定或核实错误且授权有效
  transcribed --> needs_review: 冲突/不确定保留家长处理
```

此图表示本能力的主要状态，任务终态/重试/取消/冲突以及题、提案、正式记录的分离遵守公共合同§7。实施前在各自严格枚举中覆盖所有非法转换；已正式提交的数据不被未确认提案修改。

## 6. 接口、失败与重试

沿用MISTAKE-RECEIPT/DECIDE和逐次作答ID；批量核对输出逐题subject、状态和来源。家长确认收录与确认学习仍分开的命令/收据。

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

- 推荐：05错题session；mistakes/及agent_processing/mistake*；消费公共题与内容合同，不修改07共享组件。数据/接口方向见公共合同§1，跨域只走合同/服务，具体实现不进router。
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
- Architecture confirmation: EDU-MP-ARCH-01、EDU-CONTRACTS-02 及已批 03 增量。10 负责迁移、安全门禁和装配，原执行器默认禁用策略保持。

## 9. 预期文件变更、替换与所有权

以[执行记录](../education/EDU-SESSION-EXECUTION-20261212.md)获批分工为准。下表记录实际落点。新增 DTO 由 00 持有。

| 文件/路径 | 动作 | 原因/职责 |
|---|---|---|
| `apps/api/src/push_kids/mistakes/intake.py` | modify | 旧单科守卫与新用例具名导出，TP-04、05 |
| `apps/api/src/push_kids/mistakes/models.py` | modify | 旧表可空科目与延迟读取版本，TP-01、04 |
| `apps/api/src/push_kids/mistakes/education_models.py` | add | 05 三张新表及同租户 FK，TP-01、05、06。只用表名引用上游，10 注册 |
| `apps/api/src/push_kids/agent_processing/mistake_jobs.py` | 按需 | 仅新旧任务分流，TP-04、05。worker/pipeline 归 10 |
| `apps/api/src/push_kids/mistakes/education_intake.py` | add | 上传占位、识别、家长决定、重试、编辑失效与撤未决，TP-01、04..06、C01 |
| `apps/api/src/push_kids/mistakes/education_checks.py` | add | 逐题写回、锁和来源，TP-01..06、C01。同事件重复页按已核父干、父图与本题物理证据比对 |
| `apps/api/src/push_kids/mistakes/education_queries.py` | add | 结果、按次回看、列表与现有知识关联，TP-01..03、06 |
| `apps/api/src/push_kids/mistakes/schemas.py` | unchanged | 旧 DTO 保持，消费 00 的 education_contracts |
| `apps/api/src/push_kids/agent_processing/mistake_extraction.py` | modify | 区分stage命名空间并消费题目层。TP-02 核验独立求解所需图证，发布前复用相同准入 |
| `apps/api/src/push_kids/agent_processing/mistake_{verification,evidence}.py` | unchanged | 复用旧核验与模型响应边界，TP-01..04 |
| `apps/api/src/push_kids/mistakes/{assisted,service}.py` | 按需 | 逐题策略、保存与按次动作，TP-01..06。TP-06 两条撤回在题锁内先锁其余作答中最新一条，再按指定作答删除，核受影响行数 |
| `apps/api/src/push_kids/mistakes/{queries,sources,router}.py` | 按需 | 原回看、共享媒体保留和已批错题路由，TP-04..06 |
| `tests/integration/test_education_mistakes.py` | add | 多科、批注、部分成功、纠正、取消、清理与无学习副作用。TP-06 覆盖撤回计数矛盾、同秒顺序和登记前锁读 |

原 `intake` 和 `queries` 的 Education 函数已移除原位置主体，保留具名入口。[拆分比对](../evidence/education-20261212/EDU-05/SPLIT-02.json) 记录前后 48 个顶层定义。05 的 `sources.purge_education` 只在原删除 owner 验证冻结后按子到父清三张新表，旧 `purge_data` 继续处理旧表。01 持有取消入口、四版本校验和时钟，05 的取消与编辑回调不另提交。决定发布及撤回通过 01 advance_decision 单次推进，上传冻结与重试分别由 01 freeze_input、queue_retry 推进。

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
| 05-TP-01 / AC-01 | 多科 | 同张语数英错题分别归类并保存，重题号跨页不串答案。 | integration | tests/integration/test_education_mistakes.py |
| 05-TP-02 / AC-02 | 原答批注 | 老师覆盖、邻题叉、乘号、正确答案过程错、空白/遮挡分别处理；保留观察值。 | unit/integration | 错题独立抄读夹具 |
| 05-TP-03 / AC-03 | 首错 | 数学错答案无过程不归因；可见首错引文属于本题；后小问沿用前错不重复归因。 | unit | first_error/parts反例 |
| 05-TP-04 / AC-04 | 权限例外 | 非assisted或默认关闭不独立判未标题；普通学习无判题；跨孩子/旧lease拒写。 | integration/MySQL | 真实事务与任务结果写回 |
| 05-TP-05 / AC-05 | 部分重试 | 部分题成功，坏题/超额/服务失败保持未决；重复上传/重试不增作答或独立证据。 | integration | 结果重放与并发 |
| 05-TP-06 / AC-06 | 纠正副作用 | 撤指定Attempt/标已订正不改LearningRecord/ReviewFeedback/排期；正常3B投影仍正确。 | integration | 现有mistake_review+新增数据库保护摘要 |
| 05-TP-07 / AC-07 | 类型反例质量 | 汉字原笔画、诗词原文、英语句式和数学图形用独立核对的合成金标补齐真实集覆盖空缺；真实图同测05-TP-08；不把参考包示例或历史AI回答当金标/通过。 | live/content | 10固定真实+合成集；家长及独立内容review保留 |
| 05-TP-08 / AC-08 | 真实错题与负例 | M-01..06、P-02、H-01、B-01..08：原答8−6=2/订正8+8=16不混；正确题和空白卷不误收，模糊原答待核对，无过程不臆造首错；未启动assisted的学习入口不判题。 | live/content/integration | [EDU-CORE-TEST-01](../education/EDU-CORE-SKILL-TEST-PLAN-01.md)；独立金标，三次均满足关键门禁 |

- 定向集合含 `tests/integration/test_education_mistakes.py`、`tests/unit/test_assisted_mistake_check.py`、`tests/integration/test_mistake_review.py` 及相关旧版回归。完整命令与实际结果见 §16。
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

- [既有行为基线](../evidence/education-20261212/EDU-05/EVD-05-BASELINE-01.md)的 54 项既有测试与重号缺口保留；该证据中的合同阻断已由后续批准解除。新切片单独留证。
- 本地初版与定向证据见 [EVD-05-IMPLEMENTATION-02](../evidence/education-20261212/EDU-05/EVD-05-IMPLEMENTATION-02.md)。[租约夹具 03](../evidence/education-20261212/EDU-05/EVD-05-LEASE-03.md) 仅适用该版。
- [独立评审 R1](../evidence/education-20261212/REVIEW-EDU-05-IMPLEMENTATION-R1.md) 为 BLOCK。[修复候选 04](../evidence/education-20261212/EDU-05/EVD-05-R1-04.md) 记录 01 整版定位证明、范围歧义、受限父题、空白与图形核验、同图证据、列表预算和家长补选。[独立复评 R2](../evidence/education-20261212/REVIEW-EDU-05-IMPLEMENTATION-R2.md) 对 05 版确认原 01、02、06、07 及 QM-R1-01 已修，原 03、04、05 和 QM-R1-03 开放，结论 BLOCK。
- [修复候选 06](../evidence/education-20261212/EDU-05/EVD-05-R2-06.md) 仅接续原 03、05 的缺图和父子格重复。R1-04 的 AI 独立参考未持久化，完整行为仍失败。载体按 00 具名修订和新批准处理，不借家长错因和卷面答案。真实执行器仍关闭，末版双库、独立复评、内容、原生及交付待办。
- [撤回事务证据 05](../evidence/education-20261212/EDU-05/EVD-05-QM-05.md) 覆盖原 TP-06。隔离 MySQL 5.7.44 可重复读下，追加后撤回的四个组合修后保留手填作答。并发同键仍可能返回 404，QM-R1-03 待 00 和 10 核准重放合同后接续，未实施题级投影。未独立复评或交付。
- 当前事实合并计划：协调session按实际diff核对并修改受影响Feature正文、Behavior Catalog、Architecture、UI current-state、API、EVD与发布文档；删除被替代的当前描述，保留历史证据及原批准快照。
- 与当前代码/文档关系：旧 FEAT-017 / BHV-048 的主动授权及 3B 继续适用。旧单科、result_json 及“没有新增表”限定原协议，当前新增三表与逐题投影随协调会话合入架构和 Feature 正文。UI05 的在途事实未改。
- EVD位置：`specs/evidence/education-20261212/EDU-05/`，含批准原件、本地基线、拆分比对、实现证据及路径快照。
- Review / deployment / client upload: R2 BLOCK、06 尚未独立复评 / NOT_DELIVERED / NOT_UPLOADED。
- 模型/档位/速度与用量：本轮主会话元数据以客户端为准，未派实施子代理；token明细未提供，收益NOT_MEASURED。

## 17. 完成门禁与生命周期

当前 APPROVED；具体合同已冻结，开发中，保持 specs/active；没有云交付，不得记 DONE。
实施后须逐TP真实记录、必要独立Review、文档冲突核对和旧路径清退；对应端经匹配源码的云交付才DONE并迁completed。两端分别核对，验收缺项独立保留；取消则写理由迁rejected，不把本地通过当DONE。

## 18. 修订历史

| 日期 | Revision | 变更 | 批准 |
|---|---|---|---|
| 2026-12-12 | EDU-05-SPEC-01 | 依据Education迁移参考、当前本地事实与本轮Q1/Q2决定拆分 | DRAFT，未批准实施 |
| 2026-12-12 | EDU-05-SPEC-02 | 核心 Skill 测试附件与已批错题范围，按 02 / 03 具体合同补实际落点和本地证据 | APPROVED，见首部与执行记录，交付未完成 |
