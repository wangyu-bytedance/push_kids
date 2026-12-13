# EDU-04 正式确认与恢复的独立首轮修复证据

2026-12-13 · [EDU-04-SPEC-02](../../../active/EDU-04-AGGREGATION-AND-CONFIRMATION.md) · [首轮独立报告](../REVIEW-EDU-04-IMPLEMENTATION-R1.md) BLOCK，增量复评 NOT_RUN。[前一轮证据](EVD-05.md)与原固定快照保留。合成 SQLite 结果 PARTIAL，69 passed、1 failed。未签发归档例外凭据。

## 核验版本

- 基线 25412ff2605562e52ea65b0aff6e299669c12f8b。按原 §9 增量仅 learning/education_intake.py、education_service.py、resolutions.py、tests/integration/test_education_confirmation.py、具名 Spec。其余 14 项相同，原 11 tracked、8 untracked。没有修改其他 owner 文件。
- [工作树 19 项](snapshot-06.sha256) SHA-256 44b23f07087a3ee1cc25f945169c4ad577e25be86d7a7dcf283e7f1e2eb57eaa。[逐字节留存 19 项](preserved-06.sha256) SHA-256 58aa6ebd9c8e793971d49c0c8524e70a27684bbda468b8cffb3e13ec14535d4c，存放在 reviewed-06/。[关键依赖 15 项](dependencies-06.sha256) SHA-256 3e3d66c3f949b06bce50ac9606a3dc23927053daee0d6cd2abade6f19ba46efb，最终定向测试前生成，结束后核对 15/15，包括 02、03 实现及 03 合成材料。该清单仅记录当时共享依赖，不冻结其他 owner 的后续工作。

## 已批范围实测

- EDU04-R1-01、TP-01/04/05。继承 05 的全序、输入、计量和租约证明，另实测 03 已登记 21 或 123 个目标但传入 20 或 100 个，均在聚合前拦截，不建聚合、明细、正式发生或复习。测试为集合上限和尾片缺失合成反例，不代表 123 个真实教学任务或完整生成器。真实宿主全计划核验归 10。
- EDU04-R1-02、TP-01..04/07。真实二批私有复用不依赖构造 existing_equivalent。不同合法目标键曾导致教材聚合候选消失。新投影仅对无歧义的私有待确认，或已给单一等价候选且 canonical_id 与权威定义一致的成员生效。逐个重核任务和图文、作用域及唯一已确认映射后，从各成员绑定生成聚合菜单，明细保留原来源和覆盖资格。教材双键反例采用合成已核教材候选，不能作线上教材证明。
- 04 prepare_member 同一次调用传 source_id → (question_id, quote) 全映射给 02 和 03。拒绝遗漏同题 instruction、stem、parent_edit 及适用图示，图示须确有登记图示角色，成员来源经 01 在锁内确认物理题和归属。真实正式命令中，同源有序两行与单独任务依据可保存，来源页回读两条。只给题名却提报正文、错引任务源、倒序、杜撰尾行和漏掉同题否定说明均拒绝，定义映射、学习记录、发生、正式提交收据和复习各为零。中断时的幂等登记不等于正式提交。这里使用合成文本和 01 已核题源，未测试真实像素或模型。
- EDU04-R1-03、TP-05。21 个独立合成汉字，首片真实保存 20 个，第二片故障，C01 四版取消后首 20 行原样保留、原发生来源可读、仅末项 rejected/parent_decision。原人收据 cancelled 且 remaining=0，1 条科目记录、20 个发生、20 条复习。05 的双家长拒绝越权和原人恢复仍在本轮覆盖。
- EDU04-R1-04、TP-03..05。照片首次冻结修复沿用原 BHV-025。原成员、归属、批次检查后先处理同键重放。仅首次 finalize 且在读取媒体快照前再次调用 authorize(write=True, existing_learning=False)，持同一事务的家庭和孩子锁，以 WHERE S、active、非 deleting 的 SELECT family_id,id FOR UPDATE 核对实际返回值，不依赖 ORM 缓存。归档先提交时原上传意图仍 uploading，首次和重试不读图、无冻结页、无作业、无成功操作；首次冻结先提交则归档后可同键重放，另一键拒绝。另注入快照回调和实际入队 flush 后异常，确认回滚后归档重试不可继承。此处为 SQLite 顺序合成认领元数据，不是双库锁竞争证明。未修改 02 写例外。
- EDU04-R1-05、TP-05。两条独立 SQLite WAL 连接实测预览与拆分交错、收据页与 cancel_remaining 交错，旧事务读取完整旧页和旧明细，换事务后得到一致新页。另有游标失效和同键重放回归。并发合并、全路径 MySQL 隔离待联验。

## 命令、失败与复核

```bash
nice -n 15 .venv/bin/python -m pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider -k first_photo_freeze
nice -n 15 .venv/bin/python -m pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider -k equivalent_verified_members
nice -n 15 .venv/bin/python -m pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider -k poem_formal_save
nice -n 15 .venv/bin/python -m pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider -k four_clock_cancel
nice -n 15 .venv/bin/python -m pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider -k 'first_photo_freeze or four_clock_cancel or missing_registered or concurrent_split or (poem_formal_save and not authentic)'
.venv/bin/ruff check --select I --fix apps/api/src/push_kids/learning/education_intake.py apps/api/src/push_kids/learning/resolutions.py apps/api/src/push_kids/learning/education_service.py tests/integration/test_education_confirmation.py && .venv/bin/ruff format apps/api/src/push_kids/learning/education_intake.py apps/api/src/push_kids/learning/resolutions.py tests/integration/test_education_confirmation.py apps/api/src/push_kids/learning/education_service.py && .venv/bin/ruff check apps/api/src/push_kids/knowledge/{identity,identity_models,observed_points,batch_aggregation,observed_queries,canonical_cleanup,catalog_repository}.py apps/api/src/push_kids/learning/{service,edit_drafts,commit,save_results,resolutions,education_models,education_service,education_router,education_intake,backfill_commands}.py tests/integration/test_education_confirmation.py && .venv/bin/ruff format --check apps/api/src/push_kids/knowledge/{identity,identity_models,observed_points,batch_aggregation,observed_queries,canonical_cleanup,catalog_repository}.py apps/api/src/push_kids/learning/{service,edit_drafts,commit,save_results,resolutions,education_models,education_service,education_router,education_intake,backfill_commands}.py tests/integration/test_education_confirmation.py && git diff --check -- apps/api/src/push_kids/knowledge/{identity,identity_models,observed_points,batch_aggregation,observed_queries,canonical_cleanup,catalog_repository}.py apps/api/src/push_kids/learning/{service,edit_drafts,commit,save_results,resolutions,education_models,education_service,education_router,education_intake,backfill_commands}.py tests/integration/test_education_confirmation.py specs/active/EDU-04-AGGREGATION-AND-CONFIRMATION.md
nice -n 15 .venv/bin/python -m pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider
shasum -a 256 -c specs/evidence/education-20261212/EDU-04/snapshot-06.sha256
shasum -a 256 -c specs/evidence/education-20261212/EDU-04/preserved-06.sha256
shasum -a 256 -c specs/evidence/education-20261212/EDU-04/dependencies-06.sha256
```

- 首次冻结 2 failed exit 1，归档先赢仍成功、归档后另一键仍取快照。初步修复 2 passed，最后复用原 authorize 标量锁读并补回滚和认领，4 passed exit 0。教材双键初次 1 failed exit 1，补全部成员复核后与原教材、二批私有例合跑 5 passed exit 0。
- 诗文第一版夹具错误地继承处于换版中的数学解析结果，在 _choices 被拒，1 failed、4 passed，未计语义 Red。修正为家长手工待确认后，真实正文在旧 04 丢失来源 ID 的比较处被拒，1 failed、4 passed exit 1。切换 04 后 03 仍按题传无键数组，正例在 03 _definition_facts 失败，短组 9 passed、1 failed。另一次校验同题漏指令和普通确认时 2 passed、2 failed。以上均为中间版本。21 项部分保存定向 1 passed exit 0。第五条遇 03 数学夹具和映射切换，两个并发用例的准备阶段失败，12 passed、2 failed exit 1。最终 03 同步后，前述回归全部包含于第七条。
- Ruff 只对涉及文件排序和格式化，最终 18 项 check、format --check 与 git diff --check exit 0。第七条最终 exit 1，69 passed、1 failed、1 个 Starlette 弃用提示，20.88 秒。唯一失败 test_parent_content_overlay_survives_exclusion_and_confirm[True]，02 ordered_collections._child 拒绝归档内容写入。三份清单分别 19/19、19/19、15/15，exit 0。

## 未完成与交接

[第二批审阅包](../REVIEW-PACKAGE-02.md)的归档既有学习证明、C04 计数仍待批准。按[执行记录](../../../education/EDU-SESSION-EXECUTION-20261212.md)保留旧拒绝，不越权开放。04 按原范围将结果交 10 和主会话。独立复评、MySQL 5.7 锁竞争与计划、全库 pytest/mypy/架构检查、真实材料与三轮评测、原生、真机、部署、上传和发布均 NOT_RUN。本轮受资源排期及原授权限制，无真实出站和生产操作。对照 FEAT-001/005 与 BHV-025，保留归档内容编辑已知偏差。未改 UI、ER、外部接口或发布状态，跨域文档与 issue 由主会话统一合并。Spec APPROVED，仍在 active，未云交付。
