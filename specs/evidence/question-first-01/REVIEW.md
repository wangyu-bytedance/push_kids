# QUESTION-FIRST-01 独立评审与验证结论

2026-12-13，R2，FEAT-001-AUTO-SUBJECT-05 → FEAT-001-QUESTION-FIRST-01。[Spec 与架构](../../active/FEAT-001-QUESTION-FIRST-IDENTIFY.md) QUESTION-FIRST-01 / IDENTIFY-ARCH-01。基线 a05852bb20a1642b7892652f30d4b6835e05efd7 叠加既有错题改动。主会话整理独立 reviewer（verify_identify）只读报告，依据 REVIEW-20261028-01。相关[问题](../../../docs/quality/issues/ISS-20261213-QUESTION-FIRST.md)及[回放](../../../docs/quality/regressions/REG-20261213-QUESTION-FIRST.md)。

## 评审结论

- 第一轮 [snapshot-01](snapshot-01.sha256) 摘要 aacef4335fcb5d3299248058b668f184d75fa070130e8ffb2a2defb9ac8e65a1，24 项匹配。REQUEST_CHANGES，3 MAJOR 和 1 MINOR。116 passed / 1 skipped。
- 第二轮 [snapshot-02](snapshot-02.sha256) 摘要 d54e8033e285d59eca7131410b9f3f7f6b4b65625009066240a47718c4e2f0fe，24 项匹配。**APPROVE**，0 新增已确认问题，四项已修复。复评限本地代码及任务文档。Reviewer 未调用 Ark、MCP，未独立核验实际模型效果、全仓检查和云环境。真实模型仅保留[脱敏汇总](EVD.md)。

|首轮发现与触发|修复和复验（Owner 为主会话）|
|---|---|
|QF-R1-01 MAJOR，新引入。learning_groups 同名同题型的整时与半时误合组|fixed，签名核对 focus，复评探针拒绝错误合组|
|QF-R1-02 MAJOR，沿用旧谓词。curriculum_kebiao 声调辨读泛化来源可为具体标调背书|fixed，标调口诀、第二声标注、三声变调反例均拒绝，普通声调通过。未知被减数也增加约束|
|QF-R1-03 MAJOR，新引入。pipeline 跨页请求报错导致完整页丢失|fixed，统一局部错误集合，provider_error、network 均保留独立项并提示不完整。全局终止条件不在集合内|
|QF-R1-04 MINOR，新引入。BHV-032 仍写不可读时一律禁止局部草稿|fixed，Behavior 和 Architecture 明确文字旧路径、局部照片失败及全批不可用的差异|

Reviewer 两轮均核对各自清单并独立运行以下测试，第二轮 122 passed / 1 skipped（隔离 MySQL），另重放前两项原始反例。

```sh
PYTHONPATH=apps/api/src PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest \
  tests/unit/test_learning_page.py tests/unit/test_learning_groups.py \
  tests/unit/test_curriculum_public_concepts.py tests/integration/test_question_first.py \
  tests/integration/test_mcp_curriculum.py -q -p no:cacheprovider
```

## 逐文件必要性结论

清单中各文件的位置与职责经评审均必要且合理。未确认重复实现、无关改动或可安全删除的任务文件。两轮涉及的实际路径和内容哈希见各清单。

|文件|职责|
|---|---|
|contracts.py、learning/service.py|不完整状态在服务端传递并阻断自动保存|
|curriculum_catalog.py、curriculum_kebiao.py、curriculum_standard_concepts.py|公开词表、来源和细分考点证据|
|learning_page.py、learning_groups.py|逐题证据、分组和受限草稿装配|
|pipeline.py、stage_contracts.py、stage_provider.py|阶段编排、版本隔离与生产接线|
|test_learning_page.py、test_learning_groups.py、test_curriculum_public_concepts.py、test_staged_analysis.py|单页、分组、课标反例与版本回归|
|test_question_first.py、test_mcp_curriculum.py|服务端失败、真实 runner 及 worker 完成路径|
|FEAT-001-QUESTION-FIRST-IDENTIFY.md、specs/README.md、STATUS.md、EVD.md|批准范围、生命周期和实测|
|FEAT-001-push-kids-mvp.md、BEHAVIOR-CATALOG.md、ARCHITECTURE.md、docs/deploy/README.md|行为、实现及交付状态一致。未修改 UI、错题判定、数据库或公开接口|

## 主会话最终补充

- [EVD](EVD.md)内定向回归通过，另按 REG 命令 76 passed。无前端改动，npm、原生视口、六主题验收不适用。未做云发布或真机核验。
- `uv run pytest tests/unit tests/integration tests/contract -q` 在实现期间启动，2852 passed、60 failed、18 errors、219 skipped。按失败函数重跑（含同函数其他参数），48 passed、49 failed、18 errors。首次 9 条课标反例、1 条 MCP 夹具已修复，1 条 review worker 限流用例在当前和基线均未复现。剩余 67 个失败或报错节点与独立 HEAD 副本复现集合逐项相等。涉及目录当日安排、迁移、Education、教材并发、学习建议及素材测试初始化。全仓未通过，未将局部重跑折算为全仓通过。
- 全仓 Ruff 2 条 E501，format 4 文件，均在 specs/evidence/education-20261212 既有证据。任务 16 个 Python 文件 Ruff 及格式检查、mypy、架构和 diff 空白检查通过。无调整历史证据或放宽检查。
- 本地版本保持 VERIFYING。未发现本任务现行代码和说明仍有已知冲突。未证明照片准确率、线上可靠性或唯一知识身份命中率。主会话、两名 boundary_implementer 与 reviewer 的实际用量及速度不可见，复评一次，收益 NOT_MEASURED。
