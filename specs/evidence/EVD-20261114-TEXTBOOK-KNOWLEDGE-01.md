---
created: "2026-11-14"
updated: "2026-11-14"
type: evidence
status: measured
owner: FEAT-001 maintainer
---

# EVD-20261114-TEXTBOOK-KNOWLEDGE-01

- Requirement: [教材校准 Spec01](../active/FEAT-001-TEXTBOOK-GROUNDED-KNOWLEDGE.md)，AC-01–06、TP-01–08。
- spec_revision: `SPEC-20261114-TEXTBOOK-KNOWLEDGE-01` / `ARCH-20261114-TEXTBOOK-KNOWLEDGE-01` / `DREV-20261114-TEXTBOOK-KNOWLEDGE-01`。
- subject_revision: Git 基线 `760adeed5169c0ff53a8f145544c9de56499b497`，本任务 32 个代码与测试文件的本地快照 SHA-256 为 `58cd584c53bb8f505160b7928c94e5494921a9a1b4c21b6dff01ef473756b757`。独立评审使用限定文件范围。全量自动化运行于共享的当前工作目录。[源码快照](textbook-knowledge-20261114/task-source-sha256.txt)
- result: `partial`。本地实现已验证，真实教材搜索、整体内容验收、物理设备验收和交付仍待执行。

## Red、基线及定向自动化

| 点位 | 命令与实际结果 |
|---|---|
| TP-01 / Red | 初次运行 `uv run pytest tests/integration/test_curriculum_learning.py -q`。原材料基线为「十以内加法」、零说明、零正式写入。预期「10以内的加法」的断言失败，随后接入阶段转绿。当前同一入口的文字与合成照片使用 HTTP stub，检查真实请求顺序、学校和座位号不出站、原材料证据、参考级别和确认快照。 |
| TP-02 / TP-03 | `uv run pytest tests/unit/test_curriculum_research.py tests/integration/test_curriculum_learning.py -q --tb=short` 通过 36 项。合成夹具验证拼音、汉字识读/书写、分数和英语复数。覆盖错版、错年级、目录、跨目标伪引用、请求去重、容量、超时、允许域、部分结果、无预算与已知私有字段。真实搜索覆盖另见 TP-06。 |
| TP-04 | SQLite 定向集及隔离 MySQL 5.7.44。最终在全新隔离库执行 `alembic upgrade head` 至 `20261105_0027`，配置 `PUSH_KIDS_TEST_MYSQL_URL` 运行 `uv run pytest tests/integration/test_curriculum_mysql.py tests/integration/test_staged_mysql.py tests/integration/test_mysql_runtime.py -q -s`，19 项通过。覆盖并发确认只提交一份记录和说明、复习过时无重复推进、角色与子档案范围、失配移除、知识删除、手填、旧端和迟到取消。先前两次环境失败分别出现在测试 URL 缺库名，以及重复使用有残留数据的已迁移库，完整复跑使用新的独立库。 |
| TP-05 / Red→Green | `node --test tests/frontend/curriculum-notes.test.js` 初次 4 项按预期失败，功能接通后 5 项通过，加入请求预算回归后 6 项通过。覆盖两宿主、身份不随删除前排条目漂移、无权限只读、临界 Unicode 码点、失败输入留存、重试请求一致、移除及链接复制。最终 `npm test` 376 项通过，ESLint 和小程序校验通过。[首轮 Red](textbook-knowledge-20261114/frontend-red.log) · [首轮 Green](textbook-knowledge-20261114/frontend-green.log) |
| TP-08 | `uv run ruff check apps/api tests tools`、`uv run ruff format --check apps/api tests tools`、`uv run mypy apps/api/src`、`uv run python tools/check_architecture.py` 通过。mypy/架构均识别 161 个源文件/模块。全仓 Ruff 仍有 167 项历史 DREV 规则违例和 9 个已归档设计脚本的格式问题，通过对 Git 基线的原脚本复跑确认。 |

最终 `uv run pytest tests/unit tests/integration tests/contract -q -rs` 为 1,035 项通过、60 项跳过，128 条警告，138.14 秒。跳过因为全量命令没有配置隔离 MySQL、迁移库或 MySQL repeatable-read 测试条件，教材相关隔离 MySQL 结果见 TP-04。首轮有 1 失败、1,032 通过、59 条件跳过，已有 `test_first_claimed_task_is_ready_during_analysis` 出现 2 秒等待超时，随后同文件隔离执行 8 项通过，早期全量复跑超时落在同测试的另一参数。最终两次全量分别通过 1,034 和 1,035 项。[历史就绪回归证据](EVD-20261105-BUG036-SUCCESS04.md)

## 请求体与详情上限

- 独立评审 CR-01 复现了共享确认页把展示标签随 DTO 重复发送。20 条目标、每条 9 项真实形状的材料证据与 20 条满长度教材编辑，原请求为 196,486 字节。改用明确的确认端点字段后，仍保留各条材料证据与复习标识/版本。将满长度编辑换为单码点 4 字节字符，最终实测 94,866 字节，低于 100 KB 请求体预算。[Red](textbook-knowledge-20261114/confirmation-body-red.log) · [Green](textbook-knowledge-20261114/confirmation-body-green.log)
- 在 SQLite 与隔离 MySQL 5.7.44 各运行真实历史详情 API，以生产投影读取有或无 20 条教材说明的同规模快照。每种返回体增加 16,161 字节。纯记录 SELECT 5/5、混合 6/5、纯复习 5/4，顺序为有说明/无说明。复习归属核对最多增加一次 SELECT。该测试使用合成高负载数据，微信真实上传与平台请求验收单列。

## 真实模型和教材资料

- 功能关闭时以 `PUSH_KIDS_CURRICULUM_ENABLED=false uv run python tools/evaluate_analysis_quality.py --provider staged --cases tests/fixtures/analysis_quality/cases-20261105-v2.json --report <report>` 完整运行同分母。真实 Ark 40/40，语文、数学、英语各 15/15，空草稿、遗留 pending 与正式写入均为 0。一次合并纠正出现校验失败后被既有纠正机制处理于最终成功分母中。[固定样本报告](textbook-knowledge-20261114/fixed40-off.json)
- 用同一真实 Ark 模型加隔离 HTTP fixture 运行新建两阶段。合成 `ai、ei、ui` 在 7.49 秒内完成范围选择和总结，引用校验通过并输出「复韵母 ai、ei、ui」。此探针验证真实结构化模型调用与 15 秒预算内的本地贯通。[探针摘要](textbook-knowledge-20261114/ark-with-search-fixture.json)
- 真实豆包 Custom Web API 查证和启用后的同分母对照 `NOT_RUN`，当前运行环境缺 `PUSH_KIDS_CURRICULUM_SEARCH_API_KEY`。出版方、课标和英语参考资料已从公开页面核对，应用返回的教材覆盖、实网延迟和具体内容待取得运行配置后验收，家长内容评阅 `PENDING`。[查证来源](../active/FEAT-001-TEXTBOOK-GROUNDED-KNOWLEDGE.md#3-目标行为) · [搜索 API 合同](https://docs.volcengine.com/docs/networked-search/networked-search?lang=zh)

## 小程序原生与验收边界

微信开发者工具 2.02.2609250 / 基础库 3.17.4，iPhone 12/13 (Pro) 模拟 390×844、iPhone 14/15 Pro Max 模拟 430×932。测试副本用合成学习记录，两个实际宿主运行生产 WXML/WXSS 和草稿控制器。按 `uv run python tools/prepare_theme_native.py <native-app>` 生成隔离副本，DevTools `cli auto --project <native-app> --auto-port <port> --trust-project --disable-gpu` 启动，执行 `node collect.cjs <390|430> <port>`。来源复制、撤销与纯复习另用 `--state=copy|restored|review-history` 定向复核。[复现采集器](textbook-knowledge-20261114/collect.cjs)

- 两档各 132 组，覆盖两宿主、六主题、11 个状态，264 组原生截图与节点测量零采集断言失败。主矩阵完成后补入纯复习条目的显式显示条件，两档六主题定向补测 24 组。430 下两宿主另验证撤销、复制共 4 组。确认请求体调整后，使用最终源码在两宿主复跑 390×844 的原生确认，测试 API 捕获的材料证据、教材编辑及复习身份均保留，展示字段已移除。请求体调整无渲染改动。归档 590 个文件与各自 SHA-256 全部核对通过。[原生截图与节点归档](textbook-knowledge-20261114/native-simulator.zip) · [原生哈希](textbook-knowledge-20261114/native-sha256.json) · [矩阵源码](textbook-knowledge-20261114/frontend-matrix-source-sha256.txt) · [纯复习复验源码](textbook-knowledge-20261114/frontend-native-source-sha256.txt) · [最终源码](textbook-knowledge-20261114/frontend-source-sha256.txt) · [最终确认请求](textbook-knowledge-20261114/native-confirmation-transport.json)
- 两档检查了长中文、带英语连字符内容、44px 触区和折叠、编辑、失败后重试、只读回看。对比度核对七对语义颜色，六主题最低 4.93∶1。模拟器 AX 树显示展开与复制的操作名，复制验证用微信 API stub。真机软键盘与安全区联动、系统字号、读屏和微信实网业务端到端仍是 `NOT_RUN`。[颜色对照](textbook-knowledge-20261114/contrast.json)
- 小程序主包最终源码 1,337,886 字节，较基线增加 17,574，低于 1,500,000 上限。主题资源 141,499 字节。`validate_design_evidence.py --check-current-policy --manifest <DREV>/APPROVAL.md` 与 `node tools/check_themes.js` 通过。批准设计 120 张独立导出与模拟器证据分别保存。[批准清单](../../docs/design/frontend/snapshots/UI-001/DREV-20261114-TEXTBOOK-KNOWLEDGE-01/APPROVAL.md)

## 独立评审和交付

- R3 首轮结论 `APPROVE_WITH_MINOR`，发现 CR-01。第二轮基于冻结的最终源码复验，结论 `APPROVE`，CR-01 已关闭，无新增或待解决代码发现。真实搜索、家长内容评阅、真机与发布仍分开验收。[独立评审](textbook-knowledge-20261114/independent-review.md)
- 微信开发上传、后端部署、真实环境开关、体验版、审核与正式发布均为 `NOT_RUN`。当前按 GOV-002 保留 `VERIFYING / specs/active/`。
