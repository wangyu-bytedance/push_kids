# EDU-10 · 双库 HTTP 与受限取证

2026-12-12，`codex/feat-001-kebiao-mcp` @ `25412ff2605562e52ea65b0aff6e299669c12f8b` 加本地未提交路径。EDU-10-SPEC-03，ADR-EDU-10-01，EDU-CONTRACTS-02/03。R3，APPROVED、PARTIAL、NOT_DELIVERED。[前轮迁移与演练](INTEGRATION-03.md) · [首次实施](IMPLEMENTATION-02.md) · [批准和边界](../../../education/EDU-SESSION-EXECUTION-20261212.md)。

## 真实入口和范围

全部使用合成输入与本机临时数据库。初期按调用方显式装配到 create_app 创建的应用。UI05 交接后，工厂统一注册，见文末。装配默认禁止新能力，授权后可单独允许家长确认或已存作答动作。只读、取消和旧端拒绝仍保留。没有打开自动写入、真实识别、目录补录、模型外发或计费。

- TP-02/03/06。04 提案夹具经 01/02/03/04 的合成记录开始，再走真实 HTTP。确认开关初次缺失 TypeError，增加显式装配后 SQLite 定向 1 passed。未确认返回 422 且学习记录 0，跨家庭 404。已确认后同键重放、按批发现、按键重开、两页不同题的已学来源均实跑。最终 1 学习、1 复习、0 反馈。没有经过真实模型。01、04 对自动保存完整性、03 对目标证据的后续修改需另验。
- TP-02/03/06。使用 05 合成已核错题夹具，首次缺少动作开关 TypeError。补入仅 actOnAttempt 后 SQLite 定向 1 passed。跨户拒绝，家长标已订正、同键重放、过期版本撤回冲突、有效撤回重放、回看 404。其余作答与两页来源保留，学习、复习、反馈、复习队列均 0。此测试不证明识别或判题正确。迁移 MySQL 版最初 3 passed / 1 failed，05 位于第 529 行的夹具沿用未持久化微秒租约，在 reserve_shard 被拒。05 [按已提交的数据库租约重读](../EDU-05/EVD-05-LEASE-03.md) 后两条 HTTP 用例双库共 4 passed / 1 warning，退出 0，临时实例已销毁。未减弱任何授权或租约条件。
- TP-02/06。取消在并发修改期间发生 HTTP 500，含 MySQL 的组合在 29 passed / 1 failed 处终止，本地 30 passed / 1 failed / 9 skipped。对合成用例仅观察异常类和栈位置，定位到 learning/education_service.py 的 cancel_drafts 错用 SQLAlchemy not_in_。04 修正后 SQLite 31 passed / 9 skipped。此处为当时工作树，未覆盖后续增量。
- TP-03/06。06 需要从原选择操作重核范围。首次 selection_scope 缺失，SQLite AttributeError。新增内部受限读取，核命令白名单、已提交状态、原登记行、家庭、孩子、家长、进度与选择编号，验证受保护请求及具体 POST 路径摘要。只返回选择范围字典，不返回签名或全部请求。SQLite 单项通过。复合范围、续片状态及选择替换由 06 验证。无新表、公开字段或接口。
- TP-02/03。最初装配未提供 resolution_questions，导入失败。原计划另取父整题，01 提供 get_context 后改用同锁受限来源投影。20 个子题在后一片，共享上一片直接父题的题干。只加载本片题及独立的共享来源映射。过量、错误题键、错误输入与决定版本变化均拒绝。SQLite 定向 1 passed。此处仅验证交给查证器的输入，不是全链查证结论。
- TP-04/07。小程序静态脚本独立执行退出 1，当时共享树 1,514,325 B，超过 1,500,000 B 上限 14,325 B。未改阈值或跳过资源。这是 UI05 交接前的失败记录。交接后已复测传输和静态包体，见下文。两档原生、真机、云验收和发布 NOT_RUN。
- TP-05/09。[匿名人审准备与映射](REVIEW-INPUT-03.md)未变。66 张只登记草稿，未冻结人审、文档族或金标。模型、MCP、真实三轮 NOT_RUN。TP-08 未发布。测试未用真实档案，未进行实际儿童资料清理。

## 本轮命令

```bash
PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider --tb=short tests/integration/test_education_end_to_end.py -k learning_http
PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider --tb=short tests/integration/test_education_end_to_end.py -k mistake_http
PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider --tb=short tests/integration/test_education_operations.py -k selection_scope
PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider --tb=short tests/integration/test_education_end_to_end.py -k education_http
PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider --tb=short tests/integration/test_education_end_to_end.py -k resolution_questions
PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider --tb=short tests/integration/test_education_migration.py tests/integration/test_education_operations.py tests/integration/test_education_end_to_end.py tests/integration/test_data_deletion.py tests/integration/test_canonical_deletion.py
.venv/bin/ruff check apps/api/src/push_kids/persistence/education_operations.py apps/api/src/push_kids/platform/database.py apps/api/src/push_kids/bootstrap/education_selection.py apps/api/migrations/env.py apps/api/migrations/versions/20261212_0036_education_expand.py tests/integration/test_education_migration.py tests/integration/test_education_operations.py tests/integration/test_education_end_to_end.py tools/evaluate_education.py apps/api/src/push_kids/planning/service.py apps/api/src/push_kids/platform/config.py apps/api/migrations/versions/20261212_0037_education_snapshot_guard.py apps/api/src/push_kids/bootstrap/education.py apps/api/src/push_kids/agent_processing/worker.py apps/api/src/push_kids/data_management/worker.py apps/api/src/push_kids/bootstrap/analysis_completion.py && .venv/bin/ruff format --check apps/api/src/push_kids/persistence/education_operations.py apps/api/src/push_kids/platform/database.py apps/api/src/push_kids/bootstrap/education_selection.py apps/api/migrations/env.py apps/api/migrations/versions/20261212_0036_education_expand.py tests/integration/test_education_migration.py tests/integration/test_education_operations.py tests/integration/test_education_end_to_end.py tools/evaluate_education.py apps/api/src/push_kids/planning/service.py apps/api/src/push_kids/platform/config.py apps/api/migrations/versions/20261212_0037_education_snapshot_guard.py apps/api/src/push_kids/bootstrap/education.py apps/api/src/push_kids/agent_processing/worker.py apps/api/src/push_kids/data_management/worker.py apps/api/src/push_kids/bootstrap/analysis_completion.py && .venv/bin/mypy apps/api/src/push_kids/persistence/education_operations.py apps/api/src/push_kids/bootstrap/education_selection.py apps/api/src/push_kids/platform/database.py apps/api/src/push_kids/planning/service.py apps/api/src/push_kids/platform/config.py tools/evaluate_education.py apps/api/src/push_kids/bootstrap/education.py apps/api/src/push_kids/agent_processing/worker.py apps/api/src/push_kids/data_management/worker.py apps/api/src/push_kids/bootstrap/analysis_completion.py --follow-imports=silent && .venv/bin/python -B tools/check_architecture.py
.venv/bin/python -B tools/validate_miniprogram.py
```

双库沿用[前一轮隔离环境和命令](INTEGRATION-03.md)。HTTP 两例的目标分别为 test_education_end_to_end.py::test_learning_http_parent_commit_and_reopen 与 test_education_end_to_end.py::test_mistake_http_correction_never_schedules。MySQL 5.7.44 使用本地临时容器、受限回环地址和一次性随机测试凭据，数据库由原隔离夹具迁至 head。不得复制真实连接串。定向运行未提供临时 MySQL 时对应参数化用例明确 skip。

## 恢复条件

[当前事实合并清单](CURRENT-FACTS-04.md)标明交接后已更新的文档。独立实现 Review、受信媒体预览、完整执行器、跨阶段预算、全规模 SQL、补录覆盖事件及双端接线仍待验证。未扫描、预算耗尽和重号的修复只在合成切片联验，不能推断真实识别效果。当前独立评审已报告的错误收录和不完整自动登记均阻断新写开启。旧卡来源计数接口与取材持久复用方案如形成新边界，由 00 与主会话另行呈审。无真实授权前不外发、不迁生产库、不提交发布，未交付 Spec 留在 active。


## 2026-12-12 至 13 日 · 工厂、客户端和整批终结增量

[UI05 正式交接](../../UI05-EDUCATION-HANDOFF-20261212.md)后在原工厂追加具名引入与一次 install_education。合入前 app.py 为 `9f58e9cb0f68b8084a6a051d6f20c45618d53abff8a3b8ea6a86f74cd9d1b623`。复用原教材注入，生产入口没有允许执行新写的配置。以下为未提交的联合工作树，批准依据为[执行记录](../../../education/EDU-SESSION-EXECUTION-20261212.md)和[冻结 03 清单](../EDU-00/FROZEN-03.sha256)。代码检查和测试结果按发生顺序分开。

- TP-02/06。发现默认关闭时双能力协商漏返 contract_revision，实测 KeyError。修正后旧端仍不返该字段，双能力返回规范版本且默认开关关闭。46 路径、48 操作按 OpenAPI 比对，命令可见不意味着允许执行。早期组合 4 passed / 2 skipped，随后 17 passed，再到 33 passed / 9 skipped。中间一次 31 passed / 1 failed / 9 skipped 的 05 材料夹具未按新要求封口，修后按原入口复验。前期负载超过 300 时一组隔离 MySQL 在 480 秒超时，实例已回收。未强杀其他任务。
- TP-02/03/06。重放所需的根收据查询最初不接受 row_ids，归档后 GET capabilities 也失败，共 2 failed / 1 skipped。限定现有 page_roots 仅按本家长、家庭、孩子、批次、confirmLearning 和 1..50 个已知行 ID 进一步取交集，拒空、重号、越界、游标混用，逐字节复核。01 在原锁传旧批次号，10 只绑定该命令，04 按实际 pending 最多八批重验。缺任一或其他主体的未决根由 04 拒绝并整体回滚。归档能力读取可用，禁止宣告新写，既有学习收尾由业务端再判。两项重跑 2 passed / 1 skipped。端到端另用真实保存服务在正式写入前注入一次异常，再经 HTTP 原四版本取消，验证取消重放、原根仍可发现、真实未决行变 rejected、版本只加一次、学习与复习均零。本地四个 HTTP 场景 4 passed / 3 skipped。
- TP-03/06。临时容器 MySQL 5.7.44 的登记、readiness、迁移、HTTP、旧迁移和触发器组合 42 passed / 14 warnings，退出 0，临时实例回收。含参数化 SQLite 及 MySQL，不能简写为 42 个 MySQL 测试。按[本轮起跑输入](PRE-DB-04.sha256)结束后复核，51 中 48 一致，04 education_service.py、test_education_confirmation.py 及 01 test_material_analysis.py 有变化。此轮在目标计划新代码之前。
- TP-02/06。03 经 01 get_context 提供直接父干及图示。20 个子题中 6 个同科可用，14 个跨科保持原边但不给共享内容。共享父只作受控上下文。原答、批注和邻题不得继承，纯共享父不独立计数。
- TP-06。新增宿主反例初次缺 freeze_learning_targets。实现后在同一活租约内，以生成方已确认终结的原始目标序列为独立预期，先核已封口独立单元、未落库、全量分片和生成序列，再固化每片预期。对照查证结果、03 已登记有序三元组和每项已存提案及查证，调用 04 发布和 01 原终结事务。调用方持有外部事务，出错必须整体回滚。验证同一题集合两个目标只写其一、只交第一片结果、错题、错序、重复、错误代际、未封口及全显式无目标，两个定向用例通过。没有从数据库前缀重建预期。01 另在原租约及终态核 p+1、输入摘要和全部目标，零目标只有所有物理题明确无目标时才可记状态且不授自动。
- TP-06 补充。对 _staged 捕获 NotFoundError 会把字节不符误当空的负例先失败。03 补严格 allow_empty，10 只在经核输入未写目标前或计划为零时请求真实零行返回空。移除异常吞并。后续 SQLite 五文件组合 36 passed / 10 skipped / 5 warnings，退出 0。[起跑清单](RUN-04-END-INPUTS.sha256)在结束后重核 57/59，仅两个外域测试文件变化。未提供隔离 MySQL 时对应参数跳过。04 与 03 随后接入 02 的完整来源映射，首轮缩小双库复查在 test_learning_http_parent_commit_and_reopen 的 SQLite 参数出现 409，重跑 SQLite 同一失败。此时[起跑清单](DEPENDENCIES-04.sha256)已有 02 content_templates.py 漂移，旧调用还将两题依据拆为单题字符串。已交 03/04 修调用，未放宽 HTTP 预期。
- TP-04/07。小程序传输、合并包体、保留图标重放及无损比对详见[包体证据](PACKAGE-04.md)。11 个前端文件串行 168/168，包体 1,498,774 B。原始风格原生两档、真机与其他主题原生没有执行，开关关闭的旧版不可作为新版验收。
- 定向静态最初存在行长、列表类型和可空 writable 三项问题。修正为显式类型和 active is True 后，17 文件 Ruff/format、11 文件 mypy、架构 5 策略 299 模块均退出 0。没有以局部检查替代全仓检查。

### 增量命令

```bash
PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider --tb=short tests/integration/test_education_operations.py tests/integration/test_education_end_to_end.py -k 'scoped_receipt_discovery or education_http_contract'
PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider --tb=short tests/integration/test_education_end_to_end.py -k 'http_cancel or education_http_contract or learning_http or mistake_http'
PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider --tb=short tests/integration/test_education_end_to_end.py -k target_plan
PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider --tb=short tests/integration/test_education_migration.py tests/integration/test_education_operations.py tests/integration/test_education_end_to_end.py tests/integration/test_data_deletion.py tests/integration/test_canonical_deletion.py
.venv/bin/ruff check apps/api/src/push_kids/persistence/education_operations.py apps/api/src/push_kids/platform/database.py apps/api/src/push_kids/bootstrap/education_selection.py apps/api/migrations/env.py apps/api/migrations/versions/20261212_0036_education_expand.py tests/integration/test_education_migration.py tests/integration/test_education_operations.py tests/integration/test_education_end_to_end.py tools/evaluate_education.py apps/api/src/push_kids/planning/service.py apps/api/src/push_kids/platform/config.py apps/api/migrations/versions/20261212_0037_education_snapshot_guard.py apps/api/src/push_kids/bootstrap/education.py apps/api/src/push_kids/agent_processing/worker.py apps/api/src/push_kids/data_management/worker.py apps/api/src/push_kids/bootstrap/analysis_completion.py apps/api/src/push_kids/bootstrap/app.py && .venv/bin/ruff format --check apps/api/src/push_kids/persistence/education_operations.py apps/api/src/push_kids/platform/database.py apps/api/src/push_kids/bootstrap/education_selection.py apps/api/migrations/env.py apps/api/migrations/versions/20261212_0036_education_expand.py tests/integration/test_education_migration.py tests/integration/test_education_operations.py tests/integration/test_education_end_to_end.py tools/evaluate_education.py apps/api/src/push_kids/planning/service.py apps/api/src/push_kids/platform/config.py apps/api/migrations/versions/20261212_0037_education_snapshot_guard.py apps/api/src/push_kids/bootstrap/education.py apps/api/src/push_kids/agent_processing/worker.py apps/api/src/push_kids/data_management/worker.py apps/api/src/push_kids/bootstrap/analysis_completion.py apps/api/src/push_kids/bootstrap/app.py && .venv/bin/mypy apps/api/src/push_kids/persistence/education_operations.py apps/api/src/push_kids/bootstrap/education_selection.py apps/api/src/push_kids/platform/database.py apps/api/src/push_kids/planning/service.py apps/api/src/push_kids/platform/config.py tools/evaluate_education.py apps/api/src/push_kids/bootstrap/education.py apps/api/src/push_kids/agent_processing/worker.py apps/api/src/push_kids/data_management/worker.py apps/api/src/push_kids/bootstrap/analysis_completion.py apps/api/src/push_kids/bootstrap/app.py --follow-imports=silent && .venv/bin/python -B tools/check_architecture.py
```

MySQL 沿用 [03 隔离程序](INTEGRATION-03.md)，从一次性临时目录执行 python -B -m pytest -p no:cacheprovider -q --tb=short -x，配置只来自隔离测试环境。42 项组合使用 tests/integration 下 test_education_operations.py、test_schema_readiness_mysql.py、test_education_migration.py、test_education_end_to_end.py、test_mistake_migration.py 和 test_canonical_knowledge_mysql.py::test_mysql_existing_schema_upgrade_preserves_data_and_triggers。只记录匿名用例与结果，不记录连接串。

### 恢复能力和不能开启的范围

- 受控正式确认片可按原操作恢复，取消时原根有终态。已登记的定位失败片与任务计量由 01 维护。新 worker 的可信媒体、实际领取、到期重领、真实模型完整生成和真实触发均未接入。旧 worker 只排除 Education。
- 同一代际中的计划只保存在宿主内存。目标生成结束到落库前丢失进程，现有摘要和 8 × 4 KiB 引用不能重建有序目标、内容、应查证片及尚未完成的尾部。换租约、重启或无完整生成原件不允许提交完整终结。00 已提出[恢复方案](../EDU-00/target-recovery-01/TARGET-RECOVERY-SPEC-01.md)，尚未获批或实施。完成摘要、历史根和业务计划不能互相替代。
- [新提案汇总](../REVIEW-PACKAGE-02.md)在本快照尚未实施。05 AI 参考载体仍失败，旧卡来源计数、取材请求重放、归档原稿改内容均有缺口。00 文本比较式、02 语义对应、独立评审和[核心回放草案](../../../../docs/quality/regressions/REG-20261212-EDUCATION-CORE-BOUNDARIES.md)仍待闭环。66 图候选只能供核对，不是金标。真实费用、外发、生产库、原生、真机、上传和发布均 NOT_RUN。


## 2026-12-13 · 04b 同版复验

03 的合成文本在两个独立位置各含图示 A──B、线段 AB 和共线条件。03、04 保留同题的来源键，把完整映射交 02 核对。原来只给指令的样本仍须待核。10 未改变 HTTP 成功条件，仍断言两条已学来源分别为 q1/s1 和 q2/s2、学习与复习各一条、反馈为零。

[61 项输入](DEPENDENCIES-04b.sha256)在以下两次运行前后逐项一致。第一次只用本机临时 SQLite，`test_education_end_to_end.py -k 'learning_http or target_plan'` 为 3 passed / 1 skipped / 12 deselected / 1 warning，未提供 MySQL。第二次启动新的隔离 MySQL 5.7.44，沿用上方 pytest 环境和如下六个节点，10 passed / 1 warning，15.88 s，退出 0，临时实例已回收。

- 两库各跑一次 `test_learning_http_parent_commit_and_reopen`、`test_mistake_http_correction_never_schedules`、`test_http_cancel_finalizes_interrupted_receipt` 和 `test_scoped_receipt_discovery_uses_a_single_seek`。末项在 test_education_operations.py，其他在 test_education_end_to_end.py。
- `test_target_plan_cannot_finish_a_staged_prefix` 和 `test_explicit_zero_target_plan_requires_the_full_sealed_input` 使用 SQLite app，各一次。没有以此宣称 MySQL 验过计划恢复。
- 复验后 02 内容校验及 03 两个测试文件继续变化。03 另有同一题包含相反指令、提案选中全部来源仍可能建定义的反例。04 整文件归档原稿改内容仍在 02 的孩子守卫被拒。保留复验时的结论和后续风险，不将局部通过扩为整链许可。
- [08 首轮评审](../REVIEW-EDU-08-IMPLEMENTATION-R1.md)含跨档案遗留题目阻断项。08 在改的 4 个生产文件已经偏离 233 文件前端快照，168 项和包体数字只适用于先前工作树。05 的时间模式实际按发生时间排序，未给出全日题数。知识点模式当前只有题流内标题。详见[当前事实](CURRENT-FACTS-04.md)。


- 重放 04b 的依赖变动可使用 [02 原件](../EDU-02/TEMPLATE-CONTEXT-RED-08.py.txt)、[03 目录夹具](../EDU-03/reviewed-local-08a/test_education_curriculum_resolution.py.txt)和[03 写入夹具](../EDU-03/reviewed-local-08a/test_education_textbook_resolution.py.txt)。三个原件按 04b 原始路径的哈希核对一致。前端后续 8 处变化及超限另记[包体记录](PACKAGE-04.md)。
- [计划恢复方案首轮意见](../REVIEW-EDU-TARGET-RECOVERY-DESIGN-R1.md)列出执行器、原始计划重算、逐调用预留、混合无目标及完整内容批读五项问题。当前只实现在同一有效租约下核验完整原件的辅助函数。新方案没有获批、没有接入真实生成器。
