# C04 已观察考点来源数兼容候选

2026-12-12 · PROPOSED，仅供主会话评估和具名修订。**未获批，不得据此实施或开启**。当前 knowledge.observed_queries._source_count 只数旧 KnowledgeObservedEvidence 的不同 occurrence_id。新正式边存 edu_occurrence_sources，已学来源页可读，旧卡可能显示 0。旧证据表不写伪造 detail 或重复保存儿童原文。

## 最小落点和合同

- 10 在 bootstrap/app.py 的 session_factory.configure(info=...) 现有构造处注册固定 education_point_count，遵守原 schema readiness。04 仅在 knowledge/observed_queries.py 的 _source_count 与其两个调用处传入 db。knowledge 不导入 learning，也不访问其他域私表。
- 04 在 learning/education_service.py 实现 education_point_count(family_id: str, child_id: str, knowledge_id_expr, point_id_expr, already_counted) → SQLAlchemy 只读 ScalarSelect。表达式仅为服务端当前受限页的 id 列或已授权常量。already_counted(occurrence_id_expr) → EXISTS，由 knowledge 提供同 S、knowledge、point、occurrence 旧证据谓词。返回 SQL 标量，不执行 SQL，不返回 ORM，不传外部条件或文本。只允许此固定用途，禁止新写权限、动态插件及用户 SQL。
- 现有旧 COUNT(DISTINCT occurrence_id) 加新 COUNT(DISTINCT occurrence_id) WHERE NOT EXISTS 同一旧证据，避免同次多证据和过渡期双写重复。新统计按 S + point 过滤真实 occurrence_sources，要求同 S 有效 event、确认的正式 occurrence → knowledge 和 record，同家庭、孩子、科目、submission、identity_key，失效/补偿边不计。旧表继续使用原索引和投影。db.info["education_schema_ready"] 非 True 不拼新 SQL，0035 完全走旧路径。已就绪但缺装配须作为装配错误单测，不能静默少报。
- 现有调用链不变。knowledge/review_router.observed_points → observed_points_page（≤50+1），planning/service.py 两处及 reporting/service.py 汇总 → decorate_cards（≤170 个知识，卡片≤340，预览每知识≤3 点）。均 3 SQL/页，不额外逐行往返，不改反馈或排期。10 负责集成验证，无需改 reporting 或 planning。
- 候选索引为 ix_edu_occurrence_sources_point(S,point_id)、uq_edu_events_occurrence(S,occurrence_id)、knowledge_occurrences/knowledge_items/learning_records 主键、uq_kobserved_evidence(occurrence_id,point_id,fragment_key) 和 ix_kevidence_scope。显式 correlate_except 固定内外关系。SQLite EXPLAIN QUERY PLAN、MySQL 5.7 EXPLAIN 验证相关子查询在选定页之后运行、不会整表扫描，不新增临时全库去重。未实测，不能视为已达到预算。

## 验收及替代

1. 同一 occurrence 两条支持计 1，同一 occurrence 同点旧新两种证据计 1，另次学习再加 1。同一知识不同点互不增加，其他家庭/孩子和无权记录不得计数。
2. 旧证据独有、新证据独有、失效事件、无关联记录、空页、旧游标、满 50/51 与 170×3、卡片重复投影、跨家庭同名、0035 无新表均覆盖。检查调用方返回值、SQL 次数、索引和字段，不仅比较模拟调用。
3. 备选为只读批量计数端口每页额外 1 条 SQL，至多 510 个已授权二元组，需重新核参数上限和页预算。直接从 knowledge 导入 learning 会形成环，复制 legacy evidence 会制造非真实来源，均排除。
4. 新跨域端口需主会话确认具体批准后实施，未有批准前保持本候选和现状差异。独立审查、真实规模及生产验证 NOT_RUN。
