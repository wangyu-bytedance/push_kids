# FEAT-001 学习照片按知识点 ID 聚合，仅未确定身份的目标查历史

- Status: VERIFYING
- Risk: R2，Agent 与知识目录内部协议、历史查询及提案验收
- Spec revision: IDENTIFY-ID-FIRST-02 · Architecture revision: IDENTIFY-ARCH-02
- Created / Last updated: 2026-12-13
- Spec owner / Implementer / Verifier / Feature merge owner: Codex 主会话。Reviewer: 独立 reviewer
- User confirmation: 项目用户于 2026-12-13 在具名确认 IDENTIFY-ID-FIRST-02 / IDENTIFY-ARCH-02 中回复「批准，按唯一知识点 ID 分流，实施并用 Seed Pro 实测」。前序 [QUESTION-FIRST-01](FEAT-001-QUESTION-FIRST-IDENTIFY.md)。
- Additional R2/R3 approval: 同次批准覆盖分流架构和实施计划。Target release: 本地，不发布。
- Feature baseline: [FEAT-001-QUESTION-FIRST-01](../../docs/domain/features/FEAT-001-push-kids-mvp.md)。关联[知识身份](FEAT-001-CANONICAL-KNOWLEDGE-INTAKE.md)和[课标来源](FEAT-001-MCP-CURRICULUM.md)。
- Frontend impact / engineering impact: no。复用现有分科草稿和确认，不改变可见交互或字段。UI、设计、FEC、主题及视口验收 N/A。

## 0–2. 实查和范围

当前 pipeline 对每个归并项调用 query_history，再执行 match 和按需 reuse。runner.validate_final 按名称强制验证所有建议经过历史搜索。仅跳过前一处会触发 history_search.incomplete。

2026-12-13 以项目 MCP 客户端只读核对 kebiao 的 tools/list 和 search_standards，未发送用户材料。一年级数学“加法”“减法”“加减法”均命中 MA-S1-NA-01 下相同的 matched_point.code MA-S1-NA-01.2。该要点涉及多种运算。工具返回的是课标条目和要点，未提供可直接等同于本地具体知识点的独立 knowledge_id。

仅改学习照片逐题流程。保留既有题组划分、来源审计、公开词表及预算、不完整草稿保护。纯文字、错题判定、复习安排、授权、对外 API 与线上开关不变。不迁移或自动合并旧数据。

## 3–7. 行为与实现边界

1. 完成每组 MCP 检索与具体目标核对后，由服务端判定知识身份。只接收本次确实返回且通过来源、学科、学段、范围和版本校验的候选。模型仅能引用组内候选序号，不可声明 ID、已查历史或免查状态。
2. 优先使用可证明唯一的具体知识点 ID。当前 kebiao 适配器须通过受控映射将已核验的要点与材料支持的具体目标定位到唯一有效的本地规范身份。相同课标要点可分流到不同目标。使用已有 knowledge 目录及身份规则，首版覆盖可验证的实际课标与具体目标样例，逐条保留正反例。禁止把标题、相似度、章节号、课标编号或拼接的模型自由文本当作知识点 ID。
3. 有唯一身份的组按学科和规范身份确定性聚合，保留全部考点、题型、原图引用。不同 ID 即便同名也禁止合并。不得先让模型跨身份合并再丢掉证据。跳过历史关键词搜索与模型 match/reuse。必要时按家庭、孩子、科目和规范身份批量精确读本地绑定与当日复习关联，不加载往次题干、历史候选或历史内容。已确认唯一身份但本孩子尚无记录时，保留为新建议。
4. 仅未获唯一身份的组走原有有界历史匹配。包括无命中、未启用、超时、要点过宽、映射缺失或歧义。无历史候选且无当日关联时不调用空的模型匹配。若回退匹配后能证明与直接命中项为同一身份，合并一次并保留证据。冲突、范围不明或名称相近不得强并。可编辑草稿标明真实核验程度。
5. runner 按逐项受信证明核对覆盖，每个最终建议及成员都有已校验身份或历史检查记录。混合批次不得因同名互相豁免。局部纠正、编辑、重试须重核变更项。旧检查点隔离，缺失证明仍拒绝。保持家长确认、正式写入幂等和原有权限边界。

## 8. IDENTIFY-ARCH-02

调用链为 AnalysisAgentRunner → StagedPipeline → 题组来源核对 → knowledge 规范身份解析 → 仅未解析目标进入 history_search → 证据归并 → runner 验收 → 已有草稿。

```mermaid
flowchart LR
  P[照片题组] --> M[既有 MCP 适配器]
  M --> R[服务端知识身份解析]
  R --> K[knowledge 目录契约]
  R -->|唯一| D[按身份聚合]
  R -->|未确定| H[历史候选与复核]
  H --> D
  D --> V[逐项证明及草稿核对]
```

```mermaid
sequenceDiagram
  participant P as 识别流程
  participant K as 知识目录
  participant H as 历史匹配
  P->>K: 通过核验的要点与具体目标
  K-->>P: 唯一身份或未解析原因
  opt 未解析集合非空
    P->>H: 仅未解析目标
    H-->>P: 复用、新建建议或待核对
  end
  P->>P: 按身份汇总并核对每个来源
```

```mermaid
stateDiagram-v2
  [*] --> 待解析
  待解析 --> 已定位: 唯一有效映射
  待解析 --> 查历史: 无唯一身份
  查历史 --> 已定位: 确认可复用
  查历史 --> 独立建议: 无可靠匹配
  已定位 --> 草稿
  独立建议 --> 草稿
  草稿 --> 待解析: 身份依据变化
  草稿 --> [*]: 家长确认
```

直接按要点码聚合会混合加减法。全量查历史会重复匹配确定项。推荐按身份分流，代价是维护有限映射，初期命中率受目录覆盖制约。开放点仅限有版本、可撤回、有正反例的映射。复用既有来源和知识服务，禁止跨域写表或动态外部工具。通过计数观测唯一命中、未解析原因和历史调用量，不记录原题或模型载荷。

## 9–14. 计划、验证与回退

|顺序与预期文件|验收|
|---|---|
|1. agent_processing/curriculum_kebiao、curriculum_sources、learning_groups 与 knowledge 身份契约|先固定旧流程全量检索基线。使用真实要点码证明加法和减法不能误合。验证可直达映射、伪造 ID、同名异 ID、版本冲突、跨科和过宽来源|
|2. pipeline、runner、history_search、stage_contracts 与对应单测|全命中时历史搜索、match、reuse 均为 0。混合时仅未解析项参与，无命中时保留原路径。验证缺证拒绝、纠正、重复照片、历史结果与直达结果去重、预算与检查点|
|3. 集成测试学习草稿、当日复习和确认|精确读取有界、家庭与孩子隔离、无历史原文外传、无重复任务。未确认不写正式记录。保留局部失败、旧文字及授权边界|
|4. Seed Pro 与真实 MCP 只读复测|授权样本与可控对照分开记录直达组数、历史搜索次数、模型调用、耗时、错误合并与遗漏。无直达须如实报告，不能以模拟证明实测命中|

执行定向 Red/Green、全仓 pytest、Ruff、mypy、架构检查及独立 R2 评审。回退应用与检查点版本即可恢复全量匹配。无表结构、旧数据、云配置变更。

## 15–18. 验收和记录

已在本地实现并同步 Feature、Behavior、Architecture 和发布说明，复用既有 UI。验证与局限见[证据](../evidence/identify-id-first-02/EVD.md)。未交付，保留 active。
