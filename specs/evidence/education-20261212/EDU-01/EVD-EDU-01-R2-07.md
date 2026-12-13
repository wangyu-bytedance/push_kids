---
created: "2026-12-13"
updated: "2026-12-13"
type: evidence
status: draft
owner: EDU-01
---

# EDU-01 R2 失败片与重试范围复验

EVD-20261213-EDU-01-R2-07。按主会话 2026-12-13 交回的 EDU01-R2-01 和 EDU01-R1-04 残项，复核 [EDU-01-SPEC-02](../../../active/EDU-01-QUESTION-SEGMENTATION.md) §3、§8、TP03、04、05，合同 02 / 03 既有行为。基线 25412ff2605562e52ea65b0aff6e299669c12f8b 加未跟踪本域。此前 [06 清单](implementation-06.sha256) 与 [送审原件](reviewed-06/) 逐字节核对 24/24，exit 0。未引入 TARGET-RECOVERY 的新 ER、阶段或接口。

## 开发协议 §8 前提反证，先于本轮生产修改

共同前提是“首个失败原因及现有提案版本可以代表本批全部失败范围和重试资格”。此前一成功一超时的测试支持单一失败分支。合成对照否定了此前提。

- 同一发起人、孩子、输入和授权，原租约内第一片有题，另两片分别超时及触硬限。只交换后两片的片号就改变终止原因，说明首个失败不是全批决策依据。
- 原定位片全部失败时提案版本仍为 0，真实学习 submit → registry → queue_retry([]) 接受该失败片。模拟重新领取后，原片恢复成功使临时 issue 消失。此时输入仍处在重领流程，原先从未登记的片却可获预留。提案时钟及显示用错误不是允许集合。
- 权威路径是同一已授权、已锁输入及该作业的 edu_runs。01 是定位片预留、失败、发布、终结和材料状态的逻辑写入者，04 / 05 界定可重试未决题，10 持有作业与领取。原登录身份、四时钟、媒体、租约与预算依旧独立核验。按 ARC-017/018 不引入第二份授权、额外写入者或另一套计划。修正方向是用所有片的终态判定硬限、保留原始失败与续点，并从实际代际及每片累计领取次数识别已存在的重试集合。新片不得在重领后扩入，已完成的精确重放不得收费。

[Red 版本](review-r2-red.sha256) 按以下真实命令执行，exit 1，3 失败、2 通过、50 未选，1 Starlette 弃用警告。超时在前两例分别丢失 needs_split 和 budget_exhausted，硬限在前对照通过。零题重试成功后额外预留未被拒。故障归类为代码缺陷及覆盖不足。

```bash
.venv/bin/python -m pytest -p no:cacheprovider -q tests/integration/test_material_analysis.py -k "mixed_failures_preserve or zero_question_retry" --tb=short
```

## 实现与定向复验

[独立审查 R2](../REVIEW-EDU-01-IMPLEMENTATION-R2.md) 的结论为 REQUEST_CHANGES，两个 MAJOR。原 R1-01、02 和 03 的正式写入反例已由 R2 核对修复。R2 原有用例不代替本轮新增反例。

- [本域 07](implementation-07.sha256) SHA-256 `9c91c20060f1c9cd528822911e943402915badca8209ce2d8717da9bf769e2a4`，24 项，包含未跟踪代码。相对 06 只改材料 execution.py、test_material_analysis.py、EDU-01 Spec §8 和 §16 及更新日期。[关联依赖 07](dependencies-07.sha256) SHA-256 `bc90f43ea40dabb5770e86267d28bdf0f2eb1827ce857ffaa3f84c259ab55ce8`，含 R2 报告与 04 / 05 / 10 消费方取样，24 项。测前取样，测后 24/24，最终两份合核 48/48，exit 0。
- 终结取非成功片去重后的状态与原因，按固定 Issue 枚举数量加一探溢出。仍在运行、状态无效或失败原因非法均拒绝终结。已有成功片上记录的合法续点优先且复验末题、末来源，不能由另一片覆盖。未有续点时对整组失败及调用者错误求统一原因，预算耗尽、查询预算耗尽、需拆分依次优先于临时错误。原始 timeout 和硬限仍留在各片。无成功题时保持 failed，边界为 0 / null / null。有题时 partial，保留已处理证据。该优先序是同时存在多种硬限时的确定性投影选择，不额外授予任何重试。
- 输入锁内只允许原片号与摘要重领。只要原定位账中存在前一代的片，或任一片已有多次预留，就不能扩展集合。前者覆盖重领前，后者覆盖旧代记录均已转到当前代后的情况。首次正常发现仍可登记多片，已完成的同源片仅重放，无新计费。没有加入新 stage、字段、进程状态或重试入口。
- 零题用例经真实 04 submit 与操作登记、01 queue_retry，测试注入 enqueue 和领取新租约。1 片与 2 片全失败时分别检查重领前、处理中、全部成功后，换摘要和新片均拒绝，每片保持两次调用、20 分预留。先前有成功题的样例也重跑。混合失败验证两种硬限的正反顺序、调用方显式超时、仍有在途片、零题、已有续点、原始账和无正式学习及复习写入。

```bash
.venv/bin/python -m pytest -p no:cacheprovider -q tests/integration/test_material_analysis.py -k "mixed_failures_preserve or zero_question_retry or running_then_mixed or retry_unknown_location or retry_lease or failed_shard_recovery or continuation_stops or budget_boundary or cancel_compares_four or target_completion or only_location_cannot" --tb=short
.venv/bin/ruff check apps/api/src/push_kids/material_analysis/{__init__,models,evidence,service,queries,edits,router,cancellation,access,nodes,execution,books,location,target_completion}.py apps/api/src/push_kids/agent_processing/question_{validation,extraction}.py tests/{unit/test_question_segmentation,integration/test_material_analysis}.py
.venv/bin/ruff format --check apps/api/src/push_kids/material_analysis/{__init__,models,evidence,service,queries,edits,router,cancellation,access,nodes,execution,books,location,target_completion}.py apps/api/src/push_kids/agent_processing/question_{validation,extraction}.py tests/{unit/test_question_segmentation,integration/test_material_analysis}.py
D=specs/evidence/education-20261212/EDU-01
sed "s|  .*/|  $D/reviewed-06/|;s/$/.txt/" "$D/implementation-06.sha256" | shasum -a 256 -c --quiet
shasum -a 256 -c --quiet "$D/implementation-07.sha256" "$D/dependencies-07.sha256"
```

SQLite 合成定向 exit 0，22 通过、36 未选、1 Starlette 弃用警告，5.36 秒。Ruff 两项 exit 0，各 18 文件。不把未选用例、之前的结果或旧版本 MySQL 证明计为当前通过。

## 剩余事项

- 10 管理重测试槽。本轮未执行全量回归、mypy、架构全量、MySQL 并发与查询计划、真实领取、模型或云端恢复、实际图片及三次金标评测、原生或发布。仅为本地修复，不开启生产执行器或自动登记。
- 核对 FEAT-001/016/017、Behavior Catalog、Architecture 对本地验证、默认关闭和既有交付的区分，无新增 API、数据结构、权限、UI 和发布动作。共享文档与 ISS MATERIAL-COMPLETENESS、REG CORE-BOUNDARIES 归主协调统一合并 R2 事实。Spec 保持 APPROVED / active / LOCAL_PARTIAL / NOT_DELIVERED。待主协调固定消费者后组织第三轮独立审查，含两条新反例、原授权与 C01。本轮不自行关闭发现。
- 本域未派子代理或作提交。会话派单 gpt-6.3-astra / high，速度和 token 明细无可核数据，收益 NOT_MEASURED。
