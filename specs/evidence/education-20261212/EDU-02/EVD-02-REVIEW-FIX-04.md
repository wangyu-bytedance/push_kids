# EDU-02 审查后修复记录 · 04

- Evidence ID: EVD-02-REVIEW-FIX-04
- spec_revision: EDU-02-SPEC-02，02-TP-01…06。按主会话 2026-12-12 转交的 EDU02-R1-01…05 及[03 独立 R2](../REVIEW-EDU-03-IMPLEMENTATION-R2.md)关联项复核。R2 风险不变，未改模板字段、路由、授权或持久化。
- subject_revision: `25412ff2605562e52ea65b0aff6e299669c12f8b` 加[修复版清单](IMPLEMENTATION-04.sha256)。旧清单和[完整读取版本](EVD-02-REASSEMBLY-03.md)保留。reviewed-02 和 reviewed-03 各保存四个后续改动前的原始字节，归属不变。共享路径变化不追改旧清单。
- 环境同[实施基线](EVD-02-IMPLEMENTATION-02.md)，2026-12-12 上海时间约 23:17–23:32。所有用例使用合成记录、临时测试库与测试 provider。无儿童材料、外部模型或真实删除。

## 修复对应

[共同前提、写方和证伪矩阵](SEMANTIC-PREMISES-04.md)按开发协议 §8 记录。下面是 02 实现自验，独立复评仍需新上下文。

1. R1-01。原词元、译义、动作的子串共现不能证明教学意图。`target_matches_content` 检查词元和实际任务，词义要求明确的直接词条表达、匹配的动作和义项。复用既有 is_grammar_task，按完整指令验证词条关系，未引入单数和冠词负词表。认读、释义、解释、拼写、听写及中文词条有正例。双语例句、a/an、改名词单数、借别词释义、多任务和否定不能通过。开放语言表达不能从这些确定性规则直接推断时仍待核。
2. R1-02。`semantic_key` 传入 target 时统一调用上述对象与任务比较，错配不能取得签名。03、04 用 `target_supported(content, target, quotes)` 按题核已验证的引文，原文须直接支持对象、动作与必要条件。旧 word_target_supported 委托这一入口。保留单独按真正内容比较身份的能力，未把语义键当写入授权。清/晴、春晓/春日、许可/能力、相遇/追及、扩句/组句、条件矛盾、目标否定、指定英文结构被替换均有反例。诗的补写或默写观察范围不拆身份。数学原测试的“对象/目标”占位词替换为同一题型、动作和条件的真实合成描述，原先五类关系、动作、条件、未知图边和数字变化断言全部保留。
3. R1-03。`compatible_poem_texts` 在已核同键组内比较明确的有正文全文，按行 NFC，来源不同允许，正文冲突拒绝。已知全文时已见节选要能按连续行对应。缺全文时不猜测节选起点，不补写行。保留原语义键。上限 400，04 的 group_targets 和历史核对负责给出同一授权域的实际成员。
4. R1-04。仍由 00 的 validate_plain_text 单独决定文本边界。02 新增 `a < b 且 c > d`、`5 < x ≤ 9，y > 3` 及相似标签、附加真实远程资源或脚本的回归。保留原字，不在重组层另解码或改写。
5. R1-05。新读取继续按稳定顺序显示；旧选项重放按不超过 20 个原 first_order 和 content_id 对照实际仍可见的成员、出现关联和规范定义。新增排序靠前的 a0 不会抹掉原 o1 的选项。错配到另一成员、原关联撤销则拒绝。仍由调用方提供可信 previous。无持久请求入口，未占用旧题单字段，无法声称跨请求持久复用已接通。

## 先验失败与重试

```bash
uv run --no-sync pytest --noconftest -p no:cacheprovider -q --tb=short tests/unit/test_knowledge_content_templates.py -k 'incidental_word or registered_character or registered_sentence or registered_math'
env -u PUSH_KIDS_TEST_MYSQL_URL uv run --no-sync pytest --noconftest -p no:cacheprovider -q --tb=short tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py -k 'replay_rechecks_original or comparisons_separated'
uv run --no-sync pytest --noconftest -p no:cacheprovider -q --tb=short tests/unit/test_knowledge_content_templates.py -k 'intent_matrix or negation'
uv run --no-sync pytest --noconftest -p no:cacheprovider -q --tb=short tests/unit/test_knowledge_content_templates.py -k named_scope
PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false uv run --no-sync pytest -p no:cacheprovider -q --tb=short tests/contract/test_education_contracts.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py tests/integration/test_education_confirmation.py -k 'word or point or poem_text_conflict or markup_and_remote or comparison or reordered or confirm_one_new_definition'
```

- 第一项模板 `395af393…` 见 03 清单，测试 `b154bb6375af2422788322ad271e3ff38a4caa62cc00a4a9f74f8a18a3f146fb`。退出 1，10 failed / 42 deselected，含七个错误词义任务、字/诗、句式和数学错配。修改后 U0 52 passed，起初 E501 已拆行。接入共用真实引文函数后 53 passed。
- 第二项使用 03 版 ordered_collections、DTO `b4835d82…`、测试 `9c19315d…` 和 `21a5ad09…`。退出 1，3 failed / 65 deselected。改为查原内容边，并对首行青/红及节选做独立校验。加 `poem_body` 后 2 passed / 2 failed / 65 deselected，仅余 00 公共校验误拒两式，未在 02 旁路。
- 意图与否定组（模板 `066a2d15…`、测试 `1bb79a6f…`）退出 1，12 passed / 1 failed，实际“不要求认读清”仍可通过。修复后 U0 69 passed。具名范围用例（模板 `f634b70d…`、测试 `410eef87…`）退出 1，1 failed / 72 deselected，真实的补写第三句被拒。调整后 U0 73 passed。
- 下方整套命令初轮本域 82 passed、MySQL 13 passed。跨域 281 passed / 2 failed，00 标记边界在 x<b>bold 与 text<b>c 上漏拦。00 更新后加同类重组反例，本域 85 passed、MySQL 13 passed。下一次跨域 302 passed / 12 failed，分别为 03 目录比较 5 例、父题证据 6 例、首次定义逐题引文 1 例。上方最后命令在 03 对 target_sources 收紧、调用方尚未同步时 72 passed / 2 failed / 245 deselected，失败为重排考点的准备确认和 04 首次定义确认，已交 10 协调。阶段快照见 PRE-CROSS-A-04.sha256、PRE-CROSS-B-04.sha256。失败阶段未动他人文件或放宽证据。

## 修复版执行

```bash
unset PUSH_KIDS_TEST_MYSQL_URL
uv run --no-sync pytest -p no:cacheprovider -q --tb=short tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py; echo "combined $?"
uv run --no-sync ruff check apps/api/src/push_kids/knowledge/content_{templates,models}.py apps/api/src/push_kids/knowledge/{ordered_collections,review_material_contracts}.py tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py apps/api/src/push_kids/knowledge/education_router.py; echo "ruff $?"
uv run --no-sync ruff format --check apps/api/src/push_kids/knowledge/content_{templates,models}.py apps/api/src/push_kids/knowledge/{ordered_collections,review_material_contracts}.py tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py apps/api/src/push_kids/knowledge/education_router.py; echo "format $?"
uv run --no-sync mypy --follow-imports=silent apps/api/src/push_kids/knowledge/{content_templates,content_models,ordered_collections,review_material_contracts}.py apps/api/src/push_kids/knowledge/education_router.py; echo "type $?"
uv run --no-sync python tools/check_architecture.py; echo "arch $?"
git diff --check -- apps/api/src/push_kids/knowledge/content_{templates,models}.py apps/api/src/push_kids/knowledge/{ordered_collections,review_material_contracts}.py tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py apps/api/src/push_kids/knowledge/education_router.py; echo "diff $?"
PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false uv run --no-sync pytest -p no:cacheprovider -q --tb=short tests/contract/test_education_contracts.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py tests/integration/test_education_confirmation.py; echo "cross $?"
```

- result: passed，只限 02 本地切片。最终 86 passed（73 单元、13 SQLite 含路由），2.12s。Ruff 与 format 7 文件、mypy 5 文件、架构 policies=5 modules=297、git diff --check 均退出 0。[MySQL 复现脚本](MYSQL-REPLAY-02.md)同版独立运行 13 passed / 1 warning，退出 0，5.7.44，10.30s，临时实例已移除。应用测试保留既有 Starlette TestClient 弃用提示。未运行真实材料、模型、全仓、真机、生产迁移和云交付。
- 跨域四文件 319 passed / 1 warning，15.00s，退出 0。启动摘要见 PRE-CROSS-C-04.sha256。期间 03 的 textbook_definitions.py、textbook_chapter.py 和 test_education_textbook_resolution.py 有变，所以又单独复跑上述最后一条命令，起点为 PRE-CROSS-D-04.sha256。
- 最后一次跨域四文件复跑退出 1，325 passed / 2 failed / 1 warning，pytest 130.63s。04 新增 test_partial_analysis_is_never_auto_confirmed_without_complete_work 对 budget_exhausted 和 provider_timeout 执行 finish_analysis 得 partial 后，auto_confirm 本应返回空列表，实际返回 SaveReceipt。已将两个失败和上下文发给 10 与主会话，由 04 修复和复验。不能归为机器负载。PRE-CROSS-D-04 是启动摘要，运行中 03/04 的两项应用文件与两个测试文件有更新，结束摘要见 POST-CROSS-D-04.sha256，未将其他版本的通过结论追认为当前通过。主会话 23:29 统一协调机器资源，保留原进程自然退出，未启动其他大型任务。跨域结论 failed，不是整体验收通过。

- 03 解析、首次确认与 04 提交均已在本地引用 target_supported。04 聚合和历史校验均已引用 compatible_poem_texts。语义比较无权代替逐题权限及版本校验。确定性直接模式之外的表述可能进入待核，真实召回需 TP-07。无权自行宣布独立评审通过。
- 02 在自有 Spec 更新了审查进度及证据链接，未修改他人报告、共享事实或门槛。FEAT-001、014、017、Behavior 与 Architecture 由协调会话按此前清单合并，补注明确任务与同篇异文冲突待核的本地行为。未改变 UI、题单选题、规划、判题或发布事实。没有已批准的取材请求持久入口，无法交付跨请求保存。等待主会话独立复评和 10 整链验收，Spec APPROVED / active。
