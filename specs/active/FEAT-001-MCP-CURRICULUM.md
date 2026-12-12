# FEAT-001 — 学习分析通过 MCP 查询课程标准

- Status: VERIFYING
- Risk: R3。涉及外部网络信任边界、儿童数据最小披露和第三方内容使用。
- Spec revision: `SPEC-20261212-MCP-01`
- Architecture revision: `ARCH-20261212-MCP-01` · [已批准 ADR](../../docs/architecture/decisions/ADR-20261212-MCP-CURRICULUM.md)
- Created / Last updated: 2026-12-12
- Spec owner / Implementer / Feature merge owner: FEAT-001 后端维护者
- Reviewer / Verifier: 独立 critical_reviewer、工程验证者与产品负责人
- Target release: 验证后按后端发布流程另行确定。
- User confirmation / Additional R3 approval: 产品负责人（用户）于 2026-12-12 紧接本修订的回复“按照这个spec落地，我不商用”，批准本页 Spec、架构修订和所附 ADR 的实施，确认非商用用途。上线及服务启用另行核验。
- Affected Feature IDs: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md)
- Feature baseline revision: `FEAT-ENG-20261211-UNUSED-CODE-01`，教材行为 `FEAT-STATE-20261114-TEXTBOOK-KNOWLEDGE-01`，本地基线 `b5f8ef8e`。原[教材校准 Spec](FEAT-001-TEXTBOOK-GROUNDED-KNOWLEDGE.md)仍在 VERIFYING。

## Frontend Design Impact and Repository-native Approval

- Frontend impact: no。沿用现有“通用参考”“教材待核对”、来源标题与链接、编辑和移除能力。无需页面、交互、状态或文案模板变更。
- Frontend engineering impact: no。无小程序、资源、工具链、预算或规则变更。API 响应字段、枚举、上限保持。
- UI ID / FDB / FEC / DREV / 原型 / 视口导出 / 快照 / 前端批准与合并：N/A。仅以 [UI-001](../../docs/design/frontend/ui/UI-001-parent-miniapp.md) 原契约核对消费兼容。若需新署名界面或交互，退回设计门禁。外部设计依赖与例外均无。

## 0. 问题与目标

实施前学习分析能查网页和本地历史，不能通过用户提供的 MCP 服务检索课标。目标是在家长提交学习材料后，允许后端 Agent 查阅与已核验学习目标相符的公开课标，由现有 LLM 整理可编辑参考。检索不可用时仍可完成草稿与手填确认。

## 1. 事实、决策与假设

| ID | 类别 | 内容与依据 |
| --- | --- | --- |
| F-01 | 实施前 | [默认工厂](../../apps/api/src/push_kids/agent_processing/providers.py)选择 StagedArkProvider。[查证装配](../../apps/api/src/push_kids/agent_processing/stage_provider.py)原要求教材开关和有效网页搜索 Key。旧函数调用 Provider 不在该默认路径。 |
| F-02 | 实测 | [TP-00 复测命令及结果](../evidence/EVD-20261212-MCP-KEBIAO-01.md)。kebiao 1.2.0 提供 10 个工具，三科 5 次查询均成功返回，其中有空结果、近义误召回和时态错配。 |
| F-03 | 使用条件 | [kebiao 数据与接口说明](https://www.kebiao.org/open-data)标示其整理部分采用 CC BY-NC 4.0，禁止商用，课标原文另列。站点为独立索引。 |
| D-01 | 已批准 | 由后端控制 MCP Client，首个消费场景是 FEAT-001 课标检索。允许 `search_standards`，模型无远程执行权。 |
| D-02 | 已批准 | 服务端显式配置启用，单批选一种来源。Web 保持现状，MCP 只生成通用参考；不双发、不因空结果切换服务。 |
| A-01 | 待验证 | 实际运行网络能在现有预算内访问服务，真实要点足以支撑摘要。工程验证者在 TP-06/07 核实，不能满足则维持关闭。 |
| Q-01 | 启用前置 | 用户已声明非商用。对真实用户启用前仍须核实署名、原文使用范围和隐私条件。未确认时只做隔离验证，禁止开放真实流量。此项不阻塞本地开发。 |

## 2. 现有行为与证据

```mermaid
sequenceDiagram
  participant P as 家长
  participant W as 学习分析任务
  participant A as Ark
  participant S as 网页检索
  P->>W: 文字或照片
  W->>A: 提取、合并和材料复核
  opt 教材查证开启且有搜索凭据和时间
    W->>A: 选择公开概念
    W->>S: 受控查询
    W->>A: 整理有依据的说明
  end
  W->>W: 本地历史匹配及草稿校验
  W-->>P: 可编辑草稿
```

原链路见 [Pipeline](../../apps/api/src/push_kids/agent_processing/pipeline.py)、[CurriculumResearch](../../apps/api/src/push_kids/agent_processing/curriculum.py)、[网页来源](../../apps/api/src/push_kids/agent_processing/curriculum_search.py)、[说明契约](../../apps/api/src/push_kids/agent_processing/curriculum_contracts.py)。[BHV-003/004/005/032](../../docs/domain/BEHAVIOR-CATALOG.md)及 `BHV-20261114-TEXTBOOK-KNOWLEDGE-01` 规定材料、历史检索、草稿及确认边界。现有[单测](../../tests/unit/test_curriculum_research.py)与[学习集成测试](../../tests/integration/test_curriculum_learning.py)覆盖网页查询、证据、失败与确认。实施前没有项目 MCP 运行证据。

## 3. 目标行为

```mermaid
sequenceDiagram
  participant A as 分阶段 Agent
  participant L as Ark
  participant C as 课标适配器
  participant M as kebiao MCP
  A->>L: 已复核目标与可选概念 ID
  L-->>A: 目标编号和概念 ID
  A->>A: 核对证据、学科、年级和预算
  opt 存在准入查询且选用 MCP
    A->>C: 去重后的公开查询和绝对截止时间
    C->>M: initialize
    M-->>C: 协议版本和工具能力
    C->>M: notifications/initialized
    C->>M: tools/list
    M-->>C: 工具与输入约束
    loop 每个获准查询一次
      C->>M: tools/call search_standards
      M-->>C: 结构化候选或错误
    end
    C-->>A: 按目标绑定的可信字段或空集合
  end
  opt 有可引用的要点
    A->>L: 受限来源文本与原目标
    L-->>A: 结构化说明和逐字引用
  end
  A->>A: 校验引用后继续历史匹配和草稿生成
```

| 条件 | 可观察结果 | 禁止副作用 |
| --- | --- | --- |
| 关闭、无有效目标、无可用年级、目录无对应项或无时间 | 不建立 MCP 连接。关闭时保持原流程，已启用但无依据的适用项沿用待核对 | 不推测年级、不发送原料 |
| 选中 MCP 且引用通过 | 对应项最多两条 reference，状态 general_reference | 不认定教材、版本、单元或同年级教材，不生成别名 |
| 空结果、证据不足、错学段、近义错配 | 仅该项 unverified，无可疑引用。其余合格目标可继续 | 不换词重试、补搜或用未核验摘要 |
| 认证失败、限流、握手或发现失败 | 结束本批 MCP，回到原材料路径，记录固定原因 | 不要求家长登录，不追加 Job |
| 重复、并发、取消或租约失效 | 批内同参去重，批间隔离。取消释放资源，迟到结果废弃 | 不跨家庭共享结果，不绕过原有受保护写回 |
| 手填、家长确认、历史查看 | 使用原有权限、事务和快照。仅确认可创建正式记录和复习 | 这些操作不触发 MCP，不采纳客户端伪造来源 |

## 4. 范围和调用关系

本期仅覆盖小学语数英的学习分析。首批明确验证分数、拼音声调、英文字母和一般现在时，使用现有公开概念 ID。其他主题无核准映射时跳过。年级沿用原材料上下文与跨学年规则。服务同样适用于文字和图片经复核产生的目标。

不提供对外 MCP Server、任意 URL 或工具执行接口，不修改 Codex 配置、其他 LLM Provider、学习建议、足迹、题单、出题、评分、掌握判断或复习计划。保留手动录入、家长反馈、家庭和孩子隔离、发生与创建时间。原教材功能的交付和验收独立记录。

```mermaid
flowchart LR
  S["POST /submissions 或照片 finalize"] --> W[AnalysisWorker]
  W --> R[AnalysisAgentRunner] --> P[StagedPipeline]
  P --> C[CurriculumResearch]
  C --> V[概念及证据校验]
  V --> B{配置选择}
  B -->|原路径| D[网页搜索]
  B -->|MCP| K[kebiao 适配器] --> T[Streamable HTTP]
  D --> G[摘要与引用校验]
  K --> G
  G --> P2[历史匹配与待确认草稿]
  P2 --> H[家长确认事务]
```

验证后由 FEAT-001 维护者更新 Feature 的教材查证、provider/jobs、来源等级与变更引用，替换“启用时使用独立豆包搜索 API”的单来源表述，同步行为目录、架构与运行手册。已有教材核验结论限网页来源，保留其历史证据。

## 5. 数据及状态

公开查询由服务端现有 `PublicQuery` 投影为核准的学科、年级和概念词。会话、工具清单、查询结果属于单次分析尝试，仅驻留内存。按投影后参数去重，保留每个目标的独立验证。服务端为校验后的来源生成标题和规范链接，原有 `CurriculumNote` 快照只保存通过校验的说明及引用。无新表、迁移、回填、共享缓存或新 Job 状态。

```mermaid
stateDiagram-v2
  [*] --> Check
  Check --> Skipped: 关闭或无合格查询
  Check --> Negotiating: 配置及预算允许
  Negotiating --> Discovering: 版本和能力相容且通知成功
  Discovering --> Calling: 唯一获准工具且契约相容
  Calling --> Calling: 仍有查询及时间
  Calling --> Validating: 完成或部分完成
  Validating --> Reference: 本目标引用有效
  Validating --> Unverified: 空或不匹配
  Negotiating --> Unverified: 握手失败
  Discovering --> Unverified: 发现失败
  Calling --> Unverified: 无可用结果或超时
  Reference --> [*]
  Unverified --> [*]
  Skipped --> [*]
```

上述状态只描述可选阶段。任何活动状态收到任务取消都关闭流并向上传播取消，不转成功。失租不写回。重跑遵守原 Job 预算并重新协商。删除、编辑、旧快照读取和幂等确认沿用原服务。无独立 MCP 写事务。

## 6. 接口与错误

### 服务端配置

新增可选环境变量 `PUSH_KIDS_MCP_CONFIG`，值为下列完整 JSON。由 platform/config 在启动时校验，业务开关沿用 `PUSH_KIDS_CURRICULUM_ENABLED`。不读取用户目录配置。

```json
{
  "mcpServers": {
    "kebiao": {
      "type": "streamableHttp",
      "url": "https://www.kebiao.org/mcp"
    }
  }
}
```

| 教材开关 | MCP 配置 | 行为 |
| --- | --- | --- |
| false（默认） | 缺省或合法 | 不进行教材外呼 |
| true | 缺省 | 原搜索 Key 有效则使用网页，否则保持未装配 |
| true | 合法 | 仅使用 kebiao，无需网页搜索 Key。材料分析仍受原 Ark 配置约束 |
| 任意 | 提供空字符串、null、空对象、重复键、多服务器、未知字段、变体 URL、额外 Header 或错误类型 | 启动拒绝，错误仅含静态字段与原因，不回显值 |

### 工具契约

1. 采用 [MCP 生命周期](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle)、[Streamable HTTP](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) 及 [Tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)。每批一次初始化，空客户端能力，限定版本 `2025-11-25`、服务名 kebiao 和 tools 能力。就绪通知无 ID，要求 202 空响应。后续请求携协商版本。若分配会话，仅在本批对原地址回送合法会话头，结束在剩余预算内尝试 DELETE，405 可接受；无会话不发送 DELETE。
2. JSON-RPC 2.0 单条 POST，唯一请求 ID，Accept 同时声明 JSON 与 SSE。按 UTF-8 解析，匹配唯一对应响应。拒绝批量、错 ID、畸形或超量事件、服务端发起的请求。无独立 GET 监听、重连或跨批会话恢复。工具列表限制一页 32 项，有后续游标则拒绝本批。只校验并调用唯一的 `search_standards`。要求对象参数、query 必填、subject/stage 字符串、limit 整数且允许 2，无额外必填字段。描述文本、注解和其他工具不授予权限。
3. `tools/call` 的 `arguments` 示例为 `{"query":"分数","subject":"数学","stage":"五年级","limit":2}`。query 仅允许静态映射 `math-fraction → 分数`、`pinyin-tone → 汉语拼音 声调`、`english-alphabet → 字母`、`english-present-simple → 一般现在时`。subject 与 concept 同源，stage 从已核准的一至六年级枚举取值。英语按实际学段映射核对，不以 S1 一律代表一二年级。英文短查询只用于召回，保留原目标范围验证。
4. 仅使用无错误且 `structuredContent.query` 一致的 `results` 数组（最多两项）。空数组为 no_match。缺失、null、非列表、超限或只有自由文本为 invalid_response。逐项核对学科、学段、标准码、`matched_point.code/text/page/url` 和主题。按原顺序去重，仅接受能对应标准及要点编码的精确 `https://www.kebiao.org/standards/{code}#{point}`，禁止查询串、编码绕行或外站链接。限定编码为 ASCII 字母数字和分隔符，标准码≤40 字符、要点码≤48 字符，页码≤32 字符，剔除异常字段。只采用要点正文，忽略服务端说明、概括、自然语言回显及任意资源。
5. 校验目标和逐字摘录，保留现有教学依据、校验长度、注入防护和范围限制。按概念增加反例规则，拒绝只有百分数的“分数”证据、缺少声调的拼音泛述、其他时态及泛化字母书写对字母表完整性的断言。无法核实则放弃。标题由后端按“kebiao 课标 · CC BY-NC 4.0 · 要点编码”构造并限 64 字，引用原站链接；正式启用须复核署名条件。来源固定 reference，仅 general_reference，`canonical_name`、版本、书名、册次和单元均为空。禁止以来源补造已学事实。
6. HTTP 401/403、404、429、5xx、超时、超限、JSON-RPC 错误分别映射固定分类，连接或协议错误停止本批后续请求。单次 `isError=true` 或无效要点仅淘汰受影响的结果。拒绝重试和自动改源。已完成的合格项在剩余时间允许时继续。对外 API、错误码与时区不变，仅内部记录分类。

## 7. 授权、隐私与威胁分析

调用者仍由原家庭、孩子及提交授权确定，无管理员旁路。MCP 仅能收到协议必填元数据和四个公开参数。学科、年级及主题组合仍可能反映学习偏好，启用前复核披露范围与服务方处理条件。MCP 与既有 Ark 材料处理分开审计。

| 威胁或失败 | 必需控制 | 验证 |
| --- | --- | --- |
| 自定义地址、跳转、DNS 变化、代理或凭证泄漏 | 精确 HTTPS 端点与证书验证，禁用重定向和环境代理。连接层限制实际目标为公网地址，保持原主机名及 TLS 校验，不能只预查 DNS。禁用 Cookie、任意认证和业务 Header，拒绝任意返回链接的跟随请求 | TP-02/03 |
| 自由文本夹带身份 | 从服务端枚举重建参数。禁止照片、原始文字、家庭/孩子/提交标识、姓名、学校、历史、模型上下文、密钥或本地路径。禁止把模型输出直接拼成查询 | TP-03/05 |
| 工具清单或结果诱导越权 | 只执行本地许可工具。忽略动态描述，拒绝采样、资源读取及外部指令。仅通过验证的要点正文进入无工具的摘要阶段，复查引用归属、长度和内容 | TP-02/04 |
| 错误、日志或会话串用 | 每批独立资源。指标只含静态分类、数量、字节、耗时和现有内部关联 ID。日志、追踪及异常禁传查询、响应正文、会话头、动态错误消息与请求体 | TP-03/05 |
| 慢响应、超量或任务取消 | 流式计数、绝对截止、共享槽、关闭连接与迟到写回保护。查证期间无数据库事务 | TP-03/05 |
| 第三方权利或内容争议 | 落实来源标识与启用审查，未获准不得用于商业场景。发现问题停用新检索，按现有内容处理流程核查历史引用 | TP-06/08 |

## 8. 架构及边界

推荐 [ADR-20261212](../../docs/architecture/decisions/ADR-20261212-MCP-CURRICULUM.md) 的后端客户端。下图为模块依赖方向。装配处选择单一来源，业务阶段只依赖查证契约。运行时外部边界见第二图。

```mermaid
flowchart TD
  F[stage_provider] --> C[curriculum]
  F --> W[curriculum_search]
  F --> K[curriculum_kebiao]
  F --> S[platform.config]
  C --> I[curriculum_sources]
  W --> I
  K --> I
  I --> D[curriculum_catalog]
  K --> M[mcp_client]
  M --> L[request_limits]
  W --> L
```

```mermaid
flowchart LR
  subgraph Backend[可信后端]
    J[有租约的分析任务] --> R[查证编排]
    R --> A[Ark 适配器]
    R --> Q[公开词与引用校验]
    Q --> X[二选一的检索适配器]
    J --> DB[(家庭范围数据)]
  end
  A --> LLM[方舟模型]
  X -->|MCP| KB[kebiao]
  X -->|原网页路径| WEB[搜索服务]
```

- `agent_processing` 拥有批量检索契约。两种实现共享“有序公开查询、逐项结果、来源等级、截止时间”语义。将已有 SearchSource、SearchResult 与状态类型移至领域内 `curriculum_sources.py`，传输层不依赖学习数据或 LLM。用同一组契约测试验证顺序、预算、空结果与中途失败。
- `curriculum.py` 保留目标选择、合成和引用裁决。单独处理明确标识的课标来源，防止现有“非参考站点”判断误升等级。增加字段不进入外部 DTO。禁止 MCP 导入 Worker、数据库、路由或规划模块，禁止全局工具总线。生产和测试图由架构检查与独立复核验证。
- 选用已有 httpx 和 Pydantic，代价是维护有界协议子集。模型托管方式缺少本地逐次出站控制，REST 无法验证 MCP，双发会改变披露和预算。具体取舍见 ADR。
- **closed** 为来源清单、服务地址、工具、查询词与版本。增加条目须更新 ADR/Spec、范围反例、权限及契约测试。**deferred** 为通用 MCP SDK、其他服务、凭据、stdio、资源与提示词能力。无新增开放注册点。原模型扩展约束保持。
- 架构批准：`ARCH-20261212-MCP-01` 已随本 Spec 获用户确认。适用 [ARC 约束](../../docs/architecture/ARCHITECTURE-CONSTRAINTS.md)和[云托管边界](../../docs/operations/WECHAT-CLOUD-HOSTING.md)。

## 9. 预计文件变更、替换与删除

后端路径相对 `apps/api/src/push_kids/`。以下均是获批后的计划。

| 路径 | 动作与必要性 | 替换与保留 |
| --- | --- | --- |
| `platform/config.py`、`.env.example` | 新增严格可选配置与关闭示例 | 保留教材总开关，不写个人或云端配置 |
| `agent_processing/stage_provider.py`、`curriculum.py` | 注入选定来源，复用查证阶段、时间与引用校验 | 替换查证必须有网页 Key 的装配条件和固定构造网页客户端的代码 |
| `agent_processing/curriculum_sources.py`、`curriculum_search.py` | 新建窄契约，迁移已有结果类型和网页批量调度 | 同步迁移调用点，删除原重复定义，保留网页检索语义 |
| `agent_processing/mcp_client.py`、`curriculum_kebiao.py` | 新建有界协议客户端、公开参数与来源适配 | 保持协议和学科规则分离，不复制模型或历史匹配流程 |
| `tests/unit/test_curriculum_research.py`、`tests/integration/test_curriculum_learning.py` | 迁移内部构造方式并保留回归断言 | Web 与禁用路径永久覆盖 |
| `tests/unit/test_curriculum_kebiao.py`、`tests/contract/test_mcp_client.py`、`tests/integration/test_mcp_curriculum.py`、`tests/live/test_mcp_curriculum.py` | 新增边界、协议、真实应用装配与显式实网用例 | 不存外部原始响应，离线夹具使用自拟文本 |
| Feature、Behavior Catalog、Architecture、ADR、TEST-STRATEGY、云托管配置说明、Spec 索引及 EVD | 按验证结果同步当前事实、批准与启用条件 | 取代过时单来源表述，保留原批准快照 |

无临时双写、旧 Job、表或页面删除。两种来源为显式互斥选择，稳定配置长期保留。无新增临时开关。

## 10. 预算与观测

| ID | 上限及核验方式 | 超限处理 |
| --- | --- | --- |
| NFR-01 | 继承教材阶段总时限 15 秒，含排队。选择≤4 秒，检索为合成预留 5 秒，保留历史阶段 100 秒和原写回余量。沿用进程共享 2 槽，连接释放后才进入摘要 | 无余量跳过。分段计时和并发模拟验证 |
| NFR-02 | 每批≤6 个去重公开查询，单次 limit=2。最多 3 次控制 POST、6 次调用 POST、1 次可选会话关闭。每批模型查证调用≤2 次。各物理请求单独计入槽和时间 | 不分页、不重试。按实际控制与业务请求分别计数 |
| NFR-03 | 单响应≤256 KiB，禁压缩，SSE 每响应≤32 事件，流式封顶。每源正文≤800 字，模型查证输入≤24 KiB，展示快照≤16 KiB、每项≤2 源、最多 20 项 | 拒绝超量响应，禁止截断证据冒充完整引用。核对 UTF-8 和保存容量 |
| NFR-04 | 复用 AnalysisTrace，独立统计控制请求、调用、拒绝、超时、空命中与有效引用，单任务无额外 SQL | 日志白名单和数据库计数验证，超限停用 |

## 11. 验收标准

| ID | 给定与操作 | 可验证结果 |
| --- | --- | --- |
| AC-01 | 用原 JSON 和教材开关启动，无网页 Key，处理带明确年级的可核验目标 | 经默认 staged 路径完成发现、调用、LLM 整理和引用核验。合格样例在原草稿中出现署名及规范链接 |
| AC-02 | 缺省配置、关开关或非法配置 | 分别保持 Web/无来源、零教材出站、拒绝不合法启动。无秘密回显 |
| AC-03 | 向服务或模型注入越权目标、原文、链接和指令 | 实际出站只有核准字段和端点，禁止调用的工具次数为零，日志与快照无敏感数据 |
| AC-04 | 对照正确、错配、跨目标及空结果 | 有效项最高为通用参考。无效项无来源或改名，历史检索、教材等级与已学事实无污染 |
| AC-05 | 排队、协议异常、并发重跑、取消和失租 | 预算与槽守恒，依赖故障仍能出原料草稿，取消和失租无迟到提交，手填可用 |
| AC-06 | 双家庭各自读取、编辑、移除、确认、重放及回看 | 无越权，未确认零正式写入，确认仅一次。复习按原确定性政策生成。关闭后旧记录仍可读 |

## 12. 验证计划

| 测试点 | 映射与命令或用例 | 必需证据和负责人 |
| --- | --- | --- |
| TP-00 | AC-01 前置。[独立探针](../evidence/EVD-20261212-MCP-KEBIAO-01.md)用用户 JSON 直连 | 工程验证者记录版本、工具和三个学科的正负例。仅证明服务能力 |
| TP-01 | AC-01、AC-02。先以 `uv run pytest tests/integration/test_mcp_curriculum.py -q` 走现有提交、真实工厂与 Worker，注入模拟 HTTP 边界和合成模型响应 | 实施者记录行为 Red。基线缺网页 Key 时没有 MCP 请求与引用。Green 必须同时看到请求和最终可编辑说明，导入失败不算 Red |
| TP-02 | AC-01、AC-02、AC-03、AC-05。`uv run pytest tests/contract/test_mcp_client.py -q` | 验证者覆盖 JSON、分片 SSE、可选会话与清理、ID/版本漂移、重复工具、分页、错误 Schema、403/404/429/5xx、超限、半流和取消 |
| TP-03 | AC-02、AC-03、AC-05。`uv run pytest tests/unit/test_curriculum_kebiao.py -q` | 捕获出站字节与日志。验证配置矩阵、重复键、代理、私网/重绑定、重定向、Cookie、伪造主机、超时、槽释放、伪造指令及姓名学校诱饵 |
| TP-04 | AC-04。`uv run pytest tests/unit/test_curriculum_research.py tests/unit/test_curriculum_kebiao.py -q` | 三科正确及 TP-00 所有反例、跨目标引用、错年级、教材冒认、同参去重、无年级和无映射、空结果，检查最终字段与原网页规则 |
| TP-05 | AC-02、AC-05、AC-06。`uv run pytest tests/integration/test_curriculum_learning.py tests/integration/test_curriculum_mysql.py tests/integration/test_mcp_curriculum.py -q` | SQLite 与独立 MySQL 5.7。双家庭文字和照片、手填、重复确认、删除、取消失租、旧端、关闭回看、SQL 与 20 项字节上限。分别记录真实数据库与跳过项 |
| TP-06 | AC-01、AC-04、AC-06。`uv run pytest -m live tests/live/test_mcp_curriculum.py -q` | 显式实网环境分别执行真实应用适配器对 kebiao、隔离 FastAPI → Worker → Ark + kebiao → 草稿 → 确认 E2E。只用合成公开材料。家长独立核对三科出处、错配拒绝和署名。无凭据或未授权时单列缺项 |
| TP-07 | AC-01 至 06。`uv run pytest tests/unit tests/integration tests/contract -q`、`uv run ruff check .`、`uv run ruff format --check .`、`uv run mypy apps/api/src`、`uv run python tools/check_architecture.py` | 维护者按[测试策略](../../docs/quality/TEST-STRATEGY.md)另验发布固定 40、复杂照片、多图及原教材回归，保留全部失败和跳过。固定 40 需 40/40、各科≥90%、无正式写入。未经核准不得导出样本 |
| TP-08 | AC-02、AC-03、AC-05、AC-06。配置切换演练、版本回滚和独立 R3 审查 | 维护者核对停用后零 MCP 外呼、历史快照可读及原路径恢复。审查者复核许可、出站和验收证据 |

## 13. 发布与回滚

按[发布手册](../../docs/deploy/README.md)先验证默认关闭版本，核对原教材功能交付、客户端兼容及网络能力。批准本 Spec 不授权部署、真实流量或商用。满足许可、隐私、独立评审、回归和发布门禁后才可受控启用。新旧版本短时并行沿用原租约和兼容快照，无数据迁移。

观察首 30 分钟及首 20 个适用任务，两者均满足后复核。与关闭时同样本对照，须无额外正式写入、无地址或字段越界、无错误教材归属、无预算突破。任一违规或连续 3 批 MCP 协议/依赖失败即停止扩大并回退。样本不足如实记录。按云端冻结配置恢复上一已核验版本，或发布移除 MCP 配置的版本并核对网页 Key 是否应生效。紧急停止全部教材外呼则同时关闭原总开关。验证新任务无 MCP 请求和旧快照可读。已发出的外部请求无法撤销，发生泄露按事件流程处置。

## 14. 分步实施计划

1. **验证运行时接入**。固定基线，先做 TP-01 Red，再完成配置、单一来源装配与最小协议闭环。替换硬编码网页依赖。TP-01/02 失败退回原装配。
2. **证明资料可用且边界可控**。完成查询映射、出站控制、结果和引用校验、预算与降级。删除重复结果定义。TP-03、TP-04、TP-05 不达标时保持关闭。
3. **验证实际用户路径**。完成 TP-06、TP-07、TP-08、文档合并、回滚演练和独立复评。缺项记录风险，按发布门禁处理。无单独数据操作。

## 15. 评审计划

按 [REVIEW.md](../../REVIEW.md) 在实现验证后固定基线、变更文件及未跟踪文件哈希。由新上下文 critical_reviewer 独立核对闭合工具列表、真实网络目的地、儿童数据边界、错配反例、租约、兼容、删除与文档一致性，按[报告模板](../_templates/REVIEW-REPORT.md)记录结论及复评。

## 16. 实施与验证记录

| 对象 | 当前结果 |
| --- | --- |
| TP-00 外部服务 | [PASS，内容适用性 PARTIAL](../evidence/EVD-20261212-MCP-KEBIAO-01.md)。结果仅绑定独立客户端 |
| TP-01 至 TP-08 | [本地实施证据](../evidence/EVD-20261212-MCP-IMPLEMENTATION-01.md)。全量 1638 通过、147 跳过，隔离数据库 41 通过，静态检查通过。kebiao 与 Ark 联调最终 2 通过，保留中间一次仅出待核对的结果。家长内容验收、发布样本和云端交付另计 |
| 独立 R3 评审 | [第二轮 APPROVE](../evidence/REVIEW-20261212-MCP-01.md)。MCP-R3-001 已修复，验证 INFO 和 DEBUG 不记录动态响应元数据。范围为本地实现，未部署或启用真实流量 |
| 文件与行为 | 按 §9 实施，补充 `tests/live/__init__.py` 解决同名测试收集冲突，同步后端发布及运行手册。无 UI、API、依赖和存储结构变更 |

## 17. 完成门禁

- [x] 需求范围、调用图、时序、状态、架构、替代、文件计划与独立实网探针齐备。
- [x] 用户明确批准 Spec、Architecture 和 ADR，完成实施及各 TP 版本化记录。
- [x] 核对权限、配置回退、现有行为、文档和本地 diff，解决独立审核阻断项。已声明非商用。真实流量启用前仍须核实署名、原文使用与隐私，云端版本回滚未演练。
- [ ] 核对匹配版本云端交付后设 DONE 并移入 completed，独立记录未完成验收。当前保持 active。

## 18. 修订记录

| 日期 | 修订 | 依据 | 批准 |
| --- | --- | --- | --- |
| 2026-12-12 | SPEC-20261212-MCP-01 / ARCH-20261212-MCP-01 | 用户要求新增 MCP Spec，并使用 kebiao 配置测试 | 产品负责人“按照这个spec落地，我不商用” |
