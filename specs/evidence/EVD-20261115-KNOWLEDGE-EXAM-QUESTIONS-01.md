# EVD-20261115-KNOWLEDGE-EXAM-QUESTIONS-01

- Spec `KNOWLEDGE-EXAM-QUESTIONS-SPEC-01`，架构 `KNOWLEDGE-EXAM-QUESTIONS-ARCH-01`，设计 `DREV-20261115-KNOWLEDGE-EXAM-QUESTIONS-01`，工程规范 `FEC-20261107-AGENT-DEVICE-MATRIX-03`。
- 基线提交 `760adeed5169c0ff53a8f145544c9de56499b497`。工作区包含先前本地题单与教材说明增量。依旧沿用上传、家长正式确认及确定性排期。
- 业务和原生证据为本地或隔离合成数据。线上开关、云执行器、小程序上传、真机与生产历史执行均未验证。当前开发状态 `VERIFYING / active`。

## 检查

| 检查范围 | 结果 |
| --- | --- |
| API 行为 Red | 新增查询先命中 404，一处预期失败。编辑、确认、绑定及同日抽样随后覆盖真实 HTTP。 |
| Provider Red | 在可运行的最小基线上，缺输出和校验时 9 项预期失败、1 项通过。阶段 Skill 接线 Red 三项失败，接线后恢复。Stub、Ark 请求形状、输出验证和既有提供方回归见下。 |
| 前端 Red | 最初草稿缺资料及缺问题页路由，2 项预期失败。复评另复现改名后资料隐藏和空例题导致 PATCH 失败。 |
| Python 定向 | 146 PASS。Provider、输入脱敏、确认修订、同日抽样、归档历史、原件可读性、题库增长与旧题单回归。最终确认引用增量另有 12 项 SQLite 定向通过。 |
| Python 全量 | 1,158 通过、82 跳过、1 失败。`test_readiness_tracks_running_backoff_and_recovery` 首次健康检查返回 503。独立运行 readiness 组时，基线和当前版本均 8 PASS。全量结果为 FAIL，readiness 组单测结果保留。 |
| 隔离 MySQL 5.7 | 22 PASS。Alembic 0030、旧题单回归、新题库确认和抽样、2,000 行候选测试和索引 EXPLAIN、带家长额外安排的历史回退。最终确认引用增量另有 3 项通过。初次用例反馈时间精度问题，备题队列使用整秒，扫描以数据库已存值建立分页上界。 |
| 前端自动化 | `npm test` 424 PASS。ESLint、小程序校验和六主题合同 PASS。小程序 19 页，源码 1,413,854 字节，主题资源 141,499 字节。 |
| 静态与设计 | `ruff check apps tests tools`、定向格式、mypy 183 模块、架构 5 规则 183 模块、设计证据与小程序校验、diff 空白检查 PASS。全库 Ruff 和格式仍在早期设计证据脚本报错，保留那些文件。 |
| 原生 | 微信开发者工具 3.17.4。每个尺寸六种主题各 15 个合成状态。两档共 180 张截图及对应原生节点几何通过。最终两处草稿控制器更新由前端自动化复核，原生渲染源码哈希一致。真机、系统大字、读屏、键盘和真实 Ark 内容回放为 NOT_RUN。 |

原生矩阵 [390×844](knowledge-exam-questions-20261115/native-390.json) 和 [430×932](knowledge-exam-questions-20261115/native-430.json)，[渲染输入摘要](knowledge-exam-questions-20261115/native-source-sha256.json)。两档的截图归档含同一份探针及逐张 SHA-256，归档 SHA-256 为 `f12afd7bf2aec996001835799ee96f50c88222803534b5e3e693d33ed82fc9e5`。

## 历史执行与恢复

用 `tools/rebuild_historical_review_materials.py` 为每个家庭和孩子分页运行 `scan`，直至没有后续游标。用 `evidence` 查看对应已确认出现记录，`--check-originals` 会核对能否读取对应原件。报告写到仓库外，目录由执行环境控制。可采用确定映射的确认摘要、单知识点明确家长文字，以及已确认提案的逐点材料证据。原件可读但缺少可对应到已确认知识点的证据时，仍列为待补充，等待家长核对范围。生产全量覆盖验收为 PARTIAL，实际清单生成和生产改写为 NOT_RUN。

用 `prepare` 对审阅后的候选改写生成清单。核对知识点名称、分类、已确认范围、最早正式建档项及复习进度、替代关系、记录和备份后，`apply` 校验已批准的清单摘要并在一个事务执行小批次。相同摘要可核查重复执行，`rollback` 使用原摘要恢复原身份和仍可安全恢复的计划位置。

## 独立评审

首版冻结清单 94 份，摘要 `70359ffc90681e1e1ff6e34257b586f4f30146a0ba5b5bdd46944c414f324351`。R3 首轮为 BLOCK，定位了草稿改名时的失联、确认版本、空示例、姓名脱敏、历史材料／删除冻结／超预算回退以及候选查询增长。修复后重新冻结 111 份（含独立题目页），清单摘要 `b4b413c33a5899db3804d68e79a10eaf53bf3ae2af66f9a5ac2c8d8799585302`。终版 115 份，摘要 `a62add8b00fb5d904c0aefb1246abfe8181a58c78df93950bc767b2a549628b6`。独立评审逐一核对哈希，确认实现阻断项关闭，结论 PASS。冻结前端 8 项 PASS。加入 1,000 道无关题和 1,000 道同考点题后，SQLite 候选查询仍执行 222 条虚拟机指令。历史验收仍为 PARTIAL。人机成本对照 `NOT_MEASURED`。

## 文档核对

| 当前文档 | 核对结果 |
| --- | --- |
| [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md)、[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md)、[BHV-047](../../docs/domain/BEHAVIOR-CATALOG.md) | 确认、题库有效性、同日抽样与代码及定向检查一致。旧现场拟题的本地回退范围已明确。 |
| [FEAT-006](../../docs/domain/features/FEAT-006-data-cleanup-and-family-reset.md) 和[架构](../../docs/architecture/ARCHITECTURE.md) | 以当前增量 DDL、事务与所有权为准。0030 为本地迁移头，线上 Schema 仍引用上次核实的 0027。 |
| [UI-001](../../docs/design/frontend/ui/UI-001-parent-miniapp.md)、[测试策略](../../docs/quality/TEST-STRATEGY.md) | 三个入口、卡片字段和六主题状态与当前界面一致。原生合成数据布局和真机证据分别记录。 |
| [发布手册](../../docs/deploy/BACKEND-RELEASE.md) 和 [Spec 状态](../STATUS.md) | 新开关默认关闭，云托管执行器、上传和生产历史处理待验。Spec 为 VERIFYING，保留在 active。 |
