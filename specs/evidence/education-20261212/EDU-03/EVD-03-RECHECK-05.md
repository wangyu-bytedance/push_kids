---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: partial
owner: EDU-03
---

# EDU-03 · R2 后的同题查证和知识定义复核

EVD-20261212-EDU-03-RECHECK-05。风险 R3。[独立 R2](../REVIEW-EDU-03-IMPLEMENTATION-R2.md) 为 REQUEST_CHANGES。[ISS-20261212-EDUCATION-RESOLUTION-EVIDENCE](../../../../docs/quality/issues/ISS-20261212-EDUCATION-RESOLUTION-EVIDENCE.md) 仍 open，等待主会话的独立第三轮。仅合成内容、内存 SQLite 和本地公开目录快照。

## 审查对象

- spec_revision [EDU-03-SPEC-02](../../../active/EDU-03-CURRICULUM-RESOLUTION.md) 6cce83d7f00417e9497197b131f0d94e753d259f3285ff4008cc4eb0ed89eba8。原批准内容不改，§9、§16 记录实际落点与 R2 事实。EDU-CONTRACTS-02/03 冻结清单分别复核 6/6、7/7。
- subject_revision 基线 25412ff2605562e52ea65b0aff6e299669c12f8b 加[六文件清单](implementation-local-05.sha256) 0a5747f9467fa8f4330dbe60f424484c16b5a0e12639a8bcdd7555338f46fb2a。包含未跟踪的 education_targets.py、两个测试文件，另有本 Spec 及 EDU-03 证据目录。修改前核对 [04 送审清单](review-local-04.sha256) a0b41e6db6714aeee14d4608a8469ef50d3629489311c139a9d64dca44189759 共 65/65。复制当时六文件和 Spec 字节后，[原件重放](reviewed-local-04/replay.sha256) 65/65。共享依赖随其他 owner 演进，旧清单只证明当时版本。
- 相对 04 原件的 git diff --no-index --numstat 为 textbook_chapter.py +117/-37、curriculum_kebiao.py +14/-4、textbook_definitions.py +42/-19、合同用例 +46/-1、集成用例 +442/-22、Spec +8/-7。education_targets.py 未改。无新 DTO、表、路由、外部工具、独立事务、身份权限或数据迁移。

## 根因与对照

| 审查项 | 漏检原因与改动 | 可观察结果与反例 |
| --- | --- | --- |
| EDU03-R1-01 / TP-02、03 | 只看子题本地来源遗漏了同一材料的直接父边。10 resolution_questions 以 actor / 输入 / 材料版 / 提案版 / 决定版读取 01 get_context。03 接收按子逻辑题键投影的 shared_sources，核对原父逻辑题键、共享边集合、角色、文本区间或页版本。父子同片时核对父节点与投影。只继承直接父 stem/diagram 的教材上下文，不把父来源变成子目标的直接支持。 | 真实 insert_nodes 分片落库后覆盖合取、仅子、另片取父、受限投影。显式错版 scope_conflict，06 无建议章、无来源目标且不完整。缺声明证据时不查目录，不给建议和覆盖。错父、重复、伪引文、错版、混入原答均拒。匹配教材即使另有同页错版邻题、父答案或批注仍可用。 |
| EDU03-R1-02、EDU03-R2-01 / TP-03、05 | 仅类型、字面包含或相同 key 不能确认任务。解析、预检和首次确认复用 02 target_supported 且按题单独调用。04 核真实范围及支持边并传 target_sources。03 要求全部支持 ID、全部题键对应，每题至少一段直接依据。旧 word_sources 仅限 Word 且互斥。 | 词义正例可确认，与例句朗读、冠词、单复数、否定义项分开。认读字、篇名、许可与能力、相向与追及做同类正反对照。旧待确认建议在首次写入前重验。缺第二题证据、混题、错误或多余来源不得创建映射。仍保留 R1-03 考点等价和 R1-04 旧端升级路径。 |
| EDU03-R2-02 / TP-01、02、04 | 旧正则把比较符当作标签。目录、课标与旧课次纯文本使用 00 validate_plain_text，同时保留公开证据的指令、URL 与隐私诱导检查。 | 五种 ASCII 比较式和全角对照原样进入 03 目录，在同册核对另一目标，由 06 校验原摘要和章。标签、属性、URL、工具指令及隐私诱导仍拒。 |
| 同批长诗 / TP-03、05 | 单个 ContentView 只是一片。多片解析仅接受受信宿主的 02 read_complete_content 返回值，重分片比对首片及片数，全行来源必须属于目标。预检和确认分别用原首片与同事务整篇核验摘要，再复算语义。 | 80 行、两片正例。仅首片、截短全文、末行越界来源、准备后末片被篡改或删除均拒。回滚恢复完整内容后才能写入映射。未放大单片传输上限。 |

## 运行与版本边界

变更前按 [Red 输入](red-05.sha256) 核对。合成英语探针在 02 395af393 时，朗读、冠词、单数与真词义均建立同 key 的映射，复数已拒。换 02 81dc7714 后四个反例均不建映射，真词义保留。仅属 02 依赖变化。02 整篇可读时，旧 03 仍拒合法多片，且会允许第二题依据不符的数学预检。每例隔离并回滚，零外呼和正式学习行。仅记录合成数据，不保存真实题面或原始响应。

```bash
uv run --frozen pytest tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py -q --tb=short -k 'checked_parent or public_text or requires_direct_support or old_pending or complete_poem or unproved_word or word_proposal'
uv run --frozen pytest tests/integration/test_education_textbook_resolution.py -k 'checked_parent and shared_' -q --tb=line
uv run --frozen pytest tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py -q --tb=short --tb=line
uv run --frozen pytest tests/integration/test_education_textbook_resolution.py tests/integration/test_education_end_to_end.py::test_resolution_questions_include_only_direct_parent_sources -k 'checked_parent or resolution_questions' -q --tb=short
```

1. 首条退出 1，17 failed、26 passed、56 deselected。复看单行错误为 12 个行为失败（比较式 5、父边 6、缺直接依据 1），另有 4 个 target_sources 参数尚未接入和 1 个 (head, whole) 尚不能解析。五个接口缺项单独列出。已由新版 02 拦截的词义反例按 Baseline 记录。
2. 第一版修复后两文件 99 passed。01 增加受限父题投影，第二条 [引入前快照](pre-shared-05.sha256) 退出 1，共 6 个 shared_sources 参数未接入。接入后第三条退出 0，105 passed。真实 10 与 01 替代注入的共享来源后，第四条退出 0，15 passed、27 deselected，pytest 报告 26.55 秒。多会话资源拥堵下进程退出更慢。以上为中间版本。
3. 一次临时 Python 签名探针未加 PYTHONPATH，导入失败退出 1。以 PYTHONPATH=apps/api/src 重跑退出 0，两个入口均已导出 target_sources，已通知 10 转 04。静态检查在 105 项版本通过六文件 Ruff、format、四文件 mypy、架构 5 策略 297 模块及 git diff --check。后续按主会话资源协调不重跑全量或 mypy。

## 05 终验

以下命令单进程串行运行。新增手工对照先经 10 resolution_questions 和 01 get_context 读取真实合成父子关系。当 01 因父题不可读、所属科目不同而保留声明 ID 但不给共享引文时，03 返回 missing_material。父题没有可共享题干或图示时不推断邻题，子题自己的直接证据仍可用。

```bash
.venv/bin/python -B -m pytest -p no:cacheprovider tests/integration/test_education_textbook_resolution.py -k 'shared_other_subject or shared_unreadable or shared_absent' -q --tb=short
.venv/bin/python -B -m pytest -p no:cacheprovider tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py tests/integration/test_education_confirmation.py::test_aggregate_source_edges_and_draft_clock -q --tb=short tests/integration/test_education_confirmation.py::test_confirm_one_new_definition_links_exact_occurrence_and_receipt tests/integration/test_textbook_backfill.py::test_explicit_conflict_from_resolver_cannot_offer_backfill tests/integration/test_education_confirmation.py::test_each_question_must_support_goal_before_formal_creation tests/integration/test_education_confirmation.py::test_poem_text_conflict_cannot_hide_under_one_version tests/integration/test_education_end_to_end.py::test_resolution_questions_include_only_direct_parent_sources tests/integration/test_ordered_knowledge_collections.py::test_load_complete_poem_checks_digest_in_one_bounded_page tests/unit/test_knowledge_content_templates.py::test_direct_task_requires_one_verified_quote_in_each_question
.venv/bin/python -B -m pytest -p no:cacheprovider tests/integration/test_education_confirmation.py::test_aggregate_source_edges_and_draft_clock tests/integration/test_education_confirmation.py::test_confirm_one_new_definition_links_exact_occurrence_and_receipt tests/integration/test_education_confirmation.py::test_each_question_must_support_goal_before_formal_creation tests/integration/test_education_confirmation.py::test_poem_text_conflict_cannot_hide_under_one_version tests/integration/test_education_end_to_end.py::test_resolution_questions_include_only_direct_parent_sources -q --tb=short
```

- 首条退出 0，3 passed、41 deselected，4.29 秒。[前置清单](dependencies-pre-r3.sha256) 是 01 交接前的版本记录，不能用于证明 01 新过滤已运行。
- 第二条退出 0，118 passed、1 条 Starlette TestClient 弃用警告，145.29 秒。运行前后本域实施 6/6，[起跑依赖](dependencies-r3-start.sha256) 45/47 保持一致。生产文件均一致，变化的是 04 test_education_confirmation.py 和 01 test_material_analysis.py。后者用于 10 的材料夹具。该次 10 test_education_end_to_end.py 为 619685dc，6 个同科子题继承，14 个跨科子题不继承。运行结束后 10 又更新该测试文件。
- 故将 [交接依赖](dependencies-r3-handoff.sha256) 67d9b3bb4c824942d43cdac289d7df6d8053588893853ee9e116b9390562ca51 与起跑版本分开。此清单包含 01 父边与宿主读取、02 内容规则及完整读取、04 正式写入、06 目录与进度、10 受限分片和清理调用。第三条只复跑涉及变化的五个测试节点。

- 第三条退出 0，参数展开后 6 passed、1 条相同弃用警告，1.28 秒。运行前后交接依赖 47/47 相同。未将两次重复用例加总，亦未将第二条描述为在后一版整体重跑。
- 下列静态命令退出 0。六文件 Ruff 检查与格式通过，架构 5 策略、298 模块通过。git diff --check 只核已跟踪文件，未跟踪代码另用 Ruff 与 SHA 检查。Spec 和本 EVD 的 40 个本地相对链接均指向存在的文件。

```bash
.venv/bin/ruff check apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py && .venv/bin/ruff format --check apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py && .venv/bin/python -B tools/check_architecture.py && git diff --check -- apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py specs/active/EDU-03-CURRICULUM-RESOLUTION.md
```

## 验收与文档边界

- 03-TP-01..05 仅本地切片。当前由 10 集中串行安排重任务，原 306 邻域不能覆盖本次增量。MySQL 双连接、全栈 HTTP 字节与查询预算、跨实例重试及恢复、全量静态和全仓回归均未在本版运行。03-TP-06/07 真实 MCP、模型、真实材料、独立金标及三轮评测 NOT_RUN。未调用外部服务、未上传、未部署、未迁库、未操作真实清理。
- 按 diff 核对 FEAT-001/017、BHV-003/004/005/014/022/032、Architecture、UI05 及发布手册。教材证据、家长明确确认、孩子隔离和旧端兼容边界保留，不把局部解析器当成已开放的全链功能。无 UI、主题、迁移或部署差异。共享正文与 ISS 更新由主会话和 10 统筹，03 只修改自身 Spec 实际落点与状态及本域 EVD。Spec APPROVED / LOCAL_PARTIAL，保留在 specs/active。
