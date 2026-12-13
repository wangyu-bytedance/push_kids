# EDU-04 引文及自动保存完成状态守卫

2026-12-12 · EDU-04-SPEC-02 · 已批准 02 + 03 增量 · R3，PARTIAL。当前评审件以 [snapshot-04.sha256](snapshot-04.sha256) 为准，清单 SHA-256 5b759c48845ad126cafd4c4b6273745089e75f2a2b91baf44f7e9fd9b8b07d6b，基线 25412ff2605562e52ea65b0aff6e299669c12f8b，11 个 tracked 和 8 个未跟踪路径与[上一轮](EVD-03.md)一致。03 后仅修改 learning/education_service.py、learning/education_intake.py、tests/integration/test_education_confirmation.py 和[具名 Spec](../../../active/EDU-04-AGGREGATION-AND-CONFIRMATION.md)。历史证据 EVD-02/03 各纠正一处相对链接，历史代码哈希不变。公共依赖均由各自 owner 管理。

## TP-03..05、01R1-03

- 03 首确认和准备调用改为 target_sources，从 01 同题同源许可角色重取引用，原首片传 03，使用 02 复核全篇。旧参数在 03 切换后，对第一条旧定向命令追加 -k 'confirm_one or worker_only' 首次 exit 1，2 failed、1 passed。更新后当时 04 全文件 36 passed，exit 0。
- [主会话协调及授权](../../../education/EDU-SESSION-EXECUTION-20261212.md)范围内，主会话实测未扫完、预算停止而无 continuation 时可误建正式学习和复习。02 另报联测中新增的 budget_exhausted 与 provider_timeout 两例均失败。该 Red 来自并行会话，04 本机前次测试进程加载实现时已经修复，不能当成本机 Red。04 首次新本地 -k partial_analysis 为 2 passed、36 deselected，exit 0。
- auto_confirm、原根登记、每片和自动根恢复在同事务重新校验。分析 issue 或 continuation、无有效题、未发布、无可证明的前片却为 partial 一律不自动进入。01 get_authorization 锁内重核原人、原批、全部运行成功、定位封口和分片证明。恢复需以原隐藏输入键等重建自动操作号，不能仅凭前缀或入口当手动续存。余量为零时以 01 实际终态决定旧提交是否 confirmed。未知定位片的空 Retry 经 01 queue_retry 复核已登记失败任务、版本、计量和剩余预算；不重置尝试或计费。合并后失效行不再参加重试。
- 01 新封口已强制后，自动恢复合成正例缺成功证明，-k automatic_receipt_resume 初次 exit 1，1 failed。中间测试显式准备成功运行行并调用 01 封口，下面第三条 14 passed、26 deselected，exit 0。最终测试夹具改为仅在专用合成库将两个预置测试节点经真实 reserve_shard、publish_shard、seal_location、finish_analysis 重新发布，不直接造成功运行或封口。第四条最终 exit 0，6 passed、34 deselected，1.60s，含正确自动授权、新定义拒绝、两种未完整分析、无封口和根恢复拒绝。无真实资料、计费或外连。
- [UI05 移交](../../UI05-EDUCATION-HANDOFF-20261212.md) 中 learning/intake.py 实际 SHA-256 c28ec3194596e1398ce59a4aae94b5308ce46970b0a15b827a0a82f10bd3fe94，已具备 deferred=True 的不提前提交分支，本域继续调用，没有修改 UI05 文件。旧键优先、精确零接受错误和旧默认逻辑保持，EDU 仅按已批错误枚举响应；不计入 UI05 验收。
- 06 权威选择取消后，04 读取历史收据仍保持原 state、remaining，next_selection 为 null。continueSaving 仅允许 confirmLearning 根，补录新片只能通过 06 当前选择的 validate。已提交片只重放，不授新权。06 相关回归见其 test_partial_retry_checks_unsubmitted_tail_and_expiration。
- [C04 旧卡来源计数候选](C04-COUNT-CANDIDATE.md) SHA 0c9e1b18cd369dfd5c54ccf7b0c97c234ae24630a171024513e370b2dffab781。未批新增跨模块端口未实施。当前旧卡 source_count 可能漏新发生，专用发生来源页不依赖此计数。没有复制旧证据或改报表、规划控制器。

## 运行命令和边界

```bash
uv run --no-sync pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider
uv run --no-sync pytest tests/integration/test_education_confirmation.py tests/integration/test_canonical_knowledge_intake.py tests/integration/test_automatic_intake.py tests/integration/test_math_decomposition_identity.py tests/integration/test_canonical_deletion.py tests/integration/test_education_textbook_resolution.py tests/integration/test_textbook_backfill.py tests/integration/test_edit_drafts.py tests/integration/test_education_end_to_end.py::test_education_http_contract_and_cancellation -q --tb=short -p no:cacheprovider -rs
.venv/bin/python -m pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider -k 'automatic_receipt_resume or partial_analysis or worker_only or manual_batch or auto_refuses or textbook_coverage_requires or confirm_one or pending_root'
nice -n 15 .venv/bin/python -m pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider -k 'worker_only or partial_analysis or automatic_receipt_resume or auto_refuses'
.venv/bin/ruff check --select I --fix tests/integration/test_education_confirmation.py && .venv/bin/ruff format tests/integration/test_education_confirmation.py apps/api/src/push_kids/learning/education_service.py && .venv/bin/ruff check apps/api/src/push_kids/knowledge/{identity,identity_models,observed_points,batch_aggregation,observed_queries,canonical_cleanup,catalog_repository}.py apps/api/src/push_kids/learning/{service,edit_drafts,commit,save_results,resolutions,education_models,education_service,education_router,education_intake,backfill_commands}.py tests/integration/test_education_confirmation.py && .venv/bin/ruff format --check apps/api/src/push_kids/knowledge/{identity,identity_models,observed_points,batch_aggregation,observed_queries,canonical_cleanup,catalog_repository}.py apps/api/src/push_kids/learning/{service,edit_drafts,commit,save_results,resolutions,education_models,education_service,education_router,education_intake,backfill_commands}.py tests/integration/test_education_confirmation.py && git diff --check -- apps/api/src/push_kids/knowledge/{identity,identity_models,observed_points,batch_aggregation,observed_queries,canonical_cleanup,catalog_repository}.py apps/api/src/push_kids/learning/{service,edit_drafts,commit,save_results,resolutions,education_models,education_service,education_router,education_intake,backfill_commands}.py tests/integration/test_education_confirmation.py specs/active/EDU-04-AGGREGATION-AND-CONFIRMATION.md
shasum -a 256 -c specs/evidence/education-20261212/EDU-04/snapshot-04.sha256
```

第二条运行期间 03 正在并行切换接口与测试，两次实际 exit 1。第一次 5 failed、188 passed、2 skipped，03 测试引用参数未齐。第二次 6 failed、194 passed、2 skipped，均为 03 test_only_checked_parent_stem_and_diagram_affect_progress 调 TextbookResolver(shared_sources=...) 当时签名未齐。10 后报 03 已补且另测，04 没有将这两次失败改写为通过。跳过的 2 例仍缺复习素材库。pytest 有 Starlette httpx 弃用警告。第五条限定 ruff 和 diff exit 0，18 文件。第六条 19/19 OK。

本机负载高，主会话要求不重跑全套，10 统一协调。03 引文接线当时限定 mypy 17 文件、架构 297 模块 DAG 通过，最终自动守卫和夹具后的 mypy、架构、大套、01 未知定位片整合复测、MySQL 和真实门禁均未由 04 重跑。当前未发布、未提交、无子代理；上轮局限和 10 的 Feature/Behavior/Architecture 合并责任仍适用。独立 R3 评审待主会话安排。
