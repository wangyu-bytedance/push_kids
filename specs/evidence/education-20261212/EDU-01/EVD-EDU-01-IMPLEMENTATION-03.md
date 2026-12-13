---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: draft
owner: EDU-01
---

# 本地材料题源与取消事务验证

- Evidence ID: EVD-20261212-EDU-01-IMPLEMENTATION-03
- Requirement / acceptance: [EDU-01 逐题与证据](../../../active/EDU-01-QUESTION-SEGMENTATION.md) §9、01-TP-01..07。03-TP-01 和 03-TP-03 仅材料端。[批准与并行分工](../../../education/EDU-SESSION-EXECUTION-20261212.md)。
- spec_revision: EDU-01-SPEC-02、EDU-CONTRACTS-02、EDU-CONTRACTS-03、ADR-EDU-00-02/03、EDU-CORE-TEST-01。合同冻结核对 exit 0，02 为 6/6，03 为 7/7。
- subject_revision: codex/feat-001-kebiao-mcp，HEAD 25412ff2605562e52ea65b0aff6e299669c12f8b 加并行工作区。[本域 21 项快照](implementation-03c.sha256) SHA-256 `48240711be7278bccccfbda60d00ceff36a1a6ab5f14a0be3ad548f08b9cb381`，含新增未跟踪源、测试、Spec、MySQL 探针、交接和公共冻结清单。[14 项联调依赖快照](dependencies-03d.sha256) SHA-256 `5695bbf84373dad763d0f195c5bf47291498741cbd09ee4da3023e1f9a535eca`。23:13 两清单各项复核 exit 0。并行工作区继续变化，独立评审以主会话再固定的完整版本为准。
- 环境为上海时间 2026-12-12 约 22:36 开始接续，23:13 结束此轮定向复验。Python 3.12.11、pytest 8.4.2、Ruff 0.16.5、mypy 1.20.2、内存 SQLite、Docker 本机已有 MySQL 5.7.44、TestClient。新图均为临时合成色块。没有使用项目数据库、真实媒体或供应商。
- result: passed，仅指下方最终本地定向命令。整体验收 PARTIAL。交付 NOT_DELIVERED。独立实现 Review NOT_RUN。
- 会话按调度为 gpt-6.3-astra / high，未另派子代理。速度未显式指定，缓存与非缓存输入、输出用量未提供，可比收益 NOT_MEASURED。

## 最终方法、命令与实际输出

在仓库根目录使用 Bash。两条 pytest 分别 exit 0，40 passed（6.06 秒，14 单元、26 集成）、33 passed（8.79 秒），各有 1 条 Starlette TestClient 的 httpx 弃用警告。跨域只选合成测试。两个数字不含旧 Baseline。

```bash
uv run --no-sync pytest -q -p no:cacheprovider tests/unit/test_question_segmentation.py tests/integration/test_material_analysis.py --tb=short
uv run --no-sync pytest -q -p no:cacheprovider tests/integration/test_education_mistakes.py tests/integration/test_education_end_to_end.py::test_education_http_contract_and_cancellation tests/integration/test_education_end_to_end.py::test_legacy_media_cleanup_does_not_remove_education_sources tests/integration/test_education_end_to_end.py::test_legacy_worker_leaves_education_lease_unchanged tests/integration/test_education_confirmation.py::test_learning_router_start_and_upload_are_atomic tests/integration/test_education_confirmation.py::test_aggregate_source_edges_and_draft_clock tests/integration/test_education_confirmation.py::test_confirm_one_new_definition_links_exact_occurrence_and_receipt --tb=short
PYTHONPATH=apps/api/src uv run --no-sync python specs/evidence/education-20261212/EDU-01/mysql_probe_03.py
uv run --no-sync ruff check apps/api/src/push_kids/material_analysis/{__init__,models,evidence,service,queries,edits,router,cancellation,access,nodes,execution,books}.py apps/api/src/push_kids/agent_processing/question_{validation,extraction}.py tests/{unit/test_question_segmentation,integration/test_material_analysis}.py specs/evidence/education-20261212/EDU-01/mysql_probe_03.py && uv run --no-sync ruff format --check apps/api/src/push_kids/material_analysis/{__init__,models,evidence,service,queries,edits,router,cancellation,access,nodes,execution,books}.py apps/api/src/push_kids/agent_processing/question_{validation,extraction}.py tests/{unit/test_question_segmentation,integration/test_material_analysis}.py specs/evidence/education-20261212/EDU-01/mysql_probe_03.py && uv run --no-sync mypy --follow-imports=silent apps/api/src/push_kids/material_analysis/{__init__,models,evidence,service,queries,edits,router,cancellation,access,nodes,execution,books}.py apps/api/src/push_kids/agent_processing/question_{validation,extraction}.py && uv run --no-sync python tools/check_architecture.py
uv run --no-sync mypy --follow-imports=silent apps/api/src/push_kids/material_analysis/{__init__,models,evidence,service,queries,edits,router,cancellation,access,nodes,execution,books}.py apps/api/src/push_kids/agent_processing/question_{validation,extraction}.py apps/api/src/push_kids/agent_processing/worker.py
shasum -a 256 -c specs/evidence/education-20261212/EDU-00/FROZEN-02.sha256
shasum -a 256 -c specs/evidence/education-20261212/EDU-00/FROZEN-03.sha256
shasum -a 256 -c specs/evidence/education-20261212/EDU-01/implementation-03c.sha256
shasum -a 256 -c specs/evidence/education-20261212/EDU-01/dependencies-03d.sha256
```

- [MySQL 探针](mysql_probe_03.py) exit 0。仅拉起已有镜像，随机本地回环端口、临时数据盘和临时认证，不读取项目连接、不拉镜像。只在该临时库建立七表及依赖。两线程争用相同取消版本、同片领取分别得到一次 written 和一次 stale。成功重放不重复入库，大小写不一致的批次查无结果。20 题 EXPLAIN 为 ref / uq_edu_questions_order / 20 / Using where, Using index。含一对父子题，已冻结子档案在临时事务清理后 0 行，回滚 20 行，再清理提交为 0 行。仅该次新建容器在 finally 移除。
- Ruff 检查、格式检查均 exit 0，17 文件。mypy --follow-imports=silent 分别检查 14 个本域模块及包含旧 worker 的 15 模块，exit 0。架构检查 exit 0，5 规则、297 模块，runtime/lazy DAG。git diff --check 定向 exit 0，仅覆盖已跟踪项，未跟踪文件用清单、Ruff 和链接核对。未宣称全仓库静态通过。

## Coding slice 和首败

1. [旧行为 Baseline](EVD-EDU-01-BASELINE-01.md)沿用原版，不重复执行或升级结论。后端 239+4 通过，前端 45/49，首轮 4 项旧 UI 差异仍留原证据。它们不证明新行为。
2. **目标分片 Red，result failed**。运行 `uv run --no-sync pytest -q -p no:cacheprovider tests/unit/test_question_segmentation.py`，exit 1，2 failed / 1 passed。首个可运行 20 目标实现把第 5 个同片原子目标留在首片，且第 401 项未拒绝。question_extraction.py SHA-256 `e6e8d0e67f5823e4ee3e387f6a9f42f2dd061eeeeb05d3517b96c80b78dd3ea8`，测试 `8329bd5bbee2e0542c15afee3d26e775088ceef345ed02b3e1bf09585a46441e`。加 4/400 检查后同命令 exit 0，3 passed，实现 `7fdc145d8c2ec9b324d9d15c2b911a7b411998d9d14aeaa7e09f98e48ab43f2a`。扩展至 12 项时 11 passed / 1 failed，第 101 题在返回续取点前先被 DTO 拒绝。改为超限先返回上一个成功题序与来源，同命令 12 passed。增补拆并和空答，最终 14 项单元通过。
3. **持久化和 03 增量**。首次 `uv run --no-sync pytest -q -p no:cacheprovider tests/integration/test_material_analysis.py -x --tb=short` 为 7 passed。添加时钟的查询首跑缺列，属于结构缺项，不计行为 Red。新增列、取消时钟写和视图测试后通过。装配测试首次在 TestClient 启动后才安装异常处理器，旧能力分支抛 _Failure 而非 HTTP 响应。改成先装配再启动测试客户端，原 409 断言和取消重放通过。
4. **构建与环境**。初期 mypy 69 项失败，主要为 mapped_column 与当前 SQLAlchemy 插件生成构造签名不匹配，另有空集合和 Row 转换。改用项目 Column 与显式空值，替换前后初始七表 MySQL DDL 摘要相同 `6e45e454f024136c282703c40e9454c9eab0b074bba95b65216cfbfb2d8fb5cd`，此后另加获批 03 时钟列。期间 BatchSnapshot 漏导入、Exists 导入位置不正确各影响过收集，已分别补齐并复测。最后旧 worker 列的 5 个可空类型错误由 SQLColumnExpression[str | None] 修复，未改变 SQL。Ruff 首查 E741、导入、探针 B007/E501 等已修复。MySQL 首次探针泛选并行元数据，引入缺少其上游依赖的 edu_definition_map，exit 1 / FK 1215。改为明确七表与所需依赖，实际 MySQL 验证通过，不把环境错误记作产品 Red。
5. **跨域滚动验证**。初跑 `uv run --no-sync pytest -q -p no:cacheprovider tests/integration/test_education_mistakes.py tests/integration/test_education_end_to_end.py::test_education_http_contract_and_cancellation tests/integration/test_education_confirmation.py::test_learning_router_start_and_upload_are_atomic tests/integration/test_education_confirmation.py::test_aggregate_source_edges_and_draft_clock tests/integration/test_education_confirmation.py::test_confirm_one_new_definition_links_exact_occurrence_and_receipt --tb=short` exit 1，26 passed / 1 failed。路由全集缺 04 readOccurrenceSources。04 补齐后原命令 exit 0，27 passed。加入旧 worker 和媒体排除后 `uv run --no-sync pytest -q -p no:cacheprovider tests/integration/test_education_mistakes.py tests/integration/test_education_end_to_end.py::test_legacy_media_cleanup_does_not_remove_education_sources tests/integration/test_education_end_to_end.py::test_legacy_worker_leaves_education_lease_unchanged tests/integration/test_education_confirmation.py::test_learning_router_start_and_upload_are_atomic tests/integration/test_education_confirmation.py::test_aggregate_source_edges_and_draft_clock tests/integration/test_education_confirmation.py::test_confirm_one_new_definition_links_exact_occurrence_and_receipt --tb=short` exit 0，28 passed。随后 05 新增原题重试回归，最终跨域命令首次 exit 1，32 passed / 1 failed，旧题复用未进入 processing。新增 resume_analysis，05 在已领取有效作业后显式调用；旧提案版本拒绝、原题恢复、不重复扣 locate 及跨域命令分别复验通过。
6. 中间 [03](implementation-03.sha256)、[03b](implementation-03b.sha256) 与 [早期依赖](dependencies-03.sha256)、[后续依赖](dependencies-03b.sha256)、[重试开发中](dependencies-03c.sha256) 为历史摘要，部分检查因并行修改不匹配，记 stale，不替代顶部复验清单。未被单独固定 SHA 的探索性首跑仅留诊断，不作为验收依据。

## TP、未覆盖范围及交接

| TP | 本轮实际观察 | 保留事项 |
| --- | --- | --- |
| 01-TP-01 | 真实 SQL 存两张匿名合成图片，第一页三科、另一页重号，核逻辑键、页源、题级原答和历史归属 | 提供方真实识图质量 NOT_RUN |
| 01-TP-02 | 跨页/跨片父题只共享题干和图示，排除其他原答。镜像、旋转、裁剪、旧 xywh 与原图定位测试通过 | 原生两视口、真实授权预览、设备几何由 07/08/10 验证 |
| 01-TP-03 | 遮挡、缺料、无学习目标与可读邻题分离，重试只处理已核范围，失败回滚，空答与不确定分开 | 真实模型分布及超时恢复 NOT_RUN |
| 01-TP-04 | 9 图、20/21、100/101、父题 20/21、小片 4/5、聚合前 400/401、预算拒绝及保留续取边界 | 10 汇总执行全链字节、计费和规模压力，不用 20 行解释计划替代 |
| 01-TP-05 | SQLite 授权、版本、过期/接管、幂等与错误回滚、收据窄读、教材绑定、跨户跨档清理。MySQL 并发、重放及父子回滚见上 | MySQL 全迁移、同库混合正式结果和实际作业收尾归 10 |
| 01-TP-06 | 历史 Baseline 与新旧 worker/媒体隔离测试，原手工和裁剪路径未改 | 前端旧差异、全套兼容和原生 NOT_RUN，移交主会话 |
| 01-TP-07 | 只沿用首轮文件清点 | 66 图、PDF、人工独立金标及三轮评测 NOT_RUN。没有外发、付费或调整阈值 |

[接线、锁序、调用方和公共正文交接](handoff-03.md)。未修改共享 DTO、正式 pipeline、旧 worker、注册、迁移、其他领域或前端。FEAT-001/016/017、行为目录、架构、API 和发布文档由协调方按真实开关和完整差异合并。现有生产描述继续适用于旧入口，无 UI 或部署变更。独立实施评审、满量规模、默认开关、错题本地私图通道、受控真实素材与云交付均未在本轮完成。Spec 保持 active / APPROVED，未提交 Git、上传、发布或处理真实删除。
