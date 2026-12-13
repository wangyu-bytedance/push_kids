# EDU-00 — 公共契约、数据关系与兼容边界

- Status: APPROVED
- Spec revision: EDU-00-SPEC-03，继承已批 02，叠加 [03 具名增量](../evidence/education-20261212/EDU-00/EDU-00-SPEC-03.md) C01–03 及对应接线。
- Approval 03: APPROVED。2026-12-12 产品负责人在主会话明确答复“批准上述03修订及对应接线，继续实施”。绑定 EDU-CONTRACTS-03、ADR-EDU-00-03 和[呈审快照及生效记录](../evidence/education-20261212/EDU-00/FROZEN-03.md)。只替换增量范围，02 旧客户端形状保留。
- Architecture revision: EDU-MP-ARCH-01 主范围，[ADR-EDU-00-02 及 03 与公共合同](../education/EDU-CONTRACTS-01.md) EDU-CONTRACTS-03（APPROVED / FROZEN，沿用原文件路径）。
- Risk: R3；Created / Last updated: 2026-12-12。
- Spec owner / approver: 产品负责人；Implementer: 00契约session；公共合同文件独占。领域实现session只消费或提变更请求。
- Reviewer: critical_reviewer独立上下文；Verifier: 该session执行定向验证，10汇总真实链及内容/原生/交付证据。
- User confirmation: APPROVED。2026-12-12，产品负责人在主会话 `01a26a79-95b8-7072-b835-04c4c4af60c2` 对集中审阅包原话“全部同意，你来协调 并完成整个工作。 但前还有一个session正在改UI。”。见[执行记录](../education/EDU-SESSION-EXECUTION-20261212.md)和[冻结清单](../evidence/education-20261212/EDU-00/FROZEN-02.sha256)。绑定 EDU-00-SPEC-02、EDU-CONTRACTS-02、ADR-EDU-00-02 和 §7 预算保护。未授权计费、真实材料外发或发布。
- Historical approval: 产品负责人于 2026-12-12 在主会话明确要求“你可以在codex中创建这些spec 的 session 并且并发研发吗？使用6.3 Astar high”，仅批准 [EDU-00-SPEC-01 原稿](../evidence/education-20261212/EDU-00/EDU-00-SPEC-01.txt) 和 EDU-MP-ARCH-01 主范围研发。[授权与就绪边界](../education/EDU-SESSION-EXECUTION-20261212.md) 保持。
- Implementation readiness: 公共 DTO、port 和定向合同验证已具备前置。实际迁移、全册来源、补偿和消费方新增路径由各 owner 另核。
- Affected Feature IDs: FEAT-001、FEAT-014、FEAT-016、FEAT-017
- Feature baseline: FEAT-001-STATE-20261212-UI-INTERACTION-04-BACKEND / 3456-01 / INTAKE-01，FEAT-017-20261212-3456-01 / STATE-02，FEAT-014-20261212-3456-01，FEAT-016-20261212-MISTAKES-01 / INTAKE-01。仅本地观察，交付另核。
- Feature current-state documents: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md)、[FEAT-017](../../docs/domain/features/FEAT-017-mistake-notebook.md)、[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md)、[FEAT-016](../../docs/domain/features/FEAT-016-learning-photo-crop.md)；[版本绑定发现基线](../references/education-20261212/DISCOVERY-BASELINE.json)。
- Feature merge owner: 协调session；本session回传替换旧正文/新事实/证据清单。
- Target release: 未定；本轮没有发布授权。Development / verification / cloud delivery: LOCAL_IMPLEMENTATION / PARTIAL / NOT_DELIVERED。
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

**问题：**现有学习按材料提知识点，错题按批次锁科目，双方来源/选区/知识模型不同。若各 session 自行扩展，会出现串题、DTO 分叉、循环依赖及数据库迁移冲突。

**可观察结果：**固定所有流程共同使用的题键、来源、目标/身份/考点、模板、分科、补录与确认状态；各 session 用同一版本夹具独立开发。

**依赖：**总方案与 EDU-MP-ARCH-01 的具体边界确认；这是其余 session 交换数据前的第一步。

## 1. 事实、决定、假设与未决

- 事实入口：agent_processing/stage_contracts.py、contracts.py；knowledge/catalog_contracts.py、identity_models.py；mistakes/models.py、schemas.py；learning/intake_models.py；参考包两套 locate Schema。
- 当前事实：来源包是Web迁移参考；两个r2均处验证阶段，未证明在本项目实际模型/数据库/小程序可用。
- 已确认决定：原始风格先验证；保留当前错题正常复习、独立五轮另议；教材缺记录只由家长确认补录，默认未选/不复习。见总方案用户Q1/Q2答复记录。
- 02 采用获批 [OpenAPI 字段表](../evidence/education-20261212/EDU-00/EDU-CONTRACTS-02.openapi.json)、[样例](../evidence/education-20261212/EDU-00/examples-02.json) 及合同正文。其他 owner 的路径不随之扩大。
- 假设：保持现有FastAPI、SQLAlchemy、SQLite开发与MySQL5.7兼容、原生小程序；换栈不在范围。实际Schema/配置由10盘点。
- 未决及阻断：原 BLOCKER 所需的路由、字段、ER、索引、预算、兼容与反例已列入 02 并完成确认冻结。真实全册来源、跨域覆盖时钟与补偿、10 迁移接线和计费预算需分别按交接解决。
- 与并行任务：收尾观察UI-INTERACTION-SPEC-04 / ARCH-02已独立APPROVED并实施中，其批准只覆盖自己的范围。本session保留并复用其最终教材目录/学期/普通录入交互，交叉修改由协调session合并；Education主范围已获本轮研发批准，00 具体合同和新 DREV 独立获批。普通新录入默认今天、教材只在设置逐科配置；历史补录的日期和章节进度是独立流程。

## 2. 当前行为和证据

当前运行/本地/交付的区别及逐文件哈希见总方案§3和发现基线。先前源码盘点只说明原始数据形状与调用边界。新增合同的局部测试和其余待验内容见[实施证据](../evidence/education-20261212/EDU-00/IMPLEMENTATION-03.md)。

本Spec入口调用链：

```mermaid
flowchart LR
  Consumer[学习与错题消费者] --> DTO[唯一版本的严格公共DTO]
  DTO --> Policy[领域合同与校验]
  DTO --> Data[题目与来源快照]
```

## 3. 目标行为与顺序

1. 完成公共合同提案中的字段类型、长度、空值、唯一键、分页、错误码、capability、路由/DTO与示例，形成可执行Schema；将“功能ID草案”收敛为具名API后才能批准实施。
2. 明确新 material_analysis、curriculum_progress 模块及既有 knowledge/learning/mistakes 的数据所有权；给出字段级实体关系、签名版本/映射、FK/索引、保留/删除语义。
3. 题/小问与target多对多、跨页来源、多个目标聚合一身份；全部保留题键与不可变证据。公共结构不含具体模型提示词。
4. 冻结跨session契约夹具：多科同页、同题重号、汉字诗词词句型数学、未匹配/服务失败、补录、并发/幂等、旧草稿。
5. 将schema/DTO改动单独提交；10分配唯一迁移链。所有后续契约修改由00出兼容性评估及受影响Spec修订。

```mermaid
sequenceDiagram
  participant U as 协调session
  participant S as 契约owner
  participant P as 消费者session
  U->>S: 提交场景及已有结构
  S->>P: 发布带版本schema与合成夹具
  P-->>S: 消费者按同一夹具生成适配
  S-->>U: 冲突退回契约修订
```

## 4. 范围、不变量和消费边界

- 非目标：不执行数据迁移、不写学习/错题业务、不调用外部模型/MCP、不实现UI；不一次性重写现有公共contracts.py。
- 必须保留：家庭/孩子服务端scope、当前权限与归档/清理守卫；AI只是提案；判题仅既有主动assisted例外；不判断掌握/打分；模型不定日期；手动录入/反馈；occurred_at和created_at分开。
- 知识定义确认、错题收录、已学确认和复习反馈各有独立语义；一次操作不能隐式授予其他写权。
- 本session不是唯一工作者，不回退他人改动。公共DTO归00、迁移/全局装配归10、records主宿主和共享组件归07，其余仅按§9拥有路径改动。

## 5. 领域、数据和状态

[公共合同 §9](../education/EDU-CONTRACTS-01.md#9-er迁移与兼容) 列出字段、空值、唯一键、FK、索引、清理、签名和旧读策略。模型归各域，Alembic/注册归 10。保留签名与原学习进度，无法证明对应关系的不自动映射。

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> frozen: 字段语义和兼容性获批
  frozen --> superseded: 新修订显式替代旧版
```

此图表示本能力的主要状态，任务终态/重试/取消/冲突以及题、提案、正式记录的分离遵守公共合同§7。实施前在各自严格枚举中覆盖所有非法转换；已正式提交的数据不被未确认提案修改。

## 6. 接口、失败与重试

[公共合同 §8](../education/EDU-CONTRACTS-01.md#8-http游标与并发) 02 定义 45 个 HTTP 路径、47 个操作。03 协商分支增至 46 条路径、48 个操作与 124 个结构，原快照四版本取消、排除选择和按批查收据按顶部增量执行。RESOLVE-TARGETS、公开目录、覆盖与补录正式命令仅为进程内合同。详见 §2–7，含按输入、提案、草稿、选择和收据分别核验的版本。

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

- 推荐：00契约session；公共合同文件独占。领域实现session只消费或提变更请求。数据/接口方向见公共合同§1，跨域只走合同/服务，具体实现不进router。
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
- Architecture confirmation: EDU-MP-ARCH-01 主范围已批准。本次具体合同 ADR-EDU-00-02 见公共合同 §1、§7–9，已批准。10 的迁移、运维、安全和必要路径修订仍独立。

## 9. 预期文件变更、替换与所有权

六个生产合同模块及定向测试已在本地新增。旧 catalog_contracts.py 未修改。原批准路径不涉及全局装配、业务写入或迁移。

| 文件/路径 | 动作 | 原因/职责 |
|---|---|---|
| `specs/education/EDU-CONTRACTS-01.md` | modify | 文件名保持，保留 02 基底与 03 独立协商增量，已冻结 |
| `specs/evidence/education-20261212/EDU-00/` | add | 原稿快照、冻结 OpenAPI 与 03 字段差异、合成案例、回放命令与版本证据 |
| `apps/api/src/push_kids/learning/education_contracts.py` | add approved | 00 持有聚合、收据、覆盖及补录命令 DTO，04 持有服务与事务 |
| `apps/api/src/push_kids/mistakes/education_contracts.py` | add approved | 00 持有逐题交换 DTO，05 持有原适配与领域决定 |
| `apps/api/src/push_kids/material_analysis/contracts.py` | add approved | 题/来源/分科和只读投影严格DTO |
| `apps/api/src/push_kids/knowledge/content_contracts.py` | add approved | 类型化内容schema及身份/显示结构分界 |
| `apps/api/src/push_kids/curriculum_progress/contracts.py` | add approved | 进度提案、选择和补录DTO，不把跨域目录port放在此处 |
| `apps/api/src/push_kids/knowledge/curriculum_directory_contracts.py` | add approved | knowledge拥有公开目录读取port/快照DTO；agent_processing实现，curriculum_progress消费，防反向包依赖 |
| `tests/contract/test_education_contracts.py` | add approved | 共同反例与版本兼容夹具 |
| `apps/api/src/push_kids/knowledge/catalog_contracts.py` | modify only if approved | 有必要时扩展诗词类型；保留旧版本读适配 |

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
| 00-TP-01 / AC-01 | 合同一致 | 所有schema严格拒绝extra；必填/null/空串、单位、主外键引用和cap一致，反例可失败。 | contract | tests/contract/test_education_contracts.py |
| 00-TP-02 / AC-02 | ID归属 | 伪造/重号/漏key、跨题/孩子候选、旧revision引用全部拒绝；不误拒其他合法题。 | contract | 同上；恶意夹具 |
| 00-TP-03 / AC-03 | 旧版本 | 旧learning/mistake payload经显式适配仍保留历史含义；未知新kind安全降级。 | contract/integration | 现有canonical/mistake测试+新增适配案例 |
| 00-TP-04 / AC-04 | 依赖 | 新边界无反向/间接环，pure政策不引入provider/FastAPI。 | static | uv run python tools/check_architecture.py + 边界测试 |
| 00-TP-05 / AC-05 | 预算 | 9图/题片/400目标/64KiB响应及continuation边界，不隐藏截断；实际provider上下文假设留待质量验证。 | contract | 边界夹具 |

- 定向命令为 `uv run --no-sync pytest tests/contract/test_education_contracts.py -q --tb=line`。增量 03-TP-01..03 见[原文 §5](../evidence/education-20261212/EDU-00/EDU-00-SPEC-03.md#5-审核与验证条件)。独立 DTO 测试、服务联调和全链验收分记。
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

- 00 已在本地实现 02 六模块、知识域公开目录读取协议、03 双能力对应的独立 DTO 及反例。旧合同与纯规则 Baseline 38 passed 为首轮历史记录。[实施、失败与待验清单](../evidence/education-20261212/EDU-00/IMPLEMENTATION-03.md)绑定当前局部结果。
- 02 首轮设计输出见 §9 和[历史交接](../evidence/education-20261212/EDU-00/HANDOFF.md)，未产出产品验收通过结论。
- 当前事实合并计划：协调session按实际diff核对并修改受影响Feature正文、Behavior Catalog、Architecture、UI current-state、API、EVD与发布文档；删除被替代的当前描述，保留历史证据及原批准快照。
- 代码与文档关系为合同层本地落地，未把 HTTP 注册、迁移、真实目录、事务、原生或云交付写成现行行为。C01–04 均需按实现版本独立复核。
- EVD位置：`specs/evidence/education-20261212/EDU-00/`。后续实施需按实际版本补证，不能复用本次文档检查替代。
- Independent implementation Review: [R1](../evidence/education-20261212/REVIEW-EDU-00-IMPLEMENTATION-R1.md) REQUEST_CHANGES（2 MAJOR、2 MINOR）。[首批修复](../evidence/education-20261212/EDU-00/IMPLEMENTATION-03-R2.md)及[补充候选](../evidence/education-20261212/EDU-00/IMPLEMENTATION-03-MATH.md)保留原件。[独立 R2](../evidence/education-20261212/REVIEW-EDU-00-IMPLEMENTATION-R2.md)确认 I02–04 局部修复，I01 仍 MAJOR，REQUEST_CHANGES。[最终候选](../evidence/education-20261212/EDU-00/IMPLEMENTATION-03-R3.md)按 §8 重新审查共同前提并验证标签结构与数学式。未更改冻结字段或授权边界，[独立 R3/3](../evidence/education-20261212/REVIEW-EDU-00-IMPLEMENTATION-R3.md) 仍为 REQUEST_CHANGES，I01 MAJOR。[主会话限定恢复](../evidence/education-20261212/EDU-00/I01-RECOVERY.md)仅处理同一纯文本缺陷，待单次指定补充核对，未自动追加轮次，Issue 仍 open。
- Deployment / client upload: NOT_DELIVERED / NOT_UPLOADED。
- 模型/档位/速度与用量：本轮主会话元数据以客户端为准，未派实施子代理；token明细未提供，收益NOT_MEASURED。

## 17. 完成门禁与生命周期

当前 03 为 APPROVED，保留 01、02 的批准与快照。留在 specs/active，未云交付不得记 DONE。
实施后须逐TP真实记录、必要独立Review、文档冲突核对和旧路径清退；对应端经匹配源码的云交付才DONE并迁completed。两端分别核对，验收缺项独立保留；取消则写理由迁rejected，不把本地通过当DONE。

## 18. 修订历史

| 日期 | Revision | 变更 | 批准 |
|---|---|---|---|
| 2026-12-12 | EDU-00-SPEC-01 | 原始拆分及详细合同前置 | 首稿 DRAFT，后由产品负责人按顶部原话批准主范围研发，未批准具体合同 |
| 2026-12-12 | EDU-00-SPEC-02 | EDU-CONTRACTS-02，ADR-EDU-00-02，字段级数据设计、路由、预算与示例，并提议增加 00 的两个 DTO 路径 | 2026-12-12 产品负责人明确批准，见顶部记录 |
| 2026-12-12 | EDU-00-SPEC-03 | EDU-CONTRACTS-03，ADR-EDU-00-03，C01–03 与对应接线 | 产品负责人具名批准，见顶部记录 |
