# EDU-10 后端独立复评 R2/3

2026-12-13，BLOCK。独立只读评审 education_10_backend_review，主会话整理。按 REVIEW-20261028-01、EDU-10-SPEC-03、冻结合同 02/03 和 ADR-EDU-10-01 做 R3 深度核对。基线 25412ff2605562e52ea65b0aff6e299669c12f8b，加 [06 清单](EDU-10/REVIEW-06.sha256) 165a8a23，初验 95/95。PRE-R2-06 初验 60/62，确认和错题测试已有变化。结束为 94/95、59/62，另有 10 Spec 和 04 服务变化。10 已保全旧版。受审 database.py dfab708b、bootstrap/education.py bb80536e 稳定。

## 结论与复验条件

[首轮](REVIEW-EDU-10-BACKEND-R1.md)四项原反例均修复。版本库不再自动补残表，类型、唯一性、主键和索引漂移会被拒绝，批次确认和取消读取一致，原计划与执行说明已分离。数据库和装配两处变更、两份集成测试和对应 Spec 修正各有必要，未发现可删除文件。两个新增问题均已复现，置信度高。

1. **EDU10-R2-01 BLOCKER**。bootstrap/app.py 367–371 反复运行就绪检查。platform/database.py 398–604 检查前将工厂标志改为 False。worker.py 275–277 和 702–708 据此按旧库处理。隔离健康 SQLite 在复验首条查询交错运行真实 worker，新队列作业被领后失败，模拟存储收到删除调用，媒体标记 deleted。最终 True 不能修复检查中创建的会话。只允许已核 0035 使用旧模式。补首次未核、重检中、失败、恢复、旧会话沿用、领取、清理、外删前与旧写隔离。禁热切换版本。
2. **EDU10-R2-02 MAJOR**。database.py 120–132 未核 mistake_inputs.contract_version 默认值。0037 SQLite 旧草稿正常 201，同类型可空列仅改为默认 edu.2，重启通过，旧 POST 与重放均 409，库内却已有 uploading 草稿。models.py 168 的 FetchedValue 使原 INSERT 省略该列。双库须拒绝非空默认值，并验证合法无默认及等价 SQL NULL、旧草稿和原键重放。

## 证据

隔离 SQLite、测试供应商、关闭通知和后台任务。独立运行以下命令 15 passed、30 deselected。依赖变化后改用 read_batch_cannot and not mysql57 复验 4 passed，该轮两份消费者测试前后 b7729d14、eeaea4d4 不变。

~~~sh
.venv/bin/python -B -m pytest -p no:cacheprovider tests/integration/test_education_migration.py tests/integration/test_education_end_to_end.py -q -k '(versioned_education_drift or missing_education_input or read_batch_cannot or legacy_media_cleanup or legacy_worker_leaves or drifted_clock) and not mysql57' --tb=short
~~~

另有两个独立内存反例，[实现方前提复核](EDU-10/PREMISES-10-R2-07.md)可复查标志与默认值。云路径只读核过，独立评审未跑 MySQL、真实媒体或部署。保留 [ISS](../../../docs/quality/issues/ISS-20261213-EDUCATION-SCHEMA-AND-SNAPSHOT.md) 和 active 状态。下一轮限定两项及同机制回归。用量不可见，收益 NOT_MEASURED。
