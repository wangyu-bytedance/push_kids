# FEAT-017 — 无明确错标时由 AI 独立判题

- Status: VERIFYING
- Spec revision: AI-MISTAKE-CHECK-SPEC-01
- Architecture revision: AI-MISTAKE-CHECK-ARCH-01 · [已批 ADR](../../docs/architecture/decisions/ADR-20261212-AI-MISTAKE-CHECK.md)
- Risk: R3，涉及儿童作答、外部模型、自动写入和误收纠正。
- Owner: 产品负责人。实现及事实合并由 FEAT-017 维护者负责，实施后由 critical_reviewer 独立评审。
- 产品决定已确认。2026-12-12 用户在 Spec 决策清单选择「2A」，举例老师的红叉，随后针对“老师没标错、家长也没指定时”明确选择「允许 AI 独立判题，确定错误的直接入集，存疑的交给家长」。
- 实施批准：APPROVED。2026-12-12 项目用户明确回复「两项都做，批准判题 Spec01 及 ARCH-01，并执行 6B」，批准 AI-MISTAKE-CHECK-SPEC-01 和 AI-MISTAKE-CHECK-ARCH-01。界面设计随后独立批准。只做本地开发与隔离验证，不授权真实试卷、真实外部模型或发布。

## 1. 与已批准版本的关系

[错题集 Spec01](FEAT-017-MISTAKE-NOTEBOOK.md) 及 [FEAT-017-STATE-20261212-01](../../docs/domain/features/FEAT-017-mistake-notebook.md)、[BHV-048](../../docs/domain/BEHAVIOR-CATALOG.md)、[UI-019-STATE-20261212-01](../../docs/design/frontend/ui/UI-019-mistake-notebook.md) 描述增量前的版本。它只转录错标或家长指定的题，无错标时要求选题。[旧模式转录器](../../apps/api/src/push_kids/agent_processing/mistake_extraction.py)禁止自行计算和判题，[写入服务](../../apps/api/src/push_kids/mistakes/intake.py)跳过没有错标的 marked 项。[原验证](../evidence/EVD-20261212-MISTAKE-NOTEBOOK-01.md)未证明 AI 判题效果。

本增量只改变错题照片中没有明确批改依据、也没有家长指定的题目如何处理。范围见 [AGENTS.md](../../AGENTS.md) 的例外及[评审计划](REVIEW-20261212-POST-INTEGRATION.md)。原 Spec01 的批准和验证仍绑定原版本。导航 6B 的错题入口不新增本增量为前置。

> 已批准的例外仅限 FEAT-017 主动提交的错题识别。确认错误可直接入错题集，存疑交家长。保留人工纠正。其他学习录入、竞赛和复习流程仍不得由 AI 判题。AI 不判断掌握程度，不决定复习日期。

错题收录不生成正式学习、复习反馈或报表学习计数。沿用 [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md) FEAT-001-20261212-MISTAKES-01 的另行确认学习，以及 [FEAT-006](../../docs/domain/features/FEAT-006-data-cleanup-and-family-reset.md) FEAT-006-20261212-MISTAKES-01 的删除合同。无整卷评分、正确率、排名、自动学习或历史补判。

## 2. 逐题判定与家长操作

以下为已批准交互。家长在错题页提交前能看到“识别错标，未标记的题由 AI 核对”。手动录入和明确选题路径保留。按题号、小问和题图区域绑定证据，混合试卷逐题处理。

| 条件 | 处理 | 回执与纠正 |
|---|---|---|
| 家长圈选、指定题号或明确整张都是错题 | 只处理指定范围，沿用原有保存方式。范围外不自动判题 | 标明「家长指定」 |
| 老师在该题作答旁明确打叉、写「错」等 | 可直接收录。数学乘号、涂改线、红色笔迹本身均不足以认定错标 | 标明「老师错标」，可回看原图 |
| 老师明确判对 | 不收录。若同一作答批注冲突或无法定位标记，交家长核对 | 不让模型覆盖清晰的老师批改 |
| 无指定也无明确批改，题干、图示和孩子作答齐全 | AI 独立解题并核对作答。确定错误直接入集，确定正确不收录 | 标明「AI 判错」，展示原作答、可核验的参考结果与简要依据，允许纠正误收 |
| 文字模糊、题号错位、关键条件缺失、空白、解法有歧义或核验不一致 | 暂不入集。按题显示「请家长核对」或「待补图」 | 可确认是错题、排除、补充后重试。只处理未决项 |

**确定错误的标准**。必须能定位同一道题、同一次作答，题意和作答可辨认，解答可核验，且排除等价表达才可自动收录。可用算式复算、代回验证、可靠的参考答案或独立复核。模型自报高置信度不足以入集。开放题、有效多解或单位转换等无法排除合理答案时交家长。AI 生成的参考结果与照片中可见的参考答案分开标注。

例如，照片上写「3 × 4 = 11」且无老师批注，乘号不能作为错标。AI 求得 12，复核后可按「AI 判错」收录。若末位看不清则待核对。「1/2」与「0.5」在题目未限定答案形式时不得因文字不同判错。

结果显示已收录、待核对、待补充和未收录的数量，未识别完时明确仍有剩余。全部判对允许零收录成功。识别失败不得冒充零错题。家长可从原图补选漏题，对误收选择「这次答对了」并确认，只撤销本次错误归属，保留其他发生和已独立确认的学习。

## 3. 状态、时序与接口

~~~mermaid
stateDiagram-v2
  [*] --> Extracted
  Extracted --> Saved: 家长指定或明确错标且材料完整
  Extracted --> Excluded: 明确判对
  Extracted --> Checking: 无明确批改且未指定
  Extracted --> Pending: 材料不足或标记冲突
  Checking --> Saved: 可核验的错误
  Checking --> Excluded: 可核验的正确
  Checking --> Pending: 存疑或服务不可用
  Pending --> Saved: 家长确认且材料完整
  Pending --> Excluded: 家长排除
  Pending --> Extracted: 补充材料
  Saved --> Excluded: 家长纠正本次误收
  Excluded --> Saved: 家长补选有依据的漏题
~~~

~~~mermaid
sequenceDiagram
  actor P as 家长
  participant UI as 记录页
  participant M as mistakes
  participant W as agent_processing
  P->>UI: 提交错题材料和范围
  UI->>M: 识别请求及输入版本
  M->>W: 创建或复用受控任务
  W->>W: 分题转录，仅对适用题独立核对
  W->>M: 通过已注入的完成回调传递结构化结果
  M->>M: 重验权限、租约、证据及版本，原子写入
  UI->>M: 读取分项回执
  M-->>UI: 已收录、待核对、待补充和未收录
  P->>UI: 核对疑问或纠正误收
  UI->>M: 提交单项决定及预期版本
~~~

- 扩展既有 POST /mistake-inputs/{sid}/recognize，新增独立模式 assisted。原 marked、numbers、regions、all、manual 语义不变。仅支持新能力的客户端及服务使用新模式，旧请求不追判。GET /mistake-inputs/{sid} 返回计数、状态和有界题目摘要，GET 无写入。 GET /children/{id}/mistake-capabilities 返回 assisted_supported，缺失或请求失败回退原路径。
- 新增 POST /mistake-inputs/{sid}/decisions，接受服务端题目标识、家长选择、预期版本及幂等键。客户端不能伪造模型结论、错标或来源。只读 403、跨家庭或孩子 404、过期或同键异参 409、非法输入 422。失败保留待核项和已存收据。
- 复用单批 1–9 图、最多 20 题及 64 KiB 结构化结果预算。单题可能超限时分批处理并显示剩余，不截断后称完成。详情按需读，列表沿用 20/最大 50 游标、家庭和孩子前导索引与每页常数次查询。设计取舍、调用图、数据与恢复见关联 ADR。

## 4. 设计、文件与验证

- Frontend impact / engineering impact: yes / yes。涉及 UI-001 记录、UI-019 错题回执、核对与详情。FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03。[DREV-20261212-AI-MISTAKE-CHECK-01](../../docs/design/frontend/snapshots/UI-019/DREV-20261212-AI-MISTAKE-CHECK-01/APPROVAL.md) APPROVED，2026-12-12 用户「批准该设计，按稿实施」。[可编辑源稿](../../docs/design/frontend/prototypes/DREV-20261212-AI-MISTAKE-CHECK-01/index.html)，216 张导出。原设计只覆盖 Spec01。
- 实际变更在 agent_processing 的 mistake_extraction、mistake_evidence 和 mistake_verification，platform/config，mistakes 的 schemas、router、intake、assisted、queries、sources。沿用原任务租约、输入 JSON 和现有 0033 结构，无新迁移。小程序变更限记录、错题详情和请求操作，复用通用传输。

| 验收点 | 必验结果与证据 |
|---|---|
| AI01 原有来源 | 老师红叉、乘号、涂改、对勾、明确选题、手动、同页混合与跨页小题。原模式基线和服务端策略单测 |
| AI02 判题质量 | 固定有独立标准答案的合成样本，覆盖正误、分数等价、换单位、多解、作文、空白、缺图及指令注入。逐题核明自动入集、正确排除和待核对。记录误收、漏收和转人工数，受控样例中明确正确或证据不足的题不得自动入集。真实服务质量及家长内容验收另列 |
| AI03 可恢复性 | 真实任务装配下复测一批部分成功、全部正确、超时、补图、重复提交、家长纠错后迟到写、取消、重启。既有题不重复，已排除项不复活 |
| AI04 安全与隔离 | 双家庭、双孩子、viewer、撤权、归档、删除冻结、历史版本、共享图片和材料清理。SQLite 及真实 MySQL 5.7 并发与迁移。验证错题不触发学习、反馈、报表、评分或掌握结论 |
| AI05 交互 | 六主题 × 390×844/430×932 原生截图和节点。覆盖来源标签、长题、待核、纠正、只读、加载失败、重试、无错、切换孩子、读屏、44px 触控和真机。验证包体、响应大小、查询计划和失败观测 |

单测、集成、前端、隔离库与原生验证按[执行记录](../evidence/EVD-20261212-AI-MISTAKE-AND-NAV-01.md)区分实际结果与缺项。原图转录、盲解、对照原图复核共用 90 秒预算，同一服务独立请求，不构成真实内容准确率保证。

Spec、架构、设计已批准。本地已实现，默认关闭。云端部署、上传、体验、提审和正式发布 NOT_RUN。保留 active，按匹配版本的两端交付证据归档。
