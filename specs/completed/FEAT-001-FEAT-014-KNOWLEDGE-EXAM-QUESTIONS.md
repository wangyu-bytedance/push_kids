# FEAT-001 / FEAT-014 — 知识考点、建议题与今日抽样

- Status: DONE
- Spec revision: `KNOWLEDGE-EXAM-QUESTIONS-SPEC-01`
- Architecture revision: `KNOWLEDGE-EXAM-QUESTIONS-ARCH-01`
- Risk: R3。功能涉及 Agent、学习确认、题库与规划投影等边界。全量历史数据整理还会修改生产知识身份和复习关联，需要可预演、批准的迁移清单和可验证的恢复方案。
- Created / last updated: 2026-11-15 / 2026-11-16
- Spec / implementation / verification / closure owner: 主会话。产品负责人批准 Spec 和内容验收，独立评审者核对 R3 设计和实施。
- User confirmation: 产品负责人于 2026-11-15 通过 Q1–Q22 确认产品决定。评审今日复习卡改版后，本会话回复「好的。按照这个方案落地，skill已经测试通过」，批准本 Spec、Architecture 和 DREV 的本地实施。实际历史数据迁移另用具体批准清单。
- Target release: 后端 042，微信开发版 0.1.21。
- Affected Features: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md) 的学习录入、确认和复习反馈，[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md) 的题单。数据删除需核对 [FEAT-006](../../docs/domain/features/FEAT-006-data-cleanup-and-family-reset.md) 的现行 owner 清理合同。
- Baselines: FEAT-001 `FEAT-STATE-20261106-SYSTEM-ONE-15` 及教材说明本地增量，FEAT-014 `FEAT-014-CURRENT-20261114-01`。[按知识点归并草案](../active/FEAT-001-REVIEW-BY-KNOWLEDGE.md)与[现场生成题单 Spec](../active/FEAT-014-DAILY-REVIEW-WORKSHEET.md)保留各自状态。本文获批后，统一承接考点、提前备题、题单抽样与历史改写范围，并明确替换的条款。

## 1. 当前流程与改动范围

| 环节 | 当前工作区 | 目标与主要改动 |
| --- | --- | --- |
| 选图和上传 | 记录页创建草稿、上传照片并提交分析。分析核对原材料、提炼学习项目并做历史匹配。 | 沿用上传手势、媒体入口、原材料核对和历史匹配，扩展结构化分析输出。 |
| 草稿和学习详情 | 共享确认表单与详情模板。教材说明支持总结、拓展、建议和可核对来源。 | 在知识点下展示本次要点和可检验的考点，草稿可逐条编辑或移除。三个入口共用「查看题目」的列表契约。 |
| 正式确认 | 学习确认事务写记录与知识，在适用时创建或推进知识点级的复习。 | 一次确认保留的内容。服务端关联已校验题目和确认后的考点版本。家长无需逐题确认。题目和打开题目都不写复习反馈。 |
| 今日复习 | 今日卡通过既有 ID 查原材料、记录反馈。本地 FEAT-014 按固定计划选项后，启动模型拟题并保存当日题单。 | 复习卡在知识点标题下展示已确认的要点和考点，并可查看该知识点的完整建议题。题单从固定计划内的已存题目抽样，复习卡反馈继续由家长记录。 |
| 历史数据 | 家长确认的学习记录通过出现记录关联知识，原文、确认快照和部分原图可核对。曾按明确等价清单修订知识名称、标记替代。 | 整理全部仍保留的历史数据。经核对改写知识点、重新整理要点与考点并补题，明确等价的知识可合并。保留学习记录、材料关联与反馈。 |

源码基线见[上传](../../apps/miniprogram/pages/records/index.js)、[分析](../../apps/api/src/push_kids/agent_processing/pipeline.py)、[确认](../../apps/api/src/push_kids/learning/service.py)、[计划投影](../../apps/api/src/push_kids/planning/worksheet_projection.py)、[题单](../../apps/api/src/push_kids/review_worksheets/service.py)、[历史读取](../../apps/api/src/push_kids/learning/history.py)和[历史等价改写先例](../completed/FEAT-001-HISTORICAL-KNOWLEDGE-CLEANUP.md)。FEAT-014 当前是默认关闭的本地增量。

## 2. 产品决定与待确认项

- 知识点是归档和排复习的主题。要点是本次实际学到的规则与证据范围。考点是独立可检验的能力，一个要点可产生多个考点。建议题绑定考点。教材拓展可以显示，进入复习的内容受家长确认范围约束。
- 考点准备好后自动后台拟题，每个考点优先两道有明显区别的代表题，也可只留一道有依据的题。家长可以先查看和确认学习，出题失败可独立重试。「查看题目」打开已生成内容或展示实际进度。要点和考点可逐条编辑或移除，改写后原版本的题随之失效并按新内容重出。
- 手动录入沿既有流程即时保存，保存后从家长确认的内容后台整理考点并备题。信息不足时显示待补充，手动保存和复习正常进行。
- 上传后草稿、已确认记录详情、今日复习卡承载「查看题目」。单知识点可逐页浏览全部有效建议题，今日题单是跨知识点抽样。
- 原型评审补充。今日复习卡在知识点标题与「查看原始内容」「查看题目」之间直接展示已确认的要点和考点，缺项显示「待补充」。复习卡内容可独立于建议题就绪状态读取。
- 今日候选来自当天固定复习安排内实际列出的有效知识点。候选题可来自以往或当天已经生效的考点。先各科取一个有题的知识点，再按固定计划顺序补齐。每个知识点最多一道，总共最多六道。已抽有效题同日固定，晚到题仅补空位，撤出安排或失效时移除对应题。后续复习同一知识点时优先覆盖上次未抽中的考点，再优先选近期未抽中的题。
- 历史重整包括重新提炼要点、考点、建议题，以及经核对的名称、学科内归类和等价合并。依据已确认内容和可读取、可对应的原材料核对范围。资料不足或新增范围留给家长补充。先提交全量结果清单，获批后分批改写，每批可重试、核查和恢复。
- 历史改写每批成功后即切换到新数据，归档孩子也同步改写历史内容，应用内保留归档只读属性。明确等价的知识点以正式建档时间最早者为保留项，同时间按 ID 升序。保留项沿用现有复习日期和计数，其他条目指向保留项，原材料、学习发生时间和反馈仍可追溯。合并本身不构成复习事件。

| 待确认 | 设计影响 |
| --- | --- |
| Skill 运行版本及契约 | 产品负责人确认 Skill 已测试。静态打包识别、归并、考点和独立拟题四份 Skill。模型用考点标签引用输入，服务端校验后绑定稳定 ID／修订、来源和题目。 |
| 技术约束 | 本地通过持久租约任务执行备题。云端执行使用独立、有限批次执行入口，启用前验证实际执行环境、资源上限和恢复。候选有界读取，轮换查询固定近期窗口。 |

## 3. 目标调用链和状态

~~~mermaid
flowchart LR
  Upload[现有照片提交] --> Analysis[材料核验、知识识别和历史匹配]
  Analysis --> Draft[知识点、要点与考点草稿]
  Draft --> Task[备题任务]
  Draft --> Confirm[学习确认]
  Task --> Evidence[校验后的建议题]
  Confirm --> Knowledge[正式知识、已确认考点]
  Confirm --> Plan[既有复习政策]
  Evidence --> Bank[已生效建议题]
  Knowledge --> Bank
  Plan --> Worksheet[当日题单]
  Bank --> Worksheet
  Bank --> View[查看单个知识点的题目]
  History[历史整理与批准清单] --> Knowledge
  History --> Bank
~~~

~~~mermaid
sequenceDiagram
  participant P as 家长
  participant A as 分析与备题
  participant L as 学习确认
  participant B as 已确认考点和题目
  participant W as 今日题单
  P->>A: 按现有步骤提交材料
  A-->>P: 展示知识点、要点与考点
  A->>A: 自动拟题并核对结果
  P->>L: 编辑后一次确认学习
  L->>B: 确认知识及考点版本
  A->>B: 仅发布仍匹配已确认版本的题
  P->>W: 查看今日复习题
  W->>B: 按当日计划中的知识点读取候选
  W-->>P: 当日抽样结果
~~~

~~~mermaid
stateDiagram-v2
  [*] --> Pending
  Pending --> Generating
  Generating --> Ready: 校验通过
  Generating --> Failed: 可诊断失败
  Failed --> Pending: 在限额内重试
  Ready --> Available: 所属版本已确认
  Pending --> Invalid: 草稿取消或考点替换
  Generating --> Invalid: 所属版本不再有效
  Ready --> Invalid: 考点替换或移除
  Available --> Invalid: 考点替换或移除
~~~

学习确认和拟题可任意先后完成。题目按草稿版本读，正式题库按服务端确认的版本读。重试、并发编辑、媒体删除、跨家庭或孩子切换时重新检查范围和当前版本。过时任务不得覆盖新结果。

## 4. 建议架构、数据与取舍

~~~mermaid
flowchart LR
  UI[小程序三个入口] --> Learning[学习 API]
  UI --> Worksheets[题单 API]
  Learning --> Knowledge[知识、考点与题目合同]
  Learning --> Planning[既有排期与反馈]
  WorksheetWorker[备题任务执行器] --> Agent[Agent Provider 和版本化 Skill]
  WorksheetWorker --> Knowledge
  Worksheets --> Planning
  Worksheets --> Knowledge
  Migration[历史整理和清单执行] --> Knowledge
  Migration --> Planning
~~~

- `knowledge` 作为知识身份与有效考点、建议题的建议 owner。`learning` 持有确认事务和材料绑定，`agent_processing` 持有版本化 Skill、输出验证和拟题契约。现有 `review_worksheets` 只组装家庭、孩子和上海日期范围内的题单。各域的读写通过窄合同，绑定方向在架构确认前核对代码依赖图。
- 建议分开持久化考点修订、题目内容与确认来源。有界列表按知识 ID 或固定计划查；今日批量读取候选，不为每个计划项单独查库。确定响应上限、租户前置索引和多次确认的关联唯一键后再审批实现。
- 建议沿用同日题单快照及 plan item 唯一约束。已确认题库取代打开今日时的模型拟题、搜索与专用生成队列。跨次轮换需要能从有界记录取得上次考点和近期抽题。需要核对原题单过期清理、角色读权限、后台开关及旧客户端兼容，避免遗留并行出题入口。
- 按每次打开重新抽会出现同日换题。将题面塞进提案 JSON 会使跨历史记录归并、权限与容量管理依赖学习提案。建议使用明确题库版本和已存题单快照。以有界分页和保留策略控制额外存储。
- 历史重整通过只读扫描生成受控清单，包含 scope、旧到新身份映射、预期旧值、材料可读性、目标内容和版本摘要。合并项记录原条目的建档时间和复习进度，以及最终保留项。改写阶段核对批准摘要和基线，按可独立恢复的事务批次推进。关联原记录、反馈和计划时复用知识替代与规划边界。补题失败时可恢复并订正，不产生正式学习事实。
- 搜索与生成沿用现有 Provider 权限和材料边界。外部搜索只收允许的公共概念词；历史照片或文本进入生成前核验归属和用途。实际运行器需符合云托管执行约束。后台写回需支持可恢复任务、限额、失效、归档及家庭数据清理。在线任意 Skill 发现和第三方动态插件为 deferred。

## 5. 前端设计与工程

- Frontend impact 和 engineering impact 均为 yes，影响 [UI-001](../../docs/design/frontend/ui/UI-001-parent-miniapp.md) 的确认页、记录详情和今日复习，复用当前题页及题面、答案展开。
- 沿用 `FDB-20261107-05`、`FEC-20261107-AGENT-DEVICE-MATRIX-03`。Design Revision `DREV-20261115-KNOWLEDGE-EXAM-QUESTIONS-01` 已由上方回复批准。冻结 [HTML 原型](../../docs/design/frontend/prototypes/DREV-20261115-KNOWLEDGE-EXAM-QUESTIONS-01/index.html)、[界面规格](../../docs/design/frontend/prototypes/DREV-20261115-KNOWLEDGE-EXAM-QUESTIONS-01/FRONTEND-SPEC.md)和[视口导出与 SHA-256](../../docs/design/frontend/snapshots/UI-001/DREV-20261115-KNOWLEDGE-EXAM-QUESTIONS-01/APPROVAL.md)。微信开发者工具的原生布局检查已完成，真机待验。
- 390×844 与 430×932 portrait 的全部六主题。覆盖长名称、要点／考点编辑、备题等待、零题、失败恢复、只读、题目答案、已确认详情和今日复习卡实际宿主。遵守既有主题 token、44px 触区、正文和对比度规则、主包上限以及原生返回。

## 6. 预计修改与验证

| 范围 | 预计变更及证据 |
| --- | --- |
| `agent_processing`、`learning`、`knowledge`、`persistence`、迁移 | 识别与拟题 Skill 版本、来源校验、考点与题库、编辑后失效、确认事务。真实入口验证提前生成、先确认、失败重试、并发和旧请求兼容。 |
| `planning/worksheet_projection.py`、`review_worksheets` | 暴露有界的当日知识 ID，按科目覆盖与限额抽题，同日固定、空位补齐、失效剔除、跨日行为。查验日期、归档、无可用题、原反馈不变、权限及有界 SQL。 |
| `pages/submission`、`pages/record-detail`、`components/todo-card`、`pages/review-worksheet` | 验证三个入口、分页、错误与恢复、前后台切换、两个视口的六主题原生截屏和节点；旧客户端缺新字段时仍可保存并复习。 |
| 历史整理任务、版本化清单与恢复 | 先在隔离数据库证明照片、手填、不可读材料、证据不明确、等价冲突、归档、重复执行、批次部分失败和回滚。覆盖同建档时间以及发生时间更早的历史补录。核对保留项复习日期、计数、材料、原学习记录和反馈。 |
| 当前状态文档与交付 | 完成后同步 Feature、Behavior Catalog、Architecture、UI、测试和发布事实，记录版本、独立评审和当前真实证据。 |

本地验证、预期首败、R3 独立复评及全量测试缺项见[实施证据](../evidence/EVD-20261115-KNOWLEDGE-EXAM-QUESTIONS-01.md)。微信开发者工具原生几何及截图两视口均已覆盖六主题。历史工具已在隔离环境验证。原件可读而缺少与已确认知识点对应的证据时，条目仍待家长核对。真实模型内容回放、设备及生产历史数据的完整率单独验收。

## 7. 交付、回退和生命周期

建议顺序为冻结 Skill 契约和批准 Spec／Architecture／Design，增量 Schema 与旧端兼容，验证新录入及今日取题，再在可恢复环境演练历史清单并核对差异，最后按批准清单执行实际批次。历史改写需在实际执行前另核对具体清单摘要、备份、批次和恢复点。功能切换和历史批次有各自的回退步骤。验收条件和发布阶段分别记录。

2026-11-16，后端 042 与微信开发版 0.1.21 匹配交付，开发 `DONE` 并归档。用户回复「不用验收了，删除这个case。直接上传」，移除本次开发上传的双账号和图片所有者验收门禁。独立验收为 `PARTIAL`，真实双账号、图片所有者、新业务云端主路径、真机为 `NOT_RUN`。随后产品负责人确认 0.1.21 已设为微信体验版。审核与正式发布状态待核验，题库开关关闭，长期云备题执行器待验证。隔离 MySQL 5.7 的版本并存回放覆盖 0.1.18～0.1.21，0.1.20 的旧请求仍可确认学习和完成复习。见[开发版回执](../evidence/client-0.1.21-upload/receipt.json)、[版本并存验证](../evidence/client-0.1.21-upload/overlap-compatibility.json)和[发布记录](../../docs/deploy/releases/20261116-client-0.1.21-upload.md)。

生产 Schema 经兼容版本 041 从 0027 升级至 0030。042 已接管 100% 流量，真实微信七项读取及后端版本核验通过。原历史清单已回填 45 批、264 个知识点，其中 256 个已完整备题，7 个待补充，1 个重试后仍有题目校验未通过。总计核验 1,158 道已存建议题的关联。第 36 批 6 个知识点及冻结后新增 6 个知识点的补充批待各自确认。两个旧别名待核对。见[回填记录](../evidence/EVD-20261115-KNOWLEDGE-RELEASE-PREFLIGHT.md)。
