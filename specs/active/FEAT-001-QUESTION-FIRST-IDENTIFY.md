# FEAT-001 学习照片按题识别和知识点归并

- Status: VERIFYING
- Risk: R2（既有 Agent 内部阶段协议、MCP 适配与提案集成）
- Spec revision: QUESTION-FIRST-01 · Architecture revision: IDENTIFY-ARCH-01
- Created / Last updated: 2026-12-13
- Spec owner / Implementer / Verifier / Feature merge owner: Codex 主会话。Reviewer: 独立 reviewer
- User confirmation: 2026-12-13 项目用户在 QUESTION-FIRST-01 / IDENTIFY-ARCH-01 具名确认中回复「批准这个版本，实施并用 Seed Pro 实测」。
- Additional R2/R3 approval: 同次确认覆盖本修订的架构边界与实施计划。Target release: 本地，未要求云发布。
- Affected Feature IDs: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md) 基线 FEAT-001-AUTO-SUBJECT-05，关联 FEAT-001-EDU-20261213-04。核对 [FEAT-017](../../docs/domain/features/FEAT-017-mistake-notebook.md)，不变更错题收录与判题授权。
- Frontend impact: no。使用已有按科目、知识点展示的可编辑学习草稿，不增页面、操作或字段。
- Frontend engineering impact: no。UI、设计、FEC、视口与快照均 N/A，不修改小程序。External design dependency: none。

## 0–2. 问题、证据与决定

用户希望图片先生成逐题证据，再归纳题组、查 MCP 和展示结果。现有 StagedPipeline 逐图直接提取 ExtractedPoint，整批 merge 后才可选课标或章节查证。课标适配器只有四个固定检索概念。旧错题试验中出现长转录超时和来源校验失败，不能用其结果证明学习流程质量。本次通过独立学习录入试验验证。

用户已选择两次归并。实施中保留已有权限、手填、历史检索、确认与复习边界。只改学习照片进入识别阶段后的处理，不启用 Education 自动登记，不把测试照片录为新学习。错题原图仅作本次授权的只读学习识别样本。

## 3–7. 输入、协议、输出和安全

1. 逐图识别学科和独立任务，题干保留必要条件、选项、共享上下文和图示含义。支持多科、非题目学习块与混合文字。保留可辨题号，读不清时只报不确定。不得解题、判分、推断掌握、把背景词当学习目标或补写缺失题干。
2. 程序分配短引用，关联原页与题序。模型仅返回有界结构，禁止额外字段。相同学科、目标、考点与题型才可组成代表组。区分进位与不进位、计算与应用、同题多目标。重拍去重保留来源。一个目标可以有多个题组。检查成员覆盖、来源、学科、重复和越界，拒绝伪造 ID。优先重试错误单元，保留成功结果。
3. 每组独立规划 MCP 检索。仅通过既有 kebiao 适配器，选择服务端允许的公开学科、学段和概念词，扩展常见基础计算等公开概念。相同公开查询共享结果，各组独立核对。保留已批准的来源开关、每批最多六个不同公开查询、响应和截止预算。没有匹配词、未启用、超限、空结果、超时、冲突分开记录。禁传家庭、姓名、原题、作答、照片、模型自由文本和历史。禁止另选外部地址。
4. 模型只能从本组候选中选或弃权，程序核对候选、学科、学段、来源和目标。课标 code 可以覆盖多个目标，不充当知识库主键。按科目和经核实的知识身份二次归并，已有标准知识点 ID 优先。无唯一 ID 时须有等价的具体学习目标，禁止仅凭同一课标、章节或相似名称合并。保留考点、题型和证据，输出按科目分组的知识点草稿。无可靠匹配时保留有材料支持的未核实建议，不编造教材出处。
5. 一张图或一组失败不得丢弃独立成功项。缺证据或覆盖不完整要显式提示，禁止静默截断或部分结果自动保存。整批无可用证据走可重试错误或待补充。鉴权失败、租约失效和取消按原有规则整体终止。正式记录仍需家长确认。

## 8. IDENTIFY-ARCH-01

调用链为 Worker → AnalysisAgentRunner → StagedPipeline → 逐题识别与分组 → CurriculumResearch / 教材核验 → 知识归并与历史匹配 → 已有草稿投影。保留题源审计和历史隔离。

```mermaid
flowchart LR
  W[Worker] --> R[Runner] --> P[StagedPipeline]
  P --> Q[题目与分组合同]
  P --> A[StagedArkProvider] --> S[Seed Pro]
  P --> C[课标或教材适配器] --> M[既有 MCP 客户端]
  P --> H[家庭内历史查询]
  P --> D[可编辑提案]
```

```mermaid
sequenceDiagram
  participant P as 识别编排
  participant A as Ark
  participant M as MCP
  P->>A: 单页图片和允许的科目
  A-->>P: 题目和可见证据
  P->>A: 按科目的短引用和题干
  A-->>P: 等价题组和考点
  loop 组级检索，复用相同查询
    P->>M: 公开检索词
    M-->>P: 候选或明确失败
  end
  P->>A: 代表题与受限候选
  A-->>P: 候选引用或弃权
  P->>P: 核对证据、归并目标、构造草稿
```

```mermaid
stateDiagram-v2
  [*] --> 提取
  提取 --> 归组: 有可用题目
  提取 --> 待补充: 无可靠证据
  归组 --> 查证
  查证 --> 归并: 已匹配或已标记未核实
  归并 --> 草稿: 来源可核实
  归并 --> 待补充: 全部失效
  草稿 --> [*]
  待补充 --> [*]
```

保持 agent_processing 单向依赖。公开概念词与受限候选为 open，由现有课程适配器维护，新增词必须测同科、反例、隐私、错误和证据。动态工具、数据库迁移和新 UI 为 closed。跨产品共用新识别接口 deferred。直接全页生成最终知识点更省调用，但难追溯。逐题独立请求成本高，因此选择短引用、分组及共享查询，保留失败项。

## 9–14. 实施、验收与回退

|顺序|改动与替换|验证及失败处理|
|---|---|---|
|1|在 agent_processing 的 stage_contracts、stage_provider、pipeline 及必要的题组模块内替换照片直接生成知识点的过程，更新检查点版本|先测现有缺口。合成混科、重拍、相似题、独立目标、无效引用、跨页、不可读、文字回归、限额与部分失败|
|2|在 curriculum、curriculum_catalog、curriculum_kebiao 和现有协议内按组查证，保留章节、未配置和手填路径|验证相同检索复用、跨科拒绝、空/错配/超时、同课标不同目标、伪造来源、范围与隐私|
|3|在 pipeline 归并并复用原有提案、历史和来源核对，不新增公开 API、表或新写路径|集成测试真实 runner 和草稿，确认前零正式写入，检查取消、隔离、重复运行与旧检查点|
|4|本地直接用 doubao-seed-2-1-pro-260628 跑授权照片与对照样本，所有涉及模型的实测阶段都指定 Pro|分别记录真实 Ark/MCP 状态、耗时、题目数、分组依据、误漏识别和人工判断。不得用模拟匹配代替实际命中。证据仅保留脱敏汇总|

遵守既有九图、任务租约、并发、响应字节与阶段重试上限。验证命令为 uv run pytest tests/unit tests/integration tests/contract -q、uv run ruff check .、uv run ruff format --check .、uv run mypy apps/api/src、uv run python tools/check_architecture.py。回退代码和对应协议版本，未完成任务按既有重试和过期策略处理。无历史回填或云开关变更。

## 15–18. 评审与收尾

已完成本地实现，[证据](../evidence/question-first-01/EVD.md)记录基线和验证。按固定任务快照独立 R2 评审。已同步 FEAT-001、Behavior Catalog、Architecture 和发布说明，UI 与 FEAT-017 无变更。未部署，保留 active。
