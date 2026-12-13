# EDU-04 本地实施记录 02

2026-12-12 · EDU-04-SPEC-02 · R3 · PARTIAL · 未交付。基线 25412ff2605562e52ea65b0aff6e299669c12f8b，工作树并行开发，未提交。见[原批准件](EDU-04-SPEC-02-before-contract.txt)、[执行授权](../../../education/EDU-SESSION-EXECUTION-20261212.md)、[基线](EVD-01.md)、[实际路径和内容 SHA](snapshot-02.sha256)。清单 a6051bd468683b3c16854efe3913430b6a7805ad138da7e0b2f2ee659f2ea2ba，含原十个改动文件和未跟踪的 batch_aggregation、backfill_commands、education_{intake,models,router,service}、测试和具名 Spec。共用依赖按 00 冻结 02 和 03 增量，01 材料、02 模板、03 目标定义、06 补录选择、10 操作和装配均为当时本地协作版，未冻结其他会话工作树。项目内新事实汇总与独立评审由主会话负责。

## 可复现命令

在仓库根目录、既有 .venv、仅本地合成夹具运行。

```bash
uv run --no-sync pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider
uv run --no-sync pytest tests/integration/test_education_confirmation.py tests/integration/test_canonical_knowledge_intake.py tests/integration/test_automatic_intake.py tests/integration/test_math_decomposition_identity.py tests/integration/test_canonical_deletion.py tests/integration/test_education_textbook_resolution.py tests/integration/test_textbook_backfill.py -q --tb=short -p no:cacheprovider -rs
uv run --no-sync ruff check apps/api/src/push_kids/knowledge/{identity,identity_models,observed_points,batch_aggregation,observed_queries,canonical_cleanup,catalog_repository}.py apps/api/src/push_kids/learning/{service,commit,save_results,resolutions,education_models,education_service,education_router,education_intake,backfill_commands}.py tests/integration/test_education_confirmation.py && uv run --no-sync ruff format --check apps/api/src/push_kids/knowledge/{identity,identity_models,observed_points,batch_aggregation,observed_queries,canonical_cleanup,catalog_repository}.py apps/api/src/push_kids/learning/{service,commit,save_results,resolutions,education_models,education_service,education_router,education_intake,backfill_commands}.py tests/integration/test_education_confirmation.py && uv run --no-sync mypy --follow-imports=silent apps/api/src/push_kids/knowledge/{identity,identity_models,observed_points,batch_aggregation,observed_queries,canonical_cleanup,catalog_repository}.py apps/api/src/push_kids/learning/{service,commit,save_results,resolutions,education_models,education_service,education_router,education_intake,backfill_commands}.py && uv run --no-sync python tools/check_architecture.py && git diff --check -- apps/api/src/push_kids/knowledge/{identity,identity_models,observed_points,batch_aggregation,observed_queries,canonical_cleanup,catalog_repository}.py apps/api/src/push_kids/learning/{service,commit,save_results,resolutions,education_models,education_service,education_router,education_intake,backfill_commands}.py tests/integration/test_education_confirmation.py specs/active/EDU-04-AGGREGATION-AND-CONFIRMATION.md
```

## 过程与实际退出

- 首份测试 SHA 999906d2f7cff8ffabfd1a53283517b9bf095ad8f57ade353a1ee6515c519f4d。第一条 exit 1，3 failed / 5 passed，逆序动作及两种描述式分合重复。修改后 exit 0，8 passed。追加 -k cn2 首败投影为 None，次败私有非共享未清，各 exit 1，随后含 test_canonical_deletion.py 14 passed。追加 -k invalidates 首败覆盖时钟仍 4/True，预期 5/False，修复后 1 passed。
- 第一条追加 -k backfill 2 passed，-k 0035 1 passed，-k 'confirm_one or aggregate_source or backfill' 4 passed。-k 'router_start or aggregate_source or confirm_one' 初次测试误读 LearningIntent.id，1 failed / 2 passed，修正夹具。-k pending_root 受并行 03 测试模块导入缩进影响两项失败。修正依赖后第一条 18 passed。-k 'legacy_writes or receipt_cursor' 1 failed / 1 passed，旧 finalize 进入照片校验而非拒绝。修复隔离后 -k 'frozen_purge or legacy_writes or receipt_cursor' 3 passed。成功均 exit 0，测试失败 exit 1。
- 第二条不加 -rs 首次 exit 1，119 passed / 2 skipped / 4 failed，03 三个未证实单词和一个同名历史定义。另一次 exit 4，01 正在调整的 Exists 导入失败。依赖修复后 exit 0，130 passed / 2 skipped。增加旧写与清理等用例后第二条 exit 0，138 passed / 2 skipped，36.90s。两条在 test_math_decomposition_identity.py:306 因缺 review material bank 跳过。Starlette TestClient 的 httpx 弃用警告 1 条。
- 初轮 ruff 排序及行宽等 28 项，mypy 21 项。后续 service.py 三处 ORM nullable 类型及格式复核失败，改用表列并格式化。第三条最终 exit 0，17 个文件 lint/format、16 个生产文件 mypy 静默跟随依赖、架构 297 模块 DAG、受限 git diff --check。未跟踪文件另以清单与 ruff 核对。

## TP、边界和接线

- TP-01/02 局部。结构等价、动作/条件区分、题源边、描述式分合跨日进度及旧写兼容。C04 只读投影、家庭私有共享保护、非共享清理及无扩展表 0035 回退均为合成 SQLite。0035 采用排除扩展表建模，实际迁移归 10。
- TP-03/04 局部。原命令重放、首确认、全片失败回滚、按本人根操作发现、旧入口隔离。并发 MySQL、自动 worker、可信媒体、实际模型均 NOT_RUN。新授权仍须 01 材料与 03 逐目标复核。
- TP-05 局部。排除、恢复、候选草稿、输入和稿件时钟、未提交收据恢复或取消余量、C03 游标失效。完整父级编辑、拆合、多片压力与终止后索引另验。发生来源读必须仍有正式关系。10 报告的 HTTP 48 路由核对不算本地业务验收。
- TP-06 局部。06 通过 BackfillCommands 同事务回调，时钟逐片 +1、opt-in/out、原命令重放与回滚。清理仅供 10 原 DeletionRequest 冻结范围调用，save_lines 先行，七表按家庭和可选孩子过滤，不提交，不直接清定义，不开放补偿删除。无生产数据操作。
- TP-07 真实 66 图、三轮模型、金标、真实重复、MCP、原生及真机均 NOT_RUN。无出站、费用、发布授权。MySQL、完整查询计划与预算、跨域真实链、独立 Review、部署和上传未执行。
- 协调方合并 FEAT-001 等当前正文、Behavior/Architecture、路由与迁移说明时区分新旧入口、草稿、收据、覆盖失效及只读来源。无 UI 或发布流程改动。不得据本记录宣布全链可用。Spec 保持 APPROVED / active。使用量未提供，无本会话子代理，收益 NOT_MEASURED。
