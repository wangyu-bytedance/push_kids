# EDU-10 — 数据库迁移、跨流程联调与双端云交付

- Status: APPROVED
- Spec revision: EDU-10-SPEC-03
- Revision 03：按[集中审批记录](../education/EDU-SESSION-EXECUTION-20261212.md)合入[获批增量](../evidence/education-20261212/EDU-10/EDU-10-SCOPE-03.md)，[02 原文](../evidence/education-20261212/EDU-10/EDU-10-SPEC-02.txt)与首轮快照保留。
- Revision 02：按用户新增真实图片/PDF/历史材料要求，增补[核心Skill测试合同 EDU-CORE-TEST-01](../education/EDU-CORE-SKILL-TEST-PLAN-01.md)。素材登记已执行，完整金标待复核、模型效果与原生NOT_RUN；当前研发批准包含本测试门槛，生产实施仍受下面就绪前置约束。
- Architecture revision: EDU-MP-ARCH-01；[EDU-CONTRACTS-02/03 与 ADR-EDU-00-02/03](../education/EDU-CONTRACTS-01.md) 与 [ADR-EDU-10-01](../evidence/education-20261212/EDU-10/ADR-EDU-10-01.md) 获批
- Risk: R3；Created / Last updated: 2026-12-12。
- Spec owner / approver: 产品负责人；Implementer: 10协调集成session；全局装配/迁移/发布证据/当前事实合并；领域业务修改交owner，不趁集成重写。
- Reviewer: critical_reviewer独立上下文；Verifier: 该session执行定向验证，10汇总真实链及内容/原生/交付证据。
- User confirmation: 产品负责人 2026-12-12 在主会话 01a26a79-95b8-7072-b835-04c4c4af60c2 表示“全部同意，你来协调 并完成整个工作。 但前还有一个session正在改UI。”明确批准 EDU-10-SPEC-03、ADR-EDU-10-01 和预算保护。适用[审阅包](../evidence/education-20261212/EDU-10/REVIEW-PACKAGE-01.md)指定的版本。
- Historical approval (02): 用户于2026-12-12明确要求“你可以在codex中创建这些spec 的 session 并且并发研发吗？使用6.3 Astar high”，批准当前具名修订及EDU-MP-ARCH-01的主范围研发；[授权与就绪边界](../education/EDU-SESSION-EXECUTION-20261212.md)。不授权未来Spec修订、未冻结合同、新DREV或发布。
- 2026-12-12 产品负责人在同一主会话确认“批准上述03修订及对应接线，继续实施”。[冻结清单](../evidence/education-20261212/EDU-00/FROZEN-03.sha256)及[执行记录](../education/EDU-SESSION-EXECUTION-20261212.md)限定取消时钟、排除选择和收据发现的接线范围。C04 两个展示投影只适配既有规范身份。
- Implementation readiness: 已批准切片依赖就绪即实施。[UI05 已交接](../evidence/UI05-EDUCATION-HANDOFF-20261212.md)，路由挂载和客户端传输已本地联调，实际模型付费、真实素材外发、生产迁移与发布另核。
- Affected Feature IDs: FEAT-001、FEAT-014、FEAT-016、FEAT-017；FEAT-005/006隔离清理回归
- Feature baseline: FEAT-001-20261212-3456-01 / INTAKE-01，FEAT-017-20261212-3456-01 / STATE-02，FEAT-014-20261212-3456-01，FEAT-016-STATE-20261212-INTAKE-01；仅适用本Spec列出的Feature。
- Feature current-state documents: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md)、[FEAT-017](../../docs/domain/features/FEAT-017-mistake-notebook.md)、[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md)、[FEAT-016](../../docs/domain/features/FEAT-016-learning-photo-crop.md)；[版本绑定发现基线](../references/education-20261212/DISCOVERY-BASELINE.json)。
- Feature merge owner: 协调session；本session回传替换旧正文/新事实/证据清单。
- Target release: 未定，未授权发布。研发阶段，新 TP 验收按 §16 列示，云交付 NOT_DELIVERED。
- Parent plan: [需求与session拆分](../EDUCATION-MINIPROGRAM-20261212.md)；[参考包快照](../references/education-20261212/README.md)。
- Template: FEATURE-SPEC + REFACTOR-SPEC的迁移/兼容章节；下文裁剪重复字段，共同合同以唯一引用为准。

## Frontend Design Impact and Repository-native Approval

- Frontend impact: no（本Spec不写用户可见UI）；接口/数据变化由07/08消费后单独验证。
- Frontend engineering impact: yes。
- Affected UI IDs: UI-001/UI-019的全局传输/接线回归。
- Baseline / FEC: FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03（既有已批准版本）。
- Existing UI state: [UI-001](../../docs/design/frontend/ui/UI-001-parent-miniapp.md)、[UI-019](../../docs/design/frontend/ui/UI-019-mistake-notebook.md)及现有批准快照，不替代本轮设计批准。
- Proposed DREV: N/A：本Spec不单独设计可见页面。
- Editable source / viewport exports / SHA / approval manifest: N/A：没有独立可见设计；10只能集成已批07/08快照。
- Quality dimensions / requirements: 组件/状态/表单/竞态/响应式/a11y/中文和英语/性能/隐私/AI内容/可观测。FEC-PERF-READ-001..004、44px触控、1,500,000字节源码包预算、版本化主题payload及原生节点有界；两档390×844/430×932，详见§12。
- Theme scope: 用户本轮明确先原始风格功能验证，其余五主题迁移延期；保留主题token/注册表/偏好，不能声称六主题验收。新页生产对其他主题的开放方式须总方案Q-LEGACY解决。
- Approved engineering deviations: 仅上述用户已明确的主题阶段范围；没有豁免Spec/DREV/SHA/原生验收与其他工程要求。
- UI fact merge / evidence: 已核[本地传输和宿主事实](../evidence/education-20261212/EDU-10/CURRENT-FACTS-04.md)，两档原生节点与截图待验。

## 0. 问题、结果和前置

**问题：**多session改公共装配和Alembic会冲突；新题层/内容/补录需要双版本读写和历史保护，局部mock通过不能证明真实小程序或云托管能工作。

**可观察结果：**在保留历史/权限/媒体/排期的条件下分阶段交付新链路，证明可兼容、可恢复、资源有界；按双端实际交付归档每份Spec。

**依赖：**00冻结数据合同；expand准备可与01..03并行，最终联调依赖01..08，不依赖延期09。

## 1. 事实、决定、假设与未决

- 事实入口：当前Alembic文件含20261212_0032..0035本地增量，实际合并时重核heads/生产revision；bootstrap/app.py、analysis_completion.py；docs/deploy/README.md、WECHAT-CLOUD-HOSTING.md；不能把本地head当生产状态。
- 当前事实：来源包是Web迁移参考；两个r2均处验证阶段，未证明在本项目实际模型/数据库/小程序可用。
- 已确认决定：原始风格先验证；保留当前错题正常复习、独立五轮另议；教材缺记录只由家长确认补录，默认未选/不复习。见总方案用户Q1/Q2答复记录。
- 本Spec当前具名修订主范围已获上述用户研发批准，具体合同仍以00另行完成并获批的冻结版本为准；新增边界或范围变化须新修订，不追认未给出的细节。
- 假设：保持现有FastAPI、SQLAlchemy、SQLite开发与MySQL5.7兼容、原生小程序；换栈不在范围。实际Schema/配置由10盘点。
- 未决及阻断：实际生产Schema/量级、执行器路径、其他主题生产开放策略和发布授权均待具体实施计划确认。EDU-CORE-TEST-01质量数值门槛已随当前研发授权冻结；成本/延迟保护获批，人工金标/文档族划分、单价证据与计费授权待完成。任何破坏性迁移需独立批准，不由总重构意图推导。
- 与并行任务：收尾观察UI-INTERACTION-SPEC-04 / ARCH-02已独立APPROVED并实施中，其批准只覆盖自己的范围。本session保留并复用其最终教材目录/学期/普通录入交互，交叉修改由协调session合并；Education主范围已获本轮研发批准，00 具体合同、两份新 DREV 与共享提案均获批，已收到 UI05 最终交接。普通新录入默认今天、教材只在设置逐科配置；历史补录的日期和章节进度是独立流程。

## 2. 当前行为和证据

当前运行/本地/交付的区别及逐文件哈希见总方案§3和发现基线。上述源码证明现有数据形状/调用边界，**未运行本Spec行为测试，不能从源码读取得出新功能通过**。沿用对应已批Spec和EVD作为历史基线，新增差异必须新证据。

本Spec入口调用链：

```mermaid
flowchart LR
  MP[原生学习与错题UI] --> API[统一云传输与用例装配]
  API --> Domain[01..06领域服务]
  API --> Infra[MySQL 私有媒体 受支持任务执行]
```

## 3. 目标行为与顺序

1. 独占迁移编号/down_revision、模型注册、启动装配、公共API传输接线和总索引；先盘点旧提交/草稿/私有定义/错题/复习/媒体与实际Schema，出单链expand计划。
2. 领域owner提供模型和回填语义，10编写迁移：先新增兼容结构→旧新读适配→新写分阶段启用→验证后移除被替代路径。签名保留映射，禁止清库/历史进度重置。
3. 接线题层→模板/查证→聚合确认、错题核对、进度补录及两套原生页面。10只编排，不复制领域规则；records主宿主仍由07接线。
4. 验证当前数据库支持矩阵SQLite/真实MySQL5.7，实际索引计划、10k/50k多租户数据的页查询O(1)、响应上限、幂等并发和清理合同。
5. 按EDU-CORE-TEST-01建立真实66图输入的标注/独立复核/文档族划分及至少32份合成/对抗材料；历史像素重复附件不增独立分母。基线与候选各三次，记录逐题转写/分科/目标粒度/匹配/来源/漏题/误收/拒识/成本；实际模型/MCP、原生及内容review另记，不混成单一成功率。
6. 云执行不得新增响应后的后台线程/轮询承诺；用已批准受支持执行器/任务触发链路，验证租约/缩容/恢复与取消。既有仅备题的CPU例外不能泛化到新识别任务。
7. 原始风格两档原生节点/截图与真实E2E、真实媒体权限/补图、设备/a11y等缺项实记；其他主题先在隔离验证环境延期，生产开放新流程前须明确范围与可用呈现。
8. 独立Review固定完整快照；检查Feature/Behavior/Architecture/UI/API/Spec/EVD及发布文档冲突，迁移当前事实正文而非只追加。
9. 发布严格走现有playbooks，只有用户另行授权才执行；后端正常部署、客户端开发上传分别绑定源码。必需人工步骤输出标准【需要人工操作】块，上传/体验/审核/正式区分。

```mermaid
sequenceDiagram
  participant U as 协调发布者
  participant S as 隔离环境
  participant P as 云平台
  U->>S: 冻结各Spec源码/合同与证据
  S->>P: 执行迁移/真实服务E2E/恢复/Review
  P-->>S: 按另行授权部署后端和上传客户端
  S-->>U: 分别核对源码交付与未验事项后归档
```

## 4. 范围、不变量和消费边界

- 非目标：不清空生产历史、不自动提审或正式发布、不因开发DONE把NOT_RUN改PASS，不包含延期独立五轮复习。
- 必须保留：家庭/孩子服务端scope、当前权限与归档/清理守卫；AI只是提案；判题仅既有主动assisted例外；不判断掌握/打分；模型不定日期；手动录入/反馈；occurred_at和created_at分开。
- 知识定义确认、错题收录、已学确认和复习反馈各有独立语义；一次操作不能隐式授予其他写权。
- 本session不是唯一工作者，不回退他人改动。公共DTO归00、迁移/全局装配归10、records主宿主和共享组件归07，其余仅按§9拥有路径改动。

## 5. 领域、数据和状态

先出字段/存量/映射清单，按family/child有界迁移，保留日志只含计数/摘要。新写启用前验证旧版能安全读；不能时禁止直接回滚旧写者，先停新写并保留新数据或恢复兼容版。生产备份/恢复执行需现有门禁，恢复演练不得覆盖生产新数据。

```mermaid
stateDiagram-v2
  [*] --> local_verified
  local_verified --> cloud_delivered: 对应端源码交付匹配且成功
  cloud_delivered --> done: 记录验收缺项后DONE并迁completed
```

此图表示本能力的主要状态，任务终态/重试/取消/冲突以及题、提案、正式记录的分离遵守公共合同§7。实施前在各自严格枚举中覆盖所有非法转换；已正式提交的数据不被未确认提案修改。

## 6. 接口、失败与重试

注册00冻结路由与capability，所有业务统一api.js；接线不改变领域合同。API不等待超过云请求预算的识别，返回持久化受理/状态，不把队列受理说成业务完成。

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

- 推荐：10协调集成session；全局装配/迁移/发布证据/当前事实合并；领域业务修改交owner，不趁集成重写。数据/接口方向见公共合同§1，跨域只走合同/服务，具体实现不进router。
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
- Architecture confirmation: EDU-MP-ARCH-01，按上述用户研发指令获批主范围。00/10 具体修订及 ADR 以本次集中批准为限。

### 8.1 同一操作的登记、并发与签名


推荐在现有持久层提供封闭的 Education 操作登记接口，由 bootstrap 向各正式命令注入。仅接受经授权的主体范围、固定命令、唯一键、请求摘要、版本与恢复位置。调用方拥有事务和授权决定。登记接口不读题面、学习、作答或进度表，不独立提交、调用领域或定义新传输格式。按合同 §8–9 记录 operation 和片级结果关联，领域收据仍是正式结果权威。跨域只调用公开接口，禁止读取持久层私有表。代价为一套受限登记、清理和并发测试。每域独建同名索引无法保证家庭内跨命令冲突，路由中间件单独写入又可能与业务事务分离。

```mermaid
flowchart LR
  B[bootstrap] --> D[原领域命令]
  B --> R[受限操作登记]
  D -->|同一短事务| R
  D --> F[领域正式事实与逐项收据]
  B --> K[选择签名适配]
  C[进度应用服务] -->|已授权原集合| K
  C -->|正式补录| L[learning 命令]
```

```mermaid
sequenceDiagram
  participant A as 已认证入口
  participant D as 领域命令
  participant R as 登记接口
  participant S as 选择签名适配
  A->>D: 请求及操作键
  D->>D: 重核归属、权限、冻结与摘要
  D->>R: 读取或登记家庭内操作
  alt 已存在
    R-->>D: 同主体同请求收据或冲突
    D->>S: 仅重建仍有效且未消费的原选择
  else 新操作
    D->>D: 检查版本、锁与原范围
    D->>R: 片内推进收据和位置，与业务同提交
  end
  D-->>A: 已落收据、原余量或明确冲突
```

恢复状态沿用 00 的 SaveReceipt，流程为未登记 → 已登记 → 每片推进 → 全部完成或保留已存与未决，失败片回滚。操作过期不可复活，重放旧收据不重新授权。查询先核 scope，命令类型只接受已注册领域。接口不允许调用方自由改写他人命令或跨家庭记录。记录匿名的冲突计数、恢复耗时、过期和失败次数。

按合同 §6，选择句柄使用隔离的受管密钥版本和固定用途。06 判定选择是否有效，04 持正式写入。10 只提供按原版本签名、验证与重建的受限能力，原材料和密钥不进入日志。密钥版本不可读时拒绝新写，历史收据仍可按权限回看。旧版保留至相关有效期结束，不自动延长。轮换演练只用虚构密钥，真实配置需另核。签名、登记和清理都是封闭接口，无任意工具或通用回调注册。

## 9. 预期文件变更、替换与所有权

proposed 表示原始计划新增路径，实际落点见 §16；现存路径已通过仓库发现核对。局部新文件不得与其他session重复职责。

| 文件/路径 | 动作 | 原因/职责 |
|---|---|---|
| `apps/api/migrations/versions/` | add single ordered chain | 分配具体编号前重核heads，禁止各session并行写 |
| `apps/api/src/push_kids/bootstrap/app.py` | modify | 注入port/路由/执行与完成接线 |
| `apps/api/src/push_kids/bootstrap/analysis_completion.py` | modify | 领域完成编排与权限/租约重核 |
| `apps/api/src/push_kids/persistence/` | registration + restricted operation records | 注册领域模型，操作登记仅限下表，不引入反向业务依赖 |
| `apps/miniprogram/utils/api.js` | modify | 统一新契约传输/能力适配 |
| `tests/frontend/education-api.test.js` | add | 既批传输的定向用例，保护双能力、云端与本地身份、幂等键和错误包络。主会话于 2026-12-12 核对落点 |
| `apps/miniprogram/app.json` | modify if approved design requires | 新子页注册；不擅自改Tab |
| `tests/integration/test_education_migration.py` | add proposed | SQLite/MySQL迁移/兼容/恢复/清理 |
| `tests/integration/test_education_end_to_end.py` | add proposed | 实际服务接线与无禁止副作用 |
| `specs/evidence/education-20261212/` | add proposed | 版本绑定质量/原生/DB/回滚/Review证据 |
| `docs/domain/、docs/architecture/、docs/design/frontend/ui/、docs/deploy/` | modify verified facts only | 单owner合并最终当前事实，Spec状态随真实交付更新 |

### 9.1 具体增量


以下路径除另注外相对 apps/api/src/push_kids/。不改其他会话的领域模型、DTO、页面、判题或正式事务。新文件按原范围及执行记录中的既有操作落点核对。

| 路径 | 限定动作 |
|---|---|
| apps/api/migrations/env.py、platform/database.py | 领域注册、SQLite 与目标版本精确结构检查、兼容构建识别，禁止通用放宽旧校验 |
| tools/repair_empty_analysis_proposals.py、tools/repair_historical_knowledge.py、tools/rebuild_historical_review_materials.py | 三处原主库工具在业务会话前显式执行 create_schema(verify_only=True)，只校验既有库。SQLite 禁止建库、建目录或补表，MySQL 沿用正式校验。命令、业务与参数不变 |
| tests/integration/test_staged_mysql.py、tests/integration/test_mysql_runtime.py、tests/integration/test_supersession_mysql.py | 已迁测试库按真实启动顺序，在首次使用业务会话前显式 verify_cloud_schema() |
| tests/integration/test_weekday_time_slots_migration.py、tests/integration/test_canonical_knowledge_migration.py | 仅拆分合成 SQLite 版本化显式迁移与未版本化本地升级夹具，保留原业务、历史、约束与触发器断言 |
| persistence/education_operations.py（新增） | 仅操作及片级登记模型、受限登记服务，扩展原 registration only 范围。实例由 bootstrap 注入 |
| bootstrap/education_selection.py（新增）、platform/config.py | 仅选择签名适配和隔离版本配置校验，不改变云实例或默认执行模式 |
| bootstrap/education.py（新增） | 仅装配既有 Education 端口、能力协商与传输错误。app.py 交接后最小挂载。bootstrap/analysis_completion.py 编排同一输入的分片、直接父题上下文和完成校验 |
| planning/service.py | C04 仅两处读取已核身份的投影。不改规划策略或清理权限 |
| agent_processing/pipeline.py、worker.py、stage_provider.py（同目录） | 在学习和错题原分流点接授权题源、阶段和版本隔离，保留旧任务，不另加响应后轮询 |
| data_management/worker.py | 调用领域提供的清理与媒体保留检查，按依赖编排，不直接写领域表 |
| tests/integration/test_education_operations.py（新增） | 隔离双库重放、签名与清理并发，仅合成数据。迁移、端到端仍走原文件 |
| tools/evaluate_education.py（新增） | 离线匿名清单、固定分组、三轮分层计量、缺项拒绝与摘要校验。不得直接读取真实儿童材料或发网，真实调用由另行获批的受控执行环境处理 |

- 旧实现替换：同用例原路径被新合同接管后迁移所有消费者，删无消费者逻辑/导出/测试；仍服务旧草稿/客户端的薄适配保留。
- 兼容窗口owner为本能力session与10。10在对应新客户端交付后7天做一次读兼容/旧调用盘点；只有活跃旧草稿能安全读取、回退验证完成且无旧写消费者时清理；仍活跃则记录明确续期与恢复条件，不静默删除。
- 不能改的共享路径：非本owner的DTO、Alembic、bootstrap、全局API、records宿主和他人测试。发送接线/契约变更说明，不整文件覆盖。
- 当前事实文档只在验证后修改，见§16。

## 10. 非功能要求

- 有界列表/聚合/查询数/响应预算、scope-leading索引与真实SQLite/MySQL执行计划按公共合同及BE-PERF-READ-001..006。
- 外部调用预算/阶段耗时/失败和重试可观察，计数用于定位漏题/漏目标，不能记录儿童原文。
- 前端适用时，原始风格390×844/430×932及相关状态保留原生节点/PNG证据；HTML只供设计，不替代原生。44px触控、包体1,500,000字节及FEC预算不得放宽。
- 未经测量不承诺线上准确率/延迟；EDU-CORE-TEST-01阈值已随本修订研发授权冻结，变更须新修订确认；成本/延迟上限按合同 §7，计费前补足单价与授权。拒识/误判/漏题/证据归属按学科/模板分层，原始输出与宿主校验后结果分别统计。

## 11–12. 验收标准与Required Test Points

每行的预期结果即对应AC；Given为该行场景和有效scope，When从真实或受控入口执行，Then须满足完整可观察结果，且无被禁止副作用。不得只检查mock调用。

| TP / AC | 场景 | 必须观察的结果 | 层级 | Case/拟建文件 |
|---|---|---|---|---|
| 10-TP-01 / AC-01 | 迁移历史 | 新库、旧Schema带真实形状合成历史、已有12日增量均可升级；身份/发生时间/反馈/到期保护摘要一致。 | integration/DB | tests/integration/test_education_migration.py；SQLite+MySQL5.7 |
| 10-TP-02 / AC-02 | 跨链E2E | 多科同页→题源→知识聚合→确认重开；错题逐题→纠正；教材调整→补录不复习，真实装配不用全mock。 | E2E/integration/native | tests/integration/test_education_end_to_end.py + 原生两档 |
| 10-TP-03 / AC-03 | 隔离清理 | 跨family/child拒绝、只读/归档/清理冻结、共享媒体引用保留、整档案清理与取消租约完整。 | integration/MySQL | FEAT005/006与media真实合同 |
| 10-TP-04 / AC-04 | 规模预算 | 10k/50k数据查询O(1)页SQL、family索引实际EXPLAIN、64KiB分页/100KB传输边界、setData/节点/包体符合FEC。 | scale/native | 真实DB计划/请求计数/资源报告 |
| 10-TP-05 / AC-05 | 合成/对抗质量集 | 保留至少32份合成材料，补真实图未覆盖的鸡兔同笼/数线段及语数英混科、重号/跨页/小问、六模板、未知题型、注入/伪ID/冲突/缺图；与真实集分别报告，不以同源裁片凑独立材料数。 | live/content | 与10-TP-09及EDU-CORE-TEST-01共同必需；实际模型/MCP执行与内容review独立报告 |
| 10-TP-06 / AC-06 | 恢复回退 | 崩溃租约恢复、并发重复确认、停新写后兼容回退可读、备份恢复隔离演练和云缩容恢复。 | operational | 实际DB/执行环境；NOT_RUN不得替代 |
| 10-TP-07 / AC-07 | 检查与评审 | 适用Python/JS/static/架构/设计政策、完整任务快照独立review与文档冲突检查。 | static/review | AGENTS命令与REVIEW.md |
| 10-TP-08 / AC-08 | 云交付 | 后端正常部署和小程序开发上传各绑定manifest SHA；体验/审核/正式状态独立。 | operational | docs/deploy/playbooks + 另行发布授权 |
| 10-TP-09 / AC-09 | 两个核心Skill真实效果 | 全66图登记、金标独立复核及文档族划分完成；原图/派生/合成分别计数，基线与候选各三次，逐阶段/学科/模板报告；关键误收/误并/串源/越权为0，原生与DB闭环单独验收。 | live/content/native/E2E | [EDU-CORE-TEST-01](../education/EDU-CORE-SKILL-TEST-PLAN-01.md)全用例及资产清单；金标未完/未运行不得报PASS |

### 12.1 补充验证


- 10-TP-01/02/03/06/07 增补同家庭跨命令同键、两个家长、大小写、跨孩子、并发首片、片内中断、响应丢失、已删或失权重放。任一失败验证无额外写入。101 项仅续原余量，过期、旧密钥遗失、切换、消费、归档、外部覆盖变化不产生第二张有效凭据。
- 10-TP-04 另测登记索引与清理计划、查询上界、匿名观测及依赖 DAG。10-TP-05/09 加入未复核标签、泄漏文档族、缺费率、缺轮次、缺层和分母为零等拒绝或缺项路径。不放宽原门槛。
- 平台新执行器、真实来源准入、受保护补偿及其他域 §9 增补保留独立门禁。当前不启用。关闭相关新命令仍须保留旧读与授权收据，清理或撤除登记服务前先证明无未决依赖。

- 定向命令（计划时尚未创建的两个测试文件均已落地，分版本执行结果见 §16）：`uv run pytest tests/integration/test_education_migration.py tests/integration/test_education_end_to_end.py -q`。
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

- 2026-12-12 首轮无生产或测试代码变更。[旧链基线](../evidence/education-20261212/EDU-10/EVD-10-BASELINE-01.md)在隔离 SQLite 10 项、MySQL 5.7.44 8 项通过。首轮单 head 0035，MySQL Alembic check 通过，SQLite 的 learning_records 仍有 4 个既有索引差异，检查失败。未连接生产。
- [公共合同修订 02](../education/EDU-CONTRACTS-01.md)、[候选范围增量 EDU-10-SPEC-03](../evidence/education-20261212/EDU-10/EDU-10-SCOPE-03.md)与[迁移及恢复提案 ADR-EDU-10-01](../evidence/education-20261212/EDU-10/ADR-EDU-10-01.md)均已获批，原增量稿状态仅为审阅时快照。本地单链 0035 → 0036（33 表与错题兼容列）→ 0037（取消时钟和收据索引）。
- [执行矩阵与合成材料草案](../evidence/education-20261212/EDU-10/TP-PLAN-01.md)及[跨域待决事项](../evidence/education-20261212/EDU-10/INTEGRATION-DECISIONS-01.md)供 00 和主会话审议。66 图文件及解码核对完成，未冻结金标或文档族。迁移、登记、身份投影与离线评测检查已局部 Red/Green。实际模型/MCP、真实内容端到端、原生/真机、发布均 NOT_RUN。并行交互已进到单独批准的 UI-INTERACTION-SPEC-05，已按最终宿主接入默认关闭的工厂和传输，版本及[首轮包体](../evidence/education-20261212/EDU-10/PACKAGE-04.md)及[两图无损重压复核](../evidence/education-20261212/EDU-10/PACKAGE-05.md)分别留证。
- 当前事实合并计划：协调session按实际diff核对并修改受影响Feature正文、Behavior Catalog、Architecture、UI current-state、API、EVD与发布文档；删除被替代的当前描述，保留历史证据及原批准快照。
- 与当前代码/文档关系：[本地实施与检查](../evidence/education-20261212/EDU-10/INTEGRATION-04.md)只记录已验切片。2026-12-13 已接工厂、全局传输、同主体取消原根和同一活租约的全量目标复核，未启用生产能力。生成计划跨重启、完整执行器、真实内容及真机未验。[首轮后端评审](../evidence/education-20261212/REVIEW-EDU-10-BACKEND-R1.md)为 BLOCK，[修正与双库复测](../evidence/education-20261212/EDU-10/EVD-10-BACKEND-R1-06.md)完成局部验证。
- [后端第二轮评审](../evidence/education-20261212/REVIEW-EDU-10-BACKEND-R2.md)确认首轮四项修复，新增复核窗口误用旧逻辑和列缺省值漂移两项，结论 BLOCK。按[前提复核](../evidence/education-20261212/EDU-10/PREMISES-10-R2-07.md)落实实例内会话失效、外删前复核及默认值校验。[07 修正与复测](../evidence/education-20261212/EDU-10/EVD-10-BACKEND-R2-07.md)已由[第三轮独立评审](../evidence/education-20261212/REVIEW-EDU-10-BACKEND-R3.md)限定通过。[07d 本地扩面](../evidence/education-20261212/PRIMARY-SQLITE-03.md)101 项通过，23 项 MySQL 专属检查跳过。
- 10-TP-05 · 2026-12-13 已按[原制备计划](../evidence/education-20261212/EDU-10/TP-PLAN-01.md)离线生成 [S01–S32 合成练习页](../evidence/education-20261212/EDU-10/synthetic-01/README.md)，32 份 34 页。[清单](../evidence/education-20261212/EDU-10/synthetic-01/files.sha256) 37/37 核符，仅代表材料制备，独立人工核验、真实模型与注入响应演练 NOT_RUN。未计入真实图或评测结果。
- [评测固定分组](../evidence/education-20261212/EDU-10/EVALUATION-GROUPS-06.md)的离线工具 `c502d5a7` 已核对 7 项。三轮有序批次或分层不齐、同批换运行编号、版本间批次不匹配均不得通过。用量保留，`attempts` 未绑定模型请求票据。66 图未人审冻结，24 单元及真实评测未执行。
- [源码包实测](../evidence/education-20261212/EDU-10/fec-source-01/MEASURE-01.md)的 HOST-04 与 FIX-06 合计 1,539,174 B，超现行门槛 39,174 B。[HOST-05](../evidence/education-20261212/EDU-07/host-05/EVD.md)为 1,542,966 B，超 42,966 B。旧版静态通过不能替代新版本。[包体与预检方案评审](../evidence/education-20261212/REVIEW-EDU-PACKAGE-DESIGN-R1.md)要求修订。[修订 04 复核](../evidence/education-20261212/REVIEW-EDU-PACKAGE-DESIGN-R2.md)后仅在隔离副本测得 1,480,760 B，[实际和副本各 714 项通过](../evidence/education-20261212/package-04/FULL-REPLAY.md)。实际仍超限，未调整门槛。
- EVD位置：[EDU-10 协调交接](../evidence/education-20261212/EDU-10/HANDOFF.md)，每条绑定 spec_revision 和 subject_revision。首轮为发现与验证准备，不改本修订范围或批准。
- Review / deployment / client upload: BACKEND_R3_APPROVED_LIMITED / NOT_DELIVERED / NOT_UPLOADED。
- 模型/档位/速度与用量：本轮主会话元数据以客户端为准，未派实施子代理；token明细未提供，收益NOT_MEASURED。

## 17. 完成门禁与生命周期

当前 APPROVED，合同及设计已批，各域依赖按交接推进，保持 specs/active；没有云交付，不得记DONE。
实施后须逐TP真实记录、必要独立Review、文档冲突核对和旧路径清退；对应端经匹配源码的云交付才DONE并迁completed。两端分别核对，验收缺项独立保留；取消则写理由迁rejected，不把本地通过当DONE。

## 18. 修订历史

| 日期 | Revision | 变更 | 批准 |
|---|---|---|---|
| 2026-12-12 | EDU-10-SPEC-01 | 依据Education迁移参考、当前本地事实与本轮Q1/Q2决定拆分 | DRAFT，未批准实施 |
| 2026-12-12 | EDU-10-SPEC-02 | 增补 EDU-CORE-TEST-01 并登记首轮发现与隔离基线 | 原主范围获批，字段级合同、路径扩展、UI 设计与发布未随之批准 |
| 2026-12-12 | EDU-10-SPEC-03 | 闭合操作登记、签名、精确结构检查、清理、双入口与离线评测范围 | APPROVED，发布未授权 |
