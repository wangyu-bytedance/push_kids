# EDU-00 实施交接 · EVD-EDU-00-03

2026-12-12，R3，本地合同实现与局部验证。基线 `codex/feat-001-kebiao-mcp`，HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b`。六个生产模块、一个测试文件及文档均在共享工作区，本 session 未暂存或提交。[完整任务快照](implementation-03.sha256)逐路径列出本次所有文件和 SHA-256，含未跟踪文件，清单本身的摘要另交主会话。未接管其他 owner 的 Git、文档或实现。

## 批准和边界

- [活动 Spec](../../../active/EDU-00-CONTRACTS-AND-DATA.md) 和 [公共合同](../../../education/EDU-CONTRACTS-01.md) 已回填 03。产品负责人于 2026-12-12 确认集中包后又明确“批准上述03修订及对应接线，继续实施”。[冻结 02](FROZEN-02.sha256)含审阅版正文、OpenAPI、样例与主包，[冻结 03](FROZEN-03.sha256)含双能力增量。执行 `shasum -a 256 -c specs/evidence/education-20261212/EDU-00/FROZEN-02.sha256` 和对应 03 命令，exit 0，6/6 与 7/7。[历史 SHA256SUMS](SHA256SUMS) 的前两项对应 reviewed-02 内原始字节，不能对已回填的活动正文直接复核。呈审脚本和标题中的 DRAFT 保留原样，生效批准见 [03 记录](FROZEN-03.md)。
- 02 定义 45 路径、47 操作、118 结构。03 按双能力协商有 46 路径、48 操作、124 结构，旧协议保留原形状。以下入口是类型、结构校验和纯比较，路由注册、事务授权、CAS、迁移与清理均归相应服务。Pydantic frozen 保证属性不可重新赋值，列表仍是可变 Python 对象。持久化与授权须从服务器权威快照复核，不能信任对象副本或客户端返回的快照。
- [R1](../REVIEW-CONTRACTS-02-R1.md) 与 [R2](../REVIEW-CONTRACTS-03-R2.md) 是设计核对。C01–04 保持待验。独立实现 Review 为 NOT_RUN，由主会话基于本快照另派新上下文只读 critical_reviewer。

## 消费路径

均相对 `apps/api/src/push_kids/`。完整名称和摘要见任务快照。

| 模块 | 实际入口与责任 |
|---|---|
| material_analysis/contracts.py | ActorScope、InputBinding、Batch、EvaluationRow、题源、阶段、错误和评测 DTO。03 的 Capabilities03、BatchSnapshot、CancelPending.matches(snapshot) 比对四版本。业务方仍须先验作用域、原键重放、锁和 CAS。 |
| knowledge/content_contracts.py | 六类 Content、ContentView、Point、TargetProposal、DefinitionKey。48 KiB 内容片和读降级。 |
| knowledge/curriculum_directory_contracts.py | PublicDirectory.read(DirectoryRequest) → DirectoryPage，DirectoryProof、BookSnapshot、ResolveRequest/Result、Resolution、列表 DTO。知识域不依赖材料实体或进度域，未开放真实来源。 |
| learning/education_contracts.py | LearningStart、聚合/成员、LearningConfirm、逐项 SaveReceipt、覆盖及补录命令与收据。rejected_choices 使用当前主体、获发菜单的主体、当前 InputBinding、批次和按聚合索引的可信菜单，只返回有问题的键。03 的 ReceiptRef、ReceiptRefPage 限根引用，不能当作写权限。 |
| mistakes/education_contracts.py | MistakeStart、Recognize、逐题 Observation、决定/订正/学习资格。判题例外不变。 |
| curriculum_progress/contracts.py | 进度、候选页、Select、BackfillConfirm、撤销及选择取消。Select03 增加 SelectAllExcept 和 SelectChapterExcept，原 Select 不收排除。 |

material_analysis.contracts.decode_request(model, raw) 校验原始 UTF-8 字节、嵌套重复键、非有限常量与严格字段。encode_success(data) 生成含 edu.2 信封的字节。超额抛 needs_split。10 及各路由仍须在流式读入时限长、正确映射错误和使用实际编码做预算。不可打印请求、响应或令牌。知识域与材料域的叶子标量采用相同约束并由对照测试守护，避免反向导入。当前目录、选择和收据端口的真实消费验收归 01–08/10。

## 真实执行记录

环境 uv 0.9.18，Python 3.12.11，pytest 8.4.2，Pydantic 2.13.5，ruff 0.16.5，mypy 1.20.2。集成使用项目测试应用、内存或隔离 SQLite、临时媒体和合成/fake 来源。常规 pytest 的 1 warning 为现有 Starlette TestClient/httpx 弃用提醒。

1. [首轮历史基线](HANDOFF.md) 38 passed，旧证据仅作原行为对照。实施命令 `uv run --no-sync pytest tests/contract/test_education_contracts.py -q --tb=line`。02 基础结构可导入后首次 23 failed、46 passed，exit 1，原因包括引用、版本、来源、授权和续量反例未拒绝。[Red](red-02.sha256) 后补校验，69 passed，exit 0。
2. 同命令追加菜单、字节和敏感值反例。初次 13 failed、72 passed 中 1 项由测试填充游标超长造成，不能计作业务 Red。改为最多 50 行填充后重跑 13 failed、72 passed，exit 1，单独确认 65537 字节实际未抛错。[第二次 Red](red-wire-02.sha256) 后补菜单/版本、重键、超额、时区和令牌 repr 保护，85 passed。新增旧读案例时误把目录断言插入旧选区用例，联合执行 1 failed、202 passed，exit 1，NameError 属于测试位置错误。恢复断言归属后 02 定向 87 passed，exit 0，[阶段摘要](green-02.sha256)。
3. 03 最小可调用分支初测 7 failed、101 passed，exit 1，取消漏核提案/决定/活动稿、重复排除及根引用可通过。[Red](red-03.sha256) 后补判断。重试并行 01 的 service.py 缺 BatchSnapshot 导入，conftest 收集失败 exit 4，不计 Red。临时 `uv run --no-sync pytest tests/contract/test_education_contracts.py -q --tb=line --noconftest` 108 passed，exit 0。01 修复后原正常入口再跑，**108 passed，1 warning，exit 0**。
4. `uv run --no-sync pytest tests/integration/test_canonical_knowledge_intake.py tests/integration/test_automatic_intake.py tests/integration/test_mistake_notebook.py tests/integration/test_edit_drafts.py -q --tb=line` 初次 47 passed，exit 0。相邻命令 `uv run --no-sync pytest tests/unit/test_question_segmentation.py tests/unit/test_knowledge_content_templates.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_material_analysis.py tests/integration/test_education_textbook_resolution.py -q --tb=line` 初次 64 passed，exit 0。合并回归命令如下。03 首次 235 passed、2 failed，exit 1。并行新增的 test_disabled_auto_intake_has_a_typed_zero_acceptance_response 两个参数期望专用错误码，观察到旧 conflict。确认对应 owner 已补 AutomaticIntakeDisabledError 后重新执行，**240 passed，1 warning，exit 0**。运行[开始](regression-start-03.sha256)和[结束](regression-end-03.sha256)记录所列路径，01 的 service.py 和 test_material_analysis.py 在运行中变化，联合结果仅作联调观察。未修改其他 owner 文件。
5. `uv run --no-project --offline --with 'openapi-spec-validator==0.7.2' --with 'jsonschema==4.25.1' python specs/evidence/education-20261212/EDU-00/verify_delta_03.py` exit 0，复现 02 三处缺口，叠加 03 结构并核 5 正 8 反。原 OpenAPI、样例校验命令见首轮证据。最终静态检查如下，exit 0，ruff 7 文件，mypy 6 源文件无误，架构 5 policies / 286 modules。前期自动整理只对本任务文件执行 ruff check --select F401,I --fix 与 ruff format。未声称全库静态检查或全测试通过。

```bash
uv run --no-sync pytest tests/contract/test_education_contracts.py tests/integration/test_canonical_knowledge_intake.py tests/integration/test_automatic_intake.py tests/integration/test_mistake_notebook.py tests/integration/test_edit_drafts.py tests/unit/test_question_segmentation.py tests/unit/test_knowledge_content_templates.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_material_analysis.py tests/integration/test_education_textbook_resolution.py -q --tb=line
uv run --no-sync ruff check apps/api/src/push_kids/material_analysis/contracts.py apps/api/src/push_kids/knowledge/content_contracts.py apps/api/src/push_kids/knowledge/curriculum_directory_contracts.py apps/api/src/push_kids/learning/education_contracts.py apps/api/src/push_kids/mistakes/education_contracts.py apps/api/src/push_kids/curriculum_progress/contracts.py tests/contract/test_education_contracts.py --output-format concise
uv run --no-sync ruff format --check apps/api/src/push_kids/material_analysis/contracts.py apps/api/src/push_kids/knowledge/content_contracts.py apps/api/src/push_kids/knowledge/curriculum_directory_contracts.py apps/api/src/push_kids/learning/education_contracts.py apps/api/src/push_kids/mistakes/education_contracts.py apps/api/src/push_kids/curriculum_progress/contracts.py tests/contract/test_education_contracts.py
uv run --no-sync python tools/check_architecture.py
uv run --no-sync mypy apps/api/src/push_kids/material_analysis/contracts.py apps/api/src/push_kids/knowledge/content_contracts.py apps/api/src/push_kids/knowledge/curriculum_directory_contracts.py apps/api/src/push_kids/learning/education_contracts.py apps/api/src/push_kids/mistakes/education_contracts.py apps/api/src/push_kids/curriculum_progress/contracts.py
```

## TP 及未完成事项

| TP | 本地可复验范围 | 余项与 owner |
|---|---|---|
| 00-TP-01 | 两版字典与字段集、required、extra、正反例、严格布尔、片上限、无排期及续片关联 | FK/索引、真实 HTTP 及数据库约束由 10 汇总 |
| 00-TP-02 | 同题号不同键、漏键/重键/跨题、换家庭/孩子/actor、旧提案或输入、逐项隔离 | 服务事务内重核与零副作用由 01/03/04/05 验 |
| 00-TP-03 | 旧手动与自动授权、历史上下文、照片数缺省、旧区域换算、未知空值与未知模板只读。旧请求保持原路由 | 04/05/10 验双读全链、混批旧 writer 拒绝与历史收据 |
| 00-TP-04 | 纯模型导入约束、公开目录方向、运行/延迟依赖图检查通过 | 装配后 10 复查 |
| 00-TP-05 | 9 图、20/21 片、100/101 确认、100 节点/400 目标、65536/65537 字节、continuation 及长诗回读 | 实际供应商上下文/成本、全量规模及双库预算由 10 执行 |
| 03-TP-01 | 原 02/03 分离及任一版本变化拒绝 | 01 事务入口和 04/05 同事务参与，10 验迟到、并发、重放和媒体保护 |
| 03-TP-02 | 两种排除分支、0/1/100/101、重复、混合、124−1 后 100+23 合成投影 | 06/07 验完整差集、跨页、续签和实际原生操作 |
| 03-TP-03 | 0/50/51 条、根引用唯一性、游标、字段泄漏及响应预算 | 04/10 验自动提交两根、跨 actor 直查、重开、删除与索引计划 |

06 新报全 covered 不留行和跨学期共用同目录原书快照风险。已交 10 和主会话。建议对真实条目保留覆盖状态，公开差集过滤 covered，空结果须有同版证明。BookSnapshot 须与 progress.book_digest 相符，同键优先查收据。无可靠原件或跨版绑定时禁用，不能拿首次 Directory.book 代替其他学期的原件。未新增列或扩大权限。

已核 FEAT-001/014/016/017、Behavior Catalog、Architecture、UI 当前事实和发布文档。本变更新增局部合同及协议，无新增页面、注册、部署或旧路由替换，未发现已发布事实与本地合同层直接冲突。现有产品文档尚未宣告这些新能力，10 与主会话按集成版本补充新依赖、提案/正式事件、旧读、媒体守卫、确定性排期、逐题状态和发布恢复条件。旧 catalog_contracts.py 未改。独立实现 Review、完整联调、隔离 MySQL、全部 writer 与清理、真实 MCP/模型与三轮金标、原生/真机、生产迁库、云交付、上传、提审及发布均未由 00 执行。保留 active / APPROVED，未标 DONE。

会话 gpt-6.3-astra / high，未另设速度，未派子代理。用量明细不可见，收益 NOT_MEASURED。
