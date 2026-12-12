# EVD-20261212-MISTAKE-NOTEBOOK-01

2026-12-12 · R3 · [MISTAKE-NOTEBOOK-SPEC-01](../active/FEAT-017-MISTAKE-NOTEBOOK.md) · [LEARNING-IDENTITY-ARCH-01](../../docs/architecture/decisions/ADR-20261212-LEARNING-IDENTITY-AND-INTAKE.md) · [DREV-20261212-MISTAKE-NOTEBOOK-01](../../docs/design/frontend/snapshots/UI-019/DREV-20261212-MISTAKE-NOTEBOOK-01/APPROVAL.md)

## 基线与修复记录

已批准第 3 项及设计，按模块边界和图像处理风险采用 R3。旧装配手动保存请求两次 404，预期 201。前端新增切换测试先观察到 switchRecord 不存在。测试准备阶段无数学科目导致的 StopIteration 不计 Red。修正时区回放、新旧输入隔离、选区 422、部分成功重放、分图删除及学习确认保护。把本身不符合规范规则的样例保留为待归类，不为测试发明新目录。

初版 MySQL 按科目分页选择了日期索引，后续对该查询指定租户和科目前导索引并重新检查执行计划。全量首轮暴露 0033 无条件禁止回退，改为先检查八张表和已有输入，空系统可逆，有错题数据的回退在第一条 DDL 前拒绝。独立全部迁移测试通过。

## 验收证据

| 范围 | 本地结果与限制 |
| --- | --- |
| M01、M02 | [策略及模型合同](../../tests/unit/test_mistake_policy.py) 与[真实装配](../../tests/integration/test_mistake_notebook.py)使用合成输入和注入的转录结果。无错标、明确指定、跨页、越界、未知答案、材料缺失、响应限长与拒绝分数通过。外部模型、真实材料内容准确性和家长复核 NOT_RUN。 |
| M03 至 M07 | SQLite 覆盖手录、同材料、部分回放、多次作答、归类、独立学习、只读、跨家庭、归档、迟到结果、共享原图与整档案/整户清理。隔离 MySQL 5.7.44 临时容器通过四路竞争写、规模读取及孩子和家庭删除，结束后销毁。真实 COS 回收、弱网与跨设备操作 NOT_RUN。 |
| M08 | 50,000 题、100,000 次作答，最大页 50，包含 8,000 字长题。SQLite 6 条 SELECT、63,750 字节、tracemalloc 峰值 3,596,047 字节。MySQL 5.7 首次修正后 6 条 SELECT、63,400 字节、峰值 1,092,038 字节。均使用 ix_mistake_subject，无临时排序。断言查询不超过 10，响应不超过 256 KiB，峰值低于 16 MiB。 |
| M09 | [六主题注册表与对比度](mistake-notebook-20261212/contracts.json)。[390×844](mistake-notebook-20261212/native/390/matrix.json) 和 [430×932](mistake-notebook-20261212/native/430/matrix.json) 各 30 场景 × 6 主题。360 PNG 的 SHA-256、4,908 个原生节点、水平边界与被测最小高度检查通过。微信开发者工具离线副本禁止传输，业务加载由合成数据替换。后续提交控制器调整以 VM 回归为准。系统模态、键盘、焦点、读屏、真实相册及真机 NOT_RUN。 |
| M10 | 0033 增量迁移、旧学习默认值、空库回退、受保护数据拒绝回退。架构、类型、设计清单、主题、小程序与 lint 本地核验。记录插画 lossless WebP 打包，libpng 与 libwebp 解码逐字节核对 RGBA 一致，节省 37,570 字节。未变更 1,500,000 字节上限。 |

## 复跑和安全边界

- `uv run --no-sync pytest -s -q tests/integration/test_mistake_notebook.py tests/unit/test_mistake_policy.py` 17 通过，`uv run --no-sync pytest -q tests/integration/test_*migration*.py` 38 通过。MySQL 使用临时数据库运行 [竞态与执行计划](../../tests/integration/test_mistake_notebook_mysql.py)，不得对用户数据库运行。
- `npm test` 495 通过，其中错题 7 项。运行 `tools/prepare_mistake_native.py` 准备仓库外的空目录，再以开发者工具打开该副本，用 `node tools/mistake_native.js WIDTH PORT --project=副本 --output=输出目录` 采集。视口以节点返回的实际逻辑尺寸为准。
- 原题、作答、图片、模型响应和凭据不写入检查日志。离线图片使用已有装饰图和合成文字。未对真实儿童数据或云端执行操作。若回退，关闭新增入口和错题任务接收，保留兼容读路径及已保存记录。
- 首次全量 6 项失败，1,739 通过，166 跳过。修正 0033 后第二次全量 1,754 通过，166 跳过。第二次运行早于来源修正与云媒体测试。
- 复评前执行 `uv run --no-sync pytest -q -s tests/integration/test_mistake_notebook.py tests/integration/test_mistake_cloud.py tests/integration/test_mistake_migration.py tests/unit/test_mistake_policy.py`，20 通过。[云媒体替身](../../tests/integration/test_mistake_cloud.py)覆盖重复认领、拦截旧提交、摘要、60 秒预览授权、删除和回收。MySQL 时间精度导致一次清理任务尚未到期，测试改为有上限地等待可运行时间。重跑错题与 schema readiness 共 7 项通过，6 次查询、63,400 字节、峰值 1,098,547 字节，临时容器已清理。
- Ruff check 和 format（1,441 个文件）、mypy（240 个文件）、架构 5 项规则、ESLint、设计证据、主题和小程序检查、git diff --check 通过。22 页，源码 1,492,612 字节，主题资源 141,499 字节。
- [R3 首轮](mistake-notebook-20261212/REVIEW-01.md)要求修正照片与文字来源、架构说明范围。首轮 Red 为 parent_text 与 image 不符。修正后[独立回放命令](../../docs/quality/regressions/REG-20261212-MISTAKE-EVIDENCE.md) 2 通过，含 1、2 页自动归类与手改后无图片页码。另以切换孩子测试复现放弃提示出现 2 次，预期 1 次。确认后立即清空草稿，已保存回执不弹窗，7 项前端定向回归通过。
- 第三次后端全量 `uv run --no-sync pytest tests/unit tests/integration tests/contract -q --tb=short` 1,756 通过、166 跳过、190 警告，覆盖快照 02。随后[第二轮复评](mistake-notebook-20261212/REVIEW-02.md)复现独立学习仍沿用错题页号。增加完整链测试，首败实际为 image 1、2，预期独立文字。修正后[回放](../../docs/quality/regressions/REG-20261212-MISTAKE-EVIDENCE.md) 3 通过。独立学习只保留可重验的家长确认文字，错题删除不影响已有学习证据。
- 修正后执行 `uv run --no-sync pytest -q --tb=short tests/integration/test_mistake_notebook.py tests/integration/test_mistake_cloud.py tests/integration/test_mistake_migration.py tests/unit/test_mistake_policy.py tests/unit/test_knowledge_identity.py`，33 通过。另有隔离 MySQL 5.7.44 真实迁移库错题及 schema readiness 共 8 通过，含照片到学习、回放、删图保留学习与考点来源，容器已销毁。Ruff 1,444 文件、mypy 240 文件、架构与 git diff --check 通过。此轮增量仅后端与回归，前端仍为 495 通过。未在最后一次增量后再次运行整个后端套件。
- 原生采集后对两档各 227 个文件逐项核验，差异仅 pages/records/index.js、pages/records/mistakes.js 的状态逻辑。模板、样式和资源一致。主题偏好恢复、同步和回退使用全量前端测试中的 theme-state 和 theme-adapters 核对。实际系统弹窗和真机仍未测。
- 最后一次跨功能回归 `uv run --no-sync pytest -q --tb=short tests/integration/test_mistake_notebook.py tests/integration/test_mistake_cloud.py tests/integration/test_mistake_migration.py tests/unit/test_mistake_policy.py tests/unit/test_knowledge_identity.py tests/integration/test_canonical_knowledge_intake.py tests/integration/test_automatic_intake.py tests/integration/test_intake_guards.py tests/integration/test_knowledge_catalog.py tests/integration/test_focused_review.py` 共 101 通过，包含上述 33 项。独立 [R3 第三轮](mistake-notebook-20261212/REVIEW-03.md) APPROVE，两项均已修正。快照 03 后仅补入评审报告、ISS、Spec 和本验证记录的结论。未执行上传、部署或正式发布。
- 实现采用主会话，独立评审按 R3。模型用量、速度和同等验收成本对照不可用，净收益 NOT_MEASURED。
