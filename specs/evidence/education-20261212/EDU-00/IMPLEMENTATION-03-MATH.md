# EDU-00 · 03 合同的数学式补充复评候选

2026-12-12，HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b`。承接 EDU00-I01 和 EDU02-R1-04。沿用 [03 活动 Spec](../../../active/EDU-00-CONTRACTS-AND-DATA.md) 与[合同 §4](../../../education/EDU-CONTRACTS-01.md)，字段、版本、权限与写入均不变。此增量仅改 knowledge/content_contracts.py、tests/contract/test_education_contracts.py、00 活动 Spec 实施状态和 00 EVD。独立实现 R2 待主会话，ISS-20261212-EDUCATION-DTO-VALIDATION 仍 open。

## 协议 §8 共同前提复核

前两版都假定从一个小于号到下一个大于号的字节足以判定是否有标记。实际 `a<b>c` 可解释为数学比较，也可能是含裸起始标签的文本，`a < b 且 c > d` 两符号甚至属于不同子句。仅看该跨度无法推断意图。原窄正则只移掉单变量链，剩余跨度误落到标签规则。两条新反例在改前均真实失败。

- 请求 actor 为本次家长编辑或提供结构化内容的模型。material_analysis.contracts.decode_request → learning.DraftChange → knowledge.Math / KnowledgeValue 负责不受信的原文。02 content_templates.validate_content、content_parts、read_content_view 在重组与读回时复验，复用同一个 validate_plain_text。该函数无可变状态，无存储、权限或跨域写入。ARC-017/018 不需要新的锁或写入者。03 agent_processing/curriculum_kebiao.py 的证据摘录与工具政策由 03 单独验证，此处不推断其已修复。
- `rg -n 'rich-text|wxParse|innerHTML' apps/miniprogram -g'*.wxml' -g'*.js'` exit 1，无命中。现有 pages/submission/detail.wxml:18、components/todo-card/index.wxml:19 为文本插值。没有核到新 Math.relations 的原生展示完成证据。批准边界仅允许数据按纯文本显示，禁止把该判定当 HTML 清洗器或执行许可。
- 最小规则以原文逐段检查。控制字符和远程资源独立拒绝。闭合、注释、声明、多字母标签、属性赋值、引号、自闭、ASCII 属性名仍拒绝。形似单字母起始标签时，须有两侧操作数和无上述属性的表达式上下文，可跨中文、换行、标点、算术或逻辑符。左右连续英文字母的普通单词不作单变量放行。歧义的 `a<b>c` 在此纯文本边界按比较处理，不重写原文。未引入公式解释器，复杂含赋值或英文单词的歧义跨度仍可能被保守拒绝。后续若引入富文本，需独立审查渲染边界。
- 测试在同一组关系与条件上贯通原始 JSON → DraftChange → validate_content → content_parts → read_content_view，逐字比对。反例含实际属性、换行事件、闭合、混合数学与远程资源，避免只验证单一裸标签。其余 I02–04 维持[原证据](IMPLEMENTATION-03-R2.md)与本次回归，不宣称全部消费域关闭。

## 版本与执行

- [旧候选清单](implementation-03-r2.sha256) SHA-256 `15c23622390f1a2980c94dd26b40a449aa22c4e2e16bef52ade2b8e481a1c996` 修前 45/45。三份将变更的原件复制至 reviewed-implementation-r2，其余 42 项保留原路径。[可重验旧清单](preserved-r2.sha256) SHA-256 `12b88c0a7ac0efd428afe81a73f805d87089edcb8c1445b56b89d43ee4f349ce`，`shasum -a 256 -c` exit 0，45/45。此前全部冻结件未改。
- `uv run --no-sync pytest tests/contract/test_education_contracts.py -q --tb=line --noconftest -k 'comparisons'`。第一批[修前版本](red-03-r3.sha256) exit 1，9 failed / 36 passed / 137 deselected，中文且或、≤≥、∧∨、换行、多式均在 DraftChange 被拒。初修 45 passed，exit 0。追加裸标签接普通单词两例，[中间版本](red-03-r3-bare.sha256) exit 1，2 failed / 45 passed。限制单词边界后最终 47 passed / 137 deselected，exit 0。
- `uv run --no-sync pytest tests/contract/test_education_contracts.py tests/unit/test_knowledge_content_templates.py -q --tb=line` exit 0，253 passed。[依赖清单](consumers-math-03.sha256) 前后 17/17。四文件命令首次 exit 0，318 passed，随后摘要核对 exit 1，02 的测试文件变更，结果只作阶段记录。
- `uv run --no-sync pytest tests/contract/test_education_contracts.py tests/unit/test_knowledge_content_templates.py tests/integration/test_education_mistakes.py tests/integration/test_textbook_backfill.py -q --tb=line` 最终 321 passed，exit 0。全程 [17 项前后版本](consumers-math-final-03.sha256) 均相同，摘要检查 exit 0。常规 pytest 一条现有 Starlette/httpx 弃用 warning。
- 按旧清单首六个源文件定义 `six=$(awk 'NR<=6 {print $2}' specs/evidence/education-20261212/EDU-00/implementation-03-r2.sha256)`。分别执行 `uv run --no-sync ruff check $six tests/contract/test_education_contracts.py`、`uv run --no-sync ruff format --check $six tests/contract/test_education_contracts.py`、`uv run --no-sync mypy $six`、`uv run --no-sync python tools/check_architecture.py` 均 exit 0，7 文件、7 文件、6 文件、5 policies / 297 modules。
- [补充快照](implementation-03-math.sha256) 含六模块、测试、文档与新增未跟踪证据。Feature、Behavior Catalog、Architecture、UI、发布事实复核未见此次已批纯文本校验与现行事实矛盾。共享文档由主会话/10 合并，Spec 保持 APPROVED / active。未跑全库、双库整链、真实材料、原生、外发、上传、部署。未暂存或提交，未派代理。档位沿用原交接，用量不可见，成本收益 NOT_MEASURED。
