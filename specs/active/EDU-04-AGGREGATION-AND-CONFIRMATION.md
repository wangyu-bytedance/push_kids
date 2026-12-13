# EDU-04 — 知识相似聚合、批内去重与可靠确认

- Status: APPROVED
- Spec revision: EDU-04-SPEC-02
- Revision 02：按用户新增真实图片/PDF/历史材料要求，增补[核心Skill测试合同 EDU-CORE-TEST-01](../education/EDU-CORE-SKILL-TEST-PLAN-01.md)。素材登记已执行，完整金标待复核、模型效果与原生NOT_RUN；当前研发批准包含本测试门槛，生产实施仍受下面就绪前置约束。
- Architecture revision: EDU-MP-ARCH-01、[公共合同 02](../education/EDU-CONTRACTS-01.md)及[批准增量 03](../evidence/education-20261212/EDU-00/EDU-00-SPEC-03.md)。
- Risk: R3；Created: 2026-12-12；Last updated: 2026-12-13。
- Spec owner / approver: 产品负责人；Implementer: 04身份确认session；knowledge身份主路径和learning提交/编辑/确认；03定义服务不并发改，跨边界变更交owner。
- Reviewer: critical_reviewer独立上下文；Verifier: 该session执行定向验证，10汇总真实链及内容/原生/交付证据。
- User confirmation: 用户于2026-12-12明确要求“你可以在codex中创建这些spec 的 session 并且并发研发吗？使用6.3 Astar high”，批准当前具名修订及EDU-MP-ARCH-01的主范围研发；[授权与就绪边界](../education/EDU-SESSION-EXECUTION-20261212.md)。不授权未来Spec修订、未冻结合同、新DREV或发布。
- Implementation readiness: IMPLEMENTING。2026-12-12 用户批准集中包及“批准上述03修订及对应接线，继续实施”，见[执行记录](../education/EDU-SESSION-EXECUTION-20261212.md)。保留[当前登记前快照](../evidence/education-20261212/EDU-04/EDU-04-SPEC-02-before-contract.txt)，不更改获批门槛。
- Affected Feature IDs: FEAT-001、FEAT-014、FEAT-017
- Feature baseline: FEAT-001-20261212-3456-01 / INTAKE-01，FEAT-017-20261212-3456-01 / STATE-02，FEAT-014-20261212-3456-01，FEAT-016-STATE-20261212-INTAKE-01；仅适用本Spec列出的Feature。
- Feature current-state documents: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md)、[FEAT-017](../../docs/domain/features/FEAT-017-mistake-notebook.md)、[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md)、[FEAT-016](../../docs/domain/features/FEAT-016-learning-photo-crop.md)；[版本绑定发现基线](../references/education-20261212/DISCOVERY-BASELINE.json)。
- Feature merge owner: 协调session；本session回传替换旧正文/新事实/证据清单。
- Target release: 未定。Development / verification / cloud delivery: IMPLEMENTING / PARTIAL / NOT_DELIVERED。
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

**问题：**相似名称不等于相同知识。一次多题识别出重复目标、首次AI定义并发、编辑后归属变化，会重复建知识或复习；当前授权自动保存也须与新确认页兼容。

**可观察结果：**家长按聚合后的知识目标确认，能看到每题来源和全部实际考点；同一身份一份进度，重试不重复，歧义仍可拆开/选择已有。

**依赖：**00、02、03；用01稳定question/target合同，最终联调必须使用真实题层。

## 1. 事实、决定、假设与未决

- 事实入口：CANONICAL-KNOWLEDGE-SPEC-01、AUTO-INTAKE-SPEC-01、KEEP-EDITED-DRAFT-SPEC-01；knowledge/identity.py、catalog_repository.py；learning/intake.py、commit.py、resolutions.py、edit_drafts.py、save_results.py。
- 当前事实：来源包是Web迁移参考；两个r2均处验证阶段，未证明在本项目实际模型/数据库/小程序可用。
- 已确认决定：原始风格先验证；保留当前错题正常复习、独立五轮另议；教材缺记录只由家长确认补录，默认未选/不复习。见总方案用户Q1/Q2答复记录。
- 本Spec当前具名修订主范围已获上述用户研发批准，具体合同仍以00另行完成并获批的冻结版本为准；新增边界或范围变化须新修订，不追认未给出的细节。
- 假设：保持现有FastAPI、SQLAlchemy、SQLite开发与MySQL5.7兼容、原生小程序；换栈不在范围。实际Schema/配置由10盘点。
- 未决及阻断：公共 DTO 和身份规则已获批。生产模型、教材完整快照、全部覆盖版本写入者、混批 worker、真实数据库联调及受保护纠正仍受专门门禁。
- 与并行任务：收尾观察UI-INTERACTION-SPEC-04 / ARCH-02已独立APPROVED并实施中，其批准只覆盖自己的范围。本session保留并复用其最终教材目录/学期/普通录入交互，交叉修改由协调session合并；Education主范围已获本轮研发批准，00 合同 02 和增量 03 已批，UI 以各自获批 DREV 为准。普通新录入默认今天、教材只在设置逐科配置；历史补录的日期和章节进度是独立流程。

## 2. 当前行为和证据

当前运行/本地/交付的区别及逐文件哈希见总方案§3和发现基线。上述源码证明现有数据形状/调用边界，发现时尚未运行新行为测试，当前本地覆盖及缺项见 §16。沿用对应已批Spec和EVD作为历史基线，新增差异必须新证据。

本Spec入口调用链：

```mermaid
flowchart LR
  Targets[同批目标及历史候选] --> Service[学习确认服务]
  Service --> Policy[聚合及授权校验]
  Service --> Data[规范身份 学习发生 收据]
```

## 3. 目标行为与顺序

1. 同科同kind确定性规范化→结构语义分桶→来源支持核验→唯一等价聚合。模型相似只提候选；词义/句式功能/数学条件差异不能用阈值自动抹平。
2. 保留member_target_ids/题源并集及不同考点；重复题源去重，聚合不删除原题。无匹配/歧义/查证失败分别可见。
3. 与历史规范身份做有界检索和确认前再查重，稳定签名+DB唯一键+family/child锁防两位家长并发重复。复用已有Review状态，不重置间隔/反馈。
4. 家长可拆开、选已有、编辑新定义、排除；编辑使匹配结果重核并保存服务端草稿，不丢家长修改。首次AI定义保持明确确认。
5. 保留旧识别并保存的具名授权：只有本批已授权且定义已确认、唯一等价者可自动提交；上传/识别/勾选本身不自动增加新授权。新核对页推荐明确点击批量确认。
6. 逐项保存回执、事务性幂等、部分提交与剩余取消。每次确认最多100项提案；每个chunk原子，允许前chunk成功后后chunk失败，界面以正式收据区分。
7. 给06提供明确补录命令，支持review_opt_in=false仅记学习；不移除已有复习。补录与普通学习授权类型严格区分。

```mermaid
sequenceDiagram
  participant U as 家长或已授权批次
  participant S as 学习服务
  participant P as 知识身份服务
  U->>S: 提交聚合选择与expected_revision
  S->>P: 重新验证等价/权限/新定义确认
  P-->>S: 在同事务复用身份并保存发生与回执
  S-->>U: 返回已保存和剩余待核项
```

## 4. 范围、不变量和消费边界

- 非目标：不根据相似度直接合并历史数据库、不清除旧重复学习、不重算历史排期，不扩大错题自动判题授权。
- 必须保留：家庭/孩子服务端scope、当前权限与归档/清理守卫；AI只是提案；判题仅既有主动assisted例外；不判断掌握/打分；模型不定日期；手动录入/反馈；occurred_at和created_at分开。
- 知识定义确认、错题收录、已学确认和复习反馈各有独立语义；一次操作不能隐式授予其他写权。
- 本session不是唯一工作者，不回退他人改动。公共DTO归00、迁移/全局装配归10、records主宿主和共享组件归07，其余仅按§9拥有路径改动。

## 5. 领域、数据和状态

沿用规范定义/KnowledgeItem/Occurrence/Review和已批收据；AggregateProposal为提案快照。签名升级必须保留旧映射，历史自动合并不在范围。

```mermaid
stateDiagram-v2
  [*] --> proposed
  proposed --> confirmed: 明确选择及唯一身份
  proposed --> conflict: 版本过期/新歧义需保留编辑重选
```

此图表示本能力的主要状态，任务终态/重试/取消/冲突以及题、提案、正式记录的分离遵守公共合同§7。实施前在各自严格枚举中覆盖所有非法转换；已正式提交的数据不被未确认提案修改。

## 6. 接口、失败与重试

LEARN-PREVIEW/CONFIRM与补录public command；operation_id绑定scope+payload+版本，异内容复用409；候选集合只能来自当前服务端快照。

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

- 推荐：04身份确认session；knowledge身份主路径和learning提交/编辑/确认；03定义服务不并发改，跨边界变更交owner。数据/接口方向见公共合同§1，跨域只走合同/服务，具体实现不进router。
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
- Architecture confirmation: EDU-MP-ARCH-01，按上述用户研发指令获批主范围。00/10 集中包及 03 修订已按执行记录批准，未定边界仍须单独确认。

## 9. 预期文件变更、替换与所有权

原路径规划保留，新增授权及实际落点见下表与本轮 EVD。

| 文件/路径 | 动作 | 原因/职责 |
|---|---|---|
| `apps/api/src/push_kids/knowledge/identity.py` | modify | 类型语义等价与必要条件边界 |
| `apps/api/src/push_kids/knowledge/batch_aggregation.py` | add | 批内聚合及可拆解映射 |
| `apps/api/src/push_kids/learning/commit.py` | modify | 确认前复核、幂等收据和事务 |
| `apps/api/src/push_kids/learning/resolutions.py` | modify | 聚合选择/AI首确认/编辑后重查 |
| `apps/api/src/push_kids/learning/edit_drafts.py` | modify | TP-01/04/05 拆分、合并、家长内容覆盖和不可变内容版本，保留旧稿兼容 |
| `learning/service.py` | modify | TP-03..05 旧写与空提案修复隔离教育批次，保留媒体和 0035 兼容 |
| `learning/education_service.py` | modify | 既有冻结删除请求内清理七表，10 管授权和外层事务，独立定义保护归 canonical_cleanup |
| `apps/api/src/push_kids/learning/backfill_commands.py` | add | 06消费的家长补录公共命令 |
| `tests/integration/test_education_confirmation.py` | add | TP-01..07 合成部分，含 C01/C03/C04、FEAT-002 角色变更与 0035 无新表回退 |
| `knowledge/{identity_models,catalog_repository,observed_points}.py` | modify | TP-01..04、07 已核定义映射、实名作用域、考点来源，定义服务仍归 03 |
| `knowledge/{observed_queries,canonical_cleanup}.py` | modify | C04 兼容新旧身份展示、冻结范围保护，排期投影归 10 |
| `learning/{education_models,education_service,education_router}.py` | add | TP-01..07 七表、预览、草稿及既有只读隔离、确认、发生来源、C01/C03；10 持唯一迁移、装配、操作登记 |
| `learning/{education_intake,save_results}.py` | add / modify | TP-03..05 批次、照片冻结和重试适配及片内正式写，调用 01 公开函数与 10 的作业回调，不改 UI05 的 intake.py |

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
| 04-TP-01 / AC-01 | 同批去重 | 不同题的同一字/词义/句式/数学方法聚合一次，证据/考点不漏；同名异义不同目标。 | unit/integration | batch_aggregation+tests/integration/test_education_confirmation.py |
| 04-TP-02 / AC-02 | 跨日复用 | 6和7分合复用一进度，不同日各有学习发生；两个数字同批描述标题不生重复进度。 | integration | 现有KG-MATH回归+新结构输入 |
| 04-TP-03 / AC-03 | 并发幂等 | 双家长同新定义并发、超时重复确认、同键异payload均无重复身份/发生/排期。 | integration/MySQL | 真实隔离MySQL并发测试 |
| 04-TP-04 / AC-04 | 授权 | 新AI定义、歧义、补录未确认时无正式副作用；旧已授权自动保存仍只提交允许目标。 | integration | 允许与拒绝路径数据库断言 |
| 04-TP-05 / AC-05 | 部分保存 | 前chunk成功后失败/取消只处理余量；重开保留家长编辑，旧取消不能清新版本。 | integration/frontend | 收据/编辑/取消竞态 |
| 04-TP-06 / AC-06 | 补录复习 | review_opt_in=false不新增/删除Review；true历史输入只生成当前检查，created_at与occurred_at分开。 | integration | 补录命令数据库断言 |
| 04-TP-07 / AC-07 | 真实重复与非等价 | K-02/K-09、B-03/06/08：同字/同诗/同词来源保全聚合；异功能不误并；文件SHA不同但像素重复不增独立错误；独立真实学习事件保留，未确认不越权。 | live/integration/MySQL | [EDU-CORE-TEST-01](../education/EDU-CORE-SKILL-TEST-PLAN-01.md)；内容与DB前后像分开 |

- 定向测试命令、真实 Red 及分组结果见[证据 02](../evidence/education-20261212/EDU-04/EVD-02.md)。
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

- 2026-12-12 首轮只更新本 Spec 的进度及自身证据。既有 Baseline 两组共 138 passed、9 skipped。隔离 SQLite 补充实验复现描述式分合另建进度、同字分两条提案逆序合并后保存失败。见[证据 01](../evidence/education-20261212/EDU-04/EVD-01.md)和[交接](../evidence/education-20261212/EDU-04/HANDOFF.md)。
- 本地实现及实测见[证据 02](../evidence/education-20261212/EDU-04/EVD-02.md)、[增量 03](../evidence/education-20261212/EDU-04/EVD-03.md)和[引文及完成状态守卫 04](../evidence/education-20261212/EDU-04/EVD-04.md)。真实 MySQL、模型、MCP、原生、真机、独立实现评审及交付未由 04 验证。
- 2026-12-12 增量保持原 TP-03..05。learning/education_service.py 通过 03 target_sources 及 01 get_authorization 校验原始授权、完整定位、全部成功和当前片状态。learning/education_intake.py 未知失败片沿用 01 queue_retry 权限及预算。UI05 交接后的 learning/intake.py 已支持 deferred，复用现行入口，旧专属拒绝与重放未改。[旧卡计数补充候选](../evidence/education-20261212/EDU-04/C04-COUNT-CANDIDATE.md)仍待单独批准。
- 最新局部实现包括原序拆分、同科唯一等价合并、单目标私有内容同身份编辑、逐题引文与诗文冲突校验、教材版本核对、自动授权服务和取消后的本人收据发现。跨身份/科目/证据变更仍须重新解析，自动执行器未开放，受限清理只接原冻结请求。
- [增量 05](../evidence/education-20261212/EDU-04/EVD-05.md)对应首轮独立评审反馈，保留[首轮 19 项原件](../evidence/education-20261212/EDU-04/preserved-04.sha256)。按原 §9 在 learning/education_service.py、education_intake.py、resolutions.py、knowledge/batch_aggregation.py 和原集成测试修正 TP-01..05、07 的批次完整性、同义私有候选、既有普通学习读与确认、C01 原根取消及 SQLite 一致性。未改变 HTTP、公共 DTO、数据表或权限政策。
- 归档档案的旧稿确认可用，改内容时 02 的写保护仍拒绝，合成回归 FAIL。待[受限收尾协议](../evidence/education-20261212/EDU-00/archive-learning-01/EXISTING-LEARNING-SPEC-01.md)获批后再接单次核验。旧卡来源计数仍待[计数协议](../evidence/education-20261212/EDU-00/c04-count-01/EDU-00-C04-COUNT-SPEC-01.md)批准。
- 当前事实合并计划：协调session按实际diff核对并修改受影响Feature正文、Behavior Catalog、Architecture、UI current-state、API、EVD与发布文档；删除被替代的当前描述，保留历史证据及原批准快照。
- 与当前代码/文档关系：04 回传本地实现差异给协调会话，部署和可用范围仍以独立交付证据为准。
- EVD位置：`specs/evidence/education-20261212/EDU-04/`，每条绑定 spec_revision 和 subject_revision。
- [独立首轮 R1](../evidence/education-20261212/REVIEW-EDU-04-IMPLEMENTATION-R1.md) 结论 BLOCK，1 个共享 BLOCKER 和 4 个 MAJOR，保持开放。[增量 06](../evidence/education-20261212/EDU-04/EVD-06.md)记录 R1-01..05 的局部修复与联验。学习域只在非重放照片首次冻结前重新锁读 active 和 deleting，按完整来源映射复核题意及诗行，原候选菜单按已核定义重建。未接[归档核验协议 R2](../evidence/education-20261212/EDU-00/archive-learning-01-r2/EXISTING-LEARNING-SPEC-01-R2.md)或计数端口。
- 2026-12-13 [增量 07](../evidence/education-20261212/EDU-04/EVD-07.md)按[FEAT-002](../../docs/domain/features/FEAT-002-family-collaboration.md)既有只读边界核对 TP-04/05。04 在同一快照重核当前角色，拒绝只读成员访问编辑副本，预览、详情及子页仅展示未编辑原稿和正式已接受项。独立内容地址、客户端降权缓存及跨账号验收仍分属 02、07 与协调会话。无新增权限或合同字段。另见[已学来源分页核证](../evidence/education-20261212/EDU-04/EVD-06-OCCURRENCE-SOURCES.md)。
- Review / deployment / client upload: R1 BLOCK，增量独立复评 NOT_RUN / NOT_DELIVERED / NOT_UPLOADED。
- 模型/档位/速度与用量：本轮主会话元数据以客户端为准，未派实施子代理；token明细未提供，收益NOT_MEASURED。

## 17. 完成门禁与生命周期

当前 APPROVED，局部实现与测试中，保持 specs/active。未云交付。
实施后须逐TP真实记录、必要独立Review、文档冲突核对和旧路径清退；对应端经匹配源码的云交付才DONE并迁completed。两端分别核对，验收缺项独立保留；取消则写理由迁rejected，不把本地通过当DONE。

## 18. 修订历史

| 日期 | Revision | 变更 | 批准 |
|---|---|---|---|
| 2026-12-12 | EDU-04-SPEC-01 | 依据Education迁移参考、当前本地事实与本轮Q1/Q2决定拆分 | DRAFT，未批准实施 |
| 2026-12-12 | EDU-04-SPEC-02 | 增补 EDU-CORE-TEST-01。首轮登记既有行为基线和阻断，不改变范围及验收要求 | APPROVED，具体合同后续按 02 与 03 接线 |
| 2026-12-12 | EDU-04-SPEC-02 实施记录 | 依执行记录补登记实际路径、局部证据及剩余验收 | 原批准范围不变 |
