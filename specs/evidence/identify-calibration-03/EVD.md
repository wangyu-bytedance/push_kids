---
created: "2026-12-13"
updated: "2026-12-13"
type: evidence
status: active
owner: FEAT-001
---

# EVD-IDENTIFY-CALIBRATION-03

- [Spec](../../active/FEAT-001-IDENTIFY-CALIBRATION.md) · IDENTIFY-CALIBRATION-03 / IDENTIFY-ARCH-03
- subject_revision: [snapshot-01](snapshot-01.sha256)，a05852bb20a1642b7892652f30d4b6835e05efd7 + 前次本地变更。本次基于先前工作区，不归因无关改动。
- result: passed（定向验证）。全仓、人工内容验收与发布独立记录。

## 1–2. Red 与 Green

macOS，Python 3.12。原版按题提案 A/B/C 分别 6/5/3 项，重跑英语 2 项，PNG 原图有超时。旧版执行新增教材提示和修订隔离用例 2 failed / 1 passed，教材提示缺失、阶段版本未隔离。编码 Red 7 failed / 2 passed，出站仍传原件。首次修改后旧 provider 两处假字节改为有效合成图，编码及 provider 39 passed。真实首轮回放发现复核仍接受疑似划改，重复整数算式反例 Red 3 failed / 4 passed，新增保护后页面测试 34 passed。普通等式、跨学科、原件和草稿权限保留。

## 3. 验证

- `uv run --no-sync pytest -q --tb=line -p no:cacheprovider tests/unit/test_learning_photo_encoding.py tests/unit/test_stage_provider.py tests/unit/test_staged_analysis.py tests/unit/test_learning_page.py tests/unit/test_learning_groups.py tests/integration/test_question_first.py tests/integration/test_identify_id_first.py tests/integration/test_analysis_checkpoints.py tests/integration/test_mcp_curriculum.py tests/integration/test_textbook_chapter_worker.py`，235 passed / 1 skipped（隔离 MySQL URL 未设置）。包括配置隔离、真实请求结构、恢复及草稿保护。
- `uv run --no-sync ruff check` 与 `uv run --no-sync ruff format --check` 对本修订 11 个 Python 文件通过。全量 `uv run --no-sync mypy apps/api/src`、`uv run --no-sync python tools/check_architecture.py` 310 模块通过，`git diff --check` 通过。
- `uv run --no-sync pytest -p no:cacheprovider -q --tb=line tests/unit tests/contract tests/integration` 在补充歧义校验之前启动，按实际收集版本单列。没有前端和部署改动，原生视口、上传和云端检查不适用。

## 4. Seed Pro 实测

授权历史三科各一页回归，另对排除旧样本的三科分别 secrets.choice 一页，不按结果替换。只读本地 SQLite，测试进程注入用户指定年级和分科沪教版五四制上册模拟冻结上下文。未在公开一年级目录核实该版本，仅作背景。AnalysisAgentRunner → StagedArkProvider，实名模型逐次核对为 doubao-seed-2-1-pro-260628。所有图片走实际编码路径，未传预选学科，未改 45/30 秒时限，无正式写入。首轮 E 归并网络失败，D 图示行列有矛盾，F 将示范短文单列，A 算式仍有重复前缀。补充非独立问答反例、图示核对及存疑保护后重跑六张，以下为最终轮。

|样本|副本字节|读图/分组/提案|秒|人工观察|
|---|---:|---|---:|---|
|A 数学|47514|6/6/4|44.3|三处不等式归一。重复前缀仍存在，已触发核对，阻断不完整批自动保存|
|B 语文|49187|9/6/5|53.8|首次分组后重试，汉字拼写和汉字笔顺分开|
|C 英语|41348|4/4/1|42.9|主题词汇单项保留四处证据|
|D 数学|53937|8/8/5|42.9|两类图形合成一项，是否过宽待家长判断|
|E 语文|52867|8/7/7|57.0|独立造句和古诗等保留，首轮网络错误未复现|
|F 英语|48905|8/8/1|45.2|主题词与正文合并，词表外示例保留在证据|

最终轮 25 次模型响应，23 项全部走历史回退，数学实际 4 次 MCP 查询，其余未触发。0 个核验 ID。无教材匹配、准确率、可用性或提速保证。仅在仓库外保留脱敏校准成品，不保存原始响应和儿童图片至仓库。真实内容验收待家长，发布 NOT_RUN。主会话实施，boundary_implementer 负责模型用图与对应测试，独立评审另记。用量与对照收益 NOT_MEASURED。
