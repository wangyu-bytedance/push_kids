---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: partial
owner: EDU-03
---

# 教材查证和家庭定义的本地实施记录

- EVD-20261212-EDU-03-IMPLEMENTATION-01，R3。验收 PARTIAL，交付 NOT_DELIVERED，独立评审 NOT_RUN。原[基线和阻断](EVD-03-BASELINE-01.md)只记录合同冻结前的情况。
- spec_revision 为 [EDU-03-SPEC-02](../../../active/EDU-03-CURRICULUM-RESOLUTION.md)、EDU-MP-ARCH-01、EDU-CONTRACTS-02、ADR-EDU-00-02、EDU-CORE-TEST-01。按[执行记录](../../../education/EDU-SESSION-EXECUTION-20261212.md)的集中批准和两次路径核对实施。[批准文本](approved-03-spec-02.txt) SHA-256 为 `f4ae0c9912c8415c199e7f79ca1b3550f43ad78c4b27eb56d3dd619970bdea4c`。当前 Spec 只回填进度、落点和证据，SHA-256 为 `4c2b64e967f4ddf6e1e54c9d46d823fc2f4efbdec56a2e244692110b15b243bc`。
- subject_revision 为分支 codex/feat-001-kebiao-mcp，HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b` 加共享工作区。[实施前](implementation-inputs-01.sha256)与[六个实现和测试文件](implementation-local-01.sha256)分列。后者清单 SHA-256 为 `0c544fa06d725310a9ac0a5942eab5aee9ed1b5b81703ec6849b12f301b30e6c`，含未跟踪的 education_targets.py 和两个新测试。其他会话的变更未纳入 03 代码归属。[复测依赖](dependencies-local-02.sha256)清单 SHA-256 为 `6e2c70483c39aec9e4e9328adfadff3a370f24917e21ce967f0b71c70c1c5c79`。
- 2026-12-12 上海时间，本地 Bash，uv 0.9.18、Python 3.12.11、pytest 8.4.2。合成题、模拟 HTTP transport、测试数据库和临时媒体。没有使用正式环境、真实材料、联网模型、真实 MCP 或付费调用。测试的同一条 warning 为 Starlette TestClient 的 httpx 弃用提示。

## 范围与可核结果

| 测试点 | 证据与局限 |
|---|---|
| 03-TP-01 | 两科合成用例连词成句、数线段实际调用 PublicDirectory.read 各一次，同实例重复解析命中本地已核快照。无需旧词表。入口是本地端口，未对真实 MCP 发目录请求。 |
| 03-TP-02 | 完整空目录、同版完整但无匹配、缺章、错版、部分页、来源漂移、超时、无准入源、预算、缺证据、恶意或重复游标分别断言。未核范围无教材资格。 |
| 03-TP-03 | 错题键、跨题借引、目标不全、宽泛目标、无关或否定引文、同定位错版、跨段拼接、跨租户、陈旧教材及支持边损坏均有反例。一个无效目标不丢另一个有效目标。候选菜单由 04 和执行器接线后另核。 |
| 03-TP-04 | 旧课次工具经真实适配层与 MockTransport 捕获出站结构，断言固定名称、学科、年级、册次、版本及公开术语。新目录请求只带公开 scope、cursor、limit。未扩工具、任意 URL 或自由词。 |
| 03-TP-05 | SQLite 中 02 不可变内容、04 v2 映射、显式首次确认、同名独立差异、拒绝重复新增、拒绝未审映射、跨家庭/孩子/版本、准确边和回滚。目标读取 2 次 SELECT，含来源 3 次，均为本地小样。没有产生学习记录、复习或反馈。MySQL 并发、编辑后完整事务与重放仍待 04/10 集成。 |
| 03-TP-06、07 | 真实服务、真实 66 图及 PDF/历史集合、金标复核、三次评测与实际供应商输出 NOT_RUN。缺获准目录源、真实材料外发及付费授权，按测试附件由 10 组织。合成结果不能替代。 |

## 行为验证与复现

```bash
shasum -a 256 -c specs/evidence/education-20261212/EDU-00/FROZEN-02.sha256
uv run --frozen pytest tests/contract/test_education_curriculum_resolution.py -q --tb=short
uv run --frozen pytest tests/contract/test_education_curriculum_resolution.py -q --tb=short -k group_cannot
uv run --frozen pytest tests/contract/test_education_curriculum_resolution.py -q --tb=short -k '_quote and unavailable'
uv run --frozen pytest tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py -q --tb=short
uv run --frozen pytest tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py tests/unit/test_textbook_chapter.py tests/unit/test_curriculum_kebiao.py tests/contract/test_mcp_client.py tests/contract/test_textbook_chapter_mcp.py tests/integration/test_textbook_chapter_worker.py tests/integration/test_textbook_definitions.py tests/integration/test_textbook_intake.py tests/integration/test_textbook_backfill.py -q --tb=short
uv run --frozen ruff check apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py && uv run --frozen ruff format --check apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py && uv run --frozen mypy apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py --follow-imports=silent && uv run --frozen python tools/check_architecture.py && git diff --check -- apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py specs/active/EDU-03-CURRICULUM-RESOLUTION.md
```

- 00 冻结文件 6/6 一致，退出 0。测试快照按阶段用 `shasum -a 256` 固定，红绿之间测试对象保持一致。
- [Red 01](red-01.sha256) 退出 1，2 失败、1 通过。旧实现错误接受同一定位不同版本中的第一条，及跨两个字段拼接的引文。改为唯一定位与独立连续引文。[Green 01](green-01.sha256) 退出 0，3 通过。
- [Red 02](red-02.sha256) 退出 1，5 失败、4 通过。摘要一致仍放行缺章、缺序、缺语义键、缺规范 ID 与注入内容。[Green 02](green-02.sha256) 退出 0，9 通过。两轮均运行上面的合同文件整套命令，后来增补至 24 通过。
- [Red 03](red-03.sha256) 用 group_cannot 退出 1，一个合并目标只有一道题有匹配引文，第二题借证成功。改为每题检查。[Green 03](green-03.sha256) 退出 0，1 通过，24 排除。
- [Red 04](red-04.sha256) 用 _quote and unavailable 退出 1，2 失败、25 排除。目录的结构键与教学目标相符时，未检查引文语义。[Green 04](green-04.sha256) 退出 0，2 通过、25 排除。无模型时只在同题原文、目录引文与独立目标严格相同且对象、动作和必要条件均有支持时核实。改述、有歧义和分片内容保留待核，存在漏召回风险。
- 新测试首次接 02 时退出 1，25 通过、1 失败。插入的 content_id 为空，SQLite 拒绝。复核共享工作区 store_content 的返回和 02 写入实现后原命令复测退出 0，26 通过。此依赖失败未当作产品行为 Red。接入首确认后 29 通过。
- 首次 `uv run --frozen ruff check apps/api/src/push_kids/agent_processing/textbook_chapter.py apps/api/src/push_kids/agent_processing/curriculum_kebiao.py apps/api/src/push_kids/knowledge/education_targets.py apps/api/src/push_kids/knowledge/textbook_definitions.py tests/contract/test_education_curriculum_resolution.py --output-format concise` 退出 1，10 项导入与行宽问题。首次上列 mypy 退出 1，20 处 SQLAlchemy 构造关键字问题。改用显式 insert。针对上述六文件执行 `uv run --frozen ruff check --select I --fix` 和 `uv run --frozen ruff format`，最后 Ruff、格式、4 份源码 mypy、架构 DAG（5 policies / 284 modules）与 git diff --check 联合命令退出 0。git diff 默认不覆盖未跟踪文件，另有 SHA 和 Ruff。
- 相邻回归与新增用例合跑退出 0，263 passed，1 warning，11.76 s。单跑两份新测试退出 0，37 passed，1 warning，1.15 s。用例相互包含，不相加。随后[第一组依赖](dependencies-local-01.sha256)复核有 material_analysis/contracts.py 与 platform/database.py 两项哈希不符。按 [02 组依赖](dependencies-local-02.sha256)执行同一定向命令，退出 0，37 passed，1 warning，1.24 s，运行后 18/18 哈希一致。未将初次回归标作后续共享工作区整仓结论。

以下为独立进程注入 03 本地合成目录和 06 的只读交接探针，退出 0，数学、语文均为 1 个条目、proposed，未确认章节。生产 03 不导入 06。

```bash
PYTHONPATH=apps/api/src uv run --frozen python - <<'PY'
from tests.contract.test_education_curriculum_resolution import sample, ACTOR
from push_kids.knowledge.curriculum_directory_contracts import DirectoryRequest
from push_kids.curriculum_progress.domain import verify_directory, propose
for chinese in (False,True):
    resolver,req,_,args=sample(chinese=chinese)
    page=args["directory"].read(DirectoryRequest(scope=req.book.book,cursor=None,limit=50))
    proof,rows=verify_directory(req.book,[page])
    progress=propose("synthetic",req.book,rows,req,resolver.resolve(ACTOR,req),1)
    assert proof.total==1 and progress.status=="proposed"
    assert progress.proposed_chapter_id=="ch1" and not progress.confirmed_chapter_id
    print(req.book.book.subject,proof.total,progress.status)
PY
```

## 接线与未完成工作

1. 10 和 01 经已核逐册 UI04 行冻结 BookSnapshot，注入 TextbookResolver 的 actor、绑定、原题来源、内容和 PublicDirectory。无同版完整证据时 KebiaoDirectory() 禁用查证。parent_edits 默认关闭，由 01 核准后才可开启。实例持 15 秒、最多 6 次快照请求、每页 64 KiB 和结果 16 KiB 保护。10 必须按批统一保留跨实例、重试与分片余量、取消与租约。未添加真实目录抓取、模型 indicator/align、缓存服务或网页回退。
2. 03 的 stage_target 接收 01 验证过的来源映射。read_targets 与 read_support 每次 1..20 目标，后者精确复核目标、考点、组与来源集合，返回实际 support_id、物理题行、来源、题序、考点、组。01/04 在授权版本下复核物理与逻辑题键。03 只负责关系投影，10 独占注册与迁移。edu_targets 的租户 FK 指向 inputs、contents，edu_support 指向 targets、questions、sources。两者另关联 children，targets 关联 subjects。10 已告知索引对齐，本轮没有自行运行迁移。
3. 04 在调用者事务内校验当前授权、版本、语义、题源、候选和明确决定。prepare_education_definition 只查，confirm_education_definition 只创建已明确确认的家庭私有新定义和 v2 绑定。已有唯一项须用候选选择，歧义、失效或未确认均拒绝。重放、收据、正式发生与复习由 04/10 负责。首确认本身不创建学习。10 统一接线后再运行全链、SQLite/MySQL 执行计划、真实规模与双库并发。
4. 核对 FEAT-001/017、BHV-003/004/005/014/022/032、Architecture 的既有查证、UI04 教材范围、独立家长确认与 FEAT-017 判题边界。旧查证需补记唯一定位和连续引文校验，新服务仅本地。没有新增外部工具、路由、UI、正式学习或错题写入。共享当前事实正文按分工由 10 在集成版本统一合并，UI05、发布说明无本切片操作变化。
5. 保持 active。全仓测试、原生/真机、独立 critical_reviewer、云部署和小程序上传均未在本会话执行。主会话负责独立评审及 Git。没有操作 Git index、提交或发布。会话派发记录为 gpt-6.3-astra / high，速度与用量明细未提供，未再派代理，成本收益 NOT_MEASURED。
