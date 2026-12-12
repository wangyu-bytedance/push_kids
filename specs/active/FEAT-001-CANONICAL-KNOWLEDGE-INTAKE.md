# FEAT-001 / FEAT-014 — 规范知识身份、教材匹配、保存与去重

- Status: VERIFYING
- Risk: R3（第三方内容/网络信任边界及儿童材料处理；Schema/身份兼容部分为 R2）。
- Spec revision: CANONICAL-KNOWLEDGE-SPEC-01
- 后续产品决定（2026-12-12）见[教材按需匹配与 AI 补充](FEAT-001-TEXTBOOK-MCP-KNOWLEDGE.md)。决策 ④、⑤ 取消预录覆盖门槛。外部教材不可用或无适用结果时允许生成建议，首次新增由家长确认。下文 §1–5 的登记要求和缺项行为记录本版已批准范围，原有粒度、直接证据、身份防重和历史保护继续适用。新能力已按后续批准修订接入本地服务，默认关闭。
- Architecture revision: LEARNING-IDENTITY-ARCH-01；[ADR](../../docs/architecture/decisions/ADR-20261212-LEARNING-IDENTITY-AND-INTAKE.md)。
- Created / Last updated: 2026-12-12。
- Spec owner / Implementer / Feature merge owner: 主会话；Reviewer: 独立 critical_reviewer；Verifier: 工程验证者与产品负责人。
- User confirmation / Additional R3 approval: APPROVED。用户于 2026-12-12 指示“落地另外一个session中的1，2，4”，对应 CANONICAL-KNOWLEDGE-SPEC-01 及 LEARNING-IDENTITY-ARCH-01 的学习部分。不含第 3 项错题集、未批视觉稿或发布。
- Target release: 待验证；依赖另一会话 MCP 公共契约的匹配交付，不接管其实现。
- Affected Features / baselines: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md) FEAT-ENG-20261211-UNUSED-CODE-01 / FEAT-STATE-20261207-REUSE-DETAILS-02；[FEAT-005](../../docs/domain/features/FEAT-005-multi-child-profiles.md)；[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md) FEAT-014-CURRENT-20261207-REUSE-DETAILS-02；清理接入 [FEAT-006](../../docs/domain/features/FEAT-006-data-cleanup-and-family-reset.md)。
- Plan: [六项顺序与未决决策](../PRODUCT-REFACTOR-20261212.md)。本文件拥有规范身份/归并合同，其他五份只消费，不各写一套。

## Frontend Design Impact and Repository-native Approval

- Frontend impact / engineering impact: yes / yes。新增按孩子按科目的教材选择、匹配状态和歧义处理；不是只改 AI 文案。
- UI: [UI-001](../../docs/design/frontend/ui/UI-001-parent-miniapp.md) 的设置/记录/草稿处理；新 UI-ID 不单独分配。
- Approved baseline: FDB-20261107-05；FEC-20261107-AGENT-DEVICE-MATRIX-03；当前六主题、共享主题 tokens 和学习照片裁剪继续适用。
- Design Revision: [DREV-20261212-CANONICAL-KNOWLEDGE-01](../../docs/design/frontend/snapshots/UI-001/DREV-20261212-CANONICAL-KNOWLEDGE-01/APPROVAL.md)；[源稿](../../docs/design/frontend/prototypes/DREV-20261212-CANONICAL-KNOWLEDGE-01/index.html)。
- Source / SHA-256 / exports: [设计证据](../evidence/EVD-20261212-INTAKE-DESIGNS-01.md)。用户于 2026-12-12 明确“批准这三份设计，按稿实施”。保留既有底栏，未授权错题业务。
- Required exports: 六主题 × 390×844/430×932 × 教材未配置/配置与换版/唯一匹配/无匹配/多候选/来源失败/人工补充/只读/长文案/保存冲突。完整状态枚举由 DREV manifest 冻结。
- Quality: form/state、focus/读屏/对比度、混合客户端、媒体隐私、AI 状态、性能/有界读取、版本观测。预算引用 FEC 的 Performance and resource budgets 节和 FEC-PERF-READ-001～004：源码包≤1,500,000 bytes、主题 payload≤32,000 bytes、偏好≤256 bytes；无新运行时 UI 框架。
- Approved Spec / DREV / engineering deviations: APPROVED / APPROVED / none。UI current-state merge owner 为主会话；原生、设备及工程证据见本次验证索引。
- External design dependency: none。

## 0. 问题、意图和价值

同一概念会因数字、材料、标题、课本或字词分组变化形成多份知识/复习；模型输出名称不能作为稳定身份。目标是让每个孩子同一学科的同一规范学习目标只有一个 KnowledgeItem 和一个 ReviewItem，材料、已涉及考点、真实发生时间可以多次追加。教材/课标用于定位，不能把整课全部目标标成已学。

## 1. 事实、决定与待批条款

事实：persistence/models.py 的 KnowledgeItem 当前以 family/child/subject/normalized_name/category 唯一，ReviewItem 已有 knowledge_item_id 唯一约束；KnowledgeOccurrence 连接学习记录。knowledge/review_models.py 的材料已存 rules_json/exam_points_json，但缺少本方案的规范考点身份合同。现有教材校准主要提供出处说明，不是孩子长期教材配置或受控规范目录。

[旧归并方案](FEAT-001-REVIEW-BY-KNOWLEDGE.md)与[数学方法草案](BUG-20261130-EVIDENCED-MATH-METHOD-IDENTITY.md)未获本方案实施批准。旧方案保留为来源，批准本文件时同范围以本 revision 为准，回归案例必须继承，不能同时实现两个裁决者。

本修订已批准的选择：模型只提取证据、对象和目录查询线索；服务端裁决身份；缺项补充须家长确认并保存在家庭私有目录；特殊粒度采用 §4；旧数据惰性关联、不批量清除/归零。首批仅使用有明确证据的登记内容，教材版本覆盖和外部源启用另验，不自动声明教材覆盖。

## 2. 入口与用户交互

### 2.1 配置教材

~~~text
设置 → 当前孩子 → 在学科目 → 数学
教材：[版本/出版社] [出版修订或起始体系] [年级] [上册/下册]
生效范围：[本学期]                         [保存]
~~~

1. 每科独立配置。英语区分起始年级；不把三科共用一个版本。学前/非标准教材允许“未配置/其他”，手动录入仍可用。
2. 学科/年级从正式孩子档案预填，册次不按当前月份猜。年份、修订和课程体系由可用目录条目显式选择；只读查看不写入。
3. 保存带配置 revision；取消零写入。换版只影响后续提交，已处理材料保存原快照；历史补录允许覆盖本批教材上下文，不能悄悄改长期设置。
4. 没有精确版本时显示“暂无此版本”，允许保留原设置或明确选“其他教材”；不能自动选最相近版本。
5. 配置缺失时不反复强制弹窗；上传页给一次就近补充入口。能唯一匹配的对象类仍可按已登记对象识别，不能伪称教材匹配。

### 2.2 上传后的匹配与待处理

记录页选材料 → 系统显示“识别内容 / 匹配知识点 / 保存结果”，阶段来自服务端状态，不显示假百分比。唯一匹配列“归入已有知识点”或“新增知识点”，可点开查看知识点、实际考点与原始依据。

| 状态 | 页面展示与操作 | 保存效果 |
|---|---|---|
| 唯一已登记匹配 | 稳定知识标题、实际考点、教材出处（仅已核验时） | 由当前保存模式提交；自动模式见 Spec 2 |
| 多个合法候选 | 原图片段 + 候选区别；“选择归属 / 补充教材 / 暂存” | 不选第一项；未决片段不入正式学习 |
| 外部源失败/不覆盖 | “教材信息暂不可用/暂无该版本”；重试或手动选择已登记知识 | 不当成目录缺失，不新建概念 |
| 确认目录无项 | 展示查过的范围和本地补充表单，名称/类型/规则/证据；“添加并使用” | 明确同意后建私有定义并重查唯一性 |
| 内容不可辨认 | 定位原图与缺失信息；补图/文字说明/人工录入 | 保留待处理，不补造知识点 |
| 历史有多份疑似相同进度 | 展示候选原记录/已安排状态；“选择沿用 / 暂存” | 不静默建第三份，不合并旧进度 |

“修改显示名称”只改展示；改变对象、句框、题型或学科必须重新解析身份。取消选择保留材料，切孩子/家庭废弃当前候选响应。已明确保存的片段不因剩余待处理而再次提交。只有自动保存 Spec 生效后才取消成功项逐条确认。

## 3. 详细识别与匹配流程

~~~mermaid
flowchart TD
  U[上传照片或文字] --> E[校验家庭孩子权限与材料]
  E --> F[逐图分片并保留来源位置]
  F --> T[Skill提取任务意图 对象 实际规则]
  T --> C[服务端读取本批教材快照和受控目录]
  C --> M[必要时消费已批准MCP公共查询]
  M --> V[校验来源 层级 版本 课次及覆盖]
  V --> R[精确键和受控别名解析]
  R --> H[同孩子既有规范身份及旧候选查询]
  H --> D{唯一且证据充分}
  D -->|是| P[生成有签名版本的匹配计划]
  D -->|否| Q[待处理或确认私有补充]
  Q --> R
  P --> S[事务重验 去重并保存]
~~~

1. **冻结输入。**接收提交时冻结 actor、family、child、input_kind、occurred_at、教材配置 revision 和明确输入清单；输入有 hash/版本，补传形成新 input_revision，旧 attempt 结果失效。媒体按服务端已验证字节和存储归属计算指纹，不能信任客户端 hash。
2. **保留材料证据。**按页、题号、小问、笔记块分片；建立稳定片段 ID、图序和规范化坐标。跨页题先关联；重叠图不重复计发生，但独立证据可追加。同一片段可支持两个真实独立目标。
3. **识别事实而非规范标题。**运行仓库内 identify Skill：提取 subject、task_intent、target_kind、具体对象、observed_rule_candidates、source_fragment_ids、uncertainties。不能根据故事背景或中间计算扩展学习目标。模型输出的 topic 仅是展示候选，不进入唯一键。
4. **确定教材上下文。**先用本批明确选定/覆盖值，再用版本化长期配置；材料与配置冲突则待处理。年级不能覆盖实际材料中的跨年级内容。version/volume/unit 缺失保持空，并降低匹配等级；课标学段不是精确年级。
5. **建立有界候选。**先查本地已审核目录及映射，再通过另一会话批准的 MCP 客户端读取允许的公开字段。只发学科、教材/课次与通用概念，不发孩子信息、作答、图片或私有补充正文。目录检索与模型识别分离，模型不能自行决定工具、租户或 SQL。
6. **验证外部来源。**工具成功不等于匹配。核验学科、课程体系、教材修订、年级/册次、单元/课次和正文支持。通用课标只作 reference；不把大课标 ID 直接当细粒度知识 ID。当前 MCP 合同仅支持通用参考时，本步骤不能生成“教材已匹配”。
7. **规范身份解析。**按 §4 的确定性对象键、已登记概念 ID、受控别名/等价映射匹配。MCP 返回多个相似候选时，LLM 可解释差别，不能以置信度最高、embedding 距离或首条结果替代身份裁决。不存在可执行唯一规则就待处理。
8. **核对实际考点。**将直接证据对应到该概念下已登记的 exam_point_key。学过范围必须由材料支持；通用知识卡里未出现的规则不写入 observed scope。未知规则只能成为待确认补充，不把自由文本 hash 当稳定考点。
9. **查既有身份。**按 family/child/subject/identity_key 精确查询；未命中才读有界旧别名候选。旧名称相似只能提示，不自动继承；只有唯一且已确认映射可接管原 ID/ReviewItem。多进度冲突不猜测。
10. **构建匹配计划。**保存 server-owned resolution_id、input_revision、catalog_revision、context_revision、target_identity、exam_point_keys、source_fragment_ids、new/reuse/unresolved、证据和有效期限；传输只给可选择候选 ID。客户端提交的名称或知识 ID 不能替换服务端计划。
11. **提交前重验。**外部网络与 LLM 全部在事务外；按 §6 锁序重查权限、当前输入、候选归属及目录状态。输入变了返回 revision_conflict；已有同身份记录改为复用。
12. **返回真实收据。**返回新建/复用知识、追加发生、去重片段、待处理数量及 commit_id。任务成功不是正式保存成功，前端以 commit receipt 为准。

单批沿用≤9图、文本≤512KiB；每个分析批≤20规范目标（汉字等拆分后也计入），候选每目标≤20。超过20的对象按源顺序分为可续接的处理页，记录全部剩余位置/数量，不截断后宣称整批完成，不因此突破原 Job 调用/时限预算。续接需家长点击“继续处理剩余内容”，已保存页幂等不重写。批内跨页目标合并由持久化账本完成。

## 4. 粒度、规范键与反例

知识身份不包含用户标题、数字例子、页码、日期、图片、学生答案、模型版本、目录导入批次。概念代码不能由模型生成；名称可变，identity_key 不随改名变化。目录版本作为追溯元数据，不直接参与学习身份；教材换版只有经审核等价映射才能共享概念，没有等价依据时待核，不能凭同名跨版合并。

| 类型 | 已批准的身份粒度 | 考点/实际范围 | 禁止错误合并或拆分 |
|---|---|---|---|
| 汉字 | 具体单字对象的已登记 ID；unicode NFC，保留简繁差异，未经登记不强转 | 认读/书写/听写等已涉及任务，读音和书写规则按已登记考点 | 清/晴/情各自保留；“清晴”分组不是新身份；重复单字仅补范围 |
| 单词 | 已登记词条及必要义项；大小写仅在该词典条目明确等价时折叠 | 发音/词义/拼写等；词形变化若实际练语法则归相应语法概念 | apple 与 apples 不能简单删 s；Apple 专名不能强合 apple；未知义项不猜 |
| 英语句式 | 已登记句框 ID，包含语用意图、句法结构及有类型的槽位 | 陈述/疑问/否定及材料支持的具体运用 | I can swim / I can run 共用 I can + 动作；Can I… 与 Can you… 不因词相似合并 |
| 数学题型 | 已登记数量关系/方法 ID，范围条件不同用考点或独立概念的受控定义 | 适用条件、已学数域、方法及变式 | 鸡兔换动物不新建；追及/相遇不同；6/7分合复用数的分合，位值分解独立 |
| 其他知识 | 已审核目录中可独立教学/复习的概念 ID | 材料支持的规则子集 | 课文名/单元场景不是自动知识身份；古诗等明确记忆对象保留作品身份 |

“单字一个身份”会改变旧 Skill 按一组字命名的粒度，属于本修订已批准变更；UI 可合组展示，正式身份仍独立。不得把分组名写回唯一键。数量多时按预算轮换，不强迫当天复习全部对象。

跨教材公共概念由 knowledge 的目录映射维护固定 ID；版本映射记录 source/version/validity/reviewer。私有概念只可见同家庭；同家庭不同孩子复用定义，不共享已学范围和进度。禁止自动从一个家庭推广到公共目录。

## 5. 数据模型与所有权（0032 本地增量）

| 数据 | Owner / 身份约束 | 保存内容 |
|---|---|---|
| ChildCurriculumPreference | children；family/child/subject/course_system/effective_term 唯一，revision 乐观锁 | 教材 source ID、版次/起始体系、年级、册次；既有历史输入保留快照 |
| ConceptDefinition | knowledge；非空 scope_key + namespace + concept_code 唯一 | scope_key=public 或 family:<服务端家庭ID>；类型、显示名、规范对象属性、审核状态 |
| ConceptAlias / CurriculumMapping | knowledge；scope/source/source_revision/external_key/mapping_slot 唯一；每映射项一个明确目标 | 一课多概念用不同受控slot，保存完整映射集合；同一别名可有多个候选但不能被登记为自动唯一别名 |
| ExamPointDefinition | knowledge；concept_id + point_code 唯一 | 规则适用条件与版本；文本修订不自动建新考点，语义改变需新代码 |
| KnowledgeItem.identity_key | knowledge；family/child/subject/identity_key 唯一且非空 | 指向规范定义；复用既有 KnowledgeItem，不另造概念进度表 |
| KnowledgeObservedPoint / evidence link | knowledge；knowledge_id/point_id 唯一；occurrence/point/fragment 唯一 | 此孩子真正涉及的考点集合及每次材料证据 |
| Resolution / input ledger | agent_processing；submission/input_revision/fragment/target slot 唯一 | 规范匹配计划、已处理/未决/已提交账本；不持久化原始模型包 |
| LearningCommitReceipt | learning；family/child/submission/input_revision/segment_commit_key 唯一 | payload digest、result IDs、保存模式/操作者、幂等结果 |

所有租户数据 family_id 非空，含孩子的数据均校验 child 属于 family；公共定义不含孩子正文。唯一键使用非空 scope/identity 字段，避免 MySQL 5.7 的 NULL 唯一语义漏防重。哈希索引使用固定编码和足够长度；哈希命中须复核规范输入，不能只凭碰撞当等价。

私有补充也必须防重：服务器按scope/subject/target_kind/structured_identity生成非空definition_signature，并建立唯一约束。汉字用确切字符，单词用已核验词条/义项，句式用登记句框结构，数学用确认的关系/方法代码；展示名不参与签名。两个家长并发添加同对象返回同定义；缺少结构化身份的自由描述只能保存为未决候选，不分配一个随机概念码后直接入正式库。通用概念首次定义需明确“独立于哪些已有概念”的人工边界及受控代码；名称近似候选进入人工核对，不声称系统能强证明所有自然语言同义。重复私有定义的审核合并另批，不静默迁移已存进度。

既有ReviewMaterial/ReviewQuestion中的exam_point_id保留，通过明确LegacyExamPointLink映射到新PointDefinition；没有审核映射的旧考点可只读显示为历史材料，不自动变成已确认范围。现有题目外键/抽样记录和source_key不能批量重生成。

### 5.1 六层防重

| 层 | 服务端唯一依据 | 重复结果 | 不应去重的情况 |
|---|---|---|---|
| 请求 | scope + route + idempotency_key，绑定规范 payload digest | 相同 payload 回放；不同 payload 为409 | 新的明确操作可用新 key |
| 上传材料 | 服务端验证字节 SHA-256 + scope + input_kind + occurred_on + 批上下文语义摘要 | 同日完全相同且同上下文的再次提交返回已有收据/待处理状态 | 不同孩子/日期/模式；新日期的真实再次学习 |
| 片段 | submission/input_revision/fragment_key；同媒体与明确同位置去重 | 同片段同目标不二次发生；多目标允许独立关联 | 内容相同但不同题号/真实练习保留 |
| 知识身份 | family/child/subject/identity_key | 复用 KnowledgeItem | 独立概念、对象或学科 |
| 实际考点和发生 | knowledge/point 唯一；learning_record/knowledge 唯一；commit/subject 唯一 | 范围取并集，证据按来源追加，重试不再建 occurrence | 同知识不同日期或明确新的学习事件追加真实发生 |
| 复习与备题 | 复用既有 uq_review_knowledge；outbox 用 receipt + knowledge + event_kind 唯一 | 一个知识一份进度，提交重放不重复排期/备题 | 新考点需要备题可追加版本任务，不重置进度 |

材料去重摘要包含服务端排序后的图 hash、规范文字、发生日期、输入类型和教材/任务上下文；**不包含 attempt/model/catalog revision**。纠正模型、升级目录或重试不会制造一个新的学习事件。相同素材不同上下文如“这次是听写”允许新任务；提供显式“记录另一次学习”并生成 audited event_nonce，不能靠换请求 key 绕过去重。

近似图片、裁剪/旋转、OCR相似只提示疑似重复，不硬合并。完整题面相同仍可能是不同孩子/日期/真实作答；不能全局按题干删记录。exact 去重不得把失败/未处理任务伪报为已保存：返回既有真实状态，可继续或重试。

## 6. 保存事务、并发与恢复

~~~mermaid
sequenceDiagram
  participant A as 分析任务
  participant K as knowledge解析合同
  participant L as learning提交
  participant P as planning
  participant DB as 数据库
  A->>K: 证据与教材快照
  K-->>A: 唯一匹配计划或待处理
  A->>L: resolution及input_revision
  L->>DB: Family→Child→Job→Submission锁及重验
  L->>DB: 查提交收据及唯一键
  L->>K: 锁内重验并复用或创建身份/范围
  L->>P: 新学习首次安排；不伪造反馈
  L->>DB: 正式记录+来源+收据+备题outbox同事务
  DB-->>L: COMMIT
  L-->>A: 收据；事务后消费备题
~~~

- learning 拥有学习提交边界，knowledge 只在调用方事务里写自己的身份/范围，planning 写自己的进度，均不自行 commit。数据库/远程 I/O 不在同一事务中。另一会话 MCP adapter 的连接/超时/清理合同不在这里重写。
- 使用既有 Family → Child → Job → Submission 锁序，之后按稳定 ID 排 knowledge/review 锁；有外部调用的分析期不持锁。配置更新使用 Child 锁/revision，避免反向依赖。
- 同 child 提交通过 Child 锁串行重验；数据库唯一约束仍兜底。唯一键冲突在 SAVEPOINT 后只对对应约束重读，禁止宽泛吞 IntegrityError。最终权限/输入 revision 不符整事务回滚。
- 同时发生的“自动保存”和“人工处理保存”必须调用同一提交入口，只能有一个有效 receipt；迟到任务不得覆盖父母编辑。Job lease/attempt、input revision、取消及 deletion freeze 全部重验。
- 单次 segment 保存是原子的：身份、学习记录/发生、考点证据、复习、receipt、outbox 任一失败全部回滚。整批允许多个 segment，仅把已提交 segment 标为成功，剩余明确待处理/待续接。
- 新学习复用旧知识时不自动视为已完成复习；现有 today/history 匹配反馈需人工明确动作，否则不写 ReviewFeedback、不改变 review_count。日期由 planning 确定；历史回填只安排当前检查。
- 后续纠正不覆盖原证据/学习时间，保留修订记录。若导致换身份，需显式更正计划并重新核验进度，不能直接改外键。撤销和依赖冲突由 Spec 2 定义。
- 学习保存已提交但备题失败：保存成功不回滚，outbox 有限重试并显示材料准备失败；再次开页不能重复排队。重试不得增加正式记录。

### 状态机

~~~mermaid
stateDiagram-v2
  [*] --> Extracting
  Extracting --> Resolving
  Resolving --> Ready: 唯一规范身份
  Resolving --> NeedsInput: 歧义或缺项
  NeedsInput --> Resolving: 家长补充
  Ready --> Committing
  Committing --> Saved: 事务提交收据
  Committing --> Ready: 可重试数据库失败
  Committing --> NeedsInput: revision或历史身份冲突
  Extracting --> Failed
  Resolving --> Failed
  Failed --> Extracting: 显式重试新attempt
  Ready --> Cancelled: 取消或输入失效
~~~

## 7. 接口、错误和预算

拟增 GET/PUT /api/v1/children/{child_id}/curriculum-preferences：按科目读写，PUT 带 expected_revision 与幂等键；省略不改、null 仅用于显式清除可空字段、[]不代表删除全部配置。写只允许 editor/manager，viewer只读。

拟增 POST /api/v1/submissions/{submission_id}/knowledge-resolutions：提交服务器候选 ID/补充对象/expected_input_revision，不收客户端 family_id、目录 SQL 或自由指定正式 identity。候选过期/不匹配409；无权限403；跨家庭资源404；输入422；来源超时转待核，不报保存成功。私有概念创建为显式命令而非 GET 副作用。

所有候选/考点读20/最大50分页，单任务逻辑目标≤20、每目标候选≤20，考点证据分页；返回 next_cursor、准确范围总数和遗漏/未决计数。新增JSON读取单响应≤256KiB（不含独立私有图片下载），摘要字段/每片段摘录各≤300字符；沿原最终提案≤64KiB，不把全教材装入提案。预算超限分页或明确需要拆分，不能截断后冒充完整。不得全量下载家庭历史或整套教材再客户端匹配。SQL 每页 O(1) 查询，租户首列索引；数据库聚合统计；目标 EXPLAIN 无范围外扫描，5万学习/1万知识规模验证。MCP 工具/调用/总 deadline 沿其已批准合同，不额外叠加重试。

## 8. 架构、替换与取舍

~~~mermaid
flowchart LR
  UI[设置和上传交互] --> Children[children教材配置]
  UI --> Learning[learning统一提交]
  Agent[agent_processing提取与编排] --> Knowledge[knowledge目录与身份]
  Agent --> MCP[已有MCP公开检索适配器]
  Learning --> Children
  Learning --> Knowledge
  Learning --> Planning[planning纯排期政策与进度服务]
  Knowledge --> DB[知识持久化]
~~~

knowledge 不导入 agent_processing/learning 服务或 children 的业务实现；它接收已授权 scope/context DTO。需要从来源回看材料时，由上层编排 media 合同，不反向依赖。公共目录和家庭私有定义同 owner，不能新增 common registry。上图Agent→Learning是运行时委派，不是Python import；现有learning已依赖agent_processing，必须用ADR中的bootstrap注入完成sink，禁止worker反向import learning形成环。

推荐登记式身份＋数据库唯一性；自由标题/LLM相似度最省初期工作但无法强防重；仅外部课标 ID 太粗；只用完整教材课次会让同概念跨教材重复。采用受控映射维护成本较高，换来可解释、可重放的身份。open：版本化受控概念/考点数据导入，须 source校验、兼容、审计、隔离、资源上限和契约测试；closed：租户身份、自动等价合并、确定性排期；deferred：向公共目录在线发布私有内容、模糊自动合并。

### 文件变更与职责

| 路径 | 动作与原因 |
|---|---|
| apps/api/src/push_kids/knowledge/identity.py、catalog_contracts.py、catalog_repository.py、observed_points.py | 拟新增：唯一解析、目录契约、有界读取、实际考点；有清楚 owner，不写通用 utils |
| apps/api/src/push_kids/children/curriculum_preferences.py | 拟新增：版本化教材偏好；配套 children schema/router/service 按现有文件落点修改 |
| apps/api/src/push_kids/agent_processing/pipeline.py、stage_contracts.py、review_material_skills/push-kids-identify-knowledge/SKILL.md、push-kids-match-knowledge/SKILL.md | 修改：事实提取与服务器身份分离，移除模型裁决正式身份的被替代分支 |
| apps/api/src/push_kids/learning/service.py、curriculum.py、schemas.py | 修改：消费规范计划、原事务接管；不增加平行保存服务 |
| apps/api/src/push_kids/persistence/models.py、knowledge/review_models.py、migrations/versions/（revision待锁定单head后分配） | 增量字段/表/索引；既有身份约束转换与兼容 |
| apps/miniprogram/pages/settings/、pages/records/、pages/submission/、utils/api.js | 修改：教材选择与待处理，API仍唯一网络边界 |
| tests/unit/test_knowledge_identity.py、tests/integration/test_canonical_knowledge_intake.py、test_canonical_knowledge_mysql.py、tests/frontend/canonical-knowledge.test.js | 拟新增：行为及并发/迁移/交互测试，不复制实现 |

bootstrap 装配与 tools/check_architecture.py 的允许边按批准DAG最小修改。实现前验证上述拟新增名无并发冲突；已有文件存在则修改原权威文件。MCP会话拥有的文件不在本任务写入清单内。

## 9. 兼容、迁移、发布和回滚

先增量新增 nullable identity 字段/表与兼容读代码；所有旧 KnowledgeItem 按有界批次赋唯一 legacy:<原id>，不语义合并；检验全部非空后建立 tenant-leading 新唯一约束。旧 normalized_name/category 唯一约束只在兼容后端已接管所有写入口、旧 Worker 已停止/替换的受控窗口移除；不能让旧版本继续按名称写入。两阶段迁移编号、停写条件、升级/回退验证进入实施版 EVD。

旧同名不同概念由规范 identity 区分；不能追加随机尾缀满足旧约束。旧接口由新后端适配为同一规范提交命令。原客户端可以继续读；无规范计划的旧确认允许人工待核处理，不让旧协议绕过新身份规则。

多份旧进度/别名冲突只标待核，不批量合并、删除、迁移反馈或重排日期；另行批准专项才可处理。回退到兼容新 Schema 的后端、关闭新自动模式，不删除新增事实；已经写入新规范身份后不直接 downgrade 到仅按名称写入的旧代码。

发布跟随 docs/deploy/README.md；独立R3评审、SQLite与真实MySQL5.7迁移/并发、内容集与DREV门禁通过后才能启用。MCP覆盖/使用条件未满足时只验证本地目录，不能声称全版本已支持。

## 10. 验收与 required test points

| TP / AC | 可失败的验收 | 层级与拟命令/环境 |
|---|---|---|
| K01 | 同批/跨批6、7分合复用同知识/进度；位值、加减独立 | unit；uv run pytest tests/unit/test_knowledge_identity.py -q |
| K02 | 清/晴/情拆分且重复清复用；apple/专名/义项和句框、追及/相遇边界 | 同上，固定正反例和来源片段 |
| K03 | 换标题/模型/重试/目录刷新不新建；同材料不同日期保留真实发生 | integration；uv run pytest tests/integration/test_canonical_knowledge_intake.py -q |
| K04 | 同时两任务/人工与worker提交只有一份身份、发生、receipt、outbox；不同payload复用key409 | 同上 + SQLite文件库 / MySQL5.7真实事务 |
| K05 | 在每个写步骤注入失败均无半写；提交后断网/崩溃回放同收据；取消/租约失效不迟到写 | integration / worker真实装配 |
| K06 | 假MCP教材声明、错版本/课次/学段、空结果/超时不造身份；私有补充不跨家庭 | contract；复用MCP已批准适配器fixture，真实内容集单列 |
| K07 | 配置冲突、补传、家长改名/换科后旧计划失效；缺配置手动路径可用 | integration + npm test |
| K08 | 从旧Schema升级，无空identity/重复键，无历史进度或计数静默丢失；混合客户端不能绕过 | migration；uv run pytest tests/integration/test_canonical_knowledge_mysql.py -q；MySQL5.7 |
| K09 | 候选/考点/历史5万规模，分页稳定/查询O(1)/tenant-leading EXPLAIN；实际响应预算达标 | integration / scale，记录查询数/字节/耗时 |
| K10 | 六主题两档所有§2状态、长字词、键盘/读屏/只读/家庭切换；节点与截图齐套 | frontend + DevTools原生/代表真机；不得只跑HTML |
| K11 | 报表新增知识数只增真正新知识；范围扩充不增知识数；无自动ReviewFeedback | 既有 tests/integration/test_activities_and_reports.py + 新定向case |
| K12 | 架构无环、文档/Schema/隐私删除链闭合 | uv run python tools/check_architecture.py；设计/小程序validator及R3 Review |

实际结果见本次验证索引。首批内容验收至少含四特殊类型、通用知识、错配版本、重复/跨日、复杂多图，逐目标核对，不以HTTP200替代内容正确。

## 11. 实施顺序、验证与闭合

1. 批准本Spec/ADR/交互粒度及首批覆盖；建立最小目录fixture，先让身份正反例产生诚实 Red，测旧行为 Baseline。
2. 增量兼容迁移 → 原服务解析/保存接管 → 并发/崩溃/回退；确认唯一写入者后移除旧模型身份分支。
3. 教材/待处理交互在 DREV批准后实现，定向测试及六主题原生，补真实MySQL/内容验收；独立 critical_reviewer 对固定提交或内容哈希快照评审。
4. 合并 FEAT-001/005/006/014、BHV-003/004/005/014/015/019/022/033及教材行为、Architecture、UI-001、测试/发布文档；替换冲突正文，不提前修改现行家长确认规则。

本地实现与回归见[联调证据](../evidence/EVD-20261212-INTAKE-01.md)。[固定版本 05](../evidence/design-intake-20261212/implementation-05.json) 已通过[独立复评](../evidence/design-intake-20261212/REVIEW-04.md)，四项发现均已修复。批准的 DREV-01 已登记。当前 VERIFYING / active。云端两端均未交付，真实内容、平台和人工验收按实测记录，交付后再归档。

## 12. 修订记录

| 日期 | revision | 变化 | 批准 |
|---|---|---|---|
| 2026-12-12 | CANONICAL-KNOWLEDGE-SPEC-01 | 六项拆分首项；详细识别、交互、六层防重、原子保存与旧库兼容 | 用户 2026-12-12 批准实施，视觉另批 |
