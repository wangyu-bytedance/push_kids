---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: draft
owner: EDU-06
---

# EDU-06 教材进度、候选与分片补录的本地验证

- Evidence ID: EVD-20261212-EDU-06-IMPLEMENTATION-02
- Requirement / acceptance: [EDU-06](../../../active/EDU-06-TEXTBOOK-PROGRESS-BACKFILL.md) §3、§9、06-TP-01..07 和 [03-TP-02](../EDU-00/EDU-00-SPEC-03.md)。[用户批准与范围](../../../education/EDU-SESSION-EXECUTION-20261212.md)。
- spec_revision: EDU-06-SPEC-02，EDU-MP-ARCH-01，EDU-CONTRACTS-02 + 03，ADR-EDU-00-02 / 03。冻结清单原件分别实核 6/6 和 7/7。
- subject_revision: HEAD 25412ff2605562e52ea65b0aff6e299669c12f8b，分支 codex/feat-001-kebiao-mcp。以[新增代码、测试和活动 Spec 的逐文件快照](implementation-02.sha256)为准，清单 SHA-256 为 `bee015ed01a5e96f2150707329745339ecc7cd3f35ae5a0b54a27c5c91c14cc3`。[联测依赖抽样快照](dependencies-02.sha256)为 `cddfe6821f670338df09da8e849f402d6a44498398744a1384e8b4a99b29f4d5`。最终运行前后相同。并行目录有其他未跟踪改动，这些清单不代表全仓版本。
- result: passed，限下列最终本地定向命令。整体验收 PARTIAL，R3 独立实现评审 NOT_RUN，云交付 NOT_DELIVERED。
- 时间及环境为北京时间 2026-12-12，最终复测 23:00–23:01。Python 3.12.11、pytest 8.4.2、SQLite 3.50.4、SQLAlchemy 2.0.52。仅用合成目录、应用内存库和 tmp_path 临时双连接库。无真实资料、外呼、模型消费或发布。gpt-6.3-astra / high，速度未显式指定，无子代理，用量明细未提供，收益 NOT_MEASURED。

## 运行与重试

以下命令在仓库根目录用 Bash 运行。首轮[既有基线](EVD-06-BASELINE-01.md)两次各 155 passed，本轮不重复计入。测试输出只保存汇总和脱敏断言。

```bash
uv run --no-sync pytest -q -p no:cacheprovider --tb=short tests/integration/test_textbook_backfill.py tests/integration/test_education_confirmation.py -k backfill
uv run --no-sync ruff check apps/api/src/push_kids/curriculum_progress/{models,domain,service,router}.py tests/integration/test_textbook_backfill.py
uv run --no-sync ruff format --check apps/api/src/push_kids/curriculum_progress/{models,domain,service,router}.py tests/integration/test_textbook_backfill.py
uv run --no-sync mypy --follow-imports=silent apps/api/src/push_kids/curriculum_progress/{models,domain,service,router}.py
uv run --no-sync python tools/check_architecture.py
shasum -a 256 -c specs/evidence/education-20261212/EDU-00/FROZEN-02.sha256
shasum -a 256 -c specs/evidence/education-20261212/EDU-00/FROZEN-03.sha256
shasum -a 256 -c specs/evidence/education-20261212/EDU-06/implementation-02.sha256
shasum -a 256 -c specs/evidence/education-20261212/EDU-06/dependencies-02.sha256
```

最终各命令 exit 0。pytest 30 passed、13 deselected、1 warning，7.57s。06 文件 28 项和 04 的补录联测 2 项，过滤掉其他确认测试。警告为 Starlette TestClient 使用 httpx 的弃用提示。Ruff 检查与 5 文件格式通过，mypy 限 4 个生产文件，架构检查 ARCHITECTURE_VALID，5 policies、292 modules、runtime/lazy DAG。清单复核分别 6/6、7/7、6/6、14/14。

下表的 T 指 `uv run --no-sync pytest -q -p no:cacheprovider --tb=short tests/integration/test_textbook_backfill.py`。不同中间轮次是过程记录，未固定完整树时仅保留执行事实，最终结果以上方快照为准。

| 阶段 | 命令与首次结果 | 修正及重试 |
|---|---|---|
| 目录 Red | T，exit 1，1 failed。可调用但拒绝所有来源的接口对 51 条两页完整输入仍报 lookup_unavailable。domain.py SHA-256 `6b6cebb9f3eac72bc88950f973d9bd79495af2ef75b6ea600bb5517fba8d2f9e`，测试 `ca9f429fa82b9c732c5a8a86fbb4641f188a3cf42b300271a02b4878813f4b0d` | 验证完整目录后同用例 1 passed，再扩展至 15 passed，均 exit 0 |
| 夹具与静态检查 | SQLite 首轮 15 passed、2 errors，未启动应用生命周期导致 no such table children。定向 mypy 初轮 22 个 ORM 类型错误，后有动态模型 model_validate 类型错误及 04 Operations 新增 page_roots 的协议差异 | 启动测试 client 后 T -x 为 17、19 passed。显式字段构造、类型化模型及复用 04 的 Operations。Ruff format 和 check --fix 限 §9 五文件，复跑见上。环境或类型错误不计行为 Red |
| 03 排除 Red | T -k exact_exclusion，exit 1，1 failed、19 deselected。实测排除 1 后仍为 (124,100)，预期 (123,100)。service.py `e3bfc296cc13a0ea184b0c198aafd5c53469263043e670f6eaba222e210d7e77`，测试 `2d44b5d3a2f8a7b7c1488a2ffad72fc1943bd28764afebccbf146c20220417ad` | 冻结去重后精确余集。T -x 曾在其他会话更新期间因 BatchSnapshot 未导入 exit 4。依赖就绪后 20、22 passed。T -k 'two_parents or candidate_queries' 2 passed，exit 0 |
| 04 联测 | T tests/integration/test_education_confirmation.py -x，exit 1，37 passed 后他域聚合测试导入 read_points_page 失败 | 依赖就绪后相同命令 40 passed，exit 0，限该次中间版本。T -k prior_review 2 passed。后续并行测试文件变化，最终按已绑定的补录范围重跑 |
| 跨学期 Red | T -k different_term，exit 1，1 failed、27 deselected。service.py `d79862fdeeb5d3873881f2b3d1ad85aae4e8bd8d352ff425cdcd47281f822417`，测试 `903a837ea5585cfe2e7f645102251b9a96e5edf61e03200e9e9cb051c29c8529`。首次目录的学年与新学年不同，publish 误报 stale_revision | 目录只对公开范围与证明，进度独立对当前权威教材摘要。原 operation 重放先核权限、归属、选择和请求摘要。T tests/integration/test_education_confirmation.py -k backfill -x 为 30 passed，再补无当前原件与当前预览后最终复测见上 |

## TP 核对与边界

| 项目 | 实际观察 | 尚缺 |
|---|---|---|
| 06-TP-01 | 同批第 4、2 章有效，AI 第 6 章不计。家长可改为第 5 章。实际 DB 进度、勾选和取消后学习、发生、复习均为 0 | 全流水线与原生 |
| 06-TP-02 | 03 的 KebiaoDirectory 未供源明确拒绝。合成 51 条、40 页 2000 条可核。错册、缺页、错序、异常身份、重复游标、证明篡改等拒绝。全 covered 也按真实条目物化，外部只见 missing / legacy_unknown。第一章前零条与全 covered 分测 | 真实目录、映射全量、全写入方覆盖时钟 |
| 06-TP-03，03-TP-02 | 全册最早章去重、章内独立去重。124 项首中尾排除，0/1/100/101、重复、空集、跨章、未知、排序重放、双能力协商、重复键和 64 KiB 拒绝均验证。124 排 1，首 20 后模拟中断，原键继续至 100。重放返回同一有效余量 23，再写 20+3，原键不复活已消费选择。共 123 个不同候选和 123 条发生。101 → 100+1 另有模拟分片测试 | UI 07、完整端到端 |
| 同目录换学年 | 同一个完整公开目录、两条独立进度、source_target_id 为空。旧书与旧进度保持，预览只见新书，旧键原收据可读。无当前原件、旧未决、锁内改书或篡改证明均拒写。新进度能正常补录 | 无新增历史教材查询，无需改 ER。宿主需提供权威当前书、输入绑定与覆盖版本 |
| 06-TP-04/05 | 通过 04 BackfillCommands 真实事务。首 100 默认不新建复习，余 23 显式 opt-in 后仅当前检查。65 天前 occurred_at 与 created_at 区分，反馈为 0。已有复习在两个开关下全列不变。04 联测含片内失败回滚 | 未跑完整今日 Todo UI、真实资料与 MySQL |
| 06-TP-06 | 两位已授权家庭成员用独立连接并发确认同一身份，一个 committed、另一个 stale_revision，只有一条发生。错孩子、换 actor、只读、令牌过期、已消费与同键异内容受保护。取消选择及重放不写学习。已写纠正入口拒绝 | MySQL 并发 NOT_RUN。正式补偿与历史过滤按 02 §6.6 仍关闭，04/10 另审 |
| 06-TP-07 | NOT_RUN。无真实图片、PDF、历史资料或私有数据读取及出站 | 依 EDU-CORE-TEST-01 由 10 协调独立金标、66 图及三轮实测，原生由 07 负责 |
| 有界读取 | SQLite 合成场景页长 1/20/50 的首页和续页 SELECT ≤8，含游标的封套 ≤65536 字节，EXPLAIN QUERY PLAN 命中 ix_edu_candidate_page 和 ix_edu_candidate_identity。当前书与批量名称使用注入夹具，未把夹具查询数视为完整宿主成本 | 10 仍需全链 SQLite/MySQL 规模、预算和计划。全仓 pytest、全仓 mypy/ruff、原生及发布门禁本会话 NOT_RUN |

## 接线与文档核对

- 06 的 models.py 定义 edu_directories、edu_entries、edu_progress、edu_candidates、edu_selections、edu_selection_items。10 负责公共注册、迁移与清理。域内只写上述六表。04 持有每片学习事务、时钟和正式收据，06 回调只推进选择。规划纯政策未改。
- 10 负责 build_router 的 enabled、registry、factory、books、enabled03 和总开关。factory(db, context, child_id, registry) 注入当前教材和输入绑定、已核覆盖版、04 coverage、批量名称与签名器。未接 factory 或无可靠完整来源时保持关闭。03 排除分支需要服务端 readiness 和双能力。真实教材全册、已写补偿均不得在本轮开放。
- 对照 FEAT-001、FEAT-014、BEHAVIOR-CATALOG、ARCHITECTURE、UI-001、发布手册及 §9 差异。原设置和课次查证仍不构成完整目录，原录入、复习、题单及客户端交付状态保持，无现有用户行为冲突。请协调方在公共事实正文补充本地关闭的教材进度能力与 06 → 04 事务方向，保留已有云端与 UI 版本。未修改 UI05、全局入口、公共 DTO 或他域测试。
- 本轮仅更新自身 Spec 与 EVD，原基线保持原件。R3 新上下文只读评审由主会话组织，未执行或代签。未提交、推送、迁生产库、上传或发布，Spec 保留 APPROVED / active。
