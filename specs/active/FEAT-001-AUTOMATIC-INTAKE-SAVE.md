# FEAT-001 — 统一上传与识别完成后自动保存

- Status: VERIFYING
- Risk: R2；替代正式学习的确认边界，涉及任务、事务、API和客户端兼容；外部内容安全沿前置R3门禁。
- Spec revision: AUTO-INTAKE-SPEC-01
- 后续产品决定（2026-12-12）见[教材按需匹配与 AI 补充](FEAT-001-TEXTBOOK-MCP-KNOWLEDGE.md)。首次由 AI 补出的新知识点须家长确认，可编辑后保存。后续唯一等价时复用，按本批原授权保存。增量已在后端独立接入，原 A06 证据不覆盖新交互。
- 后续产品决定（2026-12-12）见[保留家长已编辑的草稿](FEAT-001-KEEP-EDITED-DRAFT.md)。重进应恢复家长修改，保留不产生正式学习、知识定义或复习。[两入口基线](../evidence/EVD-20261212-KEEP-EDITED-DRAFT-01.md)已复现丢失，增量后端已接入，前端待设计批准，不改变本版验收结果。
- Architecture revision: LEARNING-IDENTITY-ARCH-01；[ADR](../../docs/architecture/decisions/ADR-20261212-LEARNING-IDENTITY-AND-INTAKE.md)。
- Created / Last updated: 2026-12-12。
- Owner / Implementer / Feature merge owner: 主会话；Reviewer: 独立 reviewer；Verifier: 工程验证者和家长。
- User confirmation / Additional R2 approval: APPROVED。用户于 2026-12-12 指示“落地另外一个session中的1，2，4”，对应 AUTO-INTAKE-SPEC-01 及 LEARNING-IDENTITY-ARCH-01 的学习部分。不含第 3 项错题集、未批视觉稿或发布。
- Features / baselines: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md) FEAT-ENG-20261211-UNUSED-CODE-01及FEAT-STATE-20261207-REUSE-DETAILS-02；[FEAT-016](../../docs/domain/features/FEAT-016-learning-photo-crop.md) FEAT-STATE-20261130-LEARNING-PHOTO-CROP-03；清理消费FEAT-006。
- Dependencies: [规范知识身份 Spec 1](FEAT-001-CANONICAL-KNOWLEDGE-INTAKE.md)；[错题模式](FEAT-017-MISTAKE-NOTEBOOK.md)拥有错题业务写入。
- Target release: 前置验证后分批交付，本轮不发布。

## Frontend Design Impact and Repository-native Approval

- Frontend impact / engineering: yes / yes。记录页的两类输入、主按钮、处理收据、待处理及手动路径变化，UI-001及FEAT-016裁剪宿主。
- Baselines: FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03；原UI-001的0.1.23记录/裁剪交互为当前来源，不复用旧批准作为本方案批准。
- Design Revision: [DREV-20261212-AUTO-INTAKE-01](../../docs/design/frontend/snapshots/UI-001/DREV-20261212-AUTO-INTAKE-01/APPROVAL.md)；[源稿](../../docs/design/frontend/prototypes/DREV-20261212-AUTO-INTAKE-01/index.html)。
- Source / SHA-256 / exports: [设计证据](../evidence/EVD-20261212-INTAKE-DESIGNS-01.md)。用户于 2026-12-12 明确“批准这三份设计，按稿实施”。保留既有底栏，未授权错题业务。
- 六主题 × 390×844/430×932：照片/文字/人工、选图取消/裁剪、上传失败、识别中、匹配中、保存中、已保存、部分保存、待补充、重试、只读、键盘、切后台恢复、长文案。
- State/form/a11y/media/privacy/async race/性能/可观测；FEC-PERF-READ-001～004和1,500,000-byte包预算、32,000-byte主题payload保持。主按钮≥44px，平台安全区、焦点返回、减少动画与读屏状态明确。
- Approved Spec/DREV: APPROVED / APPROVED；deviations: none；UI merge owner主会话；工程/原生/真机证据见本次验证索引；external design dependency none。

## 0. 目标与行为变更

正常学习输入从“上传→整理草稿→家长逐条确认”改为“明确发起识别并保存→后台核验→正式保存收据”。AI仍不判断掌握、不产生排期日期。上传者的明确命令授权保存本次输入，不能记录成“家长逐项审阅过AI结果”；保存模式、actor、时间和输入revision可追溯。

原“只有查看AI提案后确认才入库”适用于兼容路径；本地新模式仅在家长明确发起且能力开启时替换。旧草稿继续原确认，不能自动把历史待确认项入库。

## 1. 事实、范围和已批准决定

事实：LearningService.confirm 当前负责LearningRecord/KnowledgeOccurrence/ReviewItem、范围绑定及最终commit；分析结果与正式保存不同。裁剪页只交接家长选定临时文件，图片/文字和手动录入已有路径。

范围：统一输入流程、显式save_intent、自动与人工共用提交权威、真实状态、重试/恢复、已保存结果查看及有限更正。非目标：AI批改、自动反馈、改复习政策、历史草稿批量确认、全量历史重识别、已保存业务事实的一键反向撤销。

已批准：一次“识别并保存”作为本批授权；成功项自动保存/歧义项待处理；自动保存不自动标记历史复习完成；保存后不提供误导性的“撤销上传即撤销学习”。若要求业务撤销，须扩展明确依赖、统计和进度回退合同后另批。

## 2. 交互：从入口到结果

~~~text
记录                         [孩子]
[学习内容] [错题]
[拍照/从相册添加]   [输入文字]
材料预览，可删除/裁剪；学习日期；本批教材
识别完成后自动保存并加入复习（就近说明）
[识别并保存]                 [手动录入]
~~~

1. 默认学习内容；切换错题见Spec3。尚未提交的照片/文字可保留，但切模式有清楚确认，已启动任务的类型不可直接改变。主按钮无输入禁用，失败保留原表单与幂等键。
2. 选图与裁剪沿FEAT-016，最多9张；相册取消零业务写入。第一次真正提交才创建submission/save_intent；不得为了展示页面先创建正式学习或默认同意。
3. 日期默认当前上海日，家长可改历史日期；occurred_at和created_at分别保存。历史日期说明只在选择历史时就近表达“复习从当前检查开始”，不产生过去Todo债。
4. 点击“识别并保存”后冻结本批输入和保存意图。上传显示真实文件进度，后续只有实际服务端阶段，不伪造“已入库”。
5. 可以离页/切后台，任务在服务端继续；回到记录页按当前孩子恢复收据。切家庭不请求旧资源、切孩子不把旧结果填入新表单。
6. 已保存：显示“已保存：新增X个知识点，补充Y个已有知识点”，提供“查看结果 / 再记一条”；复习显示下一步真实安排状态，不保证立刻出现在今日。文本/证据可回看，未备好题目不影响正式保存成功。
7. 部分保存：显示“已保存X项，Y项待补充”，只处理未决项，已保存项只读。超目标上限的剩余内容明确计数，“继续处理”从账本下一段开始。
8. 待处理：原图/片段＋知识候选或补充表单，确认该项后再次走规范提交。取消不回滚之前已提交项；提示真实已保存数量。
9. 识别失败：保留来源，“重试识别 / 手动录入”；重试不上传已收讫媒体、不创建第二份正式事件。保存失败显示“尚未保存，可重试保存”，无需重新跑模型。
10. 手动录入始终可达：选择已登记知识/对象或显式私有补充，填实际考点/日期，点“保存学习”。未批AI原始包不直接作为人工已核验结果；在途任务取消/失效，晚到结果不覆盖。

### 状态与权限矩阵

| 情况 | 可用操作 | 禁止行为 |
|---|---|---|
| viewer | 查看结果、历史和原材料 | 不显示提交/重试/更正写操作 |
| 孩子归档 | 查看；归档前已提交任务按既有BHV-025完成 | 禁新上传；不把归档等同删除冻结 |
| 家庭/孩子删除中、成员被移除 | 清空敏感呈现，拒绝写与迟到回填 | 不能沿用旧save_intent越权保存 |
| 媒体部分失败 | 只重试未收讫文件或显式移除后更新输入revision | 不把缺图任务自动当完整成功 |
| 数据库超时、响应丢失 | GET收据判定；原key重试 | 不能直接生成新key重复保存 |
| 请求发出后取消 | 发送cancel命令并等服务端结果 | 不能先显示取消成功；若已提交，返回已保存 |

## 3. API、授权和状态合同

拟扩展原创建学习提交合同：intake_mode=learning|mistake，save_mode=auto|manual_confirm，input_revision，occurred_at，curriculum_context，save_intent。save_intent由server校验与持久化，绑定发起actor/权限、输入digest、允许业务种类；不是可任意跨提交重用的token。客户端不能提交family_id或trusted_result。

旧客户端缺save_mode默认manual_confirm，保留原待确认流程。auto必须明确传入且服务端能力开启；禁止新客户端对不支持auto的旧服务静默降级为“已保存”，应显示当前仍需确认或使用原路径。补传/改日期产生新revision并重新授权，旧意图失效。

GET原提交详情加processing_phase、save_state、saved/unresolved/remaining_count、commit_receipts、available_actions。所有新增字段向后兼容；禁止在原confirmed枚举里塞入“部分成功”而使旧客户端误读。保留原SubmissionState作为兼容投影，新增账本决定整体状态：仅全部有效片段终结且无剩余时confirmed；部分保存仍pending_confirmation，详情返回实际receipt。旧客户端对已保存项提交确认必须只处理剩余、返回完整已存结果且不得修改已提交片段。

拟增POST /api/v1/submissions/{id}/save-retry（幂等，expected_input_revision，resolution_id）与POST /cancel（状态守护、幂等）；现有retry仍负责模型重试。GET仅查询，不能触发业务保存。错误：422非法输入，409revision/状态/幂等payload冲突，403权限不足，404跨scope资源；不返回密钥/模型原包。服务端授权在执行前再次核对，不能仅依赖上传时权限。

~~~mermaid
stateDiagram-v2
  [*] --> Editing
  Editing --> Uploading: 明确识别并保存
  Uploading --> Analyzing
  Analyzing --> Resolving
  Resolving --> Saving: 唯一且已授权
  Resolving --> NeedsInput: 歧义
  Saving --> Saved: 有commit receipt
  Saving --> SaveFailed: 事务失败
  SaveFailed --> Saving: 原key重试保存
  Analyzing --> AnalysisFailed
  AnalysisFailed --> Analyzing: 显式重试
  AnalysisFailed --> ManualEntry
  NeedsInput --> Saving: 家长解决未决
  ManualEntry --> Saving: 保存学习
  Uploading --> Cancelled: 服务端确认尚未提交
  Resolving --> Cancelled: 服务端取消剩余
~~~

图中的Saved可为segment已存；整批状态由账本求和，不新增第二套异步任务框架。

## 4. 调用链、保存及故障恢复

~~~mermaid
sequenceDiagram
  participant U as 家长
  participant UI as 记录页
  participant L as learning
  participant A as 既有分析Worker
  participant K as knowledge
  participant P as planning
  U->>UI: 识别并保存
  UI->>L: 输入/保存意图/幂等key
  L-->>UI: submission及真实状态
  A->>K: Spec1规范解析
  A->>L: 共用提交命令
  L->>K: 同事务身份与证据
  L->>P: 仅正式学习首次安排
  L-->>UI: 持久化receipt
  UI-->>U: 已保存或待处理
~~~

~~~mermaid
flowchart LR
  Page[records和submission交互] --> API[既有API网络边界]
  API --> LS[learning提交权威]
  Worker[agent_processing Worker] --> LS
  LS --> KS[knowledge规范合同]
  LS --> PS[planning服务]
  LS --> DB[学习账本与收据]
  Worker --> Provider[已有Provider]
~~~

将现有LearningService.confirm内部可复用的用例重构为单一提交权威：HTTP人工确认与Worker自动保存都是命令来源，事务仍归learning。Worker不得直接写LearningRecord或调用带transport副作用的router；knowledge/planning不得反调Worker。因现有learning已import agent_processing，图中Worker→learning仅为运行时委派：由bootstrap/analysis_completion.py适配agent_processing/completion_contracts.py的完成sink并显式注入worker，禁止worker直接或延迟import learning。提交在同一事务调用agent_processing任务完成合同，不由worker在回调成功后另起一次业务写回。具体import DAG见ADR。

Spec1拥有六层防重、唯一键、锁序及原子收据；本Spec只增加save_intent和执行模式，不复制去重算法。自动写入同时检查family/child/actor、归档前输入资格、job lease/attempt、input_revision、resolution与save_intent；上次已提交时先返回receipt。

阶段恢复规则：

- LLM成功但提交前崩溃：持久化规范计划仍有效才重试保存，不必再生成；过期重新解析而非直接信任旧ID。
- COMMIT成功但响应丢失：查询receipt回放；保存收据和outbox同事务，不存在“记录已存、job仍可再存”的空隙。
- 人工编辑与自动Worker竞争：输入revision/锁守护，只接受一个计划；先保存的一方返回receipt，另一方刷新而不是覆盖。
- 同日重复学习材料命中旧任务时显示该任务真实状态，不重新计学习；家长明确记录新学习事件才发新event_nonce。
- 自动新学不写ReviewFeedback，不自动完成今日Todo。若材料看似复习，按新学习发生保存已涉及内容；“同时标记本次复习”必须是独立明确家长动作，沿原反馈契约。
- 保存后允许改备注/教材出处修订说明，保留audit；改变知识归属、发生日期或实际范围须重新出具更正计划，服务端在显示影响后由家长确认。涉及历史反馈/日期/进度迁移则409 requires_correction_plan，首版交待处理，不用删除共享知识项代替撤销本次录入。

备题失败与学习保存分离；UI展示“学习已保存，复习材料准备失败，可重试”，不让重新点识别制造业务重复。

## 5. 替换、文件与取舍

| 文件/路径 | 动作 |
|---|---|
| apps/api/src/push_kids/learning/service.py、schemas.py、router.py | 修改原确认/提交权威与响应；按业务职责将提交逻辑抽到拟新增 learning/commit.py，不建立第二个save服务 |
| apps/api/src/push_kids/agent_processing/worker.py、pipeline.py | 修改：通过注入sink完成分流，保留租约/取消/失败合同；路径已只读核实 |
| apps/api/src/push_kids/agent_processing/completion_contracts.py、apps/api/src/push_kids/bootstrap/analysis_completion.py | 拟新增：窄完成Protocol及显式learning/mistake适配；不新增业务保存权威 |
| apps/api/src/push_kids/persistence/models.py、migrations/versions/ | Spec1账本基础上增加明确模式与保存意图；迁移编号在批准后核对单head |
| apps/miniprogram/pages/records/index.js/index.wxml/index.wxss、pages/submission/confirm.js及相关模板、utils/api.js | 修改原页面，删除被替代的成功后二次确认强制跳转；旧草稿人工路径保留 |
| tests/integration/test_automatic_intake.py、test_automatic_intake_mysql.py、tests/frontend/automatic-intake.test.js | 拟新增自动保存、竞态/断网/状态回归 |
| tests/integration/test_learning_flow.py、tests/frontend/p2-records.test.js、submission-materials.test.js、learning-photo-crop.test.js | 修改/复验真实现役路径 |

新增路径是提议，现有路径已只读核实；实施前核对并发工作和获批文件清单，目录不是放任任意修改的范围。MCP会话路径不在所有权内。

推荐一次明确保存意图＋异常人工处理，比成功后再确认少一步；一律无提示自动保存容易误记语义；全量保留逐条确认达不到用户目标。保留旧客户端兼容有维护成本，移除条件是本次新客户端交付并完成回退窗口、旧草稿可经新详情处理；由learning owner维护期限，不永久保留双写路径。open输入只限现有照片/文字/人工；closed正式提交、身份、租户、日期；deferred自动业务撤销/全卷评分。

## 6. 验收与验证

| TP / AC | 场景与预期 | 计划 |
|---|---|---|
| A01 | 正常上传一次点击，读取后出现正式receipt，无二次确认；手动保存同一合同 | 新integration + frontend；先观察行为Red |
| A02 | 重复点击/worker重试/响应丢失只一组正式写入；不同payload同key409 | uv run pytest tests/integration/test_automatic_intake.py -q |
| A03 | 分阶段崩溃、保存失败、部分片段待核/目标超量可续接；已保存不重跑 | 同上；真实Worker装配 |
| A04 | auto/人工竞争、过期lease、补传、取消/删除冻结、权限撤销；无迟到覆盖 | SQLite文件库+真实MySQL5.7；test_automatic_intake_mysql.py |
| A05 | 缺save_mode旧客户端仍需确认；新客户端不能误报保存；旧部分确认不重写已保存 | API contract / mixed-version |
| A06 | 识别失败/外部不可用时可人工保存；相册取消无写；裁剪与媒体归属保持 | 既有学习/裁剪/media回归 |
| A07 | 历史补录无过去债；自动保存不生成反馈；报表仅统计真实发生/规范新身份 | planning/reporting集成 |
| A08 | 六主题两档所有§2状态、原生节点/截图、读屏/键盘、前后台/孩子切换 | npm test；DevTools与代表真机单列 |
| A09 | package/响应/查询预算、架构DAG、文档事实及隐私清理 | validators + independent R2 review |

各验收点的实际覆盖、未测条件和复核结果见[本次验证索引](../evidence/EVD-20261212-INTAKE-01.md)。未使用旧版通过记录替代本次验收。

## 7. 发布、回退与文档闭合

先增量Schema/兼容后端并保持auto关闭 → 测试人工与自动同权威 → 小程序DREV批准并验证 → 后端启用新能力 → 开发上传；数据库变更与Worker兼容按发布手册。回退关闭新自动意图接收，已启动任务按其已记录模式完成/取消，不能把已提交变回待确认；保留receipt和正式事实，不自动downgrade Schema。

合并FEAT-001/016/006、BHV-003/004/015及材料/归档规则、Architecture、UI-001、首用引导和上传文案、测试与部署说明；现行“家长确认才生效”在新模式交付时按真实范围改写，旧模式仍保留其规则。已按本地实现与当前交付状态区分。

本地实现与回归见[联调证据](../evidence/EVD-20261212-INTAKE-01.md)。[固定版本 05](../evidence/design-intake-20261212/implementation-05.json) 已通过[独立复评](../evidence/design-intake-20261212/REVIEW-04.md)，四项发现均已修复。批准的 DREV-01 已登记。当前 VERIFYING / active。云端两端均未交付，真实内容、平台和人工验收按实测记录，交付后再归档。

## 8. 修订记录

2026-12-12：AUTO-INTAKE-SPEC-01初稿；用户批准实施，视觉已于同日另获明确批准。
