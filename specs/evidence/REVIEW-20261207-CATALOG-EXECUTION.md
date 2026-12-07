# 三科目录生产执行独立复核

- Date: 2026-12-07；Policy: `REVIEW-20261028-01`。
- Reviewer: 新上下文只读 `critical_reviewer`，`gpt-6.1-sol / high`。
- Spec: `SPEC-20261206-THREE-SUBJECT-REFRESH-01`，架构修订同原批准。
- Subject: commit `7c5c5744f755074e5093ed9fd6b063d5d0d26692`；本轮没有生产源码修改，Spec 仅记录继续执行和沿用已有备份。
- 结论：执行前 `APPROVE`（限定批准范围），0 BLOCKER / 0 MAJOR / 0 MINOR。生产写入及写后验证结果另见执行 EVD，不由执行前结论推定。

## 固定版本与逐文件审计

| 路径 | SHA-256 | 结论与必要性 |
|---|---|---|
| `tools/refresh_review_catalog.py` | `95627548d8b1d81ca0df2aecbd0718bd44229ac31e9941e2808548933e9ff5fa` | necessary / correct：固定修订、摘要、严格0031、事务与脱敏错误 |
| `knowledge/catalog_refresh.py` | `0e09ceb4edae29d1ab657bb1b828109b1d29b7ce777fb15555a5aa5a0eb3ae6d` | necessary / correct：锁、漂移拒绝、身份沿用、撤排、批次前像及幂等 |
| `planning/catalog_history.py` | `de48e1a0e29edb8dc474b1f5617fa2c0cb20e8cef62a49fc8e6f113a4cefa7bc` | necessary / correct：同家庭/孩子/科目校验、原反馈保留及有界读取 |
| `20261206_0031_review_history_links.py` | `90280476c6a5bf595032ff3156e74019e2faf76fc75d9e149198a6f0d36d0735` | necessary / correct：0030唯一后继，仅新增关系表与索引，非空拒绝降级 |
| Spec继续说明及私有manifest/前像 | 本节下列摘要 | necessary / acceptable：授权、精确作用域、写后对账及恢复；没有无关源码改动 |

后两份源码的完整路径分别在 `apps/api/src/push_kids/` 与 `apps/api/migrations/versions/` 下。

- 私有清单文件 SHA：`a70bde460a9a7569f6d7cbd93160473f4ae31a1ea8ff6e2a9a5ba655efe33241`。
- Canonical digest：`dd76dcfdd36843d2f2acccc5da106e0d64f4910eaca9d78943711aa3dc74211a`。
- Baseline：`598db9183467bdfcd54e289e000f2e6905cd8a5213ea969b69bd26730d926524`。
- 私有执行前行快照 SHA：`12a7d9bc7f41d01d8bcd0fc4bb39d23f0d400247c103b4834337f2c95189b04d`。
- Reviewer独立重算四份批准输入SHA、crosswalk代码/名称/沿用标记及以上摘要，一致。126目标、新95、沿用31、退役210、关系259；无新增图片或record_sources。学习/反馈仍保留原记录归属，不以局部历史加总新进度。
- 主代理本轮定向 SQLite 3 PASS、MySQL5.7 3 PASS，无skip；Reviewer未重复运行。生产备份详情、实际备份隔离恢复、双家庭与原图验收缺项保留实际状态，不改记PASS。

## 执行中增量复核

首个DML事务因额外核验断言失败而回滚。Reviewer只读复核确认两项校验预期需要纠正，不涉及生产代码变更：

1. 退役Review允许 `state_version += 1` 和 `onupdate=utcnow` 引起的 `updated_at` 变化；时间戳须在考虑数据库精度的执行窗口内，其余归属、进度和日期字段逐字段不变。
2. `withdraw_pending` 保留计划项，把精确范围内当前/未来 `pending` 标为 `rescheduled`，允许其更新时间变化。其他计划项及原终态逐字段不变。计划头的总分钟、待办数、最早到期等按撤排和统计刷新合同核对。

增量结论：0个新增阻断，可继续固定清单。保留第一次失败和回滚事实；0031成功与DML结果分别记录。

## 限制

执行前Review不等同于生产执行通过。必须独立执行 `verify_triggers=True`；内置verify只有计数，不能代替逐项身份、日期、计划、原学习/反馈及其他作用域核对。状态漂移后批次恢复可能拒绝执行，不允许强制覆盖或以破坏性downgrade代替恢复。主会话/子代理可比较用量、速度和净收益工具未提供，记 `NOT_MEASURED`。

## 写后证据与文档最终复核

同一只读critical_reviewer复核生产执行结果及17份文档固定快照，结论`APPROVE`，BLOCKER 0 / MAJOR 0 / MINOR 0，信心中高。快照文件位于当前聊天私有产物目录`catalog-final-doc-snapshot.json`，SHA `5f0d8dd679a85ffa4941871b417957aae60a59f028adc4e5f5052f63984eb0bf`，基线和批准修订同上。

- migration/apply/postcommit三份原始结果与Spec/EVD一致：0031、12:50:58提交、126目标/95新/31沿用/210退役/259关系；幂等already_applied且baseline不变。
- Reviewer独立比较after与固定manifest，126个目标名称、科目、沿用身份及历史关系数量匹配；95个新项次数和阶段为0，到期均为2026-12-08；8个待核旧项与before摘要匹配。独立重算原反馈归属摘要，与执行前证据一致。
- 原120学习/449反馈/270关联及748计划项逐字段不变量，由主会话事务内断言和原始结果支持。核验脚本在工具内联执行，未单独留档；Reviewer未独立重放全部原行比较，不能写成独立逐字段复算PASS。Reviewer未重新执行测试、生产查询或写入。
- 早期94queued/1running与后续93queued/1running/1failed是不同采样，文档保留后续validation失败，无状态矛盾。
- 17份文档哈希匹配，链接零断链；实际137 completed/8 active/20 rejected与索引一致。Feature、Behavior、Architecture/ADR、发布、测试与归档正文无已确认冲突。旧拼音草案归档未追认批准。

实际备份隔离恢复、双家庭、原图/缺图内容、完整题库及失败材料验收仍未完成。开发DONE/completed、验收PARTIAL的区分可接受。本节仅忠实落盘Reviewer返回结论，不扩大其验证范围。
