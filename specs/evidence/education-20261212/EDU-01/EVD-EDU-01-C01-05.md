---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: draft
owner: EDU-01
---

# C01 原批次传递

EVD-20261212-EDU-01-C01-05 续 [R1 修复候选 04](EVD-EDU-01-REMEDIATION-04.md)。基线 codex/feat-001-kebiao-mcp @ 25412ff2605562e52ea65b0aff6e299669c12f8b，本地未提交。按主会话 2026-12-12 对 C01 中断根取消的既有职责核定及 10 转达的 04 具名钩子约定实施。适用 [EDU-01-SPEC-02](../../../active/EDU-01-QUESTION-SEGMENTATION.md) TP05、EDU-CONTRACTS-03 和原四版本 CAS。未发现冻结合同规定内部 cancel_drafts 形参。无客户端、权限或 ER 修订。

[23 项现版清单](implementation-05.sha256) SHA-256 `a1355f4cc225030d6e6e13fa434812c5d5012dbeb09180ea3527cfef899f3750`。相对 [04](implementation-04.sha256) 仅 edits.py、cancellation.py、router.py、test_material_analysis.py 和自身 Spec §16 变化。[04 原件](reviewed-04/)复制后按 basename 加 .txt 核验 23/23。旧版 03c 和历次 Red 不变。[关联依赖取样](dependencies-05.sha256) SHA-256 `8c736517074adc3dbb6d195993f257a4df436c9dd4e335e7246781d700a6af7f`，各域仍在并行修改，不能视为整链通过版本。

## 接口与职责

取消、改题分别在原有版本保护和同一事务中调 `cancel_learning(db, scope, input_id, proposal_revision, batch_id=原输入.submission_id)`。原四个位置参数保持，batch_id 是必填关键字，来自已核批次的持锁旧输入。原错题分支仍用四参数。01 不读取学习或操作表，不接入新权限或额外根查询。04 消费原批次，以同一发起人的既有关联读取中断的确认根。10 固定注入受限登记服务，复用 page_roots 的 row_ids 有界过滤，每页不超过 50 项。

## 本地合成证据

```bash
.venv/bin/python -m pytest -p no:cacheprovider -q tests/integration/test_material_analysis.py -k "cancel_compares_four or edit_rollback" --tb=short
.venv/bin/python -m pytest -p no:cacheprovider -q tests/integration/test_education_confirmation.py::test_cancel_pending_marks_real_open_aggregate_and_draft_stale tests/integration/test_education_confirmation.py::test_c01_cancel_cannot_leave_unreachable_pending_root tests/integration/test_education_end_to_end.py::test_education_http_contract_and_cancellation --tb=short
.venv/bin/ruff check apps/api/src/push_kids/material_analysis/{__init__,models,evidence,service,queries,edits,router,cancellation,access,nodes,execution,books,location}.py apps/api/src/push_kids/agent_processing/question_{validation,extraction}.py tests/{unit/test_question_segmentation,integration/test_material_analysis}.py
.venv/bin/ruff format --check apps/api/src/push_kids/material_analysis/{__init__,models,evidence,service,queries,edits,router,cancellation,access,nodes,execution,books,location}.py apps/api/src/push_kids/agent_processing/question_{validation,extraction}.py tests/{unit/test_question_segmentation,integration/test_material_analysis}.py
D=specs/evidence/education-20261212/EDU-01
sed "s|  .*/|  $D/reviewed-04/|;s/$/.txt/" "$D/implementation-04.sha256" | shasum -a 256 -c --quiet
shasum -a 256 --quiet -c "$D/implementation-05.sha256"
```

- 注入观察回调，核实事务、actor、原物理输入、提案版本和批次实际传参。[初次诊断](review-c01-red.sha256) exit 1，两处均未传批次，最初测试按五位置参数假设。10 明确保留原四参和具名批次后，更新测试并在改生产代码前重测，[具名版本 Red](review-c01-red2.sha256) exit 1，2 失败、45 未选，实参关键字为空。
- 同命令修复后 exit 0，2 通过、45 未选、1 Starlette 弃用警告。包括各版本变化无回调、停止失败整次回滚、编辑失败回滚、成功重放无二次回调及旧输入身份。Ruff 两项均 exit 0，17 文件。两版文件清单核验均 exit 0。
- 初次依赖取样时 04 和 10 仍在接线，之后核验 05 清单 exit 1，bootstrap、操作登记、学习服务、确认测试共 4 项变化。改用[接线后 05b 依赖](dependencies-05b.sha256)，SHA-256 `7c527d12fd090b972cf1fc3cf46be01fb4a55de136601feb87cd0917890a2173`，20/20 测后核验 exit 0。10 已固定注入 confirmLearning 登记服务，04 已接 batch_id 及 registry。上述第二条定向命令 exit 0，3 通过、1 Starlette 弃用警告。合成 SQLite 验证实际 04 草稿失效、中断根取消后可发现、未决行被拒、无正式学习写入和 10 HTTP 取消重放。此轮未执行全量套件、mypy、MySQL、原生、付费与发布。
- 对照 FEAT-001/016/017、Behavior Catalog、Architecture 与 04 既有核对，未新增对外行为或改动 UI、发布配置。协调方维护共享文档和新上下文复评，R1 BLOCK 保留。Spec APPROVED / active，LOCAL_PARTIAL / PARTIAL / NOT_DELIVERED。
