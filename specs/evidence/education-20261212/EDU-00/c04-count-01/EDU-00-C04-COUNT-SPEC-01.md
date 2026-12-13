# EDU-00-C04-COUNT-SPEC-01 · 已观察考点的发生次数

Status: DRAFT · 2026-12-12 · R3 · 仅供集中审议

**待审范围** 为本文、ADR-EDU-00-C04-COUNT-01、下方内部合同 EDU-C04-COUNT-PORT-01 与 §9 的 04、10 接线和验收。批准人、日期、消息待填。本文统合 [04 的原候选](../../EDU-04/C04-COUNT-CANDIDATE.md) SHA-256 `0c9e1b18cd369dfd5c54ccf7b0c97c234ae24630a171024513e370b2dffab781`，不另立平行实现。继承[冻结 03](../FROZEN-03.md)和既有身份兼容批准，仅新增这一条内部跨域读取合同。独立于 single-list 取材提案。无公开 DTO、路由、字段、表、迁移、写权限、排期、UI 或 03 冻结件改动。

## 1. 基线与目标

- [执行记录 C04](../../../../education/EDU-SESSION-EXECUTION-20261212.md) 覆盖 cn/cn2 身份展示及清理保护。该身份可见后，考点存在但来源数仍可能为 0。knowledge/observed_queries.py 的 _source_count 只数 KnowledgeObservedEvidence 的不同 occurrence_id。新确认的 learning/save_results.py 调用 observe_supported_points 更新考点和 observed_scope_revision，随后同事务写正式 LearningEvent 和 OccurrenceSource，未制造旧证据。新来源和旧证据存储职责不同。
- 目标是令现有每点 source_count 表示同家庭、孩子、知识、考点下有证据的不同正式发生数。observed_point_count 和 exact_total 仍为活跃考点数，继续按 point_code、id 排序，分页游标与既有版本不改。无考点边的知识、仅覆盖的补录、无点的来源及未确认提案均不增加来源数。新正式边不要求有复习安排或教材覆盖。
- 影响 FEAT-001 的观察点、复习卡与报表中已存在的预览投影。knowledge/review_router.py → observed_points_page，planning/service.py 两处 → decorate_cards，reporting/service.py 聚合待办与计划后一次调用 decorate_cards。详情和预览共用 _source_count。无需修改调用方、学习日期、反馈、复习策略或清理。此处的计数不代表评分、掌握程度或新证据写权。

## 2. ADR-EDU-00-C04-COUNT-01

建议采用 04 的固定关联标量方案。它确实引入新的 SQLAlchemy 表达式级依赖。knowledge 决定外层受限行、旧证据谓词与最终求和，learning 决定新正式关系。bootstrap 只提供具名实现。即使没有 knowledge → learning 的 Python import，双方仍共同依赖列类型、相关子查询语义、索引与两库执行计划。该内部协议限定在读层，禁止扩成通用 SQL 生成器、可注册插件、公共 DTO 依赖或反向域导入。

| 选项 | 取舍 |
|---|---|
| A. 推荐，关联 ScalarSelect | 保持受限结果的同一语句与读快照，详情 3 条、预览 3 条不增。代价是多层相关与可能的逐点重复扫描，须用真实双库 EXPLAIN 和倾斜样本证明。 |
| B. 备选，另加 1 条批量 SQL | 传去重的已授权 (knowledge_id,point_id) 列表，返回每对的净新增计数。较易隔离 SQL 对象，但当前一页最多 170×3=510 对，直接绑定双列至少 1020 参数，另有租户条件。需处理 SQLite 不同变量上限、MySQL 5.7 派生表、精确配对和同一读快照。还须解决旧证据反连接的只读所有权。每路径由 3 增至 4，组合 6 增至 8，违反现有 focused_review 确切断言。此备选不在本批准请求中。 |
| C. 写影子 Evidence 或直接跨域查表 | 前者复制来源，需虚构片键、detail、清理及双写一致性。后者使 knowledge 依赖 learning 私有表，与现有方向成环。均排除。 |

若 A 的双库计划或延迟不达标，保留失败证据后另审索引、读取投影或预算，不能自行切 B 或降低测试门槛。

## 3. 架构、调用与状态

```mermaid
flowchart LR
  Host[10 bootstrap.app] --> Impl[04 learning.education_service]
  Host --> Factory[session_factory.info]
  Page[考点页 / 卡片预览] --> K[04 knowledge.observed_queries]
  K --> Contract[固定只读表达式协议]
  Impl -.实现.-> Contract
  K --> Old[旧证据 count 与 exists]
  Impl --> New[新发生及已确认绑定]
```

```mermaid
sequenceDiagram
  participant Q as 受限查询
  participant K as knowledge
  participant L as 受限计数函数
  participant DB as 同一连接
  Q->>K: 已授权范围及有界页
  K->>K: 先构造受限页与旧计数
  alt 未显式 ready
    K->>DB: 仅原 SQL
  else ready 且具名函数有效
    K->>L: 范围、已绑定外层列、旧证据 EXISTS 构造器
    L-->>K: 相关 ScalarSelect，不执行
    K->>DB: 一次执行原行投影及旧计数加净新增
  else ready 但缺失或错误
    K-->>Q: 装配错误，不返回少计结果
  end
```

```mermaid
stateDiagram-v2
  [*] --> Legacy: readiness 缺失或非 True
  [*] --> Combined: readiness 为 True 且有固定实现
  [*] --> Misconfigured: readiness 为 True 但实现错误
  Legacy --> [*]: 只读旧表
  Combined --> [*]: 同页合并或整次报错
  Misconfigured --> [*]: 禁止静默降级
```

## 4. EDU-C04-COUNT-PORT-01 · 类型与职责

- key 固定为 `education_point_count`。10 在 bootstrap/app.py 的现有 session_factory.configure(info=...) 合并到原 info，保留 curriculum_catalog、配置和后续 education_schema_ready。仅注入 learning.education_service.education_point_count 这个无状态函数。不得从请求、模型、运行时字符串、任意插件或全局可变注册表选择实现。不同 app 与 Session 不共享可变查询状态。普通业务调用者不能覆盖实现。
- 04 在 knowledge/observed_queries.py 就地声明窄调用协议。签名为 `education_point_count(family_id: str, child_id: str, knowledge_id_expr: ColumnElement[str], point_id_expr: ColumnElement[str], already_counted: Callable[[ColumnElement[str]], Exists]) -> ScalarSelect[int]`。类型来自 SQLAlchemy Core 表达式与标准 Callable。实现侧按相同签名静态检查，不要求导入消费者的实现。进入协议前将已授权的单知识 ID 转成参数化字符串字面量表达式。卡片传 selected.c.knowledge_id，点键来自 bounded_page.c.id 或 selected.c.id。只允许这些宿主生成的列或绑定值。无 Session、ORM 实体、任意 SQL 文本、额外过滤器、回调注册、表名或用户表达式。
- already_counted 是本次构造中 knowledge 的纯表达式函数，给定内部发生 ID 列，返回同 family、child、knowledge、point、occurrence 的旧证据 EXISTS。只构造旧表条件，不执行，不持有连接，不回调服务。learning 返回一个单列非负整数 COUNT DISTINCT 标量。依赖双方分别固定本地 FROM 与相关边界，显式 correlate / correlate_except，避免自动把外层页再塞进子查询或把本地关系错误消除。别名彼此独立。禁止窗口函数、全库 UNION 去重、逐条查询、未绑定列和拼接 SQL。
- _source_count 增加 db 参数，仅此处读取 db.info。只有 `education_schema_ready is True` 和具名实现同时成立才拼新 SQL。0035、未声明或 False 完全走旧 SQL，即使注入了函数也不调用。ready 但缺实现、类型或返回形状不对是装配错误，现有服务错误处理应匿名失败，不能返回 0 或部分结果。10 需覆盖 create_app、测试工厂、启动后 readiness 更新和所有实际使用读路径的独立构造点。禁止为兼容测试把 ready 改假。无 canonical 卡片的现有零额外查询路径保持。

## 5. 计数集合与有效性

对每一个已授权且外页可见的 (S, K, P)，S 为 family_id 与 child_id，K 为知识 ID，P 为考点 ID。

1. L 为原 KnowledgeObservedEvidence 同 S/K/P 的不同 occurrence_id。原谓词、真实旧证据和投影不改。N 为以下全部条件成立的不同发生。
2. OccurrenceSource 同 S 且 point_id=P，精确绑定同 S、同 occurrence_id 的 active LearningEvent。通过 KnowledgeOccurrence.id 绑定真实发生及其 family_id、knowledge_item_id=K、learning_record_id。该旧表没有 child_id，必须通过知识与记录两端验证孩子。KnowledgeItem、LearningRecord、LearningSubmission、LearningCommitReceipt 和已接收 SaveLineRow 均同 S。科目须 knowledge、record、event 一致，identity_key 按存储的完整值精确匹配。submission 要求 record、event、commit 同一学习提交，intake_kind=learning，commit.id=event.commit_id。受理行按 occurrence、knowledge、record、commit 同时绑定 accepted、正式聚合项且无 candidate。对不唯一或缺失的受理绑定按已学来源读政策排除，不能因重复 JOIN 多计。
3. 以上沿用 learning.education_service 已学来源页的正式绑定原则。拒绝缺边、失效、撤销的新增发生，不按整批最终 state 或是否存在 review_id 过滤已成功片。既有活动考点与 KnowledgeObservedPoint 属于外层过滤。查询每张关系显式约束已有租户列，字符串 ID 的大小写、尾空格反例双库验证。旧证据的有效性仍由原读写/清理政策管理。若存在失效的新边且独立旧证据仍在，L 仍保留其旧贡献，禁止用新边扩大旧数据删除范围。
4. 返回 `|L| + |N 中不在 L 的发生|`。NOT EXISTS 使用上方回调，不能只按题号、support、内容、point 或 knowledge 去重。跨点独立计数。只在已限制的 50+1 行和每知识前三个预览上求值。相关子查询本身的行扫描也要验，不得以一次网络往返代替查询计划证明。

## 9. 待批路径与回退

- 00 只拥有本合同稿与证据。04 承接 knowledge/observed_queries.py 及其两个 _source_count 调用、learning/education_service.py 的固定提供函数、tests/integration/test_education_confirmation.py。10 仅在 bootstrap/app.py 注入并于 tests/integration/test_education_end_to_end.py 覆盖实际装配。其余文件只读。tests/integration/test_focused_review.py 是原门槛，原样运行。若需额外索引、工厂文件或权限先另审。
- 不动 planning、reporting、旧题单、旧 Evidence、注册迁移或 00 公共 DTO。实施前须分别记录 04、10 具名路径及批准。实施后由主会话合并 Feature、Behavior、Architecture、测试和发布事实。回退必须匹配真实 schema 与数据，已存在新来源时不得拔掉函数后假装旧计数正确。先停止受影响写入并恢复能正确双读的版本，或明确报告读取不可用。无实际回退、迁移或发布授权。

## 10. 验收矩阵

| TP | 实际需验证的可证伪条件 |
|---|---|
| CNT-01 | 真实旧证据独有、新来源独有、空、同发生多 support/多 fragment、跨表重复与另次发生。例 L={a,b}、N={b,b,c} 得 3。相同知识不同点独立。核对详情和卡片中的 source_count，同时检查总点数、身份、顺序与游标。 |
| CNT-02 | 同家庭不同孩子、异户、错科、错身份、大小写及尾空格、断提交/记录/受理绑定、inactive、新旧同发生、无点、补录、部分已提交、不同批重试。旧读不减少，越权不增加。覆盖真实正式事务提交、未提交及回滚读隔离。 |
| CNT-03 | 0035 真实无新表、缺 readiness、False、True+函数、True+缺失/错型、工厂重配置、双应用隔离。旧态捕获 SQL 无 edu 表名，缺装配不伪装 0，外部不能注入函数。 |
| CNT-04 | 现有考点路由、planning 两处与 reporting 聚合经实际装配核数，空页、过期游标、50/51、170 知识×3、340 卡片、同知识重复、非 canonical、旧 cn 与新 cn2。只读，禁止影子写、更新版本、反馈或计划。 |
| CNT-05 | SQLite 与 MySQL 5.7 同版。保留 focused_review 的 5 万点、详情 3 / 预览 3 / 合计 6 SQL、样例响应 <24000 B、耗时 <10s、无窗口、旧索引断言。新增侧验证 1/100/10000、同点多支持、同知识大历史、同一考点分摊多知识，捕获 EXPLAIN、实际语句与扫描范围。额外覆盖满页和全链预算，不替代 10-TP-04。 |
| CNT-06 | 检查 ix_kobserved_scope、ix_kevidence_scope、uq_kobserved_evidence、ix_edu_occurrence_sources_point、uq_edu_events_occurrence、ix_edu_save_lines_scope_occurrence_id 及正式记录 PK，确认先有界再关联，避免跨户扫表和无界临时物化。索引存在不代表计划达标。静态类型、架构 DAG、故障回退和新上下文独立实现 Review。 |

以上全部运行时 TP 均 **NOT_RUN**。本轮仅只读核证，未制造 Red，未批准实施、关单或发布。
