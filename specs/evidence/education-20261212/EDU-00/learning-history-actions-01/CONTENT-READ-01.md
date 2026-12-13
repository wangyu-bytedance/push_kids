# V · CONTENT-READ-01 · 正文的逐请求授权

Status: DRAFT · 2026-12-13 · R3。独立审批 ADR/PORT-CONTENT-READ-01。与[历史和动作](LEARNING-HISTORY-ACTIONS-01.md)同一审阅包，V 必须可独立投产或关闭教育内容读，不能因 H/A 未开绕开。批准人、日期和消息待填。沿该文 §2 的身份、错误、同一事务和预算条件，以下明确 02 兼容项。

## 1. 证据与方案

[02 真实 HTTP 对照](../../EDU-02/CONTENT-READ-RED-09.md) 记录降权、旧稿、最新稿、确认后旧稿四次均 200。原稿、当前编辑共享和正式确认有合理读用途。[04 聚合端修复](../../EDU-04/EVD-07.md)已在本地按角色隔离编辑行和 /draft，不能据此推定 /content 已修。02 ContentRevision 没有属主用途，read_content_part 只校 S、孩子、片号和版本。04 edit_drafts.edited_member 每次编辑另建不可变内容，旧副本仍在。03 物理目标在编辑后保留源 content_id，04 审核通过后 save_results 写的是实际采纳的 member.target.content_id。split 可使两个聚合共享一份内容。

取舍如下。单凭角色、同 S、id 难猜、revision=1、有人编辑过、知道原稿或移除 UI 都无法证明某一份正文可读。反过来，某编辑引用了同一正文也不能撤掉合法正式关系。按精确内容建立三类独立正向见证。保留 02 正式列表关系，不增加编辑副本反查列，不扫描历史 aggregate.summary 或 patch。以参数定位的未决编辑必须逐次核该聚合的最新授权，不能从其它关系借权。

## 2. 传输与兼容

- 原 `GET /api/v1/children/{child_id}/education/content/{content_id}?part=1`，R 为正版本，N 可为零，part 1..80，原 education-2 仍可用。**裸读**仅凭正式发生、有效已学字词表、已发布原始目标三种见证之一，所有角色相同，包括归档的合法历史。未被采纳的家长编辑没有此类见证时，即便 manager 也不能只带 ID 读取。旧客户端不再以裸请求打开未决编辑，需先投受控 reader 和新版 07，未升级者保留原可用原稿及正式历史。不得为了兼容保留同户自由读。
- **当前聚合读**沿同 GET 显式提供完整单值查询 `view=aggregate_v1&batch_id=B&revision=1&proposal_revision=1&aggregate_id=G&draft_revision=2&content_revision=3&part=1`。需双 03 头。除 part 可省外该组不可拆，B/G 为 Id，draft_revision:N，余版本:R。只读此聚合**当前**展示的那份内容。04 对 actor、batch、输入、提案、行、当前可见状态、编辑版和正文 id/版逐项核对。editor/manager 可以共享该家庭现有可读的最新编辑，包括有合法当前副本的已排除编辑；不得通过旧 G、版本或旧 ID 恢复被替换内容。viewer 仅能按 04 已可见的当前原始提案或已正式接受聚合读取，隐藏状态拒绝。提供上下文后决不降级裸读。确认过某份正文不授予未决聚合、其它编辑、草稿、写入、来源或媒体权限。07 在 aggregate 视图全部分片带同组参数，独立正式历史不拼当前聚合参数。
- **严格历史定位**可在上述 GET 单独用 `view=occurrence_v1&occurrence_id=O&edge_id=E&part=1`，双 03 头，O/E 为 Id，part 可省。仅给已知原发生及边的 H 客户端，直接核指定正式边，避免一个内容多次出现时因首个见证失效漏读。H 的来源页若要打开正文须同时取得该边的 content_id，故 H §3.2 的 item 增必填 content_id:Id（OccurrenceSource.content_id）。V 单独可通过裸读保留正式正文，不依赖进入 H。此分支不要求活动材料。不能读无效边后再尝试别的合法边。
- 原 ContentView、信封和 no-store 不变。跨域、无对应见证、已替换及不允许看的聚合一律 404，不泄漏内容是否存在。已授权聚合的时钟变更才可 409 stale_revision。无合法身份沿 401/403。重复/多余/缺组 422，禁尝试另一参数组合。记录摘要与未知版本的 summary_only 也受同一约束，不能返回被拒正文的标题、摘要、片总数或来源。每次换片重新鉴权。缺固定装配时仅保留 02 域可完整证明的原字词表读取，其余关闭，绝不恢复自由读。

## 3. 职责、SQL 与证据

10 在 bootstrap/education.py 为 readContent 在身份前开启真实读快照。02 knowledge/education_router.build_router 新增固定具名只读依赖 `authorize_learning_content(db:Session, context:RequestContext, child_id:Id, content_id:Id, *, access:AggregateRead|OccurrenceRead|None) -> ContentWitness | None`。02 在 knowledge/content_contracts.py 持有上述两种严格参数类型与内部只读结果 `ContentWitness(family_id,child_id,actor_id,content_id,origin,revision?)`。origin 仅 original、accepted、current_edit，revision 为可取的真实正文版本，current_edit 必有。10 固定绑定 04 服务，不开放动态插件。仅在同一请求、Session 和读事务内，由 02 调用 04 并立即消费，检查返回类型、S、actor、内容、版本和用途与当前请求全部一致。无任何请求参数可构造见证。02 不导入 04，不在 session.info 存凭据，04 不调用 02 HTTP 或二次调此鉴权，不反向引用 10。原内部 store_content、reassemble、领域事务内校验继续走内部只读函数，禁止把内部按 ID 读取另暴露成 HTTP。仅持有 02 业务关系时由 02 自证。

1. **04 准入。** 所有分支在统一读快照内核实际上下文和既有学习权限，使用 04 _authorized_role 的同一角色规则与真实成员绑定，不能用本地缺失 member 强行升级显式 viewer。编辑须上下文和 DB 角色均允许，角色或成员冲突拒绝。aggregate_v1 按 S+batch 找唯一当前输入，沿 01 原只读限定批次状态/版本。用 S+aggregate_id+input_id+proposal_revision 点查，按 04 现有 viewer 可见范围过滤，再查同 S+aggregate 的唯一 AggregateEdit。精确校验 _checked_detail、draft_revision 与未过期编辑的 expected_input/expected_proposal、当前状态、patch 类型和正文绑定。仅对当前可见版本授权。遇 accepted 还需正式发生关联，遇原稿还需目标已发布，不能仅凭 summary JSON 给 viewer 放行。无 patch 的合法未编辑原稿仍可看。未决编辑、已替换、排除再恢复、split/merge 按真实当前边界重判，不复核已知旧 patch 来恢复历史编辑。
2. **正式发生。** 04 从 ix_edu_occurrence_sources_content(S,content_id) 找一个精确见证，或用 S+occurrence_id+edge_id 直接定位。同快照核 H §3 的唯一 accepted 正式行、有效 event、知识/提交/commit 与聚合及科目原始归属，核 source.content_id 与本请求 ID，03 的支持属于同一已采纳成员和同一输入。编辑被采纳后按正式边的内容键判定，不把 03 未改的原始 content_id 当成被采纳版本。此证据只给已接受正文。反查先对索引限定 1 个候选再按主键取证，防止负例扫描整个历史；若该候选已失效，不续扫，必要时由确切 occurrence_v1 定位另一真实关系。aggregate_v1 的 accepted 必须以该聚合实际保存行定位，不能取另一聚合首行代替。一个 record 片内 ≤20，按该聚合原确认成员和已保存明细等值核首个展示内容，遇多个冲突收据拒绝。
3. **原始目标。** 03 在 knowledge/education_targets.py 提供 `original_content_target(db,actor:ActorScope,*,content_id:Id,target_id:Id|None) -> OriginalContentTarget|None`，固定返回 (S,subject_id,input_id,proposal_revision,target_id,content_id)，精确指定 target_id 或 ix_edu_targets_content(S,content_id) 先限 1 候选。逐字节核 03 proposal 及实际行键、科目、版本。04 按 uq_edu_members_version(S,target_id,proposal_revision) 与原聚合的 input、同提案/科目证明确实发布。01 受限 `published_learning_input(db,actor,*,input_id,proposal_revision)` 核同 S 学习提交、当前 active、非取消、非 stale、相符已发布提案及非清理。仅 stage、孤儿、未发布、换版或取消无正式关系均不授予。合法原稿与当前未决副本隔离，编辑发生后仍可读**原始目标的正文**，不暴露编辑菜单或 patch。定向原稿按真实成员键核目标；不从相同文字、同摘要或近似题号推断。
4. **02 本域正式列表。** 按 ix_edu_list_occurrences_content(S,content_id) 先限 1 个绑定，精确 JOIN 同 S 有效 ListMember、KnowledgeList、KnowledgeItem、正式 KnowledgeOccurrence、LearningRecord，核成员、知识、孩子、有效科目及发生未失效并仍可由本表授权。原列表成员撤销必须随正式关系同步失效，若存在 edu 正式事件则 04 须另核同一发生仍 active，不能用孤立旧边绕过撤销。纯旧无 edu 事件但真实已学且有 02 自有正式列表见证的路径保留（含 test_ordered_knowledge_collections.py:796 现有独立装配）。生产 10 须固定装配 04 的 `verify_list_occurrence(db,actor,*,occurrence_id,knowledge_id,content_id) -> bool`，同 S 查唯一事件及必要关联；无安装只准能证明为纯旧独立范围的列表，未知关闭。不得撤销正式发生后只保留一条悬挂关联。
5. 客户端不携带见证。任何正向路径必须在调用 read_content_part 前完成授权，读后再核片 ID/版本/序号、类型、绑定承诺，与 02 现有逐片预算一致。任何鉴权异常都不能被 catch 后尝试降级。裸读分支按列表→正式→原稿顺序，只有**确无关系**才试下一种独立正向证据，明确的域级拒绝、数据损坏直接失败。无逐候选、无历史扫描。单详情建议最多 12 业务 SELECT，鉴权事务另计。最坏按列表索引+核事件 2、正式索引+正式链含聚合和成员+支持 3、原稿定位+成员聚合+输入 3、02 原读取 2、两次余量估算。聚合使用窄输入投影，不得全取带批次计数的 BatchSnapshot 后另做 N+1，按指定聚合/正式行+存在性有界查询。原列表页 8 条上限不变。双库核不满足则阻断此读，不用“索引存在”替代读行实测。

```mermaid
flowchart LR
  U[07] --> R[02 readContent]
  B[10 固定装配] --> R
  R --> L[02 有效列表]
  R --> P[02 定义的授权端口]
  B --> F[04 受限见证实现]
  P -.运行绑定.-> F
  F --> T[03 原始目标]
  F --> M[01 已发布输入]
```
```mermaid
sequenceDiagram
  participant R as 02内容
  participant A as 04鉴权
  participant K as 03和01
  R->>A: 同一快照，真实主体及明确用途
  A->>K: 核原始目标或已保存链，编辑核当前版本
  A-->>R: 限本次正文的见证或拒绝
  R->>R: 取请求片，核返回与版本
```
```mermaid
stateDiagram-v2
  Original --> Pending: 产生全新编辑ID
  Pending --> Superseded: 又一次编辑
  Pending --> Accepted: 采纳确切版本
  Accepted --> Inaccessible: 最后有效关系撤销
```

## 9. 归属与 TP

00 限该稿、公共参数和独立合同测试，02 限 knowledge/{education_router,content_contracts,ordered_collections}.py，03 限 knowledge/education_targets.py，01 限 material_analysis/service.py，04 限 learning/education_service.py（必要时同目录独立 content_access.py），10 限 bootstrap/education.py，07 限 submission/intake.education.js 请求拼装和清理，不启新视觉。tests/contract/test_education_contracts.py、tests/integration/{test_ordered_knowledge_collections,test_education_confirmation,test_education_end_to_end}.py、tests/frontend/education-learning.test.js。无新表、写授权、云操作或触发模型。

- V01 原 02 脚本甲→乙四反例，原稿、同家庭两编辑者带当前 G 共享、原始名单与正式只读正例，裸读未决编辑即使 manager 也拒。核 viewer 持降权前 G 和乙 ID 仍拒，终态只采纳乙时乙正式读允许、甲不允许。新旧 getter 不得因字段缺失自动互换。
- V02 同一 content_id 分拆一条正式一条未决。合法正式上下文和裸正式见证可读，未决上下文仍拒，不能借授权读未确认名称、编辑、菜单、草稿或题图。检查 superseded、同名、仅 stage、旧输入、已取消余量、清理、归档、孤列表、错角色、跨 S 与跨科。正式来源和列表单独以及共存、撤销一条仍有存活关系、明确失效链、未知装配。
- V03 1/80 片、边界大小、切家庭/降权/换版时第二片拒，无私有残留。真实 SQLite 与隔离 MySQL HTTP 双连接在身份与取片间置屏障，读快照不得混版，新请求见新权限。1/100/10000 行及 10-TP-04，实测 EXPLAIN、行数、排序、响应、无逐成员回查。无受控依赖时服务端不开放不安全裸读，回退只能关读或切匹配安全 reader。
- [基线](baseline-v1.sha256) 83 项首次核验 exit 0。H/A 原 74 项 65/74 仍符，04/05/10 Spec、FEAT-001、BHV、UI-001、04 service 与两集成测试漂移，以本版输入为准。实际实现、完整 TP、独立评审、原生及发布 NOT_RUN。
