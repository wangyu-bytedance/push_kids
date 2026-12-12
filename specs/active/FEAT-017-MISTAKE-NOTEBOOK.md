# FEAT-017 — 错题集、错题上传与知识考点关联

- Status: VERIFYING
- Risk: R3（孩子作答/图像隐私、外部多模态输入、删除链；数据/API部分R2）。
- Spec revision: MISTAKE-NOTEBOOK-SPEC-01
- 后续适用范围（2026-12-12）。本版 M01 等原转录合同继续适用于原模式。新 assisted 模式由另行获批的[判题 Spec01](FEAT-017-AI-MISTAKE-CHECK.md)规定。第二项入口由[导航 6B](FEAT-001-NAVIGATION-SIMPLIFICATION.md)承接。两项均仅本地实现，原验收不外推。
- 2026-12-12 后续产品决定 **3B** 见[错题录入与待复习](FEAT-017-MISTAKE-REVIEW.md)。目标允许在上传结果页确认加入学习与复习，错题状态仅为「录入、待复习」。本版 §1、§3、§5 和 M04/M05/M09 保留原批准与本地验证范围。下文的归类和整理标记不能用于推断新状态，新状态与确认范围已接入本地服务，新增页面交互待独立设计批准。
- Architecture revision: LEARNING-IDENTITY-ARCH-01；[ADR](../../docs/architecture/decisions/ADR-20261212-LEARNING-IDENTITY-AND-INTAKE.md)。
- Created / Last updated: 2026-12-12；Owner / Implementer / merge owner: 主会话；Reviewer: 独立critical_reviewer；Verifier: 工程验证者/家长。
- User confirmation / Additional R3 approval: APPROVED。项目用户 2026-12-12 在第 5 项后指示“再执行3”，随后指示“继续”，明确批准当前 MISTAKE-NOTEBOOK-SPEC-01 及引用的 LEARNING-IDENTITY-ARCH-01 错题范围。用户同日明确回复“批准该设计，实施第 3 项”，单独批准 DREV-20261212-MISTAKE-NOTEBOOK-01。
- Existing baselines: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md) FEAT-ENG-20261211-UNUSED-CODE-01；[FEAT-016](../../docs/domain/features/FEAT-016-learning-photo-crop.md) FEAT-STATE-20261130-LEARNING-PHOTO-CROP-03；[FEAT-006](../../docs/domain/features/FEAT-006-data-cleanup-and-family-reset.md)当前删除owner合同；FEAT-017基线N/A，新能力。
- New current-state target · [FEAT-017](../../docs/domain/features/FEAT-017-mistake-notebook.md)。
- Dependencies: [规范识别/身份](FEAT-001-CANONICAL-KNOWLEDGE-INTAKE.md)、[输入与保存任务](FEAT-001-AUTOMATIC-INTAKE-SAVE.md)；最终Tab替换由Spec6负责。
- Target release: 前置及本Spec/DREV批准、R3验证后；非本轮发布。

## Frontend Design Impact and Repository-native Approval

- Impact / engineering: yes / yes。UI-001记录页增加错题模式；UI-019错题列表/详情/圈选/编辑；[UI-019 current-state](../../docs/design/frontend/ui/UI-019-mistake-notebook.md)。
- Baseline FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03；六主题同源token/图标，不新建业务控制器六份。
- DREV-20261212-MISTAKE-NOTEBOOK-01 · [交互稿](../../docs/design/frontend/prototypes/DREV-20261212-MISTAKE-NOTEBOOK-01/index.html) · [设计说明](../../docs/design/frontend/prototypes/DREV-20261212-MISTAKE-NOTEBOOK-01/FRONTEND-SPEC.md) · [导出清单](../../docs/design/frontend/snapshots/UI-019/DREV-20261212-MISTAKE-NOTEBOOK-01/APPROVAL.md)。
- Source/SHA/exports/approval: CREATED / PASS / 360 PASS / APPROVED。Chrome 158 两档交互与候选 manifest --allow-pending 校验通过，已获独立设计批准。
- 六主题×390×844/430×932：无错题/列表/筛选/分页失败/题图详情/无答案/无标记/多题圈选/识别歧义/编辑冲突/只读/长题干/图片失效/加入学习确认/删除确认。
- Quality: state/form、a11y/对比/焦点、media/隐私/AI、cursor与请求竞态、包与页面预算、权限和可观测；FEC-PERF-READ-001～004，源码≤1,500,000 bytes；无图表/UI新框架；图不存base64到页面data或偏好。
- Approved Spec/DREV/工程例外: APPROVED/APPROVED/none；merge owner主会话；visual/native/device证据为设计稿通过、离线模拟器通过、真机 NOT_RUN；external design dependency none。

## 0. 目标与非目标

把家长提供的真实错题长期组织起来：看原题、孩子作答与可见批改依据，识别其题型，关联规范知识点/考点，并可人工纠正。**现有ReviewQuestion是建议练习题，不是孩子错题**，不得混用表或把模型生成题当成真实作答。

首版不自动批改未批改整张试卷、不判断掌握、不计算正确率、不自动创建复习反馈；无依据的答案/错因保持未知。错题保存本身不代表已经学习，不改变现有报表口径。

## 1. 已批准的产品决定

推荐三种有效错题输入：家长明确“本张都是错题”；家长圈选/指定题号；照片有清楚的批改错标记。前两种是家长指定，第三种只识别标记，不再独立判题。没有明确来源的整卷进入“请选择错题”，不能自动挑模型认为错误的题。

错题默认仅入错题集；家长点“已学习，加入复习”才通过learning创建正式学习和planning安排。该动作需明确知识点/考点、学习日期及确认；错题状态变化本身不代表掌握。用户指定执行该 Spec，本节随当前修订获批。

## 2. 上传交互

~~~text
记录 → [错题]
添加照片 / 输入题干和作答
错题范围：[已有批改标记] [圈选/题号] [本张都是错题]
学习资料：孩子/科目/教材/错题发生日期
[识别并保存错题]                         [手动录入]
~~~

1. 从错题集“添加错题”进入同一记录页并预选错题，孩子上下文一致；相机/相册、逐张裁剪复用FEAT-016。选图取消不创建正式条目。
2. 默认不代选“本张都是错题”。有清楚标记可选标记模式；系统显示识别到的题号/区域。未发现标记时转圈选/题号，不自动批改。整张都是错题仅在家长明确选择后成立。
3. 圈选与裁剪是两种语义：裁剪改变上传素材；圈选记录所选题区域（归一化坐标、photo_id与revision），保留该材料中题干/图示/作答的可读上下文。可增删多个区域；不会因为裁掉批改符号就取消家长已指定范围。
4. 错题跨页/带图时保留多个来源片段；缺少题干、条件或关键图形标“待补充”，让家长补图，不编造问题。
5. 多模态按选定范围抽取题干/选项/图示描述/孩子作答/可见批改标记/可见参考答案，标注哪些是原图事实。然后使用Spec1识别规范题型、知识点和考点。每题可有多个知识点，每个关联必须有直接证据。
6. 普通识别且身份唯一时自动存错题；归类未明可保留“待归类”的真实题目，不能为让保存成功而造知识点。题目本身不清时只存待处理输入，不作为完整错题列表项。
7. 回执显示“保存X道，Y道待补充”，不显示“学会X项/完成复习”。模型建议的解析/错误原因单独标“待核对建议”，默认不自动生成；家长可自行填写。
8. 手动入口允许保存题干/图或文字、已知作答、日期和科目；可稍后归类。无需MCP/模型可用，仍可完成错题入集。

## 3. 列表、详情与管理交互

~~~text
错题集                       [孩子] [添加错题]
科目：[全部]    知识点：[全部]    状态：[全部/待归类/已整理]
题目摘要 + 缩略图 + 日期 + 题型/考点
             → 原题详情
~~~

- 初页20条，服务端发生日期倒序/id倒序；“加载更多”最多展示100条当前窗口，满后“查看下一组”替换窗口。筛选重置cursor和显示代次，错误保留当前页/游标；总数来自同scope数据库聚合。
- 无错题展示“添加错题”；无筛选结果可清除筛选；网络失败有重试，不能显示零错题。
- 详情按原题/孩子作答/可见批改依据/知识点与考点/备注顺序；无答案显示“未记录答案”，无作答显示“未记录作答”，不猜测。原图使用私有短期授权预览，不能把永久URL写入条目。
- 编辑有revision、保存/取消；取消零写，409保留本地输入并显示最新服务器版本，用户选择重新应用，不最后写覆盖。
- “已整理/待整理”只表示家长整理状态；不叫“已掌握”。同题后续再错显示在该题的发生记录中，不重置知识进度。
- “已学习，加入复习”先展示规范知识点、实际考点、学习日期及影响，家长确认才调用learning。重复点击回放同receipt；同题可在不同日期明确记录新的学习，已有关联不伪造新知识身份。
- 删除由editor/manager显式确认：只删该错题和其错题证据/发生；已明确另存为正式学习的记录不连带删除。删除后及时失效预览、筛选总数和cursor；viewer无编辑/删除入口。家庭/孩子删除由FEAT-006各owner清理全部关联与媒体。

## 4. 数据模型、身份与防重

| 拟实体 | Owner / 唯一键 | 内容与生命周期 |
|---|---|---|
| MistakeQuestion | mistakes；family/child/question_key 非空唯一 | 原题实体、科目、整理状态、revision；question_key是服务端ID，不用题目标题 |
| MistakeAttempt | mistakes；family/child/input_id/input_revision/source_item_key 唯一 | 发生日期/创建日期、孩子作答、家长指定或批改依据、来源片段；同题可有多次真实发生 |
| MistakeKnowledgeLink | mistakes；question/concept/point唯一（point字段用非空sentinel表示仅概念，避免NULL漏约束） | 指向Spec1规范定义，不强制先创建该孩子的KnowledgeItem |
| MistakeSource | mistakes+media公共合同；attempt/media/fragment唯一 | 已验证媒体引用、区域/顺序；不直接跨域写media表 |
| MistakeSaveReceipt | mistakes；scope/input_revision/commit_key唯一 | 原子保存结果、输入digest与actor/save_mode |
| MistakeLearningLink | mistakes；attempt/learning_commit_id唯一；学习命令key绑定选定范围 | 只关联已成功的learning收据，不替代LearningRecord/ReviewItem |

错题输入复用既有submission媒体/任务，但新增intake_kind区分；已有LearningSubmission成为兼容输入容器，不表示错题已创建LearningRecord。清理时通过明确的材料引用合同，学习历史列表/待确认计数默认过滤learning，错题由自己的列表统计，不能把错题显示成未确认学习。

严格去重：

1. 请求/输入/attempt回放使用Spec1材料/幂等账本语义，scope含input_kind；同一张学习材料和错题输入不是同一业务提交。
2. 同一输入同一选区同题重复解析只保存一份attempt，重复来源可引用已有媒体；retry/model/目录版本不改变事件身份。
3. 跨上传只有完全相同且同上下文/同日的材料可自动复用收据。OCR文字相似、题干hash相同、裁剪/旋转近似仅提示“可能已有此题”，不自动丢题。
4. 家长明确选择已有题后追加attempt；否则创建新question。经过服务端强校验的精确结构化来源题ID可自动归同题，但首版不存在此来源时不虚构自动去重能力。
5. 相同题目换孩子、换日期、换真实作答可保留新attempt；相同日期明确再次作答通过独立event_nonce。错题集题数与发生次数分别统计。
6. 题型/知识点归并复用Spec1；错题question_key与知识identity_key绝不共用，不能把所有鸡兔同笼错题合成一道题。

同一个错题可只关联ConceptDefinition而未有孩子已学身份；列表按知识点筛选用该定义映射，不为了筛选创建学习记录。发生日期排序以question的最新真实attempt日期为版本化投影，更新使cursor失效重读；有并发写时不静默跳行。新增非空scope索引及按family/child/subject/occurred_at/id的分页索引；嵌入式关联最多20条并返回截断元数据，考点/attempt列表20/最大50分页，不N+1。

新增JSON读取≤256KiB/响应，列表题干摘要≤300字符；详情每题正文≤8,000字符、作答≤4,000、备注≤2,000，输入超限422并保留材料供分段，不吞尾文。多图最多原9张，来源用有界引用而非图片字节；模型最终结构沿原64KiB预算，必要时分段处理。query_count、响应字节和页内存必须在5万错题scale证据中记录并对预算断言。

## 5. 状态、调用链与架构

~~~mermaid
stateDiagram-v2
  [*] --> Uploaded
  Uploaded --> NeedsSelection: 无明确错题范围
  NeedsSelection --> Extracting: 家长指定
  Uploaded --> Extracting: 已有明确指定或错标
  Extracting --> NeedsMaterial: 题目缺失
  NeedsMaterial --> Extracting: 补充
  Extracting --> Saving
  Saving --> SavedUnclassified: 真实题目清楚归类未明
  Saving --> SavedClassified: 已有唯一规范关联
  SavedUnclassified --> SavedClassified: 人工解决归类
  SavedClassified --> SavedClassified: 更正或追加真实发生
  SavedUnclassified --> Deleted: 显式删除
  SavedClassified --> Deleted: 显式删除
~~~

~~~mermaid
sequenceDiagram
  participant U as 家长
  participant A as 既有多模态任务
  participant K as knowledge
  participant M as mistakes
  participant L as learning
  U->>A: 指定错题并识别保存
  A->>K: 解析规范题型与考点
  A->>M: 有证据的题目/作答/匹配结果
  M-->>U: 错题保存收据
  U->>L: 另行确认已学习并加入复习
  L->>K: 复用身份及实际范围
  L-->>M: 正式学习receipt关联
~~~

~~~mermaid
flowchart LR
  UI[记录与错题集] --> M[mistakes服务]
  Agent[agent_processing任务编排] --> M
  M --> K[knowledge规范查询]
  M --> Media[media引用与预览合同]
  UI --> L[learning正式学习命令]
  L --> K
  L --> P[planning]
  DM[data_management删除编排] --> M
~~~

mistakes单独拥有错题表/查询/事务；Agent只提取，不写错题表。Agent→mistakes为ADR中的bootstrap注入完成sink运行时调用，禁止worker直接import该服务；mistakes可消费agent_processing公开DTO和事务参与合同。learning不import mistakes，由bootstrap或API上层先通过mistakes窄合同授权并组装来源DTO，再调用learning并返回receipt；来源材料/图片归属由media合同复核，不能信任客户端错题ID。上层持久化幂等关联，关联失败可重试读取同receipt，不重新建学习。知识页查询关联错题由API上层组合mistakes窄查询，不让knowledge反向依赖mistakes形成环。

外部模型使用与学习相同的受控provider，提示/模型原包不入日志/仓库；MCP只收到通用知识查询，不发送孩子答案。素材可删除、任务可取消，晚到写入重验freeze/lease；自动保存和删除竞争按Family→Child→Job→Submission→Mistake稳定锁序处理。

## 6. API与错误合同

新增 GET /api/v1/children/{id}/mistakes（subject/concept/state、20/max50 cursor，exact totals）、GET/PATCH/DELETE /api/v1/mistakes/{id}、GET /mistakes/{id}/attempts、POST /mistakes/{id}/attempts；PATCH带expected_revision和idempotency_key，DELETE幂等且独立权限确认。候选媒体/片段须属于该input/scope，任意客户端URL不可入库。

来源读取通过现有media短时签名合同，过期可刷新；GET无业务写。上传模式沿Spec2；POST /mistakes/{id}/learning-command 由interface编排既有learning用例并记录关联，不能直接写learning/planning表。对未归类项此命令409 needs_classification；viewer403；跨家庭404；缺题干/选区越界422；revision409；分页scope错误400/409按现行cursor协议。

## 7. 文件、替代与取舍

拟新增 apps/api/src/push_kids/mistakes/{domain.py,schemas.py,service.py,queries.py,router.py,models.py}，按规则/传输/事务/有界读取/持久化划分；新增规模不足时按现有窄文件模式合并，不为空概念制造多层。修改bootstrap路由装配、agent_processing任务分流、learning输入类型/正式命令、media引用合同、data_management owner清理、迁移单head。

前端拟新增 apps/miniprogram/pages/mistakes/{index.js,index.wxml,index.wxss,index.json,detail.js,detail.wxml,detail.wxss,detail.json}；修改records及现有裁剪宿主传参/选区状态（不可改变学习裁剪默认语义）、utils/api.js、主题registry的错题语义图标；app.json先登记普通页面，最终Tab交Spec6。

测试拟新增 tests/unit/test_mistake_policy.py、tests/integration/test_mistake_notebook.py、test_mistake_notebook_mysql.py、tests/frontend/mistake-notebook.test.js；修改契约、数据删除、媒体与上传回归。当前没有旧错题路径可删除；保留ReviewQuestion作为建议题，不能以新错题模块替换它。

推荐独立错题领域＋来源关联，维护成本高于存一段proposal_json，但支持分页/权限/重复/多次作答；复用建议题库会混淆事实；整卷自动批改扩大产品和准确性范围，deferred。open仅为受控题型/规范目录数据，closed租户、判定授权和保存权威；deferred自动批改、掌握度、题目相似自动合并。

## 8. 验收与required test points

| TP / AC | 必须可观察的结果 | 验证计划 |
|---|---|---|
| M01 | 明确批改/家长指定题保存；无标记整卷要求选择、不判题 | unit+provider契约+固定多模态材料集 |
| M02 | 题干/图示/作答分开；缺答案空值、未知错因不生成事实 | test_mistake_notebook.py + 家长内容review |
| M03 | 重试/重复输入一attempt；同题新日期/孩子/明确再作答保留；相似题不误合 | integration/MySQL并发与唯一键 |
| M04 | 规范知识/考点关联，待归类可存；不自动创建LearningRecord/ReviewItem/Feedback，报表不变 | learning/planning/reporting真实集成 |
| M05 | 加入学习明确确认且幂等；关联重试不新建；未归类拒绝 | 同上，API真实装配 |
| M06 | viewer/跨家庭/归档/删除冻结、选区越界/媒体冒用/私有预览、迟到写 | 安全/媒体/删除集成，真实MySQL5.7 |
| M07 | 删错题不删已独立学习事实；家庭/孩子删除清错题及所有私有媒体引用 | data_management端到端、恢复与引用清理 |
| M08 | 5万错题及多attempt，查询O(1)/索引/分页/精确计数、100行窗口与响应预算 | scale + MySQL5.7 EXPLAIN/SQLite |
| M09 | 六主题两档§2/3状态、长题图/答案缺失/弹层/只读、原生节点与截图 | npm test + DevTools；真机/读屏单列 |
| M10 | 升级/回退混合客户端；旧学习计数排除错题input；架构无环、包预算 | migration/contract/validators/独立R3评审 |

[逐项结果及限制](../evidence/EVD-20261212-MISTAKE-NOTEBOOK-01.md)。M01–M10 本地已执行，真实多模态样本、云媒体、系统交互和真机仍需独立验收。

## 9. 发布、恢复与闭合

增量表/模式→兼容后端普通页面→内容和隐私/删除/规模测试→六主题DREV与原生→R3独立评审→对应端交付；错题列表可先从记录页结果打开，Spec6前不撤旧日程Tab。回退隐藏新入口、停收新错题任务，保留已存数据/可恢复状态与兼容读取；涉及已保存内容不能自动删表回退。

已新增FEAT-017/UI-019 current-state，更新FEAT-001/006/016、Behavior Catalog真实错题边界、Architecture、隐私/删除说明及测试/发布文档；报表不加错题统计面板。完成条件按各端匹配云交付DONE归档，内容/设备验收如实独立记录。

当前 VERIFYING / active。第 3 项已本地接入。云交付 NOT_RUN，6B 不在本修订范围。

## 10. 修订记录

2026-12-12：MISTAKE-NOTEBOOK-SPEC-01由草案改为获批。用户按编号指示实施，设计另行确认。已完成本地实现和分项验证，已修正照片归类来源、架构说明范围和独立学习的文字依据，[第三轮 R3 独立复评](../evidence/mistake-notebook-20261212/REVIEW-03.md)已通过，未解决问题 0 项。本地增量跨功能回归 101 项、隔离 MySQL 8 项、前端 495 项通过。真实供应商、云存储、真机及云交付待验。
