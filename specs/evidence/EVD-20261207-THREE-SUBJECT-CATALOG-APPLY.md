---
created: "2026-12-07"
updated: "2026-12-07"
type: evidence
status: verified_scope_partial_acceptance
owner: 主会话
---

# 三科目录生产执行证据

- Evidence ID: `EVD-20261207-THREE-SUBJECT-CATALOG-APPLY`
- Requirement: [三科目录Spec](../completed/OPS-20261206-THREE-SUBJECT-CATALOG-REFRESH.md)的目录/历史/排期合同与写后核验。
- spec_revision: `SPEC-20261206-THREE-SUBJECT-REFRESH-01`
- subject_revision: `7c5c5744f755074e5093ed9fd6b063d5d0d26692`既有维护代码；运行包048与`ff716d51`冻结白名单一致，源码摘要`aedd66ba6e2a639a80a7986dd0fdc05ede556f7a8d6f5a8c5101a94d0e54fff0`。本轮无生产源码或前端差异。
- result: 生产数据交付PASS，完整业务/内容验收PARTIAL；开发DONE。
- Review: [执行前、校验修正及写后文档独立复核](REVIEW-20261207-CATALOG-EXECUTION.md)，最终APPROVE，0 BLOCKER / 0 MAJOR / 0 MINOR。Reviewer独立比较126目标及8待核项摘要，未重放主会话全部原行逐字段断言；完整验收仍PARTIAL。

## 范围、授权与版本

只处理原批准的单一家庭/孩子三科，固定manifest canonical digest `dd76dcfdd36843d2f2acccc5da106e0d64f4910eaca9d78943711aa3dc74211a`，文件SHA `a70bde460a9a7569f6d7cbd93160473f4ae31a1ea8ff6e2a9a5ba655efe33241`。重算四份批准输入SHA、重新构造映射，与既有manifest逐字段一致。执行前baseline `598db9183467bdfcd54e289e000f2e6905cd8a5213ea969b69bd26730d926524`完全匹配。

用户在再次要求写入并得知恢复核验缺项后，明确“不用备份了 已经备份过了”。沿用此前已确认备份，不新建，不追认实际备份隔离恢复PASS。控制台拒绝浏览器自动化后未绕过；生产备份详情/恢复仍NOT_RUN。048已实际normal/100%，旧版本0实例，PUBLIC关闭；本轮没有切流或配置写入。

## 方法、命令和实际结果

| 检查 | 方法 | 结果 |
|---|---|---|
| SQLite定向 | `uv run pytest tests/integration/test_catalog_refresh.py -q` | 3 PASS，无skip |
| MySQL5.7定向 | Docker现有5.7.44隔离实例，内存注入专用测试URL，`uv run pytest tests/integration/test_catalog_refresh_mysql.py -q` | 3 PASS，无skip；fixture新建并回收专用测试库，不连接生产写测试 |
| 架构 | `uv run python tools/check_architecture.py` | PASS，5 policies / 188 modules，runtime/lazy DAG |
| 生产DDL | 安全环境注入既有迁移凭据，`uv run alembic upgrade 20261206_0031`、`current`、`check` | 均退出0；0030→唯一0031，仅新增历史关系表/索引；业务baseline保持 |
| 结构/触发器 | `Database.verify_cloud_schema(verify_triggers=True)` | DDL后及提交后PASS，17个既有触发器保持 |
| DML | 同一事务调用既有`apply_catalog`和`verify_catalog`，追加原行/作用域对账断言后提交 | 12:50:58上海时间提交，126目标/95新/31沿用/210退役/259关系 |
| 提交后幂等 | 新事务再次`apply_catalog`，前后`catalog_baseline`比较 | already_applied，基线不变，无重复写入 |
| 真实微信读取 | 官方CLI恢复既有probe的auto端口43471，`node tools/release/wechat_readonly.cjs smoke 43471 prod-d2g14rwoycac6b45d flask-ik19` | DDL前、DDL后、DML提交后：live/ready/me/children/today/calendar/report均200 |
| 实际库存分页 | 真实AppID `wx.cloud.callContainer`，库存view=count，limit50，至多3页 | 134/134条、126/126目标名称；语文59/数学20/英语55，与库一致 |
| 平台状态 | `node tools/release/wechat_readonly.cjs state prod-d2g14rwoycac6b45d flask-ik19` | 048 normal/100%/1实例，旧版本0实例，PUBLIC false |

凭据仅在本地安全配置和子进程环境中使用，不进入参数或日志；SQL异常原文不输出。完整回归和前端矩阵本轮未重跑：生产源码与前端无变化，既有冻结版本全回归证据保留原版本，不追认成本轮新检查。新UI/Design/FEC为N/A。

## 首次失败及重试

DDL完成后，第一次DML在额外核验中报`original_review_changed`，整个业务事务回滚。只读重核原baseline完全相同、历史关系0，未残留部分业务写入。Schema0031独立保留。

核对发现验证器遗漏了Review `updated_at` 的正常onupdate，且把`withdraw_pending`误解为删槽。独立Reviewer确认修正：退役Review只允许版本+1及执行窗口内更新时间变化；指定pending槽只允许标为rescheduled及更新时间变化，行全部保留，其余进度/日期/归属和终态不变。生产源码未改。第二次DML按此精确检查后提交。第一次失败保留为核验预期错误，不记录为产品代码缺陷或首次成功。

## 写后不变量与结果

- 126个目标逐项核对名称、科目、状态和沿用身份；数学19、语文52、英语55。另8个待核旧项（数学1/语文7）及原历史项保持。有知识365，其中normal134/superseded231。
- 120条原学习、449条原反馈及其原Review归属、270条Occurrence逐字段不变；原270个知识身份均保留。270份原Review的进度、日期、来源及反馈字段保留；210退役项仅版本+1和正常更新时间变化，31沿用项进度不累加。
- 原748计划项全部保留。当前/未来10个pending标rescheduled；其余738项及原终态逐字段不变，不补排。其他作用域knowledge/review/learning/plans/items/subjects/children共7张表的数据库聚合计数与校验和在事务内前后相同。
- 新95个Review从确定性初始状态建立，次数/阶段为0，到期不早于执行日，不制造过去待办。新增95份材料进入后台合同；采样queued93/running1/failed1，失败静态码validation、attempts1。完整题库及失败项重试/内容核对不在本证据中宣布通过；没有把题库状态改写为掌握或新增反馈。

## 产物、恢复与缺项

私有受控目录为当前聊天产物目录`/Users/bytedance/.codex/visualizations/2026/12/07/01a24eb0-08ab-75e3-9642-52cd95c52bd9/`，含`catalog-execution-before.private.json`（SHA `12a7d9bc7f41d01d8bcd0fc4bb39d23f0d400247c103b4834337f2c95189b04d`）、`catalog-migration-result.json`、`catalog-apply-result.json`、`catalog-postcommit-result.json`、`catalog-after.private.json`与刷新后Review清单。孩子内容/身份/图片不复制进仓库。

原知识、反馈、学习与计划项均保留，数据库批次日志保留回退前像；执行前后摘要校验约束恢复。后台备题、日期、新反馈或新计划造成状态漂移时不得强行覆盖；使用受控恢复核定。严禁破坏性downgrade代替业务恢复。

实际生产备份隔离恢复、双家庭、原图归属、缺图材料、完整后台题库与家长内容review仍NOT_RUN/PARTIAL；旧阶段失效native端口已通过官方CLI恢复。没有新增客户端上传，体验、审核与正式发布阶段未变化。通知配置disabled保持。代码/文档核对覆盖Feature、Behavior、Architecture/ADR、Spec、测试与发布；UI无布局或交互变化。原拼音草案被已批准三科方案取代，记录未独立实施并移至rejected。

主会话与子代理实际可比较用量/速度未由工具提供，净收益`NOT_MEASURED`；独立R3复核为仓库要求。
