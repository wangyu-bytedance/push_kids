# 数据库启动与读取快照 · EDU-10 修正 06

2026-12-13 · [EDU-10-SPEC-03](../../../active/EDU-10-MIGRATION-INTEGRATION-ROLLOUT.md) · 基线 25412ff2605562e52ea65b0aff6e299669c12f8b。原[独立首轮](../REVIEW-EDU-10-BACKEND-R1.md) BLOCK，属于原 TP-01、02、03、06 的局部复验。[问题](../../../../docs/quality/issues/ISS-20261213-EDUCATION-SCHEMA-AND-SNAPSHOT.md)仍开放，待独立复评。已在本机仓外保全 [05c](REVIEW-05c.sha256) 84/84，清单摘要 171fc6f49d351f5fba18cb1399f3ad9130eab4f2227fce2532a807504fed5ef8。原联调与包体记录只覆盖当时版本。

## 四项修正

1. EDU10-R1-01。数据库先关闭就绪标记。已登记版本的 SQLite 在任何修补或建表前校验结构，仅接受完整当前版，成功直接返回。无版本且有扩展痕迹也先核验。全新库和未扩展旧本地库保留原初始化路径。MySQL 经显式迁移与原云结构校验，保留精确 0035 旧操作兼容。真实迁至 0037 的文件库放入新旧两批，旧 worker 先取得旧批，再无可领任务。删除 edu_inputs 后换新应用启动失败，表仍缺，新批仍 queued。不会把新批当成旧批处理。未改 0036/0037 或启动生产作业。
2. EDU10-R1-02。校验列集合、可空性、方言类型、主键、唯一列组合、必需索引顺序和唯一性、前缀及 SQLite 部分索引、表达式、方向与排序规则，保留既有外键、取消版本检查。SQLite 另测漏响应片表、revision TEXT、额外唯一、部分/唯一/降序替换索引及错主键；拒绝前监听 SQL，无修复写入。MySQL 实际更改 revision 类型、追加唯一约束及替换短前缀均拒就绪。未声称可验证任意数据库约束或内容损坏。
3. EDU10-R1-03。仅 readBatch 的两版 HTTP 读取在请求身份查询之前建立数据库快照。SQLite 物理连接无事务才显式 BEGIN，MySQL 使用 REPEATABLE READ。保持会话原关闭路径，无路由自提交。SQLite 文件 WAL 和隔离 MySQL 分别在输入读取后、计数前用另一连接完成真实 POST confirm 或 cancel。两版 GET 逐字段等于先前完整结果，再读得到 committed 且余量 0，或取消后 404。未改其他命令、错题撤回或登记的事务语义。
4. EDU10-R1-04。Spec §12 改为计划期说明，§16 标明执行、失败和复评状态。同步现行架构、学习与错题 Feature、行为、UI-001/019 和问题索引。评测用例由主会话在原件保全后修正，见[固定分组与费用证据](EVALUATION-GROUPS-06.md)。离线工具未把 attempts 当作已证实的模型调用次数。

## 复现与执行结果

初轮在修复前执行下列命令，9 failed、25 deselected、15 warnings，8.85s。八种缺表和结构损坏未报错，另一个读批次用例在旧 ready 下读到新余量 0。修正后同一组 9 passed、25 deselected、15 warnings，10.83s。随后重启用例改用真实迁移与第二个应用，竞争扩为两个协商版本和两个写动作，增补 MySQL 方言测试。

```bash
.venv/bin/python -B -m pytest tests/integration/test_education_migration.py tests/integration/test_education_end_to_end.py -q -k 'versioned_education_drift or missing_education_input or read_batch_cannot' --tb=short
```

- 首次隔离联测及诊断均在 edu_directories 列核验失败。按冻结 0036 核对，进度域十处摘要采用表默认 CHAR(64)，ORM 在 MySQL 指定 ascii_bin；操作键 VARCHAR(100) 保留明确字符集。以迁移定义核这些差异，布尔与整数按 MySQL 5.7 反射的显示宽度核对。第二次隔离退出 0，摘要过滤未捕获长耗时行，不引用此次计数。
- 静态首轮发现 Inspector.bind 可能是引擎、索引列可空类型不齐；其后发现 SQLite 驱动连接类型可空。校验连接类型并修正注解后执行 `.venv/bin/mypy apps/api/src/push_kids/platform/database.py apps/api/src/push_kids/bootstrap/education.py` 通过 2 文件。对下列四文件执行 `.venv/bin/ruff check` 和 `.venv/bin/ruff format --check` 均通过。`.venv/bin/python -B tools/check_architecture.py` 通过 5 策略、299 模块。
- 最终依[隔离回放](REPLAY-01.md) B 的本地固定镜像及临时目录流程，只运行下列四文件组合。测试自带 SQLite 和 MySQL 两种参数。临时实例 5.7.44，端口限本机，凭据仅进程内，临时目录和数据库随实例清除。最终退出 0，**64 passed、1 skipped、21 warnings，75.84s**，实例已核回收。[62 项运行输入](PRE-R2-06.sha256)前后全部一致。唯一条件跳过为 MySQL 方言专用漂移测试在 SQLite 参数下的分支。未运行全仓测试或外部调用。

```bash
# 在 REPLAY-01 B 的临时环境中以仓库绝对路径调用，不把连接字符串写入代码或日志。
.venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=short -x \
  tests/integration/test_schema_readiness_mysql.py tests/integration/test_education_migration.py \
  tests/integration/test_education_end_to_end.py tests/integration/test_education_operations.py
# Ruff 四文件
.venv/bin/ruff check apps/api/src/push_kids/platform/database.py apps/api/src/push_kids/bootstrap/education.py tests/integration/test_education_migration.py tests/integration/test_education_end_to_end.py
.venv/bin/ruff format --check apps/api/src/push_kids/platform/database.py apps/api/src/push_kids/bootstrap/education.py tests/integration/test_education_migration.py tests/integration/test_education_end_to_end.py
```

[01 局部批准](../REVIEW-EDU-01-IMPLEMENTATION-R3.md)仅覆盖 07 实施版。生成跨重启、判题及参考解释、真实教材与模型、原生六主题、真机、回滚演练和发布均不能从上述结果推得。[07 首轮](../REVIEW-EDU-07-IMPLEMENTATION-R1.md)与[08 复评](../REVIEW-EDU-08-IMPLEMENTATION-R2.md)有未决项。[源码包实测](fec-source-01/MEASURE-01.md)的 HOST-04 / FIX-06 超 39,174 B。现行上限和发布门禁未变。Spec 保持 APPROVED / active，未部署或上传。
