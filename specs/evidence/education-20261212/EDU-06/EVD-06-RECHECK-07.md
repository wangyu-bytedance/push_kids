---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: draft
owner: EDU-06
---

# EDU-06 首轮五项反馈与取消回执

- Evidence ID: EVD-20261212-EDU-06-RECHECK-07
- spec_revision: [EDU-06-SPEC-02](../../../active/EDU-06-TEXTBOOK-PROGRESS-BACKFILL.md)，06-TP-01、02、03、04、05、06 和合同 [§6](../../../education/EDU-CONTRACTS-01.md)。[R1 报告](../REVIEW-EDU-06-IMPLEMENTATION-R1.md)读取时 SHA-256 为 `200c0fe9b1146d1cd1021661251866bdfa534ec63eec87f7bc74d90a4c406320`。当前仍为 REQUEST_CHANGES，以下为实现侧证据，待独立复评。
- subject_revision: `codex/feat-001-kebiao-mcp @ 25412ff2605562e52ea65b0aff6e299669c12f8b` 加 [6 项变更](implementation-07.sha256) `3096cfcae81b19dfd392194362444bb98f1eb707a113ac7ff5c3ce6b396b4930` 和[开跑时 25 项依赖](dependencies-07.sha256) `92f7434f747f68075fb410466f3256b90571808a83358851bd0f33f9c931f947`。新增文件尚未提交。相对 [06 清单](review-local-06.sha256)仅改 Spec、service.py 和本域集成测试，原字节保存在 reviewed-local-06/。首次评审仍使用 [04 原件清单](review-local-04.sha256)，其变化路径保存在 reviewed-local-04/。

## 逐项对应

1. EDU06-R1-01 的首次失败和修复见[恢复记录](EVD-06-RECOVERY-06.md)。本次再核 124 选 123 分两次处理，100 项后剩 24 项、23 项后剩一个可选身份，章计数分别保留该身份的两个真实条目。输入变动与模拟外部覆盖时钟推进分开测试。两者都先报过期，不在 GET 重建，可信发布后章节、候选及列表均可读，已保存收据不变。时钟推进模拟不等于所有旧写入方均接入。
2. EDU06-R1-02 补撤回后新批次、显式重确认后旧撤回键仍可重放、迟到的旧版本新键失败，最后按新版本读回候选。沿用同目录跨学期隔离用例。
3. EDU06-R1-03 另加同一张 124 项选择的首尾换序、删首行和删末行。原请求均拒写，学习、发生、复习、保存明细、确认登记零新增，覆盖版本仍为 7，下一序号仍为 1。与原 06 的成对替换、第 101 项、续张、过期和真实 04 分片重试互补。仅为隔离库故障模拟。
4. EDU06-R1-04 的生产实现由 03 负责。06 用真实 KebiaoDirectory 及 read_directory 在第二页读取六种数学比较式，核原文及摘要；联测 03 解析、提案和恶意文本拒绝。依赖版本见清单，未自行修改 03。
5. EDU06-R1-05 在 06 版 service.py `fd033cb3` 与新增测试 `e283023863e649b27608db566bdec41b46f92b9ef403bba4286b072b7fe40b01` 复现。101 项选择，04 写完 20 项后第二片模拟超时，取消返回 2 但库中实际签发版本 1。按 §6.3 不变签名和 §6.5 仅使余量失效，回执返回实际关闭的版本 1。未改签名、旧确认登记或历史事实。新键再取消和原键续写均拒绝，原取消键重放一致，20 项保留，最新 104 项可选。原确认只读收据仍是历史 partial / 20 / remaining 80，不可据此判断继续资格，10 已转 04 核消费提示。已取消后续片不开放。

## 实际命令

```bash
uv run --no-sync pytest -q -p no:cacheprovider --tb=short tests/integration/test_textbook_backfill.py -k 'partial_retry and True'
uv run --no-sync ruff format tests/integration/test_textbook_backfill.py
uv run --no-sync pytest -q -p no:cacheprovider --tb=short tests/integration/test_textbook_backfill.py -k 'latest_pages or exact_exclusion or withdraw_requires or frozen_order or partial_retry'
uv run --no-sync pytest -q -p no:cacheprovider --tb=short tests/integration/test_textbook_backfill.py tests/integration/test_education_confirmation.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_operations.py -k 'backfill or math_public_text or public_text_still_rejects or same_question_book_conflict or (selection_scope and sqlite)'
uv run --no-sync ruff check apps/api/src/push_kids/curriculum_progress/{models,domain,service,router}.py tests/integration/test_textbook_backfill.py
uv run --no-sync ruff format --check apps/api/src/push_kids/curriculum_progress/{models,domain,service,router}.py tests/integration/test_textbook_backfill.py
uv run --no-sync mypy --follow-imports=silent apps/api/src/push_kids/curriculum_progress/{models,domain,service,router}.py
uv run --no-sync python tools/check_architecture.py
```

- 第一条 Red 退出 1，1 failed / 37 deselected，失败断言为 2 == 1。修改取消回执后同命令退出 0，1 passed / 37 deselected。补同类回归后格式化退出 0，定向 9 passed / 33 deselected，退出 0。
- Ruff 及格式检查 5 个文件、mypy 定向 4 个源文件、架构 5 条策略 297 模块 runtime/lazy DAG 均退出 0。
- 联测退出 0，64 passed / 94 deselected，pytest 计 55.31 秒。含 06 定向 42、03 同题冲突与数学正负例 19、04 补录 2 和 10 SQLite 受限范围读取 1。与上述定向结果重叠，不相加。各次 pytest 有既有 Starlette TestClient 弃用警告。受共享主机高负载影响实际等待更长，无超时或强制终止。
- 本域 6/6 开跑与结束一致。跨域 22/25 一致，[结束清单](dependencies-07b.sha256)相比开跑时变化的是 learning/education_service.py、tests/integration/test_education_confirmation.py、agent_processing/textbook_chapter.py。03 的 curriculum_kebiao.py、06 消费的公开 DTO、04 的 backfill_commands.py 及 10 的登记端口未漂移。此为并行工作区的定向结果，不证明全部依赖最终字节已一起跑过。10 在统一资源安排下复验最终集成版本。

## 文档、交接与未执行项

- 核对本域相对 06 的生产差异只有取消回执使用实际签发版，未增加接口、字段、表、权限或客户端能力。Spec §16 已同步。核对 FEAT-001 当前 UI05 教材快照、BHV 与 Architecture 的本地交互记录，均未把原教材选项等同可靠整册目录。FEAT-006 已记本地冻结删除范围，FEAT-014 已记本地规范身份。未见与本修正相反的已发布事实。10 仍需集中合并本地进度关闭、独立补录与 06→04 单事务、取消只关余量的正文及 API 事实。UI、规划政策、部署流程均无本域变更，未动共享文档和 UI05。
- 10 已明确真实宿主只在同输入、版本、书的目标分片全部到齐后一次发布。单个 ResolveRequest 上限 20，不能按到达顺序逐次覆盖同批建议。跨分片最远章归并、缺片与迟到结果隔离仍待真实接线验证。06 未擅设跨批规则。可信重发、完整覆盖时钟、实际目录与每片最多 2000 行投影的容量仍为开放前条件。进度能力及已写补偿继续关闭。
- 07 版未另跑 [05 的 13 表 worker 演练](EVD-06-WORKER-05.md)，前版复跑见 [06 记录](EVD-06-RECOVERY-06.md)，定向套件仍含 06 清理回滚与隔离。NOT_RUN 包括全仓、实际 MySQL 锁及容量、真实整册与 06-TP-07、外发与付费、原生和真机、上传与部署。按主会话资源协调不加跑重负载检查。不接触真实资料。无 Git 提交。Spec 保持 APPROVED、active、LOCAL_PARTIAL、NOT_DELIVERED。独立 R2 复评由主会话安排。
