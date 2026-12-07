# EVD — SPEC-20261207-CLEAN-REBUILD-02

- Date: 2026-12-07，上海时间。
- Approved scope: [Spec02](../completed/OPS-20261207-CLEAN-REBUILD-LEARNING-CATALOG.md)；用户明确“执行02”；已生产交付DONE，完整验收PARTIAL。
- Risk/method: R3，主会话编排；bounded learning/media/planning implementation slices；新上下文 critical review before irreversible production action。
- Base: `7c5c5744f755074e5093ed9fd6b063d5d0d26692`。工作区其他未提交功能不属于本次维护，不打包部署。
- Source of target: 原获批126项manifest SHA256 `a70bde460a9a7569f6d7cbd93160473f4ae31a1ea8ff6e2a9a5ba655efe33241`；蓝图 `4b531d96df7a2da2f119c554518291917d8e07f4f6aa4672071b498c69d9295e`。正文不存孩子知识内容、图片、凭据或旧完整回滚数据。

## Red / Baseline and defects actually observed

- 新模块存在前，learning/media/root/planning测试均观察到缺模块的collection错误（exit2）；这是诚实的未实现Red，不冒称行为断言Red。
- Root第一轮3个测试因synthetic fixture未建Family失败，修复测试fixture后通过。
- Full-history SQLite与真实MySQL均复现：冻结Child.deleting触发queue.available变化、early slots删除，原全scope基线比较错误拒绝。已限定冻结后的这两个目标派生scope不参与漂移比较；权威事实与其他作用域投影仍严格比较。
- 新上下文预审发现nullable FK补集UNKNOWN、跨孩子FK闭包、活动通知链接保护遗漏、提交后先解冻、跨日prepare时间和依赖材料作为幂等marker等问题，均形成针对性实现/测试修复。正式固定快照Review另记。
- 有一次聚合pytest命令写错文件名，exit4无测试运行；不计通过数。

## Executed local verification

| Command/scope | Actual result |
|---|---|
| `uv run pytest tests/unit/test_catalog_release.py tests/integration/test_catalog_import.py tests/integration/test_catalog_planning_reset.py tests/integration/test_catalog_media_cleanup.py tests/integration/test_catalog_owned_cleanup.py tests/integration/test_catalog_reset.py tests/integration/test_catalog_reset_safety.py -q` | 79 PASS，无skip |
| `uv run pytest tests/integration/test_data_deletion.py tests/integration/test_catalog_refresh.py tests/integration/test_activities_and_reports.py tests/integration/test_review_inventory.py tests/integration/test_empty_day_early_review.py tests/integration/test_review_worksheet_planning_flow.py -q` | 46 PASS，无skip |
| 10个本次新增production Python模块mypy | PASS |
| 18个本次Python source/CLI/test定向Ruff check及format check | PASS |
| `uv run python tools/check_architecture.py` | PASS，policies5/modules198，runtime/lazy DAG |
| `node --check tools/release/catalog_storage.cjs` | PASS |
| worker resilience / review materials / historical materials / worksheet worker runtime | 39 PASS，无skip |
| `uv run pytest tests/integration/test_catalog_reset_mysql.py -q --tb=short` | 真MySQL5.7.44，5 PASS（52.58s），无skip；每项独立新库升级0031，结束残留0 |
| reconfirm/材料hold/coverage稳定暂停修复后完整新增测试范围 | 82 PASS（19.71s），无skip；真实worker claim/discover回调不调用provider |
| 最终源码全量 `uv run pytest tests/integration/test_catalog_reset_mysql.py -q --tb=short` | 真MySQL5.7.44，7 PASS（79.04s），无skip；old queued+missing job、跨日reconfirm、真实worker回调全部覆盖；临时库残留0 |

最终增量12个production模块mypy、定向Ruff及architecture runtime/lazy DAG（policies5/modules200）通过。源代码与测试完整固定快照为`catalog-reset-20261207/snapshot03.json`，前两份快照保留原阶段而不覆盖。048冻结`dist/release/catalog-20261207/joint-v2/source`中proposal/history/material worker/models/materials/persistence六个关键合同与当前普通运行代码字节相同；目录新空points proposal和knowledge-bound材料兼容，未部署新runtime。

完整合成fixture使用365旧知识/Review、120正式记录、270关联、449反馈、131提交、80计划/748项，以及材料/问题/题单/选题/媒体/旧回滚日志。新正式事实3记录/126知识/126关联/126零进度Review；报告HTTP100天52/19/55、历史3、normal126/superseded0；兄弟、外家庭、档案/科目、活动、每日任务、旅行、相册和相册图逐字段保持。defer/partial/reinforce及跨7周日期自动计划≤30分钟通过。

失败注入覆盖媒体失败留冻、SQL失败回滚留冻、提交后外部复验失败pending_verify、恢复只复验不再次导入；重复verified保留新家长进度。新的HistoricalReviewBatch只存kind/digest/新IDs/阶段和时间，无旧学习payload。

## Production read-only media inventory

执行了官方wxcloud2.3.3 SDK/COS transport的只读HEAD及精确key前缀复列：203条固定路径，188存在、15不存在；未发现任何相册共享引用。1个孤立ticketed属于49天未变的confirmed提交，按长期终态、过期>24h、无近期更新及两次稳定HEAD证明abandoned；没有改票据状态冒充claimed/deleted，也不将到期当作COS权限撤销。

本节取证没有删除对象或修改生产数据库。私有清单及云存储回执位于本聊天visualizations目录，0600；不上传儿童内容到repo。

## Independent review and production delivery

真实MySQL实测外键、queue/early-slot全触发器、SQL回滚冻结、postcommit pending_verify恢复、真实API和生产worker guard两条FOR UPDATE在持锁时已发未返，释放后旧ID不复活；活queued/running已被preflight拒绝，worker测试为真实guard/租约锁路径，不冒充provider全流程。MySQL测试首次queue漂移失败、路径写错及监控快照不可靠的问题均修正后重跑五项通过。

固定31文件`snapshot03-doc01.json`正式R3复评APPROVE，0未解决问题，见[评审](REVIEW-20261207-CLEAN-REBUILD.md)。生产prepare完整savepoint演练回滚PASS；freeze提交；apply于14:30 verified并解冻；独立CLI verify PASS。批次digest `2d2e99653af21a872a1dd1e806dae73d4a5cd6e03adbddb97284baa55e1ba75f`，真实登记确认时间2026-12-07 14:27:03上海时间。脱敏实际回执见[production-verified.json](catalog-reset-20261207/production-verified.json)，私有证据以SHA绑定。

- 数据库独立只读：知识126/Review126、正式记录3/提交3、Occurrence126、反馈0、旧knowledge/review/record/submission身份0、旧媒体行0；次数/阶段0、无last_reviewed，126份日期与固定蓝图逐项一致。T0=2026-12-08，末批2027-01-24。目标及其他作用域保护摘要一致。
- 旧80份计划/748项及旧学习题库、历史恢复正文已清理；仅留1份无旧正文的verified回执。微信读取按既有流程重建了1份当前计划头，不代表旧计划存活。
- 官方SDK实际删除回执及提交后独立HEAD/精确key前缀复列：203固定路径全部不存在（写前188存在、15不存在），不是203张原来存在的照片。1个长期终态孤票据按批准证据清理，无相册共享引用。
- 真实微信页面操作刷新最近100天，英语55/语文52/数学19、0反馈；normal三页126唯一项、superseded0、历史3份、3份提交详情均200。真实原生PNG已保存/目视核对；无mock身份或业务写入。初次分页核验误用`id`导致unique1，已按实际字段`knowledge_id`纠正并重跑126唯一项，不将错误核验计通过。
- 重复apply期间3次SDK HEAD失败，回执如实为failed/database_committed=true；原批次仍verified且未冻结或重置。独立官方相同HEAD/精确复列203全部缺失通过；只增加脱敏HTTP诊断的内存重跑返回already_applied，无源码或校验语义改变。随后未修改的标准CLI重跑也返回already_applied（exit0），不掩盖此前外部读取失败。
- 048 normal/100%/1、公网关闭，Schema0031及现有通知disabled保持；未发布新runtime、未上传客户端或改变微信发布阶段。材料重新排队，独立采样queued125/running1，不能据此宣称题库内容完成。

TP-01/02/03/04/05/07/08/09自动与适用生产验证PASS；TP-06/10的政策/预算/失败与顺延合同测试PASS，完整真实题库与缺图内容PARTIAL。实际备份隔离恢复和真机NOT_RUN；遵循用户“不用备份了”，未新增备份。完整题库须在备题完成后由家长核对，需要图片的条目须补新完整材料。

正式首轮R3复现CR-001冻结超时无恢复、CR-003冻结期间材料被worker取消、CR-004全局discover推进游标导致永久保护摘要不匹配，以及CR-002索引批准状态陈旧。均于生产不可逆操作前修复；[ISS](../../docs/quality/issues/ISS-20261207-CATALOG-RESET-CONCURRENCY.md)保留根因，最终增量复评及MySQL重跑另记。新coverage终态明确cancelled/parent_catalog_fixed，不写succeeded或AI已完成；全局cursor例外仅内部单调扫描元数据，维护不写它。长时间pending_verify恢复保留原已提交事实与T0；若跨T0多日，需核实际到期分布，不能声称仍有42个全未来释放日，不自动移日期。

## Model/cost evidence

主会话当前模型/档位由客户端控制；实现切片按仓库boundary_implementer，独立审查按critical_reviewer。可比较未缓存/缓存输入、输出token及同等验收对照不可用，净成本收益 `NOT_MEASURED`，不声称节省。
