# EDU-07 — 原始风格学习录入、聚合核对与补录交互

- Status: APPROVED
- Spec revision: EDU-07-SPEC-02
- Revision 02：按用户新增真实图片/PDF/历史材料要求，增补[核心Skill测试合同 EDU-CORE-TEST-01](../education/EDU-CORE-SKILL-TEST-PLAN-01.md)。素材登记已执行，完整金标待复核、模型效果与原生NOT_RUN；当前研发批准包含本测试门槛，生产实施仍受下面就绪前置约束。
- Architecture revision: EDU-MP-ARCH-01；[基线原稿](../evidence/education-20261212/EDU-00/EDU-CONTRACTS-01.txt) EDU-CONTRACTS-01（DRAFT）。[合同 02 与 03 生效增量](../education/EDU-CONTRACTS-01.md)已分别批准冻结，按本 Spec §6 消费。
- Risk: R2；Created / Last updated: 2026-12-12 / 2026-12-13。
- Spec owner / approver: 产品负责人；Implementer: 07学习UI session；records主宿主、学习核对页和共享内容/题源组件；08不改这些文件。全局utils/api.js/app.json接线交10。
- Reviewer: reviewer独立上下文；Verifier: 该session执行定向验证，10汇总真实链及内容/原生/交付证据。
- User confirmation: 用户于2026-12-12明确要求“你可以在codex中创建这些spec 的 session 并且并发研发吗？使用6.3 Astar high”，批准当前具名修订及EDU-MP-ARCH-01的主范围研发；[授权与就绪边界](../education/EDU-SESSION-EXECUTION-20261212.md)。不授权未来Spec修订、未冻结合同、新DREV或发布。
- Additional approval: 2026-12-12 产品负责人在主会话 01a26a79-95b8-7072-b835-04c4c4af60c2 回复“全部同意，你来协调 并完成整个工作。 但前还有一个session正在改UI。”，明确批准[集中包 01](../evidence/education-20261212/EDU-10/REVIEW-PACKAGE-01.md)列明的 EDU-07-SPEC-02、SHARED-UI-01、DREV-20261212-EDU-LEARNING-01 和具体合同 02。[批准范围](../education/EDU-SESSION-EXECUTION-20261212.md)。
- Contract addendum: 2026-12-12 用户明确回复“批准上述03修订及对应接线，继续实施”。[协调记录](../education/EDU-SESSION-EXECUTION-20261212.md)绑定 [EDU-00-SPEC-03、EDU-CONTRACTS-03、ADR-EDU-00-03](../evidence/education-20261212/EDU-00/EDU-00-SPEC-03.md) 31ac3539 和清单 77059282。07 仅在原 §9 范围接续 C01–03，既有 DREV 保持，UI05 锁已按正式交接解除。
- Implementation readiness: [HOST-05](../evidence/education-20261212/EDU-07/host-05/EVD.md) 按 HOST-04 独立复评 R2 修正 02/03/04，07 主体 4577879a，定向合成 260/260，静态包体 1,542,966 B 超限。R2 仍为 REQUEST_CHANGES，06 历史题源窄读与 07 动作权限信号待跨域确认。默认关闭，新上传识别、真实补录、原生和独立复验未完成。
- Affected Feature IDs: FEAT-001、FEAT-014、FEAT-016
- Feature baseline: FEAT-001-20261212-3456-01 / INTAKE-01，FEAT-017-20261212-3456-01 / STATE-02，FEAT-014-20261212-3456-01，FEAT-016-STATE-20261212-INTAKE-01；仅适用本Spec列出的Feature。
- Feature current-state documents: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md)、[FEAT-017](../../docs/domain/features/FEAT-017-mistake-notebook.md)、[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md)、[FEAT-016](../../docs/domain/features/FEAT-016-learning-photo-crop.md)；[版本绑定发现基线](../references/education-20261212/DISCOVERY-BASELINE.json)。
- Feature merge owner: 协调session；本session回传替换旧正文/新事实/证据清单。
- Target release: 未定；本轮没有发布授权。Development / verification / cloud delivery: IN_PROGRESS / PARTIAL / NOT_DELIVERED。
- Parent plan: [需求与session拆分](../EDUCATION-MINIPROGRAM-20261212.md)；[参考包快照](../references/education-20261212/README.md)。
- Template: FEATURE-SPEC；下文裁剪重复字段，共同合同以唯一引用为准。

## Frontend Design Impact and Repository-native Approval

- Frontend impact: yes；改变家长可见流程和内容结构。
- Frontend engineering impact: yes。
- Affected UI IDs: UI-001，及共享内容/题源组件。
- Baseline / FEC: FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03（既有已批准版本）。
- Existing UI state: [UI-001](../../docs/design/frontend/ui/UI-001-parent-miniapp.md)、[UI-019](../../docs/design/frontend/ui/UI-019-mistake-notebook.md)及现有批准快照，不替代本轮设计批准。
- Approved DREV: DREV-20261212-EDU-LEARNING-01。
- Editable source / viewport exports / SHA / approval manifest: [自包含可编辑源](../../docs/design/frontend/prototypes/DREV-20261212-EDU-LEARNING-01/index.html)及[双档导出与 SHA 清单](../../docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/APPROVAL.md)。Prototype status: APPROVED。仅原始风格，89 个合成场景、178 组视口及 21 张续屏。已冻结设计内容。
- Quality dimensions / requirements: 组件/状态/表单/竞态/响应式/a11y/中文和英语/性能/隐私/AI内容/可观测。FEC-PERF-READ-001..004、44px触控、1,500,000字节源码包预算、版本化主题payload及原生节点有界；两档390×844/430×932，详见§12。
- Theme scope: 用户本轮明确先原始风格功能验证，其余五主题迁移延期；保留主题token/注册表/偏好，不能声称六主题验收。新页生产对其他主题的开放方式须总方案Q-LEGACY解决。
- Approved engineering deviations: 仅上述用户已明确的主题阶段范围；没有豁免Spec/DREV/SHA/原生验收与其他工程要求。
- UI fact merge / evidence: PENDING，实施后由协调session依据实际两档/状态证据合并。

## 0. 问题、结果和前置

**问题：**Web表格有多列出处/考点/补录与复习操作，小程序需要分步核对且保留草稿；直接搬HTML会拥挤、丢状态或误触保存。

**可观察结果：**原始风格下，家长在手机完成批量上传、逐题回看、知识聚合核对/编辑、首次AI确认、调整进度和补录；每次保存都有可靠回执。

**依赖：**00合同用于设计；生产联调依赖01/02/03/04/06及本Spec+DREV批准。

## 1. 事实、决定、假设与未决

- 事实入口：UI-001当前本地学习录入/确认/编辑草稿；FDB-20261107-05、FEC-20261107-AGENT-DEVICE-MATRIX-03；Web D6只作信息结构参考。
- 当前事实：来源包是Web迁移参考；两个r2均处验证阶段，未证明在本项目实际模型/数据库/小程序可用。
- 已确认决定：原始风格先验证；保留当前错题正常复习、独立五轮另议；教材缺记录只由家长确认补录，默认未选/不复习。见总方案用户Q1/Q2答复记录。
- 本Spec当前具名修订主范围已获上述用户研发批准，具体合同仍以00另行完成并获批的冻结版本为准；新增边界或范围变化须新修订，不追认未给出的细节。
- 假设：保持现有FastAPI、SQLAlchemy、SQLite开发与MySQL5.7兼容、原生小程序；换栈不在范围。实际Schema/配置由10盘点。
- 未决及阻断：DREV-20261212-EDU-LEARNING-01 及具体合同 02、03 获批，UI05 宿主已交接，完整业务装配与验收待做。其余主题生产开放方式见总方案Q-LEGACY。
- 与并行任务：UI-INTERACTION-SPEC-05 / ARCH-02 / DREV05 已独立获批并交接，记录与设置继承 04 指定区域，其批准只覆盖自己的范围。本session保留并复用其最终教材目录/学期/普通录入交互，交叉修改由协调session合并；Education主范围已获本轮研发批准，00具体合同与新DREV已通过集中包另行批准。普通新录入默认今天、教材只在设置逐科配置；历史补录的日期和章节进度是独立流程。

## 2. 当前行为和证据

当前运行/本地/交付的区别及逐文件哈希见总方案§3和发现基线。上述源码证明现有数据形状/调用边界，首轮仅取证，第二轮独立组件行为测试见 §16，第四轮核对两个宿主注册及既有 UI05 流程，HOST-03 增加真实页面方法与合成数据联动，HOST-04 接续 R1 修正并移除未消费的记录页注册，HOST-05 补跨知识卡编辑隔离、补录恢复及同操作收据核对。尚无新增页面全流程、原生或实链通过证据。沿用对应已批Spec和EVD作为历史基线，新增差异必须新证据。

本Spec入口调用链：

```mermaid
flowchart LR
  Page[记录与知识核对页] --> State[作用域状态控制器]
  State --> Contract[统一API与内容组件]
  State --> Server[00及04/06服务合同]
```

## 3. 目标行为与顺序

1. 设计阶段先确认信息架构：上传→按题识别进度/未决→按科目知识卡片→编辑/选已有/AI首确认→明确确认保存→已存/余量回执；原题可从每个来源返回正确页/题框。
2. 桌面表格转为科目折叠段、知识卡片（目标/考点/出处/来源数/状态），多题来源按需展开。浅色/颜色标签必须另有文字；AI个人点与教材补录清楚区分。
3. 可切换题目视角核对拆题/学科，小问/跨页不串源；改题使旧建议过期并保护本地编辑，不让旧请求覆盖新孩子。
4. 独占共享内容组件hanzi/word/poem/sentence/math/general与题源预览接口；支持诗词逐行、字/原笔迹分列、英语结构段、公式/图形原图及未知字段。08只消费组件。
5. 教材进度和补录独立区，默认不选，按项/章/全部；确认时展示日期与复习独立开关默认关闭；不复制Web勾选即写入/反选直接删历史。
6. 复用相册/本机裁剪/9图、手动录入、明确授权的自动保存和服务端编辑草稿；只读/冻结/归档按现有合同控制。识别失败可继续手填。
7. 原始风格两档390×844/430×932先验证；主题token/注册表继续使用，其余五主题延期，不能删除主题偏好或标成已适配。设计源/状态导出/SHA manifest及Spec+DREV单独批准后才能写UI。

```mermaid
sequenceDiagram
  participant U as 家长
  participant S as 学习核对页
  participant P as 服务端合同
  U->>S: 上传并核对聚合目标
  S->>P: 保留编辑/勾选并提交明确确认
  P-->>S: 返回正式收据或版本冲突
  S-->>U: 仅收据成功更新已保存数
```

## 4. 范围、不变量和消费边界

- 非目标：不重做今日/报表/设置所有界面、不将Web演示/大图base64放入包或data，不创建六套页面、不改变后端授权与排期。
- 必须保留：家庭/孩子服务端scope、当前权限与归档/清理守卫；AI只是提案；判题仅既有主动assisted例外；不判断掌握/打分；模型不定日期；手动录入/反馈；occurred_at和created_at分开。
- 知识定义确认、错题收录、已学确认和复习反馈各有独立语义；一次操作不能隐式授予其他写权。
- 本session不是唯一工作者，不回退他人改动。公共DTO归00、迁移/全局装配归10、records主宿主和共享组件归07，其余仅按§9拥有路径改动。

## 5. 领域、数据和状态

远端草稿/确认收据是权威，本地只存临时编辑和UI选择；查询generation绑定family/child/batch/revision。原图fileID/儿童内容不放日志/埋点/URL或持久Storage。

```mermaid
stateDiagram-v2
  [*] --> loading
  loading --> editable: 拿到当前scope有效结果
  editable --> saved: 明确确认且服务端收据有效
```

此图表示本能力的主要状态，任务终态/重试/取消/冲突以及题、提案、正式记录的分离遵守公共合同§7。实施前在各自严格枚举中覆盖所有非法转换；已正式提交的数据不被未确认提案修改。

## 6. 接口、失败与重试

只消费00读/改题/知识预览/确认/补录合同。页面不得直接拼新云传输；新增传输方法由10集中接线，保持wx.cloud.callContainer/uploadFile。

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

- 推荐：07学习UI session；records主宿主、学习核对页和共享内容/题源组件；08不改这些文件。全局utils/api.js/app.json接线交10。数据/接口方向见公共合同§1，跨域只走合同/服务，具体实现不进router。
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
- Architecture confirmation: EDU-MP-ARCH-01，按上述用户研发指令获批主范围。具体合同 02 与对应 ADR 已获批。取消、选择和自动收据发现按已批 03 增量和双能力分支执行，不改变 02。

## 9. 预期文件变更、替换与所有权

设计已批准，已交接的页面仍保留原路径；现存路径已通过仓库发现核对。局部新文件不得与其他session重复职责。

| 文件/路径 | 动作 | 原因/职责 |
|---|---|---|
| `docs/design/frontend/prototypes/DREV-20261212-EDU-LEARNING-01/index.html` | approved | 可编辑自包含设计源，内嵌审阅说明，仅设计用途 |
| `docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/APPROVAL.md` | approved | 两档 199 张 PNG 及 SHA 清单已冻结 |
| `apps/miniprogram/pages/records/index.*` | modify | 学习/错题主宿主与上传入口接线唯一owner |
| `apps/miniprogram/pages/records/intake.js` | modify | 学习核对/提交/回执流程 |
| `apps/miniprogram/components/knowledge-content/` | added locally | 严格类型化内容展示 |
| `apps/miniprogram/components/question-source/` | added locally | 有版本题源与短时图预览 |
| `apps/miniprogram/pages/submission/confirm.*、detail.*、intake.*、draft.*` | modify | 复用现有确认/详情/草稿入口，替换对应旧展示，保留家长编辑 |
| `apps/miniprogram/pages/submission/intake.education.js` | added locally under intake.* | 03 学习视图的原版本取消、精确选择与根收据发现。原确认页以 api.education 读取提案和来源，独立提交草稿、学习、补录、续存或取消命令，不以旧接口重放 |
| `apps/miniprogram/pages/submission/intake.education.wxml` | added locally under intake.* | 复用确认页、intake 样式及两个共享组件，挂载已批学习和教材核对状态 |
| `tests/frontend/education-learning.test.js` | added locally | 组件、事件、宿主权限、选择、编辑、超时重试与来源合成测试，原生、完整冲突及 setData 预算待验 |

- 旧实现替换：同用例原路径被新合同接管后迁移所有消费者，删无消费者逻辑/导出/测试；仍服务旧草稿/客户端的薄适配保留。
- 兼容窗口owner为本能力session与10。10在对应新客户端交付后7天做一次读兼容/旧调用盘点；只有活跃旧草稿能安全读取、回退验证完成且无旧写消费者时清理；仍活跃则记录明确续期与恢复条件，不静默删除。
- 不能改的共享路径：非本owner的DTO、Alembic、bootstrap、全局API及他人测试。records 主宿主由 07 在 UI05 正式交接后接管。发送接线/契约变更说明，不整文件覆盖。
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
| 07-TP-01 / AC-01 | 流程 | 多科多题聚合/AI首确认/选已有/补录从入口到回执真实走通；未确认不显示已保存。 | frontend/E2E | tests/frontend/education-learning.test.js + 10真实链 |
| 07-TP-02 / AC-02 | 恢复竞态 | 换孩子、返回重开、网络超时重试、部分保存、改题失效、旧取消/迟到响应不丢编辑或误存。 | frontend | 状态与API适配故障注入 |
| 07-TP-03 / AC-03 | 类型展示 | 六类模板长内容、拼音/音标/诗行/句式分段、数学图示、未知字段均可读且原图定位正确。 | native | 两档节点几何+截图 |
| 07-TP-04 / AC-04 | 必需状态 | 上传中/识别中/空/部分成功/缺图/服务错/权限/只读/禁用/版本冲突/重试/取消完整覆盖。 | native/frontend | 逐状态设计与原生manifest |
| 07-TP-05 / AC-05 | 资源可及 | 44px触控、焦点/读屏/大字、长公式不截关键条件；data/节点/响应/包体按FEC预算实测。 | native/device/static | npm test；validate_miniprogram；两档原生及设备记录 |
| 07-TP-06 / AC-06 | 兼容 | 既有手动录入/自动授权/裁剪/编辑草稿不回归；无新增六主题通过声明。 | frontend/integration | 原有intake/crop/edit测试 |
| 07-TP-07 / AC-07 | 真实学习确认 | K-01..10、P-01..04、H-02..04、B-08：长字词表/诗行/中文句型/AI来源与题源可核对，编辑去重/否决/确认/重开有真实回执，学习界面不显示批改/掌握。 | native/E2E/content | [EDU-CORE-TEST-01](../education/EDU-CORE-SKILL-TEST-PLAN-01.md)；原始风格390×844/430×932节点+PNG |

- HOST-05 定向 `node --test --test-concurrency=1 tests/frontend/education-learning.test.js` 在上海、UTC、洛杉矶各 101/101。上海 13 份定向回归 260/260，含上述 101 项。07-TP-01 到 04 及 06 局部验证，07-TP-05 源码包体及主题检查 FAIL，原生待验，07-TP-07 NOT_RUN。HOST-02、03、04 的 103、208、232 项仅覆盖历史版本。
- 新行为先写可失败的行为测试观察真实Red；纯结构/迁移先跑旧行为Baseline，不故意破坏实现。每个TP回传完整命令、版本、首败/重试、结果和EVD。
- 老行为基线：对应本Spec列出的既有Feature/Spec定向测试；10再做跨域回归。拒绝路径必须断言记录/反馈/排期/媒体未产生禁止写入。
- 实链：10汇总真实服务/数据库/原生/供应商；局部fake仅证明合同，不能替代接线验收。
- 不能自动化的内容/真机/a11y/运营步骤如实NOT_RUN并说明owner/风险，不能引用旧EVD冒充本轮验证。

### 已批 03 增量验证

07-TP-02 对应 03-TP-01 的原视图四版本取消及旧请求隔离，07-TP-01/02 对应 03-TP-02 的整章/全选排除与 124−1 后两次独立确认，03-TP-03 的按批与当前主体重新发现、分页、迟到和逐项复核。仅验证前端分支，服务端鉴权、去重、冻结、CAS、操作重放、原生和全链分别由对应 owner 验证。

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

- 首轮仅设计及取证，未改产品或行为测试。旧路径 Baseline 45 项中 43 通过、2 项跨午夜断言失败，绑定 UI05 实施前的文件摘要。该轮新行为 Red / Green、模型、MCP、数据库、原生、真机、独立实现 Review 和发布均 NOT_RUN。
- 第二轮[独立组件证据](../evidence/education-20261212/EDU-07/EVD-07-COMPONENTS-01.md)记录同版 14 项测试、[接口和接线请求](../evidence/education-20261212/EDU-07/COMPONENTS-01.md)以及包体。组件共 5,522 B，合并快照 1,507,447 B，超出 7,447 B。10 统筹同用途替换和复验。当时 C01–03 相关宿主切片待 00 修订批准，C04 已批身份兼容由 04 和 10 跟进。
- 第三轮[03 学习视图实施证据和接线请求](../evidence/education-20261212/EDU-07/contract-03/EVD-07-03.md)。C01–03 恢复实施，合成请求与 00 严格模型核对通过。未挂载、未关闭 finding。新模块 4,415 B，合并快照 1,514,325 B，超过上限 14,325 B。该轮 UI05 正恢复批内错题详情弹层。
- 并行界面进展：UI-INTERACTION-SPEC-05 / ARCH-02 / DREV05 组合包已获批，记录与设置沿用其明确继承的 04 区域。[正式交接](../evidence/UI05-EDUCATION-HANDOFF-20261212.md)后，已按 59 项清单重取快照。[兼容与共享展示交接](../evidence/education-20261212/EDU-07/SHARED-UI-01.md)不冻结 DTO 或授权新界面。
- 第四轮[轻量接线和证据](../evidence/education-20261212/EDU-07/host-01/EVD-07-HOST-01.md)记录两个页面的组件注册、03 只读传输、失效防护及定向回归。未启用新传输写入，未占用原生。初版轻量统计共享源码 1,526,663 B。随后[复用和清退](../evidence/education-20261212/EDU-07/host-01/BYTES-01.md)减少 2,399 B，抵消接线 1,833 B 后 07 净减少 566 B。合并时静态检查 1,499,053 B。
- [07/08 同版核对](../evidence/education-20261212/EDU-07/host-02/EVD.md)固定 07 主体 35af96ee、08 主体 10565425、整包 e1ba0bea。10 更新 settings-daily.png 后，103/103 定向复验通过，静态检查 22 页、六主题、1,498,774 B，余 1,226 B。未跑原生，不改变交付或实链状态。
- 当前事实合并计划：协调session按实际diff核对并修改受影响Feature正文、Behavior Catalog、Architecture、UI current-state、API、EVD与发布文档；删除被替代的当前描述，保留历史证据及原批准快照。
- [HOST-03 归属快照及验证](../evidence/education-20261212/EDU-07/host-03/EVD.md)及[最小替代与预算](../evidence/education-20261212/EDU-07/host-03/BUDGET.md)。本地组件已挂在原生模板，运行时与原生几何验收未做。UI-001-EDU-LOCAL-05 已记录确认页挂载。旧手填、上传、详情和低权限流程仍有消费者。
- EVD位置：[EDU-07 首轮设计与基线](../evidence/education-20261212/EDU-07/EVD-07-DESIGN-01.md)。后续接线按各自固定版本记录 TP。
- [HOST-03 独立 R1](../evidence/education-20261212/REVIEW-EDU-07-IMPLEMENTATION-R1.md) 1 BLOCKER、7 MAJOR。已先保全旧版，按原批准实现 [HOST-04 本地修正及逐项复验](../evidence/education-20261212/EDU-07/host-04/EVD.md)。同页保护编辑、恢复补录、核对明细、聚合考点、旧题源不可用、查看者只读入口和上海时区经合成验证。06、07 的后端历史版本读取与精确动作权限仍有缺口。未自行关闭 finding。
- [HOST-04 独立 R2](../evidence/education-20261212/REVIEW-EDU-07-IMPLEMENTATION-R2.md) 认可 01、05、08 原反例已修复，保留五项 MAJOR。[HOST-05 本地修正](../evidence/education-20261212/EDU-07/host-05/EVD.md) 保全原版后覆盖 02 目标与理由对照、角色变化清理，03 补录凭据失效重选与原键取消，04 部分前缀、顺序、正式引用及摘要校验。06、07 仍缺合同，未启用新权限或历史读取。
- Review / deployment / client upload: R2 REQUEST_CHANGES，HOST-05 独立复验 NOT_RUN / NOT_DELIVERED / NOT_UPLOADED。
- 模型/档位/速度与用量：本轮主会话元数据以客户端为准，未派实施子代理；token明细未提供，收益NOT_MEASURED。

## 17. 完成门禁与生命周期

当前 APPROVED，本地已有能力控制的学习核对和补录宿主，包体超限及完整上传识别链尚未解决，保持specs/active；没有云交付，不得记DONE。
实施后须逐TP真实记录、必要独立Review、文档冲突核对和旧路径清退；对应端经匹配源码的云交付才DONE并迁completed。两端分别核对，验收缺项独立保留；取消则写理由迁rejected，不把本地通过当DONE。

## 18. 修订历史

| 日期 | Revision | 变更 | 批准 |
|---|---|---|---|
| 2026-12-12 | EDU-07-SPEC-01 | 依据Education迁移参考、当前本地事实与本轮Q1/Q2决定拆分 | DRAFT，未批准实施 |
| 2026-12-12 | EDU-07-SPEC-02 | 增补 EDU-CORE-TEST-01，回填首轮设计与基线证据，范围与门槛未变 | 主范围、DREV、SHARED-UI-01 与具体合同 02 已获集中批准，03 增量及对应接线另获明确批准 |
