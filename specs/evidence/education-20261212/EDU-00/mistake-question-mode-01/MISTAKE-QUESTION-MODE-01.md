# MISTAKE-QUESTION-MODE-01 · 错题整题模式只读投影

Status: DRAFT · 2026-12-13 · R3。待独立设计核对与具名批准，批准人、时间、消息待填。审批对象为本文 ADR/PORT/ER-MISTAKE-QUESTION-MODE-01、[六字段投影](question-mode.schema.json)和 §9。关联 [FEAT-017](../../../../../docs/domain/features/FEAT-017-mistake-notebook.md)、FEAT-005/006、BHV-048、[UI-019](../../../../../docs/design/frontend/ui/UI-019-mistake-notebook.md)、[EDU08-R2-03](../../REVIEW-EDU-08-IMPLEMENTATION-R2.md) 和 [FIX-06](../../EDU-08/fix-06/EVD.md)。不改变冻结 02/03、已呈 AI 参考、组目录候选或原 DREV。题卡增强见独立评估，不随本案授权。

## 1. 问题、兼容与取舍

05 education_checks._save_observation 形成题 q1 与教育版作答 a1。手填追加更晚的 a2 后，service.store_attempt 更新 latest_id、attempt_count、revision，a2 的 Observation.legacy 为 true。只看它与一条普通手填题完全相同。08 readSaved 遇 legacy 返回旧详情，detail.wxml 以 !observed 提供旧编辑、整理和删除。05 _legacy_only 在同题仍有任意一条 edu_attempt_details 时拒绝，未发现越权写入成功。旧查阅者、可写家长、归档和清理权限不变。

| 选择 | 证据与决定 |
|---|---|
| 复用 Question.revision、selected Attempt、原详情 GET | 采用。revision 覆盖新增/撤回成员，订正仅改 Detail.revision，不影响整题模式。原详情、summary、can_decide、Eligibility、capabilities、分类和同题总数都不含“任一现存教育作答”事实。 |
| 遍历作答、按 basis、旧收据或 JSON 推断，或先试写 | 拒绝。长历史、重复原图、撤回、角色差异与冷启动会失真。试写可能真实删除资料。 |
| 原 _legacy_only 以 Attempt JOIN Detail LIMIT 1 | 谓词可复用，现索引不能保证负例有界。内存探针 10000 条纯旧作答未命中，旧式 80033 个 VM 指令，按题前缀 20。仅为 SQLite 简化模型。 |
| Question 增可变计数、侧表或缓存 | 不选。要求每种删除、撤回和重放同步另一份计数。建议在真实 Detail 行只增加其所属的正式错题键，以复合 FK 保证与 Attempt 一致，索引存在性即事实。 |
| 在新客户端直接扩旧详情 | 旧详情还读相似题、来源及 pending_condition，其成本和大小不由本案改变。选择同一路径的独立窄投影，代价为每次打开作答多一次有界 GET，无每卡请求。 |

## 2. 合同与状态

`GET /api/v1/mistakes/{qid}?view=question_mode_v1&child_id={cid}&attempt={aid}`，复用原 router.detail，沿旧 API 身份和错误信封，不走 education 路由，不新增能力或开放写。view 缺省时原请求、返回与旧调用不变。有 view 时严格只接受上述三个单值参数，必填，未知、重复、空或错版和不合法 Id 均 422 invalid_input。Id 为 1..36 字符，完整匹配原 ASCII Id。family/actor 只从认证上下文取。沿原鉴权、档案可见与清理保护，未登录 401、权限不足 403、跨家庭/孩子/题/作答、已撤或大小写不符 404 not_found。当前 schema 证据不足 409 capability_unavailable。不得回显原输入。200 用旧 API 顶层对象，no-store，UTF-8 含转义 ≤1024 字节。

```json
{"view":"question_mode_v1","id":"q1","child_id":"c1","attempt_id":"a2","revision":2,"has_education_attempts":true}
```

六项全部必有，无额外键，无 null。前三个业务标识严格等于请求，revision 是当前 MistakeQuestion.revision 正整数 ≤2147483647，has_education_attempts 为严格布尔。对当前或历史 aid 结果皆按全题活作答计算，包含该题其它教育作答。只回答是否存在，不代替可写资格。无新写令牌。明确启用本协议后，客户端不能把旧服忽略 view 返回的旧详情、缺字段、404、离线或任何失败映为 false。

- 05 既有读取权限核过后，一条 SQL 查同一 S=(family_id,child_id)、qid 的 Question 与该题指定 aid 的 Attempt、Question.revision，并取 EXISTS(同 S、mistake_question_id=q.id 的 Detail)。三个绑定逐字节相等，核实际行键，零行返回 404。投影直接选标量，不复用陈旧 identity map。原题键是 mistake_questions.id，禁止用 question_key、edu_questions.id、模型题号或 Entry.question_row_id 替代。无需读其它历史、正文、作答内容或媒体。业务 SELECT 1，鉴权与事务单计。
- 05 在 education_queries.py 复用具名存在谓词，由 queries.py 转出，service._legacy_only 在 write_question 原 scope/题锁之后对同一索引执行**当前锁读**，不得使用首次非锁读的旧 MySQL 快照。现存即沿 409 client_upgrade_required。查询 0 或 1 条，保持 PATCH/DELETE 权限与冲突优先级，不因传入 mode、旧 GET 返回或角色缓存放宽。Child、Family、成员、删除冻结和原锁顺序不变。未知 schema 禁止受影响的旧整题写。DELETE 现为 confirmed=true，无 expected_revision，本案不承诺旧协议可防止所有旧题并发修改。
- 08 打开最新或历史详情先取旧详情得确切 aid，再取同题同 aid 的模式，允许与已有确切 Observation 读并行。对同一请求代际逐项核家庭/成员/角色、当前孩子、路径 qid、aid、两次 revision；Observation 有可用 question_revision 时一致，教育版还须有完整 attempt_revision。当前与历史窗口若所绑定同题版本不同，清旧动作并重载。模式 false 与非 legacy 作答冲突时拒绝合并。切户、切孩子、退出、迟到响应、重试、离线、结构不明均不沿用旧动作。无权时清私有窗口。旧服未支持时新流程只读并提示刷新，先交付兼容 reader 再交付新版 08。已有旧客户端原样工作。教育功能开关关闭不等于没有教育历史。
- 模式 true 时，不论最新作答来自哪版，隐藏且处理函数拒绝整题旧编辑、核对归类、整理、删除、重应用和借编辑修改备注。只保留原有可用的逐作答处理，旧作答走它自己的 can_decide 和原命令，教育作答按实际权限、精确 aid 与作答版本。原可写家长追加独立手填作答照常，追加不改变原作答；只读、归档、清理或权限不足不得追加。另行确认学习仍须原本独立有效的资格、真实关联和显式家长操作，模式不授予此能力。模式 false 恢复纯旧题原有操作及原守卫。题级限制与逐作答、手填、查看分别判断，不能设一个全局 false 禁掉全部动作。
- 任何追加、撤回与冲突重读均失效原模式。覆盖 detail.js 中 latest 冲突后独立 api.request、panel/save/重应用以及 history→past/返回；禁止以单次写回的旧详情替代该重读。旧编辑冲突保留本地输入但先核新模式，变成 true 时不重放旧 PATCH。若模式读取后并发改变，原后端仍重核。最后一条教育作答撤回而另有手填 a2 时显示 q1 新版 false，若整题已移除则 404 后返回列表，保留独立学习与复习。

## 3. ER 与迁移

| 对象 | 约束 |
|---|---|
| mistake_attempts | 增 UQ uq_mistake_attempt_owner(family_id,child_id,question_id,id)。原 id 主键、原分页索引、原 question_id→mistake_questions.id CASCADE 保留。 |
| edu_attempt_details | 新 mistake_question_id VARCHAR(36) NOT NULL，无默认值，与原 Attempt.question_id 同类型、字符集和排序规则。增 ix_edu_ad_question(family_id,child_id,mistake_question_id,attempt_id)。 |
| 归属 | 用 fk_edu_ad_attempt_owner(family_id,child_id,mistake_question_id,attempt_id) → mistake_attempts(family_id,child_id,question_id,id) ON DELETE CASCADE，替代 Detail.attempt_id 原单列 CASCADE，避免两条并行级联。保留 U(S,attempt_id)、旧 attempt_id 索引和其它约束。 |

05 为唯一业务写者。_save_observation 仅使用同事务已创建、同 S 的 attempt.question_id，核与 q.id、观察的 mistake_id 精确相同，重复排除不写。订正不改归属。撤回按原 Entry 引用先解开再删指定 Attempt，Detail 随 CASCADE 消失；剩余题按原逻辑推进 revision 和库存。原题、整档及整户清理不能旁删另一作用域，回滚保留题、所有关联和计数。

10 在当时实际批准单 head 后另建一条迁移，禁止改 0033/35/36/37 或并入待审 AI 参考原件。先停相关 writer、清理和领取，验证真实 FK、索引、字符集、MySQL 5.7 索引字节及 SQLite foreign_keys 开启。分步加可空列、唯一键，按 Detail.id 稳定键集每次最多 500 行从同 S 的真实 Attempt 和同 S 的 Question 回填，逐字节核 id、原 Entry.attempt_id、已存观察归属，缺失、多义、跨范围或非空异值立即停止。先核库内反连接、计数、零 NULL 与冲突，再设 NOT NULL、索引和组合 FK，核真实旧单列 FK 名后替换。SQLite 需要重建时保留所有其它列、约束、若已批的 ai_reference 与原值，跑 foreign_key_check。MySQL 隐式 DDL 提交按已完成结构可恢复，半成品禁止 ready。按精确 head、父唯一键、列、索引、组合 FK 与级联行为验收，不接受 revision≥。

10 在 platform/database.py 原受信 session_factory.info 加固定 mistake_question_mode_schema，枚举 legacy_0035 / indexed_v1；未设置即未验证。只有已核纯 0035、确无教育扩展的旧库走 legacy_0035，同一 SQL 核真实题/作答并选择常量 false，零 edu_* SQL。indexed_v1 为新版本及结构全符的本地库，独立于 UI 开关。0036/37 或其它旧扩展行即便有数据也不得用新版映射先发新列 SQL，沿原适配 reader 隔离并保持新流程关闭，未验证状态不启动新 writer。回退先停写、保留列和约束、用懂新归属的兼容读/清理版本，不能直接旧 writer 或删列。此案不授权生产 DDL。

## 4. 边界、时序与状态

```mermaid
flowchart LR
  U[08 详情与历史] --> R[05 原 GET 分支]
  R --> Q[05 同题范围存在谓词]
  W[05 原整题写锁] --> Q
  Q --> A[正式题和作答]
  Q --> D[教育作答索引]
  T[10 精确 schema 核验] --> Q
```

```mermaid
sequenceDiagram
  participant U as 08
  participant S as 05
  participant D as 同库
  U->>S: 原详情，取得题和指定作答
  U->>S: view=question_mode_v1，带孩子与作答
  S->>D: 同一投影查题、作答、版本和存在性
  S-->>U: 六字段
  U->>U: 核上下文和版本，分别计算动作
  U->>S: 原命令仍须原授权
  S->>D: 锁内当前读，拒绝并发失效
```

```mermaid
stateDiagram-v2
  Unknown --> LegacyOnly: 完整且无教育作答
  Unknown --> PerAttempt: 任一教育作答
  LegacyOnly --> Unknown: 新写、切换或冲突
  PerAttempt --> Unknown: 追加、撤回或重开
  Unknown --> Gone: 题或作答撤回
```

## 9. 范围与 TP

00 仅本案及获批后 mistakes/education_contracts.py 的独立 QuestionMode DTO。05 限 apps/api/src/push_kids/mistakes/{router,queries,education_queries,models,education_models,education_checks,service}.py。10 限 platform/database.py、apps/api/migrations/{env.py,versions/单一后继迁移} 和原清理兼容验证。08 限 apps/miniprogram/pages/mistakes/{detail.js,detail.wxml,detail.observation.js}。沿原已批设计的动作权限与只读态，不改 UI05、记录宿主和共享组件。若要新增可见动作、异于已批只读态或新视觉，须先经相应 DREV/FEC 门禁。主会话按真实结果归并 Feature、BHV、架构及 UI。测试为 tests/integration/{test_education_mistakes,test_mistake_notebook,test_mistake_notebook_mysql,test_education_migration,test_data_deletion,test_mistake_review_scale}.py 与 tests/frontend/{education-mistakes,mistake-notebook}.test.js。

- QM01 同作用域冷开、纯旧与 a1 教育→追加 a2 手填→最新/历史→撤 a1→撤最后作答，假组合、错题、跨家庭/孩子、大小写混淆、错版、重复参数和未支持 view 的旧服。严格核字段、权限及 ≤1024 B。
- QM02 并发读旧版本、撤回、追加、切换孩子和权限、冲突保稿及迟到回包。真控件与直接调 handler 均阻止错误 PATCH/DELETE，锁内真实拒绝。viewer/归档、纯旧手填、逐次纠正、独立学习不回滚。原生双视口、六主题、读屏和包体。
- QM03 隔离 SQLite/MySQL 5.7 从空、新、0035、旧扩展、已含 AI 参考的兼容顺序起步，错挂、孤儿、半迁移、重复恢复、级联与清理回滚。0035 旧读零教育 SQL，旧 writer 停用。实测 1/100/10000 长历史、负例和单个极旧命中，核实际 SELECT、EXPLAIN、读行、索引和锁。10-TP-04 的量级另验。

## 10. 证据

HEAD 25412ff2605562e52ea65b0aff6e299669c12f8b，[基线 62 项](baseline-01.sha256)首次 shasum -a 256 -c --quiet exit 0。sed/rg 读取原查询、命令、迁移与宿主。执行 python3 [probe.py](probe.py)，SQLite 3.51.0 内存合成表，纯旧 1/100/10000 条对比 JOIN 与新索引，分别 41/833/80033 和 20/20/20 VM 指令，错孩子、错题 FK 拒绝和级联后无误删，exit 0。该探针为最终父唯一键已存在时的两种查询比较，非现网性能。uv run --no-project --offline --with 'jsonschema==4.25.1' python 使用 Draft202012Validator.check_schema 及 is_valid，样例两正、六缺键和十非法值共十六反，exit 0。未改生产、正式测试、已审批文件或共享事实。新增 API/DB/前端、双库、并发、迁移、原生、独立 Review 与发布均 NOT_RUN。
