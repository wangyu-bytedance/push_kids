# EDU-01 — 多图多学科的逐题拆解与原图证据

- Status: APPROVED
- Spec revision: EDU-01-SPEC-02
- Revision 02：按用户新增真实图片/PDF/历史材料要求，增补[核心Skill测试合同 EDU-CORE-TEST-01](../education/EDU-CORE-SKILL-TEST-PLAN-01.md)。素材登记已执行，完整金标待复核、模型效果与原生NOT_RUN；当前研发批准包含本测试门槛，生产实施仍受下面就绪前置约束。
- Architecture revision: EDU-MP-ARCH-01；[公共合同](../education/EDU-CONTRACTS-01.md) EDU-CONTRACTS-02 / ADR-EDU-00-02 及 [03 增量](../evidence/education-20261212/EDU-00/EDU-00-SPEC-03.md)（APPROVED，FROZEN）
- Risk: R2；Created 2026-12-12，Last updated 2026-12-13。
- Spec owner / approver: 产品负责人；Implementer: 01材料session；material_analysis业务/模型及agent_processing新增question_*文件。旧pipeline/worker公共接线由10集成。
- Reviewer: reviewer独立上下文；Verifier: 该session执行定向验证，10汇总真实链及内容/原生/交付证据。
- User confirmation: 用户于2026-12-12明确要求“你可以在codex中创建这些spec 的 session 并且并发研发吗？使用6.3 Astar high”，批准当前具名修订及EDU-MP-ARCH-01的主范围研发；[授权与就绪边界](../education/EDU-SESSION-EXECUTION-20261212.md)。不授权未来Spec修订、未冻结合同、新DREV或发布。
- Implementation readiness: 2026-12-12 用户在主会话对集中包“全部同意，你来协调 并完成整个工作。 但前还有一个session正在改UI。”。[授权](../education/EDU-SESSION-EXECUTION-20261212.md)及[冻结原件](../evidence/education-20261212/EDU-00/FROZEN-02.sha256)已核。允许按 02 具体合同实施 §9 领域范围；公共 DTO 由 00 交付，10 接线。没有授权实际资料外发、计费或发布。
- 03 接线批准见[执行记录末节](../education/EDU-SESSION-EXECUTION-20261212.md)。用户明确“批准上述03修订及对应接线，继续实施”。[冻结清单](../evidence/education-20261212/EDU-00/FROZEN-03.sha256)含呈审原件。01 承接上传中占位、材料发布、取消时钟和唯一 cancelPending 入口。04、05 分别处理两域未决项，10 装配、失效作业和兼容门禁。R3 增量由主会话组织独立评审。
- Affected Feature IDs: FEAT-001、FEAT-016、FEAT-017
- Feature baseline: FEAT-001-20261212-3456-01 / INTAKE-01，FEAT-017-20261212-3456-01 / STATE-02，FEAT-014-20261212-3456-01，FEAT-016-STATE-20261212-INTAKE-01；仅适用本Spec列出的Feature。
- Feature current-state documents: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md)、[FEAT-017](../../docs/domain/features/FEAT-017-mistake-notebook.md)、[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md)、[FEAT-016](../../docs/domain/features/FEAT-016-learning-photo-crop.md)；[版本绑定发现基线](../references/education-20261212/DISCOVERY-BASELINE.json)。
- Feature merge owner: 协调session；本session回传替换旧正文/新事实/证据清单。
- Target release: 未定；本轮没有发布授权。Development / verification / cloud delivery: LOCAL_PARTIAL / PARTIAL / NOT_DELIVERED。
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

**问题：**当前学习阶段直接提知识候选，缺少所有后续都能复用的题目与小问中间层；错题转录上限20且批次科目固定，跨页/重号/漏题难审计。

**可观察结果：**一次上传多图后得到可分页核对的题目清单，每题独立分科、定位、标明缺失材料；其他题不因一题模糊而消失。

**依赖：**00公共契约已冻结；不依赖MCP成功，可用合同夹具独立验收。

## 1. 事实、决定、假设与未决

- 事实入口：agent_processing/stage_contracts.py MaterialResult/ConsolidatedResult；mistake_extraction.py Readings；FEAT-016本机裁剪和9图上限。
- 当前事实：来源包是Web迁移参考；两个r2均处验证阶段，未证明在本项目实际模型/数据库/小程序可用。
- 已确认决定：原始风格先验证；保留当前错题正常复习、独立五轮另议；教材缺记录只由家长确认补录，默认未选/不复习。见总方案用户Q1/Q2答复记录。
- 本Spec当前具名修订主范围已获上述用户研发批准，具体合同仍以00另行完成并获批的冻结版本为准；新增边界或范围变化须新修订，不追认未给出的细节。
- 假设：保持现有FastAPI、SQLAlchemy、SQLite开发与MySQL5.7兼容、原生小程序；换栈不在范围。实际Schema/配置由10盘点。
- 已确认 00 题键/坐标/分片合同 02；真实模型准确率和原生回看尚未运行，由10汇总独立验收。
- 与并行任务：收尾观察UI-INTERACTION-SPEC-04 / ARCH-02已独立APPROVED并实施中，其批准只覆盖自己的范围。本session保留并复用其最终教材目录/学期/普通录入交互，交叉修改由协调session合并；Education主范围已获本轮研发批准，00 合同 02、03 与 07/08 本次 DREV 已按执行记录获批，UI05 在途路径继续隔离。普通新录入默认今天、教材只在设置逐科配置；历史补录的日期和章节进度是独立流程。

## 2. 当前行为和证据

当前运行/本地/交付的区别及逐文件哈希见总方案§3和发现基线。上述源码证明现有数据形状/调用边界，发现时仅有源码证据。本地行为验证见 §16，尚无整链和云交付结论。沿用对应已批Spec和EVD作为历史基线，新增差异必须新证据。

本Spec入口调用链：

```mermaid
flowchart LR
  Entry[学习或错题材料] --> Service[材料题目服务]
  Service --> Policy[分片及证据校验]
  Service --> Data[有版本题与来源]
```

## 3. 目标行为与顺序

1. 先按页阅读顺序识别题/小问/共用题干，再对题目判学科并提取事实。学科是逐题事实；批次提示不能覆盖实际证据，歧义交家长。
2. 服务端分配稳定question_id；display_locator重复不冲突；跨页同题关联多来源，共用图形和题干可被子题引用。
3. 按20题分片，批次预算100题/400目标提案与00一致；超额有needs_split/continuation和已处理范围，不静默截断。单片目标超过4时继续拆，不能丢独立目标。
4. 保存原题/原答/过程/批注的独立转写来源，不在普通学习识别中判对错。标记缺失条件、不可读、不含学习目标分别处理。
5. 改题/调科/重分小问触发revision，失效依赖它的未确认知识/错题提案；已正式确认历史保持原快照。
6. 复用现有durable job/lease/checkpoint机制；重试只重跑失败题片；取消/失效租约禁止迟到写回。

```mermaid
sequenceDiagram
  participant U as 家长
  participant S as 材料服务
  participant P as 题目执行器
  U->>S: 上传并结束材料收集
  S->>P: 分片转录和逐题分科
  P-->>S: 校验题键和来源后持久化
  S-->>U: 返回有序题目与未决原因
```

## 4. 范围、不变量和消费边界

- 非目标：不分配永久知识身份、不确认已学、不改变错题判题授权、不生成复习日期；不新增独立后台线程。
- 必须保留：家庭/孩子服务端scope、当前权限与归档/清理守卫；AI只是提案；判题仅既有主动assisted例外；不判断掌握/打分；模型不定日期；手动录入/反馈；occurred_at和created_at分开。
- 知识定义确认、错题收录、已学确认和复习反馈各有独立语义；一次操作不能隐式授予其他写权。
- 本session不是唯一工作者，不回退他人改动。公共DTO归00、迁移/全局装配归10、records主宿主和共享组件归07，其余仅按§9拥有路径改动。

## 5. 领域、数据和状态

新增材料/页/题/来源版本模型按00冻结ER；只引用现有私有media。旧提交允许没有结构题层，展示legacy来源；不得事后编造旧题框。

```mermaid
stateDiagram-v2
  [*] --> queued
  [*] --> uploading
  uploading --> queued: 核对授权、数目、页序并冻结
  queued --> processing: 租约有效
  processing --> partial: 分片有缺图或歧义
  processing --> ready: 完整提案
  processing --> failed: 无可用结果
  failed --> queued: 仅可恢复失败
  partial --> queued: 仅可重试未决片
  ready --> partial: 仍有余量
  ready --> committed: 全部处理
  partial --> committed: 全部处理
  ready --> stale: 更正产生新输入
  partial --> stale: 更正产生新输入
  uploading --> cancelled
  queued --> cancelled
  processing --> cancelled
  ready --> cancelled
  partial --> cancelled
```

此图表示本能力的主要状态，任务终态/重试/取消/冲突以及题、提案、正式记录的分离遵守公共合同§7。实施前在各自严格枚举中覆盖所有非法转换；已正式提交的数据不被未确认提案修改。

## 6. 接口、失败与重试

实现00的MAT-READ/MAT-EDIT及题目阶段provider口径。scope在服务端核验；原图按需短时授权，坐标必须可映射回实际提交版本。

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

- 推荐：01材料session；material_analysis业务/模型及agent_processing新增question_*文件。旧pipeline/worker公共接线由10集成。数据/接口方向见公共合同§1，跨域只走合同/服务，具体实现不进router。
- 共享抽象：题源语义归material_analysis，内容模板归knowledge，确认语义归learning，provider适配归agent_processing；无新common/utils。相近UI只在共同内容语义相同时消费07组件。
- 架构图：

```mermaid
flowchart TD
  Interface[本Spec入口与传输适配] --> App[本能力应用服务]
  App --> Domain[纯政策与公共DTO]
  Adapter[存储或provider适配] --> Domain
```

- 不采用只换提示词/页面：不能解决题键、权限、并发和历史兼容。不采用整库整站重写：增加无关迁移与回归成本。
- 2026-12-13 R2 修复沿用原片账和原事务。首个失败片不能代表整批硬限，提案时钟及显示错误也不能界定重试范围。终结先核全部未成功状态，重试以当前输入已登记的片号、原摘要、代际及累计领取次数为准。原始失败原因保留在分片行。[前提反证与复验](../evidence/education-20261212/EDU-01/EVD-EDU-01-R2-07.md)。
- 代价：需先固定合同、保持短兼容窗口并补独立Review；收益是每个领域能单独验证，错误有明确owner。边界失效或出现环时回到00/架构修订。
- 扩展政策：类型模板和MCP adapter为open，owner/注册/版本/隔离/资源/安全/观测/合同测试/移除规则见公共合同§10；新增学段closed；其余主题与独立错题排期deferred。新增扩展不得deep import或修改无关领域。
- Architecture confirmation: EDU-MP-ARCH-01，按上述用户研发指令获批主范围。02 与 03 获批落点见顶部。其余边界不扩展。

## 9. 预期文件变更、替换与所有权

本地新增路径按领域归属实施。材料包内包含 models、access、books、nodes、queries、evidence、execution、location、target_completion、edits、cancellation、service 和 router。location 负责定位范围，target_completion 在原 edu_runs 表绑定受信宿主已核的全批目标清单，无新增表或客户端字段。公共 contracts 由 00 独占。

| 文件/路径 | 动作 | 原因/职责 |
|---|---|---|
| `apps/api/src/push_kids/material_analysis/` | add local (contracts除外) | 材料/题目/来源版本、分页读取、更新与失效服务 |
| `apps/api/src/push_kids/agent_processing/question_extraction.py` | add local | 逐页/逐题provider适配与分片 |
| `apps/api/src/push_kids/agent_processing/question_validation.py` | add local | 题键、原文与坐标/页归属校验 |
| `apps/api/src/push_kids/agent_processing/pipeline.py` | integration request to10 | 接到已有学习提取前，替换对应重复转写段 |
| `tests/unit/test_question_segmentation.py` | add local | 纯分片/坐标/题键反例 |
| `tests/integration/test_material_analysis.py` | add local | 租约、取消、版本、scope和分页 |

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

| TP / AC | 场景 | 必须观察的结果 | 层级 | Case/文件 |
|---|---|---|---|---|
| 01-TP-01 / AC-01 | 混科重号 | 一张语数英混合页+另一页重复第1题，输出各自题键/学科/页源；无跨题原答。 | integration | tests/integration/test_material_analysis.py |
| 01-TP-02 / AC-02 | 跨页小问 | 跨图共享题干和图示只属于正确父题；原图回看命中正确位置。 | unit/native | 坐标变换独立期望+07/08宿主几何 |
| 01-TP-03 / AC-03 | 部分失败 | 一道遮挡、一题缺图、一道通知，其余可读题继续；缺材料不报服务失败/全对。 | integration | 分片故障注入 |
| 01-TP-04 / AC-04 | 预算续取 | 21题分成受控片，101题明确超额/续处理；每次题/目标计数可核查。 | unit/contract | 20/21/100/101边界 |
| 01-TP-05 / AC-05 | 版本安全 | 重分题/换孩子/新材料后旧任务不可写回；重复提交/恢复不重复题源。 | integration/MySQL | scope+lease+retry并发案例 |
| 01-TP-06 / AC-06 | 旧入口 | 旧手动学习、错题指定题号/区域、裁剪后上传保持；旧无框图按legacy展示。 | integration/frontend | 现有intake/crop/mistake基线 |
| 01-TP-07 / AC-07 | 真实材料分题 | K-01/K-07、P-01..04、M-03..06、B-01..04：完整作答单元/跨页共享题干/重号分科与证据框按冻结金标评分，PDF页脚不当来源键，无静默截尾。 | live/content/native | [核心测试方案](../education/EDU-CORE-SKILL-TEST-PLAN-01.md)及66图资产；10汇总 |

- 定向命令（实际参数和运行记录见 §16）：`uv run pytest tests/unit/test_question_segmentation.py tests/integration/test_material_analysis.py -q`。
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

- 本地实现了学习与错题共用的题源适配、不可变图文证据、跨片父题校验、逐题分科与纠正、分片租约、预算和版本保护。03 使用独立 BatchSnapshot。取消只写未决范围，先验证发起人和四个版本，回调与操作登记同事务，失败整次回滚。
- [既有 Baseline](../evidence/education-20261212/EDU-01/EVD-EDU-01-BASELINE-01.md)保留原结论。[本轮实现、测试、风险与交接](../evidence/education-20261212/EDU-01/EVD-EDU-01-IMPLEMENTATION-03.md)及[快照](../evidence/education-20261212/EDU-01/implementation-03c.sha256)逐项区分本地已测和未测范围。
- 依执行记录的既有清理兼容分工，01 仅提供已冻结档案或整户的材料七表事务参与端口。10 原 worker 核原删除授权和版本，先清上游引用。无新增清理入口。教材由调用方持有的公共 BookSnapshot 类型校验，材料层不导入知识或学习域，缺绑定不推断单元或目录。取消后仅允许已存收据的受限范围校验。
- 文档核对与交接由主协调统一合并 FEAT-001/016/017、Behavior Catalog、Architecture 和 API。现有已上线事实继续适用于旧路径。新域本地能力、关闭的写入口与待联调流水线单列，不把旧路径写成已替换。未改 UI 或发布流程。
- 独立审查 R1 为 BLOCK。旧版完整送审原件保留，按四项发现修复跨页来源、显式空白、预算终结和未知失败片重试。当前增量见[复验记录](../evidence/education-20261212/EDU-01/EVD-EDU-01-REMEDIATION-04.md)及[接线更正](../evidence/education-20261212/EDU-01/handoff-04.md)。10 传完整定位计划，04 在每片自动写前同锁复核授权。05 按完整单元消歧并校验实际共享来源。未通过独立复评前保持阻断。
- C01 [取消和改题的原批次传递](../evidence/education-20261212/EDU-01/EVD-EDU-01-C01-05.md)复用原学习钩子。01 在已锁输入上取批次 ID，04 复用原受限操作登记，10 注入登记服务。未改变客户端合同、原四版本保护、错题钩子或权限。
- 自动保存前，01 要求定位已完整且本输入、本次提案有受信宿主逐片核过的[目标完成证明](../evidence/education-20261212/EDU-01/EVD-EDU-01-TARGETS-06.md)。04 每片用 03 的原始跨科顺序复验。缺原始生成终结依据、重启丢计划或已登记目标仅能证明前缀时，10 不得以现存清单反推预期或启用自动保存。未新增恢复数据或开启真实执行器。
- [独立审查 R2](../evidence/education-20261212/REVIEW-EDU-01-IMPLEMENTATION-R2.md) 确认 R1-01、02 和原 03 自动写入反例修复。R1-04 零题分支和新增 R2-01 混合失败的两项 MAJOR 为 REQUEST_CHANGES。本地修复与定向复验见 [07 记录](../evidence/education-20261212/EDU-01/EVD-EDU-01-R2-07.md)。恢复方案草稿不在此版范围。
- Review / deployment / client upload: R2 REQUEST_CHANGES，独立第三轮待主会话安排 / NOT_DELIVERED / NOT_UPLOADED。
- 模型/档位/速度与用量：本轮主会话元数据以客户端为准，未派实施子代理；token明细未提供，收益NOT_MEASURED。

## 17. 完成门禁与生命周期

当前APPROVED；合同 02 与 03 已冻结，实施与接线验证中，保持 specs/active；没有云交付，不得记DONE。
实施后须逐TP真实记录、必要独立Review、文档冲突核对和旧路径清退；对应端经匹配源码的云交付才DONE并迁completed。两端分别核对，验收缺项独立保留；取消则写理由迁rejected，不把本地通过当DONE。

## 18. 修订历史

| 日期 | Revision | 变更 | 批准 |
|---|---|---|---|
| 2026-12-12 | EDU-01-SPEC-01 | 依据Education迁移参考、当前本地事实与本轮Q1/Q2决定拆分 | DRAFT，未批准实施 |
| 2026-12-12 | EDU-01-SPEC-02 | 核心用例与真实材料验收，接续已批具体合同 02 | 用户具名研发与集中包批准，见顶部 |
| 2026-12-12 | EDU-01-SPEC-02 / EDU-CONTRACTS-03 | 取消时钟、上传与终态守卫、单入口分工，更新本地事实 | 主会话本次具名批准及执行记录 |

