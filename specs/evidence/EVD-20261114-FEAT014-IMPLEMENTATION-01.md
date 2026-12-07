---
created: "2026-11-14"
updated: "2026-11-14"
type: evidence
status: partial
owner: FEAT-014 maintainer
---

# FEAT-014 — 今日复习题单本地验证

- 已批准：[FEAT-014-SPEC-01](../active/FEAT-014-DAILY-REVIEW-WORKSHEET.md)、[ARCH-20261114-REVIEW-WORKSHEET-01](../../docs/architecture/decisions/ADR-DAILY-REVIEW-WORKSHEET.md)、[DREV-20261114-REVIEW-WORKSHEET-01](../../docs/design/frontend/snapshots/UI-001/DREV-20261114-REVIEW-WORKSHEET-01/APPROVAL.md)；FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03。
- 工作区基础：`760adeed5169c0ff53a8f145544c9de56499b497`。先前未提交的教材校准、发布工具、治理文档和其他文件保留。源码及台账以同目录证据绑定；单独记录受影响路径和非本任务 diff。
- 不含云交付、实际孩子样本、家长内容接受或真机签收；模型请求仅使用通用合成知识点，已配置凭据不入日志/证据。

## AI 与真实联网（TP-03/04）

本机调用 `doubao-seed-2-1-pro-260628`。两个六点合成批次包含数学、语文、英语、自定义观察和缺年级，产出 12 道题。第一个批次尝试一次搜索，搜索阶段超时，仍写出 6 道纯 AI 题（约 31 秒）；第二批关闭搜索，写出 6 道（约 18 秒）。在另一次真实联网单题（约 22 秒）中，适配器核对完成的 `web_search_call`、`usage.tool_usage.web_search=1`、严格结构化参考和原生 HTTPS `url_citation` 的 URL 一致，保留 `m.zxxk.com` 的题级引用；一道同分母分数排序题及答案相符。

对照样例包括 `3/7 ○ 5/7 → ＜`、`38 + 46 → 84`、查「晴」的部首及其余笔画（「日；8 画」）和 `book → books`。初次有一道自定义纸杯塔题假设哪种摆法一定更稳，单次改写要求补充后，试题改为问公平比较时要保持哪些条件不变，答案列出杯数、层数、桌面及测试力度。定向复验「秧」查部首与其余笔画为「禾；5」，题干没有解法提示。一条中间探针因题干可能泄露答案被校验拒绝，重试成功。产量、出处硬验证与家长语义验收分开；人工接受仍 `PENDING`。

真实主链路使用 [`smoke-local.py`](review-worksheet-20261114/smoke-local.py) 从隔离 SQLite 档案、dashboard 到实际生命周期 worker、Ark 和题目详情验证。命令为 `PYTHONPATH=apps/api/src uv run --no-sync python specs/evidence/review-worksheet-20261114/smoke-local.py`，关闭搜索时追加 `--no-search`。以下耗时为本机单次样本，不代表峰值、承诺时延或线上成功率。

| 场景 | 实际状态 / 出处 | dashboard / 预约 / 题单成题 |
|---|---|---|
| 第二轮版本，搜索启用 | `used`，`m.book118.com`，762 B | 227 ms / 97 ms / 21.971 s |
| 第二轮版本，搜索关闭 | `not_requested`，无出处，616 B | 323 ms / 65 ms / 5.257 s |
| 脱敏修复中间版本，搜索调用不可用 | `unavailable`，无出处，仍成题 | 163 ms / 54 ms / 17.237 s |
| 较早成功样例 | `used`，`max.book118.com` | 173 ms / 55 ms / 18.314 s |
| 第三轮，搜索启用两次 | 均 `queued → running → failed`，一次尝试后公开码 `terminal_failure`，不能据此判断具体模型错误 | 无成题 |
| 第三轮，搜索启用重放 | `used`，`m.book118.com`，747 B；仅在捕获失败时打印受控类别的诊断包装，没有改变请求、写入或结果 | 180 ms / 66 ms / 14.428 s |
| 第三轮，搜索关闭 | `not_requested`，无出处，606 B | 216 ms / 63 ms / 4.095 s |
| 第三轮，正常命令实测降级 | `unavailable`，无出处但成功成题，615 B | 233 ms / 79 ms / 18.922 s |
| 最终代码，正常命令 | `unavailable`，无出处但成功成题，569 B；本次未拿到已核验的联网出处 | 301 ms / 82 ms / 19.653 s |
| 最终代码，正常命令重放 | `unavailable`，无出处但成功成题，565 B | 267 ms / 71 ms / 17.405 s |
| 最终代码，只读探针观察到实际工具 | 方舟返回 `completed` 与 3 条满足链接格式的原生引用，但单个 tool 项的 usage 为 2，超出一轮的采信约束；整次参考未采用。题单为 `unavailable`，继续纯 AI 成功。 | 成题 20.704 s |

成功样本观察到 `queued → running → succeeded`，仅围绕已选分数比较，参考答案正确，无学习记录或反馈写入，复习次数保持 0。中间也有一次并行试验的启用样本失败；同轮关闭样本通过。最初两次（Python 路径缺失、档案未选数学）在访问 Ark 前停止。第三轮完整输入隔离、搜索异常时清除来源并继续无工具拟题、输出不合格时失败状态均有自动化回归。保留实际失败与降级，不能由成功样本推算成功率。可重复使用公开合成 fixture。

## 代码与数据验证（TP-01/02/05/06）

环境：macOS arm64，Python 3.12.11，pytest 8.4.2，FastAPI 0.141.1，Alembic 1.19.1，Ruff 0.16.5，mypy 1.20.2，Node 22.22.0，ESLint 9.39.5。SQLite 内存与临时文件、本机隔离 Docker MySQL 5.7.44，非生产。以 `uv run --no-sync` 使用现有锁定环境。

| 实际命令 / 检查 | 范围与结果 |
|---|---|
| `uv run --no-sync pytest -q tests/unit/test_review_worksheet_selection.py tests/unit/test_worksheet_provider.py tests/unit/test_worksheet_contact_boundary.py tests/integration/test_review_worksheets.py tests/integration/test_review_worksheet_planning_flow.py tests/integration/test_review_worksheet_worker_runtime.py` | **89 PASS**。真实 dashboard 到题单涵盖到期、提前、家长手动预约；排除未选知识与活动。正式学习/反馈在出题前后不变，真实手动 complete / partial / reinforce 后仍能回看当天同一题。新增真实请求脱敏、连续轮询失败/恢复、关闭功能的共享内存事务，及 SQLite 文件库 8 个角色撤权竞态。 |
| `PUSH_KIDS_TEST_MYSQL_URL=<本机临时测试库> uv run --no-sync pytest -q tests/integration/test_review_worksheet_mysql.py` | **12 PASS**。每例新 utf8mb4 库，实际 Alembic 完整升到 0028 后 `command.check`、独立迁移/readiness、竞态验证与 FK 级联。SQLite 文件和 MySQL 分别验证同时重试为一成功一拒绝；新 app、engine 与 worker 接手持久待处理任务，提交后无第二份题单。真实认证的四个旧权限首次/重试写入都被拒。 |
| 数据库计划与大小 | MySQL 50,000 行测 claim/lease 走各自索引，家庭与孩子清理重用当日唯一键前缀；计划索引使用 `ix_daily_plan_items_plan_ordinal`，实际投影按 scope/order 且最多读取 121 行。SQLite 120 项上限、最多六题、预约不超过 16 个 SELECT；六道 240/120/240 字符 (UTF-8 四字节) 和两条长出处验证实际 HTTP ≤24 KiB。加入旧控制字符时旧读回复 **25,474 B**、新版本通过，不缩短题面或出处。 |
| `uv run --no-sync ruff check apps/api tests tools docs/design/frontend/prototypes/DREV-20261114-REVIEW-WORKSHEET-01 specs/evidence/review-worksheet-20261114` 与同路径 `ruff format --check` | PASS（最终 383 Python 文件，第三轮 377）。仓库根 `ruff check .` 仍有历史 2026-11-06 原型 167 项违规，根 `ruff format --check .` 仍有 9 个历史文件；对照 base 未改。属于仓库级 FAIL，未扩大范围修复。 |
| `uv run --no-sync mypy apps/api/src`；`uv run --no-sync python tools/check_architecture.py`；`uv run --no-sync python tools/validate_design_evidence.py --check-current-policy`；`git diff --check` | PASS：171 源文件、5 policies / 171 modules、DESIGN_EVIDENCE_VALID，diff 无空白错误。 |
| `npm test`；`npm run lint:miniapp`；`uv run --no-sync python tools/validate_miniprogram.py`；`node tools/check_themes.js` | **416 PASS**（题单 39），lint / 18 页面校验 / 六主题合同通过。源码 1,371,661 B（全工作区主题基线净增 51,349 B，预算 1,500,000 B），主题资源 141,499 B；本需求无新主题媒体、运行时框架、font 包；上传后的压缩包体 NOT_RUN。 |
| `uv run --no-sync pytest tests/e2e/test_live_parent_journey.py -q` | **1 PASS**；真实本机 Uvicorn、临时 SQLite，继续核验原有家长记录和复习反馈路径。该用例不替代真实模型题单 smoke。 |

`uv run --no-sync pytest tests/unit tests/integration tests/contract -q` 最终源码标准全量 **1,124 PASS / 72 SKIP**。第三轮两次标准全量分别均为 **1 FAIL / 1,115 PASS / 72 SKIP**，关闭题单的 `test_readiness_tracks_running_backoff_and_recovery` 首次期望 ready 得 503。主会话单独重跑该文件 8 PASS，独立 reviewer 同文件 7 PASS / 1 FAIL（另一条 `test_first_claimed_task_is_ready_during_analysis[True]` 超时）。该超时在基准提交的隔离副本标准命令也复现；基准副本另外因缺少发布构建输入和旧照片期望等有结果差异，不报告为可比较的干净全量。第二轮首跑 1 FAIL / 1,109 PASS / 68 SKIP，单文件 8 PASS，同阶段全量重跑 1,110 PASS / 68 SKIP。最终全量通过不改写既往结果，也未把两种间歇故障归因于同一根因。

较早用同一 MySQL 库跑整个套件有 1,135 PASS、1 FAIL、3 ERROR、4 SKIP：共享 staged 任务互相影响，另有历史迁移夹具环境问题；隔离重试 staged、grade、notification 和今日学习迁移用例分别通过（grade 路径保留一个条件跳过）。未重跑整个 MySQL 全量，不把隔离重试写成全量通过。第三轮分别使用全新 schema 跑本功能的十二例，见上表。

## 原生模拟器（TP-07）

微信开发者工具 `2.02.2609250` / 基础库 `3.17.4`，真实原生 WXML 与页面控制器的离线副本，不连用户数据。脚本 `prepare-native.cjs` 绑定源码哈希，覆写清单只有编译启动及合成 transport 的 5 个文件（包括本地云开关与启动页）。运行 `node specs/evidence/review-worksheet-20261114/collect-native.cjs <390|430> <DevTools auto 端口> <取证目录>`，再加 `--state=withdrawn,withdrawn-auth,withdrawn-role,day-rollover` 采集额外权限撤回和跨日。430 使用 iPhone 14/15 Pro Max 模拟档，原生 `wx.getWindowInfo()` 验证 430×932；390 同样测量 390×844。

- 第二轮两档各 126 场景（六主题各 20 批准状态＋一次已展开答案后撤回访问，共 240+12），截图、节点及摘要见 [native-simulator.zip](review-worksheet-20261114/native-simulator.zip)，[508 条逐文件哈希](review-worksheet-20261114/native-sha256.json)。压缩包 SHA-256 `8aa635241ea85255a479486b247cebca7d7b74ed182c139cc347290c75cb3200`；运行脚本写包后已逐条校验。原型 240 张和 12 组 HTML 流程仅作设计证据。
- 第二轮各 90 个详情，从实际截图像素验证标题与返回，[390 结果](review-worksheet-20261114/native-chrome-390.json) / [430 结果](review-worksheet-20261114/native-chrome-430.json)。首轮原 390 截图即使 WXML 几何通过，回放 84 张详情像素检查仍发现 34 张缺标题或返回；用同视口最终原生胶囊位置作对照，原始差异和可见控件记录在回归文件。当前 collector 每场从今日重开、等待原生转场收敛，题单显式用原生导航。
- [第三轮原生包](review-worksheet-20261114/round3-native/native-simulator.zip)，556 项 SHA，276 场景和 204/204 标题及返回，增加 HTTP 401 与实际刷新角色撤回；未测跨日定时器。文件绑定见[第三轮报告](review-worksheet-20261114/REVIEW-ROUND-3.md)。
- 最终 [原生包](review-worksheet-20261114/final-native/native-simulator.zip) 与 [580 项逐文件哈希](review-worksheet-20261114/final-native/native-sha256.json)，包 SHA-256 `033112d384e20a5735796170c29b95d2910084aa4bb7e2ff2c32edca556685ac`。两档各 144 个场景（六主题各 20 项批准状态、3 种访问撤回、1 个跨日），合计 **288 PASS**；[390 标题/返回像素](review-worksheet-20261114/final-native/chrome-390.json) / [430 标题/返回像素](review-worksheet-20261114/final-native/chrome-430.json) 合计 **216/216**。逐条核验归档及 194 条最终小程序源码 SHA。跨日原生样例打开答案、出处和草稿后，缩短等待并由生产回调清空画面；真实上海边界用两种异地时区 VM 核对。合成[题单截图](review-worksheet-20261114/final-native/preview-original-answer.png)可用于查看交互效果，不代表实际出题内容。
- 节点几何验正文 14px、交互框 44px、横向边界、入口在 Todo 上方、viewer 无编辑、失效不留答案和来源。12 份编辑状态检查切换主题后表单数据保留，偏好经存储重新初始化保持。入口用 DevTools `Element.tap`，返回调用真实 `wx.navigateBack`；部分展开/编辑/错误状态由原生控制器调用与合成接口设定，用于覆盖渲染和状态，不等同真机触控或真实弱网。真机 iOS/Android、读屏、大字、键盘遮挡与真实家长接受均 NOT_RUN 或 PENDING，上传包体未测。

## 独立评审、文档与交付（TP-08）

[第一轮](review-worksheet-20261114/REVIEW-ROUND-1.md) REQUEST_CHANGES（8 MAJOR、2 MINOR）；[第二轮](review-worksheet-20261114/REVIEW-ROUND-2.md) REQUEST_CHANGES（5 MAJOR），前轮 8 项已独立关闭。[第三轮](review-worksheet-20261114/REVIEW-ROUND-3.md) REQUEST_CHANGES（2 MAJOR），[冻结清单](review-worksheet-20261114/review-round3-sha256.txt) 330 路径。按[定向复核范围](review-worksheet-20261114/SUPPLEMENTAL-REPLAY-SCOPE.md)收窄到 SQLite 角色竞态和前台跨日，保留[同用例 Red/Green](review-worksheet-20261114/supplemental-red-green.md)，最终[源码清单](review-worksheet-20261114/review-supplemental-sha256.txt) 341 路径，SHA-256 `f468258441dcf62b8c3debfc2f2bfd7366517742bdf3023fd58260d0585cecb4`。[独立定向复核](review-worksheet-20261114/REVIEW-SUPPLEMENTAL.md) APPROVE，两项已关闭、无新确认问题。

已合并当前 Feature（FEAT-014、FEAT-001 今日入口、FEAT-006 清理范围）、BHV-047、Architecture/ADR、UI-001、README、Spec 索引及测试/发布说明。核对代码、批准设计和文档正文，未留下本任务的当前合同冲突。对照 FEAT-002 的家庭角色、FEAT-005 的档案访问和 FEAT-013 正式年级边界，这三项既有合同保持；跟进题单只在本地启用。前期已并行更改的其他工作区任务不纳入题单裁决。

微信云托管按[运行手册 §2.1](../../docs/operations/WECHAT-CLOUD-HOSTING.md#21-编写代码时的强制注意事项)不能使用此本地任务循环。本次未部署或上传、未开启云端开关；体验、审核、正式发布、生产凭据和搜索实测均 NOT_RUN。实际生产仍采用历史 040 / 0027 和 0.1.20 交付记录。下一步须批准有持久执行保证的任务入口、验证 0027 → 0028 与旧后端恢复兼容，再按发布手册做真实云端 smoke。Spec 为 `VERIFYING`，留 `specs/active/`；总体验收 `PARTIAL`。
