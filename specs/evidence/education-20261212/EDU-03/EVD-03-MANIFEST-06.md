---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: partial
owner: EDU-03
---

# EDU-03 · 已登记目标的完整清单

EVD-20261212-EDU-03-MANIFEST-06。风险 R3。主会话 2026-12-12 明确核准[全目标发布与既有根取消的必要细化](../../../education/EDU-SESSION-EXECUTION-20261212.md#全目标发布与既有根取消的必要细化)。本增量仅负责目标清单，03-TP-03/05，与 04 发布漏片和 EDU01-R1-03 的整批完整性同根。独立复核待主会话统筹。

## 审查范围

- spec_revision [EDU-03-SPEC-02](../../../active/EDU-03-CURRICULUM-RESOLUTION.md) 88e70aef12812675bf2a93825868933d0c149511fd747b16549d38935bc00d66。subject_revision 基线 25412ff2605562e52ea65b0aff6e299669c12f8b 加 [06 六文件](implementation-local-06.sha256) 2cade309bbdf70938c87a18b4d20a6c209194ef1fd419d5a9b887c1963c72c14。未跟踪的两个测试、education_targets.py、Spec 和本域证据纳入 review-local-06.sha256。
- 修改前核对 [05 清单](review-local-05.sha256) 4598dfad1641a1bcf70cf8aa3b17253d1ee4b9899c137ccae3128ebdcfe6f348 为 81/81，封存六文件与 Spec 原字节，[05 重放](reviewed-local-05/replay.sha256) 81/81。相对原件 git diff --no-index --numstat 为 knowledge/education_targets.py +73/-1、tests/integration/test_education_textbook_resolution.py +156/-0。其余四文件不变。本 Spec §9、§16 更新实际范围与未决条件，不改旧评审和验收门槛。
- 旧 read_ordinals 只核对请求给出的目标，编辑和手动选择仍须允许子集。新 read_target_manifest 只能由已核授权并锁定输入的服务端传入 family_id、child_id、input_id、proposal_revision，不能传目标子集或科目过滤。复用 uq_edu_targets_order，按 ordinal 一次查询最多 401 个窄行，强制 1..400 且顺序从 1 连续。原始 S、输入及主体标识按原字节核对，保留大小写。以左连接保留异常科目，科目与档案不符时拒绝整批。无需新 DTO、权限、表、迁移、材料域 import 或独立事务。
- 04 在发布阶段核对科目与各科 ID 的数量和集合，按清单重建原序，自动阶段对所有有效成员比对后再筛可自动项。主会话 2026-12-12 明确排序政策允许完整但乱序的传参。全科目、全成员各出现一次，展示、聚合、收据和分片均按服务器原序重建，04 保留逆序正例。03 无权修改 04 的编辑、手动或自动策略。连续前缀无法证明未入库的最后一个阶段已产出，10 和 01 须在同一输入锁下核对预期阶段、成功状态、续点与实际产出。执行器保持关闭，06 只应接收全批证明。

## 反例及复现

[修改前版本](pre-manifest-06.sha256)。以下命令在 04 旧版 e8bf10ce 和 03 旧版 62dc5eb1 下退出 0，输出 staged 2, supplied 1, published groups 1，构成真实行为失败。04 接入后原命令退出 0，输出 omission rejected。两次均为合成 SQLite，零正式学习与复习行，外层回滚。未调用模型、外部工具或真实数据。

```bash
PYTHONPATH=apps/api/src .venv/bin/python -B - <<'PY'
from tempfile import TemporaryDirectory
from pathlib import Path
from fastapi.testclient import TestClient
from push_kids.bootstrap.app import create_app
from push_kids.platform.config import Settings
from push_kids.learning.education_service import publish_aggregates
from push_kids.material_analysis.contracts import ActorScope
from push_kids.platform.errors import ConflictError
from tests.integration.test_education_textbook_resolution import (
    Child, scope_for, seed, stage_target, EducationTarget, count, assert_no_formal_writes,
)
with TemporaryDirectory() as folder:
    app=create_app(Settings(PUSH_KIDS_ENV="test",PUSH_KIDS_DATABASE_URL="sqlite:///:memory:",
        PUSH_KIDS_MEDIA_ROOT=Path(folder),PUSH_KIDS_AI_PROVIDER="test",
        PUSH_KIDS_RUN_WORKER=False,PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=False))
    with TestClient(app),app.state.database.session_factory() as db:
        c=Child(family_id="family-test-a",name="合成")
        db.add(c); db.flush()
        scope=scope_for(db,{"id":c.id})
        actor=ActorScope(family_id=scope.family_id,child_id=scope.child_id,actor_id="local")
        args=seed(db,scope)
        stage_target(db,scope,**args)
        second=dict(args,ordinal=2)
        for key in ("target","result"):
            second[key]=args[key].model_copy(update={"target_id":"a"})
        stage_target(db,scope,**second)
        assert count(db,EducationTarget)==2
        try:
            result=publish_aggregates(db,actor,input_id="input",batch_id="batch",revision=1,
                proposal_revision=1,target_ids_by_subject={scope.subject_id:["t"]})
        except ConflictError:
            print("omission rejected")
        else:
            print("staged 2, supplied 1, published groups",len(result))
        assert_no_formal_writes(db)
        db.rollback()
PY
```

## 运行记录

```bash
.venv/bin/python -B -m pytest -p no:cacheprovider tests/integration/test_education_textbook_resolution.py -k target_manifest -q --tb=short
.venv/bin/python -B -m pytest -p no:cacheprovider tests/integration/test_education_textbook_resolution.py tests/integration/test_education_confirmation.py::test_registered_target_cannot_disappear_from_complete_analysis tests/integration/test_education_confirmation.py::test_split_uses_real_member_ids_and_original_order tests/integration/test_education_confirmation.py::test_parent_content_overlay_survives_exclusion_and_confirm tests/integration/test_education_confirmation.py::test_worker_only_auto_confirms_authorized_existing_equivalents -q --tb=short
.venv/bin/python -B -m pytest -p no:cacheprovider tests/integration/test_education_textbook_resolution.py tests/integration/test_education_confirmation.py::test_registered_target_cannot_disappear_from_complete_analysis -k 'target_manifest or registered_target_cannot_disappear' -q --tb=short
.venv/bin/ruff check apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py && .venv/bin/ruff format --check apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py && .venv/bin/python -B tools/check_architecture.py && git diff --check -- apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py specs/active/EDU-03-CURRICULUM-RESOLUTION.md
```

1. [增量测试引入时](red-manifest-06.sha256) 第一条退出 1，2 failed、44 deselected，均为新函数缺失的 AttributeError。真实漏传发生在上方 04 发布探针。首版函数加入后第一条退出 0，2 passed、44 deselected。再增加版本隔离和标识保真用例。
2. 第二条退出 0，53 passed、1 条 Starlette 弃用警告，13.38 秒。[相关依赖](dependencies-manifest-06.sha256) 前后 18/18 相同。含 03 集成文件及 04 发布漏传、自动确认前成员消失、手动拆分、编辑、已核授权自动确认。合成 21 项中只给 20 项时，read_ordinals 仍可供局部编辑，清单读出 21 项。400 项跨科列投影只发 1 条 SQL，SQLite EXPLAIN 命中索引，无目标表全扫或临时排序，不取目标正文、查证内容或支持边。401 项、跳号、零序号、外档末项、非法标识拒绝。MySQL 只验证 SQL 方言编译。
3. 第二条运行完后 00 改动 content_contracts.py。第三条在[交接依赖](dependencies-06-handoff.sha256) ab0f8c517d4b08e4db5e3cc445d16a410f42ded8d282a8ef231e58ed952e0559 下退出 0，5 passed、44 deselected，1.45 秒，前后 47/47 相同。仅覆盖 3 个清单用例与 04 的漏传、自动两分支。没有把两次测试相加，亦未将 00 的新数学规则视作通过独立复评。
4. 最后一条退出 0，六文件 Ruff 与格式通过，架构 5 策略 298 模块，已跟踪 diff 空白检查通过。未跟踪文件另核内容哈希和格式。按资源协调未再启动 mypy、全量 pytest、MySQL 实例或原生检查。

## 排序澄清后的对照

04 服务、04 测试及 10 端到端测试在上述五项结束后又有更新。主会话明确完整逆序输入可按登记原序重建后，以[额外起跑版本](dependencies-06-order.sha256)只核对漏传和原序相关分支。

```bash
.venv/bin/python -B -m pytest -p no:cacheprovider tests/integration/test_education_confirmation.py::test_registered_target_cannot_disappear_from_complete_analysis tests/integration/test_education_confirmation.py::test_split_uses_real_member_ids_and_original_order tests/integration/test_education_confirmation.py::test_aggregate_source_edges_and_draft_clock -q --tb=short
```

退出 0，4 passed、1 条 Starlette 弃用警告，1.23 秒。前后 46/47，变化文件为 learning/education_service.py。该次结果不证明 04 后续版本通过，不延长联测追逐其他会话改动。最终联合复评须等对应依赖冻结。

## 交接与生命周期

本增量已核对 FEAT-001/017、BHV-003/004/005/014/022/032、架构、UI05 与发布手册。未发现新 API、权限、UI、主题或迁移事实变化。个人知识仍须父母明确确认，未将目标清单视为授权。主会话与 10 统一合并共享事实和 ISS。本域只更新具名 Spec 与 EVD。仍需 10 完整产出证明、00/02 共同前提和独立 R3。TP-06/07、云交付、上传、真实资料、模型与 MCP 评测 NOT_RUN。Spec APPROVED / LOCAL_PARTIAL，留在 specs/active。
