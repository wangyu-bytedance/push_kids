# UI05 — Independent Review Report / Round 1

- Reviewer：独立只读 `/root/interaction_frontend_review`；本报告由主会话代录。
- 日期：2026-12-12。
- Policy：`REVIEW-20261028-01`，仓库 `REVIEW.md` 与 `REVIEW-REPORT.md`。
- 工作目录：`/Users/bytedance/.codex/worktrees/ui-interaction-05/push_kids`。
- 目标：**UNCOMMITTED 完整 snapshot01**，SHA-256 `c72d3caec4458da068b91cb905bef0e2b02a9dc16c36569fc430e7ff837c5d83`。
- Baseline：`25412ff2605562e52ea65b0aff6e299669c12f8b`。
- 批准版本：`UI-INTERACTION-SPEC-05 / UI-INTERACTION-ARCH-02 / DREV-20261212-UI-INTERACTION-05`。
- 用户批准：2026-12-12「批准 Spec05 和设计05，继续落地」。
- 关联：FEAT-001/004/005/010/017，UI-001/019；FEAT-007/013/016 为回归关联。
- 历史问题：`UI04-BE-R1-01`，`UI05-V01/V02/V03`。
- 不含：Education 实施、独立3B新列表/详情、发布操作。

## 1. Verdict

**3 个已确认问题：MAJOR 2、MINOR 1、BLOCKER 0。Decision：REQUEST_CHANGES。**

代码及契约判断置信度高；完整原生、真实系统交互及设备验收仍未覆盖。该结论仅绑定 snapshot01，不提前判断正在实施的修复。

| Finding ID | 严重性 / 来源 | 处置 |
|---|---|---|
| UI05-R1-01 | MAJOR / introduced | 未修复于被审快照；主会话已接收 |
| UI05-R1-02 | MAJOR / introduced | 未修复于被审快照；主会话已接收 |
| UI05-R1-03 | MINOR / 本次变更使既有正文失效 | 文档闭环时修正 |

### UI05-R1-01 — 已存错题详情未按获批设计呈现为弹层

- **位置**：`apps/miniprogram/pages/records/mistakes.wxml:10`；`mistakes.js` 的 `inspectMistake()`、`syncMistakeOverlay()`。
- **合同**：DREV05 明确继承04未变记录/UI-019区域；获批04源 `index.html:24,52,60,64` 的 `S13-detail` 使用 `modal:'detail'`、`open('detail')`，呈现带关闭按钮、独立滚动正文和返回回执的 dialog sheet。其合同§5要求隐藏弹层背景及Tab。
- **证据**：生产 `m.focus` 直接渲染页面内 `pk-card`；没有详情mask、dialog shell和右上关闭；Tab隔离仅判断 `m.learnOpen`。这与获批详情弹层存在可见及交互差异。
- **触发**：本批回执点击已保存题目。
- **影响**：详情替换页面正文，背景模式及导航仍可操作；未实现具名批准的详情层级与退出方式。
- **现有测试遗漏**：已存题测试验证了具体 question/attempt、零导航和回执保留，但未断言弹层结构、关闭及背景隔离。
- **修正方向**：复用现有详情数据和动作，按获批稿装配本页sheet；避免复制另一套详情控制器。
- **修后验证**：详情/待核对/补图/学习确认之间切换、关闭及返回、Tab隔离、迟到响应；六主题双视口节点和截图。
- **验收覆盖**：AC-006/011、TP-006/012/014。
- **剩余风险**：系统原图viewer、读屏焦点和设备返回行为仍需独立验证。

### UI05-R1-02 — 明确拒绝的自动提交被永久当作结果未知，阻断人工路径

- **位置**：`apps/miniprogram/pages/records/index.js:371,396,437`；`pages/records/intake.js:57`。
- **合同**：Spec§3.4、AC-008要求失败后人工处理可达；FEC要求可恢复错误保留输入并提供有效恢复。
- **可达服务端条件**：`apps/api/src/push_kids/learning/intake.py:295` 在自动保存关闭时抛出明确409「当前未启用识别并保存，请使用手动确认」，此分支发生于新增submission及收据写入之前。
- **触发**：页面先读取 `automatic_intake_enabled=true`，提交前后端开关关闭。
- **实际结果**：`batch.sent=true` 保留；刷新能力后虽然页面已为false，人工入口仍重放冻结的auto请求，再次409。编辑材料后的普通提交又被“原提交状态尚未确认”守卫阻止。
- **独立复现**：通过真实页面harness执行“读取能力→409拒绝→刷新能力false→人工入口→编辑并提交”，得到两次相同key及auto payload、`navigation=[]`，批次仍为sent，错误为「原提交状态尚未确认，请先重试或直接填写恢复原提交」。
- **影响**：当前记录页无法转旧确认或人工录入，必须放弃页面状态才能继续。
- **现有测试遗漏**：冻结授权测试只模拟通用传输失败；没有覆盖服务端明确零接受的能力关闭拒绝。
- **修正方向**：区分有后端证据保证未接受的业务拒绝与超时未知状态；后者继续原key恢复。不能把所有409普遍视为可安全重建。
- **修后验证**：明确能力关闭拒绝可恢复为人工/旧确认；首次响应丢失、恢复再次失败、冲突、部分上传及scope变化继续禁止重复正式事实。
- **验收覆盖**：AC-008、TP-010/013。
- **剩余风险**：真实HTTP响应丢失和云媒体并发尚未执行。

### UI05-R1-03 — Feature当前正文仍称日程常驻及学习摘要展开

- **位置**：`docs/domain/features/FEAT-001-push-kids-mvp.md:131–133`。
- **证据**：`Local daily tasks` 正文仍写「学习记录非空展开。日程独立常驻」，并称「具体当前事实见 FEAT-010」；与本轮实现及 FEAT-010 当前正文的学习摘要删除、日程折叠冲突。
- **触发/影响**：维护者阅读当前Feature正文会得到相反的页面合同；顶部新增说明未完成正文合并。
- **合同**：Spec§4、AGENTS强制文档闭环、REVIEW§7。
- **修正方向**：替换为当前行为，或明确标记旧呈现为历史；保留原历史验证事实。
- **修后验证**：联合检查FEAT-001、FEAT-010、UI-001和Spec当前正文。
- **验收覆盖**：TP-008/014及文档闭环。
- **剩余风险**：本项不涉及生产逻辑修改。

## 2. Reviewed scope

独立检查了完整diff、批准合同、相关调用路径、前端测试和设计证据。快照 **2,272项审前及审后SHA均匹配**。

13个后端代码/测试文件与已APPROVE的backend snapshot02逐SHA相同；复用其后端评审，重新核对前端API消费和发生本次发现的后端拒绝路径，不重做整套后端审查。

未审查Education上下文文件的产品实现；未连接原生9761、未改变设备或端口。

### 2.1 文件必要性与放置审计

以下路径相对于仓库根。`N/C` 表示 necessary/correct；发现编号指向上方问题。未发现应整体撤销或放在错误owner下的文件。

| 文件 | 操作 | 必要性 / 放置及理由 |
|---|---|---|
| `apps/api/src/push_kids/agent_processing/curriculum_options.py` | add | N/C：公开目录传输owner；SHA复用后端评审 |
| `apps/api/src/push_kids/bootstrap/app.py` | modify | N/C：注入目录实例；SHA复用 |
| `apps/api/src/push_kids/children/curriculum_options.py` | add | N/C：授权目录及有效偏好；SHA复用 |
| `apps/api/src/push_kids/children/curriculum_preferences.py` | modify | N/C：选项凭据及派生投影；SHA复用 |
| `apps/api/src/push_kids/children/router.py` | modify | N/C：新增只读运输合同；SHA复用 |
| `apps/api/src/push_kids/children/term_policy.py` | add | N/C：单一纯政策owner；SHA复用 |
| `apps/api/src/push_kids/learning/intake.py` | modify | N/C：冻结有效教材上下文；SHA复用 |
| `apps/api/src/push_kids/platform/context.py` | modify | N/C：I/O后重新授权；SHA复用 |
| `apps/miniprogram/assets/illustrations/report-growth.png` | modify | N/C：预算所需无损重压；扫描行/其他chunk一致 |
| `apps/miniprogram/assets/illustrations/settings-activity.png` | modify | N/C：同上 |
| `apps/miniprogram/assets/illustrations/settings-travel.png` | modify | N/C：同上 |
| `apps/miniprogram/components/schedule-panel/index.js` | modify | N/C：组件内部折叠/可信计数/手动覆盖 |
| `apps/miniprogram/components/schedule-panel/index.wxml` | modify | N/C：同式标题和条件正文 |
| `apps/miniprogram/components/schedule-panel/index.wxss` | modify | N/C：标题触区和局部排版 |
| `apps/miniprogram/components/today-learning/index.js` | modify | N/C：仅隐藏未确认提案常驻卡 |
| `apps/miniprogram/components/today-learning/index.wxml` | modify | N/C：删除对应卡，保留Task与原弹层 |
| `apps/miniprogram/pages/records/index.js` | modify | N/C：新批时间/共享照片/恢复；R1-02 |
| `apps/miniprogram/pages/records/index.wxml` | modify | N/C：单CTA、删除时间与本批教材 |
| `apps/miniprogram/pages/records/index.wxss` | modify | N/C：删除旧样式、44px及新增确认sheet |
| `apps/miniprogram/pages/records/intake.js` | modify | N/C：原批人工恢复；R1-02 |
| `apps/miniprogram/pages/records/learn.wxml` | add | N/C：独立、默认未选学习确认 |
| `apps/miniprogram/pages/records/mistakes.js` | modify | N/C：本批详情/作答/纠正；R1-01 |
| `apps/miniprogram/pages/records/mistakes.wxml` | modify | N/C：照片表单及结果；R1-01 |
| `apps/miniprogram/pages/records/photos.wxml` | add | N/C：同一records owner两模式共享照片呈现 |
| `apps/miniprogram/pages/settings/curriculum.js` | modify | N/C：单科目录、凭据、草稿、摘要scope |
| `apps/miniprogram/pages/settings/curriculum.wxml` | modify | N/C：单picker及真实状态 |
| `apps/miniprogram/pages/settings/curriculum.wxss` | modify | N/C：局部44px及换行 |
| `apps/miniprogram/pages/settings/index.js` | modify | N/C：摘要刷新及相关模态同步 |
| `apps/miniprogram/pages/settings/index.wxml` | modify | N/C：摘要、独立入口、模态背景隔离 |
| `apps/miniprogram/pages/settings/index.wxss` | modify | N/C：局部关闭/按钮几何 |
| `apps/miniprogram/pages/submission/intake.js` | modify | N/C：准确原批人工意图和scope保护 |
| `apps/miniprogram/pages/submission/intake.wxml` | modify | N/C：当前新建人工路径不重露日期 |
| `apps/miniprogram/pages/today/index.js` | modify | N/C：删除学习区专属状态及映射 |
| `apps/miniprogram/pages/today/index.wxml` | modify | N/C：删除引导和学习摘要 |
| `apps/miniprogram/pages/today/index.wxss` | modify | N/C：清理旧样式及字阶 |
| `tests/frontend/activity-weekday-order.test.js` | modify | N/C：明确新增一次摘要GET，禁止逐科目录预取 |
| `tests/frontend/ai-mistake-check.test.js` | modify | N/C：实际attempt、空值、纠正、学习授权 |
| `tests/frontend/automatic-intake.test.js` | modify | N/C：时间/原key/恢复；缺R1-02场景 |
| `tests/frontend/config-and-copy.test.js` | modify | N/C：迁移被替换模板绑定，不把文案失配当Red |
| `tests/frontend/curriculum-catalog.test.js` | add | N/C：目录身份/失败/单科/scope |
| `tests/frontend/curriculum-preferences.test.js` | modify | N/C：picker替代旧自由字段及恢复边界 |
| `tests/frontend/daily-tasks.test.js` | modify | N/C：删除旧学习区期望，保留daily合同 |
| `tests/frontend/schedule-panel.test.js` | modify | N/C：折叠默认/覆盖/未知/零请求 |
| `tests/frontend/today-learning.test.js` | modify | N/C：隐藏提案且保留Task及数据 |
| `tests/integration/test_curriculum_options.py` | add | N/C：SHA复用后端评审 |
| `tests/integration/test_curriculum_preferences.py` | modify | N/C：SHA复用 |
| `tests/integration/test_textbook_intake.py` | modify | N/C：SHA复用 |
| `tests/unit/test_kebiao_catalog_options.py` | add | N/C：SHA复用 |
| `tests/unit/test_term_policy.py` | add | N/C：SHA复用 |
| `tools/interaction_record_fixtures.js` | add | N/C：离线原生呈现夹具；不证明业务E2E |
| `tools/interaction_settings_fixtures.js` | add | N/C：同上 |
| `tools/prepare_schedule_native.py` | modify | N/C：隔离copy、版本及transport防护 |
| `tools/recompress_png.py` | add | N/C：可追溯无损资源重压 |
| `tools/schedule_native.js` | modify | N/C：当前宿主/折叠及节点断言 |
| `tools/theme_native.js` | modify | N/C：双视口六主题交互呈现断言 |

文档及证据审计：

| 路径/来源组 | 操作 | 必要性、放置与结论 |
|---|---|---|
| `docs/architecture/ARCHITECTURE.md` | modify | N/C：目录/学期/设置owner和边界一致 |
| `docs/design/frontend/FRONTEND-DESIGN.md` | modify | N/C：05批准及04继承范围清楚 |
| `docs/design/frontend/ui/UI-001-parent-miniapp.md` | modify | N/C：当前行为及验证阶段基本一致；详情差异见R1-01 |
| `docs/design/frontend/ui/UI-019-mistake-notebook.md` | modify | N/C：独立3B未批准范围保持 |
| `docs/domain/BEHAVIOR-CATALOG.md` | modify | N/C：目录/单科/服务端政策合同一致 |
| `docs/domain/features/FEAT-001-push-kids-mvp.md` | modify | N/C：需闭环；R1-03 |
| `docs/domain/features/FEAT-004-daily-learning-suggestions.md` | modify | N/C：Task/原弹层保持，旧提案卡被替代 |
| `docs/domain/features/FEAT-005-multi-child-profiles.md` | modify | N/C：存储值/有效上下文/目录区分明确 |
| `docs/domain/features/FEAT-010-daily-tasks.md` | modify | N/C：当前三个折叠区描述一致 |
| `docs/domain/features/FEAT-017-mistake-notebook.md` | modify | N/C：同页结果和独立学习授权；R1-01影响设计一致性 |
| `docs/quality/issues/README.md` | modify | N/C：问题索引 |
| 两份 `ISS-20261212-UI-*` | add | N/C：批准事实与已发现原生/恢复缺陷留痕；最终关闭证据尚待补 |
| `specs/README.md`、`specs/STATUS.md` | modify | N/C：实施中、未交付；Education条目不属本评审 |
| `specs/active/UI-20261212-INTERACTION-SIMPLIFICATION.md` | add | N/C：批准范围和生命周期依据 |
| UI04/05各EVD、backend review、snapshot/code-path/resource JSON | add | N/C：版本化追溯；执行中/历史/最终明确区分 |
| `specs/references/UI-INTERACTION-SPEC-04-20261212.txt` | add | N/C：历史意图快照 |
| DREV04/05 `FRONTEND-SPEC.md` | add | N/C：原合同与具名继承合同 |
| DREV04/05 `source.html`、`index.html` | add | N/C：可编辑设计与自包含固定源；哈希通过 |
| DREV04/05 `render.py` | add | N/C：可追溯导出来源 |
| DREV04/05 `mistake-review.html` | add | N/C：集中审阅导航，明确3B未批 |
| DREV05 `verify_inheritance.py`、`verify_inheritance_dom.py` | add | N/C：继承比较工具，不扩展产品 |
| browser/inheritance结果JSON、批准/继承清单、PNG导出 | add，机器产物按来源分组 | N/C：manifest全部通过；不逐张人工审图，不把设计导出当原生 |
| 原生Baseline PNG/JSON及source manifest | add，机器产物按来源分组 | N/C：删除前对照，非最终验收 |

没有确认 questionable、unnecessary 或 misplaced 文件。发现的局部错误不代表对应文件整体不必要。

## 3. Spec、文档与设计对齐

| 合同 | 实现/验证 | 结论 |
|---|---|---|
| AC-001/004/005 删除引导、学习摘要和未确认建议卡 | 模板/专属状态删除；Task、生成恢复及原弹层保留；全量VM | 自动化范围PASS |
| AC-002/003 独立折叠、默认/覆盖/未知/零请求 | schedule-panel owner；定向行为测试 | PASS |
| AC-007 提交时取真实瞬间、原批冻结 | 学习/错题时钟及跨午夜测试 | PASS |
| AC-008 学习单CTA、授权及人工恢复 | 正常/未知状态测试有效；明确拒绝缺口 | **FAIL：R1-02** |
| AC-009/010 照片及可空，不扩大判题 | 现有API消费、前端与不变后端合同 | 自动化范围PASS |
| AC-011 同页具体作答详情 | question/attempt读取正确；呈现未按批准稿 | **FAIL：R1-01** |
| AC-012 另行学习授权 | 默认未选、确认前零写、原learning-command | PASS |
| AC-013/014 单科目录与凭据 | 有界读取、单科PUT、重试/冲突/scope | 自动化范围PASS |
| AC-015 服务端日期政策及可靠册次 | 客户端不复制月份政策；后端SHA复用 | PASS，真实环境限制保持 |
| AC-006/016 六主题/双视口/弹层/设备 | 完整原生仍进行中 | NOT VERIFIED，不作为已确认代码缺陷 |

FDB为 `FDB-20261107-05`；FEC为 `FEC-20261107-AGENT-DEVICE-MATRIX-03`。05源哈希与批准清单一致；04仍未批准，05具名组合继承关系清楚。

除R1-03外，所查Feature/UI/Architecture/Behavior正文能区分本地实现、自动化、原生和云交付。未发现需人工裁决的语义分歧；不需要借新批准扩大范围来处理上述发现。

## 4. 删除、重复及架构审计

- 已移除记录日期/时刻、本批教材及旧绑定；今日学习区状态、导航和专用样式同步删除。
- `show_guide` 仍有正常复习卡消费者，保留合理。
- today-learning原组件仍有Task、原弹层、恢复消费者，保留合理。
- 照片模板仅供同records owner的学习/错题两种模式使用，抽取边界充分。
- 同页详情复用原API及actions，没有复制完整独立详情控制器。
- 设置消费服务端学期，没有新增客户端日期政策。
- 没有发现循环依赖、新持久化偏好、运行时框架或无消费者抽象。
- 检索覆盖旧 `toggleTime/timeOpen/batchBook/bookOpen/toggleBook/openLearningHistory/sections.learning/curriculumFields/setCurriculumField` 等残留。
- 可安全整体删除的新增实现：未发现。
- 临时双路径：未发现；旧客户端/API兼容有明确合同。

## 5. 正确性与风险

| 范围 | 结论 |
|---|---|
| 正常提交、空输入、授权、默认时间 | PASS，见真实页面测试 |
| 原key/冻结payload、迟到scope保护 | 未知状态PASS；明确拒绝FAIL，见R1-02 |
| question/attempt对应、作答/参考分列 | PASS |
| 错题不隐式创建学习/排期 | PASS；另行显式学习确认分开 |
| 单科教材、凭据、冲突、权限 | 前端测试PASS；后端不变评审复用 |
| 事务/数据迁移 | 本轮前端无新增事务/DDL；后端结论不扩大 |
| 客户端隐私/日志 | 未发现新增敏感日志、持久化或材料外发 |
| 资源预算 | PASS：1,497,570B，余2,430B；修复后须重测 |
| 模态设计 | FAIL：R1-01 |
| 读屏、系统键盘、物理设备 | NOT VERIFIED |
| 发布/回滚 | 无发布操作；Spec仍APPROVED/IMPLEMENTING、active，合理 |

## 6. 测试有效性与纪律证据

| 用例组 | 覆盖及限制 |
|---|---|
| `automatic-intake` | 调真实page及shared方法，断言payload/key/time、零导航及禁止副作用；能失败。缺明确业务拒绝，见R1-02 |
| `ai-mistake-check` | 检查实际attempt、版本化纠正、迟到scope、独立授权及默认未选；没有验证获批详情shell，见R1-01 |
| `schedule-panel` | 独立期望验证默认、业务重载覆盖、显式空日、错误可信计数、零请求 |
| curriculum两组 | 真实设置方法、准确选项凭据、单科PUT、取消零写、过期/冲突/迟到响应；系统picker仍需原生 |
| today-learning | 验证Task不被隐藏、未确认提案数据保留、原自动提示/恢复；没有弱化领域写入断言 |
| 原生工具 | 有copy哈希及transport防护、节点数量断言；合成注入不能证明业务E2E、系统viewer或真实触摸 |

EVD记录了旧行为Baseline、新行为Red与夹具/文案失配，未将工具/夹具错误冒充产品Red。UI05-V01的WXML作用域缺陷说明VM覆盖有限；V02/V03已有针对性测试和修正，本轮不重复报告已修问题。

未接入的复杂度/coverage预算沿测试策略保持，不从现有工具或测试数量推导覆盖率。

## 7. Reviewer实际验证

| 实际执行 | 结果 |
|---|---|
| snapshot01逐文件SHA，审前及审后 | **2,272/2,272匹配** |
| backend snapshot02对比 | **13个代码/测试SHA完全相同** |
| 10文件定向Node测试 | **121 PASS，0 FAIL/SKIP** |
| `node --test --test-reporter=dot tests/frontend/*.test.js` | **555 PASS，exit0** |
| `python3 tools/validate_miniprogram.py` | **PASS，source_bytes=1497570** |
| design `--check-current-policy` | **DESIGN_EVIDENCE_VALID** |
| 05 UI-001 manifest | **PASS** |
| 04 UI-001、UI-019 manifest，均`--allow-pending` | **PASS** |
| 三PNG对baseline解压扫描行及非IDAT chunks | **逐字节一致，节省13,313B** |
| R1-02独立harness复现 | **确认恢复被卡住** |
| `git diff --check` | **PASS** |

未独立重跑：后端全量、mypy、ruff、ESLint、architecture；后端代码SHA不变，本轮已有前端全量及定向检查，不冒称实现者检查是Reviewer执行。未运行原生、真机、云媒体或发布。

**工具副作用记录**：上述检查后，快照外的 `docs/quality/evidence/themes-20261106/contracts.json` 出现生成统计变化；已即时通知主会话。Reviewer未手工编辑或恢复，也未将其纳入被审快照。由主会话归类/恢复后再固定snapshot02。

## 8. 剩余风险与复评

- 首轮确认问题仅上述3项；没有其他已确认问题。
- 必须复评：R1-01弹层修复及关联Tab/背景/返回链；R1-02拒绝恢复及所有未知状态邻域；R1-03当前正文闭环。
- 完整六主题×390/430原生仍在进行，最终节点、截图及源manifest须绑定修后版本。
- 系统picker/原图viewer、真实拍照/相册/私有云媒体、键盘/焦点/读屏/大字、真机、MySQL及云交付缺项继续单列。
- 最终EVD应补入真实555项及修后结果，保留历史549项/首败/诊断，不覆写历史。
- 修复后source余量可能变化，必须重新核验预算。
- Spec目前留 `specs/active/`、APPROVED/IMPLEMENTING，无云交付，不设DONE，符合生命周期规则。
- 必要文件：上述审计范围；可疑/不应修改/错层文件：未确认；可整体删除项：未确认。
- Reviewer sign-off：**REQUEST_CHANGES，等待snapshot02限定增量复评；不授予合并或发布权限。**
