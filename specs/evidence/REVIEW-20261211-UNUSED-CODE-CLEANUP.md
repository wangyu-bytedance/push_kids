# REFACTOR-20261211 — 独立只读评审

- Reviewer: 新上下文 `reviewer` / `gpt-6.1-sol` / high，主会话按回传落盘。
- Date: 首轮2026-12-11；诊断增量复评2026-12-12。
- Approved Spec: `CLEANUP-20261211-01 / CLEANUP-ARCH-01`，用户“确认”。
- Baseline: `4d26b5056eeebcbbbadb3241a578b1e89872f555`。
- Policy: `REVIEW-20261028-01`；[报告模板](../_templates/REVIEW-REPORT.md)。
- Reviewer未修改文件、未派发代理、未重跑全量。

## Round 1 — 保留原始结论

- Snapshot: [snapshot-before-review.json](cleanup-20261211/snapshot-before-review.json)，28项文件及manifest自身免递归哈希。
- Content index SHA-256: `34d1bcb5389502100ad7eed49103d0980452216b227c8ccbaba848eff1058c62`。
- Decision: **REQUEST_CHANGES，仅要求补齐验证结论，没有已证实需要修改的生产代码。**
- Gate: **INCOMPLETE**；TP-002当时FAIL，不能给完整本地验证或发布通过结论。
- Confirmed incremental findings: **0**；Blockers/Majors/Minors = 0/0/0。
- Confidence: 删除范围及结构保持性high，完整运行时行为medium。
- 限制：两轮全量均出现提交入口404，缺少响应正文/数据库现场，当时无法确认或排除删除增量的间接关联。

### 逐文件必要性与位置

`E/`为`specs/evidence/cleanup-20261211/`。全部necessary/correct，未发现冗余误改、questionable、unnecessary或misplaced项。

| 文件 | 类型 | 必要性理由 |
| --- | --- | --- |
| `apps/api/src/push_kids/bootstrap/app.py` | modify | 无读取者state暴露；provider构造/注入保持 |
| `apps/api/src/push_kids/learning/service.py` | modify | 无消费者列表包装，现役list_page保持 |
| `apps/api/src/push_kids/planning/domain.py` | modify | 仅旧测试消费的旧策略与专属导入 |
| `apps/api/src/push_kids/planning/service.py` | modify | 无消费者旧投影与失效导入 |
| `apps/api/src/push_kids/platform/dependencies.py` | modify | 未注册/未引用依赖入口 |
| `apps/api/src/push_kids/platform/errors.py` | modify | 未使用异常 |
| `apps/miniprogram/components/todo-card/index.js` | modify | 旧策略注释纠正，AST不变 |
| `apps/miniprogram/pages/reports/index.js` | modify | 无调用/绑定方法 |
| `apps/miniprogram/pages/review-inventory/controller.js` | modify | 无调用/绑定方法 |
| `apps/miniprogram/pages/today/index.js` | modify | 两个无调用/绑定方法 |
| `apps/miniprogram/utils/family.js` | delete | 无导入孤立模块 |
| `tests/unit/test_planning_domain.py` | modify | 4函数/7旧用例，仅删包装测试 |
| `docs/domain/features/FEAT-001-push-kids-mvp.md` | modify | 本地增量与旧包历史核验分开 |
| `docs/design/frontend/ui/UI-001-parent-miniapp.md` | modify | 当前源码、旧包和未验收项分开 |
| `specs/STATUS.md` | modify | 批准/失败/未交付状态 |
| `specs/active/REFACTOR-20261211-UNUSED-CODE-CLEANUP.md` | add | 范围、保持合同与验证 |
| `specs/evidence/EVD-20261211-UNUSED-CODE-CLEANUP.md` | add | 版本证据及失败限制 |
| `E/backend-tests.log` | add | 保留首轮FAIL |
| `E/backend-tests-replay.log` | add | 保留第二轮FAIL |
| `E/review-materials-diagnostic.log` | add | 定向诊断，不替代全量 |
| `E/baseline-materials-diagnostic.log` | add | 基线诊断及限制 |
| `E/frontend-tests.log` | add | 实际测试日志 |
| `E/python-preservation.json` | add | Python结构保持性 |
| `E/frontend-preservation.json` | add | JS结构保持性 |
| `E/references-before.json` | add | 删除前消费者 |
| `E/references-after.json` | add | 删除后残留 |
| `E/change-counts.json` | add | 生产/测试分别记账 |
| `E/themes.json` | add | 新版本报告，不覆盖旧证据 |

### Spec、调用链和文档

| 验收 | 独立核对 | 结论 |
| --- | --- | --- |
| AC-001 | 基线git grep、当前引用、动态访问与模板事件 | PASS，未发现现役消费者 |
| AC-002 | 精确diff、独立AST、保留路径；两轮完整FAIL | GAP，完整行为未验证通过 |
| AC-003 | EVD静态/架构/预算；六主题141499字节资源、源码减640字节 | 实施者证据支持，reviewer未重跑全部工具 |
| AC-004 | Feature/UI/STATUS/Spec/EVD及相对链接 | 本轮范围PASS |
| TP-007 | 完整快照、结束复核无漂移 | 已执行 |

Reviewer核对保留：列表路由→list_page，计划→daily_review_selection/_create_daily_review_plan，plan_candidates/early_candidates→selection；确认→initial_review_state、反馈→apply_review_event；provider→AnalysisWorker/CoverageWorker，旧Ark评估消费者；独立清单注册、报表内嵌清单、共享controller、openCalendarCreate、题单回退构造保持。

Python 6份生产+1份测试AST、4份JS Espree AST独立核对PASS。旧测试减少4函数/7用例与总数1492→1485一致，现役策略测试及分组/间隔测试保留。没有为制造“无调用”迁移消费者。

Architecture/Behavior无受删符号引用，边界/owner/依赖/事务/家庭隔离/Schema/配置保持；无新抽象/ADR或例外。Feature/UI当前正文已将本地增量与旧包匹配分开；旧Feature索引CR-005冲突已明确排除。Spec VERIFYING/active，无云交付不应DONE。

Frontend impact无、engineering impact有。适用FDB-20261107-05/FEC-20261107-AGENT-DEVICE-MATRIX-03；无新DREV。JS保持性有证据，模板/样式/注册/资源未改；六主题静态及435项harness通过不抵扣原生/真机/读屏验收。

### CLEANUP-GAP-001 — 完整后端验证失败，增量关联当时未确定

- 分类：验证缺口，根因及introduced/pre-existing当时未确定，不误报为已确认生产缺陷。
- Location: `tests/integration/test_review_materials.py:54`及两轮全量日志。
- Trigger/evidence: 两个不同用例POST `/api/v1/submissions`预期202、实际404；均1FAIL/1484PASS/146SKIP。
- Impact: TP-002/AC-002不能判PASS；当时不能证明仅测试环境或与清理无关。
- Boundary: 现役路由、夹具、create_manual、孩子校验和get_view等未改；AST保持不能排除导入/时序/共享状态的间接影响。定向10PASS、基线1PASS和同类历史404不构成同执行条件因果对照。
- Direction: 捕获脱敏错误、孩子/提交存在性及scope、实例/顺序/设置，再做具体假设的基线/当前对照；按仓库规则跟踪验收失败。不强改范围外业务，不放宽断言，不盲目整轮碰通过。
- Clearance: 版本绑定证据足以判断失败分支及增量关联，完整验证仍按门禁执行。

### Reviewer实际验证及剩余风险

快照28项bytes/SHA-256、Git inventory、内容索引与结束无漂移均PASS；引用/模板/动态访问核对无消费者；内存Python/JS AST、diff check及链接检查PASS。未重跑完整后端、前端或全部质量工具；结果来源区别已保留。

真实MySQL、新原生六主题双视口/真机/可访问性及云交付NOT_RUN。完整成功行为当时NOT VERIFIED；并发/幂等等没有增量变化不能等同产品重新验收。Reviewer不建议无证据恢复旧代码。后续只复评GAP-001诊断与实际新改动，不重复全范围盲审。

## Round 2 — 诊断证据增量复评（2026-12-12）

- Reviewer：新上下文只读`cleanup_review_recovered`，`gpt-6.1-sol` / high。桌面更新丢失原复评会话后恢复，主会话按实际回传落盘。
- 适用规则：`REVIEW-20261028-01`；批准范围：`CLEANUP-20261211-01 / CLEANUP-ARCH-01`。
- 基线：`4d26b5056eeebcbbbadb3241a578b1e89872f555`。
- 对象：[snapshot-diagnostic-review.json](cleanup-20261211/snapshot-diagnostic-review.json)，41项完整文件，包含任务新增未跟踪文件；manifest自身排除递归哈希。
- 内容索引SHA-256：`88006ab49c910cc6ea8335ec8279b7d376e3bf44101b9155d3c20b197131064c`。
- 范围：新增诊断、原验证缺口及受影响文档；首轮全范围删除审查不重复，首轮REQUEST_CHANGES/INCOMPLETE保持历史原结论。

### 结论

**0个已确认新增问题；BLOCKER / MAJOR / MINOR = 0 / 0 / 0。Decision：APPROVE。Gate：PASS，限定本次本地无行为清理增量，以及明确隔离默认通知通道的测试环境。**

`CLEANUP-GAP-001`所要求的失败分支现场及同条件基线/当前对照已补齐，不再阻断上述限定结论。不表示原本机配置全量通过、测试夹具已修复、完整产品通过或具备发布条件。证据关联与版本保持性置信度高；全部环境稳定性仍未验证。

### Reviewer实际核对

1. 独立计算41项文件bytes/SHA-256，删除项对照Git原始对象，全部匹配；完整Git变更/未跟踪清单无漏项，内容索引与manifest一致，结束无漂移。
2. 12项生产代码/测试与首轮快照完全相同，含已删除文件；本轮没有新的生产/测试实现变化。
3. runner SHA-256为`17c092f56eb7355086e1b96fd30c9a65dbed2bbe82067da7b2c28653875c8060`。五份诊断日志观察JSON及最终结果逐项匹配summary，最终runner仅绑定三份controlled日志，不追认早期版本。
4. runner使用指定Git对象的原API、夹具、模块测试和pyproject、同一解释器；基线/当前配置相同合成recording与真实scheduler，遇失败停止；off只执行一次负对照。
5. 模块测试、全局conftest、pyproject、Database、NotificationScheduler、Settings及通知providers七文件与基线逐字节一致。
6. 追踪`platform/database.py:52`内存SQLite StaticPool、`notifications/scheduler.py:51`的`asyncio.to_thread(self.tick)`及独立Session；`bootstrap/app.py:188`调度同时受配置与channel.available控制，`notifications/providers.py:158`的disabled不可用sender隔离继承默认配置的调度。专用通知fixture显式recording、WeChat测试显式通道，不被本进程默认配置覆盖统一关闭。
7. 读取隔离全量日志确认1485PASS/146SKIP、277.07s，原两份FAIL保留。未重跑完整后端、前端或全部质量工具；不冒称reviewer重跑通过。
8. 实际执行git diff --check通过；本轮所读Spec/EVD/Review/ISS的30处本地相对链接存在。

### 增量文件必要性与位置

`E/`为`specs/evidence/cleanup-20261211/`。全部necessary / correct，未发现冗余误改、questionable、unnecessary或misplaced项。

| 文件 | 类型 | 必要性与放置理由 |
| --- | --- | --- |
| `E/current-404-probe-setup.log` | add | 保留观察器导入失败，不误算业务失败 |
| `E/current-404-probe.log` | add | 原配置失败正文/孩子存在性/运行设置现场 |
| `E/recording-404-probe.log` | add | 无外部发送条件复现，补充触发边界 |
| `E/controlled-baseline-probe.log` | add | 同条件基线复现，回答增量关联 |
| `E/controlled-current-probe.log` | add | 同条件当前复现，与基线对照 |
| `E/controlled-current-off.log` | add | scheduler关闭的一次负对照 |
| `E/diagnostic-runner.py.txt` | add | 一次性诊断源码归档，不引入生产工具/抽象 |
| `E/diagnostic-summary.json` | add | 汇总现场、runner绑定及代码未变；与日志吻合 |
| `E/backend-tests-isolated-channel.log` | add | 明确环境假设下完整后端结果 |
| `E/snapshot-before-review.json` | add/保留 | 首轮版本依据，免自身递归哈希合理 |
| `E/snapshot-diagnostic-review.json` | add | 本轮完整版本固定，含所有任务新增文件 |
| `docs/quality/issues/ISS-20261211-MEMORY-SQLITE-NOTIFICATION-TEST-RACE.md` | add | 真实失败与后续修复条件，OPEN |
| `docs/quality/issues/README.md` | modify | ISS可发现入口 |
| `specs/active/REFACTOR-20261211-UNUSED-CODE-CLEANUP.md` | modify | 登记诊断、限定验证和生命周期，不扩展范围 |
| `specs/STATUS.md` | modify | 同步原FAIL、限定PASS、ISS及未交付 |
| `specs/evidence/EVD-20261211-UNUSED-CODE-CLEANUP.md` | modify | 保存命令、环境、失败、对照与限制 |
| `specs/evidence/REVIEW-20261211-UNUSED-CODE-CLEANUP.md` | add/modify | 保留首轮并独立追加复评 |

Feature/UI与首轮快照一致，无新事实改写；其本地源码、历史旧包匹配和未上传状态对齐。

### 验收与文档一致性

| 验收/测试点 | 本轮结论 |
| --- | --- |
| AC-001 / TP-001 | 首轮无消费者/残留结论有效，12项代码/测试哈希保持 |
| AC-002 / TP-002 | 原配置两轮仍FAIL；明确disabled默认通道环境1485PASS/146SKIP支持限定PASS，未加skip/放宽断言 |
| AC-003 / TP-003..005 | 代码/测试无后续变化，沿用首轮证据，不冒称本轮重跑 |
| AC-004 / TP-006 | 本轮事实与生命周期对齐，允许下述事实闭合 |
| TP-007 | 独立诊断增量复评完成 |

| 文档/章节 | 结论及收尾动作 |
| --- | --- |
| Spec第7节、STATUS本任务条目 | aligned，明确环境/FAIL/OPEN/VERIFYING；将复评中改为实际结论 |
| EVD诊断/隔离验证 | aligned，保留FAIL，不将负对照当永久修复；更新result/评审引用 |
| EVD首轮404末句 | 原首轮结论保留，明确“首轮时点…；后续验证及复评见下”，不抹原FAIL |
| ISS及索引 | aligned，保持OPEN，日期只反映实际闭合 |
| Feature/UI当前正文 | aligned，无新事实修订要求 |
| Architecture/Behavior | 无新实现变化，无需增加正文 |
| 历史404及CR-001..005 | 独立保留，不追认所有历史404同根因，不冒称本轮修复 |

未发现需要人工语义裁决的新增文档冲突。

### CLEANUP-GAP-001 disposition

- 类型：首轮验证证据缺口，不是已确认的清理增量缺陷。
- Location：`tests/integration/test_review_materials.py:54`、两份原全量日志及三份controlled日志。
- Trigger：模块fixture关闭worker但继承可用通道和scheduler；内存SQLite的不同Session/Connection共享一个DBAPI连接。
- 观察：404正文“没有找到这个孩子”，失败后孩子不存在、提交数0；基线和当前均记录孩子INSERT前后交错通知线程事务。
- Impact：原环境验证可能失败，不能报告其稳定通过。
- **Disposition：fixed，仅指证据缺口补齐；不是通知、数据库或夹具代码已修复。**
- 理由：同配置基线/当前均复现，真实调用路径支持共享连接竞争解释；结合保持性和明示隔离环境完整通过，足以解除本地删除增量关联阻断。
- 永久修复：[ISS](../../docs/quality/issues/ISS-20261211-MEMORY-SQLITE-NOTIFICATION-TEST-RACE.md)保持OPEN，Owner主会话/后续测试维护者，下次夹具维护或发布验证前复查。

最初两次未采样失败仍不能逐条补写精确事务因果，不得改成“所有原失败均确定根因”。

### 剩余风险与收尾边界

- 一次关闭scheduler负对照与一次隔离全量通过，不证明竞争永久消失或覆盖全部配置。
- 真实MySQL、新原生六主题双视口节点/截图、真机、读屏及云交付NOT_RUN。
- 既存产品问题和发布门禁保持。Spec保持VERIFYING / active，无匹配云交付不DONE。
- 有证据：无追加代码变化、失败可在删除前复现、明示隔离环境全量通过。仍缺：原配置稳定、永久夹具修复、全部历史404精确根因及真实发布验收。
- Reviewer允许主会话一次完成报告摘录、日期/结果/状态和历史时态闭合，保留原快照、生成最终完整哈希快照并核对链接/diff；仅这些事实闭合不需另起实质复评。实现/运行设置/验收范围再变则重新验证。

**Reviewer sign-off：APPROVE / scoped PASS；CLEANUP-GAP-001证据阻断解除，ISS保持OPEN。**
