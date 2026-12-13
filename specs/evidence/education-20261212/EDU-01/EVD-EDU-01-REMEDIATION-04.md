---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: draft
owner: EDU-01
---

# EDU-01 独立评审 R1 后的本地修复复验

- Evidence ID 为 EVD-20261212-EDU-01-REMEDIATION-04。依据 [EDU-01-SPEC-02](../../../active/EDU-01-QUESTION-SEGMENTATION.md)、EDU-MP-ARCH-01、EDU-CONTRACTS-02/03、ADR-EDU-00-02/03、EDU-CORE-TEST-01 及[执行分工](../../../education/EDU-SESSION-EXECUTION-20261212.md)。[独立 R1](../REVIEW-EDU-01-IMPLEMENTATION-R1.md) 为 BLOCK，含 1 BLOCKER 和 3 MAJOR。此页不更改原结论。
- 工作区 codex/feat-001-kebiao-mcp，HEAD 25412ff2605562e52ea65b0aff6e299669c12f8b 加未跟踪改动。主会话统一管理暂存与复评。原[03c 清单](implementation-03c.sha256)与实际[21 项送审原件](reviewed-03c/)分别保留，按原路径 basename 加 .txt 重算，21/21，exit 0。原始 EVD、失败和历史摘要不变。
- [本轮 23 项](implementation-04.sha256) SHA-256 `724f62152fd788e8690e9a26860be7fed8275c122db98aff260be7e35333bb38`，包括原 21 路径、location.py 及[增量交接](handoff-04.md)。两份冻结清单内容未改。送审应同时固定本页、旧版原件、诊断清单及依赖。试验为本地 Python 3.12、SQLite 和合成图文，无外部服务调用。实现会话按派单 gpt-6.3-astra / high，无子代理，速度和 token 明细未提供，收益 NOT_MEASURED。
- [运行前依赖 04](dependencies-04.sha256) 与 [复核时依赖 04b](dependencies-04b.sha256) 各 20 项。复核 04 得到 exit 1，变化的三个文件为 mistake_extraction.py、education_checks.py、test_education_mistakes.py。04b SHA-256 `bd6495b3dd6980a49d59a67abaf299438ad44390145d84f1265974a849e601f6`。本域 04 与依赖 04b 联合校验 43/43，exit 0，表示取样时文件相符。不能据此推断运行中导入的具体 05 版本。已请 10 协调 05 或固定版本复评时再跑四个跨域样例。

随后收尾再次核验本域 04 为 23/23，exit 0。依赖 04b 为 19/20，exit 1，05 的 mistake_extraction.py 已从 `68839d64` 更新至 `483f9517`。不重复追逐并行改动，交 10 串行联验。

## 实际命令和结果

```bash
uv run --no-sync pytest -q -p no:cacheprovider tests/integration/test_material_analysis.py -k locator_to_mistake_check --tb=short
uv run --no-sync pytest -q -p no:cacheprovider tests/integration/test_material_analysis.py -k "budget_boundary or continuation_stops or retry_unknown or locator_to_mistake_check" --tb=short
.venv/bin/python -m pytest -p no:cacheprovider -q tests/integration/test_material_analysis.py -k "location or continuation_stops or budget_boundary or locator_to_mistake_check or unsealed or edit_rollback or mixed_subject_image or retry_lease" --tb=short
.venv/bin/python -m pytest -p no:cacheprovider -q tests/unit/test_question_segmentation.py tests/integration/test_material_analysis.py -k "shared_source_cap or location or continuation_stops or budget_boundary or cumulative_call or locator_to_mistake_check or unsealed or edit_rollback or mixed_subject_image or retry_lease or parent_reference or no_visual_answer or question_capacity or target_cap" --tb=short
.venv/bin/ruff check apps/api/src/push_kids/material_analysis/{__init__,models,evidence,service,queries,edits,router,cancellation,access,nodes,execution,books,location}.py apps/api/src/push_kids/agent_processing/question_{validation,extraction}.py tests/{unit/test_question_segmentation,integration/test_material_analysis}.py
.venv/bin/ruff format --check apps/api/src/push_kids/material_analysis/{__init__,models,evidence,service,queries,edits,router,cancellation,access,nodes,execution,books,location}.py apps/api/src/push_kids/agent_processing/question_{validation,extraction}.py tests/{unit/test_question_segmentation,integration/test_material_analysis}.py
D=specs/evidence/education-20261212/EDU-01
sed "s|  .*/|  $D/reviewed-03c/|;s/$/.txt/" "$D/implementation-03c.sha256" | shasum -a 256 --check --quiet
shasum -a 256 --quiet -c "$D/implementation-04.sha256" "$D/dependencies-04b.sha256"
```

1. [首次 Red](review-r1-red.sha256) exit 1，3 失败 1 通过。跨页标错小问和两种可信空白均被遗漏。未知守卫保留。01 改题键和空白后重试 exit 1，1 失败 3 通过，有框空白仍被 05 拒绝，转 05 协同修改。
2. [第二次 Red](review-r1-red2.sha256) exit 1，6 失败 5 通过，26 未选。跨域四例在该阶段通过。失败为预算续点为空、仍返回自动授权、已知项清空后错误 committed、续点后可登记及可发布、真实 04 submit 遇已成功首片和失败未知片拒绝重试。费用测试保留 300 分原账。另有 Starlette 弃用与临时目录清理警告，不作产品失败。
3. 修正后第一次定向 exit 1，18 通过 1 失败，23 未选。05 此时已校验父图示，原合成 Reading 缺失图示，补齐已观察文字并保留漏图、漏页、错父和夹带父答案的拒绝断言。该次中间版未单独固定，不用于最终验收。
4. 10 分配单槽后两文件增量定向 exit 0，**32 通过、30 未选**，5.43 秒，1 条 Starlette TestClient 弃用警告。未选用例不能计入本轮通过数。Ruff 中间版本长行及 SIM102 经格式化和合并条件修复，末次 17 文件 check、format --check 均 exit 0。之前部分实现跑过的 mypy 不作本版结论。

## 风险与证据对应

| R1 / TP | 本地观察 | 尚待复验 |
| --- | --- | --- |
| EDU01-R1-01 / TP01、02 | 同号跨页、题键来源合计 20/21、父干和图示、真实合成上传页框、不同科目只阻断该子、历史物理行、整版独立单元。封口核顺序、缺末片、在途、摘要、版本、过期、编辑、重放和费用 | 03、05 同版本联调与 10 按真实计划提交全片摘要，不能用已成功子集反推 |
| EDU01-R1-02 / TP03 | 真实 QuestionLocator → question_key → prepare_question_checks，显式有框及无框空白各 1 可核，未知为 0，标错子题保留 | 05 依赖变化后的固定版复评，宿主提供可信确认 |
| EDU01-R1-03 / TP04、05 | 保留 R1 实证的 1 LearningRecord 和 1 ReviewItem 副作用记录。当前测试核预算、时间、调用、输入及输出上限，100/101 题和目标容量、续点定位、拒绝迟到结果、部分结果不自动授权或误作已提交。成功补齐并封口的自动授权正例保留 | 本会话未重跑 04 正式写入口，需 04 和独立复评核实零正式副作用及完整成功正例。不能只据材料状态判定解除 BLOCKER |
| EDU01-R1-04 / TP03、05 | 真实 04 submit、操作登记重放、queue_retry、原片预留和发布、终结，验证仅失败定位片、已成功不扣费、尝试上限 3、剩余不足拒入队。保留真实超时 issue 和失败行，未造新续点枚举 | 10 确认暂无新版生产 claim，测试用注入的 enqueue 和模拟领取，新执行器及整链 NOT_RUN |
| TP06、07 | 旧版 Baseline 和旧 UI 差异见 [03 记录](EVD-EDU-01-IMPLEMENTATION-03.md) | 新版全套、实际 66 图、三轮、独立金标、模型效果和付费评测 NOT_RUN |

## 交付与文档核对

主协调要求共享主机降载，未在本轮启动 MySQL、全量 pytest / mypy 或原生套件。架构全量检查、并发数据库复验、旧路径全量及实际执行器均 NOT_RUN。未改数据库架构、共享合同、UI、原生工具或发布脚本。无真实图片、模型费用、提交、上传或部署。新旧版本的文档界限已核对 FEAT-001/016/017、Behavior Catalog、Architecture、Spec 与评审报告，当前文档仍将 Education 标为本地验证、未上线。未发现需要把新规则写成已发布行为的冲突。旧交接要求空白必带图框的描述由本轮增量交接更正。共享正文、独立复评与 ISS/REG 仍由主协调和 10 统一处理。Spec 保持 APPROVED，位于 specs/active，LOCAL_PARTIAL / PARTIAL / NOT_DELIVERED。
