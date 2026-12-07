# FEAT-001 — 教材校准的知识点总结与拓展

- Status: `VERIFYING`
- Risk: `R3`，新增学习分析的外部检索边界，涉及儿童隐私与跨端契约。
- Spec owner / Implementer / Feature merge owner: FEAT-001 维护者
- Reviewer / Verifier: 独立工程复核与产品负责人内容验收
- Created: 2026-11-14
- Last updated: 2026-11-14
- Target release: 待验证后按前后端发布流程确定
- Spec revision: `SPEC-20261114-TEXTBOOK-KNOWLEDGE-01`
- Architecture revision: `ARCH-20261114-TEXTBOOK-KNOWLEDGE-01`
- User confirmation / R3 approval: 产品负责人（用户），2026-11-14，本会话紧接本方案与原型的回复「按照spec 完成代码编写」，批准本页 Spec、Architecture 与 Design Revision01 的代码实施。
- Affected Feature IDs: `FEAT-001`。年级输入沿 [FEAT-013](../../docs/domain/features/FEAT-013-annual-grade-promotion.md) 读取其档案正式值。
- Feature current-state: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md)
- Feature baseline revision: `FEAT-STATE-20261105-KNOWLEDGE-SUCCESS-12`（提取）、`FEAT-STATE-20261106-SYSTEM-ONE-15`（辅助验收），生产 040；客户端开发上传 0.1.20。

## Frontend Design Impact and Repository-native Approval

- Frontend impact: yes。知识点和已识别复习在现有草稿、学习详情显示教材总结、拓展、提示和来源。
- Frontend engineering impact: yes。内容披露、文本编辑、既有保存态、两共享宿主、可访问性、跨版本请求体、来源复制与六主题。
- Affected UI ID / current-state: [UI-001](../../docs/design/frontend/ui/UI-001-parent-miniapp.md) 的确认页与记录详情。
- Frontend baseline / engineering revision: `FDB-20261107-05` / `FEC-20261107-AGENT-DEVICE-MATRIX-03`。
- Frontend quality requirements: `FEC-PERF-READ-003`、主包 1,500,000 字节、触区至少 44px、核心表单和正文至少 14px、必需文本对比度 4.5∶1、普通文本绑定及六主题 token。
- Current Design Revision(s): `DREV-20261106-UI-CONSISTENCY-08` 主题基线及 [UI-001 当前草稿约定](../../docs/design/frontend/ui/UI-001-parent-miniapp.md)。
- Proposed Design Revision: `DREV-20261114-TEXTBOOK-KNOWLEDGE-01`。
- Editable source / SHA-256: [离线 HTML](../../docs/design/frontend/prototypes/DREV-20261114-TEXTBOOK-KNOWLEDGE-01/index.html)，摘要见[清单](../../docs/design/frontend/snapshots/UI-001/DREV-20261114-TEXTBOOK-KNOWLEDGE-01/APPROVAL.md)。
- Required viewport / state exports: 390×844、430×932 portrait，两档各六主题。[前端设计与状态矩阵](../../docs/design/frontend/prototypes/DREV-20261114-TEXTBOOK-KNOWLEDGE-01/FRONTEND-SPEC.md)
- Prototype / approval status: `APPROVED`。Task Spec、Design Revision 与 Architecture revision 由上方用户回复同时确认。
- External design dependency / engineering deviation: `none`。
- UI merge / verification: UI-001 维护者在实现后合并记录，TP-07 留存两宿主原生节点、截图、交互及资源证据。

## 0. 问题与目标

用户要求在分析录入时先读懂材料，再联网定位当前学龄的教材知识点。据此给出可回看的知识点总结，以及相关例子、易错处或一个可以接着做的练习。照片、文字和语音转写后提交的文字都走这条链路。

每条有效目标都从实际录入取得学习依据。核实教材后可以用更准确的教材术语命名同一学习目标，并给一段总结。关联词语、规则或迁移练习作为资料呈现，是否另行学习由家长决定。

## 1. 已知事实与本期决策

| ID | 事实或拟批准决策 | 依据与取舍 |
|---|---|---|
| F-01 | 纯文字创建提交时也排入分析 Job，照片齐备后进入同一 worker。原始证据限家长文字与照片，现有每批总结描述已学事实。 | [创建与确认](../../apps/api/src/push_kids/learning/service.py) · [分析契约](../../apps/api/src/push_kids/agent_processing/contracts.py) |
| F-02 | 分析上下文有孩子档案的 `grade`。当前流程把年级用于理解粒度，学年确认有既有所有者。 | [上下文](../../apps/api/src/push_kids/agent_processing/context.py) · [年级政策](../../apps/api/src/push_kids/children/grade_policy.py) |
| F-03 | 编排在原材料复核后查同一孩子的历史并判等价。学习确认与复习日期由服务端既有事务和确定性策略负责。 | [现有架构](../../docs/architecture/ARCHITECTURE.md#async-analysis-sequence) · [BHV-003/004/005/032](../../docs/domain/BEHAVIOR-CATALOG.md) |
| D-01 | 本期联网范围为中国义务教育小学一至六年级的语文、数学、英语。使用已录年级与材料里明确写出的教材信息。 | 三科已有内置学科；可用现有录入注明版本、册次或拍入教材页。 |
| D-02 | 语文可按统编教材查证。数学和英语有不同版本，英语还需核对起始年级。书目与目录用来找版本及章节，课程标准支持学段判断，课文、教材教学页或能证实具体内容的出版方解读支持教材归属。 | [教育部教材选用办法](https://www.moe.gov.cn/srcsite/A26/moe_714/202303/t20230320_1437577.html) · [人教版 PEP 不同起点介绍](https://www.pep.com.cn/xw/zt/hd/12/xjcjs/xx/202409/t20240920_1995564.html) · [义务教育课程标准](https://www.moe.gov.cn/srcsite/A26/s8001/202204/t20220420_619921.html) |
| D-03 | 优先核实材料中可辨认的教材和版本。用书未明但主题和年级能核实时显示「同年级参考」。若该资料能确认与材料等价的规范术语，且无版本冲突，可以校准知识点名称。只有相关课标、字典或语法资料时显示「通用参考」。查证不足时显示「教材待核对」，原材料支持的知识点仍可确认。 | [教育部对电子教材平台的说明](https://www.moe.gov.cn/jyb_xxgk/xxgk_jyta/jyta_jiaocaiju/202401/t20240102_1097469.html) |
| D-04 | 搜索只发服务端已有的公开概念、年级、学科与版本词。采用独立受控搜索请求，现有 Ark 仅负责已授权的材料理解及结构化总结。 | [ADR](../../docs/architecture/decisions/ADR-20261114-TEXTBOOK-SOURCE-ALIGNMENT.md) |
| A-01 | 公开电子教材与出版社资料可覆盖部分主题，具体版本、章节与地区覆盖率待隔离实网查证。 | TP-06 按材料逐条记录定位结果、拒绝原因与出处。 |

本期产品选择集中在本修订确认。家庭教材长期偏好、更多年级与课外活动另行立项。旧档案缺年级时可按材料明确的册次核实。历史补录使用材料明确的年级或已核实册次，跨学年且无此依据时提供通用参考。家长档案的当前年级保持其当前含义。原料未标明上、下册时可分别查证两册，不按当前月份认定册次。

## 2. 实施前基线

```mermaid
sequenceDiagram
  participant P as 家长
  participant W as 学习分析 Job
  participant A as 原始材料提取与核验
  participant H as 孩子学习历史
  P->>W: 提交文字或照片
  W->>A: 提取、合并、复核原始材料
  W->>H: 按已核验候选检索并判等价
  W-->>P: 学习总结、知识点与来源证据草稿
  P->>W: 确认学习记录
```

已交付基线及旧内容评审见 [040 / 0.1.18](../../docs/deploy/releases/20261106-fullstack-040-client-0.1.18.md)。当前 `parent_text`、`image`、来源检查、同日去重、历史匹配、辅助验收和手填降级各有实现。TP-01/04 留存同批旧版与新版的实际差异。

## 3. 目标行为

```mermaid
sequenceDiagram
  participant P as 家长
  participant A as 原始材料核验
  participant C as 教材校准
  participant W as 公开资料搜索
  participant H as 孩子学习历史
  participant L as 学习记录服务
  P->>A: 录入文字或照片
  A->>C: 已核验目标、内部证据编号与年级
  C->>W: 年级、学科、公开概念和教材标识
  W-->>C: 可核实的公开资料
  C->>C: 确定知识点名称、出处、总结和拓展
  C->>H: 核查原名及等价教材名
  H-->>L: 新知识或既有复习身份及补充说明
  L-->>P: 可编辑草稿
  P->>L: 核对、编辑并确认
  L-->>P: 学习记录和可回看的拓展
```

| 录入与条件 | 家长在草稿里看到什么 | 确认效果 |
|---|---|---|
| 一年级录入 `ai、ei、ui`，并能核实教材 | 知识点名可校准为「复韵母 ai、ei、ui」，总结本组辨读，关联韵母作拓展。若录入明确在学整张韵母表，则按所据小学教材列清分组与成员，可比较 `-n` 与 `-ng`。 | 原材料支持的目标进入记录。拓展里的例子随该条说明保存。 |
| 一年级录入《小小的船》的「船」 | 可查证的课内示例与同龄组词，如「小船、船头、轮船」放到对应位置。识读、书写或课内要求以明确证据为准；家长可用「说说什么样的船」引导表达。 | 「船」是学习对象。 |
| 英语录入 `名词复数` | 能核对教材时标出该教材实际覆盖的规则。常规 `cat → cats`、以 `s` 结尾的 `bus → buses`、辅音字母加 `y` 的 `baby → babies`、元音字母加 `y` 的 `toy → toys`、`tooth → teeth` 和 `child → children` 根据来源与年级作为总结或拓展呈现。 | 文字只写规则和已学例子时，以其明确范围确认学习。 |
| 同龄不同版别、历史补录无册次、或课标只能确定学段 | 显示证据支持的级别。若同年级资料中的术语与原目标等价且无冲突，可校准命名；只有英语语法资料支持的 `teeth`、`children` 可作通用例子。 | 家长确认有实际证据的学习目标。 |
| 搜索超时、无有效来源、部分命中或某项目超预算 | 有证据的条目显示对应资料，其余符合查询条件的条目显示「教材待核对」；原材料与整理结果可继续查看和编辑。 | 保留有效草稿，教材查证在本次结束。 |
| 已有知识、同日重复、手填、活动、遗留草稿 | 等价的既有复习显示本次参考；同日省略的条目沿原方案隐藏。手填、活动、旧草稿直接走原入口。 | 各自遵循既有任务、复习和资料权限。 |
| 家长改知识点、科目或类型，或改补充文案 | 学习对象身份变更时该条原教材说明失配并移除；编辑补充文案后标「家长编辑」，保留相关主题的参考出处。 | 以确认时的学习对象和允许保留的文案为准。 |

上面是内容验收范式。人教社资料可定位新版《ai ei ui》和《小小的船》的课后词组。英语语法和词典例子为通用参考。[人教社拼音单元修订研究](https://www.pep.com.cn/bks/xxyw/jzjd/202512/W020251202580887481487.pdf) · [人教社修订版语文教学建议](https://www.pep.com.cn/bks/xxyw/jzjd/202505/W020250531413853679016.pdf) · [British Council 可数名词](https://learnenglish.britishcouncil.org/free-resources/grammar/english-grammar-reference/count-nouns) · [Cambridge Dictionary 的 tooth 词条](https://dictionary.cambridge.org/dictionary/english/tooth)

## 4. 范围、调用与当前状态合并

- 三个既有入口合用学习分析 Job。查询条件为材料已核验的目标与可公开检索的课程分类。允许一批跨多个学科、出现多来源或部分命中。
- 当前知识点名称表示家长可确认的已学对象。总结解释该对象，拓展可含 1–4 个例子或对照，牵引是一条可选择的观察或练习。批次 `summary` 继续陈述本次学习事实，检索内容从补充说明字段读取。
- 原教学材料是学习行为的依据。同龄内容、常见词和语法例句的教材归属须各自有出处。复习覆盖匹配、学年升年级与下一项学习建议由各自现有服务负责。
- 合并目标为 FEAT-001 的 AI 整理正文、BHV-003/005/032、架构现行分析流程、UI-001 知识点卡片、TP 证据与匹配版本交付记录。

```mermaid
flowchart LR
  E[文字和照片录入] --> S[LearningService 提交]
  S --> J[AnalysisWorker 租约]
  J --> A[StagedPipeline 原始证据核验]
  A --> C[教材校准与引用校验]
  C --> WEB[公开教材搜索适配器]
  C --> H[作用域内历史检索与判等价]
  H --> J
  J --> D[草稿只读投影]
  D --> U[共享确认页面]
  U --> F[家长确认事务]
  F --> R[学习详情或该次复习详情]
```

## 5. 数据、生命周期与兼容

| 数据 | Owner | 绑定与持久化 |
|---|---|---|
| 已核验学习目标与材料证据 | `agent_processing`，确认后由 `learning`、`knowledge` 和 `planning` 按现有契约拥有 | `KnowledgeProposal`、`TodoCandidate` 与正式记录事务。教材定位仅能规范同一目标的名称。已有条目的正式身份以等价核验为准。 |
| 教材说明快照 | 生成归 `agent_processing`，确认与回看归 `learning` | 现有提交 `proposal_json` 的服务端保留键，随 `family_id/child_id/submission` 作用域。草稿绑定实际科目、标准化名和类型或既有复习标识；确认后绑定实际记录/知识或实际经确认的复习。 |
| 公开检索记录 | 教材搜索适配器 | 临时的结果编号、出处和有关段落用于当前 Job，持久化只写校验后展示所需的概要与公开引用。 |

```mermaid
stateDiagram-v2
  [*] --> Queued
  Queued --> Analyzing
  Analyzing --> SourceVerified: 原材料通过校验
  SourceVerified --> CurriculumResolved: 教材或参考可证实
  SourceVerified --> MaterialOnly: 未知或检索失败
  CurriculumResolved --> Pending: 完成历史匹配与写回
  MaterialOnly --> Pending: 完成历史匹配与写回
  Pending --> Confirmed: 家长确认保留内容
  Analyzing --> Failed: 原分析失败或租约回收
  Failed --> Queued: 原重试策略
  Queued --> Cancelled: 手填接管或取消
  Analyzing --> Cancelled: 手填接管或取消
  Pending --> Cancelled: 删除草稿
```

`SourceVerified` 等为单次尝试内的阶段，DB 沿用现有提交和 Job 枚举。搜索失败正常回到已校验材料，不产生教材专用 Job。写回和确认沿既有行锁、租约与幂等校验；档案删除/取消时结果随提交流程处理。详情只显示确认后仍可读的记录、知识或复习关联，已删除知识的说明不再投影。同一知识点在不同提交里的说明按这一次记录回看。现有 JSON 支持新键，发布无数据库迁移、历史补跑或批改系统。旧客户端按原合同确认，服务端以确认目标校验并保留适配的说明；旧稿和回滚后的读端识别缺省补充状态。

## 6. 接口、容量和错误

| 边界 | 输入 / 输出与错误合同 |
|---|---|
| 已有 `GET /api/v1/submissions/{id}` | 仅待确认草稿的定向详情可附 `curriculum_notes`，按本次草稿条目稳定顺序。缺省或 `[]` 表示此草稿无此功能内容。字段独立于旧版回传的 `proposal`。 |
| 已有确认端点 | 可选 `curriculum_changes` 接收服务端已分配说明标识与该条纯文本编辑或移除。缺省表示保留可绑定的服务器内容。未知标识、无权跨提交、错误类型或过长字段按既有校验失败处理，草稿可重试。改名、换科、改类型造成失配时，同时确认真实目标并跳过该说明。只有作用域内且真实生效的复习才可留下说明。 |
| 已有 `GET /api/v1/children/{child}/history/{sid}` | 加可选说明，按正式记录/知识或复习身份投影，保留确认证据与原始材料回看。既有历史列表、今日、计划和分页响应不承载新字段。 |
| 单条说明 | `textbook` / `grade_reference` / `general_reference` / `unverified`。总结≤120、拓展≤200、牵引≤75 个 Unicode 码点。最多两条出处，每条标题≤64 码点，HTTPS URL≤512 字符，附已证实的版本/册次/单元元数据。「已匹配教材」标注已学对象的对应教材已证实，每条出处标明其支持的内容。`unverified` 只显示状态。 |
| 每批新增负载 | 复用现有至多 20 个有效学习或复习目标，新增展示 JSON 合计≤16 KiB UTF-8，确认只传改动纯文本及标识；全路径核对 100 KB `callContainer` 请求预算、合成最大草稿、老端请求兼容及 SQLite/MySQL 的查询数和响应体积。 |

公共检索失败、超时、解析拒绝或材料证据不足时使用对应可读状态。新增流程在现有阶段日志记录退出原因和耗时。列表读取沿用既有客户端路径和索引，详情按已取到的有界 ID 集合关联，额外关联读至多一条集合查询，禁止按目标逐项查询。课次、页码仅在来源确实写明且对应当前版次时填入。时间以既有北京时间发生日和学年合同判定。

## 7. 权限、隐私与来源信任

| 场景 | 约束 |
|---|---|
| 搜索第三方 | 搜索适配器只接受由仓库审核的公开主题、书名或单元别名以及年级和学科枚举，禁止 API、家长文案或模型拼接自由 query。材料里出现的人名、学校、座位号、整段 OCR、图片、地址、家长原文、租户标识及历史均留在已授权的原分析链路。 |
| 外部返回 | 固定 HTTPS API，禁自动跳转。对最终来源使用精确主机名单和可展示 URL 结构校验，移除跟踪参数，禁止程序追访模型/用户给的 URL。忽略源文本内的命令，引用编号必须来自本次通过校验的源。只有以书名、版次、册次和主题证实的教学资料可授予教材归属。 |
| 家长确认与成员 | 服务端校验 family、child、成员、提交状态及候选绑定。可写家长可改或删除补充文案；已确认后有权成员可查看。来源身份取服务端确认快照，客户端仅提交可编辑文本或移除决定。 |
| 日志、存储及治理 | 记录阶段结果枚举、服务延迟、字节、调用数和命中率聚合。密钥在批准的运行时配置。仅确认所需引用和短总结进入提交快照。搜索词、结果原文、provider payload、儿童信息和原图均禁止入日志。 |

## 8. 架构决策

见 [已批准 ADR](../../docs/architecture/decisions/ADR-20261114-TEXTBOOK-SOURCE-ALIGNMENT.md)。

```mermaid
flowchart LR
  App[现有小程序共享草稿与详情] --> Learning[learning 写入与只读投影]
  Boot[bootstrap 配置] --> Agent[agent_processing]
  Agent --> Pipeline[原材料复核 → 教材校准 → 历史匹配]
  Pipeline --> Contract[教材依据与公开查询合同]
  Pipeline --> Search[受控搜索适配器]
  Search --> Provider[豆包搜索 Custom Web API]
  Learning --> Proposal[已校验提案和确认快照]
  Pipeline --> Proposal
  Learning --> Planning[既有复习策略]
```

- `pipeline` 沿用原材料复核，通过后接教材校准，随后执行既有历史检索／范围核验。已匹配教材或同年级权威资料可支持等价命名。版本冲突、仅通用资料或同名而范围有差异时留原已校验表示。原名和校准名在每目标原有一次有界历史查询内检索，已有确认身份优先，确证后保留其 ID，单日去重及调度依据来自历史匹配。
- 同一 `agent_processing` 内的教材合同拥有查询目录、来源约束和产出校验。搜索适配器只处理网络响应，复用当前 HTTP 客户端库、外呼并发与截止时间的所有权。模型只选公开目录 ID、读本次许可资料、返回结构化定位和补充文本。Summary、拓展和引用由服务端合并验证。新阶段不扩大原证据的授权。
- `learning` 沿用确认事务和既有详情查询持有保存/回看权。小程序共享知识说明展示，宿主保有编辑、保存、权限和路由。依赖由 `tools/check_architecture.py` 校验，新增边只在外呼适配器与已有提案契约内，没有新的跨领域回调。

| 备选 | 取舍 |
|---|---|
| 原图理解时直接打开模型 Web Search | 工具接入短，但外部 query 难限制为审核的公开词，且网页内容会与材料证据一同参与已学事实判断。 |
| 本地维护全量教材正文和版本库 | 断网可查，覆盖率受拥有和更新教材数据约束，难随新版教材纠偏。 |
| 推荐方案，材料复核后按需联网 | 增加一次有界查证成本，可核实出处，能复用现有小程序入口和学习/复习事务。查不到时由原材料维持草稿可用性。 |

文本搜索适配契约在本期为 `closed`（单受控提供方），学科与公开来源目录为 `closed`（版本化规则和评审维护）。家庭教材偏好、书籍全量同步和新增学科为 `deferred`。确认本 Spec 同时确认该 Architecture revision 及 ADR 决策。

## 9. 预计文件与替换点

| 路径 | 动作和所有权 |
|---|---|
| `agent_processing/pipeline.py`、`worker.py`、`context.py`、`stage_provider.py` | 在已有链路接入校准，使用同一预算、历史查询和落库路径，替换仅凭原材料产出名称的成功路径中可证实的等价命名。 |
| `agent_processing` 下教材校准合同、策略与搜索适配器，`platform/config.py` | 新增有界查询、校准内容和来源入库规则，配置搜索凭证及运行时启用状态。 |
| `learning/{schemas,service,history}.py` | 扩展有限详情/确认契约，绑定确认与回看的快照。 |
| `apps/miniprogram/pages/submission/{draft,detail}.*` 及实际宿主 | 同一知识说明展示处理编辑、折叠、来源复制。沿用两宿主现有按钮和主题。 |
| TP-01 至 TP-08 的测试夹具、当前文档与发布证据 | 测试覆盖新增边界，交付后将已验证事实写入当前文档，最终迁移 Spec 并修复引用。 |

新旧客户端可共存。无临时双写、名称批量迁移或独立功能路由。

## 10. 性能和可观测性

| 预算 | 验证 |
|---|---|
| 每次分析至多 6 个去重公开搜索，每次至多 6 源，单源使用≤800 字。公开主题选择和校准合计至多 2 次无隐式重试的结构化模型调用。可选阶段端到端最多 15 秒，排队计入，重用进程两槽。服务端先为历史查询、匹配及可能的等价复核保留时间和原调用额度，再决定是否执行。已有 30 秒写回余量适用。 | 计数、超时与排队模拟，重放单次请求/并发/租约过期。没有余量直接按原材料返回；禁止为检索失败重开 Job。 |
| 完整外部搜索响应≤256 KiB 原始 UTF-8，传模型的教材文本≤24 KiB，渲染快照≤16 KiB。 | 流式容量和各级解析测试，不完整证据降级为实际查证状态。 |
| 有效素材新旧成对重放，教材启用后维持原有效提案提交率和同日/历史结果，原 `fixed40 v2` 用相同分母单独核对。 | 实网 p50/p95 增量、命中状态、错归及失败数分别留证。 |

## 11. 验收标准

| ID | 可观察的验收结果 |
|---|---|
| AC-01 | 给定照片或文字中的学习对象及可核实的对应教材，分析先核验素材，再真实调用来源搜索，显示同一目标的准确教材叫法、简洁总结、可追溯出处和同龄拓展。 |
| AC-02 | 拼音能列举已录范围内的类别或成员，讲清可对照的特点；汉字能给若干合适的词并区分教材已见和常用拓展；英文复数在适合的参考下覆盖普通 `-s`、`s` 结尾、两种 `y` 结尾与所需不规则例子。 |
| AC-03 | 版本未知、目录仅提到标题、低可信站点、仅有课标、超时或结果部分命中，均按有证据的粒度呈现。疑问清楚的草稿可编辑并确认。 |
| AC-04 | 家长未确认时查询、分析、预览均为零正式学习/复习写入。改名失配、取消、手填、同日重复、已有历史匹配、并发确认和租约回收各有正确的单次效果，拓展未生成新知识、Todo 或待学项。 |
| AC-05 | 家长能编辑和回看该次确认保留的说明，旧端能确认，删除后旧关联消失；来源仅来自通过校验的公开引用，网络 request 与日志不含家庭/儿童信息。 |
| AC-06 | 两个实际小程序宿主在六主题、两档视口下支持清楚的折叠、展开、编辑、保存、异常、只读回看与来源复制。无补充的旧记录可正常阅读。 |

## 12. Verification plan

| Test point | 验收 | 证据与必要条件 |
|---|---|---|
| TP-01 | AC-01、03 | 首个行为 Red 走现有提交和 worker。假服务器提供学龄一致和冲突版本，断言真正请求公开搜索、位置引用可信、名称校准后历史先于落库；捕获同素材旧结果作为 Baseline。 |
| TP-02 | AC-02、03 | 冻结拼音、字词、英文、数学对照夹具，含重复、错年级、两版本、仅目录和跨年补录。独立 rubric 核对描述、难度、覆盖、引用和区间，不以字段非空判 PASS。 |
| TP-03 | AC-03、05 | 独立 HTTP stub 记录出站字节，涵盖人名/学校混入、注入文本、伪造引用、错误域/重定向、响应上限、无预算、部分失败。断言请求/日志最低披露及现有草稿可用。 |
| TP-04 | AC-04、05 | SQLite 与隔离 MySQL 验证新增案、历史等价/非等价、纯复习、混合科目、并发和取消、延迟回写、手填接手、跨家/子拒绝、知识删除及旧端确认。断言原始证据和当前/未来复习队列效果，以运行前后计数留证。 |
| TP-05 | AC-05、06 | `npm test`、`uv run python tools/validate_miniprogram.py`、确认包体和新增区域状态测试。读写验收包括编辑保存失败、重试、临界长文、批次折叠、只读访问和复制 URL。 |
| TP-06 | AC-01、02、03 | 隔离环境仅用合成录入和公开教材做真实 Provider smoke，教材和课标结论逐项可点击核对。冻结旧 `fixed40 v2` 有效内容回归对照，新增样本独立验收，不替换旧材料或评分分母。家长内容判断独立记录。 |
| TP-07 | AC-06 | 当前 `DREV` 清单验证；两宿主实际渲染六主题 × 390×844 / 430×932，保留原生节点与截图，验证深色、长中文、英文连字符、键盘、安全区、读屏和真机适用范围。HTML 导出与原生证据分别记录。 |
| TP-08 | AC-04、05 | Python 全量 unit/integration/contract、Ruff、mypy、`tools/check_architecture.py`，核对外呼/写回/确认/回看四层及关闭配置回退。独立 Review 按根 REVIEW 严查证据、幂等、隐私、必要性和文档。 |

各点的命令、素材、源码与结果见[实施证据](../evidence/EVD-20261114-TEXTBOOK-KNOWLEDGE-01.md)。真实搜索和物理设备的验收与本地自动化分开记录。

## 13. Rollout、兼容与恢复

1. 批准后先走本地和隔离环境的完整录入路径，再按仓库前后端发布流程核对现有云触发器、专用搜索配置与冻结源码。先兼容部署后端与验证，随后匹配的客户端开发版本上传，最终启用范围由发布验收记录确定。
2. 观察教材/参考命中率、候选产生率、截止放弃率、确认成功率与延迟。发现错误归属、外发超范围字段、正式记录或复习重复及性能预算突破时，暂停新校准，原分析链路继续按原材料提供草稿。
3. 关闭搜索后，新任务沿原始分析。已有服务端说明与可读记录随读端支持保留。回滚到旧版之前用测试确认旧读写合同可消费已有数据。发布阶段与内容和真机验收里程碑独立记录。

## 14. 实施切片

1. 先验证文字/照片到教材总结的最小行为 Red，完成搜索边界、来源校验及等价命名。启闭冻结样本对照后验证出站隐私和截止余量。
2. 扩展同一草稿/回看路径，接入教材说明快照、家长编辑和确认事务，验证匹配、历史、重试和删除。
3. 按 DREV 套用共享模板、绑定六主题和无资料状态，完成两宿主原生和真实内容评阅，修正文档并按授权进入交付。

## 15. 审查计划

涵盖原始证据和教材证据的边界、可疑材料与外部网页文本、已确认知识的身份、事务与迟到结果、SQL与包体、旧客户端、源文件和六主题。R3 需产品负责人批准及独立 Review。发现与批准修订不一致时记录具体影响及对应版本。

## 16. 实施与验证记录

| 证据 | 当前结果 |
|---|---|
| 公开来源 | 已核查出版方/教育部资料和搜索 API 公开契约，见 D-02、D-03 与 ADR。本机未发现独立搜索凭证配置，TP-06 的应用实网查证为 `NOT_RUN`。 |
| 候选设计 | Chromium 通过六主题、两档视口、十种状态的候选检查，共 120 张，含键盘展开、编辑、移除／撤销、出处复制与模拟保存失败重试。已批准设计修订 01。[原型](../../docs/design/frontend/prototypes/DREV-20261114-TEXTBOOK-KNOWLEDGE-01/index.html) · [SHA-256 清单](../../docs/design/frontend/snapshots/UI-001/DREV-20261114-TEXTBOOK-KNOWLEDGE-01/APPROVAL.md) |
| 代码 | 前后端已接通，教材查证默认关闭。说明随现有提交流程序列化保存到 `proposal_json` TEXT 列。查询、确认请求和新增说明均核对了规定上限。 |
| 自动化与设备 | SQLite、隔离 MySQL、前端和两档视口模拟器已运行。首败、复跑、独立评审及未运行项见[本轮证据](../evidence/EVD-20261114-TEXTBOOK-KNOWLEDGE-01.md)。真实教材搜索缺运行凭证，真机及家长内容验收未执行。 |
| 独立评审 | R3 第二轮 `APPROVE`，首轮发现的请求体与详情查询上限 CR-01 已复验关闭。[独立评审](../evidence/textbook-knowledge-20261114/independent-review.md) |
| 交付 | 后端部署和小程序开发上传均 `NOT_RUN`，当前范围只完成本地实施与验证。 |

## 17. 完成门槛与生命周期

- [x] 产品负责人确认 Spec、Architecture 和 Design Revision。
- [x] 范围内代码、Red/Baseline、Green、负例和两档六主题原生证据已记录。
- [x] 独立工程评审通过，当前源码无待解决的评审发现。
- [ ] 补齐真实教材搜索、家长内容验收和真机证据。
- [x] FEAT-001、BHV、Architecture、UI-001、测试与发布文档合并已验证本地行为。
- [ ] 匹配版本后端云交付及小程序开发上传，核实后标 `DONE` 移至 `specs/completed/`，同步索引和设计引用，保留原验收结果。

当前为 `VERIFYING`，位于 `specs/active/`。匹配版本完成后端云交付和小程序开发上传后评估 `DONE`。

## 18. Revision history

| 日期 | 修订 | 批准 |
|---|---|---|
| 2026-11-14 | Spec01 / Architecture01 / DREV01，教材先查证再组织知识点、总结与拓展 | 用户「按照spec 完成代码编写」 |
