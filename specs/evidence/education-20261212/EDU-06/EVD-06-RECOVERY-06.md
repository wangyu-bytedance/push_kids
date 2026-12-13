---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: draft
owner: EDU-06
---

# EDU-06 独立评审反馈后的恢复与冻结范围修正

- Evidence ID: EVD-20261212-EDU-06-RECOVERY-06
- spec_revision: [EDU-06-SPEC-02](../../../active/EDU-06-TEXTBOOK-PROGRESS-BACKFILL.md) 06-TP-01、03、06 和 03-TP-02，沿用已批准的[合同 §6](../../../education/EDU-CONTRACTS-01.md)与[03 有界排除](../EDU-00/FROZEN-03.md)。
- subject_revision: HEAD 25412ff2605562e52ea65b0aff6e299669c12f8b 加[新增实现、测试和 Spec](implementation-06.sha256) `1a5d91b4f1e52161c47b2ed1d278abbd87c6bd1988c33ccdf3e7c2f6786d563a`，[开跑时依赖](dependencies-06.sha256) `5dc01d991e636fef1303e0cb3eb9d68d6de7fea376bb50c871764c4874752888`。已送审 [04 清单](review-local-04.sha256)保留。变动前五个文件的原字节另存 reviewed-local-04/，其余原件不变。
- result: passed，限下列合成回归。独立评审反馈来自主会话的三条实证，本记录不代表评审结论，不代签复评。北京时间 2026-12-12 23:17–23:23，Python 3.12.11、应用测试夹具及隔离 SQLite。无真实资料、外部调用或生产操作。

## 问题、范围与修正

1. 已确认 124 项的覆盖版本从 7 变为 8 后，旧程序仍指向版本 7 的候选。现在每个原子片在 04 事务中按已接受的语义键更新新版本的完整投影，包含跨章同身份的全部行。原有候选和已签发选择不改写。单项成功后 123 项可选，章节计数为 50、73，原操作可重放，旧游标和独立未决令牌失效。输入或其他写入方造成的变化在新快照生成前显示 stale_revision、complete=false，原可信发布路径在持锁核当前书后重建，重复发布不再次生成。GET 不写入，不为恢复而代替家长改变进度。外部变化仍需 10 的可信宿主触发发布。
2. 撤回只撤当前确认。新批次不擅自重置该选择，也不恢复家长确认。当前版本可读完整章节，未确认不出候选，重新明确确认才按新版本重建。旧凭据不能补录。
3. 对存储故障注入，替换有序选择行的候选和语义键曾使原签名范围以外的发生被写入。未发现客户端直接修改这些行的入口。现由 10 的受限 Operations.selection_scope 读取当前主体、同进度、已提交且对应原选择的已验 scope。06 每片锁内按原范围和最多 2000 项全部有序明细重算摘要，核连续序号、恒时比对，再签名复核。初始选择和确认分别登记，保留签发时 operation_row_id。续张始终以 items 重新计算，取已核余集。单项、首 20 条提交后替换第 101 项、续张替换及过期重试均拒写，原键恢复后只有 101 条发生，另外 23 项保持可选。
4. service.py 负责上述恢复与同事务校验，domain.py 仅放开家长按当前版本重新确认，router.py 只改受限操作登记的类型引用。未改 ER、公共 DTO、原确认或规划策略。本次每片投影最多复制 2000 条候选。未对全册高频回填的存储量、事务延迟或 MySQL 执行计划作实测承诺，须由 10 在开放前测量。

## 过程和复验

```bash
uv run --no-sync pytest -q -p no:cacheprovider --tb=short tests/integration/test_textbook_backfill.py -k 'latest_pages_recover or withdraw_requires or signed_range_rejects'
uv run --no-sync pytest -q -p no:cacheprovider --tb=short tests/integration/test_textbook_backfill.py -k latest_pages_recover
uv run --no-sync pytest -q -p no:cacheprovider --tb=short tests/integration/test_textbook_backfill.py -k 'partial_retry or signed_range or latest_pages or withdraw_requires'
uv run --no-sync pytest -q -p no:cacheprovider --tb=short tests/integration/test_textbook_backfill.py tests/integration/test_education_confirmation.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_operations.py -k 'backfill or same_question_book_conflict or (selection_scope and sqlite)'
uv run --no-sync ruff check apps/api/src/push_kids/curriculum_progress/{models,domain,service,router}.py tests/integration/test_textbook_backfill.py
uv run --no-sync ruff format --check apps/api/src/push_kids/curriculum_progress/{models,domain,service,router}.py tests/integration/test_textbook_backfill.py
uv run --no-sync mypy --follow-imports=silent apps/api/src/push_kids/curriculum_progress/{models,domain,service,router}.py
uv run --no-sync python tools/check_architecture.py
uv run --no-sync pytest -q -p no:cacheprovider --tb=short tests/integration/test_education_confirmation.py -k backfill
```

- 第一条基于 04 源码和新增测试 `28439fd8686545cab2e132504f8b3e523faaa0f9aba9c7b91edd3789eca97087`，exit 1，3 failed、33 deselected。分别为章节新版本 stale_revision、撤回后章节 stale_revision、替换行后未拒绝。三者均为真实行为 Red。第二条外部输入漂移用例在 service 9cde5a8e、测试 95075220 首次 exit 1，原预览仍为 complete 且无 issue。修正后纳入最终复跑。
- 第三条首次 3 passed、1 failed，过期测试同时改变了请求发生时间，实际被原操作键拦截。固定原发生时间，仅移动服务时钟后 4 passed，exit 0。此夹具差异未计作业务缺陷。
- 联测初轮 45 passed、83 deselected，04 并行变更后再运行 45 passed、87 deselected，6.23s，exit 0。含 06 全部 37 项、03 同题 5 项、04 补录 2 项、10 原范围窄读 SQLite 1 项。TestClient 有一条弃用警告。Ruff 检查与 5 文件格式、mypy 4 个生产文件、架构 5 policies / 297 modules / runtime/lazy DAG，全部 exit 0。复跑 [05 worker 演练](EVD-06-WORKER-05.md)相同脚本 exit 0，13 张表的受测孩子数依次 3、3、2、1。
- 该轮前后 06 清单 6/6 不变，25 项依赖有 24 项不变，04 的 test_education_confirmation.py 已变化。最后一条仅复验该文件补录用例，运行前后 SHA-256 均为 `d41b120ad14da572708510028fef5614305bcaf631a64e39559b92ddb6896412`，exit 0，2 passed、33 deselected。没有把并行变化后的整个工作树认作原版。

## 交接

主会话需按新快照独立复评，10 持有操作登记和装配、全覆盖版本写入方与双库规模门槛。原 FEAT-001/014/006、行为、架构、UI 和发布边界不变。公共文档合并应说明撤回后的重新确认和新版本重建，旧收据仍只读。未新增可见 UI 或实际开放的 API，未发现与当前交付事实冲突。06-TP-07、真实整册、真实模型、MySQL、原生、已提交补偿与云端验证仍未完成。Spec 留 active / APPROVED，无提交或发布。
