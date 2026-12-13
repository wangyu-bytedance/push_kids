# EDU-08 — 原始风格多学科错题核对、分组错题集与详情

- Status: APPROVED
- Spec revision: EDU-08-SPEC-02
- Revision 02：按用户新增真实图片/PDF/历史材料要求，增补[核心Skill测试合同 EDU-CORE-TEST-01](../education/EDU-CORE-SKILL-TEST-PLAN-01.md)。素材登记已执行，完整金标待复核、模型效果与原生NOT_RUN；当前研发批准包含本测试门槛，生产实施仍受下面就绪前置约束。
- Architecture revision: EDU-MP-ARCH-01；[公共合同](../education/EDU-CONTRACTS-01.md) EDU-CONTRACTS-02 基底及 [EDU-CONTRACTS-03](../evidence/education-20261212/EDU-00/FROZEN-03.md) 取消增量（FROZEN，ADR-EDU-00-03）
- Risk: R2；Created / Last updated: 2026-12-12 / 2026-12-13。
- Spec owner / approver: 产品负责人；Implementer: 08错题UI session；pages/records/mistakes.js、mistakes.wxml 与pages/mistakes/*。records/index.*接线请求交07，utils/api.js/app.json交10。
- Reviewer: reviewer独立上下文；Verifier: 该session执行定向验证，10汇总真实链及内容/原生/交付证据。
- User confirmation: 用户于2026-12-12明确要求“你可以在codex中创建这些spec 的 session 并且并发研发吗？使用6.3 Astar high”，批准当前具名修订及EDU-MP-ARCH-01的主范围研发；[授权与就绪边界](../education/EDU-SESSION-EXECUTION-20261212.md)。不授权未来Spec修订、未冻结合同、新DREV或发布。
- 集中批准补录：2026-12-12 产品负责人在主会话 `01a26a79-95b8-7072-b835-04c4c4af60c2` 直接答复“全部同意，你来协调 并完成整个工作。 但前还有一个session正在改UI。” [审阅包](../evidence/education-20261212/EDU-10/REVIEW-PACKAGE-01.md) SHA-256 `b9f93dedaa4edfd54c4bfeb315a14b0c30b0728ee5abc834e51c776361c63f15`，含 [EDU-08-SPEC-02 审阅原文](../evidence/education-20261212/EDU-08/spec-reviewed-02.txt)、本 DREV、SHARED-UI-01 和 EDU-CONTRACTS-02。原审批未覆盖的范围继续遵守门禁。
- 2026-12-12 用户在主会话 `01a26a79-95b8-7072-b835-04c4c4af60c2` 明确答复“批准上述03修订及对应接线，继续实施”。[执行记录](../education/EDU-SESSION-EXECUTION-20261212.md)绑定 EDU-00-SPEC-03 原文 `31ac3539` 和呈审清单 `77059282`。08 仅消费 C01，产品交互、DREV、原有门禁和 EDU-08-SPEC-02 范围不变。[前轮快照](../evidence/education-20261212/EDU-08/logic-02/SHA256SUMS)。
- Implementation readiness: 错题列表及已收录作答轻量接线已落地，新批上传、识别和逐题核对仍待服务开放。UI05 已正式交接，59 个路径核对一致。按 10 统一传输签名轻量接线，重测试与原生由 10 排期。
- Affected Feature IDs: FEAT-017、FEAT-001、FEAT-016
- Feature baseline: FEAT-001-20261212-3456-01 / INTAKE-01，FEAT-017-20261212-3456-01 / STATE-02，FEAT-014-20261212-3456-01，FEAT-016-STATE-20261212-INTAKE-01；仅适用本Spec列出的Feature。
- Feature current-state documents: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md)、[FEAT-017](../../docs/domain/features/FEAT-017-mistake-notebook.md)、[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md)、[FEAT-016](../../docs/domain/features/FEAT-016-learning-photo-crop.md)；[版本绑定发现基线](../references/education-20261212/DISCOVERY-BASELINE.json)。
- Feature merge owner: 协调session；本session回传替换旧正文/新事实/证据清单。
- Target release: 未定；本轮没有发布授权。Development / verification / cloud delivery: IN_PROGRESS / PARTIAL / NOT_DELIVERED。
- Parent plan: [需求与session拆分](../EDUCATION-MINIPROGRAM-20261212.md)；[参考包快照](../references/education-20261212/README.md)。
- Template: FEATURE-SPEC；下文裁剪重复字段，共同合同以唯一引用为准。

## Frontend Design Impact and Repository-native Approval

- Frontend impact: yes；改变家长可见流程和内容结构。
- Frontend engineering impact: yes。
- Affected UI IDs: UI-019，及records错题子入口。
- Baseline / FEC: FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03（既有已批准版本）。
- Existing UI state: [UI-001](../../docs/design/frontend/ui/UI-001-parent-miniapp.md)、[UI-019](../../docs/design/frontend/ui/UI-019-mistake-notebook.md)及现有批准快照，不替代本轮设计批准。
- Approved DREV: DREV-20261212-EDU-MISTAKES-01。
- Editable source / viewport exports / SHA / approval manifest: [离线交互稿](../../docs/design/frontend/prototypes/DREV-20261212-EDU-MISTAKES-01/index.html) SHA-256 `2e69ecbaa7424ad2df4b52c1d5567db85de9ee70ee1b3087d81b2bcd96d04221`；[UI-019 获批清单](../../docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/APPROVAL.md)含原始风格 129 场景 × 两档，含 39 张续图共 297 张 PNG。Prototype status: APPROVED。审前按 SHARED-UI-01 对齐 07 的共享头部、记录模式胶囊分段和五项 Tab，业务范围未变。原稿中的待批状态保留审阅时原文。见[审稿范围与接线](../evidence/education-20261212/EDU-08/HANDOFF.md)。
- Quality dimensions / requirements: 组件/状态/表单/竞态/响应式/a11y/中文和英语/性能/隐私/AI内容/可观测。FEC-PERF-READ-001..004、44px触控、1,500,000字节源码包预算、版本化主题payload及原生节点有界；两档390×844/430×932，详见§12。
- Theme scope: 用户本轮明确先原始风格功能验证，其余五主题迁移延期；保留主题token/注册表/偏好，不能声称六主题验收。新页生产对其他主题的开放方式须总方案Q-LEGACY解决。
- Approved engineering deviations: 仅上述用户已明确的主题阶段范围；没有豁免Spec/DREV/SHA/原生验收与其他工程要求。
- UI fact merge / evidence: PENDING，实施后由协调session依据实际两档/状态证据合并。

## 0. 问题、结果和前置

**问题：**Web左右栏逐题核对和知识点侧栏不适合手机；现错题UI批次单科与整理标记不能完整表现新题层、首错与订正事实。

**可观察结果：**手机上逐题核对原答/批注/参考及来源，按知识点或时间查看错题，未知归类可见，订正和复习状态分开，操作不丢已保存项。

**依赖：**00/05；共享内容与题源组件由07交付稳定接口；本Spec+DREV批准。

## 1. 事实、决定、假设与未决

- 事实入口：UI-019-STATE-20261212-02 / UI-019-20261212-3456-01；pages/records/mistakes.*、pages/mistakes/*；Web S1/W1只参考内容格式。
- 当前事实：来源包是Web迁移参考；两个r2均处验证阶段，未证明在本项目实际模型/数据库/小程序可用。
- 已确认决定：原始风格先验证；保留当前错题正常复习、独立五轮另议；教材缺记录只由家长确认补录，默认未选/不复习。见总方案用户Q1/Q2答复记录。
- 本Spec当前具名修订主范围已获上述用户研发批准，具体合同绑定 00 冻结修订 02 和已批 03 取消增量；新增边界或范围变化须新修订，不追认未给出的细节。
- 假设：保持现有FastAPI、SQLAlchemy、SQLite开发与MySQL5.7兼容、原生小程序；换栈不在范围。实际Schema/配置由10盘点。
- 未决及阻断：05 服务与 07 共享组件仍待联验，记录页使用 UI05 正式交接版本。其余主题生产开放不得自动继承原始风格结果。
- 与并行任务：[UI-INTERACTION-SPEC-05 / ARCH-02](UI-20261212-INTERACTION-SIMPLIFICATION.md)及[设计 05 组合包](../../docs/design/frontend/snapshots/UI-019/DREV-20261212-UI-INTERACTION-05/INHERITANCE.md)已独立批准，记录、设置与 UI-019 继承 04 指定范围。普通新录入今天、教材仅设置逐科配置、回执同页查看、未提交内容保护继续沿用。逐题分科、按需手填和其他本稿增量已获上述独立批准。交叉修改由协调 session 排定合入顺序。

## 2. 当前行为和证据

当前运行/本地/交付的区别及逐文件哈希见总方案§3和发现基线。上述源码证明现有数据形状/调用边界，首轮未运行本 Spec 行为测试，本轮已有独立逻辑和合成宿主回归，见 §16。沿用对应已批Spec和EVD作为历史基线，新增差异必须新证据。

本Spec入口调用链：

```mermaid
flowchart LR
  UI[错题录入 列表 详情] --> State[逐题及作用域状态]
  State --> API[05合同与07组件]
  State --> Data[有版本作答及来源]
```

## 3. 目标行为与顺序

1. 入口支持多科照片一批提交，学科变可选提示；结果按题的服务端归科呈现。显式保留指定题号/区域/手填/老师标记/主动assisted模式和提示。
2. 桌面左右栏改为可分页题目清单→单题详情，返回保留清单位置与选择；四类回执（已录/待核/待补图/排除）计数采用同快照。
3. 原题、学生原答、过程、教师批注、订正、AI参考、客观首错分区。汉字印刷对照不能冒充原笔迹；过程不可见时不显示推断错因。
4. 错题集支持科目、已核知识点/未匹配、时间与复习状态；按知识点/时间展示。字词可按题面组/词表主题组织，永久身份不因组而合并。
5. 订正操作记录家长事实，与正常review_state分别展示；不照搬Web薄弱/偶发标签，不显示独立五轮。另行确认学习继续默认不勾选、按本题有效关联与正常排期。
6. 消费07组件，保护家长编辑、并发冲突、重试/取消/撤指定作答；相似题只提示不自动合并。
7. 先原始风格两档设计/原生验收；其余主题延期，沿用token和主题偏好；页面原有导航/其他Tab保持。

```mermaid
sequenceDiagram
  participant U as 家长
  participant S as 错题核对页
  participant P as 错题服务
  U->>S: 查看某题原答及来源
  S->>P: 确认/排除/订正指定作答
  P-->>S: 返回当前版本与该次回执
  S-->>U: 更新本题不清其他未决或已录项
```

## 4. 范围、不变量和消费边界

- 非目标：不改records主宿主、不修改共享renderer、不重做导航；不评分/掌握/薄弱标签，不自行改排期，不把已整理直接迁成已订正。
- 必须保留：家庭/孩子服务端scope、当前权限与归档/清理守卫；AI只是提案；判题仅既有主动assisted例外；不判断掌握/打分；模型不定日期；手动录入/反馈；occurred_at和created_at分开。
- 知识定义确认、错题收录、已学确认和复习反馈各有独立语义；一次操作不能隐式授予其他写权。
- 本session不是唯一工作者，不回退他人改动。公共DTO归00、迁移/全局装配归10、records主宿主和共享组件归07，其余仅按§9拥有路径改动。

## 5. 领域、数据和状态

远端Question/Attempt/版本是权威；每题选择和编辑绑定batch/question/revision，不能复用展示题号作键。图按需取短时授权，不写设备持久存储。

```mermaid
stateDiagram-v2
  [*] --> pending_review_by_parent
  pending_review_by_parent --> recorded: 家长确认或核实错误的有效回执
  recorded --> corrected: 仅家长订正事实不代表复习完成
```

此图表示本能力的主要状态，任务终态/重试/取消/冲突以及题、提案、正式记录的分离遵守公共合同§7。实施前在各自严格枚举中覆盖所有非法转换；已正式提交的数据不被未确认提案修改。

## 6. 接口、失败与重试

消费05逐题结果/DECIDE/订正及正常3B只读review_state，07内容组件只接可校验DTO。分组统计必须服务端聚合，不下载全错题本在前端分组。

- 03 安全取消只传原可见错题 BatchSnapshot 的输入、提案、决定、取消四版本。双能力协商与写权限有效时才可用。视图改变后须重看，不在点击时换用新版，不降级单版本取消。实际守卫、授权、同键重放和零副作用按 00 增量 §2 由 05/10 联验。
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

- 推荐：08错题UI session；pages/records/mistakes.js、mistakes.wxml 与pages/mistakes/*。records/index.*接线请求交07，utils/api.js/app.json交10。数据/接口方向见公共合同§1，跨域只走合同/服务，具体实现不进router。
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
- Architecture confirmation: EDU-MP-ARCH-01，按上述用户研发指令获批主范围。00/10 具体修订与 ADR 见集中审批记录，未定边界须另行确认。

## 9. 预期文件变更、替换与所有权

设计已冻结。独立逻辑及现有宿主部分接线已落地，实际本轮范围见 §16。局部新文件不得与其他 session 重复职责。

| 文件/路径 | 动作 | 原因/职责 |
|---|---|---|
| `docs/design/frontend/prototypes/DREV-20261212-EDU-MISTAKES-01/index.html` | added, approved | 原始风格错题流程可编辑源 |
| `docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/APPROVAL.md` | added, approved | 两档设计 PNG 和 SHA，已批准 |
| `apps/miniprogram/pages/records/mistakes.js` | modified | 已收录作答与学习范围核对、原弹层，旧路径兼容。新多科上传识别待接 |
| `apps/miniprogram/pages/records/mistakes.wxml` | 待接 | 错题录入子模板，沿用 UI05 原文件 |
| `apps/miniprogram/pages/records/mistake-detail.wxml` | UI05 拆出，08 接手 | [UI05 正式交接](../evidence/UI05-EDUCATION-HANDOFF-20261212.md)原 SHA `778f6ccd`，主会话确认系原错题子模板同一职责。保持详情与学习弹层互斥、Tab 隔离和关闭恢复。 |
| `apps/miniprogram/pages/mistakes/index.*` | added index.groups.js，modified index.js / wxml | 知识点/时间分组与有界过滤 |
| `apps/miniprogram/pages/mistakes/detail.*` | added detail.observation.js / detail.facts.wxml，modified detail.js / wxml | 原答、批注、参考、首错、订正、指定历史作答与共享事实模板。取消保护已单测，待新批入口 |
| `apps/miniprogram/pages/mistakes/actions.js` | modified | 2026-12-13 主会话确认原 day / occurred 同责落点。原 SHA `5a3d6823`，仅统一上海日展示与 UTC 写入，沿用旧签名。 |
| `tests/frontend/education-mistakes.test.js` | added | 逐题、订正、回执及分页，合成宿主。07 内容及题源组件联验待接 |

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
| 08-TP-01 / AC-01 | 多科回执 | 单批多科重号逐题核对，补图/排除/确认均作用于正确question/attempt。 | frontend/E2E | tests/frontend/education-mistakes.test.js |
| 08-TP-02 / AC-02 | 内容与原笔迹 | 汉字原图/规范字、诗行、词句、数学图形原题与客观错处清楚；无过程时不显示首错。 | native/content | 两档与共享组件真实宿主 |
| 08-TP-03 / AC-03 | 分组分页 | 按知识点/时间/未匹配过滤稳定游标，下一页失败保留结果，计数与筛选同快照。 | frontend/integration | SQL聚合由05提供；前端不全量加载 |
| 08-TP-04 / AC-04 | 订正与复习 | 已订正不完成复习，不改学习；recorded/pending_review仍按真实正常安排；未匹配题可保留。 | frontend/E2E | 真实3B合同 |
| 08-TP-05 / AC-05 | 竞态恢复 | 切孩子/换材料、重复点击、超时、旧请求、重试失败后恢复家长操作；错误不报全对。 | frontend | 故障及revision反例 |
| 08-TP-06 / AC-06 | 原生矩阵 | 390/430原始风格长题、图缩放、加载/空/错误/禁用/只读/弹层/冲突；44px触控和设备缺项实记。 | native/device | 节点+PNG SHA manifest；validate_miniprogram |
| 08-TP-07 / AC-07 | 真实错题呈现 | M-01..06、H-01、B-08：原答/教师标记/订正/独立答案角色清晰，定位回看命中原题；模糊待核对不能报全对；家长修正/排除/重开/回执与DB一致。 | native/E2E/content | [EDU-CORE-TEST-01](../education/EDU-CORE-SKILL-TEST-PLAN-01.md)；原始风格两档原生，不以HTML替代 |

- 定向命令（本域 30 项，连同两套旧错题用例共 51 项通过。尚无 Education 原生验收）：`node --test tests/frontend/education-mistakes.test.js`。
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

- 2026-12-12 首轮仅设计、基线和证据，未修改产品或行为测试。[EVD-EDU-08-DESIGN-01](../evidence/education-20261212/EDU-08/EVD.md)记录旧错题集 7/7、HEAD 辅助核对 5/5，以及并行 UI05 初始工作树 6/8 的两个差异。UI05 后续实现不沿用该结论。该轮未执行新行为、模型、数据库、原生或交付。
- 2026-12-12 [EVD-EDU-08-LOGIC-02 与接线请求](../evidence/education-20261212/EDU-08/EVD-LOGIC-02.md)补录集中审批、独立模块、合成夹具、三轮 Red/Green 和未完成门禁。14 项定向断言用例通过，另与 07 组件独立用例同跑共 26 项通过。共享树包体检查 FAIL，宿主与真实链未接。未改 UI05、07 或 10 路径。
- 2026-12-12 [EVD-EDU-08-CANCEL-03](../evidence/education-20261212/EDU-08/EVD-CANCEL-03.md)补录 C01 对应接线前的独立保护与 08-TP-05 增量。18/18 通过，实际 00 模型识别 03 且逐项拒绝四种过期版本。宿主、网络及真实事务未接，包体 FAIL，独立评审待主会话安排。
- 2026-12-12 [EVD-EDU-08-HOST-04](../evidence/education-20261212/EDU-08/host-04/EVD.md)补录 UI05 正式交接、错题集与记录页已收录作答接线、旧分支复用、51 项串行定向回归与六主题静态校验。共享树本次实测 1,499,053 B，历史超额记录保留。功能开关默认关闭，未验证真实前后端、原生或交付。
- 2026-12-13 [HOST-04 独立 R1](../evidence/education-20261212/REVIEW-EDU-08-IMPLEMENTATION-R1.md) 为 BLOCK（1 BLOCKER、4 MAJOR）。[EVD-EDU-08-FIX-05](../evidence/education-20261212/EDU-08/fix-05/EVD.md)保全旧 10/10 和 91/91。已按最终档案失效旧窗口、按作答核定历史和手填回执、统一上海日期、恢复显式筛选和双宿主依据。三时区分别 67/67 通过。共享包体初检 1,504,538 B 超限，10 完成原图无损优化后同版复测 1,497,209 B、六主题静态与三时区合成测试均通过，原生未测。未开放新能力。
- 2026-12-13 [FIX-05 独立 R2](../evidence/education-20261212/REVIEW-EDU-08-IMPLEMENTATION-R2.md) 为 REQUEST_CHANGES，确认 R1-01/02/03/05 已修复，R1-04 仍部分完成。[EVD-EDU-08-FIX-06](../evidence/education-20261212/EDU-08/fix-06/EVD.md)保全 FIX-05 原 11/11 和 163/163。R2-01 按失败作答或原分页游标分别重试，R2-02 按当前档案保留一个已选知识点及名称，单进程合成回归 73/73。复测时共享树 1,532,387 B，包体及六主题静态检查在上限失败，前轮通过只覆盖前轮版本。
- 当前事实合并计划：协调方已将 FIX-05 边界并入 UI-019、FEAT-017 与 BHV，需同步 FIX-06 本地证据和未决项。R2-03 混合题的最新手填作答不能代表整题可编辑或删除，现有入口可能被后端拒绝，待 05/00 确认可靠题级能力。知识点目录、组内分页与全日去重计数待 00/05 具名合同，当前仅服务端题流内知识标题和时间排序。未改 DREV，不以页内条数代替全日聚合。
- EVD位置：`specs/evidence/education-20261212/EDU-08/`；每条绑定 spec_revision 和 subject_revision。
- Review / deployment / client upload: HOST-04 R1 BLOCK，FIX-05 R2 REQUEST_CHANGES，FIX-06 独立复评 NOT_RUN / NOT_DELIVERED / NOT_UPLOADED。
- 模型/档位/速度与用量：本轮主会话元数据以客户端为准，未派实施子代理；token明细未提供，收益NOT_MEASURED。

## 17. 完成门禁与生命周期

当前APPROVED；具体合同与设计已批准，宿主仅部分接线，联验尚未完成，保持specs/active；没有云交付，不得记DONE。
实施后须逐TP真实记录、必要独立Review、文档冲突核对和旧路径清退；对应端经匹配源码的云交付才DONE并迁completed。两端分别核对，验收缺项独立保留；取消则写理由迁rejected，不把本地通过当DONE。

## 18. 修订历史

| 日期 | Revision | 变更 | 批准 |
|---|---|---|---|
| 2026-12-12 | EDU-08-SPEC-01 | 依据Education迁移参考、当前本地事实与本轮Q1/Q2决定拆分 | DRAFT，未批准实施 |
| 2026-12-12 | EDU-08-SPEC-02 | 增补 EDU-CORE-TEST-01。补录审阅快照、集中批准、独立消费逻辑、已批 03 取消保护、UI05 交接与本地宿主实测证据，未调整验收条件 | 研发与 EDU 设计均 APPROVED，见集中批准补录 |
