---
id: "REG-20261212-EDUCATION-CORE-BOUNDARIES"
type: regression
created: "2026-12-12"
updated: "2026-12-13"
status: draft
kind: behavior
owner: EDU-00 / EDU-01 / EDU-02 / EDU-03 / EDU-04 / EDU-05 / EDU-06 / EDU-10
issue: docs/quality/issues/ISS-20261212-EDUCATION-MATERIAL-COMPLETENESS.md
bad_revision: "25412ff2 plus frozen review manifests below"
fixed_revision: "PENDING: final version-bound independent re-review"
test_path: tests/integration/test_material_analysis.py
command: "PENDING: final per-domain version-bound commands"
red_evidence: specs/evidence/education-20261212/REVIEW-EDU-01-IMPLEMENTATION-R1.md
green_evidence: "PENDING: final implementation and re-review evidence"
reviewer_fixture: "N/A: behavior only"
reviewer_evidence: "N/A: behavior only, no human-approved reviewer evaluation labels"
quarantine_reason: N/A
quarantine_until: N/A
retirement_reason: N/A
---

# Education 核心边界回放

[恢复回执](../issues/ISS-20261213-EDUCATION-RELEASE-RECEIPT.md)使用临时版本记录和发布替身验证。合法大小限 1 至 1,500,000 的整数，缺值、0、超限、布尔、字符串及同一版本大小矛盾都应在写入或早退前停止，不发起平台请求。

正文授权另加[教育字词表反例](../../../specs/evidence/education-20261212/REVIEW-EDU-CONTENT-READ-DESIGN-R3.md)。同一孩子、正式发生、知识和正文均保持，只将关联成员换到不同册或不同单元。必须拒绝错挂，保留已停用科目的合法历史，不能通过额外逐项查书放宽原预算。

[协调会话定向复验](../../../specs/evidence/education-20261212/PRIMARY-SQLITE-01.md) 20 项通过，限该次 SQLite 快照。以下各项独立核实。

- [正文授权](../issues/ISS-20261213-EDUCATION-CONTENT-VISIBILITY.md)覆盖同成员降权、旧副本被覆盖、只确认新版、未决与已确认共享、跨页与停用科目。查看者不得读编辑副本，必须保留真实已确认关系。聚合读取测试通过不能覆盖正文分片。
- [健康检查交错](../../../specs/evidence/education-20261212/REVIEW-EDU-10-BACKEND-R2.md)在复检前中后各建会话。以真实旧 worker 配合模拟存储核新版作业与媒体不受影响。检查失败后旧会话不能在恢复后重新生效。兼容列非空默认值须拒绝，合法旧草稿创建和原键重试保持。
- [错题复评](../../../specs/evidence/education-20261212/REVIEW-EDU-05-IMPLEMENTATION-R2.md)补依赖图示但图字段省略或明确不存在、重复父题在两媒体各自定位。缺图零求解零入库，同格只保留一份作答与两份来源，另格仍分开。
- [学习宿主复评](../../../specs/evidence/education-20261212/REVIEW-EDU-07-IMPLEMENTATION-R2.md)补跨卡冲突、重新保存、余量已过期、取消响应丢失后隐藏、已见逐项回执在重放中被替换。

[撤回并发](../issues/ISS-20261213-EDUCATION-WITHDRAWAL-SNAPSHOT.md)须在两连接 MySQL REPEATABLE READ 下验证等待家庭锁时已建立旧快照的请求。另一方提交追加或提交相同撤回后，原作答撤回不得删除新增项，同主体同键同摘要须回放原收据。客户端 409 重新应用答案不得改投不同作答。

07 [HOST-03 独立 R1](../../../specs/evidence/education-20261212/REVIEW-EDU-07-IMPLEMENTATION-R1.md)要求组合重放编辑返回后切到合成预览并隐藏或卸载，状态立即清空且回收临时文件。另验同主体冲突编辑、补录超时原键、错项成功、未知余量、跨成员考点分页、旧版已学来源、viewer 与归档矩阵、三时区跨日。原 49 个定向正例不能取代八个反例。

10 的[启动与快照问题](../issues/ISS-20261213-EDUCATION-SCHEMA-AND-SNAPSHOT.md)按[独立后端 R1](../../../specs/evidence/education-20261212/REVIEW-EDU-10-BACKEND-R1.md)重放。迁到 0037 后仅在隔离库模拟输入表或登记片表丢失，检查启动拒绝、结构未被自动补齐、旧 worker 未领取新版任务。另验登记 revision 类型漂移和额外唯一约束。SQLite WAL 双连接在读批次与计数之间完成确认或取消，仅允许全旧或全新快照。双库、正常升级、0035 兼容与独立复评均须留证。

[匿名评测固定分组](../../../specs/evidence/education-20261212/EDU-10/EVALUATION-GROUPS-06.md)以两页合成批次验证重新排序后重算摘要、换编号重复计分、缺失或更改分层均阻断。同一运行多投影只计一次用量。该检查不证明真实金标或计费完整。

此REG为draft，汇总已复现问题与实际测试入口，不计固定版本Green、人工金标或审查器评测通过。合成SQLite、临时MySQL须隔离，关闭真实worker/通知/模型/儿童图外发并回收临时实例；真实清理、云迁库与付费未授权。

| 领域 / 坏版本清单 | 不变量 / 现有测试入口 |
|---|---|
| 01 implementation-03c 48240711 / 04消费 | EDU01-R1-01..04：父题白名单、明确空白、正常retry入队领取；硬上限/未知工作未完时零正式学习/复习/自动根。test_material_analysis.py 的 locator_to_mistake_check_preserves_authority、budget_boundary_is_terminal、continuation_stops_later_location、retry_unknown_location_via_learning_submit、location_proof_covers_exact_sequence_lease_and_input、unsealed_ready_is_not_automatic、cumulative_call_time_and_token_caps_keep_known_work；test_education_confirmation.py 的 partial_analysis_is_never_auto_confirmed_without_complete_work、automatic_receipt_resume_must_recheck_unfinished_analysis、auto_refuses_ready_batch_without_sealed_location。03已登记目标漏传仍同根待修。 |
| 05 REVIEW-02 e192fc4c | EDU05-R1-01..07：重号不扩权、图存疑零求解零保存、父不是作答、同事件不重复、依据历史可回看、明确补选与字节/SQL预算。test_education_mistakes.py locator_chain_*、parent_can_explicitly_restore_verified_exclusion_only_once、education_read_budget_exact_sources、education_read_budget_long_chinese_group_pages、reencoded_pixels_same_shanghai_day_require_explicit_second_event。AI参考载体另待具名批准，不将关闭分支当已交付。 |
| 02 IMPLEMENTATION-02 58883818 / 03 review-local-04 a0b41e6d | EDU02-R1-01/02/03/05、EDU03-R1-01/02、R2-01：任务/内容/条件/原子粒度、逐题正文证据、父题教材及异文；原取材关联仍有效不得重抽。test_knowledge_content_templates.py、test_ordered_knowledge_collections.py、test_education_curriculum_resolution.py、test_education_textbook_resolution.py、04 each_question_must_support_goal_before_formal_creation / poem_text_conflict_cannot_hide_under_one_version。 |
| 00 implementation-03-math 147ed007 | I01数学/标签结构和空白等价逐字回读，I02UTC端点，I03非saved无正式ID，I04控制符。test_education_contracts.py及02/03/06真实四边界；共用函数不是通过证据，I01第3轮仍未解决。 |
| 06 review-local-04 f071b444 | EDU06-R1-01/02/03/05：当前视图恢复、撤回后仅明确再决定、原冻结全范围/尾项重算、实际取消签发版；已存20项保留、历史收据不授续写。test_textbook_backfill.py、04 backfill_parent_receipt_replay_and_chunk_rollback；覆盖101/123、明细替换/缺失/换序/外部时钟/宿主全批发布。 |

坏版本原件、精确命令/数量/环境/漂移及实际Red见 [00 R2](../../../specs/evidence/education-20261212/REVIEW-EDU-00-IMPLEMENTATION-R2.md)、[01 R1](../../../specs/evidence/education-20261212/REVIEW-EDU-01-IMPLEMENTATION-R1.md)、[02 R1](../../../specs/evidence/education-20261212/REVIEW-EDU-02-IMPLEMENTATION-R1.md)、[03 R2](../../../specs/evidence/education-20261212/REVIEW-EDU-03-IMPLEMENTATION-R2.md)、[05 R1](../../../specs/evidence/education-20261212/REVIEW-EDU-05-IMPLEMENTATION-R1.md)、[06 R1](../../../specs/evidence/education-20261212/REVIEW-EDU-06-IMPLEMENTATION-R1.md)。部分stdin探针没有独立可执行归档，owner必须补修前行为测试和版本EVD；导入/夹具/环境超时不是业务Red。

当前缺最终实现与消费者完整哈希、所有原反例Green、独立复评和最终精确命令，保持draft，owner补齐后才评active。现有材料、错题、解析、DTO、补录、取材ISS各自保持实际状态。真实66图独立人审/三轮效果、原生、全规模双库、云交付分别验，不用机制合成测试代替。

06[独立R2](../../../specs/evidence/education-20261212/REVIEW-EDU-06-IMPLEMENTATION-R2.md)已验证本域R1-01/02/03/05 fixed，42/42快照稳定，27项及重叠7项通过、额外原签发登记移植与投影后异常原子回滚通过；共享I01仍MAJOR且跨域依赖变化，不提升本REG为最终Green。08[独立R1](../../../specs/evidence/education-20261212/REVIEW-EDU-08-IMPLEMENTATION-R1.md)新增甲归档回落乙后旧题窗口、history/新增作答owner错配、上海日、真实分组与双宿主依据展示反例，已转修且原件保全。实际新用例与最终同版命令待owner补齐。

01[独立R2](../../../specs/evidence/education-20261212/REVIEW-EDU-01-IMPLEMENTATION-R2.md)新增零题全失败重领后扩范围和混合超时/硬限漏续点，07版[独立R3](../../../specs/evidence/education-20261212/REVIEW-EDU-01-IMPLEMENTATION-R3.md)已限定APPROVE，48/48同版、54通过1排除，真实六种排列/三种重领探针。仓库新增mixed_failures_preserve_hard_boundary、zero_question_retry_never_grows_registered_set、running_then_mixed_failure_zero_or_existing_boundary。01局部Green不将总REG提升active，其他域/真实执行器/交付仍缺。

08[独立R2](../../../specs/evidence/education-20261212/REVIEW-EDU-08-IMPLEMENTATION-R2.md)原四项fixed，组目录partial；新增历史精确读失败误翻页重复、次页concept名称返回丢失、混合题最新manual被误作整题legacy开放必败PATCH/DELETE。FIX06仅前两项作者修复，题级权限投影和真实组目录待具体批准，不消耗最后R3复验未实施新合同。需覆盖冷重开、追加/撤回/并发、纯旧保编辑删除、混合保逐次、失败不越页和旧窗口不泄露，禁止无界扫历史推断权限。
