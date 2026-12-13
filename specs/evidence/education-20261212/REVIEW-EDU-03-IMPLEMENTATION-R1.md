# EDU-03 实现独立 R3 Review · R1

- Date: 2026-12-12；Policy: REVIEW-20261028-01；Result: **REQUEST_CHANGES**。
- Reviewer: 新上下文 `education_03_implementation_review`，实际 `gpt-6.3-astra` / `high`，只读；Recorder: 主会话转存回传。
- Scope: EDU-03-SPEC-02、EDU-MP-ARCH-01、获批合同 02/03 的本地实现六文件；不含未完成的整链、真实内容、目录接入或云交付。
- 4 个已确认问题：3 MAJOR、1 MINOR，Reviewer 判断均由新增路径引入。没有需要重新定义产品政策的歧义，按已批行为修复。

## 固定版本和并行变化

基线 `25412ff2605562e52ea65b0aff6e299669c12f8b`。原 [review-local-01.sha256](EDU-03/review-local-01.sha256) 摘要 `882079ada781e992ee9514a4c8d6f631b45caa780830f3ce55bbcb1c48b37c4c`，25/25；实现六文件清单 6/6。00 冻结 02/03 清单分别 6/6、7/7。原 EVD 摘要以 `4e05942b` 开头。

运行中 `education_targets.py` 由 `9e6949a8` 变为 `56f1f968`，集成测试由 `c0f36e60` 变为 `b352f2f0`。旧三份原文已保存于 [reviewed-local-01](EDU-03/reviewed-local-01/)，`replay.sha256` 摘要以 `997dc873` 开头，25/25；Reviewer 用原模块内存别名重放原 37 项。新增分页切片单独固定在 [review-local-02.sha256](EDU-03/review-local-02.sha256)，本轮不对它给通过结论，修复后 R2 必须覆盖。

依赖清单最终 14/18 匹配；变更为 content_templates、ordered_collections、material_analysis/contracts、material_analysis/models。原 37 项重放使用实际依赖，不能宣称历史 18 份全部未变；04 消费者也需新版本联验。

## Findings

### EDU03-R1-01 · MAJOR · 同题明示教材与设置冲突仍获教材资格

- 位置：`agent_processing/textbook_chapter.py:680`–695、850–860。
- 复现：原合成 sample 增加同题 instruction「人教版数学五年级下册。」，与原图示一并纳入目标；冻结设置为一年级全一册。
- 实际：返回 `verified_new / coverage_eligible=True / c1`；再调用 06 `verify_directory → propose` 得 `proposed/ch1`。
- 期望：合同 §6 与教材 ADR 要求有效材料范围与设置冲突时 `scope_conflict`、无教材覆盖资格，另一合法目标不受影响。
- 最小修复：03 对同题有效教材标注作版本、年级、册次冲突核验；补错版、错年级、上下册/全一册、无标注及 03→06 不产生错误进度。
- Status: pending；Owner: 03，06 联验。

### EDU03-R1-02 · MAJOR · 语法任务被首次确认成词义身份

- 位置：`textbook_chapter.py:691`–733；`knowledge/textbook_definitions.py:427`–454、560–589。
- 复现：唯一同题证据「把 apple 改成复数」，action 为改复数、boundary 为名词复数，内容给合法 `Word(lemma=apple,sense=苹果)`，无教材且补充开启。
- 实际：`needs_definition_confirmation`；确认后在隔离 SQLite 新建水果词义的 `edu-def-2` 定义与 reviewed 映射。没有学习/复习写入，但规范身份已错。旧 `_kind` 有语法保护，新路径未复用。
- 期望：合同 §4、FEAT-001 与既有教材语法回归要求对象和真实教学任务一致。
- 最小修复：03/02 共用任务对应校验，解析和首次确认都核；复数、例句附带词、无据词义待核且无映射；真正词义与独立任务保正例，验重复及不同孩子复用。
- Status: pending；Owner: 03/02，04/10 兼容调用。

### EDU03-R1-03 · MAJOR · 考点列表逆序误判无效证据

- 位置：`textbook_chapter.py:663`、`textbook_definitions.py:423`；04 `_load_members` 同类比较。
- 复现：同目标 p0/g0、p1/g1 都有相同合法来源，仅将 observed_points 顺序反转。
- 实际：`verified_new/True` 变 `ambiguous/invalid_evidence/False`。
- 期望：合同 §3.2 不允许模型顺序改变身份或丢考点；保留登记顺序与真实来源关系。
- 最小修复：02 提供稳定纯比较规则给 03/04，按登记序、code、support_group、来源集合比较；仍拒重复、缺边、交换来源或改规则。补列表/组内来源乱序及真实错源反例。
- Status: pending；Owner: 02/03/04。

### EDU03-R1-04 · MINOR · 合法 v2 建议令旧候选读取误报存储故障

- 位置：`textbook_definitions.py:528`、560–579 与旧 `_candidates → _registered` 的 141–184、259–264；旧 `learning/textbook_resolution.py:29`、67 仍调用。
- 复现：隔离 SQLite 同名「数线段」建议，新增合法 v2 前是 `unregistered_identity`，之后相同或其他目标变 `history_unavailable`，无数据库故障。
- 最小修复：明确版本识别和兼容投影；可无损复用已核映射，否则明确升级/复核，不得过滤 v2 后当无候选。回放旧建议、选择、收据和真实存储错误。
- Status: pending；Owner: 03，04/10 兼容。

## 逐文件必要性、放置和冗余

| 文件 | 动作 | 结论 |
|---|---|---|
| agent_processing/curriculum_kebiao.py | modify | necessary/correct：公开目录端口、摘要、章序/游标；默认 unavailable，无新工具。 |
| agent_processing/textbook_chapter.py | modify | necessary/correct：旧课次唯一定位、连续引文、新目标解析；含 01–03。 |
| knowledge/education_targets.py | add | necessary/correct：targets/support 与来源边、有界读；依赖 01 已核物理行与 04 再核，不独立授予授权。新增分页另评。 |
| knowledge/textbook_definitions.py | modify | necessary/correct：私有定义/映射属于知识领域并在调用者事务写；含 02–04。 |
| tests/contract/test_education_curriculum_resolution.py | add | necessary/correct：真实 MockTransport/合成查证；需补 01–03。 |
| tests/integration/test_education_textbook_resolution.py | add | necessary/correct：SQLite、回滚、租户与禁止副作用；需补 02–04。 |

无确认的可疑、无关、错放或可安全删除文件。旧课次与新目录合同不同，兼容共存有依据，需修正版本读取。未见新增工具、网络回退、反向依赖或正式学习写入。输入 proposal_revision 的封装仍交 01/10 集成复核，未定为第五个缺陷。

## 实际验证、文档和保留项

- Reviewer 仅使用隔离 SQLite、合成内容和模拟传输；邻域 pytest 退出 0：268 passed、1 warning，含并行变化，不能替代作者 263 的原快照。
- 原测试内存重放首次因 pytest 载入新版模块缺 `read_points_page` 收集退出 2；改用原模块别名后退出 0：37 passed、2 warnings。四组独立探针均复现，SQLite 回滚。
- 实测架构检查通过：5 policies、287 modules；六文件 Ruff check/format、git diff --check 均 exit 0，仅对应执行时版本。未独立回放历史 Red，未另跑 mypy/全仓/真实 DB 并发规模计划/真实 MCP/模型/金标三轮/完整接线/发布恢复。
- 既有 Feature、BHV、架构 ADR 和教材语法/批次版本/MCP 日志回归已核相关规则；FEAT-001 语法分离应修实现。新服务、默认目录限制和旧课次收紧的当前事实仍由 10 合并，不能宣布 READY/交付。
- Spec 仍 APPROVED / LOCAL_PARTIAL / NOT_DELIVERED，留 active。下一轮固定修复和新增分页的完整快照，复核 01–04及关联调用；独立授权、锁、取消、预算和跨重试整链仍需集成验收。默认最多三轮。
