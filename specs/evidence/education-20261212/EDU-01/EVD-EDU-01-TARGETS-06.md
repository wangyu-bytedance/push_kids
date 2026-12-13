---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: draft
owner: EDU-01
---

# EDU-01 目标清单及自动写入资格复验

EVD-20261212-EDU-01-TARGETS-06，沿 [EDU01-R1-03](../REVIEW-EDU-01-IMPLEMENTATION-R1.md) 和 04 完整性缺陷验收 [EDU-01-SPEC-02](../../../active/EDU-01-QUESTION-SEGMENTATION.md) TP03、04、05。主会话 2026-12-12 核可收紧现有 finish_analysis / get_authorization 两个内部方法，10 确认原始生成计划只在同一有效租约中使用，04 每片核 03 清单。遵守 EDU-CONTRACTS-02/03、[执行分工](../../../education/EDU-SESSION-EXECUTION-20261212.md)，保持原能力关闭、无新增表或权限。

## 版本

- HEAD 25412ff2605562e52ea65b0aff6e299669c12f8b，codex/feat-001-kebiao-mcp，本地未提交。[05 原件](reviewed-05/) 对照 [05 清单](implementation-05.sha256) 23/23，exit 0。前次 C01 与更早 Red / EVD 均保留。
- [06 本域](implementation-06.sha256) 24/24，SHA-256 `78d80b72d92ae689db877650742ebd9dae1d21c16b2b79dca2113dd804390241`。相对 05 仅变更 service.py、execution.py、test_material_analysis.py、Spec §9 和 §16，新增内部 target_completion.py。此页单独绑定。
- [06 依赖](dependencies-06.sha256) SHA-256 `caa441cb5e8b267a70e16c7d7bc8593319136d0e3eaec7f30225a3b479bb1868`。定向复验前后 22/22，exit 0。其后整理证据时再核 20/22，exit 1，04 仍改动 learning/education_service.py 和 test_education_confirmation.py。记录测试时版本，后续复评应重核合版。

## 宿主职责与限制

1. 10 负责在实际生成阶段核完整结束，先于 resolve 和 stage 备好独立完整的每题有序目标计划，核对定位全版、子题与共享父边、所有应答、输入版本、片序和真实阶段结果。每片至多 20 题和 20 目标，累计不超过 400。一个题可有多个目标，题目覆盖齐全不证明没有漏末目标。共享父题的合法来源也不能再当一个独立单元。若原始计划缺失、重启丢失、仅有已落库前缀或未逐片核完，禁止传 verified_targets。未完成的计划无法仅由 runs 的完成摘要逆推，恢复该原计划需 00 另行确认承载。此版不实现跨重启续封。
2. 原锁事务内实际 stage_target、publish_aggregates、finish_analysis。10 校对原计划、成功结果和 03 原始清单一致后，传 `verified_targets=tuple((ordinal, subject_id, target_id), ...)`，保持跨科原序。01 复核原租约、定位、错误、续点、取消时钟及有序三元组，原 edu_runs 写 target_complete，shard 为 p+1，generation 为已核 attempt，所有用量为零，旧预留不冲销。SHA-256 覆盖 UTF-8 紧凑 JSON 数组 `["target_complete",family_id,child_id,actor_id,batch_id,input_id,revision,digest,job_id,attempt,p+1,N,manifest]`。不新增独立封口路由或通用 stage 参数。
3. 没有可信清单的自动批次保持 partial / not_checked，不授予自动资格。空 tuple 还需已完成定位且每个物理题都明示 no_learning_target，此时只留完成记录，保留无目标提示且不授自动。缺结果不得解释为空。04 在每个自动写入事务中先核完整发布，再以 `target_manifest=原始清单` 调 get_authorization，同锁核阶段状态、原 job 及代际、当前提案和摘要。手动路径不新增清单要求。
4. 01 仅校验受信调用方提供的终态并绑定后续复验。01 不导入知识或学习 ORM，也不能从三元组本身辨别宿主是否漏交了尚未登记的结果。10 的真实生成及执行器验证仍必需，自动开关保持关闭。

10 随后交付 bootstrap/analysis_completion.py 的 freeze_learning_targets / publish_learning_targets 两个内部落点，回报两项合成回归通过，本会话未重复运行。[交接额外取样](dependencies-06b.sha256) 含该文件，SHA-256 `1539fdebcaba39937da90de9731b8aa2283e771344df7ecab26572f4b919692c`，与 06 本域合计 47 项取样核验 exit 0。此取样供统一复评，不能替换前述实测版本。已向 10 提示共享父干目标的额外核对点。03 以物理来源题主校验目标，10 的独立题全集排除纯共享父题，应实测跨页小问使用父干作为支持证据时的覆盖比较，不能借用父作答或改写来源归属。

## 真实命令

```bash
.venv/bin/python -m pytest -p no:cacheprovider -q tests/integration/test_material_analysis.py -k only_location_cannot_authorize --tb=short
.venv/bin/python -m pytest -p no:cacheprovider -q tests/integration/test_material_analysis.py tests/integration/test_education_confirmation.py -k "target_completion or only_location_cannot or retry_unknown_location or worker_only_auto or registered_target_cannot or partial_analysis_is_never or auto_refuses_ready or automatic_receipt_resume" --tb=short
.venv/bin/ruff check apps/api/src/push_kids/material_analysis/{__init__,models,evidence,service,queries,edits,router,cancellation,access,nodes,execution,books,location,target_completion}.py apps/api/src/push_kids/agent_processing/question_{validation,extraction}.py tests/{unit/test_question_segmentation,integration/test_material_analysis}.py
.venv/bin/ruff format --check apps/api/src/push_kids/material_analysis/{__init__,models,evidence,service,queries,edits,router,cancellation,access,nodes,execution,books,location,target_completion}.py apps/api/src/push_kids/agent_processing/question_{validation,extraction}.py tests/{unit/test_question_segmentation,integration/test_material_analysis}.py
D=specs/evidence/education-20261212/EDU-01
sed "s|  .*/|  $D/reviewed-05/|;s/$/.txt/" "$D/implementation-05.sha256" | shasum -a 256 -c --quiet
shasum -a 256 -c --quiet "$D/implementation-06.sha256"
shasum -a 256 -c --quiet "$D/dependencies-06.sha256"
```

[真实 Red](review-target-red.sha256) exit 1，1 失败、47 未选。仅完成定位的自动批次没有任何目标证明，旧 get_authorization 仍允许自动。修改后两文件定向 exit 0，15 通过、87 未选，4.34 秒，1 条 Starlette 弃用警告。Ruff 两项均 exit 0，18 个文件。

- 本域检查缺证明、错误次序、缺尾、变科、重复、大小写、0 / 400 / 401、代际变更、事务回滚、零计费及仅恢复定位时拒绝自动。内部三元组用于隔离材料参与者验证，不作真实生成计划证据。
- 04 合成 SQLite 路径执行了真实 stage → publish → finish → auto_confirm。两目标同聚合的完整例回读两题两来源。缺成员或自动写前错序时拒绝，未写 LearningRecord 和 ReviewItem。预算与超时中止保持无正式写入。此轮不宣称已通过正常生产任务领取或外部模型识别。
- 未执行全套、批量 mypy、MySQL、真机、真实 66 图、三次模型评测、付费、迁移或发布。FEAT-001/016/017、Behavior Catalog、Architecture 旧交付事实与新能力默认关闭的界限仍适用，未改 UI、路由或部署流程。主协调合并共享文档并组织复评。本版不得自行消除原 BLOCK。保持 APPROVED / active、LOCAL_PARTIAL、PARTIAL、NOT_DELIVERED。
