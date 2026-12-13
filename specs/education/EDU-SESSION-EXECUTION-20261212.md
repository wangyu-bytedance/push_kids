# Education 独立 session 研发启动与授权

- Execution revision: EDU-SESSION-EXEC-01；日期：2026-12-12。
- 主会话：[需求与Spec协调](codex://threads/01a26a79-95b8-7072-b835-04c4c4af60c2)。
- 用户原话：**“你可以在codex中创建这些spec 的 session 并且并发研发吗？使用6.3 Astar high”**。
- 授权解释：这是对已展示具名Spec当前修订的研发指令，依AGENTS.md可记录为研发批准；不是只问能力。覆盖EDU-00-SPEC-01、EDU-01..08/10-SPEC-02、EDU-MP-PLAN-02、EDU-MP-ARCH-01及EDU-CORE-TEST-01的当前主范围。EDU-09仍遵守先前明确延期，不因批量启动撤销原决定。
- 所有新session指定`gpt-6.3-astra` / `high`。不改仓库全局默认模型，不对当前主会话模型作未验证承诺；未请求速度档位，创建时不传speed。
- 此处只记录已有具名修订批准，**不批准未来修订、未给出的字段级合同、UI设计、外部数据处理例外或发布**。生产就绪与Spec批准分别记录，不能因Status变APPROVED绕过BLOCKER。

## 当前编排摘要

用户已批准集中包中的合同 02、两份 EDU 设计、共享宿主提案及 10-SPEC-03，并再次具名批准 C01..03 的合同、Spec、ADR 03 及对应接线。00 保留 02 并冻结 03，各域按依赖实施。UI05 已按[原件清单](../evidence/UI05-EDUCATION-HANDOFF-20261212.md)交接。C04 身份兼容与后续来源计数提案分开追踪。预算保护已批，实际付费、真实图出站与云发布仍未授权。总方案及 README/STATUS 交 10 协调，本文件与统一 Git 提交由主会话维护。

### 2026-12-13 当前核对

- [待确认修订汇总](../evidence/education-20261212/DECISIONS-20261213.md)区分已批范围、新增修订与正文授权阻断。历史读取已限于采纳的引文和位置，逐项操作资格独立判断，见[历史与操作设计复核](../evidence/education-20261212/REVIEW-EDU-HISTORY-ACTIONS-DESIGN-R2.md)。两项仍为草案。
- [EDU-10 后端第三轮](../evidence/education-20261212/REVIEW-EDU-10-BACKEND-R3.md)确认会话代际和默认值两项修复，限本轮后端范围。[本轮 SQLite 扩面](../evidence/education-20261212/PRIMARY-SQLITE-03.md)101 过，23 项需 MySQL 跳过。包含旧版本戳迁移回归，未覆盖下列两项失败。未开放新能力。
- [归档与图证第二组复验](../evidence/education-20261212/PRIMARY-SQLITE-02.md)的 306 项输入在运行前后相符。13 过，2 失败，分别是归档前草稿改正文和已核辅助错题的参考依据。两项都在第二次集中包内。与第一组有重叠。
- [正文读取设计第三轮](../evidence/education-20261212/REVIEW-EDU-CONTENT-READ-DESIGN-R3.md)仍缺教育字词表的原教材及分组证明，不追加自动评审。另行记录[历史原图和动作权限](../evidence/education-20261212/REVIEW-EDU-HISTORY-ACTIONS-DESIGN-R1.md)的授权时点与逐项判定风险。未授予扩大读取历史或整页媒体的权限。

- [原树与副本全量前端回放](../evidence/education-20261212/package-04/FULL-REPLAY.md)各 714 过，测试名称一致。[包体候选设计复核](../evidence/education-20261212/REVIEW-EDU-PACKAGE-DESIGN-R2.md)两项分别可呈审，未按批准实施。[07 HOST-05](../evidence/education-20261212/EDU-07/host-05/EVD.md)补冲突、取消、余量与收据复核，[05 候选 06](../evidence/education-20261212/EDU-05/EVD-05-R2-06.md)补缺图与重复父题，均待后续独立核对。

- [协调会话 SQLite 复验](../evidence/education-20261212/PRIMARY-SQLITE-01.md)20 项通过、87 项未选、一个弃用警告，运行前后 306 项同版。未覆盖裸正文、真实模型和原生。
- [包体修订 04](../evidence/education-20261212/package-04/EDU-PACKAGE-SPEC-04.md)仅在副本测量。当前日程旧路径只转发，台历图已无生产消费。移存原件和整理九图夹具后，副本 1,542,966 → 1,480,760 字节，静态六主题及 71 项通过。未改实际小程序、批准快照、发布工具和 1,500,000 字节上限。两张现用 WebP 的扫描问题另列。

- [07 宿主复评](../evidence/education-20261212/REVIEW-EDU-07-IMPLEMENTATION-R2.md)确认预览清理、考点和上海日三个原反例已修，冲突恢复、补录、已见收据、历史和分动作权限仍开放。[08 FIX-06](../evidence/education-20261212/EDU-08/fix-06/EVD.md)已修历史重试和筛选回显。混合题及分组未齐。HOST-04 和 FIX-06 合并时 234 文件共 1,539,174 字节，超 39,174。后续在途修改另测。[预算与 WebP 方案](../evidence/education-20261212/REVIEW-EDU-PACKAGE-DESIGN-R1.md)均待修订，原门槛未改。
- [01 实现 R3](../evidence/education-20261212/REVIEW-EDU-01-IMPLEMENTATION-R3.md)仅通过材料分片本地切片。[10 后端第二轮](../evidence/education-20261212/REVIEW-EDU-10-BACKEND-R2.md)确认原四项已修，发现的两项问题已在上方第三轮复核。模拟删除未触及真实媒体。
- [错题链复评](../evidence/education-20261212/REVIEW-EDU-05-IMPLEMENTATION-R2.md)确认隔离 MySQL 两条路径、四种追加与撤回时序保住新作答。并发同键三例仍返回 200/404。[题级模式 R3](../evidence/education-20261212/REVIEW-EDU-QUESTION-MODE-DESIGN-R3.md)仅完成锁序与重放设计复核，等待用户批准。依赖缺图判题、重复父题与参考依据仍开放。
- [正文可见性](../../docs/quality/issues/ISS-20261213-EDUCATION-CONTENT-VISIBILITY.md)已在本地合成成员复现。04 已收紧预览、详情及草稿。02 直接取正文仍需逐请求授权，新能力保持关闭。
- [10 匿名评测 R2](../evidence/education-20261212/REVIEW-EDU-10-EVALUATION.md)已限定通过。七项合成检查覆盖两版本输入相同、三轮分批固定、分层不重计及未知费用不掩盖已知超限。[另制的 32 组合成材料](../evidence/education-20261212/EDU-10/synthetic-01/README.md)共 34 页。真实 66 图尚缺独立金标和 24 个运行单元。
- [第二次集中包](../evidence/education-20261212/REVIEW-PACKAGE-02.md)的四项及[第三次集中包](../evidence/education-20261212/REVIEW-PACKAGE-03.md)的三项仍待具名回复。未批准新接口、存储、实际付费或发布。各 EDU Spec 均留 active，09 仍延期，无云交付证据。

## 历史：执行门禁与首轮可做工作

| Session | 具名Spec | 首轮工作 | 生产实现前置 |
|---|---|---|---|
| 00 公共契约 | EDU-00-SPEC-01 | 补齐确切路由/DTO、字段级ER/约束、兼容/预算；交具体下一修订可审稿 | 原01明确列出的合同BLOCKER未解；具体修订须按原条款确认后再写新边界代码 |
| 01 逐题与分科 | EDU-01-SPEC-02 | 现状/调用边界/既有Baseline、与00讨论多页分题合同、合成夹具设计 | 00具体契约冻结及批准；只在自身路径实施 |
| 02 类型与粒度 | EDU-02-SPEC-02 | 六类规则、粒度/等价与真实K/P/H用例预期核对、定向Baseline | 00字段/身份合同冻结及批准 |
| 03 MCP与建议 | EDU-03-SPEC-02 | 重核并行UI04已实现教材目录，出站隐私/失败类型/未知目标用例与Baseline | 00合同冻结；接线依赖01/02；不另写公共目录port |
| 04 去重确认 | EDU-04-SPEC-02 | 既有身份/事务/收据与幂等Baseline、聚合/误并/补录命令设计 | 00合同冻结；实际消费者按01/02交付接线 |
| 05 错题 | EDU-05-SPEC-02 | 核对原答/批改/订正、既有assisted边界、真实M用例待复核清单和Baseline | 00合同冻结，真实题源依赖01；不得擅扩判题权限 |
| 06 教材补录 | EDU-06-SPEC-02 | 可靠目录差集/选择快照/日期/禁止副作用设计与Baseline | 00合同、03目录与04补录命令；保持家长确认和默认不复习 |
| 07 学习UI | EDU-07-SPEC-02 | 本地可编辑原始风格设计、390×844/430×932与完整状态导出、SHA证据 | **新的DREV明确批准**与可消费冻结合同；此前不得改生产前端/其测试 |
| 08 错题UI | EDU-08-SPEC-02 | 同上，错题原答/订正/待核对流程设计，与07对齐共享展示合同 | **新的DREV明确批准**；消费07共享组件，禁止改records主宿主 |
| 10 迁移集成 | EDU-10-SPEC-02 | 汇总session/交接、只读Schema/head盘点、测试矩阵和真实资产评测准备 | 00合同/领域实现/必要设计批准，才能写迁移和全局接线；不发布 |
| 09 独立复习 | EDU-09-SPEC-01 | 单独建“延期”session，只记录原决定/未来启动条件 | 本次不实现，不阻塞其他任务，不启动后台等待 |

上述为启动时历史状态：当时所有生产实现前置尚未齐备，00 下一具体修订及 07/08 设计待审。后续集中批准及合同 02 冻结已替代这些前置状态，见当前摘要与下方具名批准；启动事实不改写成当时已批准。

## 共享工作区及所有权

- 使用项目当前本地目录，保留未提交的Education资料与另一UI04会话工作。当前HEAD为`25412ff2605562e52ea65b0aff6e299669c12f8b`，它不是未提交工作或云端版本的完整标识。各session再做自身路径快照。
- 各session只写自己的Spec、`specs/evidence/education-20261212/EDU-xx/`及Spec§9明确归属的文件。**你不是唯一工作者；不得回退、覆盖或清理其他人的改动。**发现路径冲突先交接，不整文件重写。
- 00独占公共DTO/port/公共合同；10独占Alembic编号、bootstrap/持久化注册、全局API与app.json、公共pipeline接线；07独占records/index.*主宿主及共享内容/题源组件；08仅错题子控制器/子模板和pages/mistakes。
- 本主会话在启动期间独占本文件、`EDU-SESSION-REGISTRY-01.json`、总方案与两个总索引；10不得同时改。启动交接后可明确移交总索引，不能双owner。
- 现有 UI 会话 `01a26a62-f001-7bd2-bf0c-215b47793ae9` 已由 UI04 转入获批 UI05 收尾。教材/录入/主宿主交叉改动需先通过协调会话对齐；不将其工作当 Education 实现或回退它。
- 启动时不自动commit或push；用户后续已授权“已经完成的spec就commit+push”，其适用范围和统一提交owner见下方后续指令。不stash/reset/清理他人工作区/部署/上传/提审/生产写库；测试使用隔离数据库，严禁运行会修改真实资料的测试。

## 异步交接

session注册表[EDU-SESSION-REGISTRY-01.json](EDU-SESSION-REGISTRY-01.json)记录实际创建ID、项目、模型/档位验证和启动状态；创建失败单列，不写成已启动。

每个session先做不受阻的工作；依赖不齐时提交自己的可审交接与精确阻断项，结束该轮，**不空转轮询、不自行修改其他Spec或放宽阈值**。10根据实际消息唤醒依赖会话；只有主协调session派发子代理。需要新的批准时由10汇总00具体合同、07/08设计成可审包交当前主会话/用户，不让十个session重复索取同一许可。

交接应含Spec/合同/设计版本、拥有路径、当前分支/HEAD与相关未跟踪文件哈希、Baseline/Red/Green真实命令/结果、未运行原因、接线请求、隐私/并发/恢复风险、事实文档替换清单和下一步。R2/R3实现后仍须新上下文只读独立Review，固定完整版本快照；不能自评充当Review。

真实66图与32组用例遵守[EDU-CORE-TEST-01](EDU-CORE-SKILL-TEST-PLAN-01.md)，完整金标待独立复核；不得引用旧文档PASS冒充Skill实测。真实图/原始模型响应/孩子完整资料/凭据不进仓库或日志。

## 状态与文档闭环

本文件记录编排和现有授权，不增加产品功能或数据库行为。总方案/各具名Spec/索引同步本次授权与就绪差别；原SPECS-01与CORE-CASES-02检查仍只绑定其旧快照。新会话创建与配置验证是执行证据，不是代码测试或云交付。已批准主范围Spec留active（未交付），09维持DRAFT/延期；不得自动DONE。

## 用户后续指令：完成后commit与push

- 2026-12-12，用户在主会话明确要求：“当前进展如何，已经完成的spec就commit+push”。此授权持续适用于本次Education中已满足完成条件的Spec及其相关已验证改动；不需要对同一提交/推送范围重复索取许可。
- 由当前主会话统一核对、commit与push到实际研发分支；其他session先提交版本化交接，不并发操作共享Git index。提交须隔离其他会话在途工作，保留实际测试/独立Review/交付证据；commit/push不代替验收或云交付，也不自动把Spec改为DONE。
- 用户提出 commit/push 当时的核对快照由具名 Spec、工作区与 10 汇总相互印证：主范围 10 项完成产品实现/独立实现 Review/云交付数量均为 0，09 延期；01..06 首轮 Baseline 与交接完成，具体合同和设计仍待审。当时未新增提交。后续批准和实施见当前摘要；66 图金标与真实效果尚未通过，不将准备产物或其他 UI 会话未完成代码混入完成提交。
- 后续完成具体Spec后按上述授权执行；若只需单独备份阶段文档，应清楚标为阶段快照，不冒称完成Spec。本记录不改变既有具体合同/DREV、独立评审、云端完成及发布门禁。

## 用户批准集中审阅包并授权持续统筹

- 日期：2026-12-12；批准人：用户；消息位置：主会话 `01a26a79-95b8-7072-b835-04c4c4af60c2`，对主会话所呈五项具体方案的直接答复：“全部同意，你来协调 并完成整个工作。 但前还有一个session正在改UI。”
- 此批准绑定 `EDU-10/REVIEW-PACKAGE-01.md` 的 SHA-256 `b9f93dedaa4edfd54c4bfeb315a14b0c30b0728ee5abc834e51c776361c63f15` 及该次审阅包明确列出的版本：`EDU-00-SPEC-02`、`EDU-CONTRACTS-02`、`ADR-EDU-00-02`；`SHARED-UI-01`、`EDU-07-SPEC-02`、`DREV-20261212-EDU-LEARNING-01`；`EDU-08-SPEC-02`、`DREV-20261212-EDU-MISTAKES-01`；`EDU-10-SPEC-03` 候选增量和 `ADR-EDU-10-01`，以及单列预算保护方案。审阅时四份 SHA256SUMS 中 28/8/11/10 个条目复核一致，属材料完整性检查，不是产品测试。
- 预算批准只建立失败保护上限：学习 30 次/240 秒、错题 20 次/90 秒、教材保持 15 秒/6 查询/2 次查证、每批最高人民币 3 元、24 组独立评测上限合计人民币 7200 元。遵循呈审限定：真实儿童材料外发、实际模型消费、生产迁库、发布和真实清理仍需各自既有授权与门禁，不由本记录新增授权。
- 主会话持续负责跨会话协调、关键取舍汇总、完成后 commit/push。00 负责将已批具体合同和 ADR 记录为 APPROVED 并冻结对应实现夹具；10 负责保存 02 历史并合入已批 SPEC-03、依赖编排、集成与证据汇总；07/08 分别回填各自 Spec 和设计批准记录。已批准设计源及导出不可静默改写。
- 并行 UI 会话 `01a26a62-f001-7bd2-bf0c-215b47793ae9` 仍拥有 UI05 在途改动。07/08/10 在该会话交接前不得改写其重叠页面、共享导航/样式和在途测试；先推进无冲突领域和独立组件，固定最终宿主哈希、交接文件及原生工具占用后再按 owner 接线。不得把 UI05 的完成或测试计入 EDU 验收。
- 依赖齐备的已批范围立即接续实施，不重复申请相同批准。发现实质新增边界、政策或未列路径权限时只暂停对应切片，形成精确修订由主会话集中处理；其他获批切片继续。09 仍延期。独立 Review、真实效果评测、文档闭环和云交付状态保持各自真实结果。

### 已批操作的必要实现落点核对

10 于同日交回最小路径清单，主会话将其核对为用户本轮已批公共合同操作的权威实现落点细化；不新增 API、外部工具、写入权限或产品政策。各 owner 保留批准快照，在自身实施记录列明下列实际触达文件、对应合同操作及测试点，按真实 diff 验证，不借此扩展领域范围：

- 04：`learning/{service,save_results,intake_models,router}.py`，仅既有确认事务、逐项收据和已批无 Review 的发生读取；`knowledge/{catalog_repository,observed_points}.py`，仅定义复核及考点来源关系。新增覆盖查询仍受孩子/教材范围、版本、有界性与已批公开 port 限制。
- 05：`agent_processing/mistake_evidence.py` 与 `mistakes/{assisted,service,queries,sources,router}.py`，仅逐题证据、原保存/回看、原有主动辅助边界及共享媒体保留。不得扩大 AI 判题条件，不得直接创建学习/复习/反馈。
- 03：`agent_processing/mcp_client.py` 仅在承接既有获准工具确有必要时触达；不准加入新工具、新来源或自由文本发现。
- 上述 Python 路径均相对 `apps/api/src/push_kids/`；公共 pipeline 仍归 10，UI05 共享文件锁定仍有效。补偿删除、扩大历史读取、全册外部来源、新执行器与真实清理继续关闭。若实际 diff 改变合同语义、权限、事务 owner 或依赖方向，退出本落点核对，回到具体修订确认，不以此段替代新的批准。

同日第二批落点核对以冻结合同 §9.1–9.3 的原表为限：

- 04 可用 `learning/education_models.py` 放置原定 aggregates/members/edits/save_lines/events/occurrence_sources/coverage_clock 模型，以 `learning/education_service.py`、`learning/education_router.py` 承接原定预览/确认操作，避免把新用例全部堆入旧 router；transport 校验仍交 router，事务仍交服务。`knowledge/identity_models.py` 的 definition_map 由 04 管理，规范定义仍归 knowledge，不含儿童证据。reversals 不实施。
- 03 可用 `knowledge/education_targets.py` 持有原定 targets/support 模型及有界公开访问合同的实现，解析执行器经公开服务调用，04 消费公开访问，不跨域另造目标写入者。
- 05 可用 `mistakes/education_models.py` 放置原定 mistake_entries/attempt_details/attempt_sources 三表，`agent_processing/mistake_jobs.py` 仅为既有任务的新旧版本分流接点，与 10 的 worker/pipeline 分工对齐，不引入新执行器。
- 这些拆文件不增加表、字段、API 或能力；迁移编号、FK 所需全量模型注册和 bootstrap 始终归 10。领域模块不得为绕开注册失败而反向导入其他领域模型、自动建表或放宽 readiness。各 owner 将实际必要性、旧路径保留/替换及导入/DAG 测试写入证据，遇已批 ER 的实质缺陷时回报而不自行改 ER。

同版装配及有界读的文件拆分：10 可在 `bootstrap/education.py` 装配已批 02/03 内具名操作，UI05 交接后 `bootstrap/app.py` 只追加最小导入/入口，不动其教材注入及其他在途逻辑；02 可在 `knowledge/education_router.py` 承接原合同已有 content、lists、list entries 三类有界 GET，调用 02 的公开读服务。仍由 10 统一注册、能力开关和接线，无新路由/权限/公共格式，不允许 router 直接查询或写入跨域表。

05 同一领域内可将既有 Education 实现机械分拆为 `mistakes/education_intake.py`（录入生命周期）、`mistakes/education_checks.py`（已批核对/证据规则）、`mistakes/education_queries.py`（有界读投影）。原公共入口保持，必要兼容仅具名薄转交，无第二套业务逻辑；新模块不得反向导入旧 facade 形成环。不得借分拆改变主动辅助条件、事务/正式写入边界或接口。保留分拆前行为基线并复跑既有、新增定向与 DAG，记录移动清单及原位置删除。

### 本轮并行核对与内容准备

- 主会话以用户要求的 `gpt-6.3-astra` / `high` 启动新上下文只读公共契约设计核对。此为实现前的独立风险核对，不能记为实现后的 R3 Review 通过；实施完成仍须绑定完整实际快照独立审查。
- 另分开制备本次 2 张数学图与 2 张语文图、4 张 PDF 页图的本机候选标注。私有草稿位于受控外置 `education-core-cases/annotation-drafts/`，不入仓库、不发往 Ark/MCP，不改变公共资产状态。草稿必须标为 `AI_DRAFT_NOT_HUMAN_REVIEWED`、`frozen=false`，争议保留给独立人审及家长裁决；不能冒称人工金标或据此通过真实效果验收。
- 子任务均由主会话派发，明确只读评审或独占私有草稿路径，不接管其他 session 实现，不再次派发。模型与档位以实际派发回执为据；未缓存/缓存输入、输出、速度与可比较收益工具未提供完整数据，成本收益记 `NOT_MEASURED`，不宣称节省或效果提升。

### 契约独立核对后的受影响切片

只读设计核对 [R1](../evidence/education-20261212/REVIEW-CONTRACTS-02-R1.md) 返回四个 MAJOR。C01 取消版本、C02 大集合排除选择、C03 批次收据发现由 00 核证并形成最小具体修订，冻结 02 不静默改写，只有依赖这些变化的切片暂停。

C04 经主会话实读确认：旧观察投影、规划读取及规范清理仅识别 `cn:`，需要适配已经批准的 `cn2:` 身份。这不新增产品政策、API 或删除权限，作为已批身份兼容的必要落点：04 维护 `knowledge/identity.py` 公开版本识别及 `knowledge/observed_queries.py` 只读投影、`knowledge/canonical_cleanup.py` 原有占用/共享保护谓词；10 仅在 `planning/service.py` 的两处读取投影消费该公开入口。`planning/domain.py`、排期日期、预算和反馈策略不改。定义清理仍需已核签名/映射、scope、冻结及跨孩子引用保护；不得以模糊前缀或未核映射扩大删除集合。仅隔离合成数据验证，真实删除保持未授权。finding 是否关闭以实际版本回归和独立复评为据，不因分配落点而关闭。

## 用户具名批准合同 03 修订与对应接线

- 日期：2026-12-12；批准人：用户；消息来源：主会话异步确认问题的明确答复 **“批准上述03修订及对应接线，继续实施”**。
- 绑定具体修订：`EDU-00-SPEC-03 + EDU-CONTRACTS-03 + ADR-EDU-00-03`，呈审原文 `EDU-00/EDU-00-SPEC-03.md` SHA-256 `31ac3539245578e03899b4a8827e4f26c9037c7700ef0b567d39614df066dc69`，`DRAFT-03.sha256` 整体 `770592821c0234168ec47862016f11732a0de76a99d9dc565057fb343b7d463d`；四项摘要主会话已实核，独立设计增量核对见 [R2](../evidence/education-20261212/REVIEW-CONTRACTS-03-R2.md)。
- 已批准变更：C01 单调取消时钟与原视图四版本保护；C02 两种有界排除选择及原余量冻结；C03 按学习批次、当前 actor 有界找回根收据。包括同版双能力协商、新输入时钟列、收据复合索引和严格兼容守卫。原 UI/DREV、预算、教材准入和产品政策不变。
- 01 批次快照与输入发布时钟；04/05 对应 writer 在原事务内 CAS 和迟到取消保护；06 按原范围冻结排除；07/08 传原可见快照版本；10 迁移列/索引、受限根操作读取、协商、readiness 与接线均在本次对应范围。各 owner 保留原批准快照，更新实际落点与 TP；不重复索取本次相同批准。
- 00 将候选留存并冻结已批 03，提供独立模型/分支，不静默改变原 02 字节或旧客户端形状。10 在受控后继增量承接新列索引，不静改既有迁移快照。生产迁库、发布、真实清理、真实图外发及模型消费仍未授权。
- 解除 C01..03 对上述已批实施切片的暂停，恢复实现/定向验证。finding 保持待验证，不能将批准答复或设计核对当成实现通过、独立实现 Review 或 issue 关闭。

### 03 单一取消入口的实现分工

同一已批 `cancelPending` 由 01 在 `material_analysis/router.py` 保持单入口，01 的公开用例服务持输入四版本 CAS、事务和作业失效；10 注入 04/05 固定、具名的未决学习稿/错题决定处理端口。子服务使用同一受控事务，不独立提交、不进行外部 I/O；任何失败整次回滚。只允许这两种已批领域处理，禁止建立通用回调/插件注册。当前权限和作用域先核，操作登记及同键重放按 03 原语义，旧快照失败不改变稿件、媒体、作业或收据；取消不删已保存事实。01/04/05/10 记录这份责任分工和精确 CAS 时钟调用，避免双推进或多个取消写入权威。

具体职责可拆入 `material_analysis/cancellation.py`（01）：四版本核验和受限取消编排。作业失效通过 10 注入的既有具名作业服务同事务执行，与两种固定领域处理一起回滚；不能注册任意工具或任意回调，也不能在事务中调用云端。

`startLearning` / `finalizeLearning` / `retryPending` 三个原合同操作归 04：可在 `learning/education_intake.py` 复用原学习入口公开服务，由 `learning/education_router.py` 做单一 transport 入口。01 提供 `freeze_input` 公开服务；10 注入可信媒体、原作业登记和 worker 接点。沿用家长授权、发生时间及重试幂等规则，不形成第二套正式学习写入或绕过原端手填。UI05 仍拥有其在途 `learning/intake.py`，新适配先独立实现，触达旧文件须等交接并保留旧分支。各域以实际合同操作为限，不由本分工新增请求字段、路由或生产执行器。

### 额度重置后的恢复与实现评审

用户明确“已经重置 继续工作”。主会话恢复因 usage limit 中断的 10、05、06 和 UI05，从已落盘版本接续；不把工具额度中断记为产品失败，不重新运行稳定旧 Baseline，不唤醒延期 09。01/03/04 等已活动会话继续原范围。UI05 文件交接和原生工具占用仍需明确，恢复本身不解除锁。

00 独立 R3 [实现 R1](../evidence/education-20261212/REVIEW-EDU-00-IMPLEMENTATION-R1.md) 为 REQUEST_CHANGES（2 MAJOR、2 MINOR）；03 [实现 R1](../evidence/education-20261212/REVIEW-EDU-03-IMPLEMENTATION-R1.md) 为 REQUEST_CHANGES（3 MAJOR、1 MINOR）。均已交对应 owner 修复、补正反回归、保留旧快照并等待同版 R2；不得将原定向通过视作独立通过。两份 ISS 仍 open，10 在其当前共享索引更新中承接引用。

### 原有档案和家庭清理的兼容落点

主会话核对现行 10 §9 `data_management/worker.py`、10-TP-03 和冻结公共合同 §9.3 清理条款，确认以下仅为已批整档案/整户删除的兼容分工：04 `learning/education_service.py` 七表；05 `mistakes/sources.py` 三表；06 `curriculum_progress/service.py` 六表；03 `knowledge/education_targets.py` 两表；02 `knowledge/ordered_collections.py` 五表；01 `material_analysis/service.py` 七表；10 `persistence/education_operations.py` 两表。各 owner 的具名公开端口由 10 原 worker 按依赖顺序调用，复用现有 DeletionRequest 已冻结 family/child scope、授权及事务；worker 不直接写领域表。definition_map 仍由原 canonical_cleanup 的权限和共享引用保护处理。

不增加删除入口、删除对象、保留期或自动清理权限，不实施 reversals/补偿；真实清理继续未授权。隔离双库验证子到父 FK、自引、共享页及跨孩子引用、取消作业/租约、失败回滚和重试、旧 schema 不触新表及家庭隔离。若不能在原边界成立，回报实际冲突而不放宽守卫。issues/README 仅最小添加三条 Education issue 入口并保留 UI05 在途正文，不重生成共享文件。

### 多片内容的同版重组

02 在既有知识内容分片、读取和重组语义内提供 `knowledge/ordered_collections.py:read_complete_content`，作为同 owner 的内部有界辅助；03/04 消费完整已核内容，保持原依赖方向和事务 owner。核验最多 80 片、每片 48 KiB、准确片数/序号/行连续性、元数据及实际来源、原始存储序列摘要，完整内容仍受已批模板总量上界约束。不得把首片当整篇，不放宽 HTTP 信封 64 KiB，不新增路由、表、外部来源或权限。

当前 03 安全拒绝多片，不代表长诗全链已完成。02 保留旧四文件原件，后续增量及 03/04 贯通须单列快照和回归/独立复核，不能冒用已有送审版本。取材请求持久复用目前缺确切旧入口，00 只读核对消费者和最小设计；未获具体增量批准前不增存储或命令，也不将纯取材 helper 冒充完整复用验收。

### 最终 UI05 宿主移交

主会话已核 [UI05 本地交接](../evidence/UI05-EDUCATION-HANDOFF-20261212.md)：59路径生产基线冻结，UI05不会以隔离版本覆盖Education后续改动；learning/intake.py原件为 `c28ec3194596e1398ce59a4aae94b5308ce46970b0a15b827a0a82f10bd3fe94`。04可在原批准事务内消费其可选deferred分支，保留旧键优先重放、automatic_intake_disabled零接受精确错误合同；07/08/10可按各自已批范围接records/导航/transport/bootstrap和共享事实正文。08接UI05机械拆出的records/mistake-detail.wxml，仍是原错题子模板owner；07接宿主与共享组件，禁止双写。路径细化不授予新可见设计或行为。

UI05原生工具9756–9762已关闭，Education自行登记后占用。UI05本地六主题/双视口、后端及独立评审证据仅适用UI05，不计EDU验收。纯UI05源码1498959B/1500000B，其余量1041B不能覆盖Education增量；10负责实际完整包收敛与接线后的原生证据。UI06新设计与本次生产移交分开，没有被本记录批准。

### 定位完整性和实际来源的同一权威

01在原edu_runs中以受信宿主显式 `seal_location` 记录 `stage=locate_complete`、model_calls=0，核同租约/输入/版本、连续全片及摘要、成功且无未知续点。此为原字段既有定位阶段的终结证明，不是自由stage插件、新作业或新API。封口后禁止追加定位，独立作答清单须先有完整证明。01给05/03的父上下文仅直接合法父stem/diagram，保留原物理source/parent/media/region/transform，不继承作答批注。已存历史读取须先由正式发生/作答上游验权，再按S/input/物理题/父边窄读，不授予任意历史搜索。

正式自动确认必须在原事务逐片重核原auto授权及整批成功，不以known余量0或continuation为空替代所有阶段成功。超时用真实失败locate行和item.issue表达，不伪装needs_split；原Retry([])仅可恢复有预算、当前版本的未知失败片，不重跑成功/已存题或清空旧计费。不能在现行形状表达的新语义须另提交具体增量。

### 实现评审结果和资源恢复

新报告均由独立只读会话返回、主会话落盘，属本地合成验证，不是生产事故或云交付：

- [00 R2](../evidence/education-20261212/REVIEW-EDU-00-IMPLEMENTATION-R2.md)：1MAJOR仍未解决；I02/I03/I04局部fixed，I01数学/标签共同前提须再核，下一轮3/3。
- [01 R1](../evidence/education-20261212/REVIEW-EDU-01-IMPLEMENTATION-R1.md)：BLOCK，1BLOCKER+3MAJOR，预算未完成自动正式写、父题/空白/真实重排缺口。
- [02 R1](../evidence/education-20261212/REVIEW-EDU-02-IMPLEMENTATION-R1.md)：REQUEST_CHANGES，5MAJOR，任务/内容、同键诗异文、数学、旧取材复用。
- [03 R2](../evidence/education-20261212/REVIEW-EDU-03-IMPLEMENTATION-R2.md)：REQUEST_CHANGES，4未解决MAJOR，2原finding局部fixed，最终第三轮须含父题、多片及02/04/06实际消费者。
- [05 R1](../evidence/education-20261212/REVIEW-EDU-05-IMPLEMENTATION-R1.md)：BLOCK，2BLOCKER+5MAJOR，重号/图形授权、来源/参考、重复、读取与补选。
- [06 R1](../evidence/education-20261212/REVIEW-EDU-06-IMPLEMENTATION-R1.md)：REQUEST_CHANGES，本域3MAJOR+1MINOR及共享数学依赖，新的07候选待独立R2。

对应ISS保持open，修复候选自验不自动关闭。默认三轮和两次同前提失败后的反证规则不变。机器负载曾超200并升至约397，10统一重测试槽；暂停新MySQL/全套/原生/批量mypy，已有任务自然退出并回收临时实例。环境超时和并行夹具漂移分别记录，不算业务Red，不杀用户其他应用。先轻量代码/文档/快照，最终同版集成由10串行重验。

### 尚未批准的新边界

00已准备独立sampleReviewList命令稿与C04观察来源计数port稿。前者旧题单无原成员/请求键，后者新增SQL表达式跨域合同；均不属于机械落点，正独立只读设计核对，尚未具名批准或实施。05独立AI参考载体也不得借家长错因、卷面参考或不可变题面；00先核旧result_json是否真正承载，确需ER增量则具名呈审。只有对应新增切片暂停，已批修复和宿主接线继续。

### I01 三轮后重审前提和限定恢复

[00 R3](../evidence/education-20261212/REVIEW-EDU-00-IMPLEMENTATION-R3.md) 在固定63/63、消费者13/13后仍确认同一MAJOR：无空格的多字母/英语and关系式被认成属性，两个反例根本没有结束大于号。默认三轮已结束，不自动开始第四轮。主会话依开发协议§8明确以下一次性恢复，不新增产品政策、DTO、权限或依赖方向：

- 被否定的旧前提：读到可能元素名、布尔属性或赋值就足以证明真实元素，单字母和固定连接词特例可以区分全部数学。独立正反例已反证。
- 新假设：先判断完整标签结构，未闭合片段不提前当完整元素；数学关系的空白变体等价，支持多字母变量/线段、条件连接和等式，而非继续追加例外词表。完整属性/引号/闭合/自闭合标记、远程资源及控制符仍拒绝，已批准a<b>c纯文本歧义保留。原文仅纯文本呈现，没有新增富文本入口。
- 修复范围：00现有共同内部分类器及行为测试，02/03/06既有消费者；保全63项及历史，不改变冻结合同外形。先记录可解释语法重叠与未知处理，若仍不能成立先停在设计反证。
- 额外预算：最多一次新的独立定向核对，≤120组正反输入×4真实纯文本消费边界，保留原72与三组空白等价及横向括号、多字母、赋值、引号属性；无外呼/付费/全套/MySQL/原生。限定恢复到位后再固定新快照交独立Reviewer，不凭本段关闭ISS。不再自动增加后续轮次。

02 [R2](../evidence/education-20261212/REVIEW-EDU-02-IMPLEMENTATION-R2.md) 另有本域教学证据前提未解，不归因00：提案lemma/sense自身不能证明独立教学动作；source_id存在不能证明诗行正文；通用整章/专诗回退和数学条件/关系冲突须按原原子性政策修复。下一轮仍为其3/3，先重审前提，不能用扩负词表或全拒绝替代正确准入。

### 全目标发布与既有根取消的必要细化

独立04首轮发现，01定位封口不能证明全部03已登记目标被04发布：同科同义两题分别有来源s1/s2，宿主只传一个仍自动committed，另一来源丢失。沿EDU01-R1-03整批完整性同根追踪。03可在原knowledge.education_targets.py提供 `read_target_manifest` 内部有界辅助，按服务端S/input/proposal取ordinal/subject/target全清单，一SQL至401探溢出，最多400、连续1..N及精确归属，不过滤异常科目掩盖缺项。04在发布及自动每片原锁事务比对全科目/有序成员，不影响合法编辑或手动子集。10另核所有预期阶段成功及真实产出，未落库尾片不能由现有清单自证；06仅接受完整全批。无新API、DTO、表、权限或反向import，遇实质新增协议另呈审。

01将原已核batch_id传入既定固定cancel_drafts钩子，10受限confirmLearning registry具名注入。既有Operations.page_roots可增加row_ids≤50的进一步SQL过滤，最多8片/400已知原根，保留原同S/actor/batch授权和默认分页/游标。同actor原pending行与根在同一取消事务真实终结；缺失、不同版或其他actor尚未结束根时selection_conflict409整次回滚，保留原根恢复，不能扩大跨actor读取/推进或制造新凭据。此为原已批取消/根登记的上下文细化，不另开平行根检索服务。

### 包体机械收敛与历史资产

UI05交接后10统一资源owner。已核现工具仅无损重压PNG的IDAT、非IDAT逐字保留，calendar-still-life省8436B，settings-daily单图候选省279B；须留原件/SHA、解压scanlines与RGBA/尺寸/alpha证据。七个已核无运行时/工具/测试/构建/当前正文引用的旧icon原字节移至docs/design/frontend/retained-assets/legacy-icons/，以EDU10映射保留历史路径和摘要，不改旧批准manifest。07/08及10同语义复用移除重复流程，未删仍有消费者的旧历史接口。现场一度1499053B不代表最终冻结通过，待宿主与transport全部收尾后按真实1500000B门槛同版复验，不改统计、分辨率或可见交互。

新增回放索引 [REG-20261212-EDUCATION-CORE-BOUNDARIES](../../docs/quality/regressions/REG-20261212-EDUCATION-CORE-BOUNDARIES.md) 为draft，记录原反例/真实测试入口及缺失最终版本证据，不冒称active或人审金标。

### 全目标证明的终态与恢复边界

全量目标以03的原 `(ordinal,subject_id,target_id)` 全序为权威，保留跨科顺序后再分组。宿主输入原数组若仅排列不同，完整成员集合、数量、无重复及版本核定后按服务器原序重建，不因合法排列本身拒绝；伪造、缺片、错科和重复仍拒绝。自动资格使用原全序，不按科目另排。03窄读新增可选严格bool `allow_empty=False`；仅True且真实SQL零行返空，非空错字节/坏序/401溢出不被吞为零。10须先锁内核S/input/proposal，04保持默认，空值不构成授权或普通题无目标证明。

01 `finish_analysis(verified_targets=...)` 在原活租约完成事务存原代际、p+1、原序清单的零费用终态摘要；`get_authorization(target_manifest=...)` 在每个自动片复核。10须在resolve和stage之前从真实已终结生成结果独立冻结完整预期题→目标计划及分片，再与实际结果、全部独立题和03落库清单比较。同一题可能有多个目标，数据库前缀和题ID集合不能反推预期全集。N0仅全版定位明确无独立题、各节点已明示no_learning_target时有据核验，不把普通题缺返回当零目标。共享父只作受限背景，不能伪造独立题或子题直接支持。

现有edu_runs仅能持终态摘要/计量，不能恢复未stage的完整生成原件与计划。当前仅同一活租约保有真实原件时可完成；重启/原件丢失/上游终止不明则禁止封口，保留原计量与失败，不据旧checkpoint或操作登记偷偷扩存。已接受片原收据可恢复；失败定位片有界重排与新版可信claim仍由10核接线；生成到查证间中断恢复仍未实现。00/10须按原恢复要求评估显式重新完整生成或具名持久协议，不能用默认关闭冒称全链完成。生产执行器、自动能力与真实出站保持关闭。

00复读冻结02§7及01§4后确认原要求包含成功题片持久去重、重启按库内版本恢复，只重跑失败片。现有edu_targets必须先有Resolution、runs仅摘要、checkpoint限引用、operations限命令，不能安全复用为生成原件承载。TARGET-RECOVERY-SPEC-01正单列设计，未获批准或实施，不改变上述未完成状态。

[04独立R1](../evidence/education-20261212/REVIEW-EDU-04-IMPLEMENTATION-R1.md)为BLOCK，完整性共享BLOCKER及私有复用/原根取消/归档既有工作/SQLite快照4MAJOR。新增聚合恢复ISS开放。02后续语义修复保留已有target_sources映射键值到统一纯函数，先独立核真实动作与关系，再比较候选；跨源顺序无依据待核，不再以候选自证或来源ID集合存在证明正文。00/02/03/04联合依赖固定后再按剩余轮次复评。

### 第二次集中修订包与新设计前提

[REVIEW-PACKAGE-02](../evidence/education-20261212/REVIEW-PACKAGE-02.md) SHA6c46a8f9a0373650a26db9eb16c6ebd9ee55cc9e3227ba7a3eff764d307fa0e8已具名呈用户，等待回答。含AI-REFERENCE-SPEC-01最终c715、C04-COUNT-SPEC-01caf3、取材04-R2 4f88、归档既有学习01-R2 28dc及各自ADR/ER/PORT、02/04/05/10具体接线。四项独立设计均0剩余问题；归档R1首次冻结缺口已设计R2覆盖，04原范围bugfix2项真Red后Green不等于新port批准。答复前不得实施新列/命令/port，其他已批修复继续。包不授实际付费、真实图外发、生产迁库/删除/部署/上传/发布。

I01唯一额外限定核对[已结束](../evidence/education-20261212/REVIEW-EDU-00-I01-RECOVERY-SUPPLEMENT.md)：120组×4入口，原102及17新增符合，但1<x and x=2，y>0紧凑误拒/空格通过，I01仍MAJOR。额外预算耗尽，停止正则补丁和自动复评；00核实际纯文本JSON/文本节点与执行入口，准备独立文本承载边界候选。若更改旧拒标记政策须具体批准，不由主会话默认为已授权。旧模型输入工具隔离、独立citation URL校验不随文字承载放宽。02/03/06当前共享数学缺口仍open。

### 2026-12-13 后续独立核对与宿主推进

- [01独立R2](../evidence/education-20261212/REVIEW-EDU-01-IMPLEMENTATION-R2.md)：24/24本域同版，40通过/1条件跳过；原父题/空白和原自动写入BLOCKER已修，仍2MAJOR。零题全失败的重领成功后不能增加原未登记片；混合provider_timeout与后续硬限须稳定呈现真实续点。01保全06再按原批准修复，最后默认R3尚未使用。完整恢复执行器缺口另列，不以局部Green关闭。
- [06独立R2](../evidence/education-20261212/REVIEW-EDU-06-IMPLEMENTATION-R2.md)：4本域finding已修、共享I01仍MAJOR；保留active和跨域/双库/容量缺项。不得重复消耗最终轮核对未变的共享前提。
- [08独立R1](../evidence/education-20261212/REVIEW-EDU-08-IMPLEMENTATION-R1.md)后FIX05候选11/11，修档案切换清窗、历史作答版本、上海日、双宿主收录依据，R2只核这些实际修复及既有筛选应用。知识目录/组内分页/全日计数尚未实现，具名新案待批，不用假分组夹具或页内数替代。07已继续原批准宿主接线，组件仅注册不视为实际挂载；提交、内容/来源组件、收据、取消和补录的实际消费者须逐一闭合。
- [组目录设计R1](../evidence/education-20261212/REVIEW-EDU-MISTAKE-GROUPS-DESIGN-R1.md)为APPROVE_WITH_MINOR，0MAJOR。00叠加MISTAKE-GROUPS-SPEC-01-R2，清单73cafdce02d18502c9af389fd89a507b47b4c01496928591b8618296194d5304；主会话读稿并核原4/4及新2/2，确认原MINOR明确了组消失404与锚失效422的优先级、清选组刷新和MySQL实际时间精度。此为主协调修订核对，不冒称独立实现R2或用户批准。新案不在待答四项包中。
- [恢复设计R1](../evidence/education-20261212/REVIEW-EDU-TARGET-RECOVERY-DESIGN-R1.md)原5MAJOR；00的TARGET-RECOVERY-SPEC-01-R2清单0143527bcf13020e706c8626a1d4e550babca9c43f669b6d3b0d18346a9256de正独立设计R2。新表/worker/生成接口尚未实施或批准。[字面文本设计R1](../evidence/education-20261212/REVIEW-EDU-LITERAL-TEXT-DESIGN-R1.md)2MAJOR要求核已确认名称再入模型的所有旧出口及完整编辑提案校验，不能只保证当前文本节点；正文政策修订仍DRAFT。

10唯一资源owner完成两图R0新切片：calendar-still-life与report-growth仅重编码IDAT，保留CRC、非IDAT、解压scanlines、RGBA/alpha逐字一致；233文件仅两PNG变化。处理前1504538B、后1497209B，余2791B；同版184前端用例及六主题静态通过，不等于原生验收。随后07仍挂载中又增至1499248B、余752B；该值也仅现场预检，最终门槛须待所有宿主收尾同版复验，不改变1500000B预算或沿用旧184数。

02现76aff4da整映射逐题文字证据，真实编辑后完整TargetProposal重验；03/04跨题借图、全选矛盾、正文乱序与合法文字图正例已局部联验。它不建立实际图像逐边证据，不把图角色/框/可读bool当图边证明；未知保持可编辑待核。真实图片召回、金标、模型三轮及纯像素几何均未验。02/03最后独立轮待共享文字政策和新合同依赖稳定，作者局部通过不是最终Review。
