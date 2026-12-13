# EDU-10 后端独立实施评审 R1

**4 个已确认问题，BLOCK。** 1 BLOCKER，2 MAJOR，1 MINOR。对已复现的 SQLite 路径有较高信心，MySQL 及完整部署路径待验。

2026-12-13，独立只读评审人 `/root/education_10_backend_review`，主会话记录。按 REVIEW-20261028-01 执行 R3 风险第一轮。核对 EDU-10-SPEC-03、ADR-EDU-10-01、EDU-CONTRACTS-02/03、EXEC、FEAT-001/006/014/016/017、行为目录、架构、部署、兼容与恢复 ISS 及核心回归。

## 固定版本

基线 `25412ff2605562e52ea65b0aff6e299669c12f8b`，含未跟踪件的 [05c 快照](EDU-10/REVIEW-05c.sha256) `171fc6f49d351f5fba18cb1399f3ad9130eab4f2227fce2532a807504fed5ef8` 核对 84/84。[依赖清单](EDU-10/DEPENDENCIES-05c.sha256) 59/61，按 [01 第七版](EDU-01/implementation-07.sha256) 24/24 重绑 material_analysis/execution.py 和 test_material_analysis.py，保持原序、双空格和 LF，得 `f3c82508e14f40b8d4f058a9f2e12b2518db8f8a82488651c13c4775a9edddd1` 61/61。评审清单先行，依赖覆盖同名项后共 128/128。

## 缺陷与复验要求

| 编号 | 位置与独立复现 | 修正要求 |
| --- | --- | --- |
| EDU10-R1-01 BLOCKER | platform/database.py 181–197、306–307 和 agent_processing/worker.py 267–283。隔离 SQLite 实际迁至 0037，使用 _mixed_queue 产生新旧各一批。旧 worker 依次返回 True、False。模拟丢失 edu_inputs 再启动，自动建表补出空表并宣告 ready。旧 worker 再返回 True，误将新版 queued 作业写成 failed。夹具 attempts=3，无外呼。 | 版本化库在任何自动建表前核对原结构。缺 edu_inputs 或 edu_operation_parts 拒绝启动，不能补表放行或让旧 worker 消费新版作业。覆盖新库和旧库兼容。 |
| EDU10-R1-02 MAJOR | platform/database.py 48–118。edu_operations.revision 改同非空 TEXT 仍 ready。真实 HTTP 确认和重放先后返回 409 stale_revision、selection_conflict，根停在 processing，版本为文本 2。额外 UNIQUE(family_id,child_id) 也被接受。 | 按方言验证实际列类型、主键、影响行为的唯一约束与索引属性。兼测无漂移的真实登记和回放。 |
| EDU10-R1-03 MAJOR | bootstrap/education.py 194–207、material_analysis/service.py 481–545 和 560–573、learning/education_service.py 276–300。SQLite WAL 双连接在 GET 已读输入版本、尚未计数成员时并发 POST 确认。状态、余量、取消版从 ready/1/0 变为 committed/0/2，GET 却返回 200 ready/0/0。驱动 in_transaction 为 False。过期写仍被 CAS 拒绝。 | 合同 §8 要求同版视图。鉴权及首读前建立一致快照，或完整核验版本变化。两版能力均验证确认、取消竞争。 |
| EDU10-R1-04 MINOR | EDU-10 Spec §12.1 第 259 行称新增测试文件尚不存在，与现有文件、§16 和实跑相冲突。 | 保留原计划时间，列出实际执行和未验范围。 |

## 文件归属与实测范围

后端 16 文件有对应职责。迁移注册、0036、0037 归 migrations。就绪和密钥归 platform，受限登记归 persistence，签名、装配、工厂和目标计划归 bootstrap。旧任务隔离、清理、双身份兼容分别归 agent_processing、data_management、planning。三个集成测试文件分别覆盖迁移、登记和实际 HTTP。未发现可安全整删的文件。

评审人在本地 SQLite 测试配置下关闭 worker、通知和真实模型，移除 MySQL 测试连接并禁写字节码，执行下列命令，23 passed、13 deselected、5 warnings。另执行七个临时 SQLite 实证。定向正反例覆盖关闭能力、过期取消、跨户拒绝、收据、签名、目标前缀拒绝和清理回滚。

```bash
.venv/bin/python -m pytest -q -p no:cacheprovider --tb=short tests/integration/test_education_{migration,operations,end_to_end}.py -k 'not mysql57 and not evaluation and not receipt_plans'
```

未复跑 MySQL、规模计划和完整静态套件。本轮未审前端、离线评测器、恢复草案及真实供应商。10 修正后须独立复评。Spec 留 active，默认关闭，未交付。
