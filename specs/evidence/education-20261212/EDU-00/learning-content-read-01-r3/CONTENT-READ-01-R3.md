# V · CONTENT-READ-01-R3 · 逐支持重建采纳的正文

Status: DRAFT · 2026-12-13 · 风险 R3 · ADR/PORT-CONTENT-READ-01-R3。批准人、消息、日期待填。仅替换 [V2](../learning-content-read-01-r2/CONTENT-READ-01-R2.md) 的 O 签发与验真、G 已采纳、L 教育事件、裸读正式分支和对应成本。沿用[精确原稿](../learning-content-read-01-r2/ORIGINAL-LOCATOR.md)、[V1](../learning-history-actions-01/CONTENT-READ-01.md) 未变部分。无新路由、响应字段、ER、权限或 UI。H/A 独立，不靠其开关或证据放行。见 [R2 评审](../../REVIEW-EDU-CONTENT-READ-DESIGN-R2.md)、[§8 前提反证](PREMISE.md)。

## 1. 统一裁决

在原请求身份之前开启的同一只读快照内，04 对每一条要投影或准许读取的正式边 E 构造 `AcceptedContent(O,E,support_id,T,C,V)`，仅同次请求域内使用。S 为家庭与孩子，B 为原提交，I 为材料输入，R 为提交输入版，P 为聚合提案版，G 为 accepted 聚合，T 为该支持真实目标，C、V 为推得的正文和正文版。任何一步缺失、类型、大小、精确字节、作用域、归属或状态不合即不出证。已选存活关系发现错挂按 V2 数据损坏整次拒绝，404 无正文、无键、无计数和游标，不以同户其它合法 C 洗掉错误。正常失效仍按 V2 分流。不得先签键再等第二次 GET 把关。

1. 保留原 occurrence_sources 的唯一有效发生、正式记录、知识、commit、accepted 保存行、B、原科目、semantic_key、身份及归档规则。把原 subject_scope 的同 S、kind、active 和名称核对，以及原 G 条件及同 S 的唯一 AggregateEdit 左联到该查询，保留行数探二、字节核验与 _checked_detail。不可用过滤 JOIN 抹掉重复或损坏的行。无题补录仍按原空页，绝无正式正文边授权。L 分支保留 V2 停用科目与归档列表例外。按 S+G 取真实成员最多 401 探溢，逐行比 P、唯一 T、成员数 1..400 与 summary.member_count，不能只查同 P 的子集掩盖错版。
2. 03 对每个 E 的 support_id 还原该支持的原目标 `(I,P,T,C0,V0)`。T 必在上一步成员中。核目标所在科目、B、R、支持物理题和原始版。01 继续按原 I 取每个 (sid,physical_question_row_id)，核原 B、输入版、题号和题源序，原边前缀和点码守卫不减。原输入可以已经结束，不能切到当前输入。04 逐项按第 2 节选唯一 C,V，**最后**要求 E 的 S、O、support_id、content_id 与裁决完全相符。请求正文时再比实参 C，并在交付前比 02 实际返回的 ID、版、类型与片。页内每边独立，不按同题或 C 折叠。
3. 新 content_keys_v1 仅从已核结果输出 E.id、C。旧七字段响应、顺序、游标域、上限与 03 原七元组内部函数均不扩形。旧页也先按同一服务验真，不将坏行跳过后补页。新视图与旧视图游标隔离。O/E、受限裸读中的每个存活正式候选及 G 的正式引用都重跑相同裁决。无跨请求缓存、无可重放凭证。编辑权限、原稿、正式历史各自独立。

## 2. 正文选择表

- **无编辑覆盖**。draft_revision=0 要求无 edit 行。有历史操作则要求唯一同 S、G、state=consumed、revision=summary.draft_revision>0、expected_input=R、expected_proposal=P。允许已恢复的空 patch 或经严格 DraftChange 解析的 split、merge、choose 等非正文操作，核原输入和提案版，非编辑 expected_content_revision 必空。exclude 未恢复、未知动作、孤立非零稿版、过期或冲突均拒。split 的派生子行可为 revision=1 且沿用母行的原 patch，不能拿母行 expected_draft_revision 当子行 CAS。对**每个**成员的每条支持取自己的 C0,V0。仅单成员时另要求摘要 C,V 相等。多成员摘要只投展示首项，不能拿它给另一成员授权，不以 target_id 最小值猜首项。选择特定 G 摘要时必须能在该 G 确切已采纳成员中找到同 C,V 的正式边。
- **消费过正文编辑**。仅真实成员数和摘要计数均为 1，唯一 edit 满足上述 consumed 条件且 patch 非空、严格 DraftChange.edit.action=edit。commit.save_mode=manual_confirm，原目标 Resolution 必为 needs_definition_confirmation、parent_manual 或 ai_personal、无原 canonical、无教材覆盖，原目标的科目、类型、考点和来源经复核。采纳后摘要必须 state=accepted、canonical_id 与 G.concept_id 一致且非空，摘要和 patch 的 name、goal、boundary、科目及种类相符。patch.expected_revision=R、expected_proposal_revision=P，0≤expected_draft_revision<edit.revision，差值为 1 或因排除恢复成对增加的奇数。patch.expected_content_revision 必为正且 ≥V0。取 C=summary.content_id，要求 C≠C0，V=summary.content_revision=patch.expected_content_revision+1。多次编辑不要求 V=V0+1。原稿即使另有合法读权也不能作为该正式边的 C。
- 02 对此唯一采纳 C 复用 read_complete_content，1..80 片、81 探溢、每片 ≤48 KiB，原摘要覆盖的有序 JSON 字节与实际片、ID、版、类型、模板、片数和重组全部核对。要求完整 stored == patch.edit.content，首片无 issue 且可编辑模板，observed_points 与原目标及 patch.focus 经 same_observed_points 核对。以原 source_ids、focus 及实际缺项元数据验证 content_parts，严格重建覆盖后的 TargetProposal 再按采纳时语义键核 G，不调用 create=True、现行教材或外部服务。已知名称或模板版本变更致无法还原时拒绝，不按当前相似文本猜测。相同 O 的所有边复用这一份已核正文。换成另一个同版同字 C，即使内容相同也过不了 accepted summary 的 ID。
- **可证明的边界**。T 持久化的是不可变 C0，不单存当年的数值 V0。以原 proposal 与行的同一 C0 定位不可变 ContentRevision 及首片，对比二者版次。二者冲突、旧行无原件、已知被覆写或缺失一律拒绝。历史 edit 只保存最后一次 patch 和接受摘要，不能从原稿倒推所有中间版本或独立证明多表被同时伪造后的旧值。没有可靠绑定的旧数据不返回该正文，不能回退到任意旧稿。此案不补数据或设新的永久授权记录。

## 3. 有界实现与归属

- 03 在 knowledge/education_targets.py 新增只读 `read_accepted_support(db:Session,family_id:str,child_id:str,*,support_ids:tuple[Id,...]) -> dict[Id,OriginalSupport]`，限 1..50 个唯一键。OriginalSupport 为冻结内部值，含原七项和 subject_id、P、C0、V0、batch_id、revision、kind、逻辑题键，及用于单成员编辑重核的原目标和解析结果。只由 04 已验 S 传入，无 ActorScope 导入。按真实支持和 T 的 PK 一次 JOIN，核原 _intact、Subject.kind、同 S、目标行和严格 proposal.target_id/subject_id/content_id 一致，Resolution 经 _check_pair，(sid,code,group) 在 _edges 内。02 同知识域 content_models 的 ContentRevision 和 ContentPart(part=1) 按 S+C0 唯一键联入，校验真实 ID、版、模板、类型、片数、首片与焦点，结果键集合精确相等。逐行限 proposal、resolution、首片各 ≤48 KiB，超额不向调用方投正文，重复 T 只解析一次，最坏原始三列 50×3×48 KiB，须计驱动缓冲及峰值。旧 read_occurrence_support 保持原轻投影和原单测，无新通用查询。
- 01 在 material_analysis/service.py 提供固定批量 `accepted_source_owners(db,actor,*,keys:tuple[(B,I,R,sid,physical_row_id),...])`，1..50 个唯一键，同一次按 sid 点查、精确核原 learning_history_sources 的全部条件及 B/I/R，按输入键返回 qid、reading_order、ordinal，核 qid 属该 T、题序与 03 相符。无媒体、原文、跨版重挂。04 在 learning/education_service.py 或 content_access.py 统一裁决，02 在 knowledge/ordered_collections.py 提取同一完整重组过程，内部同时保留已验请求片供 GET 使用，不重查、不把首片当作末片，原 read_complete_content 返回形状不变，10 固定装配和请求快照不变。只读服务沿原方向，不能从 04 直接查 01/02/03 私表。
- 来源页首屏上限 7、续页上限 **8 个业务 SELECT**。①正式链含 Subject、G、edit，②续页锚，③E 的 limit+1，④成员，⑤03 原件，⑥01 原题，⑦⑧仅单成员采纳编辑时 02 既有两次读取。原身份检查及事务单列，含 01 authorize_reader，不省略。普通成员不取全量正文，签发的是原键，正文 GET 仍验实际片。单次返回信封 ≤65536 B，按原规则缩页。无逐 E、逐 T、逐片查询。
- L 有教育事件时仍须验证该 **ListOccurrence** 真正的同一 O、知识及教材正文，不能借用旁边一次 occurrence。G 已采纳展示和此 L 只有 C 无 E 时，由 03 同域增加固定 `first_member_support(db,family_id,child_id,*,groups)`。每组传已核 I/P/subject_id 和 1..400 个确切 T 及原文 C 作为筛选，已消费编辑只传唯一 T 不按新 C 过滤。按 T 主键驱动，在这些成员中按 ordinal、T 选同 C 的首个原目标，再按该 T 的 reading_order、source_id、id 取确切首个支持，执行同一原件校验。L 仅允许真实教材已覆盖词条，要求所选目标能按 save_results._record_textbook_groups 复核该词条的教材、引文与单位或主题。若首个同 C 目标不满足，须在按 T 受限的同组查询中按 ordinal、T 找到首个满足全部条件的原目标，逐行流式检查上限 400 个原件，不按历史 C 扫描。无法重建绑定即拒。按 S+O+support_id 唯一键取实际 E 并完成同一裁决。保存端每个成员的全部支持都写入本 O，缺边视为损坏。纯旧列表不要求教育目标，保留 V2 的历史规则。G 的定向编辑正文在同一请求核完后只返所请求片。
- 详情延续 V2 的 L≤8、O≤10、G≤12、裸读≤12。L 定向把列表、成员、该成员首个 occurrence、正式知识记录联成定点一查，连同教育正式链、成员、03 指定成员支持、实际 E、01 及 02 两查合计 8。裸读最坏按每类最多两个固定候选，列表与正式候选分别先限 2 再联正式上下文。预算为 02 列表候选及当前成员选择 1，04 正式 E 候选 1，04 批量正式链 1、成员 1，03 精确 E 原件 1、L 成员支持 1，04 L 对应边 1，01 原题 1，02 请求正文 2，共 10。两 L 组共 ≤800 个 T，按组有界 UNION ALL，不展开 400×400。所有候选请求同一 C，消费编辑只重组一次。在无存活正式或列表依据时无需查 02 编辑正文及 L 的 E，改按 V2 的原稿候选、成员及原输入 3 查后取原稿 2 查，最坏 12。若已有存活正式关系引发原件冲突，不得转原稿。统计所有实际 SQL，不因跨域调用排除业务查询。双库计划、历史前缀、行数、字节、内存任一无法证明则不启用。

```mermaid
flowchart LR
  P[来源页或正文 GET] --> G[04 正式链与成员]
  G --> T[03 每条支持的原始目标及原版]
  T --> Q[01 原题]
  Q --> D{唯一已采纳编辑}
  D -->|是| X[04 摘要与 consumed patch 加 02 重组]
  D -->|否| R[各自原目标]
  X --> C[逐边对照实际 E]
  R --> C
  C --> Z[核对通过才返回]
```
同一只读快照依上图顺序执行，状态仅有无证、通过、拒绝，不改变原 V 状态机。

## 9. 证据和验收

继承 V2 §3 和 V1 §9，另列 03 tests/integration/test_education_textbook_resolution.py 和 01 tests/integration/test_material_analysis.py。无新写者。V07–09 在独立 SQLite、MySQL 5.7 和真实 HTTP 装配执行，均须保持旧七字段和旧 03 单测。
- V07 同一孩子，两个目标同一知识不同 C、相同或不同源、首目标非字典序最小。limit=1/2/50 重读与续页分别获得正确 E/C。只换 E.content_id 到另一成员、废弃、未决、同文同版另 ID，交换 C，伪造 I/P、首片 V0、proposal 的 C，各在 content_keys_v1、旧页、O/E、裸正式、已接受 G 与适用的 L 检查相应坏边时拒，错误不携键或文字。取消余量仍核原已采纳版本。另有独立有效原稿只按确切原稿入口读。
- V08 单成员无编辑、连续两次编辑、编辑后排除恢复、纯选择、split 子行、merge 后多成员。最终采纳编辑只认最后 C，旧稿和原稿不能冒用正式关系。逐个缺失或错换 consumed、patch、accepted summary、expected_input/proposal、正文版、内容、考点、末片和 digest，整次拒。多成员伪 edit、自动收据加 edit、无原件均拒。无编辑多成员逐条保留合法异文。原稿资格和当前编辑资格独立验证。
- V09 1/50 支持、1/400 成员、80 片、两个 L/两个 O 交叠、无命中再走原稿，原历史大规模矩阵与降权换片，计真实 SQL、查询计划、驱动峰值、响应和两角色。任何授权路径不得新增逐条查询、原文日志、外呼或写入。

[输入](baseline-v3.sha256) 96/96 首验，R2 原 89 项本次对照 82/89，05/07 Spec、FEAT-001/017、BHV、UI-001、错题集成测试漂移。96 项复核 95/96，10 Spec 另有变化。原稿保全。新增 DRAFT 仅做静态核读、路径和摘要检查，未实施、未执行上述 TP、未经用户批准或独立实现审查。
