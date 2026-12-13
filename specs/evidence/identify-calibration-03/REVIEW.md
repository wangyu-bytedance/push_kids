# FEAT-001 · IDENTIFY-CALIBRATION-03 独立评审与验证补充

2026-12-13 · R2 · REVIEW-20261028-01 · [批准范围](../../active/FEAT-001-IDENTIFY-CALIBRATION.md) · [EVD](EVD.md)

## 结论和范围

主会话整理 reviewer（review_calibration）首轮只读结论 **APPROVE**。0 个已确认新增问题，0 BLOCKER、0 MAJOR、0 MINOR。基线 a05852bb20a1642b7892652f30d4b6835e05efd7 叠加实施前本地增量。独立核验[快照](snapshot-01.sha256)全部 24 个文件，清单 SHA-256 为 bbeeb9797736b28b940d10fdea860f6e9817765c92059df14180911e83f44e72。代码和合成回归信心高，未独立核验真实材料，不授予发布或内容验收结论。

## 文件与边界

Reviewer 核对以下快照路径，均必要、位置正确，未发现重复路径或可安全删除的文件。

|文件|增量和职责|
|---|---|
|learning_page.py、learning_groups.py|修改。分科教材提示、逐题读图、复核及纠正统一目标，检测重复前缀|
|learning_photo_encoding.py、stage_provider.py|新增出站编码，适配器替换原始图片直发，持有有界请求槽，取消时等待编码退出|
|pipeline.py、stage_contracts.py|修改。待核提示与不完整状态传递，旧检查点隔离|
|test_question_first.py、test_learning_page.py|修改。授权隔离、待核和保留证据|
|test_learning_photo_encoding.py、test_stage_provider.py、test_staged_analysis.py|新增编码边界测试，更新两处合成图片和版本断言|
|Feature、Behavior、Architecture、deploy、TEST-STRATEGY|修改。现行行为、输入上限、未发布及回退说明相符|
|ISS、REG 及各自 README|新增问题、回归，更新索引。保留人工校准和性能缺口|
|Spec 及 specs/README、STATUS、EVD|新增修订和证据，更新状态与索引，未云端交付留在 active|

核对授权、本学年、单科唯一就绪设置与受控标签，排除设置 ID。提案由服务端不完整标记保护，原图摘要不变。未发现新增公共字段、持久化写入、动态扩展、跨域依赖或日志泄漏。前端、原生、云端均无本轮变更。保留 [ISS 校准](../../../docs/quality/issues/ISS-20261213-IDENTIFY-CALIBRATION.md)及[先前时限问题](../../../docs/quality/issues/ISS-20261213-IDENTIFY-ID-FIRST.md)，复核家长意见后再评估。

## 可复验记录

- Reviewer 执行 `PYTHONDONTWRITEBYTECODE=1 uv run --no-sync pytest -q --tb=line -p no:cacheprovider tests/unit/test_learning_photo_encoding.py tests/unit/test_learning_page.py tests/unit/test_stage_provider.py tests/integration/test_question_first.py tests/integration/test_analysis_checkpoints.py`，115 passed，16.26 秒，含一项已知 TestClient 弃用警告。
- 主会话补充。定向 235 passed 中未覆盖的唯一跳过项，使用本地临时 MySQL 5.7.44 单独运行 `uv run --no-sync pytest -q -p no:cacheprovider --tb=line tests/integration/test_mcp_curriculum.py::TestMySQL`。首次实例就绪探测因缺少临时数据库未通过，创建隔离测试库后 1 passed，已停用并移除测试实例。
- 全仓 Ruff 2 处 E501 和 4 个格式未通过文件均位于历史 education-20261212 证据，任务路径均通过。未修改历史证据。
- 校准成品独立保存在本地工作区之外，已检查六页截图与 PDF 页数、六科目页签切换和 23 个选择项的离线导出。家长内容验收待完成，无发布。
- 全仓 pytest 在补充重复数字歧义校验之前启动，2946 passed / 219 skipped / 49 failed / 18 errors，耗时 727.51 秒。按 FAILED 和 ERROR 测试节点与上次 ID-FIRST 全仓记录逐一比较，67 项均见于原清单，原两条数学身份失败本次未出现。未在最终快照重跑全仓，新增保护以定向验证和独立评审为准。全仓仍未通过。
- 另以一张合成混科题直调相同 Seed Pro，未计入六页。20 以内最大最小值归一，与 100 以内分开。汉字拼写、笔顺和字音辨析分开，交通词汇与独立 I can 句型分开。阅读问答经一次局部纠正仍未通过复核，保留其余 7 项并标记不完整，内容结果 PARTIAL。需继续关注独立问答漏项。
- 六页中只有两张数学触发课标检索，各 2 次。加减法查询返回候选 MA-S1-NA-01.4，状态 no_match，另两次无候选。23 项均经历史回退，不据此推断课标覆盖率或教材匹配。未改变 MCP 身份规则。
