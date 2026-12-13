# FEAT-001 — 家庭学习持续跟进系统 MVP

2026-12-13 · `FEAT-001-IDENTIFY-TARGETS-04` · [按知识目标归并](../../../specs/active/FEAT-001-IDENTIFY-TARGETS.md)本地验证中。学习照片同批跨页可归并同一作品、汉字拼写、汉字笔顺、同主题词汇、同一句型或同数域的加减不等式填数。古诗词按「古诗词《篇名》」展示，背诵、默写、作者和字义按题面保留，明确同名异作按作者区分。沿用有界题目依据与复核，未确认身份不据此改历史。未发布。

2026-12-13 · `FEAT-001-IDENTIFY-CALIBRATION-03` · [三科校准](../../../specs/active/FEAT-001-IDENTIFY-CALIBRATION.md)本地验证中。分阶段模型使用保留方向的 JPEG 副本，长边最多 1056，原件不变。已授权本学年、无批次覆盖的冻结设置，按科目仅提取匹配年级且就绪的受控版本标签和册次，作背景提示，不据此认定教材来源。按题型去重后可将同数域的加减不等式列举和极值填空归入同一目标。看拼音写词和指定笔画分别提示归汉字拼写、汉字笔顺。同主题词表、配图与无独立作答要求的示范短文按主题词汇归并，独立任务另列。以上为模型提示目标，存在波动。数学含空位的加减式两端重复同一整数时，保留转写、降置信度并提示核对，阻止不完整批次自动保存。未发布。

2026-12-13 · `FEAT-001-IDENTIFY-ID-FIRST-02` · [按题识别](../../../specs/active/FEAT-001-QUESTION-FIRST-IDENTIFY.md)接入本地 Ark 学习照片流程。题目或非题目学习块按页保留来源，同科相似题先按目标、考点和题型分组。启用课标 MCP 时各组在公开词表内检索，合并相同查询。只采用经核验的通用参考，不把课标编号用作知识 ID。草稿按科目和具体目标归并，保留原题证据，局部不完整时需家长核对。[身份分流](../../../specs/active/FEAT-001-IDENTIFY-ID-FIRST.md)仅在服务端核实课标要点和题目证据并确定唯一知识身份时跳过历史匹配。首版支持 20 以内整数符号比较、两位数十位和个位辨认、按方向确定数列中的序数位置。身份与课标引用分别核对。其余目标保留有界历史匹配。沿用已有确认流程，未改纯文字入口、小程序或错题判定。未部署。

2026-12-13 · `FEAT-001-UI06-SETTINGS-EMPTY-01-LOCAL` · 用户已批准[Spec06](../../../specs/active/UI-20261212-FUTURE-REVIEW-NOTICE.md)与[设置空态Spec01](../../../specs/active/UI-20261213-SETTINGS-EMPTY.md)及各自固定设计。当前日程标题为「标题/数量 → 添加 → 最右折叠箭头」，标题和箭头调用原同一折叠handler，添加独立；今日无未来复习日期提示。设置无活跃档案改为紧凑建档卡和单一主按钮，家庭/提醒/风格左对齐成组，归档恢复与更多记录入口保留。715项前端通过，六主题双视口原生、预算与未运行项逐项见[当前证据](../../../specs/evidence/EVD-20261213-UI06-SETTINGS-EMPTY.md)。无接口、权限或Education接线变化；本轮冻结测试快照源码1,544,773 B超过1,500,000 B；后续记录页并行差异不属于这次715项验证，未上传/部署，两Spec继续active。

2026-12-13 · `FEAT-001-EDU-20261213-04` · [Education 后端联调](../../../specs/evidence/education-20261212/EDU-10/INTEGRATION-04.md)仅限本地，默认关闭。合成提案经家长确认后可按批查找本人的保存收据，同键重放不重复创建学习和复习。来源按实际题键分页，直接父题只可提供经核对的题干或图示，父题的作答、批注不属于小问。[逐题来源核对](../../../specs/evidence/education-20261212/EDU-03/EVD-03-SOURCES-08.md)要求每道题独立支持本题目标。仅有图片框、图示角色或模型自述，无法证明线段端点和几何关系，缺少明确依据的提案保留待核。教材或课程目录证据不完整时不能据此补录整册。[进度补录复评](../../../specs/evidence/education-20261212/REVIEW-EDU-06-IMPLEMENTATION-R2.md)确认原选择恢复、撤回后重新确认、选择范围证明和取消回执四项已修复。数学原文校验问题仍开放。真实整册、全量覆盖版本写入、单片 2,000 行容量、MySQL 双家长并发、宿主聚齐同版全批及取消后的历史提示均待验证。自动登记和恢复执行器未开启。[材料域复评](../../../specs/evidence/education-20261212/REVIEW-EDU-01-IMPLEMENTATION-R3.md)仅通过实施版 07，未证明跨重启恢复。[记录页及确认页](../../../specs/evidence/education-20261212/REVIEW-EDU-07-IMPLEMENTATION-R1.md)已接既有批次，[HOST-04](../../../specs/evidence/education-20261212/EDU-07/host-04/EVD.md)的[复评](../../../specs/evidence/education-20261212/REVIEW-EDU-07-IMPLEMENTATION-R2.md)确认预览退出、考点分页和上海日的原问题已修正。[HOST-05](../../../specs/evidence/education-20261212/EDU-07/host-05/EVD.md)已在本地按当前成员、批次和卡片隔离冲突信息，补录超时后先用原键核对收据，已读的结果逐行比对。这些修正待独立复评。原版题源和逐项权限仍有缺口。[只读成员隔离](../../../specs/evidence/education-20261212/EDU-04/EVD-07.md)已在草稿和聚合读取端复测。仅凭已知内容 ID 直接读取编辑副本的入口仍需修正，未开放新版能力。下述已交付版本及 UI05 不含这次增量。

2026-12-12 · `FEAT-001-STATE-20261212-UI-INTERACTION-05-LOCAL` · [Spec05 / Architecture02](../../../specs/active/UI-20261212-INTERACTION-SIMPLIFICATION.md)与[DREV05组合设计](../../design/frontend/prototypes/DREV-20261212-UI-INTERACTION-05/FRONTEND-SPEC.md)已由用户明确批准，本地验证完成，未上传或部署。记录详情sheet修正快照87项定向/邻域回归通过，见[记录证据](../../../specs/evidence/EVD-20261212-UI-INTERACTION-05-RECORDS.md)；后续明确拒收错误码见[独立后端44项定向证据](../../../specs/evidence/EVD-20261212-UI-INTERACTION-05-AUTO-DISABLED.md)。最终固定版本560前端、1954后端/194SKIP、708组六主题双视口原生呈现通过，独立第三轮APPROVE，见[整合证据](../../../specs/evidence/EVD-20261212-UI-INTERACTION-05.md)；真实系统/设备未验，不以切片通过替代。

新学习批次通过children合同冻结发生日的有效教材上下文，学期由确定性上海日期政策推导，当前册须有目录证据；原偏好值、旧批快照和旧客户端显式覆盖保留。目录选项来自独立的公开kebiao读取，不改变模型课标/章节开关、自动保存授权或家长确认规则。[后端本地证据](../../../specs/evidence/EVD-20261212-UI-INTERACTION-04-BACKEND.md)。新记录不再显示日期/时刻或本批教材：第一次有效录入取真实时刻并冻结原键/授权，同批未编辑重试跨日保持；历史时间与服务器created_at独立保留。

2026-12-12 · `FEAT-001-20261212-3456-01` · [本地后端证据](../../../specs/evidence/EVD-20261212-LEARNING-3456-01.md)，未交付。

[教材匹配](../../../specs/active/FEAT-001-TEXTBOOK-MCP-KNOWLEDGE.md)按已授权输入冻结教材和学年。只有实际课次与教学目标校验通过才显示教材出处。无覆盖时可按原材料提出 AI 建议，存疑项保留核对。首次新增必须由家长编辑确认，后续唯一等价的定义按当次授权复用。独立语法任务与词义分开。章节和 AI 补充均默认关闭。

[保留编辑](../../../specs/active/FEAT-001-KEEP-EDITED-DRAFT.md)由服务端保存独立的可编辑副本。保留不改变 AI 原稿、不写学习或复习。正式处理须核对当前版本，部分保存只清理已完成项。仍有待处理内容时，即使编辑被消费完也保留递增版本，旧取消无法清除新编辑。[错题 3B](../../../specs/active/FEAT-017-MISTAKE-REVIEW.md)按原题的真实已确认学习关联读取正常复习。三个增量均在本地后端；教材建议、保留编辑和独立3B列表/详情新增交互仍待各自设计批准。Spec05已批准的本批题目详情sheet及默认不勾选的另行学习确认不扩展这些范围。

2026-12-12 · `FEAT-001-20261212-MISTAKES-02` · 本地验证中，未上传。记录页可切学习内容和[错题](FEAT-017-mistake-notebook.md)。错题输入从学习历史、提交列表和待处理数隔离。只有另行确认学习才生成独立学习记录和复习任务，原报表仍按知识点展示。独立核对仅限启用后的错题录入，不能触发普通学习提交。

2026-12-12 · `FEAT-STATE-20261212-INTAKE-01` · [知识身份](../../../specs/active/FEAT-001-CANONICAL-KNOWLEDGE-INTAKE.md)、[记录](../../../specs/active/FEAT-001-AUTOMATIC-INTAKE-SAVE.md)、[今日复习](../../../specs/active/FEAT-001-FEAT-014-FOCUSED-REVIEW.md)已在本地接入，未部署、未上传。[验证与边界](../../../specs/evidence/EVD-20261212-INTAKE-01.md)

- 记录页按当前孩子读取学习提交能力。初始主要操作固定为“录入”，附近明确本批授权；具备能力且家长明确点击才提交自动保存授权，服务端默认关闭。缺少能力或旧客户端省略模式时沿用待确认草稿。照片、文字、语音保留，失败保留材料。结果未知的已发送批次，人工入口先以原材料、原键、原发生时间和授权恢复准确submission ID，再走原批人工接管，不依赖模型成功，也不用最新批次猜测。无法恢复时保留可编辑输入和具体错误、允许恢复重试，禁止另建。明确未发送请求的本地失败，或服务端409且精确code为`automatic_intake_disabled`的零接受拒收，才允许standalone人工录入；后者清除本批自动授权、换新请求键，原批时间保留，也可重试为待确认草稿。普通409、相同错误文案、超时与断网不解锁。原键已接受时服务端优先回放原ID，不返回零接受错误；指纹冲突仍是generic conflict。人工处理复用原结果/详情流程，家长确认后才建立正式学习。人工接管和后台任务只能有一方提交生效。

本批错题的待核、待补图和已存题详情均在记录页的pk-sheet/mask展示，44px关闭、可滚动正文、底部返回回执；底层不可交互且Tab隐藏。已存题仍只读取实际question/attempt的一条有界详情。另行学习确认打开时下层详情不渲染，取消或成功后恢复原详情和回执，不强制进入错题集或独立详情。
- 规范身份按家庭、孩子、科目及已登记结构复用。受控内容包括数的分合、相遇和追及关系、单字、部分已登记英语词义和句式。未核验的教材上下文不产生教材覆盖声明。未识别的对象和歧义留待选择或由家长明确补充家庭私有定义。同名异义能保留各自进度。单字认读、书写和听写按直接来源分别记录。单字模式下，无修饰的字串按原文拆分。带动作、类型或连接词的说明须完整匹配对象列表，无法分解的叙述留待核对。旧进度不批量重建。
- 按上海学习日、原文、材料摘要及教材快照判重。家长可明确另记一次。每批至多 400 个目标，每段最多 20 个。旧客户端重放新版提交时，服务端只处理原计划里未保存且可核对的目标，返回已存记录和余量。只有正式收据计入已保存。已提交片段进入学习历史，取消剩余不删除已有发生。一次学习沿用原有复习进度，不自动提交反馈。补充说明保留原记录与审计。
- 今日卡先显示知识点与实际考点，按需分页。无考点仍能反馈。题单、原图和已生成材料继续沿用原权限与日期。

2026-12-12 · `FEAT-STATE-20261212-TODAY-SCHEDULES-01` · 今日在复习和每日任务之间显示独立日程。今日持有 schedule-panel 并沿用原接口，旧日程链接经兼容页转入今日，查看其他日期保持今日复习、任务、学习和报表口径。活动按来源、ID 和发生日识别，过去可补记，未来只查看。接送只在日程中展示。[第 5 项 Spec](../../../specs/active/FEAT-001-TODAY-SCHEDULES.md) · [本地验证，未上传](../../../specs/evidence/EVD-20261212-TODAY-SCHEDULES-01.md)

2026-12-12 · `FEAT-STATE-20261212-NAVIGATION-6B` · 本地实现，未上传。[导航 Spec](../../../specs/active/FEAT-001-NAVIGATION-SIMPLIFICATION.md) · [执行记录](../../../specs/evidence/EVD-20261212-AI-MISTAKE-AND-NAV-01.md)。五项依次为今日、错题集、记录、报表、设置。记录页仅有学习内容和错题，切换前保护已有输入。从今日或报表发起新学习时回到学习内容，从错题集添加时进入错题模式。今日承接日程，原链接保留。旅行日记仍从设置的「更多记录」直达独立足迹页。竞赛入口暂缓。

工程维护修订 `FEAT-ENG-20261211-UNUSED-CODE-01` 已本地清理无消费者的旧计划投影、列表包装、provider依赖入口、异常和旧复习策略包装，并移除其专属旧测试及前端无绑定方法/孤立工具。现役计划、复习策略、页面路由、家长确认/反馈、六主题和业务数据保持；不包含已知页面反馈竞态等行为修复。本轮尚未部署或上传，当前源码已包含区别于旧交付包的本地清理增量，验证及未运行项见[Spec01](../../../specs/active/REFACTOR-20261211-UNUSED-CODE-CLEANUP.md)与[本地证据](../../../specs/evidence/EVD-20261211-UNUSED-CODE-CLEANUP.md)。下方业务与生产状态仍属原已交付范围。

今日安排数据修订 `FEAT-DATA-20261208-ADD-THREE-02` 已生产交付：保留原3条complete，新增语数英各1条pending，合计6项/30分钟、待复习15分钟。独立READ ONLY原服务复读3张要点卡/14道完整题目及保护摘要一致，重复执行不新增；不改反馈/进度或覆盖家长操作，无前端/API/Schema/运行时发布。Spec02 DONE/completed，过期Spec01零提交CANCELLED/rejected；HTTP/原生/真机/家长内容review待验。[交付证据](../../../specs/evidence/EVD-20261208-ADD-THREE-TODAY.md)

此前交付的业务修订 `FEAT-STATE-20261207-REUSE-DETAILS-02`：用户当时要求不修改前端，保留原材料卡片与题目页、旧接口及已有入口。卡片显示要点和考点名称，题目可展开答案/解析；不新增完整 rule/example 区域或报表逐条按钮。Spec01 未发布的前端及两 GET 已撤出，原编辑、确认、反馈和确定性排期保持。2026-12-07核验时客户端全部209文件与0.1.23上传清单逐SHA匹配，该次未上传/部署；这不是对上方12月11日本地清理后源码的包一致性声明。该次生产只读核验原服务能读取124份非空摘要及全部648题，覆盖354考点；已入库身份、日期/进度不改，118ready/6needs_confirmation、A01/B50不恢复，内容验收PARTIAL。HTTP/真机 NOT_RUN。[Spec02](../../../specs/completed/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS.md) · [证据](../../../specs/evidence/EVD-20261207-OLD-REVIEW-PATHS.md) · [数据库DONE](../../../specs/completed/FEAT-001-FEAT-014-CATALOG-REVIEW-DETAILS.md)

16:21的历史修订 `FEAT-STATE-20261207-REVIEW-TODAY-01` 当时将126份首检整体提前一天，分布于2026-12-07至2027-01-23；30分钟预算和后续反馈政策保持。当时真实微信今日3项/15分钟、题单3题；该采样不代表本次回填后的重新UI验收。原清旧重建删除旧学习、反馈、提交和学习媒体的事实不变，原8待核项不恢复。126和52/19/55是当时库存，现存数量以上方独立复读为准。[今日启动历史](../../../specs/completed/OPS-20261207-REVIEW-PLAN-START-TODAY.md) · [原清理历史](../../../specs/completed/OPS-20261207-CLEAN-REBUILD-LEARNING-CATALOG.md)

此前12:50的[保留历史刷新](../../../specs/completed/OPS-20261206-THREE-SUBJECT-CATALOG-REFRESH.md)是历史执行事实，其数据保留决定已被本次用户批准的清理重建取代。

2026-12-07 10:43 核验，048 正常且承载 100% 普通流量。前端 0.1.21 已于 11 月 16 日确认为体验版。[发布状态](../../deploy/README.md)

本地 staged-20 固定评测最终 40/40，6 份含学习内容的复杂页均首轮出稿。普通跨日 6→7 已复用旧进度；同批 6 和 7 写成描述式副标题时，旧 6 仍可能另生一份复习。线上 99% 和这个确认场景尚未验收。[实测边界](../../../specs/evidence/EVD-20261130-KG-MATH-01.md)

修订 `FEAT-STATE-20261130-KG-MATH-02` 对复杂材料中被分别点名的知识目标做一次批量纠正，逐组核对候选和证据再审查整页。共用证据的目标一起处理。学习“数的分与合：7的分解与组成”等主副标题时，确认服务也能继承旧分合进度。两个修订已随 045 灰度交付，真实微信定向检查待验。[复杂材料修订](../../../specs/completed/BUG-20261130-COMPLEX-PHOTO-GENERATION.md) · [045 发布记录](../../deploy/releases/20261130-knowledge-generation-backend.md)

修订 `FEAT-STATE-20261130-KG-MATH-01` 让分析只纠正复核指出的内容，服务端保留其他证据与知识点并再次核对整份草稿。开启题库时，生成与复核使用相同的命名约定。若局部纠正标题超过 120 字，既有重试允许引用当前可编辑目标的原名，系统逐项检查科目和来源。数学里，孩子先后学习「6 的分解」和「7 的分解」时，确认后共用「数的分与合」的一份复习进度，各自保存学习范围。独立加减法和位值分解使用各自的目标。若已有多份活动进度，确认须明确选择原有目标。[修复 Spec](../../../specs/completed/BUG-20261130-KNOWLEDGE-GENERATION-AND-MATH-REVIEW.md)

当前呈现修订 `FEAT-STATE-20261108-CHILD-SWITCH-01` 将五个主 Tab 已有的孩子切换移到标题右侧。原始风格的日程和报表使用右下角背景装饰。各页继续按既有档案范围、选择和保存保护处理切换。该增量随 0.1.20 开发版上传。[DESIGN-005 Spec01](../../../specs/completed/DESIGN-005-CHILD-SWITCH-HEADER.md)

已交付呈现修订 `FEAT-STATE-20261107-THEMES-03` 实施获批的六主题统一页头。带横幅的主 Tab 使用自然比例的无框插画，子页让标题先排版，缺图态回到主题底色。主题偏好延续，旧记录类型切换在 6A 移除。[DESIGN-004 Spec01](../../../specs/completed/DESIGN-004-HEADER-BLEND.md) · [0.1.19 发布记录](../../deploy/releases/20261108-client-0.1.19-upload.md)

2026-11-07 呈现修订 `FEAT-STATE-20261107-THEMES-02`：获批[DESIGN-003 Spec01 / DREV09](../../../specs/completed/DESIGN-003-THEME-VISUAL-REFINEMENT.md)调整报表标题、记录完整比例头图、上传装饰和卡片/反馈边界。六主题入口和本机偏好遵循下方Spec08，学习/旅行类型、上传照片、表单、家长确认及复习规则不变。该修订随 0.1.19 开发上传。430×932 补齐 30 组照片入口及异常状态，完整状态和设备待验。[版本证据](../../../specs/evidence/client-release-20261108/README.md)

呈现修订 `FEAT-STATE-20261106-THEMES-01`：用户“好的 按照以上方案落地”批准[DESIGN-002 Spec08 / Architecture01](../../../specs/completed/DESIGN-002-GLOBAL-UI-CONSISTENCY.md)与DREV08（DREV06视觉方向保持）。17路由及共享组件已接入原始、成长花园、星际探索、深海夜色、海洋、科技六种风格。设置底部列表“提醒设置”之后、“关于知芽”之前进入选择面板，选择暂存、应用才切换、关闭取消；只保存本机版本化主题ID，全孩子共享，读取失败回原始，写失败保留会话并提示未记住。主题切换只更新呈现，不重启页面、不调用业务API或重置草稿。未知自建科目/活动直接使用主题固定默认glyph，无逐科目AI生成或联网等待。单一registry管理token/材质/字体/插画/默认图标，单套业务逻辑显式组合生命周期。六主题随 0.1.19 开发上传。完整原生状态矩阵、真机及独立 Review 待验。[版本证据](../../../specs/evidence/client-release-20261108/README.md)

2026-11-06 前次交付修订 `FEAT-RELEASE-20261106-040-0.1.18-01`：[发布报告](../../deploy/releases/20261106-fullstack-040-client-0.1.18.md)绑定冻结160/168份源及manifest SHA。040 normal/100%、Schema0027，客户端0.1.18官方上传1,200,417字节并bump；尚未设体验版、提审或正式发布。生产升级0025→0027、严格Schema/17触发器/投影/实际CRUD与微信七路读取通过。93组原生状态节点/PNG保持；320/390确认框CUA视觉和取消已补，430原证据保持。工作日两处实际HTTP保存/回填、摘要及来源跳转经原生AX观察PASS；合成SQLite及私有三文件配置例外独立记录，设备/可访问性仍NOT_RUN。固定40 v2唯一完整单轮40/40、三科各15/15、零empty/pending/formal，原v1 37/40 FAIL及历史43/45保持；家长内容PENDING，不能称线上成功率100%。对应11份Spec开发DONE归档，旧10/13发布尝试仍BLOCKED；备份保留数量尚待管理员核对。

当前辅助验收revision `FEAT-STATE-20261106-SYSTEM-ONE-15`：[Spec06 / Architecture06](../../../specs/completed/BUG-036-SYSTEM-ONE-ACCEPTANCE.md)获用户明确批准并本地实现。启闭均使用原13/16 Pro生成、审查、历史检索/等价核验及100历史项上限；Lite仅在有效产物形成后提供来源、学科、范围、粒度、复习方式及完整性核对意见。同条目意见合并到既有uncertainties，未报问题也必须家长确认；所有验收结果均不修改学习条目/证据/关联，不自动重生成，不创建正式学习或复习事实。超时、错误、超容量和预算不足保留原产物并提示人工核对。现有人工录入和旧草稿确认保持。
040的`PUSH_KIDS_SYSTEM_ONE_ENABLED`沿默认true且仅代表辅助验收；平台既有秘密配置保持。一次验收总计≤5秒、≤2外呼/256问题，每片≤128问题/96KiB文字/9图、响应流≤64KiB，和Pro共享2请求槽；不得挤占租约30秒写回预留。Worker在事务外执行外部调用，写回时重核family/child删除冻结、lease/attempt及提交状态；归档按FEAT-005继续允许已有任务完成。共享match uncertain缓存修复保留。新验收元数据只存服务端草稿JSON且不进入公开确认字段。真实同期成功率、旧产物保持、内容待家长review和实际检查见[本轮EVD](../../../specs/evidence/EVD-20261105-BUG036-SYSTEMONE06.md)。已由040匹配交付，Spec DONE/completed，家长验收独立保留。
被替代的Spec05分类/最近40池/关系判定/硬验收纠正路由已清退；原36/40、关系召回85%、新37/45对旧43/45及3份命名内容FAIL保留在[历史EVD](../../../specs/evidence/EVD-20261105-BUG036-SYSTEMONE05.md)，不冒充本次成功率。0027迁移链及旧server-owned覆盖快照兼容保留；只读计数仅证明评估家庭0份此类草稿，未证明全库清零。兼容Owner为agent_processing/learning维护者，2026-11-12复查，须全租户有效旧草稿清零证据及兼容回归后移除；不据此改变原覆盖确认含义。

Spec06当前15份真实材料×3轮×启闭的90次只读对照：开启首轮/最终43/45＝95.6%，同期关闭42/45＝93.3%；43有效产物均保留、0因验收丢弃，28未报问题/15建议核对。开启总耗时p50/p95=23.107/84.793秒，验收自身0.833/1.714秒；不是线上队列延迟或独立45材料。实际58份既有产物/回归验收全部保持事实；known命名定位0/3仍漏检，合成二分类11/12有1误报。家长内容PENDING，不称28无疑点为合格。当前988 Python通过/56条件skip、隔离MySQL12、前端359及静态/独立Review通过；SDK运输测试早期deadline失败保留，设备及线上生成效果未验；040真实微信读取smoke另见当前发布记录。

当前工作日revision `FEAT-STATE-20261106-WORKDAY-COPY-04`：[Spec02/Architecture02](../../../specs/completed/FEAT-001-CHINA-WORKDAY-SCHEDULES.md)和DREV02实现的三模式与离线日期政策保持：设置“指定星期/工作日/时间不固定”，日程“不重复/每周/工作日”；false兼容旧星期规则，true统一起止时间，法定放假跳过、周末调休照常，日程起始日期为含首日下界。日程/今日/建议/冲突/提醒仍共用activities，不改记忆曲线、出行、逐日草稿、失败恢复或只读权限。用户随后批准[备注减法Spec01 / DREV03](../../../specs/completed/FEAT-001-WORKDAY-COPY-CLEANUP.md)，已删除两处编辑表单的法定规则和覆盖年份备注；真实缺覆盖只在日程结果或今日活动分区显示一次“工作日安排待更新”，保留其他已知内容且不宣称可靠空日。通用文案正文已同步；数据自动获取仅[研究](../../research/china-workday/20261105-automatic-updates.md)，没有配置任务。当前呈现证据见[本轮EVD](../../../specs/evidence/EVD-20261105-WORKDAY-COPY-01.md)；[原后端及迁移证据](../../quality/evidence/china-workday-20261105/README.md)仍绑定Spec02，不冒充本次前端验证。0026/0027已落生产，040/0.1.18覆盖两个工作日增量，均DONE/completed；原生实际保存/回填/摘要/来源跳转通过，设备和真实提醒仍待验。

2026-11-05本地知识生成revision `FEAT-STATE-20261105-KNOWLEDGE-SUCCESS-12`：用户明确批准[成功率Spec04 / Architecture04 / Prompt06](../../../specs/completed/BUG-036-FIXED40-SUCCESS-REPAIR.md)，实现为`staged-20261101-13` / `child-aware-history-agent-20261101-16`。明示的核心技能不要求补造练习实例；识字/词表等对象学习仍须具体对象。单份可读材料needs_context不再在构组处整单早退，而将未解来源交给原merge/review核验；审查后无目标为不可自动重试的`coverage / review / empty_proposal`。原证据、历史等价、局部纠正、缓存02和资源预算保持。
本轮固定40和固定18条近期真实提交独立验收，真实材料完整15条、3条已取消提交原图404；首轮/最终产出与家长内容review分别记录于[本轮EVD](../../../specs/evidence/EVD-20261105-BUG036-SUCCESS04.md)。本增量已由040交付，Spec DONE/completed；内容验收仍PENDING。12/15旧40的33/40 FAIL及历史真实30+3内容FAIL保持原结论，不被本轮结果覆盖。

历史10/13候选灰度发布：[OPS发布Spec01](../../../specs/active/OPS-20261101-BUG036-CACHE02-DEPLOYMENT.md)已明确批准，
冻结候选的40例实际34/40＝85%、三科均未到90%，发布门禁FAIL，现BLOCKED/active。
获批工具维护、全库静态/前端349/运行Schema等检查通过，但不抵消质量失败；该旧候选未创建GRAY；当前040由独立全栈OPS交付，不能冒称旧候选部署。
[停止记录](../../deploy/releases/20261101-knowledge-cache-gray-blocked.md)保留全部case和恢复条件。活动内容Spec03 12/15独立，不混入该10/13候选；不记已部署。

2026-11-01知识生成历史基线revision `FEAT-STATE-20261101-KNOWLEDGE-CONTENT-11`：[BUG-036内容Spec03 / Architecture03 / Prompt05](../../../specs/completed/BUG-036-SOURCE-GROUNDED-CONTENT-REPAIR.md)获“批准 BUG-036 内容 Spec03（含 Architecture03、Prompt05）”并本地实施`staged-20261101-12` / `child-aware-history-agent-20261101-15`。merge/correction/两次review收到原图、原文字和完整提案；正式evidence目录、最终置信度和逐素材source_checks经验证后用于历史核验及公开装配。提取只作线索；合法科目误读、空候选可在完整原来源核验中纠正。item来源以正式证据为准，不让已纠正的旧候选来源扩大素材局部纠正范围；q仅改摘要/核对文案，i/o限定目标，无关目标/e编号/内容保持。64KiB合并DTO、512KiB文本和9图上传上限保持，Provider有界读取并在HTTPX运输边界记录请求body字节数。缓存02终态、明确retry/事务、公开API和排期不变。[12验收EVD](../../../specs/evidence/EVD-20261101-BUG036-CONTENT03-ACCEPTANCE.md)保留两项独立审查修复、第二轮0新确认问题、166专项/896全量PASS及52条件skip。固定原30为20产出/10内容PASS/9严格PASS＋1正确缺材料拒绝，原六PASS回退3份；补充0/3严格PASS、边界7/10，内容验收FAIL。资源与51/61表指纹审计PARTIAL，10表变化归因未证；历史11/14的163/893及旧内容FAIL不改标。该轮评测时未交付；合同已由040继承交付，Spec DONE/completed，原FAIL不重标。

2026-11-01缓存验收原17:21报告revision `ACCEPTANCE-20261101-BUG036-CACHE02-01`保留本地机制PASS、云039不覆盖10/13及当时9源SHA一致。最新[最终报告](../../quality/evidence/BUG036-CACHE02-FINAL-ACCEPTANCE-20261101.md)增加批准后40例发布门禁34/40FAIL、工具/静态修复通过及灰度未创建；活动源已由独立内容03更新，旧9源只绑定冻结10/13候选。当时缓存/父Spec仍VERIFYING；当前继承实现已由040交付并DONE，旧候选OPS仍BLOCKED，未手动重置生产缓存，原内容失败不重标。

2026-11-01知识缓存基线revision `FEAT-STATE-20261101-KNOWLEDGE-CACHE-08`：[BUG-036 Spec02 / Architecture02](../../../specs/completed/BUG-036-CHECKPOINT-RETRY-STRATEGY.md)当轮实现为`staged-20261101-10` / `child-aware-history-agent-20261031-13`，其恢复政策由当前13/16继续保持。首审否决可恢复并进入唯一纠正；最终复审否决或历史reuse不确定不读写可复用缓存，立即终态失败。Worker通过scope/lease检查后同失败事务清语义阶段；家长明确retry按family→child→job→submission锁顺序重查failed，只删本提交merge/correction/review/match/reuse，保留有效提取/group，原Job重置次数并排队；回滚一同恢复。当轮116项专项、全量857PASS/52条件skip及独占utf8mb4 MySQL5.7迁移/Schema/8项通过见[缓存EVD](../../../specs/evidence/EVD-20261101-BUG036-CACHE02.md)，不能重标为12/15结果。公开DTO、家长确认、排期、18键/33调用及TTL预算保持，当前已由040继承交付；未手动修改生产缓存。[原三份六图09/13复测](../../../output/BUG036-20261101-FAILED3-RETEST.md)的2产出/1内容PASS/1FAIL/1NO_OUTPUT、61表一致仍是历史内容证据；本轮12/15补充3为2产出/1内容PASS/0严格PASS，分别记录。

2026-11-01旅行交付revision `FEAT-RELEASE-20261101-0.1.17-UPLOAD-01`：用户确认039照片回看/前后分页与双账号非owner门禁PASS_OPERATOR_CONFIRMED后，168份冻结客户端0.1.17于16:15:08官方上传成功，包体1,191,019字节，基准已bump0.1.17。039 normal/100%/1、微信健康200与三尺寸双宿主42组原生/局部动作证据分别保持；三项旅行Spec开发DONE/completed。设备/内容缺项及体验/审核/正式发布NOT_RUN独立保留；BUG-036/037并行增量不在此包。[本轮上传记录](../../deploy/releases/20261101-client-0.1.17-upload.md)为当前状态。

2026-11-01编辑计划本地revision `FEAT-STATE-20261101-REPORT-FOOTER-TIPS-03-NATIVE`：
[BUG-037 Spec01/DREV01](../../../specs/completed/BUG-037-REPORT-FOOTER-TIPS.md)已获“批准 Spec01 + DREV01”并实现。
独立页/报表内嵌共享Flex分页，左右按钮等宽、页码64px居中、两侧8px；
删除和预算提示使用专用view/text，16px水平/12px垂直内边距、14px左对齐文字。
替代当前编辑计划三列Grid与局部通用notice覆盖；筛选、动作、API、权限和五Tab合同保持。
349项/静态和原430双宿主16组方法/状态/尾部检查PASS；
齐套03包含320/390/430双宿主144组PNG/节点、解码/SHA PASS；实际触摸/设备/大字/读屏待补。
本Spec168份冻结生产源＋两份批准替换的官方preview成功1,192,127字节；
旧无线真机码未扫码；本页脚增量现已随0.1.18上传，Spec DONE/completed，设备/内容验收仍待补。
[齐套03证据](../../quality/evidence/REPORT-FOOTER-TIPS-NATIVE-COMPLETE-20261101.md)独立记录设备/模拟器和preview/upload阶段。

2026-10-31知识点内容验证基线：获批[BUG-036 Spec01、Architecture01、Prompt04](../../../specs/completed/BUG-036-KNOWLEDGE-GENERATION-FINAL-PROPOSAL.md)的该轮生成revision为`staged-20261031-09` / `child-aware-history-agent-20261031-13`。完整候选/省略账本、同编号纠正、拿槽后执行预算、局部结构恢复与实际历史名/范围/技能核验保持；09明确教材教学证据、完整辨读对象、独立读写范围及审查去重，不改DTO/调用/缓存预算。该轮832项后端通过、46条件skip，独立增量审查无新增确认缺陷。[同30源/68原图报告](../../../dist/knowledge-generation-evaluation-20261031-prompt04/session-evaluation/evaluation-30.md)：26产出、C1–C6内容12通过、含输出合同完整10通过；原13无输出12恢复，原PASS18/25仍回退。两个质量拒绝、一个提取超时、一个材料不足保留，六个holdout5通过/1失败，内容验收FAIL。该回放零DB/业务POST/草稿/Job/cache/上传；08当前会话61表一致，09为60/61，通知投递38→37的并发变化来源未证明，不写全表不变PASS。源码、测试、审查与清理分别见[09EVD](../../../specs/evidence/EVD-20261031-BUG036-PROMPT09.md)；早期07/08报告保留原结果，exact-expiry分类仍PARTIAL。该轮评测时未部署；继承实现现已由040交付，父Spec DONE/completed，历史失败保持。

2026-10-31此前已交付范围：`SPEC-20261031-KNOWLEDGE-POINT-PROMPT-02/03`的`staged-20261031-06` / `child-aware-history-agent-20261031-10`由不可变灰度后端038交付并达到normal；Schema0025不变。前轮只读控制平面曾确认038 normal/100%、PUBLIC关闭；当前BUG-036未重查或执行发布/定向业务smoke，100%历史观测不追认旧smoke。此前历史文字3/4结果与793pass/46skip保留原范围。此前存量清理的243条Knowledge、243 Occurrence、112 LearningRecord、455 ReviewFeedback为当次快照，15条改名/30条替代及9条待材料保留当次结果；当前回放只读盘点259 Knowledge/259 Occurrence/115 LearningRecord/462 ReviewFeedback，前后一致，不将历史计数作为当前规模或本轮修复证据。[历史生成证据](../../quality/evidence/KNOWLEDGE-POINT-PROMPT-03-20261031.md)、[历史清理证据](../../quality/evidence/HISTORICAL-KNOWLEDGE-CLEANUP-20261031.md)、[038发布记录](../../deploy/releases/20261031-knowledge-prompt-backend.md)。

2026-10-26开发归档（历史；旅行三项2026-11-01交付见本页当前正文）：已交付037后端/0.1.16客户端所覆盖的需求按用户批准规则标记开发DONE，验收缺项独立保留；后续BUG-035和旅行导入精简尚未交付，继续active。当前归档和待验入口见[Spec状态清单](../../../specs/STATUS.md)，依据为[治理Spec](../../../specs/completed/GOV-002-CLOUD-DELIVERY-DEVELOPMENT-COMPLETION.md)。本轮不改产品合同、测试结论、设计或发布阶段。

2026-10-25交付revision CLIENT-0.1.16-UPLOAD-01：已实现客户端随0.1.16开发上传（1178991字节），用户已确认旅行照片双账号隔离；未体验/审核/正式发布。产品、真机和可访问性未完成项仍开放。[发布记录](../../deploy/releases/20261025-latest-client-upload.md)。

2026-10-24旅行控件增量：[BUG-034 Spec01/Architecture01](../../../specs/completed/BUG-034-FOOTPRINTS-CONTROLS-TIMELINE.md)及DREV01获用户批准并本地实现。旅行组件/独立Page复用学习btn/seg胶囊，时间线保留日期倒序/分页并展示确认时刻，manual不造图；学习表单/入口及回放合同不改。335项及320/390/430各18原生态共54组、390实际点击通过，2026-10-25补齐430，设备/用户验收开放；[本轮证据](../../quality/evidence/footprints-timeline-20261024/README.md)，实施时未上传；现已随0.1.16开发上传，未体验/审核/正式发布。

2026-10-24发布回归：历史MySQL测试隔离及CRUD readiness两项Spec获批并验证，生产迁移保护/领域行为不改。应用不查无权限的trigger元数据，发布账号仍严格检查；后端780、相关MySQL26、原前端332及冻结02/容器门禁通过。生产Schema0025，037 normal/100%/1（用户人工接管）、035 0%，036失败保留。真实本地客户端20项GET均200，包含新年级/建议读取；真实业务写入和设备/内容验收待用户测试。035不能在0025重启。[本轮证据](../../quality/evidence/latest-backend-release-20261024/README.md)保留历史失败和各阶段。

- 2026-10-24旅行界面减法：用户明确批准足迹精简Spec01/DREV01，记录Tab旅行组件及原足迹页共享实现去掉重复身份标题、收起次要操作、设置只留开关和保存。最终331项前端、三尺寸27态原生及430实际菜单操作通过，CR-001在已批准迟到保护范围修复；UI文案要求已并入工程规范。原学习入口/表单及确认合同不变；[当前证据](../../quality/evidence/footprints-minimal-20261024/README.md)区分本地原生与真机待验，实施时未上传；现已随0.1.16开发上传，未体验/审核/正式发布。

- 2026-10-24年级确认本地增量：五Tab新增共享宿主，已有弹层/上传/未保存输入时等待，包含报表筛选表单；学习、复习和AI消费者仍只读取正式grade。年度建议确认只写children，不创建学习记录、Review或Todo；[FEAT-013证据](../../quality/evidence/ANNUAL-GRADE-IMPLEMENTATION-20261024.md)含零副作用、原API/启动/看板回归、三尺寸呈现及独立评审PASS。后端037/0025已部署且候选读取通过；客户端已随0.1.16开发上传，原生端到端、设备与可访问性验收待补。

- 2026-10-24今日增量：两份Spec04、Architecture02/03与`DREV-20261024-TODAY-LEARNING-01`已获用户「批准，按此实现」。空白日先处理自然到期；没有到期才从符合3日/80%/2日条件的已复习知识中提前少量安排，≤10分钟且不超孩子预算，原日期不变。只有初始`provisional_empty`可因正式库存代次变化重判，处理过的计划和旧计划不补排。另见[FEAT-004](FEAT-004-daily-learning-suggestions.md)的两完整自然日无新增建议→家长批准待学→实际确认入档。两开关仍关闭；0023/0024随0025落生产库，代码在037 normal/100%中、读取smoke通过；前端已随0.1.16开发上传、两能力仍未启用，开发DONE，完整验收仍待补；[实现证据](../../quality/evidence/TODAY-LEARNING-IMPLEMENTATION-20261024.md)与本轮发布阶段分开。

- 2026-10-24历史记录入口（已由 6A 替换）：用户批准`BUG-SPEC-20261024-RECORD-ENTRY-05 / DREV-20261024-RECORD-ENTRY-01`后，记录标题改为顶部两项下拉，右侧复用纸色孩子chip；类型菜单保留Tab，旅行照片/编辑面板仍隐藏Tab。普通Tab记住类型，未提交学习表单/幂等键/滚动保留；今日与报表明确学习入口经原离开保护切回学习，修复旧确认跨代结束未续接新学习意图的问题。旅行默认全部已确认足迹，删除日期筛选；列表按最多100条窗口续看，导入是内容下方48px普通按钮，权限/同意/人工/确认合同保持。替代10-23入口的对应外观与筛选描述，详见[本轮验证边界](../../quality/evidence/record-entry-20261024/README.md)。本增量实施时未上传；现已随0.1.16开发上传，未体验/审核/正式发布，真机验收待补。

- 2026-10-20本地前后端增量：`SPEC-20261020-AUTO-SUPERSEDED-REVIEW-02`与`DREV-20261020-SUPERSEDED-REVIEW-01`已批准并实现；AI在原学习确认后自动应用单项完整覆盖，旧词条永久停止自动排期，历史不合并、不删除、不伪造。存量任务使用持久游标及租约；既有人工预约保留一次。独立页及报表内嵌默认「参与复习」，支持「已替代」筛选、承接关系与原学习记录，菜单仅删除。自动化通过，已随037/0.1.16交付并开发DONE，完整原生/真机验收待补。见[实现与验收边界](../../quality/evidence/AUTO-SUPERSEDED-REVIEW-20261020.md)。

- 2026-10-17本地复习完成协作：已批准并实现`SPEC-20261017-NOTIFICATION-AUTO-RENEWAL-01`。仅可信本人成功的手动complete在原反馈事务内新增去重完成游标；今日点击同步尝试已准备好的本人授权，首次说明须显式开启。复习结果、科目顺序和日期政策不变，每日任务不触发。真机及独立评审待补，已随037/0.1.16交付。当前能力见[FEAT-011](FEAT-011-notification-auto-renewal.md)和[实现证据](../../quality/evidence/NOTIFICATION-AUTO-RENEWAL-IMPLEMENTATION-20261017.md)；开发交付不代表完整验收或正式发布。

- 2026-10-17通知受控验收：已批准`OPS-SPEC-20261017-NOTIFICATION-SINGLE-EVENT-SMOKE-05`及家庭接收范围；经既有API创建1条临时非重复日程0F58（201），原通知调度使当前账号投递sent/ok（18:49:19 CST），随后仅停用该日程（204）并确认当日日程中匹配数0。用户随后明确确认微信“已收到”（call_5b80efd7f9504c4ca286e2df7e031c75），补齐该账号本次实际收件证据。未改日程/学习/复习合同、代码或发布状态；不代验其他成员。见[证据](../../quality/evidence/NOTIFICATION-HTTP-DIAGNOSIS-20261017.md)。

- 2026-10-16复习科目保序修复：`BUG-SPEC-20261016-REVIEW-SUBJECT-ORDER-01`已批准并实现，反馈后仍按原计划各科最早ordinal展示；全组无待复习项才移除空组。后端518 passed/19 skipped、前端244 passed，补充MySQL18项及冻结容器检查通过。当次历史阶段为031 normal/0%、030 100%，当次定向smoke与全量人工门禁未留验收证据；2026-10-24只读复核当前031 normal/100%，不据此补写当次smoke PASS。见[历史发布](../../deploy/releases/20261016-review-subject-order-backend.md)、[验证证据](../../quality/evidence/REVIEW-SUBJECT-ORDER-20261016.md)及[当前部署准备](../../deploy/releases/20261023-fullstack-test-deployment.md)。

- 2026-10-15学科管理本地增量：SPEC-20261014-SUBJECT-MANAGEMENT-01 / DREV-20261014-SUBJECT-MANAGEMENT-01已批准并实现。学科行统一箭头进入管理面板，移出位于面板底部；基础三科与可移出自定义科目均二次确认，已有学习记录保留。未加入基础科目仍可加入，其他科目沿用 canRemove 限制；只读无写入口，失败留面板重试，切孩子/离页丢弃迟到回调。取代原学科行尾直接加入/移出入口，已随0.1.16开发上传。验收与未执行项见 [本轮证据](../../quality/evidence/SUBJECT-MANAGEMENT-20261015.md)，Spec开发DONE并归档，验收待补。

- 2026-10-15历史按钮与分页增量：SPEC-20261014-ACTION-PAGER-CONSISTENCY-02 / DREV-20261014-ACTION-PAGER-CONSISTENCY-02当时实现每日任务无阴影胶囊、编辑计划三列Grid及科目两列/显式禁用。每日任务范围继续有效；编辑计划分页当前由上方BUG-037/DREV-20261101-REPORT-FOOTER-TIPS-01的本地Flex接管。原243项/430宽11态部分原生证据与当时缺项保持历史结果；旧增量随0.1.16开发上传，Spec DONE/completed，未体验/审核/正式发布，不覆盖BUG-037。详见docs/quality/evidence/ACTION-PAGER-CONSISTENCY-20261015.md。

- 2026-10-13设置最新增量：SPEC-20261013-SETTINGS-CONSISTENCY-01 / DREV-20261013-SETTINGS-CONSISTENCY-01批准并实现；在学科目改活动同款单列行，保留原加入/移出限制。每日任务同款行、独立背景及候选/编辑半屏。239项测试、静态及430原生八态通过；源码5837d59随0.1.15开发上传成功（1027271字节），未体验/提审/正式发布；320/390原生、完整截图、真机待验收。详见docs/quality/evidence/SETTINGS-CONSISTENCY-20261013.md，任务开发DONE，验收待补。

- Design governance revision: `DOC-SPEC-20261013-02-01`；[门禁同步记录](../../../specs/completed/DOC-002-MARKDOWN-STATE-RECONCILIATION.md)，仅修订设计证据政策，不改变实现/发布状态。

- Local report panel refinement: `SPEC-20261013-REPORT-PANELS-01 / DREV-20261013-REPORT-PANELS-01` 已获用户批准并本地实现。历史和编辑计划统一展开容器，明确展开/收起及调整入口；查询与计划策略不变，外层背景由统一卡片样式负责。236项前端测试、三视口36态原生数字几何及静态校验通过；已随0.1.14开发上传，完整截图、字体放大与真机验收待补。证据：`docs/quality/evidence/REPORT-PANELS-20261013.md`。

- Status: `CURRENT`
- 11 月 16 日由 042 承载线上流量，生产 Schema 为 0030、PUBLIC 关闭，真实微信七项读取通过。题库开关关闭，产品负责人确认 0.1.21 已设为体验版。旧版复习与历史展示通过兼容回放，真机及微信审核和正式发布状态待核验。[当前发布记录](../../deploy/releases/20261116-client-0.1.21-upload.md)
- Local complete card backgrounds: SPEC-20261013-CARD-BACKGROUNDS-01已按用户明确指令本地实现，设置三块插画、每日任务同款卡片与新位置、报表背景均已接入；238测试和CLI预览通过，已随0.1.14开发上传，原生/真机/用户验收待补。证据docs/quality/evidence/CARD-BACKGROUNDS-20261013.md，未设体验版/正式版。
- Local illustrations: `SPEC-20261013-RECORD-CALENDAR-ILLUSTRATIONS-01 / DREV-20261013-RECORD-CALENDAR-ILLUSTRATIONS-01` 已获用户批准并本地实现；记录/日程使用不同纸艺插画，原业务不变。233项前端测试及静态校验通过；原生三视口、真机及预览包预算保留原待验事实；对应插画已随0.1.16开发上传。证据：`docs/quality/evidence/RECORD-CALENDAR-ILLUSTRATIONS-20261013.md`。
- Local daily tasks: `SPEC-20261012-DAILY-TASKS-01 / DREV-20261012-DAILY-TASKS-01` 已获用户批准并实现前后端。
  设置可配置孩子的每日任务和分钟，今日在日程后完成/撤销。当前 UI05 将复习、日程、每日任务统一为各自独立的折叠区，移除今日学习摘要；原默认展开政策与用户手动覆盖规则见 FEAT-010 及 UI-001。这里不再使用旧版学习摘要或日程常驻呈现。
  具体当前事实见 `FEAT-010-daily-tasks.md`；本地验证记录 `docs/quality/evidence/DAILY-TASKS-20261012.md`，生产0019/030及读取smoke见`docs/deploy/releases/20261013-fullstack-diff.md`。隔离MySQL验证通过，完整原生/真机及生产写路径验收待补。
- Release gate policy: `SPEC-20261011-RISK-BASED-RELEASE-GATES-01` 已获用户批准；不涉及身份/权限/图片归属的前端发布不重复执行双账号隔离与 owner 验收，须记录影响判定并验证本次主路径及目标后端兼容性。首次公开生产发布仍需确认既有安全基线有效；历史验收结论不因门禁变化而改写。
- Local report disclosures: `SPEC-20261011-REPORT-DISCLOSURES-01 / DREV-20261011-REPORT-DISCLOSURES-01` 已获用户2026-10-11批准并在本地实现。
  报表「科目学习记录」与「课外活动投入」之间依次加入默认收起的「历史记录」「编辑计划」；两区独立展开，复用原有界历史及复习条目行为。记录页保留新增表单和待处理入口，完整历史移到报表；今日待处理和报表科目行均可带意图打开报表历史。三视口四状态原生数字几何及自动化检查已通过；`0.1.13` 开发版本已上传，iOS/Android 真机尚未验收，未设体验版/正式版。证据：`docs/quality/evidence/REPORT-DISCLOSURES-20261011.md`、`docs/deploy/releases/20261011-report-disclosures-frontend.md`。
- Local review-inventory redesign: `SPEC-20261010-REVIEW-INVENTORY-REDESIGN-01 / DREV-20261010-REVIEW-INVENTORY-02` 已获用户2026-10-10批准并在本地小程序实现。
  复习条目页移除重复内容标题，时间为双日单层筛选，科目/次数为当前值下拉；时间/次数仍按当前有界页科目折叠，单科改为直接清单，逐行完整显示次数、最近反馈、日期与今日状态。科目翻页不自动改变当前选择，原排期/删除接口及权限不变。
  前端216项、静态与三视口10组原生几何通过；该客户端实现随 `0.1.13` 开发版本上传，iOS/Android真机及风险状态补充证据待验收，未设体验版/正式版。证据：`docs/quality/evidence/REVIEW-INVENTORY-REDESIGN-20261010.md`。
- Local settings activity ordering: `SPEC-20261010-ACTIVITY-WEEKDAY-ORDER-02` 已获用户批准并实现。
  设置页课外活动按首时段星期（周一至周日）、开始时间升序；无有效星期/时段排最后，同键保序。
  原UI、其他列表、API与排期不变；前端213项及静态检查通过，该排序随 `0.1.13` 开发版本上传，原生三视口待验收，未设体验版/正式版。
  证据：`docs/quality/evidence/ACTIVITY-WEEKDAY-ORDER-20261010.md`。
- Historical review-inventory presentation superseded locally by the 2026-10-10 redesign: `SPEC-20261007-REVIEW-GROUP-CARDS-05` 曾获用户批准并在本地实现。
  复习条目目录按当前有界页的科目分组、可折叠；条目“…”菜单沿用既有调整/删除接口，筛选仍使用服务端原有日期、科目、精确次数条件。
  本修订只改变客户端呈现及交互，不改变复习计数、排期或反馈语义。三视口原生数字几何和前端测试已通过；原设计快照和真机缺项仍保留；旧分组版曾随中间客户端交付，当前呈现由后续获批重设计接管。
- Local fair-review implementation: `SPEC-20261007-FAIR-REVIEW-01` 已批准并实现科目覆盖、首次/再次机会和实际计划日等待优先。
  预约优先、真实反馈计数与当日快照保持原合同；日期与安排状态分开。补充修订02已批准并实现事务性索引投影，
  最终5万条MySQL查询最大163ms；独立审查未发现剩余代码阻断项。旧业务兼容包已验证0014/0018启动校验。
  026属于历史过渡灰度记录；相关迁移及策略实现现已由037交付，完整原生/业务验收仍待完成。
  证据见`docs/quality/evidence/FAIR-REVIEW-PROJECTION-20261007.md`。
- Local analysis change under verification: `BUG-SPEC-20261006-STAGED-ANALYSIS-01` — default provider
  changed to bounded per-material extraction, consolidation, server-owned history lookup and alias matching.
  Successful stage DTOs resume across retries; cancellation/manual confirmation/delete clean temporary data.
  This implementation is now included in deployed backend037; remaining acceptance stays separate. Original evidence is in
  `specs/completed/BUG-028-STAGED-ANALYSIS-RELIABILITY.md`.
- Revision: `FEAT-STATE-20261130-LEARNING-PHOTO-CROP-02`，0.1.22 开发版交付学习照片预览与裁剪。知识生成历史范围及结果见对应验证记录。
- Review management: `SPEC-20261006-REVIEW-MANAGEMENT-03` 已获用户“落地并实现”批准并本地实现。
  报表独立条目页按明天/后天、单科学习科目、精确复习次数查看；删除清理相关历史和计划，手动改期不计复习。
  今日下一次复习入口移除；后端兼容字段暂保留。预约优先且显式提示预算超量，120项硬上限、幂等及状态冲突由服务端控制。
  自动化、真实MySQL与独立复查通过，原生视觉/真机验收待补；对应实现已随037/0.1.16交付。证据：`docs/quality/evidence/REVIEW-MANAGEMENT-20261006.md`。
- Last verified: 2026-10-06，`SPEC-20261006-SOURCE-DELETE-02` 精确原图与单知识点删除已本地实现；
  自动化、隔离 MySQL 5.7 与微信 preview 结果见该 Spec 的 verification record；对应实现现已随037/0.1.16交付，原验证日期不变。
  原生三视口、iOS/Android 与独立人员审查仍待完成。
- Previous verification: 2026-10-02（`SPEC-20261001-VOICE-INPUT-03` 已本地实现：前端 184 passed、后端
  389 passed / 5 optional skipped，ESLint、小程序静态 15 pages/685412 bytes、Ruff check/format、Mypy、
  架构与设计策略均通过；真实 AppID preview 650045 bytes 通过且未上传。开发者工具麦克风授权返回
  `errno 112`；管理员补充麦克风信息并清除 compile/network 缓存后复测仍未生效，原生三视口与
  iOS/Android 继续等待隐私指引审核/生效。
  此前 `BUG-SPEC-20260926-EMPTY-PROPOSAL-QUALITY-02`：后端
  389 passed / 5 optional skipped、前端 170 passed、性能/E2E 3 passed，Ruff check/format、Mypy 86 files、
  ESLint、架构 checked=3、设计策略与小程序静态 15 pages/667593 bytes均通过；隔离 MySQL 5.7.44
  已从空库重跑 migration/current/check 与 5 个运行时专项。全新固定交错 40-case live Ark 完整运行
  40/40，端到端与语文/数学/英语语义率均 100%，empty/remaining pending 与 formal writes 均为 0；
  后端不可变灰度版本 `flask-ik19-025` 已创建并为 `normal`，服务 `normal`、PUBLIC 关闭；尚未切换/核验
  灰度流量、执行真实 AppID smoke 或生产修复 apply）
- Source Spec: `specs/completed/FEAT-001-PUSH-KIDS-FINAL-SPEC.md` revision `SPEC-20260831-08`
- Latest implemented Spec: `specs/completed/BUG-027-EMPTY-ANALYSIS-PROPOSAL-QUALITY.md`
  revision `BUG-SPEC-20260926-EMPTY-PROPOSAL-QUALITY-02`（固定跨科目轮转与双分母门禁已实现并完成
  40/40 live Ark 验证及终态独立只读审查；后端 `flask-ik19-025` 灰度不可变版本已创建，生产数据
  apply 尚未执行）
- Development DONE / acceptance pending Spec: `specs/completed/FEAT-001-ARK-CONTEXT-REUSE-FLAG.md` revision
  `SPEC-20260919-ARK-CONTEXT-REUSE-01`（默认开启的attempt-local Ark Responses会话续接；已随037交付，真实延迟A/B待补）
- Pending verification Spec: `specs/completed/FEAT-001-VOICE-INPUT.md` revision
  `SPEC-20261001-VOICE-INPUT-03`（本地实现和自动化已完成；平台后台、隐私与原生真机门禁未完成）
- Previous applied Spec: `specs/completed/BUG-021-TODAY-REVIEW-PLAN-VISIBILITY.md` revision `BUG-SPEC-20260912-REVIEW-VISIBILITY-01`
- Previous applied Spec: `specs/completed/SPEC-20260911-SETTINGS-PROFILE-MANAGER-POLISH.md` revision `SPEC-20260911-SETTINGS-PROFILE-MANAGER-POLISH-01`（frontend only）
- Pending verification Spec: `specs/completed/FEAT-001-PRECISE-SOURCE-AND-KNOWLEDGE-DELETION.md`
  revision `SPEC-20261006-SOURCE-DELETE-02`（本地代码已实现；尚未满足全部原生验收与独立审查门禁）
- Current visible contract: `docs/design/frontend/prototypes/DREV-20261006-SOURCE-DELETE-01/FRONTEND-SPEC.md`
- Intermediate design artifact: `docs/design/frontend/prototypes/DREV-20260830-03/index.html`

## Purpose and current behavior

本地视觉增量revision `FEAT-VISUAL-20261021-HERO-ARC-01`：按已批准
[BUG-SPEC-20261021-HERO-ARC-01](../../../specs/completed/BUG-030-HERO-BACKGROUND-ARC.md) 与
DREV-20261021-HERO-ARC-REMOVAL-01，所有共享卡片去掉右下角细弧线；今日正常/引导、日程、记录、
报表与设置四张卡一起生效。原渐变、插画、布局和业务保持现状；本轮验证、原生/真机边界见
[质量证据](../../quality/evidence/HERO-ARC-REMOVAL-20261021.md)。该样式已随0.1.16开发上传，原生/真机缺项保留。

家长记录小学阶段孩子真实学过的内容。照片、手动文字或语音转成的可编辑文字创建异步分析任务；AI 只生成可编辑草稿，
家长确认实际已学后才写入学习记录、知识点出现历史和复习计划。复习仅安排已经学过的知识；FEAT-004独立提供一项可编辑增量提案，采纳只建立待学，不宣称下一课必须学什么，不自动批改或判断掌握。活动只进入日程、练习记录和温和提醒，不进入记忆曲线。

本地修订 `FEAT-STATE-20261114-TEXTBOOK-KNOWLEDGE-01` 给小学语文、数学、英语的学习分析增加教材查证。系统先核对本次材料，再用现有档案年级、材料明确的版本和服务端公开主题词搜索。跨学年补录使用材料明确的年级。网页查证可显示「已匹配教材」「同年级参考」「通用参考」「教材待核对」。网页的权威教材资料可支持同一学习范围的等价命名，历史匹配同时查原名和教材名。草稿保留本次材料证据与事实摘要。每条知识或复习的补充说明显示总结、拓展、可选练习及出处。

本地修订 `FEAT-STATE-20261212-MCP-01` 增加互斥的 kebiao 课标来源。未启用后续章节功能时，课标路径按服务器公开词表查询。QUESTION-FIRST-01 将原来的四个主题扩展至数序、运算、应用、拼音、偏旁、英语等有限概念，仍需核实具体考点。仅使用学科、学段、主题、要点与引用均匹配的资料，最高显示「通用参考」。证据不足、无可用年级或依赖失败时保留原材料草稿，不切换网页，不凭课标推断所用教材、单独改名或生成正式记录。照片的规范名来自本地受控知识定义，同时要求原题证据符合定义。总开关默认关闭，未发布。[Spec](../../../specs/active/FEAT-001-MCP-CURRICULUM.md) · [实施证据](../../../specs/evidence/EVD-20261212-MCP-IMPLEMENTATION-01.md)

家长可在确认前编辑或移除说明。确认保存与实际新增知识或生效复习关联的快照，说明中的例子和练习只供回看。知识删除后详情隐藏对应说明。旧客户端可照常确认，手填继续直接使用家长提供的内容。首批查证覆盖拼音、生字、英语名词复数及部分小学数学等公开目录主题，目录外和证据不足时保留材料草稿。该增量尚在本地，搜索默认关闭。[获批 Spec](../../../specs/active/FEAT-001-TEXTBOOK-GROUNDED-KNOWLEDGE.md) · [本轮证据](../../../specs/evidence/EVD-20261114-TEXTBOOK-KNOWLEDGE-01.md)

修订 `FEAT-STATE-20261115-KNOWLEDGE-EXAM-QUESTIONS-01` 在单个知识点下展示材料支持的要点和可检验的考点。后台自动准备建议题，家长在草稿里可修改或移除要点和考点，仍一次确认学习。考点修订使对应旧题失效。确认后可从学习详情或今日卡查该知识点的建议题。手填先确认并保存，系统再整理明确提供的内容。材料不足的项目显示待补充。教材扩展继续供回看，题库采用家长确认的范围。已随生产后端 042 和开发版 0.1.21 交付。11 月 16 日交付时生产题库关闭，45 批历史要点和备题任务已写入，另有第 36 批和新增补充批待批准。[获批 Spec](../../../specs/completed/FEAT-001-FEAT-014-KNOWLEDGE-EXAM-QUESTIONS.md) · [发布取证](../../../specs/evidence/EVD-20261115-KNOWLEDGE-RELEASE-PREFLIGHT.md)

执行修订 `FEAT-STATE-20261116-SAME-SERVICE-REVIEW-01` 让后续题库在 `flask-ik19` 的已有分析 Worker 备题。缩到 0 后待办随下次服务唤醒恢复。043 已零流量灰度交付，11 月 16 日生产使用题库关闭的 042。11 月 30 日查得 044 全量且题库已启用。[同服务备题 Spec](../../../specs/completed/FEAT-001-FEAT-014-IN-SERVICE-REVIEW-RUNNER.md)

原生微信小程序有五个 Tab：今日、错题集、记录、报表、设置，共 22 个已注册页面。五个一级页使用
共享 `components/primary-nav`，按状态栏和右上胶囊几何在导航中央显示唯一“芽图标 + 知芽”，内容区
直接从各页句子式 hero 开始；确认、记录详情、家庭与设置子页继续使用微信原生标题和返回行为。
视觉与交互基线是 PKDS-2.0（`FDB-20260913-04`），当前增量合同为
`DREV-20261001-RECORD-VOICE-INLINE-03` 与 `DREV-20261006-SOURCE-DELETE-01`。HTML DREV-03 与 UX-03/UX-04 保留为评审过程的阶段性产物，
不参与运行。

## Current invariants

- 复习待办每项返回结构化来源：`source_submission_id`、`source_occurred_on`、`review_round`
  （= `step + 1`）、`interval_days`（= 到期日减去最近一次复习反馈日期，无反馈则减去首次学习
  日期，两者都缺为 `null`），以及从首次确认 evidence 安全投影的可空 `source_summary`、
  `source_image_index`。坏 JSON、空证据和越界图片序号只降级可空展示字段，不隐藏 Todo。
  当前复习卡不再显示“出现原因”，而是按知识点显示最多两行原题提示，并仅在存在来源提交时提供
  当前页原始照片/文字弹层。照片按写入时分配的 `sort_order` 稳定排序（详情、分析取图一致）。
  Today 精确模式在请求预览之前，仅选择 `source_submission_id + media.index` 对应照片，保留原编号，
  隐藏混合批次的其他原文；历史详情仍展示整次提交。图片 index 必须为 1..9 的严格整数；
  主图取首条有效图片证据，摘要取同条描述。旧 evidence 必须能在来源提交确认提案中证明归属；
  不能证明时清空关联，不猜第一张，不回退全批。缺少来源 ID 的旧文字摘要保留但不提供原图入口。
  后续同知识确认不再为首次来源补入其他提交的 evidence。
  正式知识点保存机器识别的 `confidence` 与 `evidence`（仅识别可靠度与出处，不表示掌握程度），
  首次确认写入后不被后续确认覆盖；本次修订之前的历史数据没有这两个字段。科目区分系统预设
  （`语文/数学/英语` 且 `kind=learning`，`is_custom=false`）与家长自建（`is_custom=true`）。
- Today 更多菜单在“今天先跳过”下提供“删除记录”，manager/editor 经二次确认调用
  `DELETE /children/{child_id}/knowledge/{knowledge_id}`；viewer 不显示入口且服务端拒绝写入。
  单事务删除当前知识身份、全部出现关联、复习、反馈、搜索词和日计划关联，保留原提交、
  原总结、共享媒体和同批其他知识。重复请求为204；错误整体回滚。日计划不补入额外项目，
  删除物化计划之后新增的知识不减少旧计划计数；待发送复习通知在投递前按存活知识重算。
- 历史回看已在本地实现：记录页展示统一照片+文字新增表单和待处理入口，完整历史在报表科目统计后默认折叠；
  折叠时只读取待处理数量，展开、待处理入口或今日/报表显式意图才读取完整列表，
  viewer 展开后只读。已确认/待处理/全部共用分页入口；
  详情由独立的只读页面 `pages/record-detail/` 承载（已入档只读态与待处理态），确认页只承载
  可编辑草稿；两者共用同一份只读 mixin 与模板，展示正式总结、本次知识、原始材料和关联知识
  截至现在的复习反馈。今日和报表科目行可带日期/科目跳入；到期项回到今日反馈。浏览不写学习、
  知识、Review 或 Feedback。
- 记录页的学习内容输入框本地实现内嵌 44px 麦克风热区：已授权时按住调用 WechatSI 单次最多
  60 秒普通话识别，松开后只把最终结果以一个换行追加到既有 `text` 草稿。首次隐私/麦克风授权
  完成后必须重新按住；上滑 80rpx、`touchcancel`、切孩子、离页和卸载均取消并丢弃迟到回调。
  合并超过 4000 字时原文不变，待加入文字可编辑或放弃。音频、临时路径和插件 payload
  不进入业务后端、存储或日志；转写文字仅在家长主动提交后作为既有 `input_text` 进入草稿流程，
  不写客户端日志或本地存储。Submission source、API、数据库、AI 确认和复习策略均未改变。
- 记录详情的复习反馈读取先取最多 20 个关联 Review，再对每项执行 family-scoped、按
  `(occurred_at desc, id desc)` 稳定排序且 `LIMIT 4` 的查询；对外仍是每页 3 条与既有
  `next_before` 合同。零反馈返回空数组，失效或越界游标拒绝，不把后端错误伪装为空成功态。
- 历史列表每页 20 条、最多 50 条，稳定游标排序；已确认按学习日期，其他按提交日期。
  无 view 参数的旧 history 接口保留兼容；新 UI 不再依赖 100 条待处理草稿接口。
- 所有随历史增长的读取都有稳定顺序和服务端硬上限。Todo/dashboard 首屏最多 20 项，后续通过与
  家庭、孩子、日期和快照绑定的游标继续，精确总数与 required/optional 分组覆盖整个快照；并发新增或
  更新不会混入旧遍历。活动记录与提交兼容数组最多 100 项并通过响应头续页；报表最多 100 天，其
  总览、趋势和 `activity_subjects` 由同一范围的 SQL 聚合产生，科目明细最多 50 项且显式报告省略量。
- Dashboard 还嵌入最近一个未来 learning Review 日期的前 5 项、该日精确总量和分钟；续页接口每次
  最多 20 项，游标绑定家庭、孩子、查询日与快照。今日页把它作为只读计划透明度展示，不提供反馈或
  带练；有到期项时仍以今日 Todo 为主。缺少该新增字段的旧服务端只显示今日到期事实，不声称未来为空。
- [FEAT-014 今日复习题](FEAT-014-daily-review-worksheet.md) 消费今天已固定的当日计划。启用后在「复习安排」提供一份独立题单，不改变未来计划预览、原始内容入口或家长手动反馈。当前为默认关闭的本地增量。
- Dashboard 的 `review_selection` 来自每天一个幂等物化的 `DailyReviewPlan`。候选为
  自然到期`Review.active=true AND due_date<=today`及既有人工预约优先，正常自动候选要求Knowledge.review_status=normal，按现行fair-v2有界候选和孩子分钟预算装入，不固定限制6条。启用空白日开关且自然到期总量为0时，才使用最多3槽/条的索引投影选少量提前项；首次复习、手动日期、无效科目不提前，原due_date保留。只有初始空计划可按库存代次重判；完成/部分/巩固/稍后只改变原计划项，当天不补题；未入选
  积压不改 due_date、不写 Feedback。返回精确 `total_due/backlog_count/earliest_due`、计划/待复习数量
  和分钟、policy revision。本地2026-10-16修复使sessions按各科在原计划中最早ordinal保序：已反馈行仍作
  顺序锚点，只把pending行放入卡片；全科无pending才移除空组。仅涵盖原计划行集合不变的反馈，不新增删除/
  手动改期后的保序保证。旧 `todo_groups` 分页合同继续保留；小程序优先消费稳定计划，并在两条
  投影中使用同一 source summary/index 合同。
- 原图每次经家庭/孩子/提交/媒体关联验证；viewer 允许读取，被移除成员拒绝新读取。
  云端签发最长 60 秒 GET 链接，本地下载每次带身份；临时文件退出清理。真实云端双账号 owner
  隔离与 metaid 解码已于 2026-09-06 由用户确认验收通过；合法域名和设备矩阵仍按各自发布门禁记录。
  搜索文字经编码请求头传输，不进入访问日志 URL；预览签发在单进程内限制为每成员每分钟 120 次
  （一次展开九图并逐张查看原图不再被自身限流打断）。云环境客户端直接使用签发的 HTTPS 地址渲染，
  本地环境保留带身份的容器下载。

- 所有查询与写入在 API 边界按家庭隔离；跨家庭资源返回 404。
- 云环境由微信入口 actor 的 HMAC binding 解析家庭，拒绝客户端 `X-Family-ID`；本地/测试
  仍保留显式开发身份。
- 运行时只允许 Ark；确定性 Provider 仅允许显式 `test/e2e` 环境，运行库没有种子/示例数据。
- 未确认草稿不能改变正式学习、知识、复习、Todo 或报表。
- 学习确认只接受服务端解析为 `learning` 的科目；新 activity 提案、已有 activity ID 或同名
  活动均返回 400，草稿保留且不写正式数据。家长显式选择已有 learning 科目时以该科目分类为准。
- 一份提交可以产生多条学习记录，每个科目一条：`learning_records.submission_id` 从唯一约束改为
  普通索引（Alembic `20260906_0004`）。科目身份由 `agent_processing/subject_routing.py` 的确定性
  路由决定，不采信模型字面：拆分 `、，,；;／/｜|＋+&＆·・.。：:` 与空格、去掉 `以及/和/与/及/跟`
  连接词与 `自定义/综合/混合/其他/未知/多科目/跨科目/多学科/合并` 等 stopword，再按家庭已配置科目
  别名匹配（`英文`→`英语`、`math`→`数学`）。因此不再创建 `数学、语文` 这类合成科目。
- 目录里没有的科目名标记为未列出，必须家长在确认时显式同意新增；缺同意时确认返回
  `409 consent_required`，草稿保留、不写任何正式数据，也不自动建科目。
- 确认支持 `groups[]`（每组 = 一个科目 + 该科目的知识点位置 + 可选摘要）。索引以客户端看到的
  知识点位置为权威，服务端只在每个科目桶内去重，避免全局去重造成索引移位。缺 `groups` 的旧客户端
  仍走单科目路径；`ConfirmationResult` 保留 `record_id`/`subject_id` 并新增 `records[]`。
- 活动从既有活动记录入口保存。历史 activity Review 保留但退出 Todo、带练、AI Todo 候选、
  手动/匹配反馈和复习统计；原有活动记录、日程、练习频次与建议不变，历史学习记录不重写。
- 旧Agent对照路径首轮输入包含本次图片/完整文字、实际发生时间、已填写年级、最多30个已配置学习科目，以及由这些
  科目加缺失系统预设 `语文/数学/英语` 组成的稳定去重分析科目集合（最多33个）。严格输出 Schema 与
  history tool 科目 enum 使用分析科目；确认仍只信任服务端科目目录，未配置预设科目仍需家长明确同意。
  输入还包含目标上海
  自然日内最多200个已确认条目，以及发生日为今天时的完整 `today_review_plan`；不一次性加载历史
  LearningRecord 或 KnowledgeItem。今日计划和历史候选都只是匹配上下文，不是本次已复习的证据。
- 当前启闭验收均使用的Pro生成路径：逐材料最多并发2，精确重复图片保留首图编号；最多两组相邻页联合补充，全部提取受180秒及租约剩余限制。
  每个提取候选恰好进入知识或有界省略账本一次；只有无学习证据、缺媒体或对象不明确可省略，省略同受质量审查。
  merge/correction/两次review均核对同批原图、原文字及完整summary/uncertainties。正式evidence最多40条、每item引用1–20条并保存最终confidence；source_checks覆盖实际素材，引用最终items数组从i0起算。提取subject/证据不是已确认事实；空候选仍可核验可读原来源，缺实际来源或空最终提案安全拒绝。
  质量问题与纠正共用i/o、q及真实素材编号、原members及≤80字符依据，最多一次语义纠正、两次审查；item以正式证据确定素材归属，omission沿候选lineage，q只改摘要/核对文案，无关项与e编号/内容不能漂移。
  提示要求按同一知识域与一次具体检查整合相关内容，跨科目和独立规则保留，整批最多20项。
  当前12保留配套字母/词汇、概念/辨析/运用与同语法共同目标、部分可辨内容和有限序列范围规则；原始来源优先，完整集合、作品去重、教学/备注角色、长词表非重叠短组和不同读写集合均需核对。basis建议一句≤40字符（Schema仍≤80）；规则存在不证明模型遵守，固定来源实际结果见12 EVD。
  服务端按family/child/subject为文字目标和未确定身份的照片目标检索；唯一身份只按键批量读取当前绑定和复习关联，最多20逻辑查询/100不同历史项；历史输入含实际名称、方式和有界证据，别名目录最多420、每候选最多320、序列化≤512KiB，证据截断显式标注。
  复用只接受严格等价；旧名也须符合命名和范围，accept才装配旧身份，明确reject或null保留已审查新目标，同名不再强制覆盖；uncertain诚实失败。
  请求先在绝对截止时间内排队，取到两个进程槽后再开始45秒extract/group或30秒其余阶段执行预算；SDK不重试，extract/group/merge/match结构或引用错误各一次有界纠正，review/reuse不重试。正常/最坏核心调用18/33，optional coverage最多另1次。
  `store=false`、思考关闭；仅成功严格DTO缓存18键/Job、64KiB/键、512KiB/Job、24小时，版本与输入指纹不同不复用。成功、取消、人工确认及家庭/孩子清理即删除；文字路径仍要求完整覆盖。照片全批不可辨、全省略或无法隔离失败时不发布草稿；可隔离失败时保留独立项，标明缺口并阻断自动保存。
  正式合并DTO有/无缓存均检查64KiB；Provider文本512KiB、9张配置上传大小上限，有界读取；原来源SHA前后检查。遥测只留阶段/单元/静态字段类别及字节/token/耗时，运输body仅计长度，不保存内容。SHA读取及精确64KiB存储边缘的未验限制见12 EVD。完全同刻排队/总预算到期的错误标签仍可能local_deadline，原PARTIAL保持。公开proposal、家长确认规范身份、确定性计划与手动路径保持原合同。
- System One验收只由`proposal_acceptance`拥有固定标准、阈值和静态提示；`system_one_provider`拥有专用HTTP答案校验，Worker拥有事务与迟到保护。不开分类、近期池或历史关系新路由，原Pro匹配/复用及原缓存预算不变。旧classify键仅保留清理兼容，不产生新缓存键；旧覆盖判定字段仅供既有草稿读取，不是本次新产物字段。
- 以下旧Agent传输流程仅保留作对照工具和回归测试消费者，不是当前默认工厂行为：
  未由同日/今日计划匹配的每个候选，模型先生成关键词调用 `search_history_items`。工具由服务端注入
  family/child，只允许指定分析科目；未配置预设科目安全返回空历史，使用每 Item 最多32个确定性
  exact/token/n-gram 索引词；单次
  最多20项；一次工具调用以 `queries[1..20]` 批量提交当前全部未匹配候选，每个 query 仍计一次逻辑调用，
  总共最多20次/100个唯一候选/8轮。第8轮只允许 final；进入 Provider 前按持久化5分钟 Job lease
  的剩余时间扣除30秒写回余量，得到整个 Agent attempt 的动态截止时间（满额最多约270秒），并把
  剩余时间传给每次 Provider 调用。SDK 内部网络重试关闭，持久化 Job attempts 是唯一重试所有者。
  tool 参数 JSON/shape/type/range/subject 非法时不执行查询，只回传静态 `tool.arguments`，让模型在
  同一 loop 的剩余轮次内修正。每个 query 的 `candidate_key` 必须逐字等于准备输出的最终 `name`，
  `subject_name` 必须与最终科目键相同；成功查询后不得改名、合并或拆分，确需调整时按每个最终名称
  重新批量查询。Runner 持有可信 ledger 并把 final validator 回调交给 Provider；最终输出若仍出现
  未完成同名查询的 new 候选，Provider 在当前 Agent loop 内返回静态纠错说明，允许补查后重出完整 JSON，
  而不是立即升级为完整 Job attempt。Provider 不支持/遗漏回调时 Runner 仍保留最终拒绝防线。
  工具/时间/轮次耗尽或语义不确定时不能猜成新知识。
- 旧Ark对照Provider多轮传输启用 attempt-local Responses 会话续接：首轮 `store=true` 且 `expire_at` 最多10分钟，
  后续轮只通过 `previous_response_id` 发送新增工具结果或校验修正，终态 best-effort 删除本次 response。
  `ARK_CONTEXT_CACHE_ENABLED=false` 回退到 `store=false` 完整累计输入重发；它不能关闭 Ark 对当前模型
  自动启用的隐式前缀缓存。两种模式每轮都保留 strict JSON Schema，不发送显式 `caching`，response ID
  只存在于单次 Provider 调用内，不跨 Job/retry/家庭/孩子，也不写数据库或日志。
- 旧Provider规则在 `agent_processing/prompt.py` 以 `child-aware-history-agent-20261101-15` 版本化；默认`staged-20261101-12`规则在
  `stage_contracts.py` 版本化，均不读取
  个人SKILL目录。Ark 必须按本次 analysis subjects 返回固定键的 strict JSON Schema，条目明确
  为 `new`、`today_review` 或 `history_item`；模型总输出最多20项、每项1–5分钟，`review_method`
  只能是主动回忆/变式练习/解释应用。新提案按同科目、同知识域、兼容范围及一次具体检查整合；历史等价另按严格同范围/规则/技能判断；
  Markdown fence、额外科目/字段和非法引用不再由正则修补。Provider
  校验失败后只把校验代码带入下一轮，不保存原文。输出/引用校验、Agent预算和临时 Provider/存储故障
  由显式 disposition 判为可重试，最多执行3个持久化 Job attempts；schema capability 和确定性输入/配置
  不变量首个 attempt 即终止。第3次非法输出终态为 `analysis_output_invalid`，传输/超时最终为
  `analysis_failed`，能力不支持为 `analysis_schema_unsupported`。
  `name` 必须表达家长可执行的知识动作，年龄、购物、动物等普通题目情境不能代替学习目标；
  `direct_evidence.detail` 用一句不编造条件、答案或步骤的家长可读原题摘要。模型 summary 必须是
  一句不超过 60 字、只描述本次实际学习/练习内容的简短事实；“没有识别到”
  “不包含”“未涉及”“无某科内容”等缺失项说明会以脱敏 `summary.exclusion_clause` 拒绝并进入同一
  有限重试。该限制不替代家长编辑和历史记录的 500 字合同，也不误伤“不规则图形”等真实概念。
  服务端再校验证据、历史/知识/Review引用并精确过滤同发生日重复项；最终知识点和 Todo 匹配同时为空
  时以 `proposal.actionable_items` 在同一 Agent loop 内纠正，持续为空才进入既有最多3次 Job retry，绝不
  写入 `pending_confirmation`。模型 uncertainty 声称 history/tool/API/database/system/service 调用失败时
  以 `uncertainty.runtime_claim` 拒绝；可信运行诊断只来自服务端静态码。语义正确性仍须家长核对。
- 兼容草稿路径中，批内相同图片字节只传一次，证据保持原照片编号；同家庭同孩子同一上海自然日的待确认/已确认
  提交内，相同文字+图片字节摘要触发重复材料提示并清空自动Todo匹配。摘要保存在草稿JSON的
  服务端元数据，不进模型/日志。无摘要旧记录、重新压缩/裁剪图片不保证识别；新学习事件仍可确认。
- 兼容草稿路径中，AI可关联候选已有知识ID，服务端校验并统一名称/类别，确认页可取消关联；确认再次检查身份
  与科目/名称/类别。同份记录重复知识只产生一次出现；多次学习仍保留各次发生时间和记录。
- 兼容草稿路径中，上传材料中的复习内容必须引用服务端原始提案里的今日计划或工具返回的历史 Knowledge，不能同时
  作为新学习条目。两个来源都必须有本次材料直接证据且只是可编辑候选；家长确认前零正式写入。
  家长确认时，`new` 创建 LearningRecord/KnowledgeOccurrence/必要的 Knowledge/Review；
  `today_review` 与 `history_item` 只写 ReviewFeedback 并更新原 Review 的最近复习日、次数、间隔、热度、
  策略版本、状态版本和下次日期。历史 Review 可以提前推进、从 inactive 重启，或在缺失时重建；这些操作不会清除Knowledge的永久已替代状态，已替代项仍不自动排期。
  已推进、删除或身份事实已变化
  的原始匹配安全跳过，不阻断同一事务里的其余复习和新学习，也不会重复推进。全部匹配均已变化的纯复习
  草稿仍确认成终态并返回空 `records[]` 和 `updated_reviews[]`。客户端注入或篡改的复习引用继续拒绝且
  零写入。
- AI排队、分析中、失败或待确认均可人工确认，人工表单不自动匹配Todo；保存时才取消未完成Job，
  复用同一正式记录事务，来源标记人工录入。Worker成功/失败回写均校验状态、attempt和lease，
  丢弃人工确认、取消或新租约后的迟到结果；不把取消结果复活用于旧任务。
- Review 日期只来自确定性 `curve_heat_v1`：基础间隔1/3/7/14/30/60/90天，叠加有界热度衰减和实际
  间隔修正；同日重复事件不重复推进曲线，历史补录不回退当前投影。`defer` 不更新复习事实。
- `daily_budget_minutes` 不改变到期事实；新 `review_selection` 只以分钟为计划上限。任一 action 改变对应
  计划项状态，刷新不会补出新一批；到期但未入选项第二天自然重新参与选择，不执行批量改期。
- 固定活动提醒的星期、开始和结束时间是设置、日程和今日的同一事实源。
- 设置只固定展示数学、语文、英语；其他学习科目与课外活动必须由家长从目录或自定义名称显式添加。课外活动默认空，取消添加或提醒编辑不产生补偿写入。
- 设置页有在用孩子时不再在主内容重复展示学习档案列表；右上角孩子胶囊在单孩子时也可打开统一
  档案面板。档案行以姓名/年级两级信息为主，“当前使用”并入次级文字；可写成员通过透明 88rpx 铅笔
  点击区编辑，新增使用列表末尾动作行，归档恢复和上限说明保持独立；viewer 只可切换。无在用孩子时
  仍由页面空态提供首次建档和归档恢复路径。服务端档案权限、上限和生命周期合同未改。
- 今日主卡和首次引导均不重复提供添加日程操作。可写成员通过日程区的“添加”维护安排。
  日程空态保留设置固定时间的来源入口。日程七天、报表三档、基础科目和活动七星期不依赖横向滚动。
- 报表四个概览指标是只读摘要，不承担跳转；7/30/100 天均由服务端按 `Asia/Shanghai` 当前日窗口返回 7 个连续等时间桶，桶内计数求和且与概览总量守恒。新版完整全零数据画零基线，旧后端缺字段或无效趋势只显示“暂无趋势”。
- 单次照片学习记录支持 1–9 张。空态与“+”共用微信原生拍摄和相册选择。新增或补传的选图
  先进入本批预览，可逐张在本机自由裁剪或保留整图。新增回到表单后可继续添加，补传确认后
  上传到原草稿。AI 整理和回看使用家长选定版本。全部图片只创建一个 Job。
  [FEAT-016 当前状态](FEAT-016-learning-photo-crop.md)
- 新增记录不再要求选择“拍照/文字”模式：照片和学习内容始终同屏；有照片时沿用照片批次并携带
  可选文字，无照片但有文字时沿用 manual submission；两者皆空时客户端不发请求。历史中的
  照片/文字来源标签与筛选继续表示既有材料事实，不因入口合并而删除。
- 云环境图片使用后端 ticket + `wx.cloud.uploadFile` + uploader metadata claim；不经过
  `callContainer` 请求体或容器持久化磁盘。取消记录会同步尝试删除已 claim 文件；失败清理目前依赖
  当前 Worker 拓扑；相关决策只引用 `ADR-001 / TD-001`。
- 照片批次在创建 Job 前中断时仍可从服务端状态继续分析或取消；待确认草稿也可删除。
- Worker 普通循环异常以 1/2/4/8/16/30 秒退避自动继续，健康轮询后重置；清理故障单独隔离，
  最多每 60 秒尝试一次，不阻塞分析。任务准备/Provider 普通失败沿用最多三次尝试；数据库写回
  故障保留持久化状态，通过新 Session 和原 5 分钟过期租约恢复，避免伪造任务结果。任务领取按
  `available_at, created_at, id` 稳定排序，刚进入 backoff 的旧任务不再仅凭更早创建时间抢占已就绪任务。
- 受支持的云端数据库下限是 MySQL 5.7，单实例 Worker 的分析任务与过期媒体清理使用有界、排序的
  `SELECT ... FOR UPDATE` 事务领取；MySQL 8 才支持的 `SKIP LOCKED` 不进入运行时 SQL。多实例
  非阻塞领取仍是独立拓扑演进，不由当前单实例实现预留不兼容语法。
- Worker attempt 记录媒体查询、对象存储 materialize、上下文构建、Provider 和写回的脱敏阶段边界
  与耗时；Provider 每次 generation 和 history batch 额外记录 turn、状态、结果种类、输出项数、逻辑查询/
  结果累计量、剩余轮次/时间和归一化静态校验码。日志只允许 Job ID、attempt、计数和安全类别，不记录
  儿童内容、科目、关键词、对象路径、模型输入输出或异常原文。Job 内部错误字段只持久化公共错误码、
  静态 reason 和最多20个归一化 validation code；Submission/API 仍只暴露既有家长文案。云端 INFO
  路由与 Ark Key 启动门禁已随 `flask-ik19-008` 灰度部署；真实日志确认
  图片读取、Ark 调用和 proposal 校验成功，但 MySQL 秒级 lease 与内存微秒值比较误判导致写回跳过。
  revision 15 已在 claim 后重载持久化 lease，并将达到最大次数的过期任务终态化；
  `flask-ik19-009` 已达到 `normal`，真实新图片已完成 Ark 与写回并进入待家长确认。

- 2026-09-22 — `BUG-026 / BUG-SPEC-20260922-ANALYSIS-CORRECTION-02`：把 Runner 的历史检索
  completion ledger 作为 final validator 注入 Ark Provider loop；精确名称协议同时写入 Prompt 和工具描述，
  `history_search.incomplete` 在当前 attempt 内得到静态纠错并可补查，不再必然升级为完整 Job retry。
  Worker 改为 ready-time 稳定排序，并只在 Job 内保存有界安全诊断，家长可见文案、API、Schema、正式
  学习确认语义和最多3次 Job attempt 均不变。本地专项65 passed、全量后端366 passed/4 skipped、前端
  170 passed，静态/类型/架构/设计/小程序门禁通过；隔离 MySQL 5.7 空库 migration/current/check 与
  runtime 4 passed，冻结容器 UID 10001、live/ready、SIGTERM 均通过；云端灰度与真实 Ark smoke 仍是
  独立发布门禁。
- 2026-09-25 — `BUG-027 / BUG-SPEC-20260923-EMPTY-PROPOSAL-QUALITY-01`：分离 configured 与 analysis
  subjects，恢复未配置系统预设科目的合法识别；把零 actionable proposal 和模型伪运行时诊断变成
  same-loop 静态纠错，并在 Worker 写回前保留非空终检。新增默认 dry-run、显式 family/Submission ID
  才可 apply 的幂等 legacy empty-pending 修复工具，以及 12语文/12数学/12英语/4多科目的 40-case live
  Ark 门禁（30张合成图片）。本地全量、性能/E2E、前端、静态/架构与隔离 MySQL 5.7 门禁均通过；
  2026-09-25 live gate 完整执行为 38/40、总体 95%、数学/英语 100%，但语文 86.67%（两条样本各 3 次
  Ark timeout）低于单科 90%，因此门禁 FAIL，未发布或执行生产修复。
- 2026-09-26 — `BUG-027 / BUG-SPEC-20260926-EMPTY-PROPOSAL-QUALITY-02`：保持所有失败都进入
  40-case 端到端分母，仅把精确终态 `analysis_failed` 排除出单科语义分母；将分组 fixture 转换为固定
  语文/数学/英语轮转并每三轮插入一个多科目样本。新增 9 项纯调度/聚合合同测试。全新完整 live run
  为 40/40，各科语义均 15/15，operational terminal failure、empty/remaining pending 与 formal writes
  均为 0；运行中的 Provider retry 最终恢复，best-effort session cleanup 仍有告警并保留为残余风险。
- `SPEC-AI-OUTPUT-20260906-01` 的后端已实现并以 `flask-ik19-011` 灰度部署：新 AI 提案使用
  `hanzi/word/poem/arithmetic/concept/activity/other` 受控展示类别；其当时的 AI summary 120 字
  合同已由本地 BUG-017 收紧为上述 60 字正向事实合同，
  Submission read API 从原子知识点确定性派生有序 `display_groups`；旧提案按 category/name 兼容。
  该投影不参与授权、确认或正式知识写入。新列表前端仍受 `DREV-20260906-AI-02` 设计门禁阻塞。
- 启用 Worker 时，尚未启动、异常退避、停止或后台 Task 已结束均使 `/health/ready` 返回
  `503 worker_unavailable`；健康轮询恢复后为 200，正常分析不按耗时判死。明确禁用 Worker
  的开发/测试配置保留原 readiness；`/health/live` 保持进程存活语义。退避可被 stop 唤醒。
- ReviewFeedback 与 CalendarEvent 创建都使用 family-scoped 幂等请求记录，网络重试不双推进或双建。
  `POST /review-feedback-batches` 每批最多120项，先锁定并校验同家庭/孩子、active 且当前到期的全部 Review，
  再全量写入或回滚；`review_feedback_batch_requests` 按 family + idempotency key 保存请求指纹和结果，
  相同请求稳定重放，键复用到不同请求返回409。单项反馈接口保持兼容。
- 活动建议按请求的历史目标日和目标周计算，不使用“当前周”污染历史结果。
- `occurred_at` 与 `created_at` 分开保存；日历显示按 Asia/Shanghai 展开。
- 数据库时间列统一先转 UTC 再保存，读取后带 UTC 时区；历史无时区值遵循既有 UTC 约定。
  学习、活动、历史与任务时间不再因 SQLite/MySQL 丢失时区而让客户端误读当地时间。
- 零照片且无 Job 的草稿明确为等待上传，可在原草稿补传或取消；补传复用原批次 key 和照片
  槽号，失败后不重复占用上传票名额。已 claim 但响应丢失时，以服务端 media_count 恢复。
- 兼容提交接口仍先筛选 queued/analyzing/pending_confirmation/failed，再每页 100 条查询；
  新记录页改用 history 的 20 条游标分页及独立待处理总数，轮询保留当前页；已确认历史不轮询。
- Ark 接收完整已接受文字，不再静默截断到 2000 字；输出逐点校验直接证据、图片索引、
  上下文和 Todo 引用。家长可看到证据、低置信度和不确定项，手动新增知识点仍可确认。
- 已结束 Review 的新反馈返回 409，不再重新激活；同一已成功幂等请求允许回放原结果。

## Current contracts

| Responsibility | Current implementation |
|---|---|
| API composition | `apps/api/src/push_kids/bootstrap/app.py`, `/api/v1`, `/health/live`, `/health/ready` |
| learning profiles/subjects | `children` module; profile creation is backend-only in the product UI |
| submission lifecycle | `learning` module with local multipart or cloud ticket/claim multi-media finalize |
| provider/jobs | `agent_processing` 的 Ark 分阶段分析与测试适配器。启用查证后，配置 MCP 时仅用 kebiao，否则有专用凭据时使用豆包网页搜索。Ark 选择概念、整理说明，服务端校验出站与引用。 |
| 教材说明 | `learning` 的草稿详情、家长确认和历史详情，说明绑定本次学习或复习，持久化使用受限的服务器快照。 |
| deterministic review | pure curve/heat event policy in `planning/policies.py`; pure minute-budget selection in `planning/selection.py`; materialized plans in planning service |
| schedule/activity | `activities`; CalendarEvent CRUD + ActivitySchedule projection, plus read-only TravelArrangement calendar projection and cross-source conflict metadata |
| dashboard/report | `reporting`; bounded Today snapshot pages and SQL-owned 7/30/100-day aggregates, including exact activity subject totals |
| collection pagination | `platform.pagination`; opaque versioned scope/filter/snapshot cursors, per-page authorization and hard maximums |
| persistence/media | SQLAlchemy + Alembic；MySQL/cloud storage in cloud, SQLite/local media in dev/test |
| native UI | `apps/miniprogram`; callContainer + cloud upload transport, UI-001 DREV-20260830-03 |

## Runtime data state

The local runtime database was reset after archiving all prototype databases under
`data/archive/20260830-pre-native/`. `data/push_kids.db` is schema-only and passes
`tools/audit_database.py --require-empty`. Real profiles are configured explicitly with
`tools/configure_local_profile.py`; the command never creates learning records.

## Verification evidence

| Gate | Result on 2026-08-31 |
|---|---|
| Python unit/integration/contract | 38 passed, 1 optional MySQL test skipped in default suite |
| Isolated MySQL 8 | baseline migration/current/check passed；cloud identity/job/idempotency/confirmation 1 passed |
| Live HTTP E2E | 1 passed; worker, SQLite, history, multi-photo, confirmation, review and reports |
| Mini Program tests | 24 passed |
| Ruff / Mypy | passed; 40 source files typed |
| Container | 2026-09-05 image build passed；UID 10001；internal port 8000；`/health/live` and `/health/ready` passed；graceful stop passed |
| Cloud staging | `flask-ik19-003` normal；managed MySQL at `20260903_0001`；least-privilege runtime account；DB WAN closed；service PUBLIC closed |
| Real callContainer | domainless live/ready 200 after PUBLIC closure；unbound actor returns expected 403 |
| Architecture validator | `ARCHITECTURE_VALID checked=2` |
| Mini Program validator | 7 pages, 5 exact tabs, source package under budget |
| Runtime DB audit | integrity/FK/family checks passed; all business tables empty |
| WeChat DevTools CLI | project opened successfully; real preview/upload not run without registered AppID |
| Live Ark | `NOT_RUN`: no `ARK_API_KEY`; the four supplied Desktop paths no longer exist |

2026-09-05 BUG-005/006 本地增量验证：后端 unit/integration/contract **66 passed, 2 skipped**
（未配置隔离 MySQL）；前端测试 **28 passed**；Mypy、架构校验及小程序校验通过。
本次八个代码/测试文件 Ruff check 通过；全仓 Ruff check/format 在并行新增
`families/domain.py:1` 有 import/空行格式问题。独立只读复审 **PASS**；详细命令和修复前后
证据见对应 Spec。上述历史云端证据不代表本次修复已重新部署或完成云端验收。

BUG-007 后续本地验证：后端 **80 passed, 2 skipped**（隔离 MySQL 未配置），前端 **34 passed**；
Ruff check/format、Mypy（47 source files）、ESLint、架构和小程序校验通过，独立第二轮复审 PASS。
此前并行家庭模块的格式问题在最新全仓检查中已消失。真实 Ark/云上传和受影响页面视口仍未验收。

## Current limitations / release blockers

BUG-010 本地实现已通过微信开发者工具 registered AppID preview 编译，最终预览包 175,099 bytes；
执行时 macOS 锁屏导致 CUA 与三视口原生截图仍未运行，不能据此声称布局完成视觉验收或云端已更新。

- Real Cloud Hosting actor binding, two-account isolation, owner-only object rules, metaid decode and public-ingress
  rejection passed operator-confirmed staging acceptance on 2026-09-06. This is no longer a release blocker.
- Current cloud Worker topology is documented here only as a runtime fact; its decision is referenced as
  `ADR-001 / TD-001`.
- Database credential rotation, least-privilege account and cloud Alembic execution are complete. Backup/restore
  remains a release gate; the previously shared password is revoked and must not be reused.
- Bounded-read migration `20260911_0011` is verified on fresh local MySQL 8.0.45, but production backup,
  index-build lock observation, cloud schema upgrade and staged slow/large-route signals remain mandatory before
  traffic promotion. Leading-wildcard history substring search remains scan-based within the approved 50k-row budget.
- Registered AppID, HTTPS legal domains, privacy declaration, iOS/Android real-device verification and
  preview/upload remain mandatory before an experience or public build.
- 最低基础库、能力门禁及媒体失败恢复的2026-09-05审计提案
  [BUG-004](../../../specs/rejected/BUG-004-WECHAT-MINIPROGRAM-API-COMPATIBILITY.md)已于2026-11-05由用户拒绝，不再待实施；本次未重验兼容性，也不将拒绝记录为修复。
- Live Doubao image analysis remains unverified until a rotated secret and accessible test images are supplied.
- BUG-005/006 的故障注入及分类回归目前仅在本地隔离环境验证，未重新部署或执行真实云端/MySQL
  故障恢复验收。取消中的 Provider 失败竞争（CR-004）已在BUG-009本地修复；媒体路径清理
  （CR-005）仍属独立问题。
- 当前设计门禁按 `GOV-SPEC-LOCAL-DESIGN-EVIDENCE-20260913-01` 要求仓库内可编辑 SVG/HTML、视口/状态导出与匹配 SHA-256 审批清单；旧工具 waiver 仅为历史审批记录。
- 后续 Agent 按[GOV-004](../../../specs/completed/GOV-004-AGENT-DEVICE-CHECK-MATRIX.md)和[当前视口矩阵](../../design/frontend/FRONTEND-DESIGN.md#9-视口与适配)检查。各版本原生、字体放大、键盘及专项真机证据按各自任务记录补齐。

## Change references

- 2026-11-30 — [FEAT-016 Spec01](../../../specs/completed/FEAT-016-LEARNING-PHOTO-CROP.md) 扩展学习照片新增和补传入口，
  0.1.22 开发版交付选图后的批次预览与可选裁剪。[实施证据](../../../specs/evidence/EVD-20261130-LEARNING-PHOTO-CROP-01.md)

- 2026-11-14 — [`SPEC-20261114-TEXTBOOK-KNOWLEDGE-01`](../../../specs/active/FEAT-001-TEXTBOOK-GROUNDED-KNOWLEDGE.md) 的教材查证、可编辑说明与确认回看已本地实现。[自动化、内容、设备与发布证据](../../../specs/evidence/EVD-20261114-TEXTBOOK-KNOWLEDGE-01.md)

- 2026-10-16 — [`BUG-SPEC-20261016-REVIEW-SUBJECT-ORDER-01`](../../../specs/completed/BUG-029-REVIEW-SUBJECT-ORDER.md)：恢复反馈后的科目组序，未改SQL/Schema/选题；[证据](../../quality/evidence/REVIEW-SUBJECT-ORDER-20261016.md)及[发布状态](../../deploy/releases/20261016-review-subject-order-backend.md)区分本地与云端。

- 2026-10-06 — `SPEC-20261006-SOURCE-DELETE-02 / DREV-20261006-SOURCE-DELETE-01`：本地实现Today精确原图、
  单知识删除、关联/计划/通知一致性；验证与未完成门禁见 `docs/quality/evidence/SOURCE-DELETE-20261006.md`。

- 2026-10-01 — `SPEC-20261001-VOICE-INPUT-03 / DREV-20261001-RECORD-VOICE-INLINE-03`：记录页
  新增输入框内嵌 WechatSI 语音转文字，单次最多 60 秒；结果只进入既有可编辑 `text` 草稿，不新增
  source、API、表或音频存储。首次授权不自动续录，上滑/离页/切孩子/权限丢失取消，迟到回调按孩子
  上下文丢弃，4000 字超限保留原文。专项 13 passed、全量前端 184 passed、后端 389 passed / 5
  optional skipped，静态包 685412 bytes；真实 AppID preview 650045 bytes 通过、未上传。开发者工具
  授权因目标 AppID 隐私协议未声明麦克风 scope 返回 `errno 112`；iOS/Android 真机仍为 NOT_RUN。

- 2026-09-19 — `BUG-025 / BUG-SPEC-20260919-REVIEW-ONLY-CONFIRM-01`：共享草稿确认映射在没有
  新知识点分组、但存在合法复习匹配时，保留服务端原提案科目，不再把 `proposal.subject_name`
  覆盖为空字符串。后端非空合同、Review 引用复核、事务、科目分组及页面视觉交互均未改变。
  修复前专项 1 个回归断言失败，修复后专项 10 passed、全量前端 170 passed、后端
  362 passed / 4 skipped，静态、类型、架构与设计策略门禁通过；真实 AppID preview PASS，
  小程序 0.1.12 开发版本已上传（603182 bytes / 589.0 KB），未设体验版、未提审、未正式发布。

- 2026-09-19 — `BUG-023 / BUG-SPEC-20260919-REVIEW-SOURCE-01 / DREV-20260919-TODAY-SOURCE-MATERIAL-01`：
  Prompt 将知识名称收紧为可执行学习动作，并要求一句不编造的家长可读原题摘要；Planning 在稳定日
  计划和旧 Todo 兼容投影中读取首次确认 evidence。Today 删除“出现原因”和通用“带练提示”，改为
  知识点级原题提示与当前页原始照片/文字弹层；无新模型调用、数据库迁移、路由或 Review 写入。

- 2026-09-19 — `SPEC-20260919-ARK-CONTEXT-REUSE-01`：新增默认开启、可回退的 Ark attempt-local
  Responses 会话续接，保留 strict Schema、8轮和 Job retry 边界，并提供不输出内容、ID或密钥的真实
  延迟 A/B 工具。协议与回归在本地验证；真实 Ark A/B 和部署待独立门禁。

- 2026-09-19 — `BUG-024 / BUG-SPEC-20260919-MYSQL57-WORKER-01 /
  ARCH-20260919-MYSQL57-WORKER-01`：隔离 MySQL 5.7.44 发布门禁确认 `SKIP LOCKED` 会稳定触发
  SQL 1064；分析任务、过期媒体、通知投递与删除请求改为普通事务行锁领取，保持现有单实例、租约、
  重试、幂等与终态语义。空库迁移/current/check 与 MySQL 专项 4 passed，冻结容器非 root、live/ready、
  SIGTERM 通过；无 Schema、API 或前端变化，云端发布状态见 release 021。

- 2026-09-19 — `BUG-022 / BUG-SPEC-20260919-AGENT-RETRY-02`：修复合法图片分析在 8 轮 Agent loop
  耗尽后于 attempt 1/3 提前终态的问题。历史搜索工具改为每轮批量 1–20 个逻辑查询，保留 8 turns、
  20 calls、100 unique results 边界并把最终轮留给结构化结果；单 attempt 截止时间按5分钟 lease
  剩余量扣除30秒写回余量动态产生，SDK 内部重试关闭。非法 tool 参数不执行查询并在同 loop 修正。新增仅含
  Job/attempt/计数/安全状态码的逐轮日志和显式 failure disposition：输出/引用/预算及临时依赖错误最多
  3 attempts，能力/输入不变量立即终止；SQL 不确定性、lease/迟到结果和家长确认边界不变。无 Schema、
  API、前端或正式数据语义变化；本地自动化证据见已完成 Spec，未部署、未自动重跑生产失败任务。

- 2026-09-12 — `BUG-SPEC-20260912-REVIEW-VISIBILITY-01 / DREV-20260912-TODAY-NEXT-REVIEW-01`：今日页
  “待复习”改为“复习安排”；无今日到期项时自动展开最近一个未来复习日，显示完整知识点、精确项数/分钟，
  有今日到期项时仅以低强调 disclosure 提示下一次安排。Planning 新增 family/child/day/snapshot 绑定的
  最近日只读分页合同，Dashboard 预览 5 项，续页硬上限 20；未来项没有反馈/带练。10k 规模与联合索引、
  混合版本三态、分页去重/迟到响应/失败保留和 44px 热区均有自动化覆盖；独立 R2 复核 PASS。真实
  MySQL 5.7、原生 320/390/430、iOS/Android、上传与部署仍为 release gate，本轮未执行。

- 2026-09-12 — `BUG-SPEC-20260912-STALE-CONFIRM-01 / DREV-20260912-STALE-CONFIRM-01`：确认事务先校验
  客户端 Review 匹配来自服务端原始提案，再跳过确认前已结束、推进、改期、删除或身份变化的项；仍有效项
  恰好推进一次，新学习继续原子入档。共享草稿删除手动“刷新/查看最新”冲突提示，非 consent 的 409 自动
  读取服务端最新状态；仅在 confirmed/cancelled 时进入最新只读详情，否则恢复本地编辑并显示错误。
  后端 297 passed/4 skipped、前端 155 passed，质量、架构、静态与空库检查证据见本页 Last verified；
  Schema/API 响应形状未变，未上传或部署，原生视口/真机仍为 `NOT_RUN`。

- 2026-09-12 — `BUG-SPEC-20260912-MYSQL57-01 / ARCH-20260912-MYSQL57-01`：生产运行的托管数据库确认为腾讯
  CynosDB MySQL `5.7.18-cynos-2.1.14-log`，不支持窗口函数/CTE。Today/Todo/报表读路径的 `OVER()`
  投影改写为等价的“精确 COUNT + 预算前缀（<=121 行）+ 有界明细页”与“分组子查询聚合 + LIMIT 50 明细”，
  在 MySQL 5.7 与本地 SQLite 上均兼容，响应字段、稳定排序、分页、精确总数与必做/可选语义不变。已随后端
  发布上线并在生产 MySQL 5.7 正常服务；`ARC-015` 固化 5.7 能力下限，`TEST-STRATEGY.md` 将隔离 5.7
  受影响路径套件作为后续含 SQL 变更发布的阻断门禁（本次因未配置 `PUSH_KIDS_TEST_MYSQL_URL` 未在本地运行）。

- 2026-09-11 — `BUG-SPEC-20260911-PERF-01 / ARCH-20260911-READ-PERF-01 / FEC-20260911-READ-PERF-01`：
  Todo/dashboard 改为有界快照游标与精确总数，报表改为同范围 SQL 聚合并直接返回活动科目统计，活动记录
  和提交兼容数组增加有界续页，历史/Review/提交/知识/活动增长路径增加复合索引；请求边界新增脱敏的
  慢请求/大响应信号。SQLite 10k/50k 性能、查询预算、游标并发边界与 fresh MySQL 8.0.45 migration/
  `EXPLAIN` 已通过；生产备份、索引锁时长、云端阶段信号和体验版验收仍是发布门禁。

- 2026-09-11 — `SPEC-20260911-SETTINGS-PROFILE-MANAGER-POLISH-01 / DREV-20260911-SETTINGS-PROFILE-MANAGER-02`：
  学习档案面板改为姓名/年级两级信息，当前状态收为次级文字；块状“编辑”替换为透明 88rpx 铅笔点击区，
  新增入口并入列表。既有切换、编辑、归档恢复、viewer、limit、路由、权限和后端合同不变。验证为
  focused frontend 32 passed、全量 frontend 140 passed，ESLint、架构、小程序静态（630368 bytes）、
  图标幂等与 diff check 通过，真实 AppID preview 575988 bytes。三状态三视口 HTML fixture 已生成；
  PNG 与修改后原生三视口/iOS/Android 为 `NOT_RUN`。未上传/部署；后端 API、Schema 未修改。

- 2026-09-11 — `SPEC-20260911-SETTINGS-PROFILE-MANAGER-01 / DREV-20260911-SETTINGS-PROFILE-MANAGER-01`：
  设置页主内容删除重复学习档案区块，档案切换、编辑、归档恢复、添加和上限说明收敛到右上角面板；
  单孩子可打开，viewer 只可切换，无孩子空态保留，后端权限与生命周期合同不变。验证为 focused frontend
  32 passed、全量 frontend 140 passed，ESLint、架构、小程序静态（629228 bytes）和图标幂等通过，真实
  AppID preview 574991 bytes。三档 HTML fixture 已生成；PNG 与本修订原生三视口/iOS/Android 为
  `NOT_RUN`。未上传/部署；后端 API、Schema 未修改。

- 2026-09-11 — `SPEC-20260911-PRIMARY-NAV-BRAND-01 / DREV-20260911-PRIMARY-NAV-BRAND-01`：
  五个一级 Tab 逐页启用 custom navigation，共享 `components/primary-nav` 根据窗口与右上胶囊尺寸
  居中显示生成嫩芽图标 + “知芽”，平台 API 失败时回退为 20px 状态栏、44px 导航行和保守标题边距；
  尺寸变化时重新测量。内容区 `brand-head/.under-brand` 已删除，today/calendar/reports 的上下文信息
  移入 hero，详情与子流程页仍用原生导航。前端 138 passed，ESLint、架构、小程序静态（629240 bytes）
  与图标幂等通过；五页 320/390/430 近似 PNG 横向溢出 0，真实 AppID preview 574832 bytes，开发者工具
  iPhone 15 Pro Max 记录/设置页标题/胶囊无重叠且调试器 0 errors。完整原生三视口、字体放大及代表性 iOS/Android 真机
  为 `NOT_RUN`；未上传/部署，后端/API/Schema/业务状态未变。

- 2026-09-11 — `SPEC-20260911-TODAY-ACTIVITY-EMPTY-CTA-01 / DREV-20260911-TODAY-ACTIVITY-EMPTY-CTA-01`：
  当时今日页课外活动为 0 项时只显示“今天没有活动安排”，删除其下方重复的“添加日程”；普通主卡和
  首次引导态保留互斥入口，日程意图与活动数据合同不变。当前工作树前端 138 passed，ESLint、架构、
  小程序静态与图标幂等通过，真实 AppID preview 574832 bytes；三档 HTML fixture 已生成，PNG/原生
  三视口/iOS/Android 为 `NOT_RUN`。未上传/部署；后端 API、Schema 未修改。

- 2026-09-11 — `SPEC-20260911-RECORD-PHOTO-ADD-SOURCE-02 / DREV-20260911-RECORD-PHOTO-ADD-SOURCE-02`：
  首张和后续“+”统一调用微信原生媒体选择并同时开放拍摄/相册，解决首张拍摄后只能从相册追加的问题；
  支持连续多轮拍摄、相册多选、剩余额度与 9 张硬上限，取消/失败保留表单，上传中不重复打开。
  验证为前端 135 passed、ESLint、架构、小程序静态校验与图标幂等通过，真实 AppID preview
  573065 bytes；0/1/8/9 图三视口近似 fixture 已生成，原生来源面板、连续拍摄与 iOS/Android
  真机为 `NOT_RUN`。未上传/部署；后端 API、Schema 与既有照片提交流程未修改。

- 2026-09-11 — `SPEC-20260911-RECORD-SIMPLIFICATION-01 / DREV-20260911-RECORD-SIMPLIFICATION-01`：
  记录页删除“新增/历史”和“拍照/文字”切换，统一照片+学习内容表单并按是否含照片自动复用既有
  photo/manual 提交通路；空材料不请求，失败保留表单。历史移到页底默认折叠，viewer 与显式历史
  意图自动展开，既有筛选、分页、详情和来源语义不变。验证为前端 133 passed、ESLint、架构、
  小程序静态校验与图标生成幂等通过，真实 AppID preview 编译 572,709 bytes。320/390/430 近似截图
  已走查；开发者工具模拟器重载超时导致原生矩阵、键盘、字体放大与真机仍为 NOT_RUN；未上传/部署。
  后续用户原生截图发现提交栏与 TabBar/历史入口发生触控遮挡；记录页现用专属偏移避开 TabBar、安全区和
  中央凸起键，并用页面尾部占位保证历史入口能滚动到固定栏上方。全量前端仍为 133 passed，修复后
  preview 572,880 bytes；修复后的原生点击复验为 NOT_RUN，未上传/部署。

- 2026-09-11 — `BUG-017 / BUG-SPEC-20260911-01 / DREV-20260911-AI-SUMMARY-01`：模型生成的
  学习总结收紧为一句、最多 60 字且只描述本次实际内容；缺失科目/任务的排除说明由服务端语义校验
  拒绝，并通过既有脱敏代码有限重试，家长 500 字编辑合同与历史数据保持不变。记录详情删除部署运行时
  不可靠的 window/rank 反馈读取，改为最多 20 个 Review × 每项 `LIMIT 4` 的 family-scoped 稳定查询，
  保持每页 3 条 DTO、复习算法和客户端状态不变。验证：修复前新增摘要反例 5 failed / 正例 1 passed；
  修复后定向 unit/provider 24 passed、SQLite history 6 passed、隔离 MySQL 8 history 1 passed；全量后端
  271 passed / 3 optional skipped，当前工作树前端 132 passed，Ruff/format/Mypy、架构与小程序校验通过。
  默认全量命令受仓库 `.env` 提醒配置与 `tests` 导入路径污染，隔离配置后全绿。未执行真实 Ark、
  修复后云端请求或部署，因此当前线上 500 不得视为已消失。

- 2026-09-06 — `BUG-015 / BUG-SPEC-20260906-21 / DREV-20260906-REPORT-01`：删除报表四张概览卡
  不一致的跨 Tab、页内滚动和空值 Toast 路径，保留科目列表的明确下钻；API additive 增加四项共用的
  `overview_trends`，7/30/100 天都按 7 个连续近等宽时间桶求和，并以 `Asia/Shanghai` 今天作为
  上界。前端拒绝结构、日期或总量不一致的序列，旧服务端降级“暂无趋势”，真实新用户全零显示水平线。
  自动化证据：前端 109 passed、ESLint 通过；定向后端 13 passed；全量 Python 到报表后续旅程前
  212 passed / 2 skipped，唯一 E2E 失败发生在工作区既有 AI 匹配改动且未到达报表断言；ruff
  check/format（225 files）、mypy（68 files）、`ARCHITECTURE_VALID checked=2`、
  `MINIPROGRAM_VALID pages=14 source_bytes=606116`。320/390/430 近似 HTML 已生成，390 已视觉走查；
  微信开发者工具 CLI 本地编译预览成功，包体 545.7 KB（558772 bytes），未上传。报表页原生三视口与
  真机仍为 `NOT_RUN`，本轮未部署。

- 2026-09-06 — 云端验收状态更新：用户确认 `BHV-019` 原生/云端验收与 `BHV-020` 真实双参与者
  owner/metaid 测试通过；测试策略要求的真实双账号 owner 规则、metaid 解码和公网拒绝标记为 PASS。
  该证据只关闭对应 staging 安全测试，不关闭隐私/删除、备份恢复或真机视口门禁；Worker 状态只见
  `ADR-001 / TD-001`。

- 2026-09-06 — `FEAT-007 / SPEC-20260906-TRAVEL-02 / DREV-20260906-TRAVEL-01`：设置新增按孩子维护的
  每周出行安排；出行只进入日程投影（现含今日内嵌日程），不进入 dashboard、Todo、报表或活动练习。日程对 CalendarEvent、
  ActivitySchedule 与 TravelArrangement 的明确时段统一采用半开区间检测，并为冲突双方返回结构化
  对象与重叠分钟数。自动化已通过，原生三视口和 iOS/Android 仍为 `NOT_RUN`，本轮未部署。

- 2026-09-06 — `BUG-013 / BUG-SPEC-20260906-16`：多科目照片一次确认后按科目分别入档（迁移
  `20260906_0004` 把 `learning_records.submission_id` 的唯一约束降为普通索引，Alembic head 由
  `20260905_0003` 升至 `20260906_0004`，downgrade 遇到多记录数据会显式报错而不是丢数据）；
  新增确定性科目路由与 `consent_required` 同意闸门；待确认草稿可在记录详情页就地确认；
  活动图标按语义派生；报表指标可点；今日默认折叠复习与学习；云环境照片预览改用签发 HTTPS 地址、
  预览限额提至 120/min。API 全部新增字段可选、旧客户端不变。自动化证据：后端 171 passed / 2 skipped，
  ruff check + format（172 files）、mypy（55 files）、`ARCHITECTURE_VALID checked=2`，前端 78 passed、
  ESLint 通过、`validate_miniprogram.py pages=12 source_bytes=533311`、图标生成器幂等。
  三视口原生几何、真机与真实 Ark 多科目语义准确率仍为 `NOT_RUN`，本轮未部署；历史上已落库的
  合成科目名不做自动回改。

- 2026-09-06 — `SPEC-20260906-MULTI-CHILD-01`（FEAT-005）改变了本 Feature 的孩子上下文前提：一个家庭
  可以同时保留多个在用学习档案，孩子选择由小程序共享 `utils/child-context.js` 统一解析并在选中档案
  失效时回落；已归档档案的学习/科目/活动新增返回 409，但看板、报表、历史与原图仍可读。
  开通家庭不再必须创建孩子。孩子档案生命周期的权威现状见
  `docs/domain/features/FEAT-005-multi-child-profiles.md`；Alembic head 升至 `20260906_0005`（FEAT-005 的迁移在 review 合并时重链到 BUG-013 的
  `20260906_0004` 之后）。

- 2026-09-06 — `SPEC-20260906-PKDS-01`：小程序全部页面改为 PKDS-1.0 视觉与交互合同，新增只读
  记录详情页并把"可编辑草稿"与"只读记录"拆成两个路由；后端字段级新增 Todo 溯源、媒体稳定
  排序、知识点识别把握程度与证据、科目自定义标记，使界面上"为什么出现、来自哪张照片、
  这条草稿有多可靠、这个科目是谁加的"都能被解释而不是被猜测。新字段全部可空、历史数据允许
  `null`、界面缺字段时隐藏对应展示而不显示占位，因此对旧数据和旧客户端向后兼容。
  Alembic head 由 `20260905_0002` 升至 `20260905_0003`（含 downgrade 与回填测试）。
  自动化证据：后端 131 passed / 2 skipped，ruff / mypy / architecture check 通过，前端 59 passed、
  ESLint 通过、`validate_miniprogram.py pages=12`。三视口原生几何、字体放大、键盘态与真机
  弱网仍为 `NOT_RUN`，因此仍不满足公开发布门禁，本轮也未部署。

- `SPEC-HISTORY-20260905-01 / DREV-20260905-HISTORY-01`: 历史列表、复用只读详情、原始材料读取、
  复习反馈回看和今日/报表联通。本地后端 119 passed / 2 MySQL skipped；前端 58 passed；
  Ruff/Mypy/ESLint/架构/包体检查通过；DevTools preview 编译通过。原生三视口、云端双账号预览和部署未完成。

- `SPEC-20260831-08`: native five-Tab conversion, real local services, no runtime mock data,
  context-aware Doubao proposal, unified schedule and strict E2E/database validation.
- `DREV-20260830-03`: accepted HTML interaction artifact and source of the native conversion.
- `BUG-002`: developer-owned API URL and unambiguous backend-configured profile copy.
- `BUG-003 / BUG-SPEC-20260905-01`: keep UID 10001 and move the CloudBase/Docker internal port from 80
  to 8000 after the real cloud runtime rejected the privileged bind.
- `CLOUD-SPEC-20260903-03`: WeChat Cloud Hosting callContainer, trusted actor binding, MySQL/Alembic,
  private object-storage ticket/claim and single-instance staging Worker.
- `WX-API-BASELINE-20260905-01 / BUG-SPEC-20260905-02`: current `wx.*` inventory, minimum base-library
  recommendation and historical compatibility/permission/error/upload recovery proposal; rejected by the user on 2026-11-05, no longer pending implementation. See [closure](../../../specs/rejected/BUG-004-WECHAT-MINIPROGRAM-API-COMPATIBILITY.md).
- `BUG-005 / BUG-SPEC-20260905-03`: Worker 循环恢复、清理隔离、任务准备异常保护和执行器 readiness。
- `BUG-006 / BUG-SPEC-20260905-04`: 服务端活动分类边界，以及历史活动 Review 的读写和统计隔离。
- `BUG-007 / BUG-SPEC-20260905-05`: 六项 P2 修复（CR-010–015），上传恢复、UTC 时间、模型证据、
  完整文字、待处理分页和复习终态；前端增量 `DREV-20260905-P2-01`，真机验证仍待完成。
- `BUG-008/009 / BUG-SPEC-20260905-06/07`: AI上下文、重复材料/知识/Todo、保留复习进度、人工兜底
  和迟到结果保护；UI增量 `DREV-20260905-AI-01`。本次仅本地修改，验证与未运行项见BUG-009。
- `BUG-010 / BUG-SPEC-20260905-11 / DREV-20260905-UX-03`: 原生控件几何、设置目录、今日空态、
  拍照对齐、家庭详情、邀请申请及100天30项分页；本地实现与390 CUA完成，其他视口证据待补齐。
- `BUG-011 + BUG-012 / BUG-SPEC-20260905-14`: 安全阶段日志云端 INFO 路由、Worker 生命周期事件、
  Ark Key `SecretStr` 与 cloud+ark 启动门禁；本地回归通过，冻结白名单目录已灰度部署为
  `flask-ik19-008` 并达到 `normal`。尚未用新图片证明对象存储、Ark 与写回全链路成功；本 revision
  没有修改重试、租约、数据或 Worker 架构。
- `BUG-011 / BUG-SPEC-20260906-15`: 修复 MySQL `DATETIME` 精度导致的 lease 假冲突，并阻止过期
  running 任务突破 max_attempts；本地回归通过，灰度版本 `flask-ik19-009` 已达到 `normal`，
  新图片端到端 smoke 已进入待家长确认。
- `2026-09-06 release 010`: 远端前端样式基线与 BUG-011/BUG-012 本地修复已在 commit `72970f3`
  合并并推送；最小白名单后端版本 `flask-ik19-010` 已达到 `normal`。开发者工具五个主 Tab、
  320/390/430 视口和云数据加载通过且 0 console error；真机双账号、前端上传和全量切流仍为门禁。
  证据见[发布记录](../../deploy/releases/20260906-010.md)。
- BUG-010 后续截图回归：目录/星期/日历/FAB与报表切换条已继续修正，最新58项前端测试通过；390视觉与320部分复查。详见[回归证据](../../design/frontend/ui/BUG-010-20260905-layout-followup.md)，整体仍未完成真机矩阵或部署。
