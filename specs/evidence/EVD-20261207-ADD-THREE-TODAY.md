# ADD-THREE-TODAY-SPEC-01 — 未提交执行证据

## 范围与真实结果

用户“确认”批准限定12月7日、原1条complete/5分钟、追加三科各1条/15分钟的Spec01/ARCH01。批准先于编码。主会话编排，boundary_implementer实现planning合同及两组测试；模型/速度/用量对照NOT_MEASURED，无对等成本比较。生产执行未在限定日内完成，**无本操作生产提交、无新部署/上传**。当时保持APPROVED/active未交付，随后由新批准Spec02替代，现CANCELLED/rejected，未标DONE。

生产Schema/触发器检查后prepare成功，私有封套digest `4b96958a77734f924e74ec6c26fa252d9a36c4fbf6e6d7b72c5fa63f8bc66ecd`。完整dry-run结果dry_run_rolled_back、added_count3、total_minutes20、projection_drift0、writes_committed0。原封套及回执在聊天私有0600目录，仓库不存家庭/孩子ID或凭据。跨日后旧封套再次dry-run在保护摘要处拒绝catalog_today_protected_drift、database_committed=false，不能把这次称为日期门禁直接复现。

重新生产READ ONLY采样：当前计划3条complete/15分钟、30预算；当前前像不再是原1条/5分钟。没有执行apply或rollback，没有清空已完成项。原合同DAY固定2026-12-07，不能自动改日期。另选三条的候选只是新Spec02草稿，不是本次授权或交付。

## 实施与验证

新增planning/catalog_today_arrangement.py、tools/arrange_catalog_reviews_today.py及SQLite/CLI/MySQL测试。planning拥有精确追加、队列/库存、版本/回执及受限回退，CLI拥有事务/私有封套/跨owner保护摘要，不增加Schema、HTTP接口、默认配置或前端代码。

| 检查 | 实际结果与限制 |
| --- | --- |
| Red | worker报告先修夹具，再以stub not_implemented使A-01失败；未保存首败原日志，证据强度有限 |
| 当前定向 | targeted-current.log：65 PASS/38.97s，核心、CLI及相邻catalog维护合同；CLI补冻结独立worksheet数据库时钟，避免跨日假失败，生产时钟未改 |
| 早前定向 | targeted-final.log：61 PASS/1 FAIL，新增CLI测试未冻结worksheet独立数据库时钟；保留失败，不覆盖 |
| 默认全量 | python-default.log：1487 PASS/144 SKIP/2 FAIL/405.19s；两项test_review_materials的预期202得到404。孤立重跑2 PASS见python-failed-nodes-retest.log；根因未确证，整轮仍FAIL，不称发布检查通过 |
| MySQL5.7.44 | mysql-checks.log：13 PASS/74.07s；隔离Docker库、迁移head0031及check无新增操作，未连接生产。运行期间核心追加_preserved检查，未封存启动时哈希，故不能冒称覆盖最终哈希全部代码；新执行前需补精确版本验证 |
| Ruff / format | 当前5文件check与format-check PASS；早前全库format1306、mypy204及DAG204/5检查通过，但早前版本不冒充最终快照完整验证 |
| Node | 早前npm435 PASS、lint/设计policy/小程序预算PASS；本操作没有客户端diff，不代表当前原生验收 |
| 独立R2评审 | 待完成；生产apply门禁未通过 |
| 原HTTP / 微信 / 真机 | 本操作NOT_RUN；旧其他Spec证据不替代本次 |

首次全量collection因CLI引用已清理fixture失败（python-default-collection-failed.log）；修复后才取得上方全量结果。MySQL两次setup失败1049后修复隔离库创建，失败不是行为Red。无秘密回显；工具错误日志仅固定类型/安全分类。

## 文档核对及恢复

本文件为过期Spec01零提交的历史证据，未以随后新交付覆盖旧失败。Spec01已由用户明确批准的[Spec02](../completed/OPS-20261208-ADD-THREE-REVIEWS-TODAY.md)替代，现CANCELLED/rejected；Spec02取得新封套/验证/评审后独立交付，DONE/completed，详见12月8日EVD。不能追认此旧日期范围交付或恢复旧封套。当前Feature/Behavior/Architecture/UI/测试/发布正文已同步新Spec02事实，原124材料交付及旧UI行为保持。
