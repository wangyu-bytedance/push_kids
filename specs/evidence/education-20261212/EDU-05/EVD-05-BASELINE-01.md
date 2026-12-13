---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: recorded
owner: EDU-05
---

# EDU-05 · 既有错题链基线与交接 01

- Evidence ID: EVD-20261212-EDU-05-BASELINE-01
- Requirement / acceptance: [EDU-05](../../../active/EDU-05-MULTI-SUBJECT-MISTAKES.md) §3、05-TP-01..08 前置发现与既有行为基线。R3，前端影响无。
- spec_revision: EDU-05-SPEC-02 / EDU-MP-ARCH-01 / EDU-CORE-TEST-01 / EDU-CORE-CASESET-01。EDU-CONTRACTS-01 为 DRAFT。
- subject_revision: `codex/feat-001-kebiao-mcp`，HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b` 加[工作区快照](SNAPSHOT-01.json)。API Python 源码树 SHA-256 `28b99ab0c3f5b84ed1d2ff0ada24af721c370c8be7905f9399692fc92518e580`。
- 方法/命令见下。result: passed，仅限既有 54 项自动测试。**跨页重号有实测缺口，新增功能、内容效果与验收均 NOT_RUN。**
- 交接对象为 EDU-10 和主会话。注册表记录 gpt-6.3-astra / high，速度未指定，未派子代理。token 明细不可用，收益 NOT_MEASURED。

## Scope and output

2026-12-12 上海时间，uv 0.9.18、Python 3.12.11、pytest 8.4.2。使用测试应用、内存 SQLite、临时上传目录、合成材料和脚本化 provider。未使用生产库、网络模型或真实图片跑测试。首轮 22:12:05，复核 22:13:05。

```bash
uv --version
.venv/bin/python --version
uv run --frozen pytest --version
uv run --frozen pytest tests/unit/test_assisted_mistake_check.py tests/integration/test_mistake_review.py tests/unit/test_mistake_policy.py tests/integration/test_mistake_assisted.py tests/integration/test_assisted_worker.py tests/integration/test_mistake_notebook.py -q
```

版本查询退出 0。pytest 首次退出 0，54 passed，15.81 秒。并行启动期间 EDU-05 §1 的授权状态措辞更新，于同一具名修订再跑同一命令，退出 0，54 passed，21.16 秒。两次均有 Starlette TestClient 的 httpx 弃用警告。第二次进程退出时另有 pytest 临时目录非空清理警告，未手工清理并行目录。无失败测试。两次前后源码树、定向测试 SHA 均稳定。总方案亦有并行文字更新，快照分别保留运行前文档摘要及交接时文件摘要。含 UI04 的工作区增量，不能等同干净 HEAD 或部署版本。

| 独立检查 | 实际结果 | 结论边界 |
|---|---|---|
| [复现 A](REPLAY-01.md) · 旧真实 API → worker → 脚本转录 → SQLite → GET | 退出 0。3 个输入，1 次转录，phase=partial，回执仅 `2/incomplete`、`3/saved`。MistakeAttempt 1，LearningRecord、ReviewItem、ReviewFeedback 各 0。 | 重号两条折成一条，清晰的第 3 题仍收录。仅观察旧能力，不能证明 EDU-05 达标。未观察串答或错误自动写入。 |
| [复现 B](REPLAY-01.md) · 本机清单与登记摘要 | 退出 0。清单、66 图、1 个来源 PDF、2 个别名 SHA-256 均匹配。 | 仅验证可读性和文件一致。未重新核像素、原尺寸逐题内容、文档族、盲测划分或金标。别名不增加分母。 |

## 当前链路与差距

下列路径相对于 `apps/api/src/push_kids/`。当前事实按 FEAT-017、FEAT-001、FEAT-016、BHV-048 及 [AI-MISTAKE-CHECK-ARCH-01](../../../../docs/architecture/decisions/ADR-20261212-AI-MISTAKE-CHECK.md) 对照。

1. `mistakes/schemas.py` 的 Draft 和 `models.py` 的 MistakeInput 均要求单一学科。Selection 支持 marked、numbers、regions、all、manual、assisted。仅按错标、指定题号或区域、指定整张和手填均不授予判题权。批次上限 9 图。原选区为归一化 x/y/宽/高。
2. `mistakes/router.py`、`ownership.lock_scope`、`intake._lock/recognize` 校验可写成员、家庭清理状态、孩子、发起人、输入版本、媒体与能力。配置默认关闭。普通学习任务不进错题分支。非 assisted 只转录，manual 直接由家长提供。旧 marked 完成路径按 mark、题面、页码和完整性筛选，不能据此推断它已区分教师覆盖或确认空白。
3. `agent_processing/mistake_extraction.py` 和 `mistake_verification.py` 先读图。明确对应的错标/对勾在完整清晰作答上直接分流，冲突、模糊、空白不独立求解。仅主动 assisted 的未指定、未批改、清楚完整作答进入盲解，盲解仅含题号、题干、图示。原图复核另行比对页、题面、原答、唯一结果与依据。数值等价、单位疑义、解不唯一及核对失败从严保留。不能为制造“冲突检查”而对已批改题再发起判题。
4. `mistake_evidence.py` 有 answer、reference_answer、mark，尚无独立过程/订正或首错。AI expected 和 explanation 在输入回执，原图参考保留到 Attempt。旧 null 不足以区分空白和不可辨。当前每次最多 20 题，结果 65,536 字节，more 提示超限。受限回执不构成完整续页合同。
5. `mistake_verification.candidates` 用 number 计重，重复项均标 incomplete。`mistakes/assisted.complete` 再以 number 建字典、摘要和重试集合，第二个同号覆盖前项的回执位置。当前提示要求转录器给唯一编号，不能保证真实重复题号独立。复现 A 使用受控同号输入，未测供应商实际发生率。新方案须由宿主分配并校验题键，按题与版本连接回执，不能只加页码前缀或要求模型改编号。
6. `mistake_jobs.run_mistake` 先比材料摘要，外部计算后回锁并重核任务次数、租约及提交状态。`intake.complete/decide` 仍取整批 subject 交给保存服务。Question、Attempt、Source、KnowledgeLink 和 Receipt 已分离。撤误收只删命中的 Attempt，剩余作答重算最新项，独立已学保留。标已订正还没有独立命令。3B 由确认关联投影，整理标识与复习不同。

## 阶段建议与接线请求

这是供 [00 合同](../../../education/EDU-CONTRACTS-01.md) 细化的语义，未定义新 DTO、路由、列或授权。

| 阶段 / owner | 输入 → 结果及拒绝路径 |
|---|---|
| 入口与题源 · 00 / 01 / 05 | 先冻结入口、范围、family/child/actor、材料版本和操作键。逐题绑定宿主题键、父子、页源、变换和学科。未配置项待家长选择。题卷题键与错题集 Question、Attempt 身份须区分。明确跨页同号的指定方式、旧单科与新可选提示、同图复现和另次事件的去重边界。 |
| 抄读与核验 · 01 / 05 | 从允许的原图独立核对各角色。明确未写、遮挡、历史未知分别表达。仅按上文准入分流。分开原答、过程、卷面批注、订正、原图参考和独立核算结果。拒绝错页、重键、伪造或跨题证据。冲突交家长，缺关键材料补图，未知不报全对。 |
| 客观错处 · 00 / 05 | 答案与过程分别判断，仅引可见同题证据。无过程数学只见错答时 first_error=null、error_kind=unknown。小问沿用前错不新增独立归因。请 00 明确答案正确但过程错误的收录条件及冲突优先级，未明确不扩大自动判错。 |
| 归类与写回 · 02 / 03 / 04 / 05 / 10 | 只消费规范身份与内容合同，未匹配仍可独立收录。模型不得写库。10 接线时按原锁序重查授权、材料/题版本和租约，限制重试为未决题，取消或迟到不写。明确分片余量、四类同快照计数、详情预算和并发幂等。 |
| 操作与兼容 · 00 / 05 / 08 / 10 | 分开卷面订正、家长标已订正、撤误收、整理、另行确认学习。需冻结逐次作答与期望版本、旧收据读取、错误恢复、来源保留和迁移约束。10 独占迁移与全局接线，08 在获批设计后按同一快照展示。09 延期。 |

**路径缺口请协调确认。** §9 明列 intake/models/schemas、mistake_extraction/verification 及拟新增集成测试。实际转录结构在 `agent_processing/mistake_evidence.py`，重号合并和决定在 `mistakes/assisted.py`，保存及读投影在 `mistakes/service.py`、`mistakes/queries.py`。仅改明列文件无法在权威路径完成替换。请 10 与主会话明确归属及是否需要修订，涉及路由和 worker 的部分也按 owner 接线。未写上述文件，未另建旁路。

## Coding slice 与覆盖

本轮为发现和 Baseline。Red / Green / Refactor / 新功能最终验证均 NOT_RUN，尚无已冻结新边界，未创建拟建测试或修改生产代码。已运行的旧路径不可当作新 TP 验收。

| TP | 已有观察 | 仍未运行与恢复条件 |
|---|---|---|
| 05-TP-01 | 重号缺口已复现，单科由源码确认 | 00/01 冻结后验证同页三科、两页同号与未知科目部分成功。 |
| 05-TP-02、03 | 既有转录、错标和等价测试，未含新角色 | 按[矩阵](MATRIX-01.md)补覆盖原答、分角色、双判断、无过程、同题引文和小问继承。 |
| 05-TP-04、05 | SQLite 旧能力开关、成员、归档、迟到取消、重试、预算与回执 | 10 提供冻结合同和隔离 MySQL 5.7 后验证真实租约竞争、错题源、跨孩子、分片续取及并发重放。 |
| 05-TP-06 | 现有按次纠正、独立确认与 3B 测试 | 新订正命令与已有学习、反馈、排期、媒体前后像保护待验。 |
| 05-TP-07、08 | 文件摘要核验、16 组用例及 12 个合成反例设计 | 完整金标与文档族待独立复核。10 冻结预算、运行环境及外发授权后，基线和候选各三轮，逐轮按附件 §9 评分。真实模型、MCP、原生和真机均 NOT_RUN。 |

未跑全量回归、静态/架构、迁移、原生、部署和上传，本轮仅旧路径定向基线及证据文档，无新实现或发布授权。实现后由主协调按固定版本安排 R3 独立评审。当前文档关于主动 assisted、默认关闭、按次纠正、正常 3B 的边界与所查代码一致，跨页同号能力不能从历史描述推定。没有当前事实变更。实施后由协调方核对 FEAT-017 的来源/回执/纠正、FEAT-001 隔离、FEAT-016 选区、BHV-048、Architecture、UI-019、API 及发布文档。Spec 保持 APPROVED / BLOCKED_CONTRACT，位于 specs/active，未云交付。
