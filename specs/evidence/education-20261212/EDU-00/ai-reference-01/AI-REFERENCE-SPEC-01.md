# AI-REFERENCE-SPEC-01 · 按次保存独立核验参考

Status: DRAFT · 2026-12-12 · R3 · 仅供集中审议

待批对象为本文、ADR-AI-REFERENCE-01、ER-AI-REFERENCE-01、[内部结构与样例](ai-reference-01.delta.json)及 §9 的 05、10 具名路径。批准人、日期与消息待填。承接 [FEAT-017](../../../../../docs/domain/features/FEAT-017-mistake-notebook.md)、[EDU-05-SPEC-02](../../../../active/EDU-05-MULTI-SUBJECT-MISTAKES.md)、[EDU-10-SPEC-03](../../../../active/EDU-10-MIGRATION-INTEGRATION-ROLLOUT.md) 和[冻结 03](../FROZEN-03.md)。独立于数学复评、取材及 C04。未改批准历史、冻结件或生产。本案只补已获准的 assisted 错题保存与按次读回，不增加自动判题、旧材料补判、学习写入、复习、评分、模型额度、真实资料出站或新 UI。

## 1. 缺口、判据与 ADR-AI-REFERENCE-01

05 当前 assisted.disposition 要求已核 expected 与 explanation，但 education_checks.publish_checks → _save_observation 写入的 Detail.snapshot 是 Observation，field_roles 来自原题，未保存这两段文字。education_queries._exact 复验原作答和题源后只返回当时原题字段，attempt_field 不能从角色枚举恢复正文。题干、孩子作答、图上参考答案、AI 独立参考、家长错因和备注必须分开。

| 路径 | 结论 |
|---|---|
| 推荐按作答新增一个可空短 JSON 列 | 与唯一 Detail 的创建、授权回看、按次撤回及清理同生命周期。代价为单链后继迁移、严格就绪和旧 writer 停写。 |
| MistakeInput.result_json.entries | 旧 assisted 容器，queries._decision_metadata 按 attempt_id 读且可能允许旧决定，sources.detach 看到 entries 即压缩 pages、保留和重排媒体。新批次结果含 input_id、retained_ids、checks、pixels，编辑替换与重试还会更改 closed、输入版及重试范围。旧 intake.lookup 的版本守卫不能代替按次隔离。仅双 ID 和两项各 500 中文字符时，20 项 62693 B、21 项 65827 B、100 项 313413 B，超 MySQL TEXT 上限，不能因后序题到来而截断、丢旧正式历史或把已核事实悄悄降级。 |
| reason / reference_answer / edu_fields / snapshot | reason 是家长可编辑错因。reference_answer 是原卷答案。edu_fields 是同版不可改的材料证据，独立核验晚于冻结。snapshot 仅 J(Observation)，扩对象会破坏原读取。禁止双文本拼进这些列、编造来源或写原始返回。 |

## 2. ER-AI-REFERENCE-01

- 只追加 `edu_attempt_details.ai_reference TEXT NULL`，无非空默认值、索引或新 FK。SQL NULL 表示无可回看的已核参考，历史行全 NULL，不猜、不补判。既有 S=(family_id,child_id)、U(S,attempt_id)、U(S,event_id,entry_id)、entry 关联及 attempt_id → mistake_attempts.id ON DELETE CASCADE 保持。按原作答唯一键定位，不按题号、日期、数组位置或当前批次最新版本查找。
- 非空值唯一结构为严格 JSON 对象，恰有 expected 和 explanation 两个必填字符串，各 1..500 Unicode 码点。不得省略、为 null、全空白、隐式转换或重复键。拒绝控制字符（正文 LF 除外）、可执行标记、远程资源、额外字段和非规范数据。单列用现有 canonical，UTF-8、键升序、无多余空白、不转义非 ASCII，总计 ≤4096 B，严于 J 的 48 KiB。只存核验过的参考结果和简明可核依据，不存图片、题面副本、候选响应、推理过程、令牌、URL 或请求原文。数据仅限原作答私域，日志不得记录两段文字。
- 05 在领域内拥有只读的二字段值类型与读写校验。原始 JSON 只在该边界解析，先拒重复键再做严格类型验证。重用现有纯文本校验入口，禁止再建宽松版本。新字段不是面向客户端的可写 DTO。公开 Observation、FieldRole、FieldValue、路由与 03 envelope 均不增加字段。

## 3. 调用、写入与状态

```mermaid
flowchart LR
  V[既有盲解及原图核验] --> P[05 publish_checks]
  P --> S[05 _save_observation 现有事务]
  S --> D[同一 Detail 可空列]
  D --> R[05 同一按次读取]
  R --> F[已批 readAttemptField]
  R --> L[旧详情 expected 与 explanation]
  G[10 后继迁移及 readiness] --> S
  G --> R
```

```mermaid
sequenceDiagram
  participant W as 既有核验流程
  participant M as 05 作答用例
  participant D as 原事务
  participant C as 已授权回看者
  W->>M: 原题绑定与核验结论
  M->>M: 锁内核 actor 授权 版本 租约 出处 模式 结果
  alt 已核独立错答
    M->>D: 同次写 Attempt Entry Detail 引用与两字段
  else 已允许的其他保存
    M->>D: 原保存路径且新列 NULL
  end
  C->>M: 精确题及 attempt_id
  M->>D: 按原题版重验成员和证据关系
  M-->>C: 既有角色或旧版双字段
```

```mermaid
stateDiagram-v2
  [*] --> Pending: 有待核验
  Pending --> Pending: 未核清或字段不合法
  Pending --> SavedWithReference: 独立确认错误并首次正式保存
  Pending --> SavedWithoutReference: 非 AI 保存
  SavedWithReference --> SavedWithReference: 重放或标记订正
  SavedWithoutReference --> SavedWithoutReference: 历史或家长决定
  SavedWithReference --> [*]: 受权撤回或清理
  SavedWithoutReference --> [*]: 受权撤回或清理
```

- 唯一写入者是 05 已有保存用例。只接受家长主动提交、开关与授权在执行和写回均有效、未指定且无批改标记、可核的完整原作答。必须绑定同题、同输入与题源版本、科目、授权范围和当前 lease，已通过原盲解、独立原图核验、一致性及矛盾守卫。只有本次 assisted、basis=ai_checked、outcome=saved、issue=incorrect、answer_verdict=incorrect 的首次有效保存可写非空列。仅凭字段存在、工具自报或题号相同不能授权。
- 在生成正式记录前校验二字段。缺失、超长、非法或矛盾的候选留原 needs_review / invalid_evidence 或既有更具体原因，禁止生成该题 AI 正式作答、伪造参考或影响其他已保存题。过期、撤权和错租约沿用拒写。过程错但答案正确、空白、不确定、老师冲突、正确排除、仅家长指定或家长后来判错绝不写入 AI 参考。原 teacher_marked、parent_designated、手工、家长决定等有效保存路径继续 NULL。
- 作答、Entry、Detail、来源及决定版本同一事务成功或回滚，不另提交。重复事件、补传、编辑、重试、换题、批次部分取消、标记或取消订正不得改写已保存参考。后一次独立作答另建自己的 Detail。禁止客户端指定 ai_reference、verified_reference 或变更该列。保留家长编辑原有允许字段与撤误收、按次订正权限及所有版本和后用保护。撤回解除 Entry 引用并删原作答时由现有级联清该值，保留其他作答与独立历史。整档/整户按现有受权清理边界，不新增外部删除入口。

## 4. 读取合同

- 在原作用域与权限下复核家庭、孩子、科目、题库题、指定作答、Entry、Detail、事件、原题键与历史输入版本及既有来源集合。只以该作答为权威，批次编辑后的活动 input_id 不能取代历史关联。精确比对大小写，跨域/已撤回返回 404，已失效关联按原 stale_revision 拒绝。受损非空值或与核验身份冲突时匿名失败，不得降级为旧图文、其他次答案或可信参考。
- 在精确作答 Observation 的 field_roles 中仅对有效非空参考追加一次 ai_reference，仍 ≤8，未命中时省略。只读投影到该作答，不改原 QuestionDetail、edu_fields、原材料角色或历史快照。现有 readAttemptField 的角色 ai_reference 返回 `FieldValue(role="ai_reference", author="verified_reference", source_ids=[], value={status:"present",text:expected + LF + explanation})`。拼接仅用于展示，最长 1001 码点，不从展示文本反解析。空来源表明该结论来自独立核验，原题的媒体与证据仍沿原受权入口。历史 NULL 不发该角色，直接索取 404，不标成学生未写或原卷答案。不能从原题字段借同名角色。
- 旧单题详情（含指定历史 attempt）对 edu.2 只从该 Detail 投影独立 expected、explanation，NULL 时两者均 null，can_decide=false，旧决定的 item_id、input_id、expected_revision 置 null。禁止走旧 entries 匹配、触发旧动作或借旧写接口修改。旧非教育作答仍按原逻辑读取和决定。0035 不查询新表或新列。旧列表与新分页只读摘要，禁止把正文批量加入集合。普通详情和旧详情须同次一致。携带正文仅限精确单次读取，避免在 20 条来源 join 上重复取列，使用受限单行投影，禁每行懒加载和 N+1。
- 保持已有响应预算与错误封套，单响应含编码 ≤65536 B。拒绝过大数据，禁止截掉其他正式历史。08 现有 detail.observation.js 按同一次 attempt 和 field_roles 取值，detail.wxml 原分支分开显示独立参考、卷面答案、家长错因。无界面样式、布局、角色或交互增量。由 08 复核实际宿主，未验证前不宣称原生通过。

## 5. 迁移、就绪和回退

10 拟新增唯一后继 20261212_0038，down_revision=20261212_0037。复核前若 head 漂移须更新具名路径与版本再呈审，禁止并行 head 或重写 0036/0037。先停不兼容 writer 与任务、备份并在隔离库验证恢复，再扩列。MySQL 中断重试只接受列类型、可空、无非空默认值与预期一致，冲突须停止。SQLite/MySQL 与无版本本地 schema 走受控升级，不能用 create_all 代替给既有表补列。

readiness 要求唯一精确头、实际 TEXT 类型、可空、默认值、原有表/列/FK/唯一/索引及已有其他检查全部一致。不以版本大小判断。0035 仅在原有明确兼容条件下继续旧路径，education_schema_ready=False。0036、0037、混合或部分扩展拒绝新版本就绪与新写，不把缺列解释成历史 NULL。0038 通过后才允许新读写，默认 assisted 开关不变。回退先停止新写并保留可读该列的兼容版本。存在非空参考或其他不满足既有保护条件时 downgrade 必须在 DDL 前拒绝。不因回退清空参考、丢表或部署不能读取现有数据的旧 writer。无生产迁移、自动改云库、上传或发布授权。

## 9. 待批 owner 与路径

- 00 持有本内部 ER 增量及证据，公开 DTO 无改动。05 仅在 apps/api/src/push_kids/mistakes/education_models.py、education_checks.py、education_queries.py、queries.py 落列、内部值、同事务写与按次读。必要的既有拒绝和动作守卫仅限 assisted.py、service.py、education_intake.py。tests/integration/test_education_mistakes.py 由 05 维护。
- 10 独占 apps/api/migrations/versions/20261212_0038_education_ai_reference.py、apps/api/src/push_kids/platform/database.py、tests/integration/test_education_migration.py、tests/integration/test_education_end_to_end.py。复核实际部署工具中锁定版本的引用，出现额外路径需单列。08 只验证原已批消费，不改前端。各域先回填具名批准，主会话据实合并 Feature、Behavior、API、Architecture、发布与索引。

## 10. 实施验收均 NOT_RUN

| TP | 可证伪要求 |
|---|---|
| REF-01 | 字段为空、缺一、额外键、重复键、500/501、UTF-8 四字节、转义、空白、控制符、标签与远程资源。不能持久原始响应。校验 edu.2 envelope 及旧详情字节。 |
| REF-02 | 真实服务合成盲解/独立核验一致的错答才写。未主动、禁用、老师、家长、答案对过程错、空白、冲突、假角色、跨题、换版本、失授权/过租约拒绝。核学习、反馈、排期零副作用。 |
| REF-03 | 1/20/21/100 单元，多个分片，一题失败其余成功。双并发、同键重放、提交后丢响应、回滚、仅未决重试、编辑后重开与旧题版、后次手工、同题两次不同结果，历史逐次读取不可混用。 |
| REF-04 | 新 Observation → 精确 FieldValue 与旧最新/指定详情的双字段对齐，can_decide=false。旧真实非教育记录不变。越权、跨孩子、同名题、大小写、非本次来源、NULL、坏值、撤回、纠正、归档、共享引用和原子清理。列表无正文、无 N+1，执行计划与响应预算实测。 |
| REF-05 | SQLite 与隔离 MySQL 5.7 的 0035 旧态无新 SQL、0036/37 不完整保护、0037→0038、干净安装、本地旧表、错误列、半程 DDL、重入、回退拒绝、恢复及保留历史。不得改旧迁移。 |
| REF-06 | 08 已批原生同一次回看、新旧分支与切题迟到响应、两视口六主题沿原策略。旧图、家长原因与 AI 文本不混。原 05 金标/评测、真实材料授权、独立 R3 实施 Review 和交付门禁不变。 |

[只读证据与容量演算](EVD-AI-REFERENCE-01.md)。未实施，不进入 03 实现复评，也不表示生产或真实材料已授权。
