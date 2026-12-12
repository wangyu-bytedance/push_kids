# FEAT-017 · 错题录入与待复习（决策 3B）

- Status: IMPLEMENTING
- Spec revision: MISTAKE-REVIEW-SPEC-01
- Architecture revision: MISTAKE-REVIEW-ARCH-01（本文件 §4，APPROVED）
- Risk: R2。涉及错题、学习和排期的读取合同、分页筛选和家长确认入口。沿用现有写权限、删除和媒体边界。
- Created / Last updated: 2026-12-12
- Owner: 产品负责人。实施与文档合并由 FEAT-017 维护者负责，独立 reviewer 复核，工程验证者和家长验收。目标版本待定。
- 产品决定已确认。2026-12-12 用户在「保存错题后，是否进入正常学习和复习体系？」选择 B，指定「录入 待复习 两个状态」，随后确认「仍为『待复习』，只有从未加入或没有后续安排时显示『录入』」。
- 实施批准（2026-12-12，项目用户）为 APPROVED。用户在三份具名 Spec 的顺序和截图后明确「按照你说的顺序实现」，涵盖 MISTAKE-REVIEW-SPEC-01 及其中指定的 MISTAKE-REVIEW-ARCH-01。按教材匹配、错题复习、保留草稿顺序接入。新增界面另行批准，不含发布。此处记录产品选择，未改变已验证的原版、判题、导航及发布事实。

## 1. 家长能看到的结果

错题只有 **录入** 和 **待复习** 两个状态。家长可以在上传结果页直接确认已经学习并加入正常复习，也可以日后从详情确认。结果页默认不勾选。保存错题和确认学习可以在同一页完成，分别以实际提交成功为准。

| 场景 | 错题状态 | 对学习与复习的影响 |
| --- | --- | --- |
| 第一次收录，家长未勾选或取消确认 | 录入 | 只保存错题。老师错标、家长指定和 AI 确定错误遵循同一规则 |
| 尚未归类，或确认失败且没有原有安排 | 录入 | 可补充知识点或重试。已保存的错题保留 |
| 家长确认已学习，关联的知识有有效复习安排 | 待复习 | 走正常学习记录和复习计划。已有安排按既有规则复用 |
| 这一次复习完成，下一次已安排 | 待复习 | 保留正常复习进度。下一次尚未到期也保持此状态 |
| 本次已完成且没有后续安排，或最后一项安排已失效 | 录入 | 保留错题和独立确认过的学习历史 |
| 有效安排再次建立 | 待复习 | 按最新安排显示，不重复记学习 |

~~~mermaid
stateDiagram-v2
  state "录入" as Recorded
  state "待复习" as Pending
  [*] --> Recorded: 首次收录
  Recorded --> Pending: 经家长确认关联的学习有有效复习安排
  Pending --> Pending: 仍有未完成或后续安排
  Pending --> Recorded: 已无有效安排
~~~

「请家长核对、待补图、未收录」属于输入回执。尚未收录的题不进入此状态机。归类缺失时提示「核对知识点」。移除新版列表和详情的「待归类、待整理、已整理」状态及手动整理开关。筛选可选全部、录入、待复习，全部只清除筛选。完成一次复习只记录在普通复习历史中，不再增加错题状态。

## 2. 交互与保护

1. 照片识别、家长补选或手动保存后，在结果页按题展示。可写家长可为已收录且归类明确的题选择「已学习，加入复习」。不预选，不把一题的选择应用到同批其他题。无归类的题可先去核对，返回后保留其余选择。
2. 确认前列明孩子、所选题目、知识点、实际考点、学习日期及写入影响。错题发生日与学习日可以不同，沿用已有历史补录规则。只读成员只查看。退出、取消或仅查看不写学习。
3. 每次确认绑定具体作答。逐项显示结果，失败只重试未成功项。与详情共用幂等规则。同次作答、同一学习日期、同一知识范围从两处重复确认只产生一次学习。超时先核实原结果，切家庭、孩子、角色或离页后丢弃迟到响应。
4. 正常复习按知识点排期并接收家长反馈。错题页不单设计划，不因一次完成就判定掌握。单独收录、核对、改备注或再次作答不写学习和反馈，不重置已有复习进度。报表只统计正常学习路径已经确认的事实。
5. 按题判断的建议示例。家长上传三道错题，第一道和第二道考同一知识点，第三道尚未归类。家长只确认第一道已讲解并加入复习。第一道显示待复习，另外两道显示录入。第一道今天完成、下周已排期，仍为待复习。最后一项有效安排结束后显示录入。

## 3. 当前基线与冲突处理

| 基线 | 已实现范围和本次增量 |
| --- | --- |
| [错题集 Spec01](FEAT-017-MISTAKE-NOTEBOOK.md) §1、§3、§5、M04/M05/M09 与 [FEAT-017-STATE-20261212-02](../../docs/domain/features/FEAT-017-mistake-notebook.md) | 原版通过[详情](../../apps/miniprogram/pages/mistakes/detail.wxml)单独确认，列表按[整理标记](../../apps/miniprogram/pages/mistakes/actions.js)筛选。3B 扩展结果页并替换用户可见的状态语义，保留详情入口及家长确认要求 |
| [独立判题](FEAT-017-AI-MISTAKE-CHECK.md)与[记录页](../../apps/miniprogram/pages/records/mistakes.wxml) | 不改判断、重试、补图、误收纠正及来源。判题不能代家长确认已学习 |
| [FEAT-001-20261212-MISTAKES-02](../../docs/domain/features/FEAT-001-push-kids-mvp.md)、[FEAT-014-STATE-20261212-FOCUSED-REVIEW-01](../../docs/domain/features/FEAT-014-daily-review-worksheet.md) | 沿用独立学习、既有知识进度、排期和反馈。后续是否有安排由正常复习体系判定，不能用当天是否展示卡片代替 |
| [FEAT-006-20261212-MISTAKES-02](../../docs/domain/features/FEAT-006-data-cleanup-and-family-reset.md) | 删除错题或纠正误收只影响相应错题及关联。已独立确认的学习和反馈继续保留，家庭和孩子清理合同不变 |

## 4. 调用关系与架构提案

~~~mermaid
flowchart LR
  Result[上传结果] --> Action[逐题确认]
  Detail[错题详情] --> Action
  Action --> Command[mistakes.learning_link]
  Command --> Learning[learning.mistake_commands]
  Learning --> Commit[learning.commit]
  Commit --> Planning[planning 正常复习]
  Views[回执 / 列表 / 详情] --> Query[mistakes.queries]
  Query --> Read[learning 按授权来源查询复习关联]
  Read --> Schedule[planning 有效安排查询合同]
~~~

~~~mermaid
sequenceDiagram
  actor Parent as 家长
  participant UI as 结果页或详情
  participant M as 错题服务
  participant L as 学习服务
  participant P as 正常复习
  UI->>M: 读取已收录题及可确认范围
  M-->>UI: 真实作答标识、版本、知识点和当前状态
  opt 家长勾选并明确确认已学习
    Parent->>UI: 核对范围与学习日期
    UI->>M: 逐题提交幂等学习命令
    M->>L: 验证归属、版本、知识与同次确认
    L->>P: 新建或复用正常安排
    M-->>UI: 同一事务提交后的收据或原有收据
  end
  UI->>M: 刷新受影响的结果
  M->>L: 按本题已确认来源查询
  L->>P: 读取有效安排，含未来日期
  M-->>UI: 录入或待复习
~~~

- **判定单位。** 建议按原题汇总所有仍有效的作答关联。沿用 [MistakeLearningLink](../../apps/api/src/push_kids/mistakes/models.py) → 学习记录 → 实际学习的知识项 → 正常复习安排。任一已确认关联仍有未完或后续安排，即为待复习。仅有相同知识点、相似题、另一孩子的安排或历史收据均不足以判定。不得用当前选题、当天预算或到期日已过推断没有安排。
- **读写分工。** 推荐服务端依据真实关联派生状态。另存一份可编辑状态会在改期、反馈和纠错后失去同步。由 learning 通过受限只读合同提供可用于数据库筛选的关联条件，planning 定义有效安排，mistakes 只管理题目与确认来源。保留原依赖方向，禁止反向导入或跨域写表。沿用[已有 ADR](../../docs/architecture/decisions/ADR-20261212-LEARNING-IDENTITY-AND-INTAKE.md)，本增量不新增独立排期服务、模型调用或后台同步任务。
- **接口。** 建议在结果、列表和详情补充只读 `review_state`，值限 `recorded` 和 `pending_review`。列表支持同名筛选。保留原 `state` 给旧客户端读取和筛选，不得据旧值推算是否加入。服务端按授权的输入和作答提供确认所需的版本与知识范围，旧回执缺字段时不可猜最新作答。复用 [POST /mistakes/{qid}/learning-command](../../apps/api/src/push_kids/mistakes/learning_link.py)，客户端不能直写复习状态。结果页和详情使用同一确认逻辑。
- **恢复与安全。** 按家庭和孩子查写，重验角色、档案、删除冻结及作答归属。只读拒绝写，跨家庭或孩子不可见，旧版本、同键异参和归类冲突要求重新核对。未确认、未来日期及无效范围拒绝提交。查询失败显示重试，不得伪装成录入。记录必要的结果分类和计数，禁记题图、原文和作答。误收撤销后重新按剩余关联计算。
- **规模与兼容。** 数据库先筛选、计数，再稳定分页，禁止整页取回后过滤、逐题查计划或翻全量历史。沿用默认 20、上限 50、客户端 100 条窗口及单批 20 题。游标绑定家庭、孩子、筛选和相关版本，安排或关联变更影响结果时要求刷新。复用原索引并用大数据量查询计划证明性能。2026-12-12 实施前补列索引明细。25,000 条学习关联的 SQLite 计划在子查询按家庭扫描，故在既有 `knowledge_occurrences` 增加 `ix_knowledge_occurrences_family_record_knowledge (family_id, learning_record_id, knowledge_item_id)`，由 `persistence/models.py` 和 Alembic `20261212_0035`（接 0034）声明。保留旧索引，回退可仅删除新索引。验证 SQLite 与 MySQL 5.7 查询计划、升降级及规模。结果超出包体预算时只传对应作答标识、版本、状态及 `scope_deferred`，按该次作答读详情再确认。旧数据按真实关联读取，无批量补写学习或复习。开放现有只读筛选，封闭两态值和写命令，延后旧整理字段移除。

## 5. 界面和文件范围

- Frontend impact: yes。Frontend engineering impact: yes。[UI-001](../../docs/design/frontend/ui/UI-001-parent-miniapp.md) 和 [UI-019](../../docs/design/frontend/ui/UI-019-mistake-notebook.md)。基线 FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03。原稿 DREV-20261212-MISTAKE-NOTEBOOK-01、DREV-20261212-AI-MISTAKE-CHECK-01 不覆盖新增交互。新增[DREV-20261212-MISTAKE-REVIEW-01](../../docs/design/frontend/prototypes/DREV-20261212-MISTAKE-REVIEW-01/index.html)及[清单](../../docs/design/frontend/snapshots/UI-019/DREV-20261212-MISTAKE-REVIEW-01/APPROVAL.md)。六主题 × 两视口 × 十场景设计导出已校验，待设计批准、原生接入和真机验收。无工程例外。
- 预计调整小程序 pages/records/mistakes、pages/mistakes 下的 actions、index 和 detail，复用确认组件与语义主题。覆盖默认未选、部分可选、确认、失败重试、未归类、只读、列表筛选和详情。六主题 × 390×844 / 430×932，检查原生节点、截图、44px 触区、深色对比、焦点读屏、长文本、键盘和弱网。延续 FEC-PERF-READ-001 至 004 和 1,500,000 字节源码上限。
- 后端预期调整 mistakes 下的 router、queries、intake、learning_link，learning/mistake_commands 和 planning 只读合同。验证、提交、事务与排期继续归各自领域。无新反馈入口或报表口径。实施后按实际 diff 合并 FEAT-017、FEAT-001、BHV-048、UI-001/019、架构、测试和发布说明，复查 FEAT-006/014。

## 6. 必验点、回退及记录

| 编号 | 可观察结果与验证方式 |
| --- | --- |
| MR01 | 手填、指定、老师错标、AI 判错首次入集均为录入。未勾选或取消无学习写入。未决项不进列表。用 API 集成与页面事件核对 |
| MR02 | 同批部分选择、先补归类、详情和结果页并发、超时重试均只记录实际确认项。旧作答不串到最新一次。用真实事务和隔离 MySQL 并发验证 |
| MR03 | 覆盖未来排期、当日完成后还有下次、无后续、重新加入、多知识点、同知识不同题及同题多次作答。三处状态、筛选与总数一致。验证计划未重置、无自动反馈或重复报表计数 |
| MR04 | 只读、切孩子或家庭、归档、撤权、删除、纠正和迟到重放。关联去除后只影响相应题目，独立学习保留。读取失败可重试 |
| MR05 | 混合客户端、原整理标记与新状态互不覆盖。SQLite 和 MySQL 5.7 下至少 5 万题、10 万次作答，核对稳定游标、精确计数、租户前导索引、每页常数次查询和响应预算 |
| MR06 | 六主题两档交互和真机验收单列。前端测试、后端单元与集成、Ruff、mypy、架构、主题、设计和小程序检查均保留版本化证据 |

Spec 和架构已获批。新版界面按独立设计批准接入。先交付兼容读取，再开放结果页确认和两态筛选。旧服务缺少新能力时保留原详情确认路径。回退停用新入口和筛选，保留已确认记录与复习历史。按项目发布流程独立授权。

2026-12-12 · IMPLEMENTING。本地服务端已接入按题派生状态、筛选、精确作答回执及 0035 复合索引。学习命令共用原写路径。客户端尚沿用详情确认和整理标记。服务端 R2 首轮通过。见[本次验证与剩余范围](../evidence/EVD-20261212-LEARNING-3456-01.md)。Spec01 和 ARCH-01 已批准，DREV-01 待批准。保留在 active，两端均未云交付。
