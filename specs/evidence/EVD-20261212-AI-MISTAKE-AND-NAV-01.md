# 2026-12-12 · 错题独立核对与 6B 联调

[判题 Spec01](../active/FEAT-017-AI-MISTAKE-CHECK.md) 与 [ARCH-01](../../docs/architecture/decisions/ADR-20261212-AI-MISTAKE-CHECK.md) 为 R3。[导航 6B](../active/FEAT-001-NAVIGATION-SIMPLIFICATION.md) 为 R2。用户批准两项及判题[设计](../../docs/design/frontend/snapshots/UI-019/DREV-20261212-AI-MISTAKE-CHECK-01/APPROVAL.md)。范围限本地实施。竞赛入口暂缓。两项保留 VERIFYING / active，未部署、未上传、未发体验版、未提审或正式发布。

## 基线及验证

基线 HEAD fdd14d497ec69dd7dabdb6dd25223e04a6b12d16。实施前已有未提交的学习、错题集、今日和 6A 工作。原三组前端定向基线 29 通过，旧菜单第二项为日程，迁移头 0033。分别沿用旧导航和旧转录模式进行比较。

- [6B 实现及 Red](navigation-6b-20261212/IMPLEMENTATION.md)先观察到六项失败，定向 44 通过。合并后使用以下检查。[后端策略 Red](ai-mistake-check-20261212/red.log)及[前端 Red](ai-mistake-check-20261212/web-red.log)分别 4 项失败，服务旧模式拒绝 assisted，能力查询原为 404。首轮格式调整产生的 Python 缩进错误已修复并重跑。
- [删除回放 Red](ai-mistake-check-20261212/delred.log)复现删除一题丢失另一页待核项，修正后验证剩余页、复选与家长收录。[定向 45 通过](ai-mistake-check-20261212/target3.log)，命令 `uv run --no-sync pytest -q --tb=short tests/integration/test_assisted_worker.py tests/integration/test_mistake_{assisted,cloud,migration,notebook}.py tests/unit/test_{assisted_mistake_check,mistake_policy}.py`。
- [全量 Python 首轮](ai-mistake-check-20261212/all.log) 1778 通过，168 跳过。此轮早于最终的删除及重试增量。[隔离 MySQL 5.7.44](ai-mistake-check-20261212/mysql.log)基于临时容器和迁移库，3 通过，容器已销毁。同一版本两次互斥决定仅一次成功、同键纠错只生效一次。原有 50,000 题 100,000 次作答查询计划 6 条查询，63,400 字节，索引 ix_mistake_subject。
- [npm test 和 lint:miniapp](ai-mistake-check-20261212/npmfinal.log) 508 通过，ESLint 退出 0。[检查结果](ai-mistake-check-20261212/gates2.log)覆盖 Ruff、格式、mypy、架构、源码预算、设计策略及两份 DREV 清单、脚本语法和 diff 空白。主题检查[六项通过](ai-mistake-check-20261212/themes.json)，资产 141499 字节，22 页，源码 1496317 字节，上限 1500000。两张替换图标约 1.86 KB，生成环境缺 Cairo，使用本地 Sharp 从同一 glyph 渲染。

## 范围与未验收项

| 验收点 | 结果 |
| --- | --- |
| AI01、AI02 | [真实任务边界、脚本化模型响应](../../tests/integration/test_assisted_worker.py)，独立标签共 13 项。老师标错和 AI 判错各收 1，明确判对及核对正确各排除 1，8 项待核对，1 项待补图。按此夹具误收 0、漏收 0，转人工含补图 9。另测等价分数、复算冲突、文本注入、缺题、单位、多解、跨页和不可信字段。仅验证服务端策略，真实 Ark 和家长内容验收 NOT_RUN。 |
| AI03、AI04 | [应用边界](../../tests/integration/test_mistake_assisted.py)和[并发](../../tests/integration/test_mistake_assisted_mysql.py)覆盖关闭开关、混合批次、零错、空转录失败、重放、删除、只读、跨域、归档、迟到、保留独立学习和超量。复用 0033、原任务和材料边界，不回扫历史。补图单独提交完整题图，未决项复试使用原输入。外部云媒体、跨设备、真实故障恢复 NOT_RUN。 |
| AI05、N01 至 N04、N06 | [前端判题](../../tests/frontend/ai-mistake-check.test.js)和[导航控制器](../../tests/frontend/navigation-6b.test.js)验证能力回退、冲突、撤销、切孩子、草稿保护、入口过期和旧链接。原生截图覆盖记录、核对、误收撤回入口、长题、历史、空态、只读、失败及五个主 Tab。系统弹窗、真机读屏、相册、弱网、键盘、真实冷启动和全部宿主手势 NOT_RUN。 |
| N05、N07、N08 | 无竞赛入口、报表计算、通知落点生成或旅行数据改动。旧通知仍走 calendar 兼容页。记录徽标和选中状态按路径绑定。资源、主题切换与偏好由静态检查、原生主题同步和 VM 套件覆盖。独立评审单列。 |

## 原生检查

`uv run --no-sync python tools/prepare_mistake_native.py <新副本>` 建立仓库外禁传输项目。官方开发者工具 auto 接入该副本，按两个实际设备尺寸运行 `node tools/mistake_native.js <宽度> <端口> --assisted --project=<新副本> --output=specs/evidence/ai-mistake-check-20261212/native`。主题取注册表。仅注入合成页面状态，业务处理器另由测试覆盖。首版按钮默认宽度仅 184px，调整局部选择器后重建副本，390 视口回执行宽 320px。老师详情场景名修正后按同一副本哈希续跑。

- [390×844](ai-mistake-check-20261212/native/390/matrix.json)及[430×932](ai-mistake-check-20261212/native/430/matrix.json)各 28 场景 × 6 主题，合计 336 个 PNG 和 5472 个节点。逐一复核 PNG SHA-256、视口、水平边界、受测按钮和 Tab 高度、当前 Tab 路由与主题、外部传输次数 0。模拟机型已还原，副本已关闭。
- 开发者工具的页面呈现检查不替代真机操作或真实模型准确性。开关默认关闭，后续按[发布说明](../../docs/deploy/README.md)另行验证及授权。两端云交付均 NOT_RUN。

## 修复与复验

[首轮独立评审](ai-mistake-check-20261212/REVIEW-01.md)确认两项 MAJOR 和一项 MINOR。修复范围仍在原批准修订内。新证据按增量保留，未覆盖首轮结果。

- NAV-R1 从错题切回学习的[首败](ai-mistake-check-20261212/nav-return-red.log)为两例。修复后[首轮 11 项](ai-mistake-check-20261212/nav-return-green.log)通过，再补忙态与迟到确认。AI-R3-02 历次作答列表的[首败](ai-mistake-check-20261212/historyred.log)为一例。两组前端[最终定向 17 项](ai-mistake-check-20261212/webfinal.log)通过。
- AI-R3-01 原批重试失败后被锁的人工路径[首败](ai-mistake-check-20261212/terminalred.log)为一例。最终按上文相同命令[后端定向 46 项](ai-mistake-check-20261212/target4.log)通过，覆盖实际 Worker、家长收录、排除和按次撤回。[隔离 MySQL 5.7.44 复验](ai-mistake-check-20261212/mysql3.log)执行 `uv run --no-sync pytest -s -q --tb=short tests/integration/test_mistake_assisted_mysql.py tests/integration/test_mistake_notebook_mysql.py`，3 项通过。临时容器已清理。
- [前端全量摘要](ai-mistake-check-20261212/web3.log)记录 512 通过，lint:miniapp 退出 0。[静态检查](ai-mistake-check-20261212/gates4.log)含 Ruff 和格式、mypy 243 文件、5 项架构策略、22 页小程序、现行设计规则和两份批准清单、原生工具语法及 diff 空白。[主题检查](ai-mistake-check-20261212/themes-r2.json) 6 项通过，资产 141499 字节，源码 1497188 字节，较预算少 2812 字节。
- [第二轮 Python 全量](ai-mistake-check-20261212/all2.log)在终态修复前启动，1780 通过，168 跳过，1 失败。test_analysis_exposes_bound_review_material 在创建学习输入时返回 404，[单独重跑](ai-mistake-check-20261212/bound.log)通过。现象和[已有内存 SQLite 与调度竞争](../../docs/quality/issues/ISS-20261211-MEMORY-SQLITE-NOTIFICATION-TEST-RACE.md)相似，未证明该次失败根因。保留失败记录，未修改原夹具或环境配置。
- 最终应用代码在本次测试进程内关闭通知通道，运行 `PUSH_KIDS_NOTIFICATION_CHANNEL=disabled PYTHONDONTWRITEBYTECODE=1 uv run --no-sync pytest tests/unit tests/integration tests/contract -q -p no:cacheprovider --tb=short`。[隔离全量](ai-mistake-check-20261212/isolated.log) 1782 通过，168 跳过，190 条警告，进程退出 0。该结果不覆盖默认通知配置下的失败记录，也不关闭原问题。

首轮原生快照与修复后的前端相差 records/index.js 和 mistakes/detail.js、detail.wxml。增量使用同样的两档和六主题，重新采集学习、回执、核对、详情、单次作答、历次列表六个场景。[390](ai-mistake-check-20261212/native-r2/390/matrix.json)与[430](ai-mistake-check-20261212/native-r2/430/matrix.json)共 72 个 PNG、1044 个节点。全部图片摘要相符，水平溢出和所测触区不足均为 0。列表新增 historyList。原 history 只代表单次作答。

在仓库外新副本用 `tools/prepare_mistake_native.py <新副本> --navigation-lifecycle`，使用同一原生脚本加 `--assisted --route-smoke` 运行[390](ai-mistake-check-20261212/native-routes/390/navigation.json)和[430](ai-mistake-check-20261212/native-routes/430/navigation.json)共 12 组往返。错题集与记录使用原始生命周期，从错题集添加，调用今日页实际学习入口，再次进入记录，核对表单、输入与回执保留、主题、一次性意图和传输次数 0。今日页初始化与请求使用离线夹具。两套增量证据内生产源码 SHA-256 均与此次修复一致。真实触摸、系统弹窗与真机冷启动仍未验收。

## 独立评审与成本

[评审工作树快照](ai-mistake-check-20261212/review-snapshot-01.json)含 HEAD、受影响及并行工作树文件的相对路径、删除标识、内容摘要和未跟踪文件，审查以两份 Spec 及上述路径划界。原始截图与证据可据清单复核。主会话负责核对适配器、客户端、原生与文档。两块可分离实现由 boundary_implementer 负责导航和错题存取。R2 reviewer 与 R3 critical_reviewer 独立审查。主会话实际档位、速度与各方 token 计量不可见，无同等验收对照，成本收益 NOT_MEASURED。

[修复后工作树](ai-mistake-check-20261212/review-snapshot-02.json) SHA-256 302958d5a04e69516db5a1eae954fff5f87814361804ae23917435aedb7906f6。[第二轮独立复评](ai-mistake-check-20261212/REVIEW-02.md)两份 APPROVE，三项均已关闭，未新增确认问题。首轮到复评为一次修复迭代。R2 和 R3 分别由 reviewer、critical_reviewer 复核，按项目角色配置为 gpt-6.1-sol / high。实际代理计量和分工收益无可比数据。复评后只追加本记录、独立报告和隔离全量日志，未改应用、测试、设计或批准范围。

## 文档与交付核对

已核对 AGENTS.md 的 FEAT-017 例外、FEAT-001/005/006/007/012/017、行为目录 BHV-041/048、架构和 ADR、UI-001/017/018/019、设计和工程约束、测试策略、发布说明及 Spec 状态和索引。明确区分原转录模式、独立核对、另行确认学习。当前五项底栏和旧链接保持一致，竞赛入口暂缓。未发现本轮范围内仍需裁决的代码与现行文档冲突。技术开关由 API、Worker 共同控制，独立核对默认关闭。两份 Spec 状态均为 VERIFYING，留在 active 等待各自匹配的云交付。真实内容与设备验收、云端及后续发布阶段分别跟踪。
