# MISTAKE-CARD-FACTS-01 · 目录、题卡和指定作答间的事实差异

Status: DRAFT，2026-12-13，R3。供主会话集中审议，未获设计核对、实施或新权限批准。审批对象为本页 ADR/PORT-MISTAKE-CARD-FACTS-01 与 §9。批准人、时间与消息待填。独立于[分组原案](../mistake-groups-01/MISTAKE-GROUPS-SPEC-01.md)、[目录 R2](../mistake-groups-01-r2/MISTAKE-GROUPS-SPEC-01-R2.md)与[整题模式](../mistake-question-mode-01/MISTAKE-QUESTION-MODE-01.md)。不改四项集中包。依据 [FEAT-017](../../../../../docs/domain/features/FEAT-017-mistake-notebook.md)、[UI-019](../../../../../docs/design/frontend/ui/UI-019-mistake-notebook.md)及[已批准 DREV](../../../../../docs/design/frontend/prototypes/DREV-20261212-EDU-MISTAKES-01/index.html) 253–305。

## 1. 当前确证的缺口

| DREV 或动作 | 05 目前的事实 | 08 现消费与所需边界 |
|---|---|---|
| 知识目录与组内题 | 组数/目录见分组案。Link.name 是真实概念名；Question.question_type 在 classification.py 78 是单一归类时的 definition.name，不能当体裁。 | index.groups.js 按题内联，需按目录案选组再分页。组名、真实学科与组数可用；“词表”“诗句填空”等具体类型未在原目录中独立证明。禁止从名称猜类型。 |
| 时间/组内题头 | MistakeCard 只有 subject_id、题与作答键及版本、发生时间、摘要、复习、订正布尔和分组。Attempt 对应题.latest_id；题有原 subject_name、attempt_count。 | index.js 额外靠当前科目列表找名，历史科目会缺。缺本题显示题号、原页、实际作答次数、时间卡的已核知识名、收录依据。 |
| 题卡的订正和准确跳转 | 旧作答没有 Detail，corrected=false 混淆未知与未标记。题版和作答版独立，旧卡的 attempt_revision 为题版回退。 | index.js 将 false 一律显示尚未标记，跳转虽携带 aid，丢弃两个版本。不得把订正当复习，也不能把旧版本当成可写的作答版本。 |
| 历史和详情 | 旧 queries.attempts 有答案预览、截断与依据，缺订正。新版 attempt_page 有订正与版本，缺预览和依据。精确 Observation 有定位、订正时间和来源角色，旧版 legacy 按 aid 判断。 | detail.js 用旧分页，不能呈现 DREV 的历史逐条订正。两套分页快照不等价，不得拼两个游标。详情的题级操作依独立模式案。 |

## 2. 推荐最小读增量

保留原请求。只在现有 education 前缀的 listMistakes 与 listAttempts GET 增可选单值 `view=facts_v1`，显式请求才返回以下形状。沿原能力、鉴权、edu.2 信封、no-store、筛选、默认 20、最大 50 和现错误。未知、重复、空 view 或把其它端点的 view 混入返回 422 invalid_input。分组与上海日须该案另批。用旧筛选与域计算原 snapshot，保证完全相同的知识组仍等于目录 member_snapshot；**游标**单独绑定 [原操作,原完整分页 scope,"facts_v1"]，不能在两版或两操作间通用。保持原锚顺序及 404/422 差别。相同快照不代表两版 DTO 可混拼，08 再校 view、完整筛选和代际。未知形状不得给写资格。

两种 page 均保留对应全部旧 page 字段并新增必填 view 常量 facts_v1。items 为旧字段完整复制加下表字段的新严格类型，不允许额外项目或省略 null 键。Id、Instant、R 按 02。所有文字为非空白纯文本。新增字段不承载媒体能力、儿童标识或操作授权。

| 类型 | 新必填字段与类型 | 来源与约束 |
|---|---|---|
| 两种 item | legacy:bool，basis:枚举，corrected_at:Instant 或 null | legacy 仅描述此 aid 是否无正式教育明细。basis 只取 marked、ai_checked、parent_confirmed、parent、manual、numbers、regions、all、legacy_unknown，按原 Attempt.basis 有界投影，旧不识别者用 legacy_unknown，不能按家长指定兜底。教育版值必须与本次实际已核保存路径一致。原订正时间为 Detail.corrected_at，legacy 时 null 且显示未知。AttemptPageItem 已有 corrected_at，沿用该键，不重复添加。 |
| MistakeCardFacts | subject_name:1..40，attempt_count:R，display_locator:1..80 或 null，page_ordinals:0..9 个严格递增的 1..9 整数，concept_label:1..120 或 null，match_state:single/multiple/unmatched | 学科与次数取题快照。题号只取该次教育版已核定位，直接题干/指令/图示有凭据的页才纳入，未知为 null 和空数组。旧尝试不从另一 aid 借页号。corrected 必须等于 corrected_at 非空。归类按题下所有真实 concept 去重，唯一时取原 Link.name，有多个或无匹配均为 null，组内标题另用已选组。 |
| AttemptFacts | answer_preview:0..300 码点或 null，answer_truncated:bool | 按真实 Attempt.answer 原序前 300 码点，null 无作答，是否超过 300 由数据库额外读取第 301 码点判断。不得用参考答案补。 |
| AttemptFactsPage | mistake_id:Id，question_revision:R，review_state:recorded/pending_review | 同题版本和该题当前正常复习状态。历史每次订正独立，题级复习只能标明当前题状态，非各次历史排期。 |

合成正例为 q1 的 a1 教育版位于原第 2、4 张、题号“第 7 题”，a2 手填更新。题卡选择 a2 时 attempt_count=2、legacy=true、corrected=false、corrected_at=null、page_ordinals=[]、display_locator=null，订正显示未知。a1 详情仍按 a1 来源显示第 2、4 张，不能补第 3 张。另例同题一个 concept 两考点为 single，两个 concept 即 multiple，按知识分两组但时间只一题。反例包括共用父图、旧 ordinal=0、第 3 张重复留存、旧 aid 冒用第 2 张、空标签、页序重复、true 加空时间、混游标与漏 view。

## 3. 数据责任与开销

05 只以现有服务读本域表。页查询仍由原 SQL 过滤、排序、limit+1 和计数，先确定候选页，再对页内去重键批量读。不得范围扫描所有作答、逐卡调用详情、逐条解析 target_json、拉图或把来源行 JOIN 到分页外层导致乘积。

1. 05 题卡 SQL 取同 S 题快照、真实 latest_id、Attempt 和 Detail，并按同 S、原 attempt_id 与 entry_id 核唯一 Entry.outcome=saved、物理题、事件、输入及作答绑定。无 Detail 但仍有存活教育 Entry 或明细损坏则拒绝，禁止当成纯旧。按有界原卡数匹配并检查原序，不能用 LIMIT 掩盖重复。原明细与关联完整性谓词须适用于锚与计数。时间/组内标签在原题卡 SQL 里按页内去重题关联同 S Link，按每题实际行数核 ≤20 后聚合，超过即拒绝。同概念多名用目录同一字节序约定。未匹配与多概念不互相替代。
2. 05 按页内教育 aid 读取 EducationAttemptSource 的 ordinal、source_id，按同 S、同 aid 连续 1..20，20×n+1 探溢。**不能用** MistakeSource.ordinal 统一推页：旧 intake.py 对 fragments 用从 0 起的枚举，教育版 _retain_pages 会保留父背景和重复原图。也不能把 source.ordinal 当页序。
3. 拟新增 01 material_analysis.service.mistake_card_locations(db,scope:ActorScope,*,items:tuple[LocationRequest,...]) → tuple[LocationResult,...]。仅 05 对当前授权卡页的 1..50 个唯一物理题调用一次，不供任意查询。LocationRequest=(input_id,submission_id,revision,question_row_id,question_id,ordered_source_ids:tuple[Id,...])，前五项源于 Entry、Attempt 和严格已核 Observation；来源为上步的实际保存边。LocationResult=(question_row_id,display_locator,page_ordinals)。沿原 reader 授权与历史版本读，非活动历史版仅原保存链有权。原 learning_history_sources 限学习、单输入和 50 个来源，不能直接套用。01 按物理题键批查本域同 S Question→Input→真实 mistake Submission 和直接 Source→Page，按题与来源序，核完整原题键、旧版本、题号、真实 media_id、页序与变换。物理题 ID 最多 50，避免单 SQL 绑定 1000 个来源；按直接父的原物理键集合再一条同 S 限定的来源查询，核允许的共享父来源，不把它们计入子题直接页。每次至多 20×n+1 行，逐题核直接来源原序与父共享来源的实际合法有序拼接，完全等于 05 传入的边，缺失、越界、陌生父、错版或跨 S 则整页拒绝。只提取直接 ImageRef.role 属于 stem/instruction/diagram 的有效页。禁止返回正文、图框、原引文和媒体 ID。没有可证明的直接页留空。旧记录无教育原件不调此口。
4. 每页同一读快照、≤8 业务 SELECT，身份与事务控制另计。最坏续页预算为库存 1、总数与筛选归属 1、锚 1、题卡 1、组数 1、批量来源 1、01 直接和父来源 2，合计已为 8。**因此第 1 项的标签 SQL 必须合入已有题卡查询**。采用按同 S、题键关联的标量子查询，count distinct Link.concept_id 与单一代表名使用同一聚合或等价折叠，先取原分页候选再按至多 50 个键计算，禁止执行额外第 9 条。不得截断第 21 条来伪造单概念。原题键索引与 S 过滤的实际计划必须证明有界，否则暂停此读增量。历史页按库存、题及 pending、锚、作答行同版查询，≤4；原 pending_condition 对长历史的扫描成本另实测，不能以 SQL 条数代替读行。响应含游标和转义 ≤65536 B，超额从尾部收缩并按末条真实锚续取。单项仍过大报 413 needs_split。不得先发超额页让客户端裁剪。
5. 08 题卡只传原 qid、aid 至独立详情，原作用域内临时保留两个版本与列表快照。打开任何写入口前以确切详情、Observation、整题模式和原 Eligibility 各自重核，旧历史版本不能冒用。版本或主体变化时清空旧动作、提醒刷新；返回重验目录与页快照。纯旧题独立读取/编辑走原门禁。离线缓存只在同一活窗口，切户或权限变化清空。

## 4. 其它已批交互依赖

- DREV 详情中的“另行确认学习”可查独立 Eligibility 和原学习命令，08 独立详情当前以 !observed 包住旧按钮，尚需 08 复用已批默认未选、实际关联及确认流程。不得仅根据卡片订正、题级模式或题签发送学习。无新写授权。
- “编辑家长备注”在教育版和混合题上目前被整题旧 PATCH 一并挡住。枚举 parent_note 和显示旧 note 不意味着存在受限写口。若需新命令必须另定题级或作答级归属、scope、版本、收据和修订历史并具名批准。本案不添加，也不解除旧写保护。未匹配时“核对知识点”同样不能借旧编辑通道绕过。
- 现有 05 education_checks 的 content_ids=[]，knowledge.catalog_contracts 的 TargetKind 无诗词专类，组内英语词条也不能证明整组是词表。“词表主题”、诗句补全、规范句式、完整考点和真实图像效果要有相应已核内容绑定。缺少证据时不显示虚构题型、未核解释或私自拼接标准答案。AI 独立参考依单独候选。本增量只覆盖可由现有记录证明的事实，不能宣告 DREV 整体验收。

## 9. 文件、链路与必要验收

```mermaid
flowchart LR
  A[08 目录和时间入口] --> B[05 版本化题卡]
  B --> C[05 同页作答与归类]
  B --> D[01 直接题页和共享父重验]
  A --> E[08 确切详情与历史]
  E --> F[05 原作答和独立整题投影]
```

```mermaid
sequenceDiagram
  participant U as 08
  participant Q as 05
  participant M as 01
  U->>Q: 原筛选和显式题卡视图
  Q->>M: 仅已核页内教育作答的题和来源键
  M-->>Q: 真实定位与直接页序
  Q-->>U: 按原顺序及预算返回
  U->>Q: 点击后才取指定作答及历史
```

状态沿目录 R2 的首屏、续取、过期、失权及模式案的未知、逐次、旧题，不增新业务状态。备选逐题另取详情及页内推断已否决，代价为 01 受限批读和两项协商形状。00 仅本案和获批后 mistakes/education_contracts.py。01 material_analysis/service.py。05 mistakes/{router,education_queries,queries}.py。08 pages/mistakes/{index.js,index.wxml,index.groups.js,detail.js,detail.wxml,detail.observation.js,detail.facts.wxml}。10 仅核原传输兼容与预算。无表变更、无新 UI 设计授权，超出原 DREV 另行呈审。

- CF01 测 tests/integration/{test_material_analysis,test_education_mistakes,test_mistake_review_scale}.py 中 1/20/50、51 续页、跨科、归档、未知历史、大小写错挂、跨 S、共享父、同号不同页、重复留存、错锚、跨片及日期。测真实 SQLite/MySQL 5.7 SQL、EXPLAIN、临时表、读行、内存和字节，沿完整 10-TP-04。未证计划不开。
- CF02 测 tests/frontend/{education-mistakes,mistake-notebook}.test.js 中组内/时间精确跳转、历史同秒、切换成员及孩子、纯旧、混合、撤回、失败重读及跨页，不通过扫描作答补齐。六主题及双视口原生、可访问性、资源和真实内容另验。
- HEAD 25412ff2605562e52ea65b0aff6e299669c12f8b，[基线 65 项](baseline-card-01.sha256)首次 shasum -a 256 -c --quiet exit 0。复核 62/65，exit 1，platform/database.py、bootstrap/education.py、test_education_migration.py 并行变化；本稿不修改它们，实施/复评须重绑。早先查找该 DREV 的 FRONTEND-SPEC.md 未找到，实查 index.html 253–305、classification.py 78、education_checks.py 88–124/198–255/519、education_queries.py 553–765、material_analysis/nodes.py 126–153、intake.py 347–378、原 08 控制器及模板，sed/rg 退出 0。仅设计比对，无生产变更，运行时、双库、独立 Review、原生、云交付和发布 NOT_RUN。
