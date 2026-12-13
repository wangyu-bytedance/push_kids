# A · EDUCATION-ACTIONS-01-R2 · 单个聚合与独立操作资格

Status: DRAFT · 2026-12-13 · 风险 R3 · ADR/PORT-EDUCATION-ACTIONS-01-R2。批准人、日期及消息待填。仅 A。沿[原稿](../learning-history-actions-01/LEARNING-HISTORY-ACTIONS-01.md) §1、§2、§4 和 §9 未变部分。下列规则替换批次推断行级动作、整批取消占用、错题宿主及验收。见 [HA-R1-02/03](../../REVIEW-EDU-HISTORY-ACTIONS-DESIGN-R1.md)。不依赖 H、V 或整题模式获得新权力。不增加写命令、旧 writer 准入、媒体、收费、操作根或表。

## 1. 学习动作按实际打开的对象核对

GET /actions-v1 保留无查询和只有 batch_id 两种请求，增加唯一第三种 `GET /actions-v1?batch_id=B&aggregate_id=G`。两个 Id 必须精确，G 不可单独传。只支持当前 learning 提交。每次至多一项，符合当前 07 intake.education.js:338–352、424–469 的单详情及单项确认。批页不逐行发请求，不用此接口在循环中筛选可操作项。多选、跨行 merge/split 不从这一次读推定组合操作可行。无额外 DREV 时不新建多选 UI。

返回严格 `{view:"actions_v1",child_id:Id,archived:boolean,allowed:ChildActions,batch:BatchActions?,aggregate:AggregateActions?}`，所有键必有。无 B 时 batch 和 aggregate 均 null，仅 B 时 aggregate=null。B+G 时均必须有值。ChildActions 及 BatchActions 如原案，新增的 `AggregateActions={aggregate_id:Id,draft_revision:N,content_revision:R,editAggregate:boolean,confirmLearning:boolean}`。同一响应 batch 必回原 batch_id、revision、proposal_revision、decision_revision、cancel_revision。客户端以原详情已见 G、稿版、正文版和批次四钟全部精确相同为必要条件。省略、无效、冲突、选错、上下文过期和动作读失败均不发教育写。序列化含信封 ≤2048 B。只给布尔，不含占用者、根、原因、数量、原稿或编辑内容。

- 批次的 editAggregate / confirmLearning 为该操作族的**必要前提**，表示 10 对应 permits、当前用户与档案、01 当前批次、已发布 P、ready/partial 和装配可用。批次位不表示存在空闲聚合，单独不能展示行级按钮或调用处理器。无公开可用提案这两位为 false。原 startLearning、finalizeLearning、retryPending、editQuestion、autoSave、进度/补录仍按真实未开放状态 false。归档只沿原案有限条件，不由家庭角色代替归档资格。viewer 写位始终 false。
- 04 `learning_action_state(db,actor,*,batch_id,aggregate_id:Id|None)` 在 10 同一读快照内复用 01 learning_action_context。按 G 主键精确核 S、当前 I、P、科目、原 _rows 可见状态和 _checked_detail；关联唯一同 S edit。隐私不可见、旧版、伪造、已合并消失行 404，禁止用此接口探知隐藏的草稿版本。已接受行只返回两位 false。无 edit 须稿版 0，有 edit 的未决行核真实编辑态、revision、expected_input、expected_proposal 与 patch 合法，不能凭客户端所报稿版。当前可见但不能核实资格时两位 false，摘要本身损坏按原错误拒绝。编辑资格须批次位真、未接受、未 stale、稿版与 cancel_revision 尚可递增、无占用。excluded 仅可按原规则恢复。用户能否修改目标字段仍取决于原 editable_fields、单成员、当前模板、实际状态及动作类型。
- 确认资格另要求批次位真、无占用、状态非 accepted/excluded/stale、真实 semantic_key、有效版本，以及 _choices 的一种可选分支。已有定义须存在 concept_id、existing_equivalent 和唯一候选，新定义须无 concept_id 及 needs_definition_confirmation。候选同一性、解释、明确的定义决定和 confirmed_learned 由原端逐项校验，不能自动作选择。两位均不声称实际内容、选项、身份或提交时的锁与事务已通过。
- 依据 04 _require_unclaimed 和 _cancel_roots，**任何主体**的 pending 都占用 G。只有某个 G 被占时只拒该 G，新操作不能绕过自己的 pending。其它 G 独立读，不通过拒绝 X 否决 Y。批次 cancelPending 则要求原 01 双发起人及四钟、allow_cancel、双 03、活动输入、原状态/时钟上限、处理器和归档前置条件全部成立，并且本批当前 I/P 任何仍可取消的 G 均没有 pending。包括本人的未决行也保守置 false。本人可从原有权收据单独 continueSaving 的 resume 或 cancel_remaining 处理后重读，其他人根永不返回。此项仅收窄新客户端建议动作，既有 01/04 服务在写时仍执行完整原规则，不改自身根可原子取消的旧协议。continueSaving 位仍仅为能力前提，必须叠加本主体原根、批次/版本、状态 processing 或 partial、原收据剩余及动作条件，禁止枚举他人根。

## 2. 查询上限和一致性

原 ix_edu_save_lines_scope_aggregate_id 只有 S 与 aggregate_id，未索引 state。反复取消同一项后可有长段非 pending，按 state 过滤后 LIMIT 1 没有实读上限。V 的“遇一行失效”问题同样提示不能从有限前缀声称无占用。因此本版不新增索引，采用**取未过滤的有限全集，超过即关闭对应位**。这可能在极长终态历史下隐藏本来可操作的项。若需全历史始终可达，须另行批准 S+G+state 索引及双库迁移，不能直接放量。

1. 10 依原 batch_read_snapshot 在请求身份前开启同一 RR/SQLite BEGIN，真实档案与有效成员独立核对。01 当前输入和提交查 1，沿 ix_edu_inputs_active 用 S+B+active 取最多 2 行，要求恰一行及原提交两处发起人。04 指定 G+edit+科目一查，原真实冻结证明占至多 1，无法证明归档例外则关相应写。无 G 不查其摘要。仅 B 和 B+G 都可核取消。无 B 不查学习历史。
2. 对 G 以 S+G 索引等值只读 SaveLineRow 的精确归属键和状态，**不加 state 过滤、不排序**，最多 401。0..400 条逐行验唯一 PK、同 G 及已知状态才可判断无 pending，401、身份不合或未知关闭该行两位。无需操作表和响应片。按实际状态同样拒 pending 的原写锁仍在。
3. 整批取消先取 S+I+P 的 AggregateRow 按已有索引顺序首 401 条窄键，含 stale、accepted，超 400 直接置 false。精确核域和版本后仅对非 accepted/stale 的集合查 SaveLineRow，在同 S 和这些 G 上按索引前缀 **总共** 探 401 条未过滤窄行，逐个验真实键、状态和归属。无待处理 G 时不查行。超 400、存在 pending、状态非法、归属冲突或无从证完整时整批取消 false，与单 G 的独立读取分开。不得将无 G 的超限或其它 G 的长历史套到 Y。只读 1+1+1+1+2=6 条业务 SELECT 上界，含归档、行资格和整批取消，原 8 条硬限。身份和事务控制单列。核实际两库计划以 S+I+P、S+G 驱动，无全表排序、宽 JSON 扫描或逐项请求。若执行计划无法保证上界，关闭受影响位。
4. 07 在已有详情按需取一份 G 响应。每次编辑、选择、恢复、确认、取消或续存之前及异步确认弹窗之后，重新核同代作用域、可见对象、四钟、稿版、正文版、相应动作位及原本地条件。不能拿刷新后的版本替换用户看过的版本提交。取消只用原已见四钟，续存只用原根及预期 revision。pending 的产生可能不改变任何钟，必须重新取当前动作事实。后续仍可能发生并发占用，服务端原锁内重验与 409 冲突刷新不可取消。禁止通过定时循环或隐式写探测。未取得动作读权限时，保留已授权只读数据和安全的原手填入口，不显示教育写。禁止用 h.write 或 capabilities.writable 作为任何教育动作的充分条件。

## 3. 两个错题宿主分别使用哪些事实

08 原 detail.observation.js:117–132 将 access.writable 放进 observed，detail.js:48、58–62、106–109、152–177 以及 records/mistakes.js:226 因此耦合。现将以下各动作的门禁分别用于模板、事件处理器、异步确认返回和发送前。禁止从一个动作推断另一动作。

| 入口 | 必要事实 |
|---|---|
| 独立详情、历史逐次订正/撤回 | 本次真实可写上下文 + 原精确教育作答 + ChildActions.actOnAttempt=true + 当前题、作答 ID、题版和作答版、原动作前提。10 allow_attempt_actions 不开时只关此类按钮。当前和 previous 的本地状态分别绑定，不依赖 latest 的 observed。旧 can_decide 仅用于旧指定作答。|
| 历史“记录又一次作答” | 依 05 service.manual、ownership.lock_scope、subject 和既有手填入口。独立可写上下文、同题同孩子、有效学习科目、当前原题、原确认及日期约束，不依赖 actOnAttempt、教育能力、是否 observed 或 /eligibility。沿原 /mistakes/{qid}/attempts，不补新授权。纯旧、混合题和教育题都保留合法手填。|
| records 本批详情另行确认学习 | records/mistakes.js 的 mInspect 取到真实 readSaved 后，只要本次可写且该教育作答的 links 完整非空，就按同一 child、qid、aid 原路径读 /eligibility，即使 actOnAttempt=false。严格核 can_confirm_learning=true、subject_id、revision、concept_ids 唯一且与本次 links 的去重全集一致，按本次请求对象绑定，禁止错代、错题、局部链接或仍有 next_cursor。mLearnOpen、mLearnSave 和 mistake-detail.wxml 同守卫，提交前重核同版资格。原显式确认、日期及 /learning-command 锁内核验不变。资格失败只影响另学，不抹去已读题目。|
| 旧题另学、整题操作 | 保留原旧详情与本批旧作答学习入口的真实资格、链接和确认，不因未取得教育能力误开教育操作或丢失旧路径。独立详情原 learn 按钮在 !observed 分支，不给教育作答新增按钮。整题编辑、整理、删除不由 A 决定，待另案整题模式可证纯旧才用其相应守卫。不得以 observed 缺失推断题级纯旧。|

**真实可写上下文**沿[整题模式设计 §2 的身份核对](../mistake-question-mode-01-r2/MISTAKE-QUESTION-MODE-01-R2.md)，A 独立落地时相同规则仍必需。当前启动、前台或更新代际用真实 /me（actorOnly）成功结果验证 bound、活跃家庭、同一 member.is_self 和 manager/editor、同一 active 未清理孩子，核全局 family、member、选中 child、实际路由及同一详情。手填按 /children/{child}/subjects 核原题所在学习科目 active。未知角色、未绑定、回落档案、撤权、归档、离线不可写。清理/切换清私有窗口，A→B→A、卸载、登出和旧响应不可恢复按钮。现有教育能力缺失不等于身份缺失。/actions-v1 临时失败单独关闭逐次教育写，不影响已取得合法身份和原资格的手填与另学。身份或资源 401/403 不作上述临时降级。原题详情若已读而附加能力读失败，不能将教育题伪装成纯旧。仅在真实旧服能力不存在时沿既有读分支。

detail.observation.js 的 cancelForView 仅在测试中使用，当前没有实际宿主调用。本案只给 learning 批次动作。mistake 整批取消既不能借 actOnAttempt，也不能由汇总 writable 触发，A 不接入这个 helper，不扩现有错题识别/取消路径，未来启用须有独立动作事实。独立详情服务与 records 写请求仍由各自原系统鉴权，不能用客户端判断替换。

```mermaid
flowchart LR
  U[07 详情] --> R[10 动作 GET]
  R --> I[01 当前输入]
  R --> G[04 指定 G 与独立批次占用]
  D[08 详情] --> R
  D --> M[旧手填]
  X[08 records 本批详情] --> E[原作答资格]
  E --> L[原另学明确确认]
```
```mermaid
sequenceDiagram
  participant U as 07 详情
  participant A as 只读动作
  participant W as 原命令
  U->>A: 选择 B 和 G
  A-->>U: 四钟、G 稿版、正文版与动作位
  U->>A: 确认后复核同一上下文
  alt 仍符合
    U->>W: 仅以原版本和选择提交
  else 失效
    U->>U: 关闭当前动作并刷新
  end
```
状态为未核→可用或只读→上下文变化后未核。任何新写必须经过原授权入口，A 只读。

## 9. 归属与 TP

沿原 A。08 明列 apps/miniprogram/pages/mistakes/{detail.observation.js,detail.js,detail.wxml,detail.facts.wxml,actions.js} 和 pages/records/{mistakes.js,mistake-detail.wxml} 两个原宿主及 tests/frontend/{education-mistakes,mistake-notebook,ai-mistake-check}.test.js。07 单详情及批次沿原路径。05、家庭、档案、旧 API、媒体及数据库仅读。10 仅原 A 装配及实际守卫，01/04 限原只读服务，00 限原 A DTO 和合同样例。UI 若影响原可见设计仍须具名 DREV/FEC。无共享 records/index.* 改动。

- A03 家长甲占 X 而乙可写 Y，反转身份和 G 顺序。同一四钟未改，乙 X 两位 false、Y 按真实资格、批次取消 false；即使甲为发起人也先处理自己的收据。释放后刷新，非发起人不得整批取消。viewer 隐藏编辑 G 的 404 不泄稿版、所有角色无根及身份泄漏。弹窗期间另人抢占、重载后换版、确认与取消竞争，原锁写拒绝不复写。1/400/401 个原始行、长段已结束后才出现 pending、单 G 超限与整批超限独立。双库真实 SELECT、计划、回表、字节和原容量矩阵。
- A04 真 readSaved→detail 及 records 两宿主，actOnAttempt 开关×手填资格×另学资格正交。关闭逐次时保留活跃可写混合题追加，满足原资格的另一学习能读且仅明确确认后提交；只开逐次不使不合资格的另学可用。viewer、冷启动角色未知、冻结、失权、成员/孩子切换、题版和 aid 错、concept 重复或不全、旧请求晚归、纯旧服务、当前/历史互换。直接调用 handler、弹窗返回、错误重试均测，不只验证模板。无逐行请求、隐式学习或重复写。原六主题和双原生视口验收仍需执行。

[输入](baseline-ha2.sha256) 首验 96/96，复核 93/96，FEAT-017、BHV 和 platform/database.py 漂移。静态 DRAFT，测试点、原生、双库和独立实施评审均未执行。
