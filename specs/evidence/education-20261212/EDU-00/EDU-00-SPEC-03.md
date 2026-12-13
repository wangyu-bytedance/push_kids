# EDU-00-SPEC-03 · EDU-CONTRACTS-03 · ADR-EDU-00-03

- Status: DRAFT · NOT_FROZEN · R3 · 2026-12-12。批准人待产品负责人明确确认，不能沿用集中包对 02 的批准。当前实施依据仍是[获批 02](../../../active/EDU-00-CONTRACTS-AND-DATA.md)，[冻结字节](FROZEN-02.sha256)不改。仅下列切片暂停。
- 增量适用 FEAT-001/016/017。目标、风险、旧读、失权、清理、所有权、图、非功能预算、云交付及其余 TP 继承 02。无新界面、文案或交互提议，07/08 各自按原 DREV 复核。C04 只交 04/10 处理，禁止据此扩权。
- [只读设计复核](../REVIEW-CONTRACTS-02-R1.md) C01–03 确认。旧 learning/service.py 的 cancel 调 edit_drafts.check_revision。02 Version 只收输入版本。07/render.py 第 96–107 行验证 123 → 100+23，02 Select 禁止 123 个显式 ID 或排除。02 收据 GET 须先有键，批次与聚合不给键。C04 静态核到 knowledge/observed_queries.py 163、182，planning/service.py 426、889 和 knowledge/canonical_cleanup.py 53 仅 cn:，未重跑独立审查的运行探针。
- [逐字段及操作增量](contract-03.delta.json)和[正反例](examples-03.json)为本稿组成部分。[可执行叠加与复现](verify_delta_03.py)在内存中从 02 派生，仅描述 03 分支。未列出的旧路径、默认校验和失败语义不改。运行 `uv run --no-project --offline --with 'openapi-spec-validator==0.7.2' --with 'jsonschema==4.25.1' python specs/evidence/education-20261212/EDU-00/verify_delta_03.py`，exit 0，02 三项缺口复现，03 共 46 路径、48 操作、124 schema，5 正例 / 8 结构反例符合预期。semantic_checks 是待测用例，未执行事务、接口或 UI。

## 1. 协商、版本和落点

请求头 X-Client-Capabilities 同时含 education-2 与 education-2.1，仍用 edu.2 外层封套。先 GET capabilities，新增必有 contract_revision=EDU-CONTRACTS-03，既有能力与 writable 同时检查。缺标志的旧服务不得开启 03，不能自动去掉排除项、版本或改键重发。服务按协商返回严格独立形状，禁止共享缓存。旧 02 读仍用原 DTO。启用安全取消后仅 Version 的 02 新取消拒绝 409 client_upgrade_required。无 03 发现能力时关闭新自动保存、禁止排除选择，原有明确项/整章/全选及旧历史读不变。回退先停相关新写，保留可读取快照及已存收据的兼容服务。旧 /api/v1 非 education 入口保持既有守卫。

00 仅在获批后按原 §9 修改 material_analysis/contracts.py（Capabilities03、BatchSnapshot、CancelPending）、curriculum_progress/contracts.py（Select03 及两个新分支）、learning/education_contracts.py（ReceiptRef、ReceiptRefPage）、tests/contract/test_education_contracts.py、原合同与证据。其余 owner 核对各自具名范围，10 负责新增列、索引、readiness 和接线，04/05 负责同事务 CAS，01 负责批次快照读与输入发布，06 负责冻结，07/08 负责按现有交互传版本。无新增包依赖或反向 import。若需额外路径须由对应 owner 具名，不因本稿自动放行。

```mermaid
flowchart LR
  UI[07/08] --> API[10 协商和装配]
  API --> M[01 快照]
  API --> C[04/05 取消与正式保存]
  API --> P[06 选择冻结]
  C --> O[10 事务内操作登记]
  P --> L[04 正式学习端口]
```

## 2. C01 拒绝迟到的首次取消

GET /batches/{batch_id} 仅协商分支返回 BatchSnapshot，为原 Batch 所有字段加 cancel_revision。其他命令返回的 Batch 不可直接构造取消。POST /batches/{batch_id}/cancel 输入 CancelPending，四项 expected_revision、expected_proposal_revision、expected_decision_revision、expected_cancel_revision 分别等于原可见快照对应字段。不得在用户点击时无提示取新版替换旧预期。展示跨页活动稿以同版本读，发现变化刷新后重新确认。

edu_inputs 增 cancel_revision INT NOT NULL DEFAULT 0，0..2147483647。切换前排空旧 writer，既有行初始 0，未给旧客户端构造隐形授权。每个影响取消范围的事务在既有锁序下与业务行一起 CAS 递增一次，包括提案替换、任意家长新建/编辑/撤回/排除/恢复活动稿、决定变化、部分保存、自动保存进度或收据变化、取消。即使值改回也递增。换输入后原 revision 先失效。上限拒写且告警，不循环。04/05 和发布方须共同遵守，缺任一 writer 守卫不得开放。

```mermaid
sequenceDiagram
  participant U as 原家长
  participant S as 服务
  participant A as 另一家长或任务
  U->>S: 读取快照和稿件
  A->>S: 同输入暂存并推进取消版本
  U->>S: 原四版本和新操作键
  S-->>U: 409 stale_revision，保留稿和已提交项
  U->>S: 重新查看确认后提交
  S-->>U: 200 Batch，只取消未决
  U->>S: 同键同内容重放
  S-->>U: 原回执
```

每次先鉴权和核归属，同 actor 同键同摘要优先重放，异摘要 409 idempotency_conflict。新键锁内四项任一不符返回 409 stale_revision，零改动，禁止删稿、释放媒体、停新租约或覆盖收据。拒绝只取 max(draft_revision)，它无法发现另一稿从 0 到 1 或删除。增加一个单调列换取恒定时间核验。

## 3. C02 有界排除后只冻结精确集合

POST /progress/{progress_id}/selections 的 Select03 保留三分支。新增 scope.mode=all_except 或 chapter_except，后者还必填 chapter_id，均必填 excluded_candidate_ids，1..100 个唯一 Id。没有排除时用原分支。禁止将任意多项截成 100、发原 all 或分两次独立选择。超界 422 invalid_input，保留编辑且无写入。若以后须支持更多任意排除应另审服务端编辑快照。选择请求和响应仍各受 64 KiB 限制。

06 先在同权威 snapshot 和版本内构建已去重的合资格全集或章集合，再校验所有排除项确在该集合，以候选身份排除其全部重复章边。越权资源 404，已变版本 409，重复、空结果、同域越界或跨章误排 422，不写任何选择行。锁内按原顺序只物化剩余候选。幂等摘要先按 ID 排序排除集合，range_digest 延用 02 公式，选择方式显式含 mode、chapter_id 或 null、排序排除 ID。提交只读冻结项，复用原续签和外部变化失效语义。排除 ID 不得出现在提交或续片。124−1=123，首片 100 成功后仅余 23，5×20 后 20+3。方案不新增长生命周期编辑实体，代价是单次排除上限 100。

```mermaid
stateDiagram-v2
  [*] --> edited
  edited --> frozen: 完整快照与排除合法
  frozen --> remaining: 首次 100 项完成
  remaining --> committed: 只提交原余量
  frozen --> stale: 外部变化
  remaining --> stale: 外部变化
```

## 4. C03 自动提交后按批找回收据

新增 GET /batches/{batch_id}/receipts，query 必填 revision 为当前输入版本，limit 默认 20、1..50，cursor 可省。仅当前家庭、孩子、学习批次和当前 actor 发起、已登记可读逐项 SaveReceipt 的 confirmLearning 根操作。覆盖本批所有保留输入版本的已保存或部分结果，不能因重开只看最新草稿而漏历史。每个根操作一行，ReceiptRef 只给 operation_id、当前收据 revision、state、created_at。使用现有 GET /receipts/{operation_id} 复核同一授权再读逐项收据，禁止按结果重新授权或延长选择时效。没有可见操作返回空页。其他孩子/家庭或非学习批次 404，其他 actor 的项不在页内，跨 actor 直查 404。

04 按本批明确授权的 actor 登记自动 confirmLearning，每 1..100 项开始前持久绑定独立、不可猜的 Operation，恢复沿用已登记原键，禁止拿开始、上传或结束键代用。与手动提交同 command、resource_id=batch_id。首次登记与完整 pending 行、可读收据同事务，后续每片更新同一根收据，continueSaving 另键仅指原根且不重复列出。101 项按两根操作 100+1 展示，未开始的余项仍为批次未决。先前已保存不能因后续片失败消失。

10 在 edu_operations 增 I(family_id,child_id,actor_id,command,resource_id,created_at,id)。按 created_at、id 倒序取 limit+1 及末行游标，不扫正文或按行读分片。按 02 分页规则绑定相同过滤、actor、当前输入和 cancel_revision，新增操作、收据改变或清理均使旧游标失效，刷新后重新读。事务内写根收据变化也推进 C01 时钟，清理历史若批次仍存活，锁当前输入并同步推进。无新映射表，代价是写方须统一命令、批次归属与时钟，权限和同键重放优先级不变。04/10 在集成前演练跨版本重开、终止后部分成功和删除，不把列表当操作授权。

## 5. 审核与验证条件

- 03-TP-01 验同输入新提案、另一家长并行改较小版本稿、撤回再建、部分提交后旧取消、同键原收据和异内容冲突，检查业务表、作业、媒体及历史前后像。含错题决定变化、旧协议和并发写。
- 03-TP-02 验 124 项首/中/尾及跨页排除，0/1/100/101 边界、章内外、重复身份、空集、篡改和续片后外部变化。重放原收据不得产生第二有效句柄。07 复测获批 123 项交互及原生证据。
- 03-TP-03 验自动 101 项、首片后失败、换设备丢键、同批多输入、并发重开、游标和失权、跨 actor 直查、删除和已开始旧操作。验证 50/51 边界、常数查询、SQLite/MySQL 计划、64 KiB、老 writer 停写与恢复。按 10 原规模门槛复验。
- 以上新增执行项均 NOT_RUN。待用户具名批准、各 owner 路径和实现、独立复核。未修改 02 生产形状、07 DREV、数据库或全局注册。
