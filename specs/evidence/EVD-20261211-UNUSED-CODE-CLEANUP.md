---
created: "2026-12-11"
updated: "2026-12-12"
type: evidence
status: final
owner: 主会话 Codex
---

# Version-bound Evidence — 无调用代码清理

- Evidence ID: EVD-20261211-UNUSED-CODE-CLEANUP
- Requirement / acceptance: [CLEANUP-20261211-01 / CLEANUP-ARCH-01](../active/REFACTOR-20261211-UNUSED-CODE-CLEANUP.md)，AC-001..004 / TP-001..007。
- spec_revision: CLEANUP-20261211-01；2026-12-11 用户“确认”批准。
- subject_revision: UNCOMMITTED，base `4d26b5056eeebcbbbadb3241a578b1e89872f555`；首轮为`cleanup-20261211/snapshot-before-review.json`，诊断复评为`cleanup-20261211/snapshot-diagnostic-review.json`，事实闭合后的完整清单为[最终快照](cleanup-20261211/snapshot-final.json)，各含当时完整变更/新增文件；manifest自身避免递归哈希。
- 方法/命令: 下表及本聊天工具实测；环境 Python 3.12.11 / Node v22.22.0 / npm 10.9.4，现有虚拟环境，通过 `uv run --no-sync` 避免改变依赖。
- result: passed（限定本地删除增量及明示隔离默认通知通道的测试环境；2026-12-12独立增量复评APPROVE / scoped PASS。原配置两轮FAIL保留，夹具ISS OPEN；不宣称全部环境或发布通过）。

## Scope and output

只删除批准符号及直接失效的导入/旧测试，不修改现役业务行为、公开路由、数据库、配置、模板、样式、主题资源和发布工具。未操作云端/实际家庭数据。批准范围和保留清单以 Spec 第4节为准。

### Baseline — 审查阶段复用

同一基线、生产代码无中间变化；复用本聊天实际运行的删除前结果，不冒充本次清理后的结果：

| 阶段/命令 | 实际结果 | 限制 |
| --- | --- | --- |
| `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest tests/unit tests/integration tests/contract -q -p no:cacheprovider` | 1492 passed / 146 skipped，288.44s | 原工具会话54445，最终exit0；跳过项不计通过 |
| `npm test` | 435 passed / 0 failed | 删除前工具会话91145，exit0 |
| `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest tests/performance -q -p no:cacheprovider` | 17 passed / 4 skipped，55.33s | 原工具会话42133，exit0；不代表本次真实MySQL或云规模验证 |

这是纯重构 Baseline 分支，无新功能/bugfix，不故意破坏现役行为制造 Red。

### Green / Refactor verification — 本次实测

| TP | 完整命令/检查 | 结果与证据 |
| --- | --- | --- |
| TP-001 | 批准前/删除前对 `apps tests tools packages` 全部源码、JSON和WXML做14符号词边界扫描，另查 `state.analysis_provider` 和模块路径/模板绑定 | PASS；[删除前引用](cleanup-20261211/references-before.json)、[删除后引用](cleanup-20261211/references-after.json)；删除后14符号及state入口零残留。历史文档不属于零引用限制 |
| TP-001/002 | Python AST逐文件对比Git基线，只过滤批准删除的声明/导入及单条state赋值后与当前AST比较 | PASS，7个文件，[Python保持性](cleanup-20261211/python-preservation.json)；没有额外实现变更 |
| TP-001/003 | Espree解析基线/当前4份JS，移除获批4方法后比较AST；确认唯一其他JS变化是已删除孤立文件，Todo卡注释不改AST | PASS，[前端保持性](cleanup-20261211/frontend-preservation.json)；WXML/WXSS/JSON注册/主题和资源均未变 |
| TP-002 focused | `PYTHONDONTWRITEBYTECODE=1 uv run --no-sync pytest tests/unit/test_planning_domain.py tests/unit/test_review_policy.py -q -p no:cacheprovider` | PASS，13 passed，exit0 |
| TP-002 full / first | `PYTHONDONTWRITEBYTECODE=1 uv run --no-sync pytest tests/unit tests/integration tests/contract -q -p no:cacheprovider` | FAIL，1 failed / 1484 passed / 146 skipped，314.97s，exit1；[首轮日志](cleanup-20261211/backend-tests.log)保留 |
| TP-002 diagnostic | `PYTHONDONTWRITEBYTECODE=1 uv run --no-sync pytest tests/integration/test_review_materials.py -q -p no:cacheprovider` | PASS，10 passed，3.70s，exit0；[模块诊断](cleanup-20261211/review-materials-diagnostic.log)，不替代整轮 |
| TP-002 baseline diagnostic | 从基线Git对象归档API源码、原测试和pyproject到临时目录，使用同一 `.venv/bin/python -B -m pytest tests/integration/test_review_materials.py::test_preparation_masks_known_child_name_and_discards_returned_name -q -p no:cacheprovider`，仅tracked配置 | PASS，1 passed，0.47s，exit0；[基线定向诊断](cleanup-20261211/baseline-materials-diagnostic.log)；未复现不等于已定根因 |
| TP-002 full / replay | 与首轮完全相同命令、同一生产/测试内容 | FAIL，1 failed / 1484 passed / 146 skipped，294.82s，exit1；[完整复跑日志](cleanup-20261211/backend-tests-replay.log)，不能用复跑覆盖首轮FAIL |
| TP-002 hypothesis replay | `PUSH_KIDS_NOTIFICATION_CHANNEL=disabled PYTHONDONTWRITEBYTECODE=1 uv run --no-sync pytest tests/unit tests/integration tests/contract -q -p no:cacheprovider` | PASS，1485 passed / 146 skipped，277.07s，exit0；[隔离本机通知配置的全量日志](cleanup-20261211/backend-tests-isolated-channel.log)，有明确环境污染假设，不是原配置盲目重跑；原两轮FAIL不覆盖 |
| TP-003 | `npm test` | PASS，435 passed / 0 failed / 0 skipped，exit0；[实际日志](cleanup-20261211/frontend-tests.log) |
| TP-003 | `npm run lint:miniapp` | PASS，exit0 |
| TP-004 | `uv run --no-sync ruff check .` | PASS；首次及修正后均通过 |
| TP-004 | `uv run --no-sync ruff format --check .` | 首次FAIL：删除尾部函数后dependencies.py残留多余空行；apply_patch修正后PASS，1315 files already formatted；不是行为Red |
| TP-004 | `uv run --no-sync mypy apps/api/src` | PASS，204 source files；已有footprints/reads.py:159 untyped-body note保持 |
| TP-004 | `PYTHONDONTWRITEBYTECODE=1 uv run --no-sync python tools/check_architecture.py` | PASS，policies=5 / modules=204，runtime/lazy DAG有效 |
| TP-005 | `PYTHONDONTWRITEBYTECODE=1 uv run --no-sync python tools/validate_design_evidence.py --check-current-policy` | PASS，DESIGN_EVIDENCE_VALID |
| TP-005 | `PYTHONDONTWRITEBYTECODE=1 uv run --no-sync python tools/validate_miniprogram.py` | PASS，20 pages，source_bytes=1,445,297；基线1,445,937，减少640字节 |
| TP-005 | `node tools/check_themes.js --baseline=4d26b5056eeebcbbbadb3241a578b1e89872f555 --output=specs/evidence/cleanup-20261211/themes.json` | PASS，6 themes，assetBytes=141,499不变，netGrowth=-640；[本次报告](cleanup-20261211/themes.json)，未覆盖历史证据 |
| TP-006 | `git diff --check`、逐文件必要性/范围/文档与链接核对 | PASS，实际执行；初轮23处新链接存在，复评前全正文524处有效；2026-12-12事实闭合后529处本地链接无缺失，42项最终快照无哈希漂移，12项生产/测试文件与诊断受审版本完全一致；临时runner已删除，归档保留 |
| TP-007 first | 完整任务快照+新上下文reviewer | 首轮0已确认增量缺陷；REQUEST_CHANGES/INCOMPLETE仅要求补齐404验证关联，原结论保留，见[评审](REVIEW-20261211-UNUSED-CODE-CLEANUP.md) |
| TP-007 follow-up | 41项完整诊断快照+新上下文reviewer | 2026-12-12 APPROVE / scoped PASS；独立核对全部哈希、12项代码/测试保持、runner/原始观察/受控基线与当前/通知fixture合同；CLEANUP-GAP-001证据阻断解除，ISS仍OPEN。未重跑全量，不冒称全环境通过 |

未新增镜像测试或改变期望来适配实现。删除4个旧测试函数，对应7个参数化用例；`test_review_policy.py`及其他现役行为测试未修改，`test_planning_domain.py`内分组/间隔6个测试完整保留。

首次补丁因dependencies.py上下文不匹配被apply_patch整体拒绝，当时生产文件未改；重新定位后按准确片段实施。该编辑失败不是测试Red，也没有用半成品结果宣称通过。

基线临时归档诊断首尝试使用宿主 `python3`，其tarfile不支持filter参数，归档解包时TypeError，尚未执行测试；切换项目现有Python3.12解释器后才产生上表1PASS，临时目录均已自动清理。

### 首轮404诊断边界

失败为 `test_review_materials.py::test_preparation_masks_known_child_name_and_discards_returned_name`，发生在 `_submission` 的POST `/api/v1/submissions`，预期202、实际404，尚未执行题目生成。该函数、模块夹具、提交路由和现役业务函数未改。Python AST保持性证明其余实现没有变化；不能仅凭这点宣称零间接关联。

历史[2026-12-07全量日志](add-three-today-20261207/python-default.log)中，同模块另两项曾出现同一提交入口202→404；[此前诊断](add-three-today-20261208/historical-404-diagnosis.md)保持ROOT_CAUSE_UNCONFIRMED。当前原始失败也未捕获响应错误正文和数据库前像，原因仍为PARTIAL，不把同类历史失败当成已证明相同根因。没有改生产代码、夹具、断言或删掉该失败用例；定向PASS不替代完整回放。

完整复跑改为 `test_confirmed_original_probe_checks_readability_without_returning_paths` 在同一 `_submission` 入口得到404，其余1484PASS/146SKIP。两轮失败用例不同、症状相同，仍不足以确证同一根因。两轮失败、原测试/路由/现役策略测试保持未改的事实全部保留，不第三次盲目整轮重跑，也不为让本清理通过而改动范围外业务。首轮时点TP-002为FAIL，完整产品/发布未通过；当时将删除增量关联交独立评审，不能仅据同类历史日志判定无关联。后续明确假设的隔离验证和增量复评见下；原配置FAIL仍保留。

生产代码净减265行、旧测试净减37行，详见[变更计数](cleanup-20261211/change-counts.json)。这些计数不包含文档和验证证据，不宣称仓库总字节减少。

### 按具体假设补充观察及基线对照

`current-404-probe.log`在原本机配置中捕获404正文“没有找到这个孩子”，失败后孩子不存在；run_worker=false，但scheduler=true/channel=wechat/StaticPool。`recording-404-probe.log`在无外部发送的recording通道亦复现，排除必须依赖微信远端服务的解释。插件只观察失败帧与事务事件，不改源、夹具、断言或时间。

随后用相同合成模板/测试密钥、recording available和显式scheduler=true做当前/基线对照：

| 对象/命令 | 结果 | 证据 |
| --- | --- | --- |
| `.venv/bin/python -B /tmp/push-kids-cleanup-404-probe.py --baseline` | 基线新进程模块第1次10PASS，第2次1FAIL/9PASS，孩子不存在/提交404；并行Session共享DBAPI连接 | [基线对照](cleanup-20261211/controlled-baseline-probe.log) |
| `.venv/bin/python -B /tmp/push-kids-cleanup-404-probe.py` | 当前新进程模块第1次1FAIL/9PASS，同一错误/现场；并行Session共享DBAPI连接 | [当前对照](cleanup-20261211/controlled-current-probe.log) |
| `.venv/bin/python -B /tmp/push-kids-cleanup-404-probe.py --off` | 仅scheduler=false，10PASS；单次阴性不表示已修复竞争 | [关闭调度对照](cleanup-20261211/controlled-current-off.log) |

归档脚本源码见[诊断runner](cleanup-20261211/diagnostic-runner.py.txt)，输入为原测试和同一解释器；基线临时目录结束后删除，不复制秘密配置、不发送微信消息。[结构化观察](cleanup-20261211/diagnostic-summary.json)含脚本SHA-256及脱敏错误/存在性/事务事件，记录12个被评审代码/测试文件未变（含删除项）。观察脚本首尝试未设置源码路径而ModuleNotFoundError，尚未执行测试，原日志保存在`current-404-probe-setup.log`；修正观察器导入路径后才取得404现场，不混为业务失败。

归档runner的哈希仅绑定三个`controlled-*.log`；更早观察版本来自聊天工具调用，不能用最终脚本哈希追认早期观察日志。收尾删除本任务临时`/tmp`脚本，归档源码保留；重放时可从上述`.txt`恢复到临时路径，日志中的命令是当时实际执行命令。

证据证明该可用通知调度+单连接内存SQLite触发和孩子记录消失的故障在删除前也存在；不是仅凭历史相似现象推断。原两轮具体失败未采样完整事务现场，不逐项追认精确因果；历史旧404诊断不修改。后续夹具修复另行处理，[ISS保持OPEN](../../docs/quality/issues/ISS-20261211-MEMORY-SQLITE-NOTIFICATION-TEST-RACE.md)。未改.env、产品配置默认值或生产/测试源码；隔离回放只覆盖当前进程的本机默认通道，专门通知夹具中显式指定的recording/wechat设置仍执行。

隔离条件下完整1485PASS/146SKIP不增加skip数，专门通知合同保留；验收结论限于该明示测试环境。原配置仍有未修复测试隔离问题，不宣称全环境稳定或真实MySQL/原生/云发布通过。

2026-12-12独立诊断增量复评确认0已确认新增问题，APPROVE / scoped PASS，详见[Round 2](REVIEW-20261211-UNUSED-CODE-CLEANUP.md#round-2--诊断证据增量复评2026-12-12)。`CLEANUP-GAP-001` disposition为fixed，仅指证据缺口补齐；不是通知/数据库/夹具修复。因桌面更新丢失原复评会话，由同角色新上下文`cleanup_review_recovered`恢复；41项快照全部独立核对无漂移。主会话实施、R2强制独立评审；实际成本收益NOT_MEASURED，无比较性模型成本结论。复评允许仅报告、日期/结果/状态及历史时态闭合，最终快照记录这些文档增量，生产/测试文件不变。

## Documentation closure

| 文档 | 实际核对/动作 | 状态 |
| --- | --- | --- |
| FEAT-001 current-state | 增加本地工程维护revision，修正209文件匹配旧包为2026-12-07历史核验；业务与生产状态保持 | 已同步，链接核对通过 |
| UI-001 current-state | 记录无绑定JS清理、原设计及六主题保持、本地未上传；修正旧包精确匹配的时态 | 已同步，链接核对通过 |
| Architecture | 搜索旧符号及实际入口，现有current正文不依赖本次删除符号；模块owner、依赖方向、公开合同不变 | 无需改正文；DAG检查通过 |
| Behavior Catalog | 搜索旧符号无引用；可达业务行为/状态转换不变 | 无需新行为条目，保持正文 |
| 测试策略/发布文档 | 检查本轮不改策略、配置或发布阶段；新结果记本EVD，不改历史发布事实 | 无正文变更 |
| Spec / STATUS | 批准、删除结果、两轮原配置失败、隔离全量PASS及复评APPROVE已登记；最终保留VERIFYING/active，无云交付不写DONE | 已同步实际结论 |
| Feature总索引 | 旧题单“云端未交付”正文与FEAT-014当前事实冲突，审查CR-005已说明 | 既存冲突，Spec明确不在本轮修改范围，不宣称全仓文档零冲突 |

## Gaps, residual risk and lifecycle

- 真实MySQL、原生六主题×390×844/430×932节点/截图、真机和读屏：NOT_RUN；没有UI/SQL变化，本轮静态与harness结果不替代这些验收。
- 性能套件：沿用同一Git基线的删除前Baseline；本轮不改可达SQL/业务路径，不另行重复。不是当前云端规模验收。
- 部署/上传/体验/审核/正式发布：NOT_RUN；本轮无发布动作。匹配交付缺失，Spec留active，不归档DONE。
- 审查CR-001页面反馈竞态、CR-002健康检查、CR-003无界删除、CR-004主题工具及CR-005文档索引仍保持未修复；本地删除增量通过不等于完整产品或发布门禁通过。
- 新发现的测试夹具并发/环境隔离问题已进入ISS索引，保持OPEN；本轮仅观察和验证处置，不批准或实施范围外夹具修复。
- Owner：主会话Codex负责本地验证与文档，产品负责人决定后续行为修复、真实环境验收与发布范围。
