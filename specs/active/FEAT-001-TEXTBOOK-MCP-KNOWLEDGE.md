# FEAT-001 · 按孩子的教材匹配知识点，未命中时由 AI 补充

- Status: IMPLEMENTING
- Spec revision: TEXTBOOK-MCP-KNOWLEDGE-SPEC-01
- Architecture revision: [TEXTBOOK-MCP-KNOWLEDGE-ARCH-01](../../docs/architecture/decisions/ADR-20261212-TEXTBOOK-MCP-KNOWLEDGE.md) · APPROVED
- Risk: R3。涉及外部教材查询、儿童材料、知识归属与学习写入。
- Created / Last updated: 2026-12-12。Owner 为产品负责人，实施和现状合并由 FEAT-001 维护者负责，独立 critical_reviewer 评审，家长和工程验证者验收。交付版本待定。
- 产品决定已确认。用户在决策清单第 ④ 项指定按每个孩子的教材版本和年级，通过 MCP 匹配知识点，无需提前录入。第 ⑤ 项明确外部服务不可用或没有相应内容时允许 AI 生成，参考 MCP 知识点粒度。追问后明确「仅首次新增时让家长确认，可编辑后保存。以后同一知识点直接复用」。
- 实施批准（2026-12-12，项目用户）为 APPROVED。用户在三份具名 Spec 的顺序和截图后明确「按照你说的顺序实现」，涵盖 TEXTBOOK-MCP-KNOWLEDGE-SPEC-01 及其中指定的 TEXTBOOK-MCP-KNOWLEDGE-ARCH-01。按教材匹配、错题复习、保留草稿顺序接入。新增界面另行批准，不含发布。这里的 ④、⑤ 指 Spec 决策清单的两道问题，与六项产品重构的第 4、5 项编号独立。

## 1. 家长使用流程

**第一版按实际材料按需匹配。** 不设预录教材知识点的数量、年级或全册覆盖门槛。验收看匹配是否属于这个孩子使用的教材、是否切分到可复习的目标，以及查不到时能否继续保存。

1. 家长切到当前孩子，在设置的在学科目下配置教材版本。每科独立，默认使用该孩子已确认的年级。可补册次、出版修订和英语起始年级。没有配置仍能录入。不同孩子、不同科目不互相沿用教材。
2. 上传材料时按实际任务提取目标。新目标用本批次冻结的科目、版本、年级、册次和公开课名或概念查 MCP。已有学习目标先检查是否可以直接复用。换教材只影响后续输入，历史补录优先用本次明确的信息。跨学年资料不能用当前年级强行匹配。
3. 教材服务不可用、未覆盖、返回空集合或只有错版、错年级、错册候选时，允许 AI 按本次材料生成知识点，标明「AI 补充」和原因。外部来源和 AI 都不可用时仍可手填。缺乏材料证据时请家长补充，不能按年级猜测学过的内容。
4. **首次新增的 AI 知识点**展示建议名称、学习目标、本次考点、原材料依据及与相近知识点的区别。家长可直接确认、编辑后确认、改选已有知识点或暂不保存。界面不要求家长编写概念代码。一次「识别并保存」不能替代这次新增确认。
5. **再次遇到同一知识点**，复用已确认定义，保留已有进度，只补本次学习发生、证据和新涉及的考点。无需重复确认定义。是否提交本次学习仍遵守该次的授权。确认过一个孩子的内容不会给其他孩子生成学习或排期。
6. 同批有已确认目标和新建议时，可提交的项目先按授权保存，其余逐项待确认。明确显示已保存和待处理数，取消待处理项不回滚已保存内容。确认后按普通学习规则形成记录及复习，模型不评分、不判掌握、不定日期。

## 2. 知识点颗粒度

一个知识点应当能独立讲清、单独出题、独立复习。用 MCP 中与目标有关的课标要点和课时目标校准范围。课名用于定位，材料决定实际学了什么。本次涉及的条件、规则分支和例子记在考点或证据中。**同一目标换例子不新增，独立目标共享同一课名也要分开。**

| 材料举例 | 知识点 | 本次范围与合并边界 |
| --- | --- | --- |
| 分子、分母同时乘或除以同一非零数，观察分数大小 | 分数的基本性质 | 倍数、例题和本次练习的变换方向记在考点。不得扩大成整章「分数」。独立练习比较大小或约分时按实际任务区分 |
| 练习 6 的分合，次日练习 7 的分合 | 数的分合 | 两次学习，一份知识进度。按数位分解两位数是另一目标 |
| 题中车辆、动物或数值改变 | 鸡兔同笼 | 以数量关系和方法为准。相遇与追及分别建目标 |
| 《观潮》只练按顺序梳理景物变化 | 按顺序梳理景物变化 | 课名作为出处。不能把查到的三项课标一起记为已学 |
| 认读「清、晴、情」，以后听写「清」 | 清、晴、情分别建目标 | 同一个字的认读、书写、听写分别记考点，列表可分组 |
| 记忆 apple 的水果义，再练拼写 | apple 的该义项 | 词义、拼写按证据追加，不合并同名专名。独立练习名词复数时用语法目标 |
| I can swim 和 I can run | I can + 动作，表达能力 | 动词替换复用。Can I… 请求许可另建句式目标 |

参照[原粒度合同 §4](FEAT-001-CANONICAL-KNOWLEDGE-INTAKE.md#4-粒度规范键与反例)。识别技能提供片段和练习意图，匹配技能辅助区分新目标与新考点。识别阶段允许按字组、词类展示，持久身份仍按单字、词条和必要义项处理。上表是回归样例，不能实现为知识点白名单。MCP 暂不可用时用同一套粒度规则和已验证样例校准，不编造 MCP 引用。

## 3. 匹配、异常及保存

| 实际条件 | 处理 |
| --- | --- |
| 本家庭已有结构和语义唯一等价的目标 | 直接复用。仅有名称相同、向量相似或同一课标编号不充分 |
| MCP 返回匹配本册的可靠候选 | 核对学科、版本、年级、册次和实际任务。只采用有证据的目标。教材映射为参考，不自动授权创建新定义 |
| 只有通用课标、其他版本或无结果 | 可参考适用粒度，教材出处保持未核实。无可复用目标时生成可编辑建议 |
| 教材服务超时或不可用 | 记录真实失败原因，继续按材料生成。不能把超时记录为「该书无此知识点」 |
| 同名异义、多项均可能、配置与材料矛盾 | 展示区别供家长核对，不能用 AI 新建绕过冲突 |
| 本地历史查询失败、结果被截断或身份未能核实 | 保留建议，重试核对后再决定是否新增。查询失败与确实无项分别记录 |
| 已生成建议后服务恢复、两位家长并发、编辑后匹配已有目标 | 提交前重新查重。复用等价目标，保留家长选择，不重复建学习和复习进度 |
| 错题录入或纠正 | 归类可消费同一口径。错题收录、确认知识定义、确认已学习三者授权分开。沿用[错题集](FEAT-017-MISTAKE-NOTEBOOK.md)及[3B 提案](FEAT-017-MISTAKE-REVIEW.md)各自范围 |

~~~mermaid
stateDiagram-v2
  [*] --> Resolve: 已有直接证据
  Resolve --> Reuse: 唯一等价
  Resolve --> Match: 本地查无等价目标
  Resolve --> Check: 本地查询失败或歧义
  Match --> Check: 材料与实际候选冲突
  Match --> Reuse: 经核验映射到已有身份
  Match --> Draft: 需要新定义或无可用教材结果
  Draft --> Check: AI 建议待首次确认
  Check --> Resolve: 家长改选或重查
  Check --> Confirmed: 家长核对并确认新定义
  Confirmed --> Save: 重验身份且本次学习获授权
  Reuse --> Save: 本次学习获授权
  Check --> [*]: 放弃本项
  Save --> [*]: 正式收据
~~~

上图描述普通学习的单个目标。仅在未决页确认新增且本次学习获授权才走新增提交。已学习的目标保持原进度，复习反馈另由家长提交。

## 4. 调用与当前版本差异

~~~mermaid
sequenceDiagram
  actor P as 家长
  participant UI as 设置和学习录入
  participant L as learning
  participant A as agent_processing
  participant M as kebiao MCP
  participant H as 受限历史查询
  participant K as knowledge
  P->>UI: 选择孩子及各科教材，提交学习材料
  UI->>L: 本次材料、确认意图和本批覆盖
  L->>L: 冻结所属档案、正式年级和教材快照
  L->>A: 通过已有任务提取有依据的目标
  A->>H: 检索同家庭同孩子候选
  H-->>A: 有界候选和查询完成情况
  opt 新目标且存在安全的公开查询
    A->>M: 只发学科、版本、年级、册次和公开课题
    M-->>A: 教材候选或不可用
  end
  A-->>L: 经校验的候选和证据，必要时含 AI 补充建议
  L->>K: 核验身份、粒度与来源
  alt 首次新增
    L-->>UI: 待确认项、来源、范围和依据
    P->>UI: 编辑后确认，或改选已有知识
    UI->>L: 附输入版本和幂等键的片段决定
  else 已有明确目标
    L->>L: 复用定义并检查原有保存授权
  end
  L->>K: 事务内复查并按授权提交
  L-->>UI: 正式收据或待处理原因
~~~

调用依赖、取舍、扩展限制、回退和安全边界见[架构图与 ADR](../../docs/architecture/decisions/ADR-20261212-TEXTBOOK-MCP-KNOWLEDGE.md)。任务中查历史沿用受限历史搜索或注入的查询合同，禁止增加环依赖。

| 基线与证据 | 需要修订的范围 |
| --- | --- |
| [FEAT-005 教材配置](../../docs/domain/features/FEAT-005-multi-child-profiles.md) FEAT-005-STATE-20261212-CURRICULUM-01、[FEAT-013](../../docs/domain/features/FEAT-013-annual-grade-promotion.md) | 本地已有[逐科设置](../../apps/miniprogram/pages/settings/curriculum.js)、[版本校验](../../apps/api/src/push_kids/children/curriculum_preferences.py)和[输入快照](../../apps/api/src/push_kids/learning/intake.py)。复用同一入口和正式年级。现有未核验值不能直接充当教材命中 |
| [MCP Spec01](FEAT-001-MCP-CURRICULUM.md)与[旧教材校准](FEAT-001-TEXTBOOK-GROUNDED-KNOWLEDGE.md) | 原运行时仅开放通用课标查询。本增量按独立批准合同接入章节检索，公开服务曾做过[公开样例验证](../evidence/EVD-20261212-TEXTBOOK-MCP-KNOWLEDGE-01.md) |
| [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md) FEAT-STATE-20261212-INTAKE-01、[规范知识](FEAT-001-CANONICAL-KNOWLEDGE-INTAKE.md) §1–5、[自动保存](FEAT-001-AUTOMATIC-INTAKE-SAVE.md) A06 | 原版按已登记规则和家长私有补充处理。新目标取消预录门槛，允许教材故障或无项时由 AI 提议。保留显式首次确认，改进按结构复用。原有普通成功项按原授权保存 |
| [FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md)、[FEAT-017](../../docs/domain/features/FEAT-017-mistake-notebook.md)、[FEAT-006](../../docs/domain/features/FEAT-006-data-cleanup-and-family-reset.md) | 保留真实考点、既有排期、错题与学习隔离、家庭清理。无全册导入、历史进度重建、题单扩容、批改扩权或跨家庭共享 |

## 5. 接口、文件和前端设计

- 沿用 `/children/{child_id}/curriculum-preferences`、学习提交和 `/submissions/{id}/knowledge-resolutions`。扩展受限的候选来源、原因、教材快照和可编辑范围。客户端不能声明命中、来源、他人定义或自行分配身份。只读 403、跨家庭或孩子 404、过期与冲突 409、非法范围 422。查询不写库，失败或编辑保留未决项。旧端不自动提交无法表达的新建议。
- 预计后端涉及 children/curriculum_preferences、learning/intake、resolutions、schemas、save_results、knowledge/identity、catalog_contracts、catalog_repository 及受控的 agent_processing 教材适配、模型结构和校验。沿用一次至多 400 个目标、每段 20 个，数据库按家庭和孩子有界读取，禁止逐条查全库。前端预计涉及 settings/curriculum、records、record-detail 及共用确认表单。
- Frontend impact: yes。Frontend engineering impact: yes。基线 FDB-20261107-05、FEC-20261107-AGENT-DEVICE-MATRIX-03。[UI-001](../../docs/design/frontend/ui/UI-001-parent-miniapp.md) UI-STATE-20261212-INTAKE-01。原 DREV-20261212-CANONICAL-KNOWLEDGE-01 和 AUTO-INTAKE-01 继续描述原版。新增[DREV-20261212-TEXTBOOK-MCP-KNOWLEDGE-01](../../docs/design/frontend/prototypes/DREV-20261212-TEXTBOOK-MCP-KNOWLEDGE-01/index.html)及[清单](../../docs/design/frontend/snapshots/UI-001/DREV-20261212-TEXTBOOK-MCP-KNOWLEDGE-01/APPROVAL.md)。六主题 × 两视口 × 十场景设计导出已校验，待设计批准、原生接入和真机验收。无工程例外。
- 六主题 × 390×844、430×932 验证切孩子、各科版本、空配置、冲突、错版、未命中、首次编辑、改选、部分保存、只读和重试。覆盖长文案、焦点、键盘、读屏、深色对比、44px 触区、FEC-PERF-READ-001 至 004 和 1,500,000 字节源码上限。原生节点和截图、真机另记。

## 6. 验收、发布与状态

| 编号 | 测试与必要结果 |
| --- | --- |
| TK00 | [公开样例](../evidence/EVD-20261212-TEXTBOOK-MCP-KNOWLEDGE-01.md)已核对工具结构、正例和反例。应用已做合成联调，真实内容待验 |
| TK01 | 两个孩子、不同科目不同版本、同版不同年级、换册、确认升年级、跨学年补录、本批覆盖、切换档案和迟到结果。核对快照与实际出站，历史不变 |
| TK02 | 合成 MCP 协议测试覆盖查询解析正确但实际教材错误、错册、跨版推荐、同课多条、空结果、超时、限流、注入、超量和取消。无无关内容或私有数据出站 |
| TK03 | 按 §2 逐项做正反例，另测空白证据、单题双目标、同名异义和同一材料在 MCP 成功与不可用两种条件下的粒度。分别登记误合并、误拆分、虚构来源和未证实范围。固定夹具不得发生其中任何一种 |
| TK04 | 首次新增先待确认。编辑、放弃、改选、同一批部分保存、已确认目标再次遇到、双家长并发和旧版重放。核对正常学习及复习只按授权创建，未确认新增写入和重复进度均为 0 |
| TK05 | 集成核验错题与学习隔离、历史故障和完整空结果、跨家庭、只读、撤权、归档、失租、删除与恢复。SQLite 和 MySQL 5.7 验证同键请求、结构化防重、索引和响应预算 |
| TK06 | 六主题双视口、源码预算、设计清单、前端测试、Python 单元/集成/合同、Ruff、mypy 与架构检查。独立评审和真实内容验收分别记录 |

实施与架构获批后先验证受控适配及知识身份，再验证结果页、灰度开关与回退。由 FEAT-001 维护者合并验证后的 Feature、BHV-003/004/005/014/022/032、架构、UI、测试及发布说明。上线前核对第三方使用条件、署名、隐私与内容质量，另按发布手册取得授权。

2026-12-12 · IMPLEMENTING。本地后端已接入受控章节查证、AI 建议、首次确认和复用。两项新能力默认关闭。TK00 的[公开样例](../evidence/EVD-20261212-TEXTBOOK-MCP-KNOWLEDGE-01.md)独立于合成联调，未用真实儿童材料验收。服务端 R3 修复后复评通过。见[本次验证与剩余范围](../evidence/EVD-20261212-LEARNING-3456-01.md)。Spec01 和 ARCH-01 已批准，DREV-01 待批准。保留在 active，两端均未云交付。
