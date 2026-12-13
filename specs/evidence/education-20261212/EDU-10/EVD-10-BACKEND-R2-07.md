# EDU-10 后端第二轮修正与复核 07

2026-12-13 · 基线 25412ff2 · EDU-10-SPEC-03，APPROVED / active / NOT_DELIVERED。[第二轮报告](../REVIEW-EDU-10-BACKEND-R2.md)确认首轮四项修复，结论 BLOCK。以下为本地修正与定向验证，待主会话安排独立复评。[06 原件清单](REVIEW-06.sha256) 95 项及 05c 的 84 项已在本机仓外按原目录保全，另保留修订前的 [Spec](reviewed-06/EDU-10-MIGRATION-INTEGRATION-ROLLOUT.md.txt) 和 [合成材料提案](reviewed-06/TP-PLAN-01.md.txt)。

## 修正边界

[前提复核](PREMISES-10-R2-07.md)记录原实现的会话交错、默认值漂移与使用点。权限、迁移 0036/0037、路由、模型调用和正式写入条件均未改变。

- EDU10-R2-01。库实例串行校验。初次验证成功前无业务代际，只有已核旧版 0035 允许走旧分支。同版本复核期间保留原代际，成功沿用，失败撤销。后续完整核验成功仅新会话可用，不允许同进程切换版本。仅当前 sessionmaker 上的会话开始事务、执行、刷新写入和提交时检查原代际。旧 worker 清理过期提交媒体和授权清理 worker 删除提交媒体前逐项复核，包含云路径。无全局监听，无足迹资源策略变更。外部存储已接受的删除无法靠数据库回滚，检查限定在原调用之前。未接真实外部存储。
- EDU10-R2-02。对 33 个教育表和错题输入兼容列核实数据库反射的物理默认值。除冻结取消时钟为 0 外，要求无默认值或可空列的 SQL NULL，拒绝字符串 'NULL'、空串、'edu.2'、不合规数字与计算列。ORM FetchedValue 不用作校验证据。旧 POST 及同键重放须均返回 201、相同 ID、唯一一行且版本为空。
- 三项既有维护命令在首次业务会话前显式调用 create_schema(verify_only=True)。MySQL 沿用 verify_cloud_schema，SQLite 只打开已存在的普通文件并检查结构，不创建文件、父目录或修表，不猜测未识别结构。预检阶段不写入，后续仍遵循各自原命令授权。三处 MySQL 测试在已迁隔离库直接构造业务会话前调用同一真实检查。未伪造就绪值，未执行真实维护。

## 实际验证

1. 在 [06](REVIEW-06.sha256) 对应的旧运行逻辑上加入复核用例，9 failed、2 passed、50 deselected。含旧 worker 消费新任务和对模拟 education 页发出删除。修正后 11 passed、50 deselected。首轮新增的双库组合 82 passed、2 skipped、21 warnings，88.34 秒，[67 项](PRE-R3-07a.sha256)前后同版。
2. 补维护工具启动的独立反例，旧实现 6 failed，修正后 6 passed、29 deselected。用虚构临时库及命令替身验证三入口的真实预检顺序、仅 PRAGMA/SELECT、缺表后拒绝调用业务且不复建表，另核缺文件、缺目录和空文件。没有读取真实业务配置。
3. 复用[隔离回放 B](REPLAY-01.md)的本机固定镜像，临时实例 5.7.44，仅本机随机端口，随机凭据在进程内，测试库随实例清除。四文件包含 SQLite 和 MySQL 两组参数。[70 项输入](PRE-R3-07b.sha256)前后核符，**88 passed、2 skipped、21 warnings，87.88 秒**。两处跳过是方言和版本切换测试的 SQLite 参数，MySQL 分支实际执行。

4. 另以同镜像在独立空库执行 Alembic upgrade head 后，联跑 test_staged_mysql.py、test_mysql_runtime.py 及 test_supersession_mysql.py::test_real_mysql_version。首次 10 passed 后一项失败即停，第二次 11 passed、7 failed，均因隔离脚本强制设置测试提供方与用例内 cloud 配置冲突，在 providers.py 构造前拒绝。去掉脚本强制值，保留合成配置和测试替身，进程限制 socket 为回环地址。未改产品准入逻辑。最终 18 passed、1 warning，37.86 秒，全部三次实例均已核销。
5. 07b 后追加 SQLite 首次未核或失效后健康状态反例。原先 check_ready 仅凭 SELECT 1 成功会报告可用，即使同一库的业务会话已拒绝。两项都得到 DID NOT RAISE，2 failed、33 deselected。07c 仅在 SQLite 探活前核原代际并补这两项测试，MySQL 在探活后仍执行原显式结构校验。[07c 输入](PRE-R3-07c.sha256)与 07b 的两个文件差异已分开保留。
6. 07b 静态检查中，Ruff 和格式 11 文件通过，架构 5 项策略、299 模块通过。mypy 首次六文件组合发现三处新增反射列注解错误，改用 ReflectedColumn 后已消除。相同组合仍有四项旧错误，位于 repair_historical_knowledge.py 第 262、263、265、266 行，旧标识与名称可空。对 HEAD 原件 7ed6bb29 使用 --shadow-file 与当前六文件组合分别执行，均为相同四项。该脚本单独运行 mypy 通过，另五文件组合通过。未改动原业务类型或忽略错误。
7. 07c SQLite 扩面 95 passed、23 skipped、3 failed、74 warnings，91.37 秒，74 项前后一致。上面两项探活反例通过。失败点为 test_weekday_time_slots_migration.py 中的 test_local_schema_upgrade_backfills_existing_activity_slots，以及 test_canonical_knowledge_migration.py 中的 test_old_local_database_upgrades_identity_once 和 test_original_sqlite_upgrade_preserves_triggers_foreign_keys_and_history[True]。三者分别从 Alembic 0009、0031、0031 启动旧 SQLite，原用例期望自动升级。06 已对非目标版本拒绝启动。原三项失败保留，不将 07b 双库计数外推到这些路径。
8. 07d 在两个合成夹具中分别验证有版本标记与未版本化的旧库，原显式迁移分支保留。有版本的 0009 和 0031 在首次启动拒绝后全库字节不变，显式升级到 0010 或 0032 再到 head，重复启动两次仍保留活动时段、历史知识身份、额外触发器及外键。另一组用独立临时文件构造未版本化旧库，保留原自动升级两次及历史断言。未改生产或任一迁移。合计 7 passed、5 deselected、57 warnings，6.70 秒。仅两个测试文件相较 07c 变化，旧件按原摘要保全。[末版输入](PRE-R3-07d.sha256) 74 项。Ruff 与格式 13 文件通过，架构复核 5 项策略、299 模块通过。扩面组合和双库未以 07d 全量重跑。

## 命令及限制

下列命令中的 MySQL 文件仅在隔离实例上执行，调用进程提供临时测试库变量，禁止使用历史库或生产配置。受控测试使用合成材料和替身。以下工具文件只参与静态检查或替身测试。

```bash
.venv/bin/python -B -m pytest -q -p no:cacheprovider --tb=short tests/integration/test_education_migration.py tests/integration/test_education_end_to_end.py -k 'schema_recheck and not mysql57'
.venv/bin/python -B -m pytest -q --tb=short -p no:cacheprovider tests/integration/test_education_migration.py -k 'preflight'
.venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=short -x -rs tests/integration/test_{schema_readiness_mysql,education_migration,education_end_to_end,education_operations}.py
.venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=short -rfEs tests/integration/test_{staged_mysql,mysql_runtime}.py tests/integration/test_supersession_mysql.py::test_real_mysql_version
.venv/bin/python -B -m pytest -q --tb=short -p no:cacheprovider tests/integration/test_education_migration.py -k 'schema_recheck_first_verification or schema_recheck_rejects_other'
.venv/bin/python -B -m pytest -q -p no:cacheprovider --tb=short tests/contract/test_worker_readiness.py tests/integration/test_{data_deletion,weekday_time_slots_migration,canonical_knowledge_migration,mistake_notebook,education_end_to_end,education_migration,education_operations}.py
.venv/bin/python -B -m pytest -q -p no:cacheprovider --tb=short tests/integration/test_{weekday_time_slots_migration,canonical_knowledge_migration}.py -k 'local_schema_upgrade_backfills or old_local_database_upgrades or original_sqlite_upgrade'
.venv/bin/mypy apps/api/src/push_kids/platform/database.py apps/api/src/push_kids/agent_processing/worker.py apps/api/src/push_kids/data_management/worker.py tools/repair_empty_analysis_proposals.py tools/repair_historical_knowledge.py tools/rebuild_historical_review_materials.py
.venv/bin/ruff check apps/api/src/push_kids/platform/database.py apps/api/src/push_kids/agent_processing/worker.py apps/api/src/push_kids/data_management/worker.py tests/integration/test_education_migration.py tests/integration/test_education_end_to_end.py tests/integration/test_{staged_mysql,mysql_runtime,supersession_mysql}.py tools/repair_empty_analysis_proposals.py tools/repair_historical_knowledge.py tools/rebuild_historical_review_materials.py
.venv/bin/ruff format --check apps/api/src/push_kids/platform/database.py apps/api/src/push_kids/agent_processing/worker.py apps/api/src/push_kids/data_management/worker.py tests/integration/test_education_migration.py tests/integration/test_education_end_to_end.py tests/integration/test_{staged_mysql,mysql_runtime,supersession_mysql}.py tools/repair_empty_analysis_proposals.py tools/repair_historical_knowledge.py tools/rebuild_historical_review_materials.py
.venv/bin/python -B tools/check_architecture.py
```

未执行全仓测试、生产迁移、真实模型或真实图片分析、外部存储删除、原生验收及云端交付。目标生成重启恢复、已知 ID 的正文授权、错题撤回并发重放和 AI 参考字段仍有独立工作。新功能默认关闭。该份证据仅覆盖 10 后端局部，不能替代[小程序包评审](../REVIEW-EDU-PACKAGE-DESIGN-R1.md)或批准新协议。
