---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: partial
owner: EDU-03
---

# 成员与考点分页增量 02

EVD-20261212-EDU-03-PAGING-02。2026-12-12 上海时间。10 转 04 的接线请求，补齐 [EDU-03-SPEC-02](../../../active/EDU-03-CURRICULUM-RESOLUTION.md) §9、03-TP-03/05 和 EDU-CONTRACTS-02 §3、§8、§9.1 已批读取。02 表示本地实施版本，批准版本和权限不变。R3，独立增量评审 NOT_RUN，active / PARTIAL / NOT_DELIVERED。

## 两次独立快照

- 基线 HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b` 加共享工作区。编辑前 [01 原送审清单](review-local-01.sha256) 25/25 一致，清单 SHA-256 `882079ada781e992ee9514a4c8d6f631b45caa780830f3ce55bbcb1c48b37c4c`。变更前的 education_targets.py、test_education_textbook_resolution.py、EDU-03-CURRICULUM-RESOLUTION.md 三份原件保留在 reviewed-local-01，按逐字节 SHA 校验。[01 复原清单](reviewed-local-01/replay.sha256)只将这三条路径指向留存副本，其余引用原文件。旧审查不得覆盖 02。
- subject_revision 为 [02 本地代码及测试清单](implementation-local-02.sha256)，清单 SHA-256 `58f88f6258e9e0c8e0865303b9dd87decc00a779722d88e5bf82782a3d3ee04c`。两份未跟踪文件相对 01 的增量为 education_targets.py +205/-2，test_education_textbook_resolution.py +110/-0。其余四个注册路径哈希不变。当前 Spec SHA-256 `9a346c0adb7153342c5e7f36a4da9386018ceb511d4aae54310b63e7eb67bc40`。新增证据单列于 review-local-02.sha256。
- [02b 定向验证依赖](dependencies-page-02b.sha256) SHA-256 `ca000be77003e6354b3848235f19570ca49b40ae462304a469da0ec5fbca7d60`，21/21 在运行前后相同。包含 04 的调用方和现有聚合测试，03 未修改其文件。

## 接线与边界

- knowledge.education_targets 提供 read_support_page 和 read_points_page。输入为已授权科目、input_id、proposal_revision、1..400 个不同目标、页长 1..50、可空全序 after 元组。返回 (key, value) 序列，至多 limit+1。04 负责平台游标绑定、可见性和页面字节预算，按实际给客户端的末个键续取。04 经 01 核对来源对应的物理题行和题序。
- 成员按 reading_order、target_id、point_code 或空串、source_id、support_id 升序，绝不加载 proposal 或 resolution。考点按 code、support_group、target_id 升序，一个目标同一组的多条支持先在库内聚合，再限制页长并只回读窗口内的 proposal。来源原顺序保留。每次读在一个 SQL 中校验完整目标集合、归属、版本及锚点，同时覆盖空页。字符串按 UTF-8 字节顺序。部分页无提交授权，真实写前仍使用原完整边与内容、候选、版本、授权检查。
- 04 已在 aggregate_view 消费这两个接口。没有新增 DTO、表或索引，没有改 01/04、全局接线、UI05、工具准入、正式记录或发布规则。现有 Feature、BHV、Architecture、UI 和发布边界不变。共享正文由 10 合并时标明分页只服务展示。
- 主要风险为大目标集内排序和分组的耗时。入口限制 400 目标，单目标最多 20 组 × 20 来源。实际 MySQL 5.7 排序、执行计划、全链 SELECT 数与传输开销由 04/10 联验。未将 SQLite 的单次函数查询数外推为整个 API 的查询数。

## 复现与结果

```bash
shasum -a 256 -c specs/evidence/education-20261212/EDU-03/reviewed-local-01/replay.sha256
uv run --frozen pytest tests/integration/test_education_textbook_resolution.py -q --tb=short
uv run --frozen pytest tests/integration/test_education_textbook_resolution.py -q --tb=short -k member_pages
uv run --frozen pytest tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py tests/integration/test_education_confirmation.py::test_aggregate_source_edges_and_draft_clock -q --tb=short
shasum -a 256 -c specs/evidence/education-20261212/EDU-03/dependencies-page-02b.sha256
uv run --frozen ruff check apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py && uv run --frozen ruff format --check apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py && uv run --frozen mypy apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py --follow-imports=silent && uv run --frozen python tools/check_architecture.py && git diff --check -- apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py specs/active/EDU-03-CURRICULUM-RESOLUTION.md
```

- 本轮是为原完整读取补充受限展示投影，采用结构性 Baseline。旧实现 integration 退出 0，5 passed，2.59 s。没有将缺接口的导入错误当 Red。新增分页后 8 passed，3.61 s。旧送审复原清单 25/25 一致。
- 400 目标连续遍历 1598 条成员关联和 1197 组考点。覆盖多来源、同码不同组、大小写、空考点、末页、伪造/跨目标锚点、陈旧/缺失目标、家庭、孩子、科目与页长。每页仅 1 次 SELECT，最多 51 项。首、续页 SQLite EXPLAIN QUERY PLAN 均断言 edu_targets 与 edu_support 使用索引搜索，未扫整表。另查 MySQL 方言编译有 LIMIT。专项退出 0，1 passed，7 deselected，1.47 s。
- 首次 Ruff 检查 E501 一项，首次 mypy 报锚点 SQL 类型推断一项，分别缩短注释与标注 ColumnElement[bool] 后复测。最终上列静态命令退出 0，6 个文件 Ruff 与格式、4 个源码 mypy、架构 5 policies / 287 modules 以及 git diff --check。未跟踪文件另以 SHA 和 Ruff 验证。
- 联合 04 的现有 test_aggregate_source_edges_and_draft_clock 首次 pytest 退出 0，41 passed，8.08 s。[依赖 02](dependencies-page-02.sha256)复核发现 04 education_service.py、01 material_analysis/service.py 有并行变化，组合命令退出 1。按 02b 重新运行退出 0，41 passed，5.82 s，依赖 21/21 保持一致。所有 pytest 运行各有同一条 Starlette TestClient 的 httpx 弃用提示。
- 上次 263 例只属上一版本。此次未跑其他跨域全量回归、真实资料/供应商、真机、MySQL、独立审查、部署和上传。旧版其他未验项见 [01 实施证据](EVD-03-IMPLEMENTATION-01.md)。
