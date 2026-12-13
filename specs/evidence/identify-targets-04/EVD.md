# FEAT-001 · IDENTIFY-TARGETS-04 验证

2026-12-13 · [Spec](../../active/FEAT-001-IDENTIFY-TARGETS.md) · R2。基线 a05852bb20a1642b7892652f30d4b6835e05efd7 加已评审的 [按题识别](../question-first-01/REVIEW.md)、[身份分流](../identify-id-first-02/REVIEW.md)、[图片校准](../identify-calibration-03/REVIEW.md)。上轮工作区含错题和教育联调，提交只选学习识别链，worker 只保留照片身份引用与绑定保存。任务快照按暂存内容计算。无生产部署。

## Red 与修复

- 在旧逻辑运行 test_learning_groups、test_question_first 和 test_staged_analysis，15 failed / 87 passed。13 项因旧 bind_plan 没有题目输入，1 项端到端可观察到两道古诗练习在复核前仍为两项，另 1 项为检查点旧版。实现后 102 passed。
- 原 E 页题名可能不带书名号。新增无书名号和不同作者标注形式回归，旧实现 2 failed / 24 passed。支持可核验的独立标题和常见朝代作者标注。识别语义仍依赖逐题提取，缺标题、低置信度和未知目标不强制归并。不保证识别所有同名作品。
- 本次修改 learning_page、learning_groups、pipeline 和 stage_contracts，沿用有界证据、教学范围及模型复核，替换原先仅按已验证身份归并的本地逻辑。无公共 DTO、存储或授权变化。

## 隔离验证

使用 git checkout-index 导出拟推送的后端和测试文件，以项目 Python 3.12 环境在导出目录运行。执行 `python -m pytest -q -rs -p no:cacheprovider --tb=line tests/unit/test_learning_groups.py tests/unit/test_learning_page.py tests/unit/test_learning_photo_encoding.py tests/unit/test_stage_provider.py tests/unit/test_staged_analysis.py tests/unit/test_curriculum_public_concepts.py tests/unit/test_math_identity.py tests/integration/test_question_first.py tests/integration/test_identify_id_first.py tests/integration/test_analysis_checkpoints.py tests/integration/test_mcp_curriculum.py tests/integration/test_textbook_chapter_worker.py`，337 passed / 1 skipped。唯一跳过的 test_mcp_curriculum.py::TestMySQL 在临时 MySQL 5.7.44 再执行 1 passed，实例已移除。已修改 32 个 Python 文件的 Ruff check 和 format --check 通过，mypy apps/api/src 及 tools/check_architecture.py 均通过（305 模块）。未重跑全仓，前一修订的历史失败见对应证据，不能据此推断当前全仓通过。原生、发布与生产验收未执行。

## 真实模型

使用原测试数据库只读上下文和沪教版五四制一年级上册测试提示，直接运行 AnalysisAgentRunner，核对 doubao-seed-2-1-pro-260628。初轮原 E 和合成跨图分别 32.6 和 15.4 秒。补充标题和作者处理后重跑，E 用时 25.5 秒，两轮一致给出古诗词《咏鹅》，默写、作者和字义留有依据，未加入背诵要求。整体 8 项变 7 项，末轮未单列顶部读音题，模型标页不完整，保留待补充。目标通过，整页内容验收 PARTIAL。

跨图合成两页，另重复第一页，末轮 18.3 秒，2 次逐页提取、5 项提案。《春晓》、汉字笔顺、I can ... 分别保留 1/2/3 页来源，《江雪》及 I like ... 只来自第 2 页。无正式写入，无图像或原始响应入仓。未更换 MCP 身份规则。独立结论在同目录 REVIEW.md 中另记。无已知本次代码与现行文档冲突，未发布，待家长进一步校准。

## 首评纠正与复验

- [首评快照](snapshot-01.sha256)发现 TARGETS-R1-01。补测初读误分类后正确改名未进入二审，以及低置信度不同作品可混合，两项均在初版失败。仅在服务端允许纠正的成员内放行标题变更，继续校验题目归属、冲突、科目和二次复核。低置信度仍用于识别冲突。修正后隔离定向 339 passed，MySQL 再跑 1 passed。扩展错诗名和英语句型时，英语断言首轮因跨科展示顺序失败，改按标题及对应证据核对。
- [复评快照](snapshot-02.sha256)同一套隔离命令最终 341 passed / 1 skipped。MySQL 单测与生产文件自上述单跑后未变。全部 32 个 Python 文件 Ruff 检查、格式检查及 305 模块 mypy、架构检查通过。未重跑全仓。
- 复评前使用修正后的实现再次调用同版本 Seed Pro。原 E 26.1 秒，7 项，仍有整页待核提示，《咏鹅》独立一项，保留作者、默写和“咏”的字义。合成跨图 14.3 秒，保留 5 项，来源及分组与前次一致。未对家长验收、线上性能或课标命中作推断。

## 多题纠正后的合并

第二轮复评发现原候选冲突仍阻止 should_merge 修正。扩展诗名和句式误读，2 failed / 3 passed。补充修正后仍有异作证据的反例，1 failed。改为针对可编辑项核对修正后的作品名与依据，保留原图二审和非纠正范围冲突校验。[第三轮快照](snapshot-03.sha256)隔离同套测试 344 passed，唯一跳过的 MySQL 用例另跑 1 passed，临时容器已移除。32 个 Python 文件 Ruff 和格式、305 模块 mypy 与架构检查通过。该轮只改局部纠正检查，前面两种真实样本均未触发纠正，未重复发送，纠正路径使用可重复注入错误的集成测试。
