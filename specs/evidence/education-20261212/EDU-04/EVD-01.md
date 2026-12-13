---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: recorded
owner: EDU-04
---

# EDU-04 既有行为基线与失败复现

- Evidence ID: EVD-EDU-04-BASELINE-01
- Requirement / acceptance: [EDU-04](../../../active/EDU-04-AGGREGATION-AND-CONFIRMATION.md) §11–12，04-TP-01..07 的实施前发现。EDU-MP-PLAN-02、EDU-MP-ARCH-01、[EDU-CONTRACTS-01](../../../education/EDU-CONTRACTS-01.md) DRAFT、[EDU-CORE-TEST-01 / CASESET-01](../../../education/EDU-CORE-SKILL-TEST-PLAN-01.md)。本域无 DREV。
- spec_revision: EDU-04-SPEC-02，APPROVED 主范围，BLOCKED_CONTRACT。pytest 第一组开始前 Spec SHA-256 为 `15c5011578ac000e574bfae1a0467b43d47a43c03a13d02a6aba78647cc0c7c0`，第二组前为 `6b58bb4abfc007195a13a2b3754ae043b52f1520e522d17cfdb6657837076f92`。本次登记后为 `d5db5142ad292a7cf76cb9f0c1fe0e129169038791ae2ca5c9f3ca14b8acf578`。启动记录保留原取样，未改签历史证据。
- subject_revision: codex/feat-001-kebiao-mcp @ 25412ff2605562e52ea65b0aff6e299669c12f8b + [49 个相关文件 SHA-256](baseline-01.sha256)，清单摘要 `e4a8c6d87e1710593afd1e3a8773deb8e72b8a62863eb4451e29d555a4c97b80`。两次开跑分别取样，首组未预采的第二组测试及补充依赖于第二组前加入。既有 UI04 的 intake、bootstrap、context、children 改动和未跟踪 curriculum_options、term_policy 等保留。清单仅绑定本次定向基线，不代替后续完整评审快照。
- 方法/命令: 下方两组 pytest 和 [独立复现 A/B/C](probes-01.md)。2026-12-12 上海 22:12:13 起，uv 0.9.18、Python 3.12.11、pytest 8.4.2、SQLAlchemy 2.0.52、SQLite 3.50.4。内存和临时文件测试库、临时媒体、test provider。无线上库、外部调用或儿童材料输入。
- result: failed（补充实验发现两项既有行为与目标有差距。既有套件单列，所有新增 TP 均为 not_run）。

## 运行记录

```bash
uv run --no-sync pytest tests/unit/test_knowledge_identity.py tests/integration/test_{canonical_knowledge_intake,automatic_intake,edit_drafts,math_decomposition_identity,intake_guards,edit_draft_storage,automatic_intake_mysql}.py -q -rs -p no:cacheprovider
uv run --no-sync pytest tests/integration/test_knowledge_catalog.py tests/integration/test_textbook_intake.py -q -rs -p no:cacheprovider
```

| 开始时间（上海） | 阶段 | 实际结果 |
|---|---|---|
| 22:12:13 | Baseline 既有身份、确认、收据、草稿、数学与竞争 | 退出 0，126 passed、9 skipped、10 warnings，46.10s。未配置隔离 MySQL 5.7，草稿 4 与自动保存 3 项跳过。题库关闭时条件跳过旧双材料草稿 2 项。 |
| 22:13:35 | Baseline 既有目录及教材首次建议 | 退出 0，12 passed、1 warning，2.63s。包括私有定义结构复用与显式确认后再次使用，建议由测试注入。两组警告来自 TestClient 与 SQLite 日期适配弃用。 |
| A | 旧手动确认及纯定义重验 | 首次独立脚本未设 PYTHONPATH，导入失败退出 1，补 apps/api/src 后退出 0。仅为环境修正。普通标题复用原 Review。已有 6 且一次反馈后，描述式 6、7 同批标题在题库开关两侧均得到 2 条知识、2 条发生、2 条复习、1 条反馈。旧 Review 字段保持。 |
| B | 既有单槽首确认竞争及手填对照 | 退出 0。同一 local 主体，双连接同键 200/200、两键 200/409，每次仅一份定义、身份、发生、复习和收据，零反馈。同键异内容 409。手填同一条内容正反序均成功。 |
| C | 既有分条提案保存 | 退出 0。控制 make_plan 输入为同字两目标，认读再书写得到 saved、两条证据，颠倒顺序得到 save_failed，知识、发生、复习、收据、考点证据均为 0。未观察到正式部分写入。 |

探针 A 复现 [FEAT-014 记录的已知边界](../../../../docs/domain/features/FEAT-014-daily-review-worksheet.md)。旧 math_concepts 只接受受控别名/数字标题，描述句未命中。不得靠放宽标题正则将数位、条件和运算混为同一方法。[KG-MATH-03](../../../active/BUG-20261130-EVIDENCED-MATH-METHOD-IDENTITY.md) 另处 READY_FOR_REVIEW。探针 A/C 显示 merge_textbook_targets 按插入次序去重，公开定义复核重新按登记顺序生成 points，再做完整对象比较。逆序两个目标的考点集合相同而元组不同。下一修订应保留来源对应、统一确定性考点次序，并复跑双向对照，不能取消证据重验。建议 10 登记质量问题和回放路径。本轮未改 03 的文件。

## 各点边界

| TP | 已有证据与新行为未运行原因 |
|---|---|
| 01 | 既有单字、词义、句式用例和探针 B/C。新题键、六类分桶与逐边验证依赖 00/01/02，逆序问题仍在。 |
| 02 | 普通跨日复用有既有回归，描述式输入实测失败。待 02 提供有据方法及必要条件，04 验证历史状态与来源。 |
| 03 | 仅本地 SQLite 单主体竞争和重放。双家长、新定义、跨片竞争和真实隔离 MySQL 由 04/10 补测。 |
| 04 | 既有授权、候选校验、取消和首定义测试。新提案和独立补录授权依赖 00/03/06。 |
| 05 | 既有 20 槽、事务回滚、部分取消、旧稿 CAS。新逐项回执、跨科重放和原生重开需 00/04/07。 |
| 06 | 现有 commit 必须返回 Review。无 Review 的补录、日期、覆盖复核及撤销待 00/04/06 明确后验证。 |
| 07 | K-02、K-09、B-03/06/08 未验。66 图、独立金标/文档族划分、三轮基线与候选、真实模型/MCP、DB 与原生证据由 10 统筹。合成探针不能替代。 |

## 交接与收尾

- [交接与夹具设计](HANDOFF.md) SHA-256 `dd82fc825efef9a8fd5523d09fa0ccb0f579e194c0a4c043fe638b1a26089753`。[复现命令及文档取样](probes-01.md) SHA-256 `c68caae2f6ad765a1a8a686171b1d7c2b6f17be5eb26f858966ddb4be0f680ea`。已获用户明确授权，先发 10 并抄主会话，再发 00 与 06，四次工具均返回对应线程 ID。06 交接已记录共同事务意见，具体修订未冻结。
- 仅更新自身 Spec 进度与证据。核对 FEAT-001/014/017、BHV-20261212-INTAKE-01、BHV-048 和 ARCH-20261212-LEARNING-INTAKE-01。现有身份、授权、部分提交、错题另行确认及既有进度规则继续适用。FEAT-014 已标明分合风险，另有本轮发现的分条逆序失败，不能宣称所有动作组合可保存。无代码变化，无新增已实现事实可合入 UI、API、部署或共享文档。实施后由 10 依据真实 diff 更新这些正文，保留旧客户端和旧稿兼容边界。
- R3 准备阶段。无生产实现、测试文件改动、删除或重构。新行为 Red / Green、全量套件、静态架构及回滚演练均未运行，等待合同和实际改动。独立 critical_reviewer 待实现后由主协调派发。未部署、上传、送审或发布，Spec 留 active。
- 按注册表为 gpt-6.3-astra / high，速度未显式指定，未派子代理，缓存及用量未提供，收益 NOT_MEASURED。
