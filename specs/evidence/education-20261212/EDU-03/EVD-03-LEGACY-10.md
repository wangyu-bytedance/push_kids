---
created: "2026-12-13"
updated: "2026-12-13"
type: evidence
status: partial
owner: EDU-03
---

# 10 · 已检查的 0035 旧库清理隔离

EVD-20261213-EDU-03-LEGACY-10，10-TP-03。按 10 的 R2 配套请求，保留[原清理兼容职责](../../../education/EDU-SESSION-EXECUTION-20261212.md#原有档案和家庭清理的兼容落点)。[EDU-03-SPEC-02](../../../active/EDU-03-CURRICULUM-RESOLUTION.md) c38b09db3f95fdcb2c05aaae2d905bec03ed8aac9c7fa71321960929da856514。版本 25412ff2605562e52ea65b0aff6e299669c12f8b 加[六文件](implementation-local-10.sha256) 16b8c2e0328ac8d9ed1066c9f110d080c7bb8ff69fe175ea6a17ab83b4863848。[09 原清单](review-local-09.sha256)及[封存原件](reviewed-local-09/replay.sha256)修改前后分别核实 143/143。

本域仅 tests/integration/test_education_textbook_resolution.py 的 test_legacy_schema_purge_never_touches_expansion_tables 改动 +29/-6，SHA d42280d6354cff63b6ae7015235efbda3c0bf2bfb52f844f9264ad9334ab2d7b。Spec §9、§16 补测试落点及 09/10 记录。没有改业务、工厂、迁移脚本、其他测试、前端或任何就绪机制。

旧夹具从未启动的 app 工厂取得会话后改写标志，再为监听事件主动开启连接，混淆了未完成首检和已确认的旧版库。现在仅向 tmp_path 一次性 SQLite 文件执行 Alembic upgrade 至 20261212_0035，确认实际版本和没有 edu_ 表。检查后直接监听独立引擎，使用裸 Session 标明旧模式，禁用自动开启事务。整户与单档两次调用均无 SQL，未开启事务。另一个现有正例仍在已启动的测试应用中核对冻结范围、隔离、支持边先删、故障回滚及重复执行。

```bash
.venv/bin/python -B -m pytest -p no:cacheprovider tests/integration/test_education_textbook_resolution.py::test_legacy_schema_purge_never_touches_expansion_tables tests/integration/test_education_textbook_resolution.py::test_purge_only_frozen_scope_deletes_edges_first_and_rolls_back -q --tb=short
.venv/bin/ruff check apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py && .venv/bin/ruff format --check apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py && .venv/bin/python -B tools/check_architecture.py && git diff --check -- apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py specs/active/EDU-03-CURRICULUM-RESOLUTION.md
```

- [改前基线](baseline-10.sha256)，database.py dfab708b，第一条退出 0，2 passed，0.35 秒，已有弃用警告一条。问题在夹具的就绪前提，未声称产品出现 Red。
- [改后同版](dependencies-10.sha256)第一条退出 0，2 passed，1.00 秒，依赖 44/44，实施 6/6。旧库迁移另产生两条 SQLite 日期适配弃用警告。
- [宿主过渡版本](dependencies-10b.sha256)第一条退出 0，2 passed，0.95 秒，依赖 43/44，database.py 从 ab2869cc 切换到带 after_begin 检查的实现。该次不能归为稳定版本。
- [就绪检查已接入版本](dependencies-10c.sha256) database.py 41959cd3cde142b706ce4d0e8d18666ed0d2e25ac4309eb97e31aa6b1eeeb11c，第一条退出 0，2 passed，1.23 秒，3 条既有弃用警告，依赖 44/44。只覆盖两条清理路径，首检和失效后拒绝业务事务由 10 独立核对。
- 第二条退出 0，六文件 Ruff、format、架构 5 策略 299 模块和已跟踪空白检查通过。对照 09 封存副本另查未跟踪文件实际差异。

未产生新的业务、UI、上线或权限事实。FEAT-001/017、行为目录、架构、UI 与发布说明仍沿用已核本地状态和 0035 兼容边界。全套、MySQL、真实资料、真实删除、云迁移与交付 NOT_RUN。新归档证明及最终 R3 未启动。EDU-03 仍为 APPROVED / LOCAL_PARTIAL，保留 specs/active。
