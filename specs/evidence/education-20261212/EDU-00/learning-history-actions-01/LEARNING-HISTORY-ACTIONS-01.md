# LEARNING-HISTORY-ACTIONS-01 · 已学题源与操作显示

Status: DRAFT · 2026-12-13 · R3。独立审批项 H（ADR/PORT-LEARNING-HISTORY-01）和 A（ADR/PORT-EDUCATION-ACTIONS-01）。批准人、日期、消息待填。另列 [V 正文授权](CONTENT-READ-01.md)。H、A 各自可关，不改冻结 02/03、原 DREV、ER、领取、费用及写授权。新界面或可见差异由对应 UI owner 补批准设计与 FEC 后接线。

## 1. 现状和决定

- [07 R1](../../REVIEW-EDU-07-IMPLEMENTATION-R1.md) 的 06、07 均为 MAJOR。[HOST-04](../../EDU-07/host-04/EVD.md) 已修通 viewer 最新结果发现和旧版不可用提示。当前 records/intake.js:30–68 仍只从本次、已提交或 latest_submission_id 发现。原报表 records/history.js:28,216 有 record_id 和 submission_id，history.wxml:56 只传后者。learning/history.py:130–195 的 confirmed 不含 cancelled，**all** 保留有正式记录的已取消行。复用该行，不从全量历史详情或当前孩子的最近批次推断。现有 detail 还把知识项映射到后继项，不能反推原 occurrence_id。
- 04 education_service.occurrence_sources:1192–1321 对活动正式发生、关联收据和保存行核真。03 read_occurrence_support 与 01 learning_history_sources 只将物理键恢复为七字段。01 queries.MaterialReader:96–150 普通读仅限活动非取消版本，特殊历史输入仅限错题。旧 learning/history.media 对 cancelled 拒绝。当前无从已学关系受限取得旧原文与预览的接口。拒绝放宽普通读取或客户端自行拼媒体路径。不能借阅另一人的收据。
- 10 bootstrap/education.py:99–188 的 writable 是三个不同操作族的并集并要求活跃孩子。仅错题时学习按钮会误开，归档普通学习已有工作可能被误关。gate 继续逐操作拒绝。01 cancellation:38–69 核双重发起人和四钟。04 草稿及手工确认按家庭可写成员协作，continue_saving 只认本主体原确认根。授权事实不同，应分动作投影。不能把角色或总开关当实际许可。
- 相关 [FEAT-001](../../../../../docs/domain/features/FEAT-001-push-kids-mvp.md)、[FEAT-002](../../../../../docs/domain/features/FEAT-002-family-collaboration.md)、FEAT-005/006/016/017、BHV-025、UI-001/015/019。FEAT-002 禁 viewer 读编辑副本。原 04 aggregate_view(section="draft") 暴露 patch.edit，04 [07 增量](../../EDU-04/EVD-07.md)已修本域身份检查，02 裸读仍需 V。两案不把只读成员引向编辑副本，按原权限修正前不以隐藏控件替代后端守卫。

## 2. 两案共用读约束

前缀 `/api/v1/children/{child_id}/education`，仅 GET，沿现行 03 单一 X-Client-Capabilities 同时含 education-2、education-2.1，固定路径版本隔离。新路径分别由独立默认关开关和精确 schema/readable 门禁控制。既有 /capabilities、/batches、/occurrences 与客户端不改形状。每请求如 batch_read_snapshot 在 request_context 前启真实 SQLite BEGIN 或 MySQL RR，同一 Session 读完鉴权及整页。S 为服务端 family_id 和已核 child_id，actor 由原上下文取得，逐表精确核作用域、家庭/成员及绑定有效、孩子未 deleting。非本地无家庭行即拒。Id 整串 ASCII 字母数字或 ._:-，1..36，不接受单独 . 或 ..、空白、路径转义越界或尾换行，按字节判等。R=1..2147483647，N=0..2147483647，严格整数。H 为 64 位小写十六进制 SHA256。全部字段必填，只有 ? 可为 null，拒绝未知、重复及多值查询，无请求体。edu.2 成功信封，no-store，含转义 ≤65536 B，A ≤2048 B，预览 JSON ≤4096 B。沿 02 错误表，缺版本 409 client_upgrade_required，开关或依赖不可用 409 capability_unavailable，身份权限 401/403，跨域/不存在 404，原件确实失效 410 gone，失锚 422 invalid_cursor，无效参数 422 invalid_input，限流 429。仅可重试临时故障按原预算。无来源文本、身份、图、游标和 URL 日志。旧服缺新路由时保留原获准读与旧手填流程，不将资源 404 转成历史授权或改协议重发写。

## 3. H · 正式来源

### 接口与投影

1. `GET /history-v1/records/{record_id}/occurrences`，无查询。仅选中报表历史行时请求，含 all 中已取消余量的有 record_id 行。响应 `{record_id:Id,batch_id:Id,items:[{occurrence_id:Id,knowledge_id:Id,name:string,revision:R}]}`。name 取原关联知识当前展示名，非空 ≤120 码点，不映射后继。04 save_results.py:289–367 每次 ≤20 的片按科目新建 record，故**一条 record** 0..20，禁止按整批或学科套用此限。先核记录和提交同 S，再用 ix_edu_save_lines_scope_record_id 按 record 锁定查询范围，最多 21 行探溢，按 ordinal、line.id ASC。每行必须为 accepted、原聚合、非候选且存在已核正式发生和来源，非教育或纯补录记录返回空数组，不造图。已撤销不呈，矛盾多行或超限整拒。不得隐藏错误连接后假报空。≤3 业务 SELECT，记录归属、限定 ≤21 保存行、按精确集合 JOIN 验真加 EXISTS 来源。无逐项查询。
2. `GET /history-v1/occurrences/{occurrence_id}/sources?limit=20&cursor=…`，两个查询均可省。返回 `{snapshot:H,items:[{edge_id:Id,content_id:Id,evidence:LearnedEvidence,ref:SourceRef}],next_cursor:Cursor?}`。原 02 七字段和判别联合原样，content_id 取同一正式边，不能据此读取任何未决编辑。edge_id=OccurrenceSource.id 是精确有序物理边，允许不同成员有相同七字段。ref.question_id/source_id 必须等于 evidence 对应字段，revision 是**原 commit.input_revision**。默认 20，1..50，以 ix_edu_occurrence_sources_page 的 S、occurrence_id、id ASC 取 limit+1，按编码预算提前收页，锚为最后实际返回行。Cursor 沿原编码 ≤1500，绑定新版本、S、actor、record、发生、commit、aggregate、input、原版本、limit、排序与锚。snapshot 为同一绑定去锚的规范摘要。每页重验锚及授权。物理边不按页内 set 丢弃，跨页相同来源按原题/源呈现并保留不同点和支持组，source_count 不当边数。只持当前页和邻接折叠状态，无循环翻页。
3. `GET /history-v1/occurrences/{occurrence_id}/sources/{edge_id}/preview`，无查询。仅显式查看对应 ImageRef，返回 02 PreviewLink（1..60 秒），非图 404。每次重新从 occurrence+edge 查唯一绑定，不接受任意 batch、input、题号、media_id 或 URL。云用现有单对象 GET 短链。本地 download_path 仅允许本次同一规范路径将 /preview 换 /content（不含 /api/v1），该专用 GET 按本地登录头重走相同鉴权、03 能力头与限流，禁云访问。客户端按原路径逐段判等后才下载，不扩大通用下载白名单。媒体为二进制独立响应，原 FEAT-016 上限与类型，禁止 JSON/base64 回传。无新持久票据。

**H 需显式决定可见范围。** 建议仅对仍有真实保存关系的已接受图源，允许家庭当前有权读该孩子与科目的成员查看该源所指的一张实际上传页，包含旧版本和取消余量后保留的页。已有展示在整页上画题框，整页可能包含同页未确认内容。这是需要确认的新增历史页权限，绝不自动授权相邻页、原批所有数据、未提交题的结构化字段或编辑稿。若整页不可接受，不启用 H 图预览，另审服务端遮罩与云交付。不得把客户端画框当脱敏。云已签发地址在撤权后仍可能存活至原 60 秒上限，禁止重签，前台清理。未证明私有对象不可覆盖、真实字节版本或有效期时不签发。原旧媒体路由继续拒绝 cancelled。

### 验证和成本

- 04 持有入口，复用 occurrence_sources 的原唯一活动 event、正式记录、知识身份、commit、唯一 accepted line、同提交、同科目、accepted aggregate、semantic_key 及成员数核验。缺原件不得回退到最近一次输入。原 subject_scope 的 active 约束保留，孩子归档可读，补录无图。03 沿原 read_occurrence_support 同 S 和科目核精确边集合、target 属原聚合和 input。04 对应行前缀、题序、源序和点码一致。01 仅接受 04 已验证后固定内部调用 `learning_history_refs(db, actor:ActorScope, *, batch_id:Id,input_id:Id,revision:R,sources:tuple[tuple[Id,Id],...])`，1..50 唯一 (source_id,physical_question_row_id)，返回按源 ID 键控 (qid,reading_order,ordinal,SourceRef)，不得接受按题名或范围查找。服务边界与 learning_history_sources 同方向，01 不导入 04，禁止经公共 router 直调此内部函数。
- 01 在原标识查询合并 SourceRef 和同 S 同 input 的页快照，精确核 immutable question_row、source、输入、批次、原版本、页序/媒体、变换版本、类型、1..20 序号。TextRef 逐原输入 text_snapshot 核区间及原文，ParentRef 只准正式边直接指向的已保存家长文字，不返回更改记录。ImageRef 逐字段核 SourceSnapshot；不得因新版有同名题放行。04 来源页预算按正式链、科目、聚合、锚、边页、03 支持、成员≤401、01 JOIN 各 1，首屏 7、续页 8，鉴权另计。01 替代原标识读取，不另叠加。端口返回集合必须完整，缺损整拒。
- 预览使用相同链以精确边点查替代页读，省锚查询。01 独立单边 `learning_history_media(db,actor,*,batch_id,input_id,revision,source_id,question_row_id)` 沿同一来源 JOIN 核实，再 1 次查询同提交 SubmissionMedia 与可空 MediaObject，核父链、路径、claimed、sha256 和快照 content_digest，空对象仅本地可信原件逐字节核摘要。每次业务 SELECT ≤8。10 仅在鉴权通过、限流通过后交给原私有媒体服务，无外部 I/O 持业务写锁。预览、切换、失权、关窗、卸载、迟到下载沿原 stamp 释放本地临时文件并清图。材料已不存在时不创建新材料。

## 4. A · 按动作读取

`GET /actions-v1` 或 `GET /actions-v1?batch_id={Id}`（后者仅 learning 当前批次）。严格返回 `{view:"actions_v1",child_id:Id,archived:boolean,allowed:ChildActions,batch:BatchActions?}`。无 batch_id 时 batch 必为 null，有则非空。子对象均禁止额外键，除标识和版本外全为必有严格布尔。无凭据、无操作根、无写授权令牌。

| 对象 | 必填字段与真值 |
|---|---|
| ChildActions | startLearning、autoSave、actOnAttempt、previewProgress、decideProgress、selectBackfill、cancelSelection、confirmBackfill、correctBackfill。仅 previewProgress 是读取。每位只看自己的 gate、路由装配、schema、角色及档案。autoSave 还要求 startLearning 和独立自动能力，绝不代替本次同意。 |
| BatchActions | batch_id:Id、revision:R、proposal_revision:N、decision_revision:N、cancel_revision:N，以及 finalizeLearning、retryPending、editQuestion、editAggregate、confirmLearning、continueSaving、cancelPending。四钟来自同一已验证 active 输入，客户端与最新 BatchSnapshot 完整比对，任一不同丢弃并刷新。|
| 当前装配 | 只有 readable+ready、原 permits 允许、实际依赖已接和真实角色均满足才可真。startLearning、autoSave、finalizeLearning、retryPending、editQuestion 及所有进度位按本基线恒 false。actOnAttempt 仅 allow_attempt_actions + 活跃可写成员，仍须 08 原精确作答/版本/操作资格，不能授权错题其它动作。仅此位开启时所有学习写位 false。|
| 已有学习 | editAggregate、confirmLearning 限 allow_confirmation、ready/partial、已发布提案且有可操作对象。按原家庭协作允许可写成员，不补造发起人限制，具体行仍核状态、占用、定义及草稿版。continueSaving 同开关，仅处理本主体本批原根的 processing/partial 有剩余，客户端结合有权读取的对应收据决定。取消收据余量走 continueSaving，不能由 cancelPending 代替。|
| 整批取消 | cancelPending 仅 allow_cancel、双版本、当前可写、输入 actor 和 submission.intake_actor 都等于当前主体，sub 不为 confirmed/cancelled，phase 在 uploading/queued/processing/partial/ready，四钟有效且 cancel_revision 未耗尽，原 01/04/10 处理器齐备。只取消不暗开任何确认。|
| 归档/只读 | viewer 所有写位 false。归档仅已有普通学习允许既有范围编辑、确认、续存或按原规则取消，须核已冻结原件与实际可用的对应写通路。依赖[归档协作候选](../archive-learning-01-r2/EXISTING-LEARNING-SPEC-01-R2.md)的动作在其未获批、未装配或无法证明历史资格时关闭。上传占位不得作为归档后首次 finalize 依据，发起人取消尚存占位只按原 01 允许的取消守卫。新录入、自动、错题及补录全关。清理/撤权拒绝并清窗。|

A 是动作入口层判定。资源明细资格是第二道必要条件，任何一层缺证即关闭。10 根据原 EducationAccess.permits、实际装配和原请求上下文组合，不能探测写接口或让客户端自报。01 在 `material_analysis.service.learning_action_context(db,actor,*,batch_id)` 按原 reader 约束查唯一当前学习输入和提交，返回内部 (input_id,revision,proposal_revision,decision_revision,cancel_revision,phase,submission_state,same_initiator,authorization)；same_initiator 同时比较两处，禁止输出其他主体 ID。04 以 `learning.education_service.learning_action_state(db,actor,*,batch_id)` 消费，按当前 Input+Proposal 有界 ≤401 原聚合，核可操作状态、当前草稿和被 pending 占用关系，禁止逐行 probe。continueSaving 位只代表主体可使用此操作族，不声称该批有待续收据，须在本主体 readReceipt 逐项重验后才显示。当前批默认无 pending receipt 证据时不显示。暴露的值必须与原命令角色和归档前置条件一致。不得调会加写锁、签发证明、增加版本、预占、查模型或分配收据的函数。档案和身份另计，业务 SELECT ≤8，建议 01 输入/提交 1，04 当前聚合、占用、可证明冻结依据各 ≤1，命中索引均以 S 及当前资源开头。无批次不会查询全孩子历史或逐动作发 SQL。未来流程未接或无法有界计算的位维持 false，变更须另核该流程合同。

07 用两层守卫替换教育分支的 h.write、cancel、selectBackfill、confirmBackfill、续存、自动保存和重试按钮及处理器，08 仅消费 actOnAttempt。超时核原键收据与 retryPending 重跑分析分离。每次重开、切换、冲突及异步确认前后重核代际，失效读不恢复按钮。档案状态、家庭、成员、角色、全局所选孩子变化清窗。归档入口须显式绑定原孩子与批次，在已有档案历史语境中核原身份和档案；不把回落后的活跃孩子当原孩子，不修改全局选择，不靠篡改路径打开。现有 settings 归档行只提供恢复，新的归档历史/待处理入口需独立 UI 授权，不能用服务端支持宣称可冷启动到达。手填仍走原独立服务。旧 03 写仍逐命令鉴权，A 新客户端必须拿到精确位才展示教育写。

## 5. 调用边界与状态

```mermaid
flowchart LR
  H[07 报表记录或已存回执] --> L[04 正式发生和边]
  L --> K[03 原支持关系]
  L --> M[01 精确物理来源]
  M --> P[10 原私有读取适配]
  U[07 或 08] --> B[10 动作接口]
  B --> G[10 原 gate]
  B --> A[04 已有学习条件]
  A --> M
```
```mermaid
sequenceDiagram
  participant U as 07
  participant B as 10
  participant L as 04
  participant M as 01
  U->>B: A 指定孩子和当前批次
  B->>L: 取唯一已授权状态
  L->>M: 当前输入四钟和主体关系
  B-->>U: 仅动作位，原写命令另行检查
  U->>L: H 按已保存记录取发生，再选发生取边
  L->>M: 受限原输入和精确物理键
  M-->>L: 同版原文或已验框
  U->>L: 主动预览精确边，再核完整链
```
```mermaid
stateDiagram-v2
  Unknown --> ReadOnly: 当前主体有读权
  ReadOnly --> Offered: A 和行资格均成立
  Offered --> Unknown: 切换或版本变化
  ReadOnly --> History: H 有效正式发生
  History --> Unavailable: 原件失效
  History --> Unknown: 撤权清窗
```

## 9. 归属、验证与交付

- 00 获批后限 learning/education_contracts.py 的 H 投影、material_analysis/contracts.py 的 A 投影及 01 内部类型与相应独立增量合同样例。01 限 material_analysis/{service,queries,access}.py。04 限 learning/{education_service,education_router}.py。10 限 bootstrap/education.py、apps/miniprogram/utils/api.js 的专用受控本地下载与版本接线。03 沿原 port，不改表、权限或媒体存储。07 限 pages/records/{history.js,history.wxml,intake.js,index.wxml}、pages/submission/{confirm.js,intake.education.js,intake.education.wxml}、原 question-source 组件。08 动作适配限 pages/mistakes/{detail.observation.js,detail.js}。原报表使用共享 history 模板，不接管 settings/record-detail/UI05。归档新发现入口及额外视觉差异必须由主会话另分配和批 DREV。不得仅据此稿改任何生产或 UI。
- H01 双家庭三孩子、viewer/editor/manager，从 history all 已取消行及正式收据进入，旧版与同图同号新版、原题序/变换、同七字段多边跨页、改成员、失锚、错科目、活动事件撤回、补录、伪造 edge、引用损坏、清理。断言无新版替代，无未确认题字段，旧媒体路由仍拒绝。1/20/21 条 record 关联、1/50/51 物理边、超预算续页，实测两库 SQL 与 EXPLAIN。
- H02 仅原页预览、同页内容可见范围、相邻页未授权、本地文件摘要不符、对象换版、短链过期、失权后不重签、限流、切户及关窗晚回包清理。受信模拟媒体，不外发真实图。
- A01 只确认/只取消/只错题/全关/未知能力，当前和非发起人、同户第二位家长、viewer、清理、未冻结归档与已冻结普通草稿、取消时钟变化、部分收据归属及旧客户端。核 API、按钮和直接 handler，零越权与零误发。A02 活跃与归档切换、旧服忽略协议、冷重开、按操作重放。真实会员身份缺失时不得出现写按钮。独立测试只读用户对草稿、编辑投影和正式历史的访问差别。
- tests/contract/test_education_contracts.py、tests/integration/{test_material_analysis,test_education_confirmation,test_education_end_to_end,test_education_mistakes}.py、tests/frontend/{education-api,education-learning,learning-history,education-mistakes}.test.js。SQLite 与隔离 MySQL 5.7 各测 1/100/10000 及原 10-TP-04 规模，记录行数、字节、索引和权限复核。原生六主题、390×844 与 430×932、实际按钮和题框、读屏与包体。HOST-04 曾超预算，不能以设计豁免。关 H/A 独立回退，无数据回滚。
- [基线 74 项](baseline-01.sha256)，HEAD 25412ff2605562e52ea65b0aff6e299669c12f8b。rg/sed 对照 10 交叉核对、07 HOST-04、01/03/04 实际读取和调用接点，shasum -a 256 -c --quiet 首验 exit 0。仅静态设计。实现、行为测试、双库性能、原生、独立设计与实施 Review、云交付均 NOT_RUN。
