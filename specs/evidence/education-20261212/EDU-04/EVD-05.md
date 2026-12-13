# EDU-04 首轮评审反馈与修复增量 05

2026-12-12 · [EDU-04-SPEC-02](../../../active/EDU-04-AGGREGATION-AND-CONFIRMATION.md) · R3 · 局部结果 PARTIAL，归档内容编辑 FAIL。基线 25412ff2605562e52ea65b0aff6e299669c12f8b。主会话负责独立评审和公共文档，04 不作通过或关闭结论。原[合同 §3、§7](../../../education/EDU-CONTRACTS-01.md)、[增量 03](../EDU-00/EDU-00-SPEC-03.md)及[协调记录](../../../education/EDU-SESSION-EXECUTION-20261212.md)不变。

## 快照与范围

- 首轮 reviewer 起始 [snapshot-04](snapshot-04.sha256) 19/19，工作树在追加回归、修复后曾仅 16/19。未覆盖该清单。16 份未变源文件逐字节复制，education_service.py、education_intake.py、test_education_confirmation.py 在内存反向移除本轮新增改动，全部对照原 19 个哈希相等后写入 reviewed-04/*.txt。[原件核验](preserved-04.sha256) 19/19，清单 SHA-256 32b232438af77c1b5fb408dfcf40caf8012e4189cfb72aedfb1627a7dd181bd2。原审查与后续修改严格分开。
- [snapshot-05](snapshot-05.sha256) SHA-256 53e104dd630e00c8b35b7c6b0b040eaca351c3163a2bc6fd94fb32ebd0e7a86b。[05 原件](preserved-05.sha256) SHA-256 39e5bd8365884679ace5b40a34bddaf11f07074f23a28fa0b2bed38ea8cf5238。含原 11 个 tracked 和 8 个 untracked 路径，完整源文件及 Spec 各 19 项。[关键依赖](dependencies-05.sha256)记录收尾时 12 条 SHA，清单 8efedda815bb74cd02d002619fb9d92a7d3de8fb202ee20ec34354d36a75e0ad。其他会话仍工作，依赖清单仅代表核验时点。
- 对照 04 仅 6 项变化。§9 原归属 knowledge/batch_aggregation.py、learning/resolutions.py、education_service.py、education_intake.py、tests/integration/test_education_confirmation.py 和本域具名 Spec §16。没有改其他域的协议、ORM、迁移、注册、测试或客户端。只用合成数据，未委派、无真实材料出站或生产环境操作。

## 实测与边界

1. TP-03..05，BHV-025。归档前普通学习旧批的预览、手动确认、原键重放、本人发现和已学来源恢复。新建仍由 intake.start 检查 active，归档原键可恢复，新键 409。普通批次扣紧 actor、S、现有提交和材料，删除冻结仍拒绝。补录默认仍要求 active，错题写由 01 原守卫处理。旧稿改内容单独 FAIL，见下。
2. TP-05，C01。原中断后 SaveLine 真为 pending，批次取消曾留下 processing 根。04 按 01 已锁 batch/input/proposal、S 和最多 400 项查明细，用 10 page_roots 按本人的原根行号每组至多 50 个查找。逐根复核命令、原载荷摘要、收据版本与实际选择和明细，只转 pending 为 rejected/parent_decision，使用原操作 advance，已提交项不变。同一 01 事务中只推进一次取消时钟。缺根或其他家长根 409 整体回滚，真实第二家长可恢复自己的命令。无新选择凭据、无权代读他人。400 根极端写事务耗时尚未测。
3. TP-01..04、07。发布前用 03 read_target_manifest 对照全科目、数量、目标 ID，使用登记顺序规范化输入集合。自动首次、登记、恢复和每片重验当前全部成员，传原跨科三元组给 01 get_authorization 复核完整定位、target_complete、授权与原任务。手动与编辑允许合法子集。合成用例经真实 reserve_shard、publish_shard、seal_location、stage_target、publish_aggregates、finish_analysis(verified_targets=...)。两题各一来源，漏传一个、丢一个成员、次序被交换均零自动根和零正式写，正确全量合成一条且保留两个来源。缺完整目标证明即使定位完成仍 partial/not_checked。宿主独立计划校验由 10 负责，生产执行器未启。
4. TP-01..04、07。初次家长确认后，新批沿真实 seed、stage_target 和 publish 路径，原私有待确认且无歧义、无候选时按每组至多 100 个语义键读取唯一已核映射。逐项核原题、角色、任务、同科、全文和 03 prepare，候选绑定 S、科目、输入、版本、目标、原解析、来源、映射和当前聚合。只投影身份，不改原查证失败原因及覆盖标志。持锁提交时重算。第二次保留两条发生及一份进度，错科、错任务、歧义均不授等价。教材证据专用测试仍使用构造的教材候选，不计入真实私有复用验证。
5. TP-05，SQLite 一致性。旧驱动默认 SELECT 可能读到跨版本数据。专用学习读取在尚无底层事务时先 BEGIN，不引入写锁或按行重查。两连接 WAL 合成库在首个快照后实际提交拆分，首读保留一条旧页，下一事务为新摘要、两条拆分结果。MySQL 并发未验证。

## 命令和结果

以下依次为本轮执行的定向命令。Red 与中间运行对应当时工作树，不能累加为当前通过数。

```bash
.venv/bin/python -m pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider -k 'archive_keeps or c01_cancel'
nice -n 15 .venv/bin/python -m pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider -k 'registered_target or second_real'
nice -n 15 .venv/bin/python -m pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider -k concurrent_split
nice -n 15 .venv/bin/python -m pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider -k 'c01_cancel or cancel_pending or pending_root or registered_target or archive_keeps or worker_only'
nice -n 15 .venv/bin/python -m pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider -k 'c01_cancel or second_real or changed_evidence or concurrent_split or archive_keeps or learning_router'
nice -n 15 .venv/bin/python -m pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider -k 'registered_target or automatic_receipt or worker_only or partial_analysis or auto_refuses or textbook_coverage_requires or manual_batch or merge_only'
.venv/bin/ruff check --select I --fix apps/api/src/push_kids/learning/resolutions.py apps/api/src/push_kids/learning/education_service.py tests/integration/test_education_confirmation.py && .venv/bin/ruff format apps/api/src/push_kids/learning/resolutions.py tests/integration/test_education_confirmation.py apps/api/src/push_kids/learning/education_service.py && .venv/bin/ruff check apps/api/src/push_kids/knowledge/{identity,identity_models,observed_points,batch_aggregation,observed_queries,canonical_cleanup,catalog_repository}.py apps/api/src/push_kids/learning/{service,edit_drafts,commit,save_results,resolutions,education_models,education_service,education_router,education_intake,backfill_commands}.py tests/integration/test_education_confirmation.py && .venv/bin/ruff format --check apps/api/src/push_kids/knowledge/{identity,identity_models,observed_points,batch_aggregation,observed_queries,canonical_cleanup,catalog_repository}.py apps/api/src/push_kids/learning/{service,edit_drafts,commit,save_results,resolutions,education_models,education_service,education_router,education_intake,backfill_commands}.py tests/integration/test_education_confirmation.py && git diff --check -- apps/api/src/push_kids/knowledge/{identity,identity_models,observed_points,batch_aggregation,observed_queries,canonical_cleanup,catalog_repository}.py apps/api/src/push_kids/learning/{service,edit_drafts,commit,save_results,resolutions,education_models,education_service,education_router,education_intake,backfill_commands}.py tests/integration/test_education_confirmation.py specs/active/EDU-04-AGGREGATION-AND-CONFIRMATION.md
nice -n 15 .venv/bin/python -m pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider -k 'not parent_content_overlay'
nice -n 15 .venv/bin/python -m pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider -k 'parent_content_overlay'
shasum -a 256 -c specs/evidence/education-20261212/EDU-04/snapshot-05.sha256
shasum -a 256 -c specs/evidence/education-20261212/EDU-04/preserved-04.sha256
shasum -a 256 -c specs/evidence/education-20261212/EDU-04/preserved-05.sha256
shasum -a 256 -c specs/evidence/education-20261212/EDU-04/dependencies-05.sha256
```

- 前三条 exit 1。归档 404、取消后原根 processing 两例失败。漏传未拒、丢成员仍开 processing 根、第二批仍需新定义三例失败。双连接原预览未抛冲突，独立评审另证旧摘要和新行混读。最终一致性回归改为 WAL 并断言完整旧页及新事务新页，允许在原事务稳定读取。
- 随后三组中间运行 exit 0，分别 10、9、15 passed。另有归档单例 1 passed、并发及路由和取消 3 passed、复用/确认小组 6 passed。Ruff 首次只修导入排序，最终 18 文件 check、format --check 和 git diff --check exit 0。
- 最后两组 pytest 覆盖本域文件全部 54 例。第一组 exit 0，52 passed、2 deselected，15.44 秒。第二组 exit 1，1 passed、1 failed、52 deselected，0.91 秒。合计 **53 passed、1 failed**。仅 test_parent_content_overlay_survives_exclusion_and_confirm[True] 在归档后改稿进入 02 store_content → _child(lock=True) 404，未归档正例通过。之前该对照单跑也是 1 failed、1 passed。Starlette 测试客户端弃用提示非失败原因。
- 检查各清单时 snapshot-05、preserved-04、preserved-05 各 19/19，dependencies-05 12/12。未执行大套 pytest、mypy、全库架构、专用 MySQL、真实 66 图/三次评测/金标、原生、真机、独立复评或云端操作，按资源协调和原测试、授权门禁由 10 及主会话另排。

## 阻断与文档

[EXISTING-LEARNING-SPEC-01](../EDU-00/archive-learning-01/EXISTING-LEARNING-SPEC-01.md) 待单独批准。04 未为 02 传入放宽权限的布尔值或绕开保护。归档旧稿编辑与教材分组接线需 02/04/10 在获批后分别核验。[C04 计数](../EDU-00/c04-count-01/EDU-00-C04-COUNT-SPEC-01.md) 仍未实施。对照 FEAT-001、FEAT-005、BHV-025 及架构，现有业务规则未改，已知偏差明确保留。无 UI 或发布步骤变化，共享 Feature、Behavior、Architecture、UI 与发布文档仍归主会话合并。04 Spec 保持 APPROVED / active，未交付，不标 DONE。
