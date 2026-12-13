---
created: "2026-12-13"
updated: "2026-12-13"
type: evidence
status: partial
owner: EDU-03
---

# 07 · 已登记目标清单的零行边界

2026-12-12 至 13 日，EVD-20261213-EDU-03-EMPTY-07，R3。落实主会话核准的[全目标证明细化](../../../education/EDU-SESSION-EXECUTION-20261212.md#全目标证明的终态与恢复边界)，03-TP-03/05。原 04 规则不放宽，10 在已锁且核对 S、input、proposal 后才允许查询真正零行。不是授权或普通题空结果的证明。

- spec_revision [EDU-03-SPEC-02](../../../active/EDU-03-CURRICULUM-RESOLUTION.md) 1a63da6a58f45ce0aec1307beb2bdbc1e48b89deda5278da47f4a46214a7a88f。subject_revision 基线 25412ff2605562e52ea65b0aff6e299669c12f8b 加 [07b](implementation-local-07b.sha256) 6cca51bb0ea527f34572eae104152b975957ad413a9678fb014293e450edc701。含未跟踪的 03 目标表服务、两个测试、Spec 和本域证据。
- [06 原件清单](review-local-06.sha256)修改前 97/97，[封存副本](reviewed-local-06/replay.sha256)复核 97/97。相对 06 仅 education_targets.py +25/-4、test_education_textbook_resolution.py +79/-4 及本 Spec 事实和证据。无新增 API、表、权限、DTO、外呼或反向 import。
- 真实失效在 03 2c68a0cf、10 a3152d0b。隔离 SQLite NOCASE 引入大小写折叠，真实调用默认 read_target_manifest 和 10 _staged，原 ID Input 结果 1/1，异字节 input 为 NotFoundError/空，真正无行 empty 为 NotFoundError/空。原宿主吞掉了不匹配错误。修复后原探针只对 _staged 增加 allow_empty=True，异字节改为 NotFoundError/NotFoundError，其余不变。两次退出 0，均回滚。仅模拟折叠，未运行 MySQL。
- 03 严格校验布尔类型，只有 True 且 SQL 真正无行才返回空。其余逐行核对 S、输入、提案版、序号、主体与标识，保留 401 行溢出拒绝。10 不再批量捕获 NotFoundError，仅冻结前和空计划核验时调用。纯父题以只读 stem/diagram 传递教材上下文，不作为独立支持，不凭父 ID 追加目标。04 使用默认参数。

```bash
.venv/bin/python -B -m pytest -p no:cacheprovider tests/integration/test_education_textbook_resolution.py -k 'target_manifest' -q --tb=line
.venv/bin/python -B -m pytest -p no:cacheprovider tests/integration/test_education_textbook_resolution.py tests/integration/test_education_confirmation.py::test_registered_target_cannot_disappear_from_complete_analysis tests/integration/test_education_end_to_end.py::test_target_plan_cannot_finish_a_staged_prefix tests/integration/test_education_end_to_end.py::test_explicit_zero_target_plan_requires_the_full_sealed_input -k 'target_manifest or registered_target_cannot_disappear or target_plan' -q --tb=short
.venv/bin/ruff check apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py && .venv/bin/ruff format --check apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py && .venv/bin/python -B tools/check_architecture.py && git diff --check -- apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py specs/active/EDU-03-CURRICULUM-RESOLUTION.md
```

[加入参数前](red-empty-07.sha256)第一条退出 1，3 个缺少新关键字的 TypeError，2 passed、44 deselected。加入参数后退出 0，5 passed、44 deselected。[初版 07](implementation-local-07.sha256) 第二条退出 0，11 passed、44 deselected，3.02 秒。第三条的 Ruff 首次报测试建表 SQL 行超长 E501，拆行后 07b 重跑静态命令退出 0，六文件 Ruff、format 和架构 5 策略 299 模块及已跟踪空白检查通过。第二条再跑退出 0，11 passed、44 deselected，3.22 秒。含真实 10 冻结与不完整末片、全显式无目标封口、04 发布和自动遗漏拒绝。[相关依赖](dependencies-07.sha256) 两次联测前后均 23/23，随后 02 模板、04 服务及测试有更新，旧结果不外推。

按变更核对 FEAT-001/017、BHV-003/004/005/014/022/032、架构、UI05 和发布手册。未引入 UI、导航、主题、迁移或用户权限改变，公共事实由主会话及 10 合并。未启动 mypy、全仓重套、MySQL 或原生检查。真实模型、MCP、材料、云交付 NOT_RUN。00 文本入口仅做只读追溯，02 按真实来源 ID 判据的改动另记。保持 APPROVED / LOCAL_PARTIAL / specs/active，独立 R3 待依赖稳定。
