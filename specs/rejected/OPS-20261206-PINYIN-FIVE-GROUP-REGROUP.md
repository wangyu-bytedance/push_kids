# FEAT-001 / FEAT-014 — 单一孩子的拼音五类重组

- Status: REJECTED（被后续获批范围替代，未按本草案独立实施）
- Disposition: 2026-12-07 已批准并交付的[三科目录刷新](../completed/OPS-20261206-THREE-SUBJECT-CATALOG-REFRESH.md)覆盖拼音五类及跨科历史关联，使用其精确清单与语义。本草案不再作为活动实施任务；以下270项/38源等数字保留为2026-12-06提案时基线，不代表当前库。此处不追认原草案批准，也不把后续三科方案等同于本草案。
- Risk: R3 — 云端既有知识身份和复习排期改写；保留全部原始事实，要求备份、恢复演练与独立评审。
- Spec revision: `SPEC-20261206-PINYIN-REGROUP-01`
- Architecture revision: `ARCH-20261206-PINYIN-REGROUP-01`
- Created / Last updated: 2026-12-06
- Owner / Implementer / Feature merge owner: 主会话 Codex；产品决定由用户批准。
- Reviewer: 实施后按 REVIEW.md 派发 critical_reviewer，只读独立评审固定快照。
- Affected Feature IDs: FEAT-001、FEAT-014；Behavior: BHV-005/006/032/034。
- Feature baselines: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md) `FEAT-STATE-20261130-LEARNING-PHOTO-CROP-02`、[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md) `FEAT-014-CURRENT-20261130-KG-MATH-01`。
- User confirmation: 用户2026-12-06要求修改当前所查孩子的数据库，并明确答复“韵母要分成两类，最终共五类”。这是目标及分类确认；尚未批准本Spec、归档语义、复习初始化和执行清单。
- Approved Task Spec / Architecture revision: PENDING。
- Frontend impact / Frontend engineering impact: no / no。仅调整获授权孩子的数据，复用既有知识、历史、题库、计划展示，不改前端源码、布局、交互及主题合同。
- UI / FDB / FEC / Design Revision / editable source / exports / snapshot manifest: N/A，无前端实施；既有长名称展示仍需应用只读核验。
- External design dependency: none。
- Template: FEATURE-SPEC.md，按一次性生产数据操作裁剪；实际改变知识与排期，不按纯重构处理。

## 0. 目标和范围

仅将当前已定位孩子的语文拼音知识重组为五个有效知识点，每个知识点只有一个自动复习进度：

| 分类 | 目标名称 | 已确认范围边界 |
|---|---|---|
| 声母 | 声母 | 已有声母的认读、辨形、平翘舌、四线格书写及对应两拼/三拼练习 |
| 基础韵母 | 基础韵母 | 单韵母、复韵母、特殊韵母er及已有相关音节认读/书写；er不改称复韵母 |
| 鼻韵母 | 前鼻韵母与后鼻韵母 | 已确认an/en/in/un/ün、ang/eng/ing/ong及相应辨读、分类和音节 |
| 整体认读音节 | 整体认读音节 | 已确认的16个整体认读音节及书写、对应关系 |
| 声调 | 声调与标调规则 | 已确认四声辨读、i去点、ui等标调规则；不能从分类名补造未确认细项 |

范围仅为此次存量整理。没有未来输入自动强制五类的全局规则、全家庭清理、模型Prompt修改、Schema/API变更、服务部署或前端发布授权。

## 1. 事实、决定和待批准设计

- 只读云端快照：全部知识270，有效249，已替代历史21；学习记录120；ReviewFeedback449（448次非跳过反馈）。
- 关键词命中45条，其中42条有效；人工按教学目标排除4条识字/写词语项目后，38条为本次拼音源条目，历史复习计数合计59。
- “看拼音写词语”、借助拼音认读明确汉字/生活短语、拼音本封面识字以及对应“写作业”汉字识读，保留各自原学习目标和进度。不能仅凭名称含“拼音”迁移。
- 38条源包含混合目标。一条可为多个新分类提供已确认来源。分组成员数12/17/5/5/9存在重叠，不能相加当作源条目数。
- 仅名为“拼音”的源条目存储证据为空。建议保留原记录并退出单独排期，不用其模糊范围生成任何新已学细项。
- 当前维护服务仅支持一个规范项改名及单一完整覆盖；planning会撤下被替代的当前/未来pending项且不补排。不能把混合项伪装成被一个较窄分类完全覆盖。
- 本轮只读复核没有写数据库；生产备份、实施、测试和独立评审均NOT_RUN。

私有逐条对照位于本聊天产物目录，不把孩子内容、数据库身份或材料证据写入仓库：

- 对照：`/Users/bytedance/.codex/visualizations/2026/12/06/01a24be9-68c3-7120-bcb3-4c771929d2cd/旺仔-拼音五类合并对照-01.md`
- 草案JSON：同目录`旺仔-拼音五类合并草案-01.json`，SHA-256 `f9614ee3f01bfc606f7b230c4ac3bd79294aa834ec4e5653005aa5d150fc884e`。
- 草案编号只用于阅读，不是数据库主键；实施前生成精确family/child/subject/Knowledge/Review ID、版本、来源关联、计划及题库状态的私有执行清单。旧值或分类范围变化需停下重审，不能用模糊名称匹配写入。

## 2. 推荐方案、替代方案和取舍

推荐：新增五个规范知识身份及五个Review；原38条保留在历史层，退出当前独立排期。新增关联仅复用已经确认的学习材料，不创建LearningRecord或Feedback。来源和历史事实留在原身份，避免把局部练习的59次反馈伪装成整类复习次数。

| 方案 | 优点 | 代价/决定 |
|---|---|---|
| 五个规范身份，旧事实保留，新进度从0开始 | 分组范围、来源和新复习次数含义明确，最易恢复 | 推荐；历史59次仍在旧项，不成为五类的虚构次数 |
| 选五个旧项改名，叠加旧Review次数/阶段 | 改动条数较少 | 拒绝：局部练习不等于全类完成，混合项与鼻韵母拆分易丢来源 |
| 只前端折叠或批量改为同名 | 展示改动少 | 拒绝：旧Review仍重复排期，身份唯一约束也可能冲突 |
| 删除旧项并移动全部历史 | 存储表面整洁 | 拒绝：破坏原确认/反馈归属，恢复困难 |

本修订批准同时确认：五类重组、新进度0次、执行日次日首次检查、四条识字项目不变、混合项历史留存方案。用户如选择继承进度，须先另定可验证的投影规则并升Spec修订。

## 3. 数据与复习合同

1. 五个规范知识仅承接明确来源的细项；以`(family,child,target,learning_record)`去重添加KnowledgeOccurrence，保留原源关联和发生时间。新增关联的created_at用迁移时间，不伪造过去录入时间。空泛源不新增关联。
2. 不修改LearningRecord、原KnowledgeOccurrence、原ReviewFeedback或原提案/原图；旧Review事实字段和计数不变。新Review的count/step/heat/lapse为0，last_reviewed/last_feedback为空。
3. 首次due_date、queue_eligible_on为执行时上海日期的次日。五类随后只由现有确定性规划政策安排，仍尊重每日分钟预算，不生成过去Todo债务，也不强塞入已固定当日计划。
4. 原38条标记`superseded`并记录专用`parent_pinyin_regroup_v1`修订。单一完整承接项可有covering FK；多类共同承接或范围不明的源用NULL，不谎称单一完整覆盖。源到目标的完整映射保留在私有迁移/恢复清单及明确来源关联中。
5. 这一批的NULL承接关系是显式家长重组归档，不走AI的`single_full_coverage_v1`。`review_active`字段可保持原历史投影；自动排期是否有效仍由Knowledge状态决定。不得用停用科目实现归档。
6. 既有一条拼音历史项当前指向本次源项；其单一基础韵母范围可直接重连到新基础韵母，避免形成悬空承接链。无关历史项不动。
7. 调用planning拥有的撤排/统计/库存失效合同：仅撤下执行日及未来相关pending自动项，保留终态历史，不补排、不改其他项目。发现任何人工预约、处理中反馈、题单租约或源状态漂移时先中止并重生成清单。
8. 原题库与建议题保留原归属；不得只换knowledge_id而把不匹配的题挪到新分类。新五类的考点只能由明确原材料形成经批准的限定输入，再走现有备题合同；未准备完如实为queued/待准备，不把有Review当作题库验收通过。
9. 预计有效249→216，知识总量270→275，历史21→59。新增学习事件0，新增反馈0。新Occurrence数量以实际去重后的来源清单为准，不能断言关联总数不变。

## 4. 调用图、架构、时序与状态

```mermaid
flowchart LR
  CLI[受控维护入口] --> Manifest[精确清单与摘要校验]
  Manifest --> K[knowledge 家长重组维护合同]
  K --> P[planning 新进度及撤排合同]
  K --> M[knowledge 已确认范围与备题合同]
  K --> DB[(同一MySQL事务)]
  P --> DB
  M --> DB
  R[现有历史与题单读取] --> DB
```

这是调用图和受影响部署/数据边界图；新入口只在受控本地维护环境，不加入HTTP或后台常驻执行器。工具依赖知识/规划的公开维护合同；知识层不直接拥有Review写入，规划不反向依赖维护工具；domain.py仍为纯政策。不新增共享抽象，不改模块拆分及依赖方向。扩展点closed，仅本次同一scope和精确五类；其他孩子/主题及自动分类deferred。

```mermaid
sequenceDiagram
  participant U as 用户/管理员
  participant C as 维护入口
  participant K as 知识维护
  participant P as 规划维护
  participant D as MySQL
  C->>D: 只读清单及可恢复前像
  C-->>U: 五类映射、预期差异、摘要
  U->>C: 批准Spec及匹配清单
  U->>D: 按发布手册确认成功备份
  C->>D: 锁family→child及精确知识/Review/计划行
  C->>K: 校验版本、创建五身份、链接真实来源、归档旧项
  K->>P: 初始化五份进度、撤旧pending、更新派生统计
  C->>D: 同事务校验计数和不变量后commit
  C-->>U: 实际差异、只读应用核验及恢复引用
```

```mermaid
stateDiagram-v2
  [*] --> Planned: 只读清单
  Planned --> Approved: Spec与范围获批
  Approved --> BackedUp: 新备份成功且隔离恢复路径可用
  BackedUp --> Applied: 精确前置状态匹配及原子提交
  Applied --> Verified: 云端对账与应用只读核验
  BackedUp --> Unchanged: 任何冲突或事务失败
  Applied --> RecoveryReview: 提交后语义问题
```

ADR：[ARCH-20261206-PINYIN-REGROUP-01](../../docs/architecture/decisions/ADR-20261206-PINYIN-REGROUP.md)，与本Spec一并待批准。

## 5. 权限、故障与恢复

- 只使用原已确认唯一孩子所属family/child/语文subject。所有读写包括JOIN、聚合、锁和清理都重验三重scope，禁止同名全库更新。
- 维护SQL/ORM输入为精确允许清单及参数化查询；密钥只从已有批准环境读取，不打印连接串/秘密、原模型载荷或儿童材料。
- 私有精确清单/前像置仓库外受限目录；仓库证据仅摘要、数量、状态、版本及脱敏恢复引用。输出日志仅聚合计数。
- 同一原子事务，重试以完整清单判定已执行no-op；部分执行、版本/来源/预约变化均冲突，不自动覆盖。
- apply前按[备份门禁](../../docs/deploy/BACKEND-RELEASE.md#42-生产迁移前备份判定与人工门禁)新建备份；未到实施阶段不提前要求管理员操作。
- 中途异常整体rollback。提交后错误依据私有前像和显式恢复计划修复；若存在后续学习/反馈，不直接倒灌旧快照覆盖新事实。先在隔离MySQL恢复演练，再批准受控恢复或平台恢复。
- 本地已有大量无关工作树修改；本任务不得回退、纳入发布或改写其他任务的文件。

## 6. 预期文件与替换计划

| 路径 | 动作和理由 |
|---|---|
| `tools/repair_historical_knowledge.py` | 优先扩展现有受控入口的独立显式操作模式，保留旧获批规则；禁止默认运行全库旧清理 |
| `knowledge/maintenance.py` | 有界家长重组合同、精确状态校验、来源关联、归档；复用规范化/索引能力 |
| `planning/`维护模块 | 必要的新Review初始化及撤排公开合同，继续由planning拥有事务内投影 |
| `knowledge/review_materials.py` | 仅在现有备题入口无法表达五类已确认来源时作必要有界适配；不得改生成政策或挪旧题 |
| `tests/integration/`及必要unit | 先固定旧行为Baseline，再验证精确五类、历史保护、事务与恢复；隔离合成数据 |
| 本Spec、ADR、`specs/evidence/` | 批准、实际执行版本、独立评审、恢复引用、验收和最终状态 |
| Feature001/014、Behavior、Architecture、部署记录及Spec索引 | 仅实施验证后合并实际事实，区分本地工具、云端数据应用与题库准备；当前不宣称已生效 |

工具保留一个维护入口，不新增全局UI/Prompt/动态分类层。若现有模块无法支持而必须修改Schema、API或前端，停止并另行升修订，不能实施中扩大范围。

## 7. 验收与必需测试

| Test point | 可失败的验收要求 | 环境/命令或证据 |
|---|---|---|
| TP-01 Baseline | 旧清理只支持单项完整覆盖、保留学习/反馈，固定既有测试基线 | `uv run pytest tests/integration/test_knowledge_maintenance.py -q` |
| TP-02 五类/来源 | 38源→5有效，混合来源只链接明确细项且去重，泛拼音不补造细项，4识字项目不变 | 合成SQLite集成；执行清单精确数与hash |
| TP-03 历史保护 | 原120学习记录/449反馈及原归属/时间/内容hash不变；旧Review计数59不复制；5新进度0 | 合成SQLite/MySQL及生产前后聚合/指纹 |
| TP-04 排期/题单 | 仅五份活跃自动进度；执行日次日首次检查；旧pending撤排无补入，终态历史不变；统计、通知、游标失效正确；旧题不挪类 | planning/worksheet公开入口集成及应用只读smoke |
| TP-05 安全/并发 | 相同名称的别的家庭/孩子/科目零变化；并发反馈/预约/版本变化拒绝，无部分写入；重复apply no-op | 真实隔离MySQL5.7，锁/事务/唯一约束 |
| TP-06 失败/恢复 | 中间故障全部回滚；提交后前像恢复不会覆盖新事实，隔离恢复演练 | 隔离MySQL5.7故障注入与恢复报告 |
| TP-07 结构/静态 | 无新增环或边界绕过，维护读取有硬上限，精确清单不含秘密 | Ruff/Mypy受影响源码及`uv run python tools/check_architecture.py` |
| TP-08 独立R3评审 | 固定完整任务快照与hash，critical_reviewer只读按REVIEW报告模板；修复后按规则复评 | 评审报告与固定版本 |
| TP-09 云端执行 | 新备份已确认、清单匹配、原子apply成功、五类与旧历史及应用读取对账通过 | 本轮生产取证及发布/数据维护记录 |

修改共享维护能力时运行其现有集成回归；不发布代码时不把全项目构建/六主题原生矩阵写成已通过。若需要部署新服务才能满足上述合同，返回本Spec重审部署范围和完整发布门禁。

## 8. 当前批准、证据和生命周期

- 产品五类选择：CONFIRMED。具体Spec/Architecture及重置进度/首次日期/逐条范围：PENDING。
- 已完成：仓库与现有维护合同只读发现、云端语文源条目复核、仓库外逐条对照生成及38源去重计数核对。
- 未执行：生产写入、备份、实现、自动化测试、隔离MySQL、恢复、独立评审、备题与应用smoke；全部NOT_RUN。
- 当前只新增方案文档及索引，无生产源码或当前功能事实修改。代码/文档冲突核对：已识别旧单项完整覆盖合同不足，未把本草案写成已实施能力。
- Spec保留`specs/active/`待批准及开发/云交付。对应云端数据维护范围成功交付并核对后按GOV-002记录DONE迁`completed/`；题库、真机等未验收项另列实际结果，不追认为PASS。
