# 复用现有明细卡片与题目页 — 实施证据01

历史状态说明（2026-12-07）：本文记录Spec01本地实现/检查，用户随后要求保留旧前端和旧接口；相关未发布增量已撤出，Spec01取消。以下历史结果不追认当前源码，当前核验见 REUSE-DETAILS-SPEC-02。

- Date: 2026-12-07 Asia/Shanghai；Owner主会话。
- Approved: [REUSE-DETAILS-SPEC-01 / ARCH-01](../rejected/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS-SPEC01.md)，用户本聊天“批准复用 Spec01 + Architecture01 + DREV02，按这个方案实施。”；[DREV02](../../docs/design/frontend/snapshots/UI-001/DREV-20261207-REVIEW-DETAILS-02/APPROVAL.md)冻结不变。
- Risk R2；主会话负责前端/联调/文档，boundary_implementer负责同owner材料API及测试；独立reviewer在固定快照后只读评审。模型/成本无同等验收对照，NOT_MEASURED。
- 本任务无生产数据库回填、生成或排期写入。先前数据已由[数据库Spec](../completed/FEAT-001-FEAT-014-CATALOG-REVIEW-DETAILS.md)交付；其尚未实施UI/API已由本次明确批准接管，旧Spec DONE/completed，6项资料缺口验收PARTIAL保持。

## 实施与真实Red/Baseline

复用materialView和同文件review-material-content模板，在原卡片补rule/example，空例子无占位；原编辑/确认保留。报表和独立计划共用当前页/scope受限的openQuestions入口；今日只改原入口文案。既有knowledge-questions页独立请求材料与题目，材料最多40游标、每页一份替换，题目仍10条/40窗口与原答案、轮询和重试；隐藏或权限丢失清除两块。无新增前端运行时文件/页面/组件/flag/存储。

前端原27项基线PASS。新增行为测试在旧代码6项FAIL/7PASS，真实缺失是materialView丢rule及未有材料读取/导航；[Red TAP](reuse-details-20261207/frontend-red.tap)。随后新增/相邻32项PASS，初次全前端440PASS；[全量日志](reuse-details-20261207/frontend-full.tap)。当前最终diff的完整检查在收尾表记录，不借历史结果替代后续增量验证。

后端细节与SQLite/真实MySQL、规模/查询计划证据由[BACKEND](reuse-details-20261207/BACKEND.md)汇总。同owner新增GET，不改变原问题接口、Schema或生成流程。

## 验证状态

| 检查 | 当前结果 |
| --- | --- |
| 前端440项 | PASS/0skip，最终Today按钮宽度适配后复跑[frontend-final.tap](reuse-details-20261207/frontend-final.tap) |
| ESLint/miniprogram/design证据 | PASS；20 pages，source 1,454,030 bytes；当前设计policy和DREV02 SHA均通过 |
| Ruff/format/mypy/architecture | PASS：format 1294 files，mypy/DAG 204 source modules，5 policies |
| 全Python unit/integration/contract | PASS：1474 passed / 157 conditional skipped / 128 warnings / 321.51s，[完整日志](reuse-details-20261207/python-full.log)；真实MySQL专题26项另跑，不能把条件skip称通过 |
| 明细MySQL夹具增量 | 发布诊断发现初始测试依赖外部能力开关；批准R03范围内改为fixture自带monkeypatch。有效Red 404后，外层false下26PASS/0skip/109.03s；[证据](reuse-details-20261207/BACKEND.md#release-diagnostic-correction)。生产零变化，Ruff/format与snapshot05独立增量复评APPROVE |
| 发布MySQL完整回归 | 首个独立launcher漏基础库迁移：36FAIL/1579PASS/6SKIP/10ERROR，不能用于认定生产回归。迁移完整0031/17触发器的第二轮退出1：8FAIL/1617PASS/6SKIP/128warnings/754.37s；8项均为诊断全局scheduler=false与wechat通知配置冲突。默认通知合同1PASS、专用迁移库通知disabled的runtime完整模块9PASS/0skip/29.42s，8/8对应失败实际复核通过；[逐项映射](reuse-details-20261207/mysql-diagnostic-retest-coverage.json)。两整轮均保留FAIL，不称全量绿色；grade专用库4项另跑PASS。无生产代码/默认/工具时限变更，临时基础库已清理；[发布记录](../../docs/deploy/releases/20261207-reuse-review-details.md) |
| 六主题双视口原生 | PASS：390×844与430×932各156组、共312组，0桥接失败/节点无效/横向越界/截图失败；全部PNG SHA和来源摘要逐项匹配最终候选f27304ae…；[verification](reuse-details-20261207/verification.json)、[环境/限制](reuse-details-20261207/NATIVE.md)。复评发现报表跨上下文夹具失真，修复私有副本后重采60报表组，并新增12组滚动入口；旧冲突图留trial，不充当最终结果 |
| 原生真实动作、深色对比/长文 | 两视口各六主题60动作行、共120行PASS。六主题双视口覆盖长文/菜单/删除和反馈面板。例子ink-2/tint、入口primary/surface对比均≥4.5，[实际比值](reuse-details-20261207/affected-contrast.json)；主题payload 3883–4514 bytes，资源141,499 bytes，较HEAD净增源码8093 bytes，无新增图片 |
| 主题同步/偏好 | 全前端包含六主题偏好恢复/切换测试PASS；原生测得store/当前页/持久化ID一致，偏好25 bytes，[测量](reuse-details-20261207/native-preference.json)。实际重启恢复未另验，不冒称真机结果 |
| 真机/读屏/系统大字 | NOT_RUN，本机原生模拟器不替代 |
| R2独立评审 | snapshot04最终第二轮**APPROVE本地实现与证据**，1403/1403 SHA匹配，0未解决已确认问题；RD001独立核实关闭。评审不含云端/真机验收；[报告](REVIEW-20261207-REUSE-DETAILS.md) |
| 后端/客户端云端交付 | BLOCKED：两身份Schema、隔离迁移、同冻结包容器及官方dry-run PASS；发布入口600秒Timeout保留，附加全量诊断及正确前提下复核分别记录。官方确认旧048发布任务2859796仍running，需负责人核对并结单；没有修改旧单、流量或创建新灰度。客户端真实双账号/图片owner未验。048 normal/100%/1replica、PUBLIC关闭；无新版本/上传，Spec APPROVED/active；[发布候选与人工恢复条件](../../docs/deploy/releases/20261207-reuse-review-details.md) |

## 文档和发布

Feature001/014、Behavior、Architecture、UI、测试策略、Spec/索引、Issue和发布记录已按实际diff核对并同步；未发现本轮代码与当前文档正文冲突。最终17份当前文档895个相对链接全部存在，`git diff --check`通过；53份本任务顶层文本证据对本机已有密钥值扫描0命中。冻结后端220文件再次全部匹配585861fe…，生产自snapshot04未变化，测试夹具为已审snapshot05修正。

本Spec仍APPROVED，位于`specs/rejected/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS-SPEC01.md`，没有completed副本；缺匹配后端部署与客户端上传，不能标DONE。原数据库Spec已转completed并修复非冻结引用，6项资料缺口保持PARTIAL；旧DREV01只追加Superseded by，旧源/导出SHA保持。旧048发布单人工核验、真实双账号/owner、匹配后端smoke，以及原生编辑保存/真机/读屏/系统大字均按真实未完成状态保留。不得把开发上传、体验版、审核或正式发布混称。

控制台人工入口未能自动打开：CUA站点安全策略拒绝官方域名，未取得页面权限、未触发Auto-review，未尝试绕过。已提供手工链接与标准操作块；不能记为已打开或已交接浏览器控制。
