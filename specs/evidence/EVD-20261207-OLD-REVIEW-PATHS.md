---
created: "2026-12-07"
updated: "2026-12-07"
type: evidence
status: current
owner: primary-agent
---

# 保留旧前端与旧材料/题目读取 — 版本核验

- Evidence ID: EVD-20261207-OLD-REVIEW-PATHS
- Requirement: [REUSE-DETAILS-SPEC-02 / ARCH-02](../completed/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS.md)，用户本聊天“按照这个方案修改”。
- spec_revision: REUSE-DETAILS-SPEC-02
- subject_revision: 基线566d3d257f569aa715f6a985faddc3c9bfe43cc7；本轮恢复14个已有文件并撤出5个未跟踪新增文件，保留先前已批准维护增量。
- result: passed（下列恢复/查询/自动化范围）；真实HTTP/真机和家长内容验收不在该结论内。

## 范围、方法和产物

没有新增API/UI行为，不制造Red。Baseline是0.1.23已上传清单和048已交付读取源码；本轮撤回后重新运行回归与只读查询。此前Spec01的Red/Green、MySQL诊断和原生结果保持历史，不能复用为此次结果。

- [客户端/后端基线核对](no-frontend-20261207/source-baseline.json)：全部209客户端文件（含六主题）与0.1.23清单逐SHA一致，无缺失/额外文件；review_router、review_queries、review_materials三个文件逐SHA匹配048的ff716d51；本轮前端/router/原测试最终无相对HEAD diff。新review_details模块和4个新专项测试已撤出。
- [生产旧查询只读结果](no-frontend-20261207/old-reads.json)：使用前项获批私有封套，显式SET TRANSACTION READ ONLY，按20知识点一组调用原summaries，并逐知识点以原knowledge_questions分页读取；完整比对648题的id/考点id/名称/题干/答案/解析，覆盖354考点。124摘要全部非空，118ready/6needs_confirmation；124材料均无submission_id，不制造提交或正式学习来提供入口。会话回滚关闭，writes0。
- 该查询是对生产MySQL使用原服务代码的验证；不是微信HTTP或真机验收。为执行查询仅在只读session.info中开启既有能力，不修改平台配置；平台运行状态仍以上次官方记录为历史。旧卡片显示rules.text/point.label，不新增显示独立point.rule/example。
- 撤出前完整tracked补丁及5个新增文件保存在本聊天仓库外visualizations目录的no-frontend/，文件0600；[归档摘要](no-frontend-20261207/withdrawal.json)。不含新数据库前像、密钥或儿童正文；此前私有内容稿未复制入仓库。

## 本轮实际检查

| TP / 检查 | 结果 |
| --- | --- |
| O-01 全量客户端/原读取代码哈希、文件集合及任务diff | PASS，209文件；三个原后端文件匹配048 |
| O-02 生产库原服务只读核验 | PASS，124摘要、354考点、648题、完整题目字段及考点关联 |
| O-03 npm test | PASS，435/435，0skip，日志/tmp/push-kids-no-frontend-node.log |
| O-03 uv run pytest tests/integration/test_review_materials.py tests/integration/test_catalog_detail_backfill.py tests/integration/test_catalog_detail_backfill_cli.py -q | PASS，44项/7.65秒，1依赖弃用warning，日志/tmp/push-kids-no-frontend-python.log |
| O-03 npm run lint:miniapp | PASS |
| O-03 uv run python tools/check_architecture.py | PASS，203模块、5政策 |
| O-03 uv run python tools/validate_miniprogram.py | PASS，20页、1,445,937源码字节 |
| O-03 Ruff check/format、mypy（恢复的review_router.py） | PASS，1文件 |
| O-03 uv run python tools/validate_design_evidence.py --check-current-policy | PASS |
| O-03 node tools/check_themes.js | PASS，六主题、资源141,499字节、源码1,445,937字节、净增长0 |
| O-04 文档/链接/独立评审 | PASS：首轮APPROVE_WITH_MINOR，RD02-001修正后第2轮APPROVE，0未解决问题；245路径、27文档940本地链接核验，当前链接无缺失 |
| O-05 上传/部署/流量/数据库写入 | 未调用，无此运行时增量需要交付；不能推进体验/审核/正式阶段 |

首次误调用不存在的tools/check_themes.py返回exit2，未视为通过；改用仓库实际JS入口的结果单独记录。恢复patch首次路径组装错误被apply_patch拒绝，未修改运行源码；修正路径后才撤回成功。均为工具准备问题，不记作行为Red。

## 未覆盖与关闭口径

- 真微信HTTP、原生/真机、读屏和系统大字：NOT_RUN。全量Python/MySQL专题不重跑：没有新增运行行为、Schema或数据写入，恢复到已交付代码，执行本轮定向回归和生产库只读核验。
- 六项原资料缺口和家长内容验收仍PARTIAL；本轮不将“数据可由旧服务读取”写成“所有目录条目当前都能点开”。报表按钮暂缓，尚未到复习日的条目沿原入口/排期。
- 旧048发布任务及Spec01发布超时记录留存，取消该候选不代替管理员结旧单。本轮没有平台写操作，也不要求为撤回源码重发前端/后端。
- Spec01为CANCELLED/rejected；Spec02按无剩余运行时增量的实际范围DONE/completed。独立R2第2轮APPROVE，0未解决问题；README残留已修正、ISS关闭、归档引用与冻结历史处理通过复核。[评审报告](REVIEW-20261207-OLD-REVIEW-PATHS.md)。不追认已取消的Spec01交付。
- 两份批准设计说明仅添加Superseded by指针，原批准源/导出/SHA和历史Spec路径不改写；FRONTEND-SPEC中一条原active链接随Spec迁移成为冻结历史引用，当前有效链接由新增指针给出。当前可变正文不保留该失效引用。
