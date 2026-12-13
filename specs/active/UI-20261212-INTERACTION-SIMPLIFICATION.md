# UI-20261212 — 今日、记录与科目设置交互优化（合并 Spec）

- Status: APPROVED
- Implementation state: LOCAL_VERIFIED / DELIVERY_PENDING；560前端、1954后端/194SKIP与708组双视口原生通过；独立第三轮APPROVE、四个稳定发现均fixed，无云交付。
- Risk: R2。范围包括学习/错题录入、批次时间、结果导航、逐科教材目录读取及确定性学期上下文；须完整 Spec、集成/契约验证及实施后独立评审。新目录只读取公开配置，不扩展模型工具权限或儿童材料外发；若实际方案改变安全边界须重新分级。
- Spec revision: UI-INTERACTION-SPEC-05（APPROVED；Spec04既有实施授权保留）
- Architecture revision: UI-INTERACTION-ARCH-02（APPROVED，本文件 §8）。
- Created / Last updated: 2026-12-12
- Spec author / Implementer / Feature and UI merge owner: 主会话；产品 Owner: 项目用户；Verifier: 工程验证者/家长；Reviewer: 实施后独立 reviewer。
- User confirmation / Additional R2 approval: Spec05 / Architecture02 / DREV05组合设计 APPROVED。项目用户于2026-12-12明确回复「批准 Spec05 和设计05，继续落地」，问题具名绑定UI-INTERACTION-SPEC-05、DREV-20261212-UI-INTERACTION-05及源SHA-256 bdb26665…72056，覆盖05今日修订和04未变记录/设置/UI-019继承区域，不含独立3B设计批准。消息引用：本会话上述异步问题回复。此前「落地」对Spec04/Architecture02及目录/日期政策的批准继续有效。
- Affected Features: FEAT-001、FEAT-004（建议卡呈现）、FEAT-005（逐科教材）、FEAT-010、FEAT-017；FEAT-013（学年/正式年级）、FEAT-007（日程出行）及 FEAT-016（选图/裁剪）作为回归关联。
- Affected UI: UI-001、UI-019；UI-017 来源跳转作为回归关联。
- Template: [FEATURE-SPEC](../_templates/FEATURE-SPEC.md)。本文件取代 Spec01/02/03 草案，不拆分本批优化，也不吞并其他产品 Spec 的剩余范围。
- Target release: 未安排。2026-12-12开始批准范围内的后端实施与设计准备；Spec05/DREV05已明确批准，前端开始实施；不含发布、提交或推送授权。

## Frontend Design Impact and Repository-native Approval

- Frontend impact / engineering impact: yes / yes；今日两块删除、日程折叠、记录两模式的时间/主按钮/照片布局/结果与状态、在学科目的教材摘要/下拉编辑/学期及科目弹层。
- UI current state: [UI-001](../../docs/design/frontend/ui/UI-001-parent-miniapp.md)（含 `UI-001-20261212-3456-01`、`UI-STATE-20261212-NAVIGATION-6B`）；[UI-019](../../docs/design/frontend/ui/UI-019-mistake-notebook.md)（`UI-019-20261212-3456-01`、`UI-019-STATE-20261212-02`）；关联 [UI-017](../../docs/design/frontend/ui/UI-017-travel-arrangements.md)。
- Approved baseline: `FDB-20261107-05`，见[设计基线](../../docs/design/frontend/FRONTEND-DESIGN.md)；Approved FEC: `FEC-20261107-AGENT-DEVICE-MATRIX-03`，见[工程约束](../../docs/design/frontend/FRONTEND-ENGINEERING-CONSTRAINTS.md)。无申请例外。
- Current relevant DREV: `DREV-20261021-HERO-ARC-REMOVAL-01`、`DREV-20261107-HEADER-BLEND-01`、`DREV-20261108-CHILD-SWITCH-01`、`DREV-20261212-TODAY-SCHEDULES-01`、`DREV-20261212-NAVIGATION-01`、`DREV-20261212-AUTO-INTAKE-01`、`DREV-20261212-MISTAKE-NOTEBOOK-01`、`DREV-20261212-AI-MISTAKE-CHECK-01`；各自有效区域保持，只有本 Spec 列出的区域由新设计接管。
- Related pending DREV: [DREV-20261212-TEXTBOOK-MCP-KNOWLEDGE-01](../../docs/design/frontend/prototypes/DREV-20261212-TEXTBOOK-MCP-KNOWLEDGE-01/index.html) 已生成但尚待批准；本修订改写其中教材配置交互目标，不追认或改动其冻结导出。
- Approved Design Revision: `DREV-20261212-UI-INTERACTION-05`，按两条批注替换04今日区域，记录/设置与UI-019未变区域显式继承04固定源/导出，形成一次具名审阅的组合包。04始终未批准，不追认历史快照。
- Editable source / SHA-256: [DREV05源](../../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-05/index.html)，自包含可交互稿，SHA-256 `bdb266651b5b613d6bb461546b51a08edc35c09a6c4dd545aa5392c780d72056`。今日重新导出；记录/设置与UI-019未变区域显式继承[04固定源](../../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-04/index.html)，SHA-256 `dd2dacb9f7aea7c287c86c1e0bf9947943b0b328c613cc663d9a671a4eb777e8`。05组合包须整体具名批准，不把继承当作04已批。
- Exports / snapshot: 05今日33场景×六主题×两尺寸396基础组+286续图，共682张PNG（57457612 bytes），已明确批准且默认manifest验证通过。04的1431PNG哈希逐一通过，仅继承未变区域而不追认04批准；756次未变区域DOM对照相同，精确像素对照PARTIAL（430一场景间歇差异未证根因），不代原生验收。[04历史设计执行记录](../evidence/EVD-20261212-UI-INTERACTION-04-DESIGN.md)。
- Prototype status: APPROVED；项目用户2026-12-12「批准 Spec05 和设计05，继续落地」，绑定05固定源和04未变区域组合包；Architecture02保持批准。前端实施中，[05设计证据](../evidence/EVD-20261212-UI-INTERACTION-05-DESIGN.md)与[错题集中预览](../../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-05/mistake-review.html)。
- Required matrix: 原始、成长花园、星际探索、深海夜色、海洋、科技六主题 × `390×844` / `430×932` 竖屏；从同一 theme registry 派生清单，第 11 节全部受影响视觉状态按矩阵留设计导出及原生节点/截图。
- Quality dimensions: component/state/form、responsive、a11y、browser/device、performance/resource、security/privacy、AI授权呈现、observability；图表/新动效 N/A。
- Budgets: 原44px触区/14px正文、越界≤1px、安全区/读屏状态；`FEC-PERF-READ-001..004` 有界读取；源码包≤1,500,000 bytes、主题payload≤32,000 bytes、偏好≤256 bytes。无新增框架、大图或折叠持久化偏好。
- Verification / UI merge evidence: TP-001～020，见[05执行记录](../evidence/EVD-20261212-UI-INTERACTION-05.md)与[04历史记录](../evidence/EVD-20261212-UI-INTERACTION-04.md)；资源/源码、同步/偏好、几何/截图按实际版本分别记录。HTML不代原生，模拟器不代真机。
- External design dependency: none。

Spec04与Architecture02已获实施批准。2026-12-12用户已提供两条具体浏览器批注：每日任务也支持折叠、删除底部学习建议卡。本修订05合并这两点，Architecture02不变；用户已明确「批准 Spec05 和设计05，继续落地」，前端开始实施，不追认Spec04后端评审覆盖05前端。[原04文本快照](../references/UI-INTERACTION-SPEC-04-20261212.txt)及固定设计源/导出保留供追溯；纯文本快照内旧链接按原active目录解释。

## 0. Executive summary

将用户分批提出的优化合并为十项：

1. 删除今日“陪伴，从一条记录开始 / 记下今天学到的”引导卡。
2. 日程安排、复习安排与每日任务使用同式、独立折叠；每日任务保留现有默认及完成/撤销合同，补齐设计稿漏绘。
3. 删除“今天记录的学习”整区。
4. 新建学习/错题不再展示或选择时间，默认今天。
5. 学习初始提交区只留一个“录入”按钮。
6. 错题采用同式拍照录入、结果留在记录页、不要求复杂手填，孩子作答/错因可以为空。
7. 教材版本只在设置「在学科目」逐科编辑，新录入默认沿用该科配置，删除记录页本批教材设置。
8. 版本下拉以 kebiao 数据为准；学期/册次按当前日期推导并直接显示，不让家长选择上/下册。
9. 修正「管理科目」与教材弹层关闭、主要/次要/移出按钮的风格和几何。
10. 删除今日底部未确认学习建议独立卡及其「查看建议」入口，不留占位；已批准待学任务及其记录/删除路径保留。

目标是减少重复操作和输入负担。按钮改名、同式布局和可空不改变自动保存授权、判题依据、正式学习确认或确定性排期。

## 1. Facts, decisions, assumptions and questions

### Feature baselines

- Git baseline: `25412ff2605562e52ea65b0aff6e299669c12f8b`。Spec01开始时工作区干净；本轮开始仅有本Spec及两份索引的文档改动。
- [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md)：`FEAT-001-20261212-3456-01`、`FEAT-STATE-20261212-INTAKE-01`、`FEAT-STATE-20261212-TODAY-SCHEDULES-01`、`FEAT-STATE-20261212-NAVIGATION-6B`。
- [FEAT-005](../../docs/domain/features/FEAT-005-multi-child-profiles.md)：`FEAT-005-20261212-3456-01`、`FEAT-005-STATE-20261212-CURRICULUM-01`；[FEAT-013](../../docs/domain/features/FEAT-013-annual-grade-promotion.md)：`FEAT-013-20261212-3456-01`、`FEAT-STATE-20261026-ANNUAL-GRADE-DEVELOPMENT-DONE-12`。学年9月1日切换，正式年级仍须家长确认；不存在已实现的统一上/下学期政策。
- [FEAT-010](../../docs/domain/features/FEAT-010-daily-tasks.md)：`FEAT-STATE-20261212-TODAY-SCHEDULES-01`、`FEAT-STATE-20261026-DAILY-TASKS-DEVELOPMENT-DONE-03`。
- [FEAT-017](../../docs/domain/features/FEAT-017-mistake-notebook.md)：`FEAT-017-20261212-3456-01`、`FEAT-017-STATE-20261212-02`。
- [FEAT-007](../../docs/domain/features/FEAT-007-travel-arrangements.md)：`FEAT-STATE-20261212-NAVIGATION-6B`、`FEAT-STATE-20261026-04-DEVELOPMENT-DONE`。
- [FEAT-016](../../docs/domain/features/FEAT-016-learning-photo-crop.md)：`FEAT-016-20261212-MISTAKES-01`、`FEAT-016-STATE-20261212-INTAKE-01`。本地增量/历史上传状态按原文区分，不复用旧包证明本任务。

### Facts versus proposed choices

截图只定位删除/调整对象，其中说明文字不作为额外指令。当前事实见§2，来自源码/文档静态核对，本轮没有运行时复现。

建议选择：保留正常复习主卡条件；日程按所选日真实安排数默认展开/收起，手动覆盖优先；记录只改呈现/批次协调，服务端权威保持。

Spec04已批准的范围解释：“今日学习tab”是截图中的学习摘要分区，不是底部记录或today-learning建议；“默认今天”覆盖记录页新建学习与错题，不重写历史/原在途批次；“不跳转到错题”覆盖录入表单和本批结果的错题页面跳转，不删除底部错题集；“孩子怎么错的可空”指作答/错因未知，不是无孩子档案可提交。

初始“手动录入”大按钮移除，文字输入与现有结果页人工处理能力保留，不额外加一个首页并列按钮补回。若要求完全删除人工学习能力，须明确扩大产品规则例外；不能由实现者推断。Spec04原实施授权保留，Spec05与具体前端设计05本轮已具名批准。

教材入口解释：删除记录页「本批教材」与版本/册次自由输入；保留设置「在学科目」每行「教材」，单独编辑当前孩子当前科目。用户补充确认「就是 kebiao，版本选项以它的数据为准」，解决数据源身份；后续“落地”另行批准Spec04/Architecture02，含§7.1同源公开目录与§3.7日期政策，不把前一回答单独当传输方案批准。

与[教材匹配Spec](FEAT-001-TEXTBOOK-MCP-KNOWLEDGE.md)及其已批架构的关系：本文件获批范围替换教材自由填写、本批覆盖入口和手选册次，增加公开目录投影/学期派生；不改变原知识匹配、首次定义确认、判题权限和材料外发合同，不把旧批准扩展为其他新范围。后端已本地验证并合并当前正文，前端按具体设计批准后继续；历史批准证据不重写。

## 2. Baseline behavior and discovery evidence

本节记录Spec04实施前的源码/能力发现，不作为最新运行时状态声明。后端实际实现见§16及对应EVD；主会话后续已采集原生关闭按钮184×44px等改动前对照，见[原生Baseline](../evidence/EVD-20261212-UI-INTERACTION-04.md)。

- [今日模板](../../apps/miniprogram/pages/today/index.wxml)两张顶部卡互斥；`!dashboard.show_guide`显示正常复习主卡，否则显示截图记录引导。[今日控制器](../../apps/miniprogram/pages/today/index.js)在无Todo分组、稳定计划无已安排数量、当天学习记录数为零且无next_review时派生show_guide，不等于首次使用或全部历史为空。
- 复习标题/摘要/箭头/分隔线已支持折叠。初始常量review=false，数据加载后defaultSections按完整todo_count>0默认展开；空或全完成默认收起。手动选择在当前浏览覆盖业务重载，下拉刷新、换家庭/孩子/学习日等重置，不能误写成“始终默认收起”。
- [schedule-panel](../../apps/miniprogram/components/schedule-panel/index.wxml)当前是常驻圆角卡，无折叠状态；包含周条、选日、冲突、空态、添加和编辑。现役宿主是今日，calendar已是跳转兼容壳。
- “今天记录的学习”是sections.learning分区，显示已确认数量/按科目摘要并跳报表历史。它与today-learning学习建议、底部记录、报表完整历史是不同能力。
- [记录模板](../../apps/miniprogram/pages/records/index.wxml)显示实际学习时间/修改/历史补录提示，初始并列人工按钮；主按钮按素材/能力显示多种文案。[控制器](../../apps/miniprogram/pages/records/index.js)由页面date/time生成occurred_at，久置可能沿用打开日期；intake.js按服务能力传自动保存授权，旧模式仍需确认。
- [错题模板](../../apps/miniprogram/pages/records/mistakes.wxml)有独立介绍卡、照片按钮、手动模式、日期、范围按钮及查看错题集；[错题控制器](../../apps/miniprogram/pages/records/mistakes.js)已在当前页显示回执，但mInspect对已保存题会跳独立详情，未保存题才内联。不能误写所有保存都会自动跳转。
- [错题schema](../../apps/api/src/push_kids/mistakes/schemas.py)的answer/reason/note已可null；非manual识别不允许混入manual_answer/manual_note。独立判题对缺作答的证据要求仍有效。
- 既有[自动录入Spec](FEAT-001-AUTOMATIC-INTAKE-SAVE.md)、[错题判题Spec](FEAT-017-AI-MISTAKE-CHECK.md)及[3B](FEAT-017-MISTAKE-REVIEW.md)已批准范围继续保持；3B新界面仍待设计批准，不能追认为已接入。
- [在学科目](../../apps/miniprogram/pages/settings/index.wxml)已有逐行教材按钮；[教材控制器](../../apps/miniprogram/pages/settings/curriculum.js)目前自由填写publisher/edition/starting_grade/grade/volume/term，没有版本下拉。按科写入已带配置revision、幂等、权限和迟到响应隔离；[服务](../../apps/api/src/push_kids/children/curriculum_preferences.py)最多20项，现存文本均为unverified。
- 记录页有「本批教材」自由覆盖；[学习快照](../../apps/api/src/push_kids/learning/intake.py)已冻结长期偏好、正式年级、学年和旧客户端明确覆盖，不能只删UI后让旧volume永远优先。
- 科目管理模板使用原生button加icon-btn/subject-close；局部CSS只限制min-width，教材弹层另有明确44px宽度；移出使用secondary再叠危险色。截图显示关闭被拉成大椭圆、移出宽度/样式异常。这里只定位冲突候选，尚未原生复现或证明具体级联根因。
- 2026-12-12独立只读进程对固定 `https://www.kebiao.org/mcp` 完成initialize（协议2025-03-26）、initialized、tools/list，实际10项工具含find_textbook_chapter/get_textbook_links，无版本目录工具。未调用业务工具、读取工程配置/数据库/儿童材料或修改运行时准入。不能把章节搜索结果伪装成完整配置列表。官网[连接说明](https://www.kebiao.org/ai)确认MCP入口。进一步读取官方[OpenAPI合同](https://www.kebiao.org/api/v1/openapi.yaml)，确认同源公开GET /api/v1/textbooks支持学段/学科/年级/册次及limit/offset；公开一年级数学样例返回data数组、meta.total=4、edition_name/edition_id/volume及data_version。只取书目，未读教材原文/PDF。§7提议用此只读接口实现用户确认的kebiao数据源，并明确传输为同源REST，不假称MCP目录工具；方案仍随本Spec/架构待批。
- Existing evidence: 本轮只读定位；相关前端/后端用例见§12。本轮未运行产品自动化、原生或真机。

## 3. Target behavior

### 3.1 今日记录引导与学习摘要删除

删除记录引导完整节点、文案/三步/图标/按钮及专用.pk-hero.guide样式，不留空wrapper、占位、补偿margin、折叠卡、隐藏开关或替代大卡。正常复习主卡保留原!show_guide条件与recordLearning；show_guide仍有活跃消费者，不能一起删。showRenewalGuide是独立提醒授权功能。

删除“今天记录的学习”标题/数量/箭头、科目摘要、空态、跳转和占位，有无学习记录均不显示。清理learning专用section/meta/默认值/openLearningHistory/科目映射；仍活跃的daily_summary.record_count判定保留，不删API字段、服务端摘要、共享rowitem样式或孩子面板。待处理通知、报表历史及底部记录保留。

按新增浏览器批注删除今日底部「学习建议」独立展示卡及「查看建议」入口，无标题、占位或补偿间距。生产的today-learning组件还承载已批准StudyTask、实际学习记录、删除及原建议弹层，不能直接删除整个组件或把Task隐藏。只去掉未确认提案的常驻推荐卡；已批准待学优先展示、viewer只读任务、实际记录/部分记录/删除、生成错误恢复及既有自动提示合同保持。组件保持挂载，普通GET仍不生成模型调用；不改开关、API、历史、后台生成/审批或排期。本稿不新增建议入口或挪到其他页面。

### 3.2 日程、复习与每日任务统一折叠

- 日程使用相同分区标题、摘要、箭头、细分隔线及正文层，移除常驻圆角外卡与重复标题。顺序“复习安排 → 日程安排 → 每日任务”，分别可开关，不做互斥手风琴。
- 每日任务复用同式标题触区/数量/箭头与aria-expanded，正文随独立daily状态收放。沿用现有remaining_count>0默认展开、零剩余默认收起，以及当前浏览的manualSections覆盖；全部完成仍能手动展开并撤销。点击标题不完成任务、不发请求、不改变复习/日程状态；完成/撤销刷新不覆盖本次手动选择。只读权限、失败提示、设置入口和计数使用真实原数据，不用总任务数替代剩余数决定默认展开。
- 收起保留日程标题、所选日简短日期/真实项数、箭头及可写成员唯一“添加”；viewer不显示写入口。今日可用“今天N项”，其他日期明确月日。未知/加载/失败不能假写0；有缓存的刷新失败保留可信计数并显示更新失败信号。
- 首次建立浏览范围且成功读取后，有安排默认展开，零项默认收起；日程按真实安排数而非“待完成”判定，时间已过仍算有安排。未知不按零推断，有缓存错误保留原展开状态。
- 手动展开/收起覆盖当前浏览的数据更新、编辑保存等业务重载；下拉刷新、离开重进、换家庭/孩子、跨上海日清覆盖，按新范围数据定默认。不加持久化偏好；折叠重置不强制重置原可保留的选中日期。
- 显式选日/切周/回今天时保持展开，即使目标空日也不立刻关闭周条；下一次手动收起仍有效。合法日期/事件/创建深链接先展开并定位再按原权限消费一次，无效/跨家庭意图不写。
- 添加为独立触区、不冒泡切折叠；标题不创建业务数据。编辑/保存中阻止破坏性折叠，保留输入、背景/Tab隐藏与恢复。
- 正文含原周条/时间线/冲突/工作日提醒/建议/空态，原数据与操作保持。组件始终挂载，折叠只改呈现，不清日期/缓存/表单、不触发额外请求，不通过宿主wx:if销毁组件。
- 状态owner仍为schedule-panel内部，利用现有context身份/revision/active恢复及学习日变化重置，无新增properties/events或父级镜像状态。原按日/固定七天缓存、最多三并发及迟到响应控制保持。

### 3.3 新建时间默认今天

学习/错题新建表单删除时间卡、日期/时刻修改及历史选择提示，不保留上次日期的隐藏选择。照片EXIF、页面打开时间和上次录入不决定新批日期。

材料和权限校验通过，家长点击“录入”开始新批时取当前真实时刻，冻结本批occurred_at及幂等键；发生日按Asia/Shanghai口径，不取当天零点，不将日期字符串冒充实际时刻。created_at仍为服务器创建事实，二者不合并。

新批跨零点取新的今天；已发出请求的同批超时、补传、识别/保存重试跨日仍复用原时间与键，避免payload冲突或重复事件；“再录一条”才重取。服务端有时区/未来时间校验不放宽，设备时钟异常须提示处理，不能伪造时间。历史记录、原在途批次和历史继续处理保持原日期；新建隐藏时间不废弃旧客户端/API的历史补录合同。

### 3.4 学习初始提交区只保留“录入”

删除并列“手动录入”和素材驱动长按钮文案，初始主要提交按钮固定为“录入”；空素材仍同名，通过禁用/就近短提示表达不可提交。处理中可显示真实上传进度/阶段并防重；失败保留材料、原键/时间。

学习照片、1～9张预览/裁剪/移除、现有文字/语音保留，纯文字、照片或混合均可按原能力录入。选图/裁剪确认只添加材料，不自动提交；“拍照为主”不删除学习纯文字路径。

仍由原save()/intake.authorization()发送请求。自动保存开启时在按钮附近保留简短准确的本批授权说明；旧服务/能力关闭时说明仍需确认，不把“录入”偷换成未展示的自动入档授权。首次新知识确认、家长编辑与待补充规则保持。

移除的是首页人工快捷按钮，不删除原manual-learning API或现有结果页的人工接管/直接填写能力；收到输入后按原允许操作即可处理，不要求模型识别成功，不另造首页并列入口。人工保存仍需家长明确确认，不能把未经核对的纯文字直接当已学习。

### 3.5 错题同式拍照与当前页结果

**表单**：与学习保持同主题的照片区字阶/空tile/上传插画角色/张数/网格/裁剪/移除和底部CTA位置，按钮同名“录入”。移除独立介绍大卡、初始手动录入及复杂题干/原答/错因手填、日期、查看错题集。保留紧凑的原必要科目选择，不扩展自动推断科目API。无照片不能提交，最多9张，不要求填写题干/孩子作答/正确答案/错因。

**范围**：初始不铺满范围选择按钮。已启用assisted时沿已批明确授权；否则按原错标模式。无法确定范围才在当前结果按需提供原圈选/题号/指定能力；不静默默认“整张都是错题”，不越过服务能力或扩大AI判题范围。

**可空**：直接证据可见才提取孩子原答，未知为null；错因未提供为null。题目可读且有错标或家长明确指定时，缺原答/错因不阻止按原合同入集。回看可显示“未提供”或空，不写“孩子不会”，不编错因，不以AI参考答案填孩子作答。无标记/无指定又无可判作答时仍待核对/待补图，不能借可空自动判错。原作答、参考结果、模型建议和判定来源分列。

**同页**：录入、进度、已收录/待核对/待补图/未收录、当前批题目查看/原图/补选/误收纠正/重试留在记录页。移除查看错题集快捷按钮；已保存题也打开本页局部详情/面板，不再通过openSaved/openNotebook/mInspect跳错题Tab/独立详情。单题详情按用户打开的实际question/attempt读取，不下载全部历史、不造列表N+1；返回仍是本批回执。底部错题集由家长主动进入，原列表、独立详情和外部链接保持。

“只有一个录入按钮”约束初始提交区，不删除取消、重试、补图、逐题收录/排除等必要结果操作。按已批3B在结果确认学习仍是另一次显式确认、默认不勾选；录错题本身不写正式学习/反馈/排期。部分成功、取消和晚到结果沿原服务端权威。

### 3.6 教材配置集中在「在学科目」

- 设置仍是唯一新教材配置入口：每行展示「科目名称」及已保存版本、当前学期/适用册次摘要，例如「数学 · 人教版 · 上学期（上册）」；未配置显示「未设置教材 · 上学期」，不代选目录第一项。保留明确「教材」编辑按钮与独立管理入口，点击教材不冒泡打开管理/移出弹层。长版本可换行，不能挤压触区或只靠截断辨认。
- 点击该行教材，仅编辑当前孩子/该科，默认选中该科已保存版本。使用系统picker或既有同风格下拉；选项由 kebiao 同源目录经服务端读取和校验，按学科/正式年级适用范围过滤，版本、出版修订及英语起点不同不能按展示名粗暴合并。版本选择后自动带入其公开元信息，不要求再填写出版社、起始年级或年级。正式年级仍由档案确认，不在教材弹层改级。
- 新UI不提供volume/term输入、上下册picker或本批覆盖；移除「本批教材」「版本或册次，仅本批生效」及专用toggleBook/bookOpen/batchBook无消费者状态。学习/错题读取同一孩子/学科偏好，不为错题维护第二套教材设置；多科材料逐科解析，不能套用一份全批版本。
- 选择只改草稿；「保存教材」才带expected_revision/原幂等键更新该科，取消零写入，不改其他科目或其他孩子。冲突保留草稿并读取最新，重新核对再保存；viewer只读。换家庭/孩子/科目使旧响应失效，保存中阻止重复提交/破坏性关闭。
- 源目录暂不可用时保留已保存版本并显示读取失败/重试；未配置不自动写默认值。旧自由输入未匹配目录时原样显示「原有配置，待核对」，不能悄悄清空或假定已核验；无目录覆盖的自定义科目显示「暂无可选教材」，仍可正常录入。不增加另一套自由教材表单绕回本批输入。
- 保存后刷新本行摘要，新批从服务端读取同科默认并冻结；既有批次继续原快照，不受换版/换学期/切孩子影响。旧客户端明确覆盖、历史补录和旧API继续兼容；材料明确与默认版本/册次冲突时沿原核对流程，不用默认值覆盖直接证据。目录有这个版本不等于本次材料已匹配教材。

### 3.7 自动学期与册次

以下是本修订建议的产品日期政策，不宣称各学校统一在这些日期开学：

| 上海自然日期 | 学年/展示学期 | 默认分册 |
|---|---|---|
| 9月1日～12月31日 | 当年—次年 · 上学期 | 上册 |
| 1月1日～1月31日 | 上年—当年 · 上学期 | 上册 |
| 2月1日～8月31日 | 上年—当年 · 下学期 | 下册 |

2026-12-12显示「2026—2027学年 · 上学期」，2027-02-01切「下学期」。寒暑假沿当前归属学期，9月1日进入新学年；不据此自动升年级、改已确认年级或提前切换新年级教材。无正式年级/本学年尚待确认时显示相应待确认状态，不能猜当前册的精确教材命中。

children拥有纯函数学期政策（输入上海日期、输出school_year/term/default_volume/policy_revision），设置摘要和learning新批冻结消费同一服务端结果。前端不另写一份月份判定。页面进入/回前台/跨日刷新摘要，GET零写入，不生成Job/正式学习/复习；新批按occurred_at的上海日期冻结，重试不重算。

优先按目录的分册形态解释：全一册显示「全一册」，不伪造上下册；有上下分册才按政策映射。仅有一侧目录/无适用书时，学期照常展示，教材标「当前册待核对」，不拿另一册冒充。目录元信息尚未取得或已过期时，同样只展示确定的学期和已存版本；default_volume只是日期政策候选，不是已核验本册，不能强加给全一册。无可靠分册依据的新批保持volume未知，继续按材料处理，不因目录故障禁止录入。新客户端无明确覆盖时不再使用旧偏好里长期保存的volume/term作为永远固定的当前册；保留存储原值及历史含义，以当前派生结果构建新快照，旧端明确覆盖保持。未设版本不得据日期发明版本，时间推导也不把课表或材料事实改成当前学期。

### 3.8 科目与教材弹层控件一致性

「管理科目」和教材弹层复用已批准主题token、sheet头/正文/安全区和标准按钮角色；不新增页面专用品牌色或更改全局button样式来压过冲突。核对原生默认button宽度、flex basis、max-width、padding、line-height与::after实际级联后局部修复。

关闭为右上固定44×44逻辑像素的圆形图标触区，图标居中、标题自然占剩余宽；禁止拉成占半屏的椭圆。共享圆角/材质由主题决定，几何仍遵44px最低触区。提供「关闭科目管理」/「关闭教材配置」可访问名，恢复焦点到来源行；读屏/遮罩/保存中的关闭规则一致。

「移出此科目」使用现有danger语义，按弹层正文可用宽度统一对齐及标准高度/字阶，移除secondary/danger互相覆盖；「加入此科目」「保存教材」用primary，「取消/返回」用次要角色。loading/disabled/失败保持语义和可读对比。移出沿现有确认、只影响候选可见性并保留历史记录，不扩大删除语义。六主题均核验原生节点和截图，不以HTML中看起来正常判修复。

## 4. Scope, invariants and current-state closure

范围仅§0十项。正常复习主卡、复习反馈/排期、每日任务完成/撤销、已批准待学及建议领域流程、活动/接送/工作日/提醒、家庭/孩子/只读权限、草稿保护、学习/错题模式、私有媒体和业务数据保持，除了§3明确改变的呈现、新建时间/初始表单/结果。保留无档案设置、全局加载/错误重试、来源弹层、底部导航合同。

不删除错题集Tab，不把学习/错题保存合并，仅增§7只读目录/派生摘要合同，不新增Schema/Job/日志/框架/浮动按钮/折叠偏好；不修改判题策略、知识身份或自动入复习授权。旧人工/范围接口和历史处理继续兼容。

验证后由主会话更新FEAT-001/004/005/010/017、UI-001/019当前正文：替换“日程常驻”“学习摘要为第三折叠区”“新建日期可改/并列人工按钮”“错题复杂手填/结果跳转”等被替代描述。同时替换教材自由填写/本批覆盖/手选册次目标冲突，明确旧端兼容和新学期派生；核对FEAT-013正式年级/学年规则、FEAT-007/UI-017日程来源、FEAT-016照片宿主，以及[Behavior Catalog](../../docs/domain/BEHAVIOR-CATALOG.md)、[Architecture](../../docs/architecture/ARCHITECTURE.md)、设计基线/索引、测试和发布文档，未变项明确N/A；不提前改成实现已生效。历史引用/批准快照保持，新增事实绑定本Spec、新EVD、DREV和实际交付。旧Spec只追溯原批准，不再作为本修订冲突区域的目标。

## 5. Link/call graph and sequences

~~~text
今日 → 原dashboard → show_guide → 正常复习主卡原条件（无引导卡）
     → 复习原折叠；原context → schedule-panel内部折叠/原日程API；每日任务
删除：今天记录的学习整区及其专属状态/摘要映射/快捷跳转；未确认学习建议独立卡/查看建议入口
保留：today-learning挂载、已批准待学及实际记录/删除/原弹层；每日任务独立折叠
记录 → 原学习/错题模式 → 材料校验 → 首次录入冻结时间/原幂等键
  学习 → 原照片/文字提交与能力授权 → 原收据/确认/人工处理
  错题 → 原题图输入/识别 → 本页回执/单题核对 → 原错题API
设置在学科目 → children教材/学期服务 → 有界公开目录合同 → agent_processing的kebiao适配器
新批教材 → children默认/学期派生 → learning冻结；旧批/旧端明确覆盖保持
报表历史 / 底部错题集 / 旧链接 → 原完整历史能力（保持）
~~~

~~~mermaid
sequenceDiagram
  participant U as 家长
  participant R as 记录页当前模式
  participant C as 原领域输入服务
  U->>R: 添加照片或学习文字
  Note over R: 选图不提交，未知作答/错因无需手填
  U->>R: 点击录入
  R->>R: 校验并冻结新批时间/键
  R->>C: 原请求及明确授权
  C-->>R: 输入ID和真实阶段
  R->>C: 原有界轮询/收据查询
  C-->>R: 已保存/待核对/失败
  R-->>U: 原流程结果，错题留当前页
~~~

~~~mermaid
sequenceDiagram
  participant U as 家长
  participant S as 日程组件
  participant A as 原日程API
  S->>A: 原按日/周读取
  A-->>S: 真实数据或错误
  S->>S: 无覆盖时按可信项数定默认
  U->>S: 点击标题
  S-->>U: 独立展开/收起（不额外请求或写入）
  U->>S: 点击独立添加
  S-->>U: 原编辑弹层，输入保护保持
~~~

~~~mermaid
sequenceDiagram
  participant U as 家长
  participant S as 在学科目
  participant C as children配置/学期服务
  participant K as kebiao目录适配器
  S->>C: 原偏好GET及派生学期摘要
  C-->>S: 逐科已存版本/当前学期，零写入
  U->>S: 打开某科教材
  S->>C: 该科目录GET
  C->>K: 仅公开学科/年级的有界目录查询
  K-->>C: 经校验选项或明确失败
  C-->>S: 选项/源修订，原值仍保留
  U->>S: 选择并保存
  S->>C: 原PUT及版本/幂等键
  C-->>S: 该科保存结果
  Note over C: 下次新批取当前派生上下文并冻结，旧批不改
~~~

## 6. Domain and data design / state machine

| Concept | Owner and contract |
|---|---|
| 新批/原批 | records协调，原submission/mistake-input为服务端权威；首次录入冻结时间/键，同批重试稳定，再录才新建 |
| occurred_at/created_at | 原领域所有；真实发生时刻与服务器创建事实分存，历史不改 |
| 原作答/错因/参考答案 | mistakes原attempt/来源所有；未知为null，模型结果不伪装真实原答或事实错因 |
| 输入回执/正式错题/正式学习 | 各原服务权威；收到不等于保存，错题不等于学习，显式确认沿原合同 |
| 长期教材/目录/学期 | children拥有逐科持久偏好和纯学期政策；公开目录适配器只读；服务端派生摘要和新批快照消费同一政策，历史和旧端覆盖保持 |
| 日程展开/手动覆盖 | schedule-panel临时呈现；按scope/生命周期重置，不持久化或父级复制 |
| 每日任务展开/手动覆盖 | 今日原sections.daily/manualSections；未手动选择时按真实remaining_count默认，任务完成/撤销仍由原领域服务处理 |
| 建议卡可见性/正式待学 | today-learning呈现层删除未确认常驻卡；建议领域与已批准StudyTask为原服务权威，卡片消失不改变任务状态 |

~~~mermaid
stateDiagram-v2
  [*] --> Editing
  Editing --> Uploading: 校验通过并明确录入，冻结批次
  Uploading --> Processing: 原上传完成
  Uploading --> RecoverableFailure: 上传/响应失败
  Processing --> Receipt: 原服务端收据
  Processing --> RecoverableFailure: 识别/查询失败
  RecoverableFailure --> Uploading: 原批补传，原键原时间
  RecoverableFailure --> Processing: 原输入重试/查询
  Receipt --> InlineReview: 错题本页查看/核对
  InlineReview --> Receipt: 返回本批回执
  Receipt --> Editing: 再录一条，重新取今天
~~~

取消、部分保存及保存失败沿原终态，不通过清空UI宣称撤销已保存事实。日程未知不当零；成功无覆盖按项数定默认，标题点击记录覆盖；显式选日/链接保持展开；编辑/保存中拒绝破坏性收起；范围重置清覆盖，迟到响应不能更新新范围。

~~~mermaid
stateDiagram-v2
  [*] --> SubjectSummary
  SubjectSummary --> CatalogLoading: 打开某科教材
  CatalogLoading --> BookDraft: 目录成功，选中该科已保存版本
  CatalogLoading --> CatalogFailure: 目录失败，保留原值
  CatalogFailure --> CatalogLoading: 显式重试
  BookDraft --> BookDraft: 选择，只改草稿
  BookDraft --> SubjectSummary: 取消，零写
  BookDraft --> BookSaving: 明确保存，携带原配置版本/键
  BookSaving --> SubjectSummary: 成功，仅刷新本行
  BookSaving --> BookConflict: 409，保留草稿
  BookSaving --> BookDraft: 可恢复失败，原键重试
  BookConflict --> CatalogLoading: 读取最新并重新核对
~~~

viewer不进入BookSaving；换scope关闭当前草稿并使迟到响应失效，已有未保存输入按原保护提示处理。单科保存与加入/移出为独立意图，关闭/教材按钮不触发另一个动作。

Schema/DDL/回填/历史数据删除/保留期/Job类型均无变化，无数据迁移。原偏好publisher/edition/starting_grade/grade/volume/term字段保留；新UI选择的规范元信息沿原字段保存，派生册次不通过每日GET回写。目录外部身份仅作来源追溯，不替代家庭知识身份。旧客户端manual/all/numbers/regions等服务端模式保留，不能以新首页不展示就删除兼容处理。

## 7. Interfaces, errors, authorization and privacy

| Existing contract | Used input/output | Compatibility |
|---|---|---|
| 学习原/submissions及照片批次 | occurred_at、文字/照片、原intake/save_mode/save_intent/幂等键，阶段/收据 | 能力缺失不静默auto，旧服务仍需确认；空材料零请求 |
| 原/children/{id}/mistake-inputs及/{id}/recognize | 科目、发生时间、1～9图和原selection模式；原分项回执 | 非manual不混传manual_answer/note，未开启不发assisted |
| 原错题详情/原图/decision/3B | 当前批实际question/attempt/revision，单题按需读取 | 不读完整历史、不造跨页可信结果；学习另行确认 |
| 新GET /children/{id}/curriculum-options?subject_id=... | 服务端鉴权后的当前科、正式年级、公开目录选项及source_revision | additive；不向小程序暴露外部任意地址或未校验源响应 |
| 原GET/PUT /children/{id}/curriculum-preferences | 原字段/幂等/版本；GET增加只读派生摘要，PUT可附目录选择凭据 | 旧请求无新字段仍按unverified兼容；不回写派生册次 |
| 原manual-learning/旧历史详情 | 家长直接填写/确认及原收据 | 保留生产API和既有人工处理，不要求模型成功 |

### 7.1 kebiao目录与派生上下文合同（APPROVED）

推荐在既有agent_processing的公开教材边界增加窄职责目录适配器，复用受信固定host的HTTP限制；调用官网公布的 `GET https://www.kebiao.org/api/v1/textbooks`，不增加模型可调用工具。参数只由服务端映射：stage、公开subject、正式grade、resource_type=student_textbook、limit=101、offset=0，不传volume以免版本选项随上下学期消失。无学期内已确认的适用年级时返回明确grade_pending/unsupported，不以儿童私有文字作q查询，不自行扩大到所有年级。

单科最多100条源书目、投影最多100项/64KiB；total>100、响应截断/结构不符或重复身份矛盾时报明确catalog_unavailable，不截断后宣称完整。总读取≤256KiB、总超时15秒、一次数据GET、零自动重试；前端打开当前科才请求，不为每行发源请求、不开全册抓取/课文/PDF。允许按公开科目/年级/源修订缓存≤128条键、TTL≤10分钟并合并同键在途；过期不用于新保存，失败不无限轮询。设置GET偏好仍受20项domain cap约束，派生摘要O(1)有界查询，不出现逐科DB或目录N+1；定向规模/执行计划证明无退化。

响应仅返回 `source=kebiao`、`source_revision`、`status`、`total_count` 和 `items[{option_id,label,subject,edition_name,explicit_revision,starting_grade,available_volumes,source_edition_ids}]`。去重按规范版本/明确出版修订/明确英语起点分组，保留源书目ID和分册对应；含歧义则分开展示或待核对，不能从缺失字段猜出版社/起点。label展示用户需要的版本区别，不显示缓存/协议细节。

原PUT增加可选 `catalog_option_id` / `catalog_revision`（仅请求校验，不新增持久表列）；新UI选择须携带二者和expected_revision/幂等键。服务端用仍有效的目录快照解析规范字段，映射edition_name至现有publisher、明确出版修订至edition、明确起点至starting_grade；新UI不自由填grade/volume/term，编辑保存时显式置空原手选字段，年级/册次由服务端新批派生。源字段缺失保存null，不靠教材标签猜字段。其他科目不变。option_id由规范字段及源身份确定，不能依赖GET/PUT命中同一进程缓存；缓存miss允许同预算重取并核对源修订，外部I/O在写事务外，落库前重验scope/权限/偏好revision。原幂等重放先返回原结果，不能因目录过期破坏已成功重试。目录修订过期/选项失效返回409且保留草稿；源不可用返回可恢复503，不把错误当空列表。旧PUT不带新凭据仍保持原unverified合同，不自动升级可信度。

GET偏好在原items外增加有界 `effective_items` 与 `academic_context{school_year,term,default_volume,policy_revision,as_of}`，每项按subject_id关联保存版本/派生状态，不变更原items文本含义；跨家庭404、只读可读不可写、归档/清理冻结沿原规则。该GET不逐科发源请求；可靠目录缓存缺失时以「当前册待核对」表达，不影响学期展示，打开当前科目录后同步有效分册摘要。更新只影响之后的新批；learning快照调用children的上下文解析服务，不在页面/worker/SQL各写日期逻辑，不在冻结事务内发网络请求。旧端明确volume覆盖优先，现有旧批快照继续读取。

缺失/null为未知，不与空字符串、空列表或零保存混为成功。Asia/Shanghai学习日仍由有时区瞬间表达；原422/409/403/404、网络/超时与重试语义保持。失败保留材料/键/时间，版本冲突明确刷新；取消先核对服务端终态。

身份沿受信平台边界，family/child/actor/revision由服务端重验；viewer、归档、清理冻结、事务/锁序/租约/幂等保持。无管理越权、新审计事件、Secret或运行配置。儿童图片/答案/原始模型包不入仓/日志，原图沿私有媒体短时预览，真实验收素材仅在批准私有位置。

| Failure/threat | Mitigation | TP |
|---|---|---|
| 单按钮掩盖自动学习授权 | 就近准确说明及原save_intent，首次新知识确认保持 | 010/011/013 |
| 久置/跨日/重试造成错日或双写 | 新批冻结，原键/原时间重试，服务器时间校验 | 009/013 |
| 空原答被误判/编造 | 可空不放宽证据，参考答案分列，依据不足待核 | 011/015 |
| 内联结果换scope仍写旧题 | scope/revision/权限重验和迟到响应隔离 | 012/013 |
| 目录伪造/源响应提示注入/任意URL | 固定host/path、白名单字段与字节/数量/时间限制，模型无目录工具，源文本不执行 | 017/018 |
| 学期翻转或改一科串改全局 | 单一服务端政策、独立写入/版本、批次快照，历史不重算 | 016/019 |
| 全量错题下载/无限轮询 | 原有界轮询/终态/本批分段，单题按需，历史仍分页 | 007/012 |

## 8. Architecture and implementation boundaries

~~~mermaid
flowchart LR
  Today[今日原宿主] --> Schedule[原schedule-panel：数据/内部折叠/编辑]
  Schedule --> ScheduleAPI[原日程API]
  Today --> Dashboard[原dashboard]
  Records[记录页：模式/材料/本批协调] --> Intake[原学习输入与提交权威]
  Records --> Mistakes[原错题输入与回执API]
  Records --> Crop[原照片选择/裁剪]
  Inline[记录页局部核对] --> Mistakes
  Records --> Theme[主题registry/既有视觉资源]
  Schedule --> Theme
  Settings[在学科目/两个弹层] --> Children[children偏好/纯学期政策/派生上下文]
  Children --> Catalog[agent_processing公开目录合同/适配器]
  Catalog --> PublicAPI[kebiao固定同源书目GET]
  Intake --> Children
  Settings --> Theme
~~~

推荐 `UI-INTERACTION-ARCH-02`：原学习/错题领域owner保持，records协调两模式和本批呈现，各自API拥有保存/判题/收据；仅复用原主题视觉、选图/裁剪。records/index与intake负责学习，records/mistakes负责错题，不把两类数据混进同一保存状态机。

不新建大一统上传服务/全局accordion/state store，不覆盖Page/Component，不导入错题详情页面JS，不直接跨域写表。相似外观不构成抽取跨领域提交控制器理由；已有照片contract继续原owner与契约测试。单向DAG为页面→照片/主题/领域API，新增方向为children用例→agent_processing公开只读目录合同，learning→children上下文服务，bootstrap注入目录实现；纯学期政策不导入provider/数据库/框架。既有agent_processing不得反向导入children；脚本和独立审查验证全图无循环。

文件沿当前窄职责修改；若内联需复制整套详情controller，应停下选择有明确owner的最小呈现切片并修订设计，不堆God file。本修订新增合同仅限§7.1；额外跨模块接口/API/Schema需求回Spec重批。目录服务不放进纯grade_policy，不让children直接调用MCP底层。

Extensibility：现有主题/照片按已批open合同保持；closed为授权/租户/时间/保存/判题来源及固定只读目录接口；deferred为自定义录入方式、统一上传平台、可配置CTA/折叠策略和额外自动判题。独立ADR N/A：本文件记录局部协调与目录适配/上下文政策，不新增领域/Schema或任意provider扩展点；Architecture02已由用户“落地”批准。若实际触及原R3安全边界，补ADR并重新分级。

### Trade-offs

| Option | Benefit / cost | Decision |
|---|---|---|
| 组件内部折叠，按原分区视觉；删除两块 | 单owner、可回退；新增少量临时状态 | 推荐 |
| 宿主销毁组件/互斥手风琴/永远收起 | 会重置输入/日期/重复读或改复习习惯 | 不采用 |
| 单CTA/同式外观，保留两领域权威与空值 | 操作简洁；增加局部回执呈现 | 推荐 |
| 合并学习错题写入或默认整张错题 | 混淆授权、误收/误入学习 | 不采用 |
| 隐藏时间但沿用旧页面时间，或重试重新取今天 | 久置错日、幂等冲突或重复事件 | 不采用 |
| kebiao同源公开书目GET，设置唯一编辑 | 满足实际版本来源，不扩大MCP工具集；需新只读适配/缓存与合同测试 | 已批准并本地实施后端 |
| 硬编码版本/用章节搜索拼成版本清单/伪造目录工具 | 数据不完整、来源和能力不真实 | 不采用 |
| 确定性学期政策、派生新批册次 | 少一次选择；假期/2月边界为已批准产品约定 | 已批准并本地实施后端 |
| 每日改写偏好/前端与worker各算月份 | 污染长期配置、历史漂移/规则分叉 | 不采用 |
| 删除整个today-learning组件、已批准待学、底部记录/错题集或人工API | 卡片删除不等于删除任务/领域能力 | 不采用 |

Architecture confirmation: APPROVED；项目用户，2026-12-12，本会话在Spec04最终回复后“落地”，对应UI-INTERACTION-ARCH-02。

## 9. Expected file changes and deletion plan

| File/path | Action / reason |
|---|---|
| apps/miniprogram/pages/today/index.wxml/index.js/index.wxss | 删除引导/学习摘要整块及专用状态/映射/跳转/样式，保留活跃record_count和正常主卡、原每日任务折叠 |
| apps/miniprogram/components/today-learning/index.wxml/index.js/index.wxss | 删除未确认提案常驻卡及专属查看绑定/样式；保留组件挂载、已批准Task、原弹层与恢复流程，清理前逐项查活跃消费者 |
| apps/miniprogram/components/schedule-panel/index.js/index.wxml/index.wxss | 内部折叠/覆盖/上下文重置、同式标题摘要、独立添加、意图与编辑保护，删常驻外卡 |
| apps/miniprogram/pages/records/index.wxml/index.js/index.wxss/intake.js | 新建时间UI/状态清理，单CTA/真实阶段；新批日期冻结/原键重试，保留原文字/授权 |
| apps/miniprogram/pages/records/mistakes.wxml/mistakes.js | 同式照片表单，删复杂初始手填/日期/查看错题集，已存题内联；清无消费者跳转方法 |
| pages/submission/intake.js/intake.wxml、pages/record-detail/ | 按实际必要性修改，保持原结果人工接管/输入保护；不加首页入口或重写历史时间 |
| tests/frontend/现有日程、任务、copy、导航、intake、mistake及照片用例 | 按TP补行为验证/调整旧失效断言，保留有效回归，不批量删失败测试 |
| tools/schedule_native.js、prepare_schedule_native.py、theme_native.js及interaction_record/settings_fixtures.js | 扩现有离线捕获/夹具，不建平行框架；真实WXML/WXSS及manifest/transport防护 |
| records/photos.wxml、learn.wxml | 同owner照片模板与独立学习确认弹层，替换重复照片结构和错置确认区，不抽成跨域共享组件 |
| tools/recompress_png.py及三张既有illustration PNG | 预算所需的R0容器重压；解压扫描行/非IDAT元数据严格不变，不改变视觉设计/资源路径 |
| settings/index.wxml/index.js/index.wxss、settings/curriculum.js/.wxml/.wxss | 逐科摘要、同源下拉、去自由填/册次、独立点击、弹层几何/语义按钮、状态保护 |
| children/router.py、curriculum_preferences.py、children内窄职责term_policy.py/curriculum_options.py | 新只读目录投影、additive字段与选择校验、纯学期政策/有效上下文，不把网络I/O塞入纯policy或偏好事务 |
| platform/context.py | 已有身份核验提取为同owner窄helper，原请求入口与目录I/O后权限重验共用；不新建跨领域身份规则 |
| agent_processing内教材目录合同/适配器（拟curriculum_options.py）、bootstrap装配 | 固定同源公开书目读取、数量/超时/缓存/字段校验；复用原受限传输原则，不增模型工具 |
| learning/intake.py、错题实际上下文消费者 | 新批消费children有效学期/偏好，保持旧覆盖/历史冻结，不引入第二套书目源 |
| tests/frontend/curriculum-preferences.test.js及新增后端定向合同/政策用例 | 单科隔离/下拉/弹层/目录错误，时间边界/全一册/历史与新旧客户端契约 |
| 后端迁移/持久表、全局utils/date.js语义 | retain；无DDL，不为局部默认改全局时间或添加判题字段 |
| 本Spec、specs/README.md、specs/STATUS.md | 同步05具名批准、本地实施/验证与未交付状态 |
| 新DREV源/导出/manifest、新EVD | 05组合包已具名批准；保持源/导出冻结，新增实际实施证据 |
| Feature/UI/Behavior/Architecture/设计/测试/发布文档 | 验证后按§4同步正文，未变项N/A |

Final authority为原今日/schedule-panel/records及原服务；无临时双路径、feature flag或注释旧代码。删共享样式/资产前查消费者；无必要抽象则Refactor N/A。旧完整历史/详情、接口和已存资料保留。

## 10. Non-functional requirements

满足前述FEC预算和全六主题矩阵；记录资源字节/源码总量前后清单，主题同步/偏好恢复不重置草稿。折叠不额外读写；录入仅保留原有界上传/轮询/查询和终态，不因同页结果无界增长。原编辑键盘/读屏展开状态/焦点、背景aria-hidden与Tab恢复可验。目录只沿原指标设施记录固定状态码/耗时/计数/源修订，不记录姓名/答案/源原文；无额外埋点、原始材料日志或敏感存储。

## 11. Acceptance criteria and state matrix

- **AC-001** 原show_guide=true时整张引导及占位消失，不补另一张主卡；实际通知/内容自然上移。
- **AC-002** 日程/复习/每日任务同式、独立折叠；每日任务保留剩余数默认、手动覆盖与完成/撤销，标题切换零请求、不影响其他分区；日程零/非零默认、手动优先、收起标题/日期数量/添加按§3.2。
- **AC-003** 选空日/切周/链接展开可达，计数日期真实；添加不冒泡、折叠不清表单/额外请求，错误不误报空日。
- **AC-004** 有/无学习记录均无今日学习摘要标题/数量/正文/空态/占位，无learning死状态；历史/统计不变。
- **AC-005** 正常复习卡/反馈、每日任务完成/撤销、已批准待学及实际记录/删除、建议领域流程、档案设置、底部记录/错题集、草稿/只读/报表历史保持；未确认学习建议独立卡及查看入口消失且不留占位。
- **AC-006** 六主题双视口无重叠/越界/隐藏残留，触区/安全区/读屏/弹层/资源符合FEC。
- **AC-007** 新建学习/错题无时间选择，久置跨日按点击时上海日；同批重试键/时间稳定，历史和created_at不改。
- **AC-008** 初始学习区仅一“录入”；空/只读/忙不可提交，照片/文字/混合按原能力与可见授权处理，原人工能力不依赖模型成功。
- **AC-009** 错题照片布局/上传格式/CTA与学习同式；无图不可提交，不强制手填复杂题干/原答/错因，至少1最多9图。
- **AC-010** 可读题有错标/家长指定时原答/错因可空收录；无依据不自动判错，空值不编造为孩子错误或参考答案。
- **AC-011** 本批错题处理/已存题查看/原图/核对/重试均在当前页，不切错题Tab/独立详情；主Tab/旧链接主动访问保持。
- **AC-012** 录错题不写学习/反馈/排期；3B仅另行显式确认且默认不勾选。
- **AC-013** 新录入无本批教材设置；设置在学科目逐科独立编辑、默认已保存版本，取消/冲突/只读/切scope不串改；旧批及旧端明确覆盖保持。
- **AC-014** 版本下拉来自kebiao实际书目，通过§7.1受限同源接口，非硬编码/章节推断；源失败/无覆盖/旧值待核对均真实呈现，不阻止未配置录入。
- **AC-015** 在学科目直接展示自动学期和适用册次，无上下册/生效学期选择；1/31→2/1、8/31→9/1、12/31→1/1及全一册按§3.7，GET零写/新批冻结/正式年级确认规则不变。
- **AC-016** 两弹层关闭触区固定44×44，不拉伸椭圆；移出/加入/保存/取消使用统一语义/宽度/高度/状态，六主题双视口原生核验通过。

| Case | Required states |
|---|---|
| S01 | 原引导态，叠加待处理/失败通知；无引导/学习摘要 |
| S02 | 正常复习、长名称、稳定计划完成、仅未来/今日学习；正常卡条件保持 |
| S03 | 日程零/非零/时间已过，复习/日程默认及手动展开收起；每日任务剩余非零/零/全部完成、手动收起/再展开、完成撤销、只读 |
| S04 | 选空日/切周/回今天，合法日期/事件/创建和失效/跨家庭链接 |
| S05 | 下拉刷新/业务重载/换身份/跨日/Tab重进，日期与手动覆盖边界 |
| S06 | 日程加载/无缓存失败/缓存更新失败/周标记未齐/工作日缺覆盖/冲突 |
| S07 | 添加独立触区、编辑保存中/失败取消、viewer、弹层和Tab恢复 |
| S08 | 无孩子/全局加载失败、报表历史/未保存输入；无独立建议卡、已有待学/生成恢复/原弹层与自动提示回归 |
| S09 | 学习空/文字/照片/混合、auto启闭/旧服务、语音/键盘及授权说明 |
| S10 | 新批久置跨上海零点、已发跨日重试/补传、再录、历史原日期 |
| S11 | 错题空/1/9图、选图取消/裁剪移除/图片失败回退、缺科目 |
| S12 | 错标缺原答、指定缺错因、无标记无原答/看不清、assisted启闭及范围核对 |
| S13 | 处理中/已收录/待核/待补图/未收录/部分/失败取消、局部详情/原图/纠正重试同页返回 |
| S14 | 3B另行确认、viewer/归档失权、切模式/孩子/家庭输入保护、迟到响应/旧链接 |
| S15 | 逐科有/无配置、长版本、教材/管理触区独立、只编辑一科/取消/保存冲突/只读/迟到响应 |
| S16 | 目录加载/成功/空/不支持/失效选项/旧自由值/源超时/超量/畸形/缓存过期；版本/出版修订/英语起点区分 |
| S17 | 上海1月31日/2月1日、8月31日/9月1日、跨年、回前台跨日、年级待确认、全一册/缺当前册/材料与默认冲突 |
| S18 | 管理与教材弹层正常/长名称/加载/保存/禁用/失败/确认移出，关闭几何/背景/焦点/安全区及各按钮状态 |

所有受影响视觉态六主题×两视口分别留设计导出/原生节点/截图，共用业务动作可按真实流程验一次但绑定版本；不能用默认主题代其他主题。合成数据无真实儿童信息；真机/大字/读屏单列NOT_RUN，不以HTML/模拟器抵扣。

## 12. Required test points and evidence plan

| TP | AC | Command/case and required result |
|---|---|---|
| TP-001 | 001/004/005 | 引导/摘要/未确认建议卡删除前后原生节点/几何，S01/02：整块不存在、后续重排；StudyTask仍可记录/部分记录/删除，组件及原领域流程保留 |
| TP-002 | 002/003 | schedule-panel.test.js、today-schedules.test.js行为：零/非零默认、手动覆盖、选空日、重置、无新增请求，新行为旧版诚实Red |
| TP-003 | 003/005 | S04/07意图/权限/输入回放：添加不冒泡，合法链接一次，非法零写，原输入/弹层保持 |
| TP-004 | 001～005 | `node --test tests/frontend/config-and-copy.test.js tests/frontend/daily-tasks.test.js tests/frontend/today-learning.test.js tests/frontend/schedule-panel.test.js tests/frontend/today-schedules.test.js tests/frontend/bounded-read-pagination.test.js tests/frontend/record-types.test.js tests/frontend/navigation-6b.test.js`：每日任务独立折叠/零请求/完成撤销与已批准Task实际记录/删除有效回归保留，旧未确认卡可见断言按新合同替换 |
| TP-005 | 全部 | `npm test`；`npm run lint:miniapp`；`uv run python tools/validate_miniprogram.py`；`uv run pytest tests/unit tests/integration tests/contract -q`；`uv run ruff check .`；`uv run ruff format --check .`；`uv run mypy apps/api/src`，实际通过/失败/环境skip与包预算留证 |
| TP-006 | 全部 | S01～18六主题×390×844/430×932原生节点/截图/动作，控件/日期数量/主题/弹层/键盘达FEC |
| TP-007 | 003/006/011 | 资源/源码字节、主题同步/偏好恢复、展开收起/本批详情请求审计；无额外写/全量下载，预算保持 |
| TP-008 | 全部 | `uv run python tools/validate_design_evidence.py --check-current-policy`；源/清单齐备后对UI-001及UI-019新APPROVAL.md各跑 `uv run python tools/validate_design_evidence.py --manifest <实际清单路径>`；批准/SHA一致、无死绑定/矛盾正文 |
| TP-009 | 007 | 可控时钟/请求体行为：新批按点击时间，上海边界/久置正确；原批重试键与occurred_at相同，旧历史不改 |
| TP-010 | 008/009 | `node --test tests/frontend/automatic-intake.test.js tests/frontend/intake-detail.test.js tests/frontend/mistake-notebook.test.js tests/frontend/ai-mistake-check.test.js tests/frontend/p2-records.test.js`：单CTA/材料/能力/人工/防重正确 |
| TP-011 | 010/012 | `uv run pytest tests/unit/test_mistake_policy.py tests/unit/test_assisted_mistake_check.py tests/integration/test_mistake_notebook.py tests/integration/test_mistake_assisted.py tests/integration/test_intake_guards.py tests/integration/test_automatic_intake.py -q`；核实空值/授权/禁止写学习，缺用例先补语义测试，不放宽规则 |
| TP-012 | 011/012 | S13/14真实动作+导航/业务请求审计：已存题仍同页、无强制跳转，不丢回执/输入，3B另行确认 |
| TP-013 | 007～012 | 当前提交到原API的wiring/序列化/真实本地集成，422/409/403/404/超时与原键恢复；非模型成功依赖的人工路径可达 |
| TP-014 | 全部 | `uv run python tools/check_architecture.py`；固定快照后R2独立review：无循环/错层/页面controller复制，文档/必要性/删除/测试有效 |
| TP-015 | 007～012 | 真实微信拍摄/相册/裁剪、私有云媒体/后台收据、题图空值回看与同页结果；真机/隐私证据独立记录 |
| TP-016 | 013/015 | `node --test tests/frontend/curriculum-preferences.test.js`及记录页新行为：仅设置逐科下拉、默认值/取消/冲突/切scope、移除本批字段；新目标诚实Red |
| TP-017 | 014 | 新目录适配contract/unit：固定host/path/参数/限时字节/条数、total不完整拒绝、分版去重/上下分册、未知字段不外显、无儿童外发/任意工具；fake与一次只读公开样例分开留证 |
| TP-018 | 013/014 | `uv run pytest tests/integration/test_curriculum_preferences.py -q`及新增目录API集成：租户404/viewer403/归档冻结、单科写入、旧PUT兼容、新凭据失效409/源503、20项/100书目/128缓存上限与SQL查询计划/有界读 |
| TP-019 | 013/015 | `uv run pytest tests/unit/test_grade_policy.py tests/integration/test_textbook_intake.py -q`及新增term_policy用例：上海日期三边界、假期/全一册、正式年级待确认、旧覆盖/新批派生/重试冻结，现有行为先Baseline，新政策先Red |
| TP-020 | 016 | S15～18六主题双视口原生几何/截图/实际操作：关闭44×44、不冒泡、危险/主/次按钮一致；目录网络/只读/键盘/焦点/长文案/回前台跨日；真实kebiao样例不代完整端到端 |

删除项不新增逐字镜像测试，原生可失败节点对照提供Red/Green；旧标题必含断言失败不计新行为Red。新日期/日程/导航行为先Red；原可空/授权集成先Baseline，不把原能力冒称新缺陷。Spec04需服务端公开目录与学期投影增量，TP-011证明录入组合仍受原规则约束；新接口/读取按TP-017～019有界和查询计划验证。迁移/DDL专项N/A（无持久表/索引变化）；实际需迁移或额外查询合同则回Spec补门禁。新增测试文件在实施冻结时确定，不把拟名当作已存在用例。

## 13. Rollout, rollback and observability

本轮不发布。以后上传须遵循[发布流程](../../docs/deploy/README.md)、匹配后端能力、实际主路径/人工门禁和冻结源码；上传/体验/审核/正式发布分开。旧客户端、原时间字段、人工/范围/教材旧PUT继续兼容，新目录/派生字段为additive，无数据迁移或默认开放模型工具。先交付后端目录与政策，再上传消费新合同的客户端；缺新能力时原值只读/明确重试，不以硬编码假目录降级。

观察单CTA真实提交/收据、日期、空值、权限与同页导航；出现错误入学习/判错、输入丢失、重复保存、日期串位、链接失联、额外业务写或包超预算立即停交付。窗口为本次定向验收至上传后主路径验证，不虚构线上指标。

回退按版本恢复本任务前后端/测试补丁并复验原路径，不清已保存资料或改旧时间；在途/部分成功按原服务端收据恢复。构建/preview不算DONE，匹配本十项范围的后端正常部署与客户端开发版上传均成功后按GOV-002设DONE移completed，未验项独立保留。

## 14. Implementation plan

1. Spec04 + Architecture02原批准保留；用户已明确批准Spec05与DREV05组合设计，源/导出/manifest具备并记录真实批准。按十项范围实施前端，不重复请求既有批准。
2. 冻结源码/夹具，跑相关既有Baseline；先记录删除前原生对照，新增日期/折叠/不跳转行为用例观察诚实Red。缺环境/语法错误不算Red。
3. 删除今日两块及专属状态/样式，原日程组件内部折叠；逐片验证TP-001～004。失败只回退本任务补丁，不动他人改动。
4. 记录页隐藏时间、新批冻结/重试、学习单CTA；错题同式照片与本批局部核对；保持领域owner，执行TP-009～013。再按§7.1装配公开目录与服务端学期政策、逐科下拉/摘要、删本批教材、修弹层；执行TP-016～020及全图检查。无必要抽象则Refactor N/A。
5. 全适用TP执行并记录结果/版本/未验原因/恢复条件，合并真实当前正文；固定快照独立review，修复后复验/复评。实际超范围先回Spec，禁止弱化验收。
6. 云交付仅在另有授权并过门禁后执行，按真实范围决定归档；不因文档完成把产品开发设DONE。

## 15. Independent review plan

实施自验后按[REVIEW.md](../../REVIEW.md)及[报告模板](../_templates/REVIEW-REPORT.md)，新上下文只读review。评审前固定提交或完整快照（基线、路径、内容哈希、任务新增未跟踪文件），提供获批Spec/架构/DREV、ISS/REG和新EVD。

检查功能/设计、逐文件必要性/放置、冗余、diff外文档、测试有效性；重点核实单CTA可见授权、日期/幂等、原人工能力不依赖模型成功、模糊提交须恢复原批不重复事实、可空不伪造错因/放宽判题、已存题同页弹层不复制整套详情controller、3B确认独立、目录来源真实/严格有界、学期单一owner和快照兼容、单科写隔离与弹层原生几何。修改后按版本复评，范围/验收变更重批。后端原切片已独立第二轮APPROVE；前端首轮snapshot01为REQUEST_CHANGES（两MAJOR一MINOR），snapshot02二轮APPROVE_WITH_MINOR确认三项均fixed，0未解决MAJOR/BLOCKER。R2-01仅切片EVD例外/阶段标注，已修正文；[第三轮限定文档复评](../evidence/REVIEW-20261212-UI-INTERACTION-05-FRONTEND-03.md)APPROVE，四个稳定发现均fixed、0未解决问题，未重跑未变全量。精确零接受错误码是TP-013实现修正，只有409 automatic_intake_disabled解除未知接受状态；通用409/网络错误仍原批恢复，不扩大自动保存/判题/模型权限。

## 16. Implementation and verification record

| Object/check | Result | Evidence/limitation |
|---|---|---|
| 七张截图、当前源码/文档/接口静态核对 | PASS（定位） | 已定位九项目标、教材偏好/快照与原空值/保存/跳转合同；不是运行时验收 |
| kebiao公开只读发现 | PASS（能力定位） | 2026-12-12实际initialize/initialized/tools/list：10工具无版本目录；官方OpenAPI 127864 bytes含公开textbooks GET；一年级数学limit3返回3条/total4及data_version。独立进程未读业务配置/儿童材料，未改准入。只证明源合同和样例，不证明应用已接入 |
| 本轮文件范围 | 本地实现 | §9实际生产/测试/工具/当前文档；无DDL、依赖或运行时开关变更 |
| Spec04本地链接/完整视图/索引/空白及git diff --check | PASS | 2026-12-12实际python3标准输入检查：35个本地链接、19个完整章节、16项AC、20项TP、18组状态、2份索引、图示/围栏/空白通过；git diff --check退出0。只证明本轮文档结构/引用，不证明产品验收；旧Spec03检查不代验04 |
| 前端原行为基线与新增日期/折叠/同页结果回归 | Baseline PASS / 新行为 RED | 512项基线通过；新增用例已复现旧行为，与具体命令/数量见[执行记录](../evidence/EVD-20261212-UI-INTERACTION-04.md)。不将预期Red记为新版通过 |
| 后端目录/学期/快照及拒收恢复 | 本地PASS | 定向117项及拒收相邻44项；最终隔离UI05全量1954PASS/194SKIP/208warnings，exit0，648.18s，覆盖新精确错误码。mypy/architecture/ruff/format通过，真实MySQL5.7未配置NOT_RUN。[后端EVD](../evidence/EVD-20261212-UI-INTERACTION-04-BACKEND.md)、[错误码增量](../evidence/EVD-20261212-UI-INTERACTION-05-AUTO-DISABLED.md)与[05执行](../evidence/EVD-20261212-UI-INTERACTION-05.md) |
| 具体DREV及前端TP | 设计APPROVED / 本地呈现PASS | 05固定源/682今日导出与04未变区域组合包获明确批准。最终全前端560PASS，今日300+记录设置408=708组六主题双视口原生节点/PNG通过；独立折叠和主题同步动作双视口各六主题PASS，系统viewer/读屏/键盘/真机及云交付未验 |

Runtime changed/deleted behavior: 前后端均已本地实现；Feature001/004/005/010/017、Behavior、Architecture、UI001/019与设计索引已按实际diff替换冲突当前正文。旧上传不覆盖本增量。[独立后端第二轮](../evidence/REVIEW-20261212-UI-INTERACTION-04-BACKEND-R2.md)APPROVE仅原切片；新精确错误码44项后端及20项前端联调PASS，最终全后端1954PASS/194SKIP。前端[二轮报告](../evidence/REVIEW-20261212-UI-INTERACTION-05-FRONTEND-02.md)确认详情shell、拒收恢复及旧正文均fixed，仅切片EVD的R2-01 MINOR已修，第三轮限定文档复评APPROVE。源码包1498959B、余1041B，独立UI05统计不替代含Education的共享包预算。真实MySQL/真机/云交付缺项独立保留。Spec05替代前版目标冲突区域，历史证据不代验新修订。

## 17. Approval and completion gate

- Approved scope/by/date/message: Spec05 / Architecture02 / DREV05组合包 APPROVED；项目用户，2026-12-12，消息「批准 Spec05 和设计05，继续落地」。原Spec04后端授权及既有review保持。
- Known risks: 今日快捷入口减少；日程空日默认收起；新建日期固定今天；首页人工快捷按钮移除但原处理能力保持；错题本页结果复杂度与空值不误判；公开目录暂不可用、旧值无对应选项。2月1日学期边界已随Spec04批准，是产品约定，不代表各地校历。
- Resume: 两条浏览器批注及既有记录/教材目标已实现，Spec05/DREV05组合设计批准保持。最终560前端、1954后端/194SKIP、原生708组通过；二轮APPROVE_WITH_MINOR，第三轮限定文档复评APPROVE，真实系统/设备/云交付另验。
- Completion: 所有TP实际结果或明确NOT_RUN/Owner/恢复条件，R2独立review无未处理Blocker/Major，替代节点/状态/方法清理，当前正文无矛盾，匹配范围云交付后DONE归档。
- Current status/location: APPROVED / LOCAL_VERIFIED / DELIVERY_PENDING / `specs/active/UI-20261212-INTERACTION-SIMPLIFICATION.md`。本地实现和原生通过；无匹配交付，不设DONE。

## 18. Revision history

| Date | Revision | Change / approval |
|---|---|---|
| 2026-12-12 | UI-INTERACTION-SPEC-01 | 初稿删除记录引导；未批准，被02取代 |
| 2026-12-12 | UI-INTERACTION-SPEC-02 | 追加日程折叠、删除今日学习区；未批准，被03取代 |
| 2026-12-12 | UI-INTERACTION-SPEC-03 / ARCH-01 | 增加默认今天、单CTA、错题拍照同式/同页/空作答；升级R2完整Spec；未批准，被04取代 |
| 2026-12-12 | UI-INTERACTION-SPEC-04 / ARCH-02 | 增加逐科教材下拉/默认沿用、同源目录、自动学期与弹层修正；用户“落地”批准Spec/架构及日期政策。后端本地验证，DREV04已完成1431导出，用户要求后续turn注释调整并预览错题效果，设计未批准 |
| 2026-12-12 | UI-INTERACTION-SPEC-05 / ARCH-02 | 按两条浏览器批注补每日任务同式折叠、删除未确认学习建议独立卡；保留已批准待学/领域能力。04既有批准及后端验证有效，05已由用户「批准 Spec05 和设计05，继续落地」具名批准，进入前端实施。 |
