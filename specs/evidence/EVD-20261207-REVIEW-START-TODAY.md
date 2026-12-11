# EVD — 126项复习从今天开始：调查、实施与生产验证

- Date: 2026-12-07，上海时间。
- Spec: [SPEC-20261207-REVIEW-START-TODAY-01](../completed/OPS-20261207-REVIEW-PLAN-START-TODAY.md)，DONE/completed；用户2026-12-07回复“修改一下不要今天为空，从今天开始”批准，16:21生产交付并独立复验。
- Source baseline: `566d3d257f569aa715f6a985faddc3c9bfe43cc7`，调查开始工作区干净。
- Method: 主会话完成限定只读调查、CLI、云端操作与收尾；按AGENTS对较大R2切片派发boundary_implementer负责planning合同和隔离测试，后续固定快照独立review。模型成本对照NOT_MEASURED，不声称有已测节省。

## 实际调查

读取原02 Spec/执行证据、Feature001/014、Behavior Catalog、现有日期纯政策、日计划物化/空计划重评及队列合同。通过原维护工具的受控配置建立生产连接，每次会话显式`SET TRANSACTION READ ONLY`；没有调用业务写入口或运行原reset apply。

成功脚本：本聊天私有产物`inspect_review_plan.py`，命令`uv run python /Users/bytedance/.codex/visualizations/2026/12/07/01a24f82-0091-7511-a0a2-c284a3cb0c89/inspect_review_plan.py`。脱敏摘要保存为同目录`reschedule-readonly-summary.json`，完整拟议日期及逐日条目表仅保存在权限0600的私有文件，不进入repo。

| 检查 | 实际结果 |
| --- | --- |
| 126份Review存在、原回执verified、档案未冻结、预算30分钟 | PASS |
| 零复习反馈、零进度、零手动预约 | PASS |
| 今天到期0、最早12月8日、最末2027年1月24日 | PASS，证明已有排期而非完全缺失 |
| 今日计划 | provisional_empty，0项/0分钟，库存revision匹配；不应声称刷新页面会自动提前明日日期 |
| 题单/选题 | ReviewWorksheet0、BankWorksheetPick0 |
| 题库状态采样 | ready118、needs_confirmation5、failed3；内容未全部完成，不以此证明质量 |
| 新T0确定性草案 | 12月7日—2027年1月23日，126项、42个首检日、每个3项，全部比原日期早1日；仅本地计算 |
| 原日期逐项绑定/今日建议材料 | 126个绑定均匹配原蓝图；今日拟议3项均ready。ready不是家长内容验收 |

调查中第一条内联命令因未设置应用导入路径产生ModuleNotFoundError；补路径后曾将无child_id的ReviewFeedback及材料status字段误作state读取，发生AttributeError，均未写业务数据。读取模型修正后保存专用只读脚本执行成功；这些失败不计通过。

最终只读脚本SHA-256为`114c867228446a8e7c63eee201521068fbfc3fe11c330df6473e85d59b9f67ee`。`git diff --check`、两份新文档相对链接存在检查、逐日表126行及蓝图覆盖断言、私有日期表/逐日表0600权限检查均PASS。只修改Spec索引并新增Spec/EVD；未修改生产代码。当前正文与生产事实核对无冲突，Feature/UI/Architecture暂不提前更改。

## 实施与定向基线（批准后）

| 命令/检查 | 结果 |
| --- | --- |
| `uv run pytest tests/unit/test_catalog_release.py tests/unit/test_review_policy.py tests/integration/test_catalog_planning_reset.py tests/integration/test_empty_day_early_review.py tests/integration/test_review_worksheet_planning_flow.py tests/integration/test_review_inventory.py -q` | 55 PASS，6.99s，无skip；既有Starlette弃用warning |
| `uv run ruff check tools/reschedule_catalog_reviews.py`、`uv run ruff format --check tools/reschedule_catalog_reviews.py` | PASS |
| `uv run mypy tools/reschedule_catalog_reviews.py` | PASS |
| `uv run python tools/check_architecture.py` | PASS，5 policies/201 modules；最终源码另行复验 |
| 官方DevTools CLI `auto --project .../apps/miniprogram --auto-port 9420`、`node tools/release/wechat_readonly.cjs smoke 9420 prod-d2g14rwoycac6b45d flask-ik19` | 真实微信既有云链路7路200，没有伪造身份或提交复习反馈 |
| `uv run python tools/reschedule_catalog_reviews.py prepare --source <原私有manifest> --prepared <本聊天/reschedule-prepared.private.json> --output <本聊天/prepare-result.json>` | PASS，writes0，envelope digest `9b123895a2883911d53bb8df96ea459dcfa93db9ab961d209b5d9f41b65acbf3`；私有前像/学习事实与保护摘要已保存 |

### 新改期验证

- 诚实Red：初始不改日期的接口在`test_catalog_start_today_changes_dates_without_learning_progress`因实际12月8日、期望12月7日失败，exit1，不是import错误。
- `uv run pytest tests/integration/test_catalog_reschedule.py -q --tb=short`：最终13 PASS，15.38s，无skip。
- `uv run pytest tests/integration/test_catalog_reschedule_mysql.py -q --tb=short`：真实Docker MySQL5.7.44、127.0.0.1限定容器连接，原隔离harness随机创建/迁移/删除数据库，最终3 PASS，29.27s，无skip；实际投影、SQL回滚、持Child锁等待及预存RR快照后新事实current-read拒绝均覆盖。凭据只在测试进程内存注入，不输出URL。
- 测试开发期间曾丢pytest导入、误取summary字段、误期望complete为+1天。按真实既有政策纠正测试，complete实际为+3天至12月10日，未改普通曲线。MySQL首轮不存在默认库导致3 setup errors，不计通过；改用系统mysql作为连接默认库后隔离建库测试通过。
- 定向三份服务/测试Ruff和format、production模块mypy及diff检查PASS。主会话联合mypy曾发现CLI envelope推断类型错误（已补明确dict注解）及导入旧`tools/reset_learning_catalog.py:192`的既有nullable Child错误。后者不属于本次修改；CLI使用`--follow-imports=silent`限定入口核对，不把旧helper写成已修复。

生产dry-run/apply、独立review及真实微信运行态验收的最终结果见下节；完整题目内容仍独立待核。无新增runtime部署、Schema迁移、客户端上传或发布阶段切换。

### 独立Review首轮及定向修复

[Review](REVIEW-20261207-REVIEW-START-TODAY.md)首轮REQUEST_CHANGES，RCST-001/002为固定日期测试依赖宿主时间，以及TP-03新入口保护验证缺口；没有据此声称生产存在跨家庭写入错误。生产未执行。根因记录在[ISS](../../docs/quality/issues/ISS-20261207-CATALOG-RESCHEDULE-TESTS.md)。

修复没有改生产服务：测试统一冻结platform.time.datetime源（确认时间和现有PlanningService完整调用链），新增2035宿主模拟后固定回维护日的真实今日计划回放、兄弟/他家庭逐字段保护、有效重封摘要后的scope/ID/数量/offset/旧日期拒绝。SQLite最终20 PASS（24.05s），无skip。新增CLI三项保护路径测试：写前/写后保护漂移均回滚，提交后独立复验失败返回verification_pending且不再次apply；`uv run pytest tests/integration/test_catalog_reschedule_cli.py -q --tb=short`最终3 PASS（4.34s）。定向新增CLI测试Ruff/format、diff及架构201模块PASS。固定时钟后的MySQL结果和增量复评另记。

固定时钟后的真实隔离MySQL5.7.44最终3 PASS（36.37s），无skip。snapshot02完整11文件增量复评APPROVE，RCST-001/002 fixed，0新增确认问题。服务/CLI与首轮同字节；允许执行规定的生产dry-run，通过后限定apply，不预认生产验收已通过。

## 生产执行、真实微信与收尾

- 执行源码绑定snapshot02。最终prepare02仍writes0，envelope digest与原prepare一致；包含126份日期/版本前像和71表保护摘要。后续命令均使用私有`reschedule-prepared02.private.json`及独立output路径。
- `uv run python tools/reschedule_catalog_reviews.py dry-run --prepared <私有prepare02> --output <dry-run-result.json>`：dry_run_rolled_back，126精确新due、projection_drift0、writes_committed0。随后apply持锁前像再次匹配，证明演练没有留下改期事实。
- 同入口`apply`：2026-12-07T16:21:15+08:00回执applied/database_committed=true；126日期逐项匹配12月7日至2027年1月23日，独立连接verification=verified、dates_exact=true、队列漂移0、保护摘要匹配。
- 独立入口`verify`：verified/126/dates_exact=true/projection_drift0。微信读取后重复`apply`：already_applied，仍精确匹配，未重复移日或制造复习完成。原清理回执及学习事实保持不变。
- 真实微信自动化9420通过既有授权wx.cloud.callContainer：dashboard200、今日计划3项/15分钟、题单200/succeeded/3题、明日预览200/6项；通过真实页面load刷新后controller显示3项/15分钟，无页面错误。viewport390×844，真实节点几何保存。明日6项包含今日未反馈3项和新释放3项，并不虚构已完成。
- 首次自动化连接已失效，官方CLI重开后运行成功。功能数据/几何已落盘后，App.screenshot接口返回unimplemented，导致复合脚本两次exit1；这些退出不计整体脚本通过，功能断言及已保存结果分别核对通过。CUA选择到旧probe缓存窗口，其旧2项页面不作为本次验收，随后目标noWindowsAvailable；目标截图NOT_RUN。未用旧截图/其他窗口冒充本次结果。
- 脱敏生产prepare/dry-run/apply/verify/运行态摘要及私有回执SHA见[production-verified.json](review-start-today-20261207/production-verified.json)；完整数据及逐日表私有0600保存。正式逐日表126行，标为已生效，批准前草案保留不覆盖。

最终同步Feature001/014、Behavior Catalog、Architecture、UI数据说明、测试策略、部署README/维护记录及Spec索引；原02维护记录仅追加后续日期指针，保留历史回执。代码与当前正文核对无冲突。Spec按匹配的生产维护交付设DONE并移至completed，不声称新runtime已部署。所有新代码仍属于本次限定维护，不修改普通学习/反馈/Schema/API/前端。

残留：目标窗口截图/真机NOT_RUN，完整126项题库及缺图内容PARTIAL（本次备题采样118 ready/5 needs_confirmation/3 failed），今日3题尚待家长内容核对；旧reset CLI的nullable Child类型问题为preexisting，不在本次改期修复范围。没有未解决本次BLOCKER/MAJOR，测试ISS为resolved-local而非长期防复发closed。
