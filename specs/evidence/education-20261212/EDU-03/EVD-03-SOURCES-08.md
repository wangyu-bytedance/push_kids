---
created: "2026-12-13"
updated: "2026-12-13"
type: evidence
status: partial
owner: EDU-03
---

# 08 · 任务原文与物理来源的共同核验

EVD-20261213-EDU-03-SOURCES-08，R3，03-TP-02/03/05。依据[执行记录](../../../education/EDU-SESSION-EXECUTION-20261212.md#全目标证明的终态与恢复边界)和 [02 独立 R2](../REVIEW-EDU-02-IMPLEMENTATION-R2.md)的来源反例，延续 [03 独立 R2](../REVIEW-EDU-03-IMPLEMENTATION-R2.md) EDU03-R1-02 和 EDU03-R2-01。未改变公共 DTO、路由、表、来源权限、签名和事务所有权。

- spec_revision [EDU-03-SPEC-02](../../../active/EDU-03-CURRICULUM-RESOLUTION.md) 41275b0f0076ec15d22fcd032e5bbb2a2edeaa46c009974e43845d0be1b934d0。subject_revision 为 25412ff2605562e52ea65b0aff6e299669c12f8b 加 [08e 六文件清单](implementation-local-08e.sha256) 98660689c5b8c228c921d9c5e36fb5d77999bf5b380d7402f0ad34cad87ef569，含未跟踪的 education_targets.py 和两个测试。Spec、证据及历史原件另入总清单。
- [07 评审清单](review-local-07.sha256) 5eeace1a9caee0f12e2b7837ed89c1867c076b5e53025940b4f12a1160a2bce2，改前已留[封存副本](reviewed-local-07/replay.sha256)，复核 111/111。对照 07 的 git diff --no-index --numstat，textbook_chapter.py +12/-7，textbook_definitions.py +2/-9，test_education_curriculum_resolution.py +70/-1，test_education_textbook_resolution.py +235/-24。目录与目标表服务没有变动。

## 核验边界

- 03 的 _evidence 先核 01 提供的真实节点、题键、引文坐标、直接父边、学科和显式教材冲突。仅本题直接证据参与确认。不可遗漏题干、指令、家长订正和非词义任务的直接图示，作答及批注不能当任务。图源 ID 必须落在实际 diagram 角色。02 一次接收完整 source_id → (question_id, quote) 映射，在内部逐题核对。04 在发布与提交时重取本题实际边，03 的 _definition_facts 在预检及确认分别核验内容、完整来源映射及语义，旧 Word 参数仍限 Word 且互斥。
- 数学合成原件先固定为带 A──B、线段 AB、共线和端点条件的一行文本图示。sample 的 s 引用实际区间。seed 使用两行材料，s1、s2 分别绑定两题和两个独立起止偏移，提案列明两个图源。旧裸指令保留为反例，另核 AC 错边和缺少关系。相向相遇原题保留“相遇”关系，未明示匀速。无真实图或外发。
- 只见题名时采用空诗行，正文核对使用真实独立任务源和连续两行原文。逆序、虚构、错源和跨源拼接不登记。05 的 80 行两片曾仅凭题名获得建议，该语义结论已失效。现在存取完整仍拒绝无原文正文，单独断言末片被改或丢失命中摘要检查，恢复原件只恢复可读性。
- material_analysis/contracts.py 的 ImageRef、FieldValue、SourceSnapshot 记录页、变换、框、可空引文和字段状态。material_analysis/evidence.py 的 validate_source 核对文字原区间或图页版，validate_fields 对图示不要求字段与拼接引文相等。没有独立的逐边清晰度和关系证明。knowledge/content_contracts.py 的 visible_edges 与 relations 属候选，不能凭“图一”或角色证实。结论已转 10 和主会话。

## 真实失败与版本

```bash
.venv/bin/python -B -m pytest -p no:cacheprovider tests/contract/test_education_curriculum_resolution.py::test_open_targets_use_only_frozen_public_scope tests/integration/test_education_textbook_resolution.py::test_first_confirmation_is_scoped_reusable_and_atomic tests/integration/test_education_textbook_resolution.py::test_old_pending_cannot_register_different_task tests/integration/test_education_textbook_resolution.py::test_complete_poem_requires_intact_bound_tail_on_each_read -q --tb=line
.venv/bin/python -B -m pytest -p no:cacheprovider tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py -k 'selected_excerpt or unillustrated_text or poem_body_requires_ordered or complete_poem or old_pending or first_confirmation_is_scoped or open_targets' -q --tb=line
.venv/bin/python -B -m pytest -p no:cacheprovider tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py tests/integration/test_education_confirmation.py -k 'selected_excerpt or unillustrated_text or poem_body_requires_ordered or complete_poem or old_pending or first_confirmation_is_scoped or open_targets or poem_formal_save or each_question_must_support or confirm_one_new_definition' -q --tb=line
.venv/bin/python -B -m pytest -p no:cacheprovider tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py tests/integration/test_education_confirmation.py::{test_poem_formal_save_requires_ordered_lines_from_the_named_source,test_each_question_must_support_goal_before_formal_creation,test_confirm_one_new_definition_links_exact_occurrence_and_receipt,test_registered_target_cannot_disappear_from_complete_analysis} tests/integration/test_education_end_to_end.py::test_target_plan_cannot_finish_a_staged_prefix -q --tb=short
.venv/bin/python -B -m pytest -p no:cacheprovider tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py -k 'conflicting_instruction or unillustrated_text or complete_poem or selected_excerpt or poem_body_requires_ordered' -q --tb=line
.venv/bin/python -B -m pytest -p no:cacheprovider tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py -k 'conflicting_instruction or diagram_role_alone or unillustrated_text or complete_poem or selected_excerpt or poem_body_requires_ordered' -q --tb=line
```

1. [初始基线](pre-guard-08.sha256) 第一条退出 1，3 failed、6 passed。原样例将不含正文的题名当作诗行依据，且相遇题声称无据的匀速。此时 02 在更新，结果仅作历史对照。10 反馈的 HTTP 409 留给 10 在其版本复核。
2. [改生产前](red-sources-08.sha256) 02 a0ae7c1d、04 dd684857，已换真实图示和诗行。第二条退出 1，4 failed、15 passed、104 deselected。逐题丢失键使数学正例、仅忽略批注的正例、双题首次确认和合法同源诗被拒。03 改为传完整映射后第三条含 04 的双题和诗行正式写入，退出 0，27 passed、166 deselected。
3. [08a](implementation-local-08a.sha256) 第四条退出 0，136 passed，16.91 秒，[依赖](dependencies-08a.sha256)前后 50/50。保留当时[契约测试](reviewed-local-08a/test_education_curriculum_resolution.py.txt)及[集成测试](reviewed-local-08a/test_education_textbook_resolution.py.txt)。不覆盖随后发现的全选相反指令。
4. [08b](implementation-local-08b.sha256) 第五条退出 1，3 failed、14 passed、112 deselected，[依赖](dependencies-08b.sha256) 50/50。候选遗漏相反指令已拒，但同时选入相反指令仍可接受。02 6c7a7732 下同一命令退出 1，2 failed、15 passed、112 deselected，[08c 依赖](dependencies-08c.sha256) 50/50。三种全选相反指令已拒，裸指令伪图和缺共线两例却仍触发目录读取。
5. [08d](implementation-local-08d.sha256) 在原反例上补无目录的实际旧提案确认路径。第六条退出 1，4 failed、16 passed、112 deselected，[依赖](dependencies-08d.sha256) 50/50。两类文本图源缺证各在目录和无目录路径失败。独立探针见[合成复现](PROBES-08.md)，不以旧版通过覆盖新版错误。
6. [08e](implementation-local-08e.sha256) 仅在[08d 集成测试](reviewed-local-08d/test_education_textbook_resolution.py.txt)基础上补任务和图源分别定位的“图一”负例与明示图示正例。02 45d13300 时重跑第四条，退出 0，147 passed，17.82 秒。03 生产和测试 6/6，[外部依赖](dependencies-08e.sha256) 49/50，tests/unit/test_knowledge_content_templates.py 在运行中变化，之后 02 生产也更新。此数不作为最新联合验收。08a、[08b 测试](reviewed-local-08b/test_education_textbook_resolution.py.txt)和 08d 的六文件按封存路径重定向校验均 6/6，08b 从 08d 反推原测试后核对 SHA 恢复。
7. 02 8d9ced55 下定向复验下方第一条，退出 0，38 passed、166 deselected，6.99 秒，[依赖](dependencies-08f.sha256)仍为 49/50，同一单测文件正在增补跨题图示与诗行反例。额外纯函数探针发现两道题仅第一题有图时错误接受，已交 02。上面数字仅适用于所列选择集。

```bash
.venv/bin/python -B -m pytest -p no:cacheprovider tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py tests/integration/test_education_confirmation.py -k 'conflicting_instruction or math_instruction_requires or diagram_role_alone or unillustrated_text or complete_poem or selected_excerpt or poem_body_requires_ordered or first_confirmation_is_scoped or old_pending or open_targets or poem_formal_save or each_question_must_support or confirm_one_new_definition' -q --tb=line
.venv/bin/ruff check apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py && .venv/bin/ruff format --check apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py && .venv/bin/python -B tools/check_architecture.py && git diff --check -- apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py specs/active/EDU-03-CURRICULUM-RESOLUTION.md
```

第二条在 08e 退出 0。六文件 Ruff 与格式、架构 5 策略 299 模块、已跟踪变更空白检查均通过。pytest 出现已有 FastAPI/Starlette TestClient 弃用警告。

## 08g · 收敛后的定向复验

03 保持 08e，02 content_templates.py 76aff4da3049d2ad94a183862fdb13913e2f98c1f69392579a19112e21b53a34。以下命令退出 0，50 passed、275 deselected，7.17 秒。仅有上述弃用警告。[依赖清单](dependencies-08g.sha256) f5ec0e4dd49a7ae22377526b6cfd24d5d0b475eb5deea7261df2bef5e286dc58，前后 50/50，含 01 节点与宿主、02 内容、04 正式保存、06 进度及 10 组装。实现 6/6。全量 147 没有在 08g 重跑。

```bash
.venv/bin/python -B -m pytest -p no:cacheprovider tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py tests/integration/test_education_confirmation.py tests/unit/test_knowledge_content_templates.py -k 'conflicting_instruction or math_instruction_requires or diagram_role_alone or unillustrated_text or complete_poem or selected_excerpt or poem_body_requires_ordered or first_confirmation_is_scoped or old_pending or open_targets or poem_formal_save or each_question_must_support or confirm_one_new_definition or no_question_borrows or copied_target_must or caption_alone_cannot or full_selected_context' -q --tb=line
```

按[复现命令](PROBES-08.md)重放跨题、三条全选冲突和四条几何样例，串行退出 0，依赖仍为 50/50。跨题单图 False、两题各有图 True。相反指令三例与裸指令、仅 AB 没有明示关系、错写 AC 三例都为 ambiguous，预检及旧提案首次确认均拒绝，零定义映射。只有 AB 与共线明示的正例为 needs_confirmation，明确确认后一个映射。另测真实图文分开定位时只有“图一”不能证明几何，完整图示与指令可以。各例无学习或复习行，隔离回滚。此结果只说明该固定版本的合成用例。

## 文档与门禁

核对 FEAT-001/017、BHV-003/004/005/014/022/032、Architecture 本地默认关闭、UI05 与发布手册。既有教材设置、旧 MCP 准入、正式写入归属与交付状态没有变化。本人只更新本 Spec §9、§16 和本域 EVD，公共正文由 10 与主会话合并。已知冲突限历史 05 的正文依据结论，本版已在 §16 说明替代关系，未重写历史评审。无界面或设计变更。

[问题记录](../../../../docs/quality/issues/ISS-20261212-EDUCATION-RESOLUTION-EVIDENCE.md)保持 open。00 的 I01 文字承载、02/04 共同依赖与最终版本尚待独立核准。未起最后一次 R3，仍 REQUEST_CHANGES。资源协调期间本 session 的全量 pytest、mypy、MySQL、HTTP 双库和原生套件 NOT_RUN，10 负责重任务。真实图片与模型、付费评测、真实全目录、MCP 外发、云部署和上传均 NOT_RUN，未启用生产执行器。EDU-03-SPEC-02 仍在 specs/active，APPROVED / LOCAL_PARTIAL / NOT_DELIVERED。
