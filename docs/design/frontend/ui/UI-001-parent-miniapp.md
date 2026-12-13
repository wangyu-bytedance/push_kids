# UI-001 — 家长端微信小程序

2026-12-13 · `UI-001-UI06-SETTINGS-EMPTY-01-LOCAL` · 已批准[日程设计06](../prototypes/DREV-20261212-UI-INTERACTION-06/FRONTEND-SPEC.md)及[设置空态设计01](../prototypes/DREV-20261213-SETTINGS-EMPTY-01/FRONTEND-SPEC.md)。当前日程右侧先添加、最右44×44折叠箭头，标题区与箭头共用同一展开态，viewer隐藏添加。设置无活跃档案移除居中大空态/第二大按钮，改为紧凑卡与单一建档主按钮；家庭、提醒、风格左对齐列表，归档与更多记录沿原入口，底栏和有档案分支保持。实现与六主题双视口原生、滚动可达性及未运行项见[本轮证据](../../../../specs/evidence/EVD-20261213-UI06-SETTINGS-EMPTY.md)。冻结测试快照全前端715项通过，不覆盖后续并行记录页增量；该快照源码1,544,773 B超出现行上限44,773 B，包体FAIL，未上传。此局部结果不替代下述Education宿主验证。

2026-12-13 · `UI-001-EDU-LOCAL-07` · [学习录入与教材补录设计](../snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/APPROVAL.md)已获批。[记录与确认页](../../../../specs/evidence/education-20261212/EDU-07/host-03/EVD.md)已在本地挂载既有学习批次、知识内容、题源与教材确认界面，默认关闭。[首轮评审](../../../../specs/evidence/education-20261212/REVIEW-EDU-07-IMPLEMENTATION-R1.md)发现编辑后查看题图再隐藏页面会报错，另有冲突后草稿、补录超时、收据比对、聚合考点、原版题源、动作权限和上海日问题。[HOST-04](../../../../specs/evidence/education-20261212/EDU-07/host-04/EVD.md)的[独立复评](../../../../specs/evidence/education-20261212/REVIEW-EDU-07-IMPLEMENTATION-R2.md)确认退出清理、考点分页与上海日原问题已修复。[HOST-05](../../../../specs/evidence/education-20261212/EDU-07/host-05/EVD.md)已在本地按当前成员、批次和卡片隔离冲突信息，补录超时后先用原键核对收据，已读的结果逐行比对。这些修正待独立复评。非当前版题源暂示不可用，不改挂新图。仅有汇总写权限无法判定归档草稿或单项操作。学习新批上传和执行未开放。现有手填、当天录入和草稿保护沿用 UI05。[HOST-04 源码包](../../../../specs/evidence/education-20261212/EDU-10/fec-source-01/MEASURE-01.md)超过现行上限 39,174 B。HOST-05 实测 1,542,966 B，超出 42,966 B。六主题双视口原生检查、真机和云交付待办。下列 UI05 记录只适用于原版本。

2026-12-12 · `UI-001-STATE-20261212-UI-INTERACTION-05-LOCAL`：[Spec05](../../../../specs/active/UI-20261212-INTERACTION-SIMPLIFICATION.md)与[DREV05组合设计](../prototypes/DREV-20261212-UI-INTERACTION-05/FRONTEND-SPEC.md)已由用户具名批准并本地实现。今日删除空态引导和已确认学习摘要；复习、日程、每日任务分别同式折叠，空日程默认收起，加载/失败不伪报0项。每日任务原有完成/撤销保留。未确认学习建议常驻卡删除，已批准待学及原弹层/恢复继续由原组件承载。学习与错题统一照片布局和「录入」主按钮；新建在首次有效录入取真实时刻并在同批重试中冻结，原历史时间不重写。本批错题的待核、待补图和已存题详情均在同页pk-sheet/mask查看，44px关闭、滚动正文及返回回执，底层aria-hidden且Tab隐藏。作答/错因未知可空；另行学习确认使用默认不勾选的独立sheet，打开时下层详情不渲染，取消或成功恢复原question/attempt详情。教材仅在设置逐科选择kebiao数据源版本，学期/分册由服务端派生，管理科目弹层使用统一关闭和主/次/危险按钮。本地验证以[本轮证据](../../../../specs/evidence/EVD-20261212-UI-INTERACTION-05.md)为准；原UI05冻结版本最终独立第三轮APPROVE、708组原生已登记，尚未上传，真机/读屏/实际键盘另验。04固定源及导出仅为05未变区域继承依据，04自身未获设计批准。

学习提交失败后的「直接填写学习」区分接受状态：结果未知的已发送批次以原payload/原key恢复准确ID，复用原批版本化人工接管，不依赖模型成功，不依据最新批次猜测；不能恢复时保留输入和具体错误，不另建。未发请求的本地失败，或409且精确code=`automatic_intake_disabled`的零接受拒收，才可直接进入原standalone人工路径。该拒收保留本批时间，清除自动授权并换新键，也可重试为待确认草稿；普通409、相同文案、断网和超时不解锁。[错误合同及后端定向证据](../../../../specs/evidence/EVD-20261212-UI-INTERACTION-05-AUTO-DISABLED.md)与[记录切片](../../../../specs/evidence/EVD-20261212-UI-INTERACTION-05-RECORDS.md)均不代替最终联调/独立复评。

2026-12-12 · `UI-001-STATE-20261212-UI-INTERACTION-04-PENDING`（04阶段历史）：[固定设计04](../prototypes/DREV-20261212-UI-INTERACTION-04/index.html)完成六主题/双视口导出但未批准；两条批注和未变区域已由上方05组合包接续。Spec04及架构原批准继续覆盖后端目录/学期已本地实现范围。[04执行记录](../../../../specs/evidence/EVD-20261212-UI-INTERACTION-04.md)仅作该版本证据。

2026-12-12 · `UI-001-20261212-3456-01` · 教材建议和保留编辑的两个宿主仍是确认页和历史详情。目前小程序未接入建议确认及 edit-draft 接口。旧保留操作重进仍会丢失修改，新待处理表单未新增保留入口。Spec05本批错题从同页题目详情sheet另行确认学习；其余教材建议、保留编辑及独立3B列表/详情的[设计与导出](../FRONTEND-DESIGN.md)仍待各自批准。未上传。

2026-12-12 · `UI-001-20261212-MISTAKES-02` · 本地验证中，未上传。标题和孩子选择下新增学习内容、错题切换，独立保留学习草稿。错题录入、按题回执、核对与纠正、列表和详情见 [UI-019](UI-019-mistake-notebook.md)。第二项为错题集。旅行日记入口保持在设置。

2026-12-12 · `UI-STATE-20261212-INTAKE-01` · [原已批设计](../../../../specs/evidence/EVD-20261212-INTAKE-DESIGNS-01.md)及[本地验证](../../../../specs/evidence/EVD-20261212-INTAKE-01.md)。当前记录页统一「录入」，按服务能力保留原自动/旧提案提交合同；初始并列人工大按钮由05移除，文字输入始终可用。失败后的人工入口遵守上方明确拒收/未知接受恢复规则，不把所有失败都解释为可另建。逐科教材由05服务端目录下拉替代自由填写。详情按输入版本切换旧提案与新保存结果，已保存、待处理、继续处理、失败重试及补充说明分别使用服务端状态。只读成员没有写操作。

今日复习卡显示知识与实际考点，材料及题目保留辅助入口。提交反馈后按服务端结果刷新，失效响应不改变新档案或新日期的页面。三项沿用现有六主题和原底栏，星际底栏保留浅色材质。本次 1、2、4 项不提供错题操作。[离线原生检查](../../../../specs/evidence/design-intake-20261212/native-audit-03.json)覆盖两档逻辑尺寸共 408 组，真机、读屏和键盘另验。下方历史版本记录只描述当时交付的页面。

2026-12-12 · `UI-STATE-20261212-TODAY-SCHEDULES-01` · [原DREV](../snapshots/UI-001/DREV-20261212-TODAY-SCHEDULES-01/APPROVAL.md) 已批准。当前按05显示复习、日程安排、每日任务三个独立折叠区，原学习摘要删除。日程展开后保留周条、选日期、回到今天和添加入口；添加不触发标题折叠。加载失败可单独重试，跨日保留草稿，编辑时收起底栏。旧日程路由仍转入今日面板。[第 5 项 Spec](../../../../specs/active/FEAT-001-TODAY-SCHEDULES.md) · [原本地验证，未上传](../../../../specs/evidence/EVD-20261212-TODAY-SCHEDULES-01.md)

2026-12-12 · `UI-STATE-20261212-NAVIGATION-6B` · 本地实现，未上传。[导航 Spec](../../../../specs/active/FEAT-001-NAVIGATION-SIMPLIFICATION.md) · [执行记录](../../../../specs/evidence/EVD-20261212-AI-MISTAKE-AND-NAV-01.md)。[DREV-20261212-NAVIGATION-01](../snapshots/UI-001/DREV-20261212-NAVIGATION-01/APPROVAL.md) 已批准。标题行固定为「记录」与右侧孩子选择。旅行日记位于设置底部「更多记录」，仅一行直达。点错题集的添加操作时，若学习表单尚未提交，确认后切换同时保留原文，取消则回错题集。今日和报表发起学习时切回学习内容，有未提交的错题时先确认。直接重选记录 Tab 保持原模式。

工程维护修订 `UI-ENG-20261211-UNUSED-CODE-01` 已本地删除无绑定的四个页面/控制器方法及孤立 `utils/family.js`，Todo卡仅纠正策略来源注释。AST核对确认其余JS语义保持，WXML/WXSS、页面/组件注册、主题与资源不变；原可见设计、交互和六主题双视口合同保持，不新增DREV。前端435项测试及六主题静态检查通过，完整记录见[本地证据](../../../../specs/evidence/EVD-20261211-UNUSED-CODE-CLEANUP.md)。新原生截图/节点、真机、读屏验收NOT_RUN；未上传，本地源码不再逐文件等同旧0.1.23包。[Spec01](../../../../specs/active/REFACTOR-20261211-UNUSED-CODE-CLEANUP.md)留active等待后续匹配交付。

今日数据状态 `UI-DATA-20261208-ADD-THREE-02` 已交付：旧规划服务只读复验原3complete+新增3pending，共30分钟；原卡片/题目服务3张卡/14题可读。不改客户端/接口，保留旧入口及全部六主题；HTTP/原生/真机/家长review本次NOT_RUN，SQL读取不替代屏幕验收。无新DREV/FEC或视口导出，Spec02 DONE/completed，旧Spec01过期零提交取消。[交付证据](../../../../specs/evidence/EVD-20261208-ADD-THREE-TODAY.md)

当前界面修订 `UI-STATE-20261207-REUSE-DETAILS-02`：按用户当时“不修改前端”的决定恢复原页面/模板，2026-12-07核验时全部209客户端文件与0.1.23上传清单逐SHA一致；该匹配为历史核验，不涵盖上方12月11日本地清理增量。旧卡片显示要点和考点名称；考点编辑表单保留判断规则/例子；已有题目页可读题干并展开答案/解析。只读卡片不新增独立rule/example区，报表不新增逐条入口。Spec01/DREV02增量仅曾本地实现及离线验收，现已保存补丁后撤出，未上传，不作为当前呈现；冻结设计与历史312状态组/120动作证据保留。该次核验无新增六主题/视口差异或前端发布，真实云端HTTP与真机验收NOT_RUN。[Spec02](../../../../specs/completed/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS.md) · [证据](../../../../specs/evidence/EVD-20261207-OLD-REVIEW-PATHS.md) · [历史设计](../snapshots/UI-001/DREV-20261207-REVIEW-DETAILS-02/APPROVAL.md)

数据验收修订 `UI-DATA-20261207-REVIEW-TODAY-01`：限定改期已生产交付。真实390×844微信运行态dashboard和题单200，今日计划3项/15分钟、题单3题succeeded，调用页面真实load后controller显示3项/15分钟且无页面错误。保存实际节点几何；目标截图因App.screenshot未实现且CUA窗口不可用为NOT_RUN，旧probe缓存页面不算本次证据，真机及完整题目内容待验。本次无前端diff，六主题/双视口新设计验收N/A。[Spec](../../../../specs/completed/OPS-20261207-REVIEW-PLAN-START-TODAY.md) · [证据](../../../../specs/evidence/EVD-20261207-REVIEW-START-TODAY.md)

数据验收修订 `UI-DATA-20261207-CATALOG-RESET-02`：生产清旧重建后，既有原生报表最近100天实际显示英语55/语文52/数学19，零次反馈；库存分页126唯一项、已替代0，历史3份目录登记与详情200。原生截图见本聊天私有证据。本次无页面、样式、交互、主题或客户端改动，现有Design/FEC保持，六主题/双视口新设计验收N/A；本次模拟器读取不替代真机或其他UI增量验收。[Spec02](../../../../specs/completed/OPS-20261207-CLEAN-REBUILD-LEARNING-CATALOG.md) · [执行证据](../../../../specs/evidence/EVD-20261207-CLEAN-REBUILD.md)

修订 `UI-STATE-20261115-KNOWLEDGE-EXAM-QUESTIONS-01`。新题库开启后，今日卡在知识点标题与操作之间展示「要点」「考点」，缺项显示「待补充」。草稿和已确认详情同样展示两层资料；草稿逐条编辑或移除，底部以一次操作确认学习。三个入口共用「查看题目」，题目按页展示，答案及解析按题展开，生成失败时在对应知识点下重试。题单入口仍位于「复习安排」的第一张卡之前，展示预先备好的建议题抽样。0.1.21 已通过两视口本地 API 联调，产品负责人确认已设为微信体验版。11月16日生产042题库能力关闭，当前048题库开启。用0.1.18～0.1.20的页面逻辑验证过开关开启后的原复习卡、来源和历史记录，真机待验。[批准设计](../snapshots/UI-001/DREV-20261115-KNOWLEDGE-EXAM-QUESTIONS-01/APPROVAL.md) · [版本并存验证](../../../../specs/evidence/client-0.1.21-upload/overlap-compatibility.json)

本地修订 `UI-STATE-20261114-TEXTBOOK-KNOWLEDGE-01` 在学习确认页与学习记录详情共用教材说明。每条相关知识或复习下可按需展开，显示查证级别、出处、总结、拓展与练习建议。家长在草稿中可编辑或移除说明，失败保留输入。历史详情显示本次保留的只读说明，可复制来源链接。两宿主使用原有六主题 token，随 [DREV-20261114-TEXTBOOK-KNOWLEDGE-01](../snapshots/UI-001/DREV-20261114-TEXTBOOK-KNOWLEDGE-01/APPROVAL.md) 实现。[原生和设备验证范围](../../../../specs/evidence/EVD-20261114-TEXTBOOK-KNOWLEDGE-01.md)

当前修订 `UI-STATE-20261108-CHILD-SWITCH-01` 按 [DESIGN-005 Spec01](../../../../specs/completed/DESIGN-005-CHILD-SWITCH-HEADER.md) 将五个 Tab 的孩子切换统一到标题行右侧。报表标准标题保持 24px 单行，副文案在下。原始风格的日程与报表插画以淡色背景装饰呈现。6A 后学习与旅行分别由各自页面提供孩子选择，保存中保留禁用语义。无孩子时隐藏入口，单孩子按原宿主规则展示。长昵称限制视觉宽度，完整名字保留在无障碍标签。六主题三档的 270 组原生布局通过。本修订随 0.1.20 开发版上传，真机和用户 Review 待验。[本地证据](../../../../specs/evidence/design005-20261108/README.md)

已交付修订 `UI-STATE-20261107-THEMES-03` 落地 [DESIGN-004 Spec01](../../../../specs/completed/DESIGN-004-HEADER-BLEND.md)。五个 Tab 共用无框渐变页头，横幅保留自然比例，内容独立叠放。详情和表单的标题位于插画上方，支持多行。其他主题缺图时恢复主题前景色。当时的记录菜单已在 6A 移除。390×844 与 430×932 共 216 组原生验证通过，随 0.1.19 开发上传。真机及用户 Review 待验。[版本证据](../../../../specs/evidence/client-release-20261108/README.md)

前序视觉修订 `UI-STATE-20261107-THEMES-02` 定义上传相机和装饰边界。原始上传装饰保留相机插画，五新主题使用本地相机图标和语义色。卡片与内嵌反馈减少装饰描边，控件、错误和危险状态保留边界。报表标题和记录自然比例现由上述页头遵守。[DREV09 批准清单](../snapshots/UI-001/DREV-20261106-UI-CONSISTENCY-09/APPROVAL.md) · [原调优证据](../../../../specs/evidence/design003-20261107/README.md)

当前呈现revision `UI-STATE-20261106-THEMES-01`：DESIGN-002 Spec08 / Architecture01与DREV08获用户“好的 按照以上方案落地”批准并实施。六主题覆盖17路由、五Tab、隔离组件及表单/弹层；设置底部列表在提醒与关于之间提供风格入口。候选/应用/取消、本机ID偏好、保存失败反馈和未知科目固定默认图标见[本轮证据](../../../quality/evidence/themes-20261106/README.md)。随 0.1.19 开发上传，Spec 已归档 DONE。

2026-11-06 前次交付修订 `UI-RELEASE-20261106-040-0.1.18-01`：[发布报告](../../../deploy/releases/20261106-fullstack-040-client-0.1.18.md)记录040 normal/100%、Schema0027，客户端0.1.18官方上传1,200,417字节并bump；尚未设体验版、提审或正式发布。93组原生状态节点/PNG保持；320/390确认框CUA视觉和取消已补，430原证据保持。工作日两处实际HTTP保存/回填、摘要及来源跳转经原生AX观察PASS；合成SQLite及私有三文件配置例外独立记录，设备/可访问性仍NOT_RUN。固定40 v2自动40/40不等于家长内容通过，原37/40 FAIL保持。当前批准DREV不变，后续平台和设备验收独立。

2026-11-05辅助验收后端合同revision `UI-STATE-20261105-SYSTEM-ONE-03`：[Spec06](../../../../specs/completed/BUG-036-SYSTEM-ONE-ACCEPTANCE.md)获批本地实现。原Pro生成后，Lite疑点按条目合并到既有proposal.uncertainties；不可用/跳过也只加人工核对提示。原条目、证据及历史关联保留，所有草稿仍由家长编辑/删除/确认，不显示自动合格或自动入库。内部_quality_acceptance不进入公开提案。Spec05分类/关系新路由已清退，旧覆盖草稿仅兼容读取。本任务不改页面、组件、表单、样式、DREV/FEC或视口矩阵；现有原生页面兼容性检查与未运行项在[本轮EVD](../../../../specs/evidence/EVD-20261105-BUG036-SYSTEMONE06.md)单列，不以静态检查冒充原生验收。后端合同已由040交付，内容由家长独立review；不新增前端结构。

2026-11-05工作日revision `UI-STATE-20261105-WORKDAY-COPY-03`：用户批准[备注减法Spec01](../../../../specs/completed/FEAT-001-WORKDAY-COPY-CLEANUP.md)及[DREV03](../prototypes/DREV-20261105-WORKDAY-03/FRONTEND-SPEC.md)后，活动/日程编辑表单只保留原模式、字段、必要系列修改后果及操作，删除法定规则/覆盖年份两种备注，设置仍有时间摘要。日程真实缺覆盖在结果区显示一次“工作日安排待更新”，今日在活动分区原状态位置显示同一短状态；其他已知日程继续展示，未知无内容不另渲染空态或空正文容器。短状态14px，原控件/关闭/保存/移除44px下限保持。三模式、逐日草稿、转换确认、起始日、活动来源定位、只读/保存中/失败恢复继续沿用DREV02。DREV03源与24张HTML导出冻结；[当前EVD](../../../../specs/evidence/EVD-20261105-WORKDAY-COPY-01.md)单独记录本次自动化/原生/设备边界，DREV02的359/48历史证据不代验。本增量已由0.1.18上传，Spec DONE/completed，设备/可访问性待验。

2026-11-05后端合同revision `UI-STATE-20261105-KNOWLEDGE-SUCCESS-01`：[Spec04](../../../../specs/completed/BUG-036-FIXED40-SUCCESS-REPAIR.md)获批准，本地13/16修正单份来源核验、技能/对象边界与空结果终态。草稿字段、明确retry、家长确认和页面/组件/样式/交互/DREV/FEC/视口矩阵保持，新原生/真机验收N/A；040已覆盖本后端增量，Spec DONE/completed。[本轮EVD](../../../../specs/evidence/EVD-20261105-BUG036-SUCCESS04.md)与私有真实材料报告供家长review，生成成功不等于内容通过。

2026-11-01缓存OPS批准后发布结果：[灰度停止记录](../../../deploy/releases/20261101-knowledge-cache-gray-blocked.md)。
两份验证工具只作格式维护、无生产UI改动，349前端/ESLint/设计policy/17页检查通过；
冻结10/13 fixed40质量34/40FAIL，未创建GRAY，当时线上仍039/100%；当前040由独立全栈OPS交付继承实现，旧候选不能冒称已部署。
OPS BLOCKED/active；本任务没有前端upload、DREV更新或新原生/真机验收，既有UI状态和独立BUG-037证据保持。

2026-11-01后端内容/缓存历史基线：[内容Spec03](../../../../specs/completed/BUG-036-SOURCE-GROUNDED-CONTENT-REPAIR.md)本地12/15继承[缓存Spec02](../../../../specs/completed/BUG-036-CHECKPOINT-RETRY-STRATEGY.md)政策。最终质量否决或历史复用不确定立即失败；家长从原重试入口明确触发后刷新合并/审查/历史语义并保留有效提取。原图及完整输出参与后端核验，草稿仍展示原公开证据/置信度字段，不新增页面或交互。组件、表单、样式、DREV/FEC和视口矩阵无本任务变更，未执行新原生/设备验收。该轮评测时无后端云交付，当前合同已由040继承交付；[12证据](../../../../specs/evidence/EVD-20261101-BUG036-CONTENT03-ACCEPTANCE.md)原30严格9PASS＋1正确拒绝、补充0/3、边界7/10，内容FAIL及资源/审计PARTIAL独立保留，不补记UI或设备通过。

既有旅行内容精简 revision `UI-STATE-20261101-TRAVEL-ENTRY-CLEANUP-08-CLIENT-UPLOADED`：[入口Spec01/Architecture01/DREV01](../../../../specs/completed/FEAT-012-TRAVEL-ENTRY-CLEANUP.md)共享删除两入口，实际草稿/历史/学习手动保持。168份冻结客户端0.1.17已官方上传1,191,019字节并bump；42组原生/局部动作/微信健康保持自动证据，用户本轮确认照片回看/分页与双家庭非owner门禁。旅行三Spec DONE/completed，设备/内容缺项及体验/提审/正式发布NOT_RUN独立；BUG-037工作区两份页脚修改未入此包。[当前上传](../../../deploy/releases/20261101-client-0.1.17-upload.md)为实际阶段。

编辑计划当前已上传revision `UI-STATE-20261101-REPORT-FOOTER-TIPS-03-NATIVE`：
[BUG-037 Spec01](../../../../specs/completed/BUG-037-REPORT-FOOTER-TIPS.md)与
[DREV01](../prototypes/DREV-20261101-REPORT-FOOTER-TIPS-01/FRONTEND-SPEC.md)已获明确批准并实现。
共享条目分页为Flex同排等宽按钮、64px居中页码和8px两侧间距；科目目录双列等宽。
禁用透明底/细描边，≥44px热区、14px文字；删除/预算提示迁移专用view/text，
左右16px、上下12px内边距，14px/21px左对齐、单行垂直居中，完整文案和礼貌播报保留。
349项/静态与原430双宿主16组方法/状态/尾部检查PASS；
用户解锁后的齐套03包含320/390/430双宿主144组PNG/节点，0几何失败、逐图解码/SHA匹配；
真实触摸/设备/大字/读屏NOT_RUN，官方无线真机码已生成，等待手机扫码。
本Spec168份冻结生产源＋两份批准替换的官方preview成功1,192,127字节，手机未连接/未扫码。
原分页掉行未在基线复现，提示padding=0已复现；现由0.1.18上传，Spec DONE/completed。
当前几何和边界见[齐套03](../../../quality/evidence/REPORT-FOOTER-TIPS-NATIVE-COMPLETE-20261101.md)，原01/02保持历史结果，模拟器/HTML不抵扣真机验收。

2026-10-26开发归档（历史；旅行三项2026-11-01交付见本页当前正文）：已交付037后端/0.1.16客户端所覆盖的需求按用户批准规则标记开发DONE，验收缺项独立保留；后续BUG-035和旅行导入精简尚未交付，继续active。当前归档和待验入口见[Spec状态清单](../../../../specs/STATUS.md)，依据为[治理Spec](../../../../specs/completed/GOV-002-CLOUD-DELIVERY-DEVELOPMENT-COMPLETION.md)。本轮不改产品合同、测试结论、设计或发布阶段。

当前旅行导入revision `UI-STATE-20261025-TRAVEL-DIRECT-IMPORT-01`获批实现已随0.1.17开发上传，Spec DONE/completed；直接相册/取消零写/选择忙态保护、上传实际进度/重试与AI仅已有设置保持。原349项/15组原生及430实际导入证据保留，本轮两宿主真实取消恢复另验，五Tab/学习合同不变。设备/EXIF/完整内容缺项见[原证据](../../../quality/evidence/travel-import-simplification-20261025/README.md)。

旅行BUG-035：[Spec01/Architecture01/DREV01](../../../../specs/completed/BUG-035-TRAVEL-DIARY-END-TO-END.md)获批并实施，当时由 records 协调离开保护，6A 由独立足迹页处理选图/选点/保存，学习输入和五Tab保持。2026-10-25的347前端/42组原生/430隔离动作、设置恢复及真实六六三草稿/城市“大连”/未知日期/0正式、重试和409结果保留原范围；[原证据](../../../quality/evidence/travel-diary-e2e-20261025/README.md)。该修复已由039/0.1.17交付，2026-11-06 全栈包为040/0.1.18；真实日期/正式确认、新focus定向云、真机/可访问性仍待补。此前UI-DELIVERY-0.1.16-01已开发上传，未体验/提审/正式发布，不含本修复。

2026-10-24旅行局部增量，revision UI-STATE-20261025-FOOTPRINTS-TIMELINE-02：[BUG-034 Spec01/Architecture01](../../../../specs/completed/BUG-034-FOOTPRINTS-CONTROLS-TIMELINE.md)及DREV01获批本地实施，内嵌旅行页复用学习btn/seg胶囊与原日期倒序/游标，照片显示HH:mm/时刻未知，手动无伪图。records协调、学习输入/明确学习意图及五Tab合同不改。335项/320与390及430原生54组和390实际点击通过，2026-10-25补齐430，真机/用户验收开放；[本轮证据](../../../quality/evidence/footprints-timeline-20261024/README.md)，已随0.1.16开发上传。

2026-10-24运行证据revision LATEST-037-01：Schema0025、获批CRUD readiness修复后的037 normal/100%，完整真实AppID本地客户端已打开，useCloud/env/service正确；20项真实微信GET全200，含新年级/建议读取。用户正式写入、真机和内容验收未执行；本轮前端源码/设计未改、未上传，下述UI原生/设备验收保持原边界。[本轮记录](../../../deploy/releases/20261024-latest-backend-test-deployment.md)。

- 2026-10-24标题约束，revision `UI-STATE-20261024-SUGGESTION-TITLE-04`：用户明确批准[Title Limit Spec01 / Architecture01](../../../../specs/completed/FEAT-004-SUGGESTION-TITLE-LIMIT.md)/[DREV04](../prototypes/DREV-20261024-TODAY-LEARNING-04/FRONTEND-SPEC.md)，已本地实现。新生成/重新编辑标题trim后1–20码点、无内部换行；编辑显示n/20和14px字段错误，超限保留输入、定位标题、零PATCH。保留DREV02/03字体、按钮及布局，旧120字完整读取/审批/待学记录/删除兼容，重新编辑须精简；maxlength=120仅为输入防护。33张批准导出冻结；前端332项、三视口39态原生节点/截图及独立复核通过，[本轮证据](../../../quality/evidence/SUGGESTION-TITLE-IMPLEMENTATION-20261024.md)列明真机/实际键盘/读屏/系统大字体缺口。Spec completed/DONE（验收待补），实施时未上传；现已随0.1.16开发上传，未体验/审核/正式发布。

- 2026-10-24旅行减法，revision `UI-STATE-20261024-FOOTPRINTS-MINIMAL-02`：用户明确批准Spec01/DREV01，内嵌/原足迹页共享精简实现；重复身份标题及常驻次要入口删除，统计右侧44px更多进原生菜单；设置正文随单开关收高。工程文案附加条款已合并；最终331项前端、三尺寸27态原生及430实际菜单操作通过，[当前原生/设备边界](../../../quality/evidence/footprints-minimal-20261024/README.md)独立记录，不复用旧51组。Spec开发DONE并归档，验收待补，实施时未上传；现已随0.1.16开发上传，未体验/审核/正式发布。

- 2026-10-24今日学习卡片，revision `UI-STATE-20261024-TODAY-CARD-03`：[Visibility Spec01](../../../../specs/completed/FEAT-004-TODAY-CARD-VISIBILITY.md)/[DREV03](../prototypes/DREV-20261024-TODAY-LEARNING-03/FRONTEND-SPEC.md)已明确批准并本地实现，VERIFYING。没有内容/进行中或恢复操作时整个区域隐藏且不占位；组件继续挂载。实际建议/待学使用17px衬线分区标题、16px复习卡标题、14px正文及胶囊按钮，去掉口号；任务优先、viewer只读任务，进度/失败/删除恢复有入口，网络失败保留重试。63张批准设计导出冻结；当前前端327项及320/390/430三视口81组原生通过，真实设备/可访问性与独立复核待补，详见[本轮证据](../../../quality/evidence/TODAY-CARD-IMPLEMENTATION-20261024.md)。该卡片范围未改DREV02弹层；当前标题合同另由DREV04覆盖，历史45组不能冒充新卡片取证。

- 2026-10-24当前年级弹窗，revision `UI-STATE-20261024-ANNUAL-GRADE-05`：[精简Spec01](../../../../specs/completed/FEAT-013-GRADE-DIALOG-SIMPLIFICATION.md) / [DREV02](../prototypes/DREV-20261024-ANNUAL-GRADE-PROMOTION-02/FRONTEND-SPEC.md)获用户“继续”批准并本地实现，只保留孩子名标题、年级选择和并排“稍后 / 确认”。错误/冲突按需显示一行提示，保存中全组禁用，最新态只展示正式年级与“继续”。选择只改草稿，全部会话/共享/并发规则保持；最终327项前端/53项定向、三尺寸51组原生及实际选级/重试/稍后通过，真实设备/可访问性及全业务原生端到端边界见[本轮证据](../../../quality/evidence/GRADE-DIALOG-SIMPLIFICATION-IMPLEMENTATION-20261024.md)。33张批准设计导出冻结；旧DREV01弹窗呈现由本增量替代，档案表单不变，实施时未上传；现已随0.1.16开发上传，未体验/审核/正式发布。

- 2026-10-24建议弹层，revision `UI-STATE-20261024-SUGGESTION-SHEET-02`：[Spec01](../../../../specs/completed/FEAT-004-SUGGESTION-SHEET-REFINEMENT.md) / [DREV02](../prototypes/DREV-20261024-TODAY-LEARNING-02/FRONTEND-SPEC.md)已批准并本地实现。直接显示具体标题、科目/预计时间和简短AI标识；主确认独占一行，编辑/换项44px等宽并排且间隔8px，暂缓全宽居中。提交等待全组/关闭禁用，失败保留内容可同键重试；超过60字的完整标题/元信息在30vh区域滚动，关闭和底部固定。84张设计导出与三视口45组原生几何分别通过，真机、实际键盘/读屏/系统大字体待验。旧DREV01仅本次范围标记Superseded by，源/快照不改，详见[实现证据](../../../quality/evidence/SUGGESTION-SHEET-IMPLEMENTATION-20261024.md)。

- 2026-10-24今日本地增量：两份Spec04及`DREV-20261024-TODAY-LEARNING-01`已批准，建议弹层呈现由上方DREV02替代。`components/today-learning`位于今日摘要后、复习前，展示单项提案、编辑/换项/今日暂缓、家长批准待学、删除后重生、实际文字/时间及部分/完成；采纳不写已学事实。viewer可读已批准任务且无写入口。Todo提前项显示原计划日期，跳过保留原日期；未知selection_kind禁反馈。弹层隐藏背景导航；加载、年级核对、孩子/来源/续订/删除弹层期间不消费学习建议自动提示。切孩子/家庭/角色或离页作废迟到回调并停止有界轮询。原DREV01的390十二态是历史证据；当前建议相关三视口45组见上方，今日完整26态、复习组合、键盘/读屏和真机仍待补。默认关闭、实施时未上传；现已随0.1.16开发上传，未体验/审核/正式发布，详见[本轮证据](../../../quality/evidence/TODAY-LEARNING-IMPLEMENTATION-20261024.md)。

- 2026-10-24本地年级确认，revision `UI-STATE-20261024-ANNUAL-GRADE-03`：[Spec02 / Architecture02](../../../../specs/completed/FEAT-013-ANNUAL-GRADE-PROMOTION.md)及[DREV01](../prototypes/DREV-20261024-ANNUAL-GRADE-PROMOTION-01/FRONTEND-SPEC.md)获用户“好的 按照这个方案落地”批准。五Tab承载同一独立弹窗，当前孩子优先、不切全局孩子；前台会话去重，稍后继续下一位，原生picker改级、提交防重、失败保留、冲突读取最新，已有弹层/输入（含报表筛选）时等待。恢复在用档案安全刷新，归档/确认失效旧在途候选。显示时背景aria-hidden且导航隐藏，关闭恢复。宿主通知经微任务发送，按钮用局部样式覆盖平台默认缩宽。313项前端及定向53项、独立评审通过；[本轮证据](../../../quality/evidence/ANNUAL-GRADE-IMPLEMENTATION-20261024.md)记录三视口51组呈现及三尺寸picker/档案检查，修复后原生端到端、真机与可访问性待补，Spec completed/DONE（验收待补），实施时未上传；现已随0.1.16开发上传，未体验/审核/正式发布。

- 2026-10-24历史记录入口（由 6A 取代），revision `UI-STATE-20261024-RECORD-ENTRY-01`：`BUG-SPEC-20261024-RECORD-ENTRY-05 / DREV-20261024-RECORD-ENTRY-01`获用户「可以」批准并本地实现。保留品牌和五Tab，标题下方200px/两项48px菜单，外部点击/滚动/离页收起；菜单不隐藏Tab，旅行照片/编辑面板仍隐藏Tab。右侧复用纸色child-chip、首字头像和细箭头，单孩子无箭头、长名整块换行。明确学习入口通过原保护回学习并续接跨代意图，普通Tab保留类型和未提交学习表单。旅行移除日期筛选，默认全部并有界续看，导入改内容下方唯一48px普通按钮。详见[UI-018](UI-018-child-photo-footprints.md)和[本轮验证](../../../quality/evidence/record-entry-20261024/README.md)；历史87份不抵扣当前diff。Spec开发DONE并归档，验收待补，真机未验收，实施时未上传；现已随0.1.16开发上传，未体验/审核/正式发布。

- 2026-10-20本地增量，revision `UI-STATE-20261020-SUPERSEDED-REVIEW-01-LOCAL`：Spec02及[DREV01](../prototypes/DREV-20261020-SUPERSEDED-REVIEW-01/FRONTEND-SPEC.md)获用户批准并实现；[21张设计导出与SHA清单](../snapshots/UI-001/DREV-20261020-SUPERSEDED-REVIEW-01/APPROVAL.md)保持冻结。复习目录独立页和报表内嵌共享「参与复习 / 已替代」筛选，默认normal；切换清空分页/过滤并隔离迟到响应。已替代项只看科目/次数、真实历史、承接关系和原学习记录；菜单仅删除，只读无管理动作，无恢复或联动删除。前端265项通过；完整原生三视口/截图及iOS/Android验收待补，HTML不抵扣。对应界面已随0.1.16开发上传，见[本轮证据](../../../quality/evidence/AUTO-SUPERSEDED-REVIEW-20261020.md)。

- 2026-10-18历史增量，revision `UI-STATE-20261018-PHOTO-FOOTPRINTS-01`：当时使用“孩子足迹”提示条跳转，曾被2026-10-23标题入口替代，6A 从设置进入；全归档仍可进入旅行并显式查看归档孩子。导入/核对/三视图合同见[UI-018](UI-018-child-photo-footprints.md)。Spec04/Architecture03已获实施批准，DREV01冻结；完整验收未完成，未上传/部署。下方条目保留各自历史增量状态。

- 2026-10-17本地增量：`SPEC-20261017-NOTIFICATION-AUTO-RENEWAL-01 / DREV-20261017-NOTIFICATION-AUTO-RENEWAL-01`获用户“按照这个方案落地”批准并实现。今日成功complete后可显示首次说明，只有显式开启才启用；遮罩/离开说明尝试保存暂不开启。面板显示时隐藏底部导航并标记背景aria-hidden，关闭恢复导航；自动授权结果不额外Toast。只在点击同步链尝试新鲜候选，失败独立于复习保存。代码与设计的本次增量见[实现证据](../../../quality/evidence/NOTIFICATION-AUTO-RENEWAL-IMPLEMENTATION-20261017.md)，真机/读屏及独立评审未完成，实施时未上传；现已随0.1.16开发上传，未体验/审核/正式发布；当前revision为UI-STATE-20261017-NOTIFICATION-AUTO-RENEWAL-01。

- 2026-10-16服务端复习保序修复：`BUG-SPEC-20261016-REVIEW-SUBJECT-ORDER-01`已实现，冻结镜像HTTP回归通过；原计划反馈后仍按原科目顺序展示，空科目组才消失。灰度031已normal但0%流量，定向smoke/全量待人工完成；旧030仍100%。小程序代码/设计未改，FDB/FEC及批准快照保持；前端244项通过，无新原生/真机验收。见[证据](../../../quality/evidence/REVIEW-SUBJECT-ORDER-20261016.md)与[发布记录](../../../deploy/releases/20261016-review-subject-order-backend.md)。

- 2026-10-15学科管理最新增量：SPEC-20261014-SUBJECT-MANAGEMENT-01 / DREV-20261014-SUBJECT-MANAGEMENT-01已批准并本地实现。学科行以整行箭头打开管理半屏，底部“移出此科目”经确认才生效，移出保留学习记录；未加入基础科目面板显示“加入此科目”。只读及受限项无操作箭头；错误保留面板可重试。替代旧行尾加入/移出按钮及基础科目无确认的操作。已随0.1.16开发上传，开发DONE；当前验证见 [本轮证据](../../../quality/evidence/SUBJECT-MANAGEMENT-20261015.md)。

- 2026-10-15历史按钮/分页：SPEC-20261014-ACTION-PAGER-CONSISTENCY-02 / DREV-20261014-ACTION-PAGER-CONSISTENCY-02当时实现每日任务完成/撤销无阴影胶囊及编辑计划三列Grid、科目双列和透明禁用。每日任务范围继续有效；当前编辑计划分页由上方BUG-037本地Flex接管。原243项/430原生11态部分验证及当时缺项保持历史结果；0.1.16已开发上传、原Spec DONE/completed，不能作为BUG-037云交付。证据docs/quality/evidence/ACTION-PAGER-CONSISTENCY-20261015.md。

- 2026-10-13最新设置增量：SPEC-20261013-SETTINGS-CONSISTENCY-01 / DREV-20261013-SETTINGS-CONSISTENCY-01批准并实现；在学科目统一活动式单列行；每日任务独立书本/时钟装饰、整行编辑、添加候选半屏，预设需保存。取代科目三列、任务常驻预设/独立编辑/内联表单描述。239项测试、静态/设计/架构与430原生八态通过；源码5837d59随0.1.15开发上传成功（1027271字节），未体验/提审/正式发布；320/390原生、完整截图、真机待验收。证据docs/quality/evidence/SETTINGS-CONSISTENCY-20261013.md。

- 2026-10-13背景全面接入：设置科目/活动/出行不同插画与纸面背景；每日任务同款背景和列表、紧随活动之后；报表顶部成长记录插画和统一卡片背景。Spec SPEC-20261013-CARD-BACKGROUNDS-01 / Design DREV-20261013-CARD-BACKGROUNDS-01。238测试、静态校验及1017670字节CLI预览包通过，三视口HTML仅辅助；原生/真机/用户验收待补，已随0.1.16开发上传。证据docs/quality/evidence/CARD-BACKGROUNDS-20261013.md；本增量取代上文“设置/报表背景未接入”的历史事实。

- 2026-10-13报表展开区本地增量：`SPEC-20261013-REPORT-PANELS-01 / DREV-20261013-REPORT-PANELS-01` 已批准并实现；历史平铺分隔、计划明确「调整」、顶部与底部收起，两区独立展开。外层继承统一pk-card背景，不覆盖并行卡片美化。236项测试及三视口36态原生数字几何通过；完整截图、字体放大及真机待补；已随0.1.14开发上传，未设体验版/正式版。证据：`docs/quality/evidence/REPORT-PANELS-20261013.md`。

- 2026-10-13历史视觉增量：记录标题卡书本插画、空上传相机插画及日程台历插画使用统一纸面渐变；Design `DREV-20261013-RECORD-CALENDAR-ILLUSTRATIONS-01` 已批准。2026-10-23记录装饰标题卡被标题类型切换替代，空上传相机和日程插画继续保留。历史233项测试及验收范围见 `docs/quality/evidence/RECORD-CALENDAR-ILLUSTRATIONS-20261013.md`，不代验本次修改。

- Status: `CURRENT / BACKEND_040_NORMAL_100_PERCENT / DEVELOPMENT_VERSION_0.1.18_UPLOADED / VERIFICATION_PENDING`
- Release status: 当前040 normal/100%、Schema0027、PUBLIC关闭；客户端0.1.18官方上传1,200,417字节并bump。BUG-033/037、工作日与备注减法匹配交付并DONE；[当前证据](../../../deploy/releases/20261106-fullstack-040-client-0.1.18.md)分别记录原生主路径、设备/内容缺项。尚未设体验版、提审或正式发布。
- Related Feature: `FEAT-001`
- Local report disclosures: `SPEC-20261011-REPORT-DISCLOSURES-01 / DREV-20261011-REPORT-DISCLOSURES-01` 已获用户批准并本地实现。
  报表科目统计后依次为「历史记录」「编辑计划」两张默认收起的卡，课外活动投入在其后；展开分别复用完整有界历史和条目清单，互不覆盖。原独立条目页标题同步改为「编辑计划」；记录页保留新增及待处理入口，历史列表移出。12张设计快照及SHA、前端自动化和三视口四状态微信原生数字几何已通过；开发版本 `0.1.13` 已上传，iOS/Android真机未验收，未设体验版/正式版。证据：`docs/quality/evidence/REPORT-DISCLOSURES-20261011.md`、`docs/deploy/releases/20261011-report-disclosures-frontend.md`。
- Local review-inventory redesign under verification: `SPEC-20261010-REVIEW-INVENTORY-REDESIGN-01 / DREV-20261010-REVIEW-INVENTORY-02` 已获用户批准并本地实现。
  当时原生导航保留唯一“复习条目”标题（2026-10-11 已改为「编辑计划」）；时间双日、科目/次数下拉分别占一层筛选；时间/次数按科目折叠、单科为扁平分隔清单。条目保留完整标题、真实次数、最近复习、建议/家长日期、今日安排状态和44×44就近菜单。科目翻页不再暗中切换当前科目。
  前端216项、设计SHA、静态与320/390/430十组微信原生数字矩形通过；320次数展开和390时间视图已人工看图。该客户端实现随 `0.1.13` 开发版本上传；iOS/Android真机与风险状态补充证据仍待完成，未设体验版/正式版。证据：`docs/quality/evidence/REVIEW-INVENTORY-REDESIGN-20261010.md`。
- Settings activity order: `SPEC-20261010-ACTIVITY-WEEKDAY-ORDER-02 / DREV-20261010-ACTIVITY-WEEKDAY-ORDER-01`
  用户2026-10-10批准，已本地实现首时段星期、开始时间升序，缺少有效星期或时段排最后，同键保序。
  WXML/WXSS、布局、图标、文案及交互结构完全不变；排序后点击仍按新列表索引编辑正确活动。
  213项前端测试及静态检查通过，该排序随 `0.1.13` 开发版本上传；原生三视口证据待补，未设体验版/正式版。
  证据：`docs/quality/evidence/ACTIVITY-WEEKDAY-ORDER-20261010.md`。
- Historical grouped-card revision superseded locally by the 2026-10-10 redesign: `SPEC-20261007-REVIEW-GROUP-CARDS-05 / DREV-20261007-REVIEW-GROUP-CARDS-01` 曾获用户批准并在本地小程序实现。
  时间/科目/次数视图将当前有界页按科目聚合为可折叠组卡；条目右侧固定 44×44px 的“…”就近打开操作菜单，指定次数仅在用户输入后显示具体数字。
  筛选用日期两列、科目和次数三列的等宽按钮，第四个科目按同列宽度换行。320×568、390×844、430×932 微信原生数字矩形共 12 组（含菜单）审计通过；320/430 原生截图和390 CUA模拟器画面已人工检查。
  前端 207 passed、静态检查通过；新版 DREV 快照仍为 AWAITING_EXPORT，iOS/Android真机未验收；该分组版曾随中间客户端交付，当前由后续获批重设计接管。详见 `specs/completed/FEAT-001-REVIEW-INVENTORY-GROUPED-CARDS.md`。
- Fair-review local revision: `DREV-20261007-FAIR-REVIEW-01 / SPEC-20261007-FAIR-REVIEW-01` 已获批准。
  今日移除策略说明和等待总数；条目分别显示建议复习日/家长安排日期和今日已安排/等待安排等状态。
  旧API显示“计划日期/安排状态待更新”；200项前端测试及静态检查通过，39张设计导出及hash通过。
  原实施阶段微信preview通过，669664字节；对应策略/界面现已随037/0.1.16交付，未体验/审核/正式发布。
  后端性能修复与相关迁移已交付；原生三视口及iOS/Android待用户验收。证据：`docs/quality/evidence/FAIR-REVIEW-PROJECTION-20261007.md`。
  下文旧“到期”条目日期展示由本地本修订替代。
- Baseline: `FDB-20260913-04`
- Engineering contract: `FEC-20261007-NATIVE-GEOMETRY-02`
- Design revision: `DREV-20261001-RECORD-VOICE-INLINE-03`（记录页紧凑输入框内嵌麦克风；仅本地验证）
- Current-state revision: `UI-STATE-20261031-TRAVEL-ENTRY-CLEANUP-03-RELEASE-VERIFY`
- Review management design/spec: `DREV-20261006-REVIEW-MANAGEMENT-03 / SPEC-20261006-REVIEW-MANAGEMENT-03`，
  用户于2026-10-06“落地并实现”批准；原生页面已随0.1.16开发上传，开发DONE；DREV03导出/原生三视口/真机尚未验收。
  新页`pages/review-inventory/index`从报表区间前进入；单科目录无“全部”，与日期一致的下划线选择。
  次数全部/0/1/2/3直接选择；指定次数数字弹层确定才应用、取消保留，非法值留在表单内。
  条目显示实际次数/最近复习/到期，调整菜单提高/降低优先级，红色删除需确认；viewer/归档只读。
  翻页替换至多50行；科目目录后页刷新或调整后保留当前科目。
  云bootstrap后确定权限，家庭/孩子切换清除旧行并丢弃迟到响应。验证见`docs/quality/evidence/REVIEW-MANAGEMENT-20261006.md`。
- Today design revision: `DREV-20261006-SOURCE-DELETE-01`，用户于2026-10-06批准；实现已随037/0.1.16交付，完整验收待补。
- Today Spec: `specs/completed/FEAT-001-PRECISE-SOURCE-AND-KNOWLEDGE-DELETION.md`
  revision `SPEC-20261006-SOURCE-DELETE-02`；原生三视口及iOS/Android验收尚未完成。
- Related Spec: `specs/completed/BUG-025-REVIEW-ONLY-CONFIRM-SUBJECT.md` revision `BUG-SPEC-20260919-REVIEW-ONLY-CONFIRM-01`
  （前序：`specs/completed/BUG-023-TODAY-REVIEW-SOURCE-MATERIAL.md` revision `BUG-SPEC-20260919-REVIEW-SOURCE-01`；
  `SPEC-20260911-SETTINGS-PROFILE-MANAGER-01`、`SPEC-20260911-PRIMARY-NAV-BRAND-01`、`SPEC-20260911-TODAY-ACTIVITY-EMPTY-CTA-01`、`SPEC-20260911-RECORD-PHOTO-ADD-SOURCE-02`、`SPEC-20260911-RECORD-SIMPLIFICATION-01`、`BUG-SPEC-20260911-01`）
- Last verified: 2026-10-02（语音输入专项 13 passed、全量前端 184 passed、后端 389 passed / 5 optional skipped，
  ESLint、小程序静态 15 pages/685412 bytes、Ruff check/format、Mypy、架构与设计证据均通过；真实 AppID
  preview 634.8 KB / 650045 bytes 通过且未上传。开发者工具本地调用麦克风授权返回 `errno 112`：目标
  AppID 的隐私保护指引尚未对运行态生效；管理员补充麦克风信息后清除 compile/network 缓存复测仍返回
  `errno 112`，因此授权与 iOS/Android 真机矩阵继续等待指引审核/生效。此前共享确认映射：
  修复前专项 9 passed / 1 failed，
  修复后专项 10 passed、全量前端 170 passed、ESLint、小程序静态 15 pages/667593 bytes、架构与设计策略
  均通过；没有布局、文案、控件或视觉变化。真实 AppID preview PASS，包体 603182 bytes / 589.0 KB，
  `0.1.12` 开发版本已上传；原生320×568/390×844/430×932节点几何、字体放大、iOS/Android仍为NOT_RUN）
- Screen-level spec: `docs/design/frontend/prototypes/DREV-20260919-TODAY-SOURCE-MATERIAL-01/FRONTEND-SPEC.md`
- Reference screens: `docs/design/frontend/prototypes/DREV-20260906-PKDS-01/screenshots/`（39 屏）
- Intermediate artifact: `docs/design/frontend/prototypes/DREV-20260830-03/index.html`（设计历史）
- Design evidence governance: `GOV-SPEC-LOCAL-DESIGN-EVIDENCE-20260913-01`; former Figma anchor is historical only

## Current information architecture

原生微信小程序面向家长，采用五个一级 Tab。五个一级页面逐页使用 `navigationStyle: custom`，由共享
`components/primary-nav` 按状态栏与右上胶囊几何渲染居中的“嫩芽图标 + 知芽”；内容区不再重复产品名，
直接从句子式 hero 与紧凑孩子切换器开始。今日日期、日程周范围和报表统计边界作为 hero 次级文本保留。
二级页面（确认、记录详情、家庭、提醒等）不使用该组件，继续保留微信原生标题、返回按钮与返回手势。

| Tab | Hero 标题 | Current responsibility |
|---|---|---|
| 今日 | 今天，也慢慢来 | 复习、日程、每日任务分别折叠；已批准待学及待确认/失败提示；未来安排在报表「编辑计划」查看 |
| 错题集 | 错题集 | 科目、知识点和整理状态筛选、查看详情、原图与作答、切换到记录页添加错题 |
| 记录 | 记录 | 默认学习内容，保留照片、文字、语音和待处理入口。错题模式独立填写和核对。完整学习历史在报表 |
| 报表 | 一点一滴，看得见 | 7/30/100 天只读概览与固定 7 点趋势微图、组件内30天分页的复习紧迫度与活跃度、可下钻科目记录；科目之后依次为默认收起的历史记录、编辑计划，课外活动投入在最后 |
| 设置 | 按你们的节奏来 | 三项基础学科、手动添加的其他科目与课外活动、活动安排、出行安排、家庭成员入口及末尾「更多记录 → 旅行日记」 |

学习流程的深层页面分成两类责任：`pages/submission/confirm` 是**可编辑草稿**的独立入口（从新增流程
或通知进入），`pages/record-detail` 承载**记录详情**——已入档为只读态，待确认态则在同页就地编辑并确认，
不再要求家长再跳一层。只读部分共用 `pages/submission/detail.js` 的 mixin 与 `detail.wxml` 模板，
可编辑草稿部分共用 `pages/submission/draft.js|wxml|wxss`，因此两个入口的文案与行为逐字一致。
另有活动练习记录页。产品 UI 不编辑服务地址、不展示账号占位；这些由后台配置或后续微信身份版本负责。

## State and interaction contract

- 每个远程页面有 loading、empty、content 和可重试 error；不会用示例卡片填空。
- AI 状态使用真实命名阶段，不显示虚构完成百分比；失败保留提交并可重试或人工录入，
  排队/分析中也可人工录入。进入表单不取消Job，提交成功才由服务端停止原任务。
- 图片可单张拍摄、相册一次多选和多次追加，统一 9 张上限；一次提交只创建一个分析任务。
- Job 创建前中断的多图批次显示“补传照片/取消”，零照片显示“等待上传照片”且不轮询。
  已有照片还可“继续分析”。补传选图后进入共享批次预览，确认「上传照片」再沿原草稿及批次票
  标识上传。失败可重试，草稿照片状态已变化时刷新后重新选择。
- 记录页不再显示“新增/历史”和“拍照/文字”两组切换。照片入口与学习内容输入始终同屏；有照片走
  既有照片批次，无照片但有文字走既有 manual submission，两者皆空时只做本地校验且不发请求。
- 学习内容框高度为 184rpx，右下角内嵌 88rpx（44px）麦克风热区。按住录音、松开转写、上滑
  80rpx 取消；首次授权后提示重新按住，不在旧手势上自动开录。识别结果追加到同一可编辑文字框，
  超过 4000 字时保留原文并进入独立可编辑的待加入态。录音/转写期间阻止重复录音和提交；失败、
  无语音、拒绝权限、离页、切孩子和迟到回调均保留现有表单，手动文字始终可用。
- 空照片状态和已有照片后的“+”共享微信原生拍摄与相册入口。选图后进入「添加照片」预览页，
  准备好后点「添加照片」回到学习表单，可继续拍摄或多选，各轮共享 9 张上限。选图或批次取消、
  空返回及失败保留已有照片、学习内容和时间。
- 预览页逐张显示本批图片，默认整图。可拖动四角或精确调整四条边，应用后显示「已裁剪」。
  「取消裁剪」回到预览，微信原生返回退出本批。读取与导出期间禁用主要操作，生成失败保留选区。
  修订 `UI-STATE-20261130-LEARNING-PHOTO-CROP-02` 随 0.1.22 开发版交付。三张缩略图在批准视口内完整可见，滑杆和拖拽共用选区。两档六主题均通过模拟器检查，真机和可访问性待验。
  [批准设计](../snapshots/UI-001/DREV-20261130-LEARNING-PHOTO-CROP-01/APPROVAL.md) · [实现与原生证据](../../../../specs/evidence/EVD-20261130-LEARNING-PHOTO-CROP-01.md)
  修订 `UI-STATE-20261130-LEARNING-PHOTO-CROP-03` 随 0.1.23 开发版交付。工具栏和底部按钮的文字垂直居中，保留 44px 和 48px 最小高度。本次通过 390×844 原始风格精确调整场景，其他原生视口、主题和场景未运行。[定向证据](../../../../specs/evidence/crop-button-alignment-20261130/README.md)
- 历史位于报表科目学习记录之后，首次进入、切孩子和重新进入时默认收起，只读取待处理数量；展开、待处理入口或
  今日/报表显式历史意图才读取完整列表。viewer 无新增权限，展开后为只读历史。
- 历史按服务端筛选、每页 20 条，前后分页保持有界渲染。
  待处理/全部可见时轮询；服务器返回全量范围的分析标志，不因分析项在后页而停止轮询；已确认历史不轮询。
- 历史详情先显示正式总结和本次知识，原始材料与复习反馈按需展开；已确认/取消不出现编辑确认按钮。
  待处理详情可补传、继续分析、人工录入、重试或确认后取消；人工表单和既有确认逻辑保留。
- AI 自动生成的学习总结只显示一句、不超过 60 字且只描述本次实际学习/练习内容；不展示“没有某任务”
  “不包含某科”“未涉及某内容”等缺失项说明。该限制只约束模型草稿，家长仍可按既有 500 字合同编辑，
  已确认历史不自动重写。
- 原始材料展开后最多并发下载两张照片，缩略图点击重新鉴权取得实际上传的版本；临时引用/文件在退出时清理，
  无图、图片删除、权限失效和网络失败分别呈现；搜索文字不进入 URL。真实云端预览仍待验证。
- 云环境的照片预览直接使用服务端签发的短期 HTTPS 地址（`<image>` / `previewImage` 不受 request
  合法域名限制，`wx.downloadFile` 受限），本地联调仍走带身份的容器下载并落临时文件；远端地址
  不做 unlink。图片自身的 load/error 也会落到状态上，失败只影响该张照片。
- 报表科目、待处理入口进入报表内同一历史折叠区，日期/科目意图只消费一次；今日已确认学习摘要入口已移除，列表返回保留条件与页码。
  详情可查看每个知识的当前计划与每页 3 条反馈，到期时跳回今日；浏览材料不记为完成复习。
- AI 草稿可编辑；“确认”是创建正式记录、知识和复习项的唯一入口。待确认记录在记录详情页直接编辑确认，
  确认页与详情页共用同一份草稿实现，不存在两套编辑逻辑。
- 新草稿把识别结果明确呈现为“新知识 / 今日复习 / 历史复习”：标签只读，不要求家长选择分类；
  每项同时写明确认后是新增知识还是推进既有复习。取消复习关联时，本次内容保留为可编辑的新知识，
  后续复习日期仍由服务端确认事务计算。
- 一次提交跨多个科目时，草稿按服务端 `subject_groups` 分组展示“科目归类”：每组可整体换科目，
  单个知识点也可单独换科目；确认后每个科目各生成一条学习记录，不会出现“数学、语文”这类合成科目。
- 科目名不在孩子的科目列表里时该组显示提醒，并要求家长明确回答“新增这个科目吗”；未回答时确认
  返回 `consent_required`，界面用弹窗再问一次，草稿与输入保留，不静默创建科目。
- 草稿展示知识点的置信度文字、照片编号/家长文字证据及总体不确定项；缺证据的旧草稿/家长
  新增点明确提示核对原始材料。证据仅供核对，不代表模型判定掌握。
- 教材说明默认收起，来源可复制；「教材待核对」提供状态提示。更改知识对象、科目或类型时隐藏失配说明，
  保留有效说明的文字编辑状态。编辑确认后显示「家长编辑」。手填及无说明旧稿沿用现有表单。
- 关联已有知识显示复用/保留进度说明，并可取消关联；改名/类型会解除该点关联，改科目会清空
  全部关联和Todo匹配。科目选择只提供有效learning项，并允许输入新学习科目。
- 人工表单保留完整原文与实际发生时间；原文超过500字时要求另写总结，不静默截断；不显示
  AI置信度或证据，不自动匹配Todo。保存失败保留输入和可见错误，保存中防重复操作。
- 重复材料提示放入“需要核对”；Todo匹配显示证据。确认前已经完成、推进、改期、删除或身份事实变化的
  原始匹配由服务端安全跳过，不会再次推进，也不阻断其余学习保存。确认遇到终态冲突时页面立即自动读取
  并展示最新只读详情，不再显示“刷新会离开当前编辑的草稿/查看最新”；仍未进入终态或读取失败时保留编辑
  和页内错误，不假成功。
- 今日从 Dashboard 读取复习、已确认学习、活动完成标记和建议，从独立日程接口读取所选日时间线。新后端存在 `review_selection` 时，复习数量、
  分钟和卡片取服务端日计划；初始provisional_empty可因正式库存代次变化重判，已有过任务或处理过的计划完成后只减少，不补题。本地服务端保序修复后，
  科目顺序由原计划该科最早ordinal决定，已反馈项仍提供锚点；同科仍有待复习项时位置不变，无待复习项
  才移除该组，其余组保持相对顺序。此保证不扩展到删除/手动改期改变原计划行集合。未选到当日计划的到期项
  只显示低压力的后续安排数量。旧后端缺少该字段时继续使用原 Todo 兼容路径，不承诺稳定计划。
  复习、日程和每日任务独立折叠；日程排在复习和每日任务之间，学习摘要不再渲染。
  本地 `DREV-20261012-DAILY-TASKS-01` 实现：复习、每日任务按完整剩余计数默认展开，空或全部完成收起；
  日程按已知所选日条数默认展开，空日收起，未知或读取失败只显示对应状态；添加按钮独立且展开编辑时不隐藏输入。未来安排不强制打开今日复习。活动以实际记录判断，时间已过不算完成。
  手动选择只保留本次浏览，离开、刷新、切孩子/家庭或跨日重算；不读取旧todaySections偏好。
- Dashboard 只取得最多 20 条 Todo 和全量精确计数；用户沿用现有“还有 N 项 · 展开”动作时只追加
  一个服务端游标页，不自动下载完整积压。孩子、日期或加载代次变化会废弃迟到响应；续页失败保留
  已加载内容并允许重试，重复游标项不会重复渲染。
- Dashboard 同时只嵌入最近未来日期的 5 个 learning Review，准确显示该日总项数和预计分钟；“还有
  N 项”每次最多追加 20 项。未来卡只有可选的来源记录跳转，没有完成、反馈或带练操作；长知识名称
  完整折行。字段明确为 `null` 才显示“暂无后续安排”，旧服务端缺字段时只陈述今天没有到期内容。
- 设置页不展示或编辑每日复习预算；当前服务端默认值继续用于 required/optional 分组。
- 设置页每日任务提供阅读、跳绳、练字、户外运动快捷候选，以及自定义、编辑、删除。
  名称1～30字符、时长1～180整数分钟、每孩子最多20项；候选不自动保存，失败保留输入，pending禁止重复提交。
  今日提供完成/撤销及完成数，viewer只读；请求失败保留事实。设计源与审批manifest见对应DREV目录，
  三视口基础原生证据见 `docs/quality/evidence/daily-tasks-20261012/`；完整状态矩阵和真机键盘待补；对应实现已随037/0.1.16交付。
- 设置页有在用孩子时不在主内容重复展示学习档案列表；右上角孩子胶囊始终可打开统一档案面板，
  档案行以姓名/年级两级信息为主，“当前使用”为次级文字；可写成员通过透明 88rpx 铅笔点击区编辑，
  新增是列表末尾动作行，归档恢复与上限说明保持独立。viewer 只显示切换；无在用孩子时继续由页面
  空态提供首次建档和归档恢复入口。
- 设置主页固定展示数学、语文、英语及真实已添加项；其他科目和课外活动从候选目录或自定义名称显式添加。打开或取消添加/提醒弹层不写数据。
- 日程区单独区分当天无安排与全周无安排，周标记未齐或工作日覆盖不足时不宣称整周为空。
  主卡、引导和空态均不重复放置添加日程按钮。旧页的创建意图每次进入只消费一次。
- ActivitySchedule 是设置和今日日程的统一来源；固定安排必须有开始/结束时间。
- 今日日程选中当天时还显示不与固定日程重复的柔性活动建议；活动提醒可直接移除。
- 当前 Todo 不再请求通用“带练提示”，也不显示“出现原因”。每个知识点可显示最多两行的已确认
  evidence 摘要；存在 `source_submission_id` 时显示“查看原始内容”，在 Today 当前页底部弹层读取
  对应提交和图片index的唯一照片，不跳历史页、不生成新的 review 文案。纯文字来源保留原文；
  混合照片来源不展示整批文字。照片标注“照片 N · 对应照片”，不把筛选后的下标当原编号。
- Today 原始材料弹层启用 `submission-materials.exactSource`，只鉴权/下载匹配照片；未知、非法或
  无匹配索引显示“未关联具体照片”。同提交切换index会重新加载，离页清除临时引用并丢弃迟到回调。
  410/权限/网络失败有错误与重试状态。历史详情保留默认的整批、最多两张缩略图并发模式。
- 更多菜单在“今天先跳过”下新增“删除记录”，只对可写成员和带knowledge_id的当前知识显示。
  确认弹层说明删除知识关联、复习与反馈，保留原图、原总结和同批其他知识；取消零请求、提交防重，
  失败保留卡片与错误，成功刷新计数；切孩子或离页不接收旧删除回调。无乐观删除。
- Todo“完成”胶囊视觉高64rpx，包装层有效热区至少88rpx；pending、disabled、更多反馈和失败回滚
  行为不变。
- Todo 的主观反馈在卡片内展开，选项旁写明对复习安排的影响；文案与服务端确定性策略一一对应
  （reinforce = 退一步、明天再出现；partial = 下一轮间隔取一半；defer = 普通到期项同一步明天再出现，提前安排项保留原到期日）。
- 日程卡点击编辑；每周/工作日重复日程修改整个对应系列，工作日日期为系列起始日。活动来源回设置定位安排。结束时间早于当前时刻后统一灰显。
- 设置页是出行安排的唯一写入口；日程点击出行会回到设置并定位该项。出行也在今日的日程区可见，不进入 dashboard 或练习。
  日程中任意明确时段相交时，冲突双方以危险色、文字原因、冲突对象和重叠分钟数共同提示；端点相接不冲突。
- 报表范围切换会重新请求 7/30/100 天数据并回到第1屏；100天在组件内部按30/30/30/10左右分页，页面根容器不横向移动。
- 报表活动科目行直接消费 `report.activity_subjects`，不再额外下载原始活动记录和完整科目目录后在
  客户端重算。字段缺失的旧服务端显示“明细暂不可用”，不拿截断样本伪造完整统计。
- 报表四个概览指标是 2×2 独立描边的只读卡片，不带按钮角色、箭头、按压态或点击路径。数字右侧
  固定显示 7 点趋势：7 天逐日，30/100 天按 7 个连续近等宽时间桶求和；完整零序列显示水平线，
  缺失或无效字段显示“暂无趋势”。科目列表行仍是带当前区间筛选的明确下钻入口。
- 紧迫度同时显示数字/勾与颜色，活跃度同时保留次数语义，颜色不是唯一信息。
- 孩子切换器和折叠箭头都使用 CSS 矢量 chevron，不使用字体字形 `⌄`。
- Todo 仍兼容服务端来源提交、日期、轮次和间隔字段，但不再渲染“为什么出现”。Planning 从首次确认
  evidence 安全投影可空 `source_summary/source_image_index`；坏 JSON、空摘要或无来源时只隐藏对应
  摘要/入口，Todo 本体与反馈操作保持可用。
- 知识点的置信度一律表述为"AI 识别把握程度"，并附"仅供核对、不代表模型判定掌握"的说明。
- 原始材料按服务端 `sort_order` 升序渲染，照片编号稳定，重复进入顺序不变。
- 设置页固定展示基础三科，可在管理面板加入或经二次确认移出；其他科目只允许 canRemove 的自定义项移出。移出不删除学习记录；只读成员无操作入口。
- 今日页与记录页都会用最新的待处理数更新"记录" Tab 徽标，两者不会互相覆盖出不一致的数字。
- 需要远程数据的页面统一开启原生下拉刷新；弱网失败时保留已加载内容并显示页内可重试错误条，不清空为空态。
- 报表区间和历史筛选条件按 childId 持久化在本地偏好中，不进入请求 URL；今日四分区和报表「历史记录」「编辑计划」展开态不持久化，今日按实时事实重算默认值，报表两区每次进入和切孩子均收起。
- 界面文案只写**后果**与**边界**，不写操作说明。控件自身表达可用性：可点的行有 chevron 或按钮角色，
  可多选的星期格有选中态，分页由 swiper 圆点表达。因此不再出现「点击切换」「可多选」
  「左右滑动查看」「可下钻」「点击可查看原图」「打开可以修改资料或归档」这类提示。
  必须保留的说明是：确认才入档、照片仅供核对不用于展示分享、出行只显示在日程不生成待办、
  编辑重复日程会作用于整个每周或工作日系列。工作日的法定判定是排期规则，不再作为编辑表单备注；真实缺覆盖仅在受影响结果显示一次短状态。
- 出行安排的边界只在设置页出行卡片副标题声明一次（「只显示在日程，不生成待办」），
  新增/编辑半屏不再重复同一句话。
- 报表紧迫度图用色块图例（「数字：当天待复习」「已全部通过」）替代原来的三行阅读说明，
  颜色仍不是唯一信息载体。

## Visual system

当前视觉系统以PKDS-2.0原始风格为基础，按DESIGN-002 Spec08 / Architecture01增加成长花园、星际探索、深海夜色、海洋、科技五种风格。DREV06规定五主题全界面方向，DREV08规定设置底部入口与选择面板。六主题随 0.1.19 开发上传。[版本证据](../../../../specs/evidence/client-release-20261108/README.md)

共享背景增量revision `UI-VISUAL-20261021-HERO-ARC-01`：已按获批
[BUG-SPEC-20261021-HERO-ARC-01](../../../../specs/completed/BUG-030-HERO-BACKGROUND-ARC.md) /
[DREV-20261021-HERO-ARC-REMOVAL-01](../prototypes/DREV-20261021-HERO-ARC-REMOVAL-01/FRONTEND-SPEC.md)
在本地删除今日正常/引导、日程、记录、报表及设置四张共享卡片右下角的细弧线。
原纸面渐变、插画、控件与交互保留；本轮验证与验收缺口见[质量证据](../../../quality/evidence/HERO-ARC-REMOVAL-20261021.md)。
本增量已随0.1.16开发上传并开发DONE；未体验/审核/正式发布，原验收缺项独立保留。

原始风格方向是暖白纸面 `#FAF7F0`（卡片 `#FFFDF8`）、松绿主色 `#1F5B45`、嫩芽成长色 `#7FA65C`、
提醒赭石 `#A9762A`、异常陶土 `#A85742`。阴影大而淡，卡片像纸叠在纸上；标题使用衬线族
（`Songti SC` / `Noto Serif SC`）制造纸感，正文用系统中文无衬线，数字统一 tabular-nums。
信息依靠排版和留白建立层级，不采用儿童游戏化、排行榜、玻璃拟态或企业 BI 密集卡片。
底部半屏层使用统一 handle、标题、关闭和主操作；今日的日程从面板标题行的“添加”打开。

PKDS-2.0 相对 PKDS-1.0 的可见变化：

- 底部 TabBar 为半透明毛玻璃底栏 + 中央凸起的「记录」主键（拍照即主操作），徽标显示待处理数。
- 今日页首屏是"安排环"：12 刻度按 必做 / 有余力 / 未占用 三态着色，中心是「N 项 今日到期」。
  它只描述今天到期复习的构成，不是完成率、不是评分。
- Todo 卡片左侧有主色轨区分"建议完成 / 可选"；「其他反馈」在卡片内展开面板，
  三个选项各自标注对下次复习的影响（明天再出现一次 / 间隔取一半 / 今天不再提醒）。
  不再使用系统 ActionSheet。
- 确认页用「AI 草稿 · 待确认」虚线印章持续标注草稿态，人工录入用 `.stamp.manual`。
- 确认页科目字段只有一个决定点：命中已在学科目时显示 picker + 「换成新科目」；
  新科目态显示输入框 + 「选已在学的科目」。
- 报表第一段标题是「接下来的复习压力」，只陈述待复习数量与是否已全部通过，不含能力评价词。
- 原生自定义 TabBar 是独立图层，页面内 `fixed` 半屏无法遮住它，因此 `.pk-sheet` 默认预留
  TabBar 高度；非 Tab 页用 `.pk-sheet.plain` 收回这段预留。
- 五个一级页面由 `primary-nav` 在导航中央显示 `theme-icon(sprout, nav) + 知芽`，状态栏、胶囊与尺寸变化均由
  同一组件测量并提供保守回退；内容区旧 `brand-head/.under-brand` 已删除。品牌继续复用生成图标体系，
  不引入位图 logo、emoji 或文字符号；深页仍由原生导航负责返回语义。

实现分三层且方向单一：

| 层 | 文件 | 职责 |
|---|---|---|
| token | `apps/miniprogram/presentation/theme/registry.js` → `styles/tokens.wxss` | 六主题语义色/资源/形状/字体唯一源；生成首屏值与兼容别名 |
| 原子/组件 | `apps/miniprogram/styles/atoms.wxss` | Card / Hero / Section / Button / Pill / SubMark / Confidence / Notice / Segmented / Chips / 表单 / RowList / Timeline / WeekStrip / FAB / Metrics / PhotoUploader / 浮层四件套 / 空态 / 骨架 |
| 图标 | `components/theme-icon` + `presentation/theme/glyphs.js` | 49个共享glyph（24×24，stroke1.8），路径仅生成一次；语义tone随主题绘制，不再生成六组颜色副本；平台回退PNG保留 |
| 主题材质 | `presentation/theme/header-art.wxml` + `styles/theme.wxss` | 共用页头画面、主题底色渐变与缺图前景回退；有限卡片形状与主题文字角色 |
| 页面 | `pages/*/**.wxss` | 只写本页特有几何，不重复定义 token |

`apps/miniprogram/utils/ui.js` 承担纯展示派生（科目色/首字标记、活动图标映射、置信度档位、反馈文案、
月日格式、复习原因文案、本地偏好读写），不发请求、不持有业务状态；这是为了满足 WXML 不支持
方法调用的平台约束。共享圆角由registry的已批准角色控制；图标不允许使用emoji或文字符号。
课外活动图标由 `activityIcon(name)` 按名称关键字包含匹配派生（游泳/乒乓球/篮球/羽毛球/
足球/网球/棋/钢琴/音乐/舞蹈/武术/书法/绘画/机器人/编程各自一个图标），家长自建且命中不了的活动
使用当前主题固定默认图标（书本/嫩芽/小星球/罗盘星/贝壳/芯片）；页面派生语义名称交由theme-icon绘制。自建科目同样使用主题默认图标。

## Responsive and accessibility

Agent 竖屏检查按[GOV-004](../../../../specs/completed/GOV-004-AGENT-DEVICE-CHECK-MATRIX.md)批准的[当前矩阵](../FRONTEND-DESIGN.md#9-视口与适配)覆盖六主题。触控目标不小于 44px；长内容垂直滚动；
普通业务页面不使用横向滚动；七天、报表范围、基础科目和活动星期均在当前视口完整显示。关键状态有文字语义，表单保留输入，错误不只
依靠 Toast。图片不进入本地存储或日志。云环境 JSON 统一走 `wx.cloud.callContainer`，图片按
服务端 ticket 使用 `wx.cloud.uploadFile` 后 claim；页面不持久化 fileID 或 OpenID。

## Implementation and current evidence

| Contract | Path/evidence | Result |
|---|---|---|
| shell/tokens | `apps/miniprogram/app.*`, `apps/miniprogram/styles/*` | five exact tabs; PKDS-2.0 三层样式 |
| pages | `apps/miniprogram/pages` | 15 pages validated；五个一级页 custom brand nav，深页 native nav |
| display helpers | `apps/miniprogram/utils/ui.js` | 纯函数，无网络与业务状态 |
| icons | `tools/gen_icon_styles.py` | 重跑产物 diff 为空（幂等） |
| API/config | `utils/api.js`, `utils/cloud-media.js`, `config.js` | cloud env/service + callContainer + server-issued upload path；local fallback retained |
| JS behavior | `tests/frontend` | 184 passed；新增语音权限、长按/上滑/松开、取消、迟到回调、错误脱敏、跨孩子隔离、4000 字边界及既有回归；拒绝无效的 `app.json permission["scope.record"]` 声明 |
| bounded remote reads | `tests/frontend/bounded-read-pagination.test.js` | Todo 与 upcoming first/next/stale/dedup/error state、Report no-raw-waterfall contract passed |
| static package | `tools/validate_miniprogram.py` | `MINIPROGRAM_VALID pages=15 source_bytes=685412`; no WXML method calls |
| lint | ESLint | passed |
| WeChat DevTools | registered AppID preview + local authorization | 语音修订 preview 634.8 KB / 650045 bytes 通过、未上传；记录页与框内麦克风已渲染；授权返回 `errno 112 / api scope is not declared in the privacy agreement`，等待管理员补充隐私声明 |
| changed-sheet approximate viewports | `dist/ui-preview/settings-sheet*-vp*.html` | sheet/viewer/limit 的 320/390/430 共 9 个 HTML fixture 已生成；PNG 因缺少 Playwright Chromium executable 未运行，不替代原生几何 |
| WeChat platform API audit | `WECHAT-MINIPROGRAM-API-BASELINE.md` | historical BUG-004 compatibility/error-recovery proposal REJECTED by the user on 2026-11-05; no implementation or acceptance claimed |

The accepted HTML version remains a design-history artifact. It is not loaded by the Mini Program and does
not provide runtime data.

BUG-007 增量执行了真实页面 JS 的 Node VM 测试（等待上传无轮询、同草稿续传、票槽复用、
分页后轮询继续/页面保留、低置信度证据展示）。原生开发者工具已查看，当前显示“当前微信用户
尚未绑定家庭”，未进入受影响页面；没有修改云身份或真实数据。因此 320×568、390×844、
430×932 的实际渲染/交互验收和真机弱网测试仍为 NOT_RUN，不将源码/VM 测试称为视觉通过。
记录操作区允许换行、按钮至少 44px；证据长文本折行，沿用现有 notice/card 样式。

BUG-010 本地实现已通过微信开发者工具 registered AppID preview 编译，并通过 automator 在
iPhone 12/13 (Pro)、390×844、DPR 3、SDK 3.16.2 下采集今日、日程、记录、报表、设置、家庭
成员和申请空态截图。证据确认7日、3档报表、3基础科目完整，圆形与拍照操作居中；
期间再次发现并修复三科溢出、刷新按钮椭圆和线上旧后端邀请列表405拖垮成员页。320/430、
字体放大、键盘、真机和双账号仍为 `NOT_RUN`，因此当前修复不能描述为完成全矩阵验收或已部署。

## Known deviation / release gate

Cloud transport and upload wrappers have automated coverage, but real `callContainer`、storage owner rule、
camera authorization、weak-network resume and iOS/Android evidence are not claimed. They are mandatory before
the experience build is accepted. The separate minimum-version, capability, permission, error and upload-recovery
proposal [BUG-004](../../../../specs/rejected/BUG-004-WECHAT-MINIPROGRAM-API-COMPATIBILITY.md) was rejected by the user on 2026-11-05 and is no longer pending implementation. This closure adds no runtime or device-acceptance evidence.

## Change references

- 2026-10-16 — `BUG-SPEC-20261016-REVIEW-SUBJECT-ORDER-01`恢复既有稳定计划的服务端科目组序；无新DREV，自动化与发布阶段见[本轮证据](../../../quality/evidence/REVIEW-SUBJECT-ORDER-20261016.md)。

- 2026-10-06 — `SPEC-20261006-SOURCE-DELETE-02 / DREV-20261006-SOURCE-DELETE-01`：Today单图来源与删除
  确认已实现；195项frontend tests与656208-byte微信preview通过。原生隔离副本遇插件41002，
  三视口和真机未验收；详细证据见 `docs/quality/evidence/SOURCE-DELETE-20261006.md`。

- 2026-10-01 — `SPEC-20261001-VOICE-INPUT-03 / DREV-20261001-RECORD-VOICE-INLINE-03`：记录页学习
  内容框缩至 184rpx，并把 44px 麦克风热区直接嵌入右下角；WechatSI 单次 60 秒普通话识别结果只追加
  到既有可编辑 `text` 草稿。首次授权不自动续录，上滑取消、离页/切孩子和迟到回调均不污染表单；
  超过 4000 字时保留原文并允许精简待加入文字。音频、临时路径与插件 payload 不上传、不持久化、
  不记录。专项 13 passed、全量前端 184 passed、后端 389 passed / 5 skipped，静态包 685412 bytes；
  真实 AppID preview 650045 bytes 通过、未上传。开发者工具麦克风授权因隐私协议未声明该 scope 返回
  `errno 112`，三视口与 iOS/Android 仍为 NOT_RUN。

- 2026-09-19 — `BUG-SPEC-20260919-REVIEW-ONLY-CONFIRM-01`：确认页与待确认记录详情共用的
  `confirmPayload` 在纯复习草稿 `groups=[]` 时保留原 `proposal.subject_name`，使请求满足既有 API
  非空合同；有知识点的单/多科目分组、页面状态与视觉完全不变。专项 10 passed、前端全量
  170 passed，ESLint、15 页静态校验、架构与设计策略通过；真实 AppID preview PASS，0.1.12
  开发版本已上传（603182 bytes / 589.0 KB），尚未设为体验版、未提审、未正式发布。

- 2026-09-19 — `BUG-SPEC-20260919-REVIEW-SOURCE-01 / DREV-20260919-TODAY-SOURCE-MATERIAL-01`：
  当前 Todo 以知识点级“原题提示 + 查看原始内容”替代“出现原因 + 带练提示”；原地底部弹层复用
  私有材料读取与预览清理，标记 evidence 对应照片。完成按钮视觉降至64rpx并保留88rpx热区。
  六张批准候选覆盖 photo/text × 320/390/430；原生节点几何与 iOS/Android 仍是发布前 NOT_RUN。

- 2026-09-12 — `BUG-SPEC-20260912-REVIEW-VISIBILITY-01 / DREV-20260912-TODAY-NEXT-REVIEW-01`：今日页
  分区更名为“复习安排”。今天为 0 且未来已有 Review 时，直接展开服务端最近日期、精确总数/分钟和
  完整换行知识点；今天有 Todo 时，后续计划收为低强调 disclosure。Dashboard 预览 5 项，续页最多
  20 项并保留去重、迟到响应丢弃和局部重试；未来项只读。所有新增热区源码下限 88rpx，前端 161 passed、
  ESLint/架构/静态检查与独立 R2 复核通过；原生三视口、字体放大、iOS/Android 与部署未运行。

- 2026-09-12 — `BUG-SPEC-20260912-STALE-CONFIRM-01 / DREV-20260912-STALE-CONFIRM-01`：确认页与待确认
  记录详情的共享草稿逻辑删除 `conflict` 状态及手动“刷新/查看最新”提示；非 consent 的 409 自动调用既有
  `load()`，服务端已进入 confirmed/cancelled 时直接切为最新只读详情，否则完整恢复本地编辑并显示原错误。
  focused frontend 28 passed、全量 frontend 155 passed，ESLint、架构与 15 页静态检查通过；未改布局、token
  或组件，原生三视口/字体放大/代表性 iOS 与 Android 为 `NOT_RUN`，未上传或部署。

- 2026-09-11 — `BUG-SPEC-20260911-PERF-01 / FEC-20260911-READ-PERF-01`：Today 延续既有展开控件，
  但只逐次追加有界服务端 Todo 页并拒绝迟到/重复数据；Report 直接消费同范围的服务端活动科目聚合，
  删除 raw activity/subject 请求瀑布。没有新增控件、文案或布局；自动化已覆盖 first/next/stale/error
  和旧服务端降级，云端体验版弱网/阶段信号仍待发布验收。

- 2026-09-11 — `SPEC-20260911-SETTINGS-PROFILE-MANAGER-POLISH-01 / DREV-20260911-SETTINGS-PROFILE-MANAGER-02`：
  学习档案面板改为姓名/年级两级信息，当前状态收为次级文字；连续米色“编辑”块替换为透明 88rpx
  铅笔点击区，新增入口并入在用档案列表末尾。切换、编辑、归档恢复、viewer、limit、路由和权限合同
  未改。focused frontend 32 passed、全量 frontend 140 passed，ESLint、架构、小程序静态（630368 bytes）、
  图标幂等和 diff check 通过；真实 AppID preview 575988 bytes。三状态三视口 HTML fixture 已生成；PNG
  与修改后原生三视口/iOS/Android 为 `NOT_RUN`。未上传/部署；后端/API/Schema 未改。

- 2026-09-11 — `SPEC-20260911-SETTINGS-PROFILE-MANAGER-01 / DREV-20260911-SETTINGS-PROFILE-MANAGER-01`：
  设置页普通态删除重复的学习档案列表、页面内添加与上限提示；右上角孩子胶囊在单孩子时也可打开，
  面板统一承载切换、独立编辑、归档恢复、添加与达到上限说明。viewer 只保留切换，无孩子首次建档空态
  保留，编辑/恢复/添加导航前关闭面板。focused frontend 32 passed、全量 frontend 140 passed，ESLint、
  架构、小程序静态（629228 bytes）、图标幂等和 diff check 通过；三档 HTML fixture 已生成，真实 AppID
  preview 574991 bytes。PNG 与本修订原生三视口/iOS/Android 为 `NOT_RUN`；未上传/部署，后端/API/Schema 未变。

- 2026-09-11 — `SPEC-20260911-PRIMARY-NAV-BRAND-01 / DREV-20260911-PRIMARY-NAV-BRAND-01`：
  五个一级 Tab 由原生纯文字标题切换为共享 `primary-nav`，导航中央只显示一处生成嫩芽图标 + “知芽”；
  内容区旧 `brand-head` 与 `.under-brand` 已删除，today/calendar/reports 的日期、周范围和统计边界作为
  hero 次级信息保留。组件优先读取窗口/胶囊几何并带 20px + 44px 保守回退，尺寸变化时重新测量；
  详情页继续原生导航。前端 138 passed，ESLint、架构、小程序静态（629240 bytes）与图标幂等通过；
  五页三档近似 PNG 和 0 横向溢出已走查，真实 AppID preview 574832 bytes，开发者工具 iPhone 15 Pro Max
  记录/设置页标题与胶囊无重叠，调试器 0 errors。完整原生三视口、字体放大与代表性 iOS/Android
  真机为 `NOT_RUN`；未上传/部署。

- 2026-09-11 — `SPEC-20260911-TODAY-ACTIVITY-EMPTY-CTA-01 / DREV-20260911-TODAY-ACTIVITY-EMPTY-CTA-01`：
  当时删除今日页课外活动空态下方重复的“添加日程”按钮，保留空态文字、普通主卡与首次引导态的互斥入口；
  `addSchedule`、日程意图、活动列表和折叠状态未改。当前工作树前端 138 passed，ESLint、小程序静态
  （629154 bytes）、架构、图标幂等与 diff check 通过；真实 AppID preview 574832 bytes，未上传。
  三档 HTML fixture 已生成，PNG 因缺少 Playwright 未运行；原生三视口与 iOS/Android 为 `NOT_RUN`。

- 2026-09-11 — `SPEC-20260911-RECORD-PHOTO-ADD-SOURCE-02 / DREV-20260911-RECORD-PHOTO-ADD-SOURCE-02`：
  空照片状态和照片网格“+”统一绑定 `addPhotos`，每次用 `wx.chooseMedia` 同时开放 camera/album；
  支持返回后反复拍摄、相册多选和跨轮次 9 张硬上限，取消/空返回/失败与上传中保护保留表单。
  全量前端 135 passed，ESLint、小程序静态（626018 bytes）、架构、图标幂等与 diff check 通过；
  真实 AppID preview 573065 bytes。0/1/8/9 图三视口近似 fixture 已生成，原生来源面板、连续拍摄、
  权限失败及 iOS/Android 真机仍为 `NOT_RUN`；未上传、未部署，后端/API/Schema 未变。

- 2026-09-11 — `SPEC-20260911-RECORD-SIMPLIFICATION-01 / DREV-20260911-RECORD-SIMPLIFICATION-01`：
  删除记录页“新增/历史”和“拍照/文字”两组分段选择，统一为照片与学习内容同屏表单；有照片沿用照片
  批次上传，无照片但有文字沿用 manual submission，空材料不发请求。历史移到表单末尾默认折叠，
  viewer 和显式历史意图自动展开，原有搜索/筛选/分页/详情及文字来源语义保留。前端 133 passed，
  ESLint、静态校验、架构检查和图标生成幂等通过；真实 AppID preview 编译 572,709 bytes，未上传。
  320/390/430 近似截图已走查；开发者工具模拟器 `reLaunch:fail timeout` 后停留旧缓存，故原生矩阵、
  键盘、字体放大和 iOS/Android 真机仍为 `NOT_RUN`，本轮未部署。
  用户后续原生截图暴露固定提交栏以 `bottom: 0` 落入自定义 TabBar 图层，遮住历史入口且被中央记录键反向遮挡；
  已为记录页增加专用 `record-cta`，以 TabBar 高度 + 32rpx 间距 + safe area 抬升，并将页面尾部占位改为
  376rpx + safe area。布局结构回归、全量前端、ESLint、静态和架构检查通过；修复后 preview 为
  572,880 bytes，未上传，修复后的原生点击复验仍为 `NOT_RUN`。

- 2026-09-11 — `BUG-017 / BUG-SPEC-20260911-01 / DREV-20260911-AI-SUMMARY-01`：不修改 WXML、
  WXSS、页面状态机或请求协议，只把后端提供的 AI 动态总结限定为一句、最多 60 字的实际学习事实，
  并恢复既有复习区成功数据路径。当前工作树前端 132 passed，小程序静态与架构校验通过；无新增几何可验，
  修复后云端请求和真机均为 NOT_RUN，本轮未部署。

- 2026-09-07 — `SPEC-20260907-PKDS-04 / DREV-20260907-PKDS-04`：页头与文案密度整改。
  (1) 五个一级页面删除 `navigationBarTitleText` 覆盖，原生标题统一继承「知芽」，消除与底部 Tab 的
  逐字重复；新增共享组件 `components/brand-head`（生成图标 `.ico-sprout-pri` + 衬线「知芽」 +
  可选 kicker），不引入位图 logo。(2) hero 标题改为句子式：今天，也慢慢来 / 这一周，心里有数 /
  一笔一画，都算数 / 一点一滴，看得见 / 按你们的节奏来。(3) 按「操作说明删除、后果与边界保留」
  的判定删除约 20 处提示（点击切换、可多选 ×2、左右滑动查看、可下钻、点击可查看原图、
  打开可以修改资料或归档、按实际参与情况添加、切换后所有页面同步 ×3、打开或取消这个弹层都不会
  写入数据、下拉刷新说明、草稿说明 ×3 等）；出行边界由三处收敛为出行卡片副标题一处，
  每周系列提示改为仅在「编辑 + 重复」时出现。(4) 报表紧迫度图的三行阅读说明改为色块图例，
  保持颜色不是唯一信息载体。(5) 删除随文案作废的 `.read-hint`、`.travel-only-note`、
  `.card-head .c-r`、`.sheet-foot .foot-note`、`.sheet-tip` 与 `catalogSub` 视图字段。
  自动化证据：前端 127 passed（新增 `tests/frontend/brand-header-and-copy.test.js`）、ESLint 通过、
  `validate_miniprogram.py pages=15 source_bytes=625897`、图标生成器幂等（`icons.wxss` 无 diff）、
  `ARCHITECTURE_VALID checked=3`、`tools/preview` 五页 × 320/390/430 截图走查与横向溢出扫描
  （`OVERFLOW_FAILURES 0`）。真机/开发者工具原生几何仍为 `NOT_RUN`，未部署。

- 2026-09-06 — `BUG-015 / BUG-SPEC-20260906-21 / DREV-20260906-REPORT-01`：报表概览卡改为只读，
  使用原生 WXML/WXSS 线段和点绘制四组固定 7 点微趋势，不引入 canvas 或图表依赖。前端校验 7 桶、
  连续日期、非负整数和概览总量守恒，缺失/异常与真实全零采用不同表现。前端 109 项与 ESLint、
  小程序静态校验通过；320/390/430 近似 HTML 已生成且 390 视觉走查未见数字/折线重叠。
  微信开发者工具 CLI 本地编译预览成功，包体 545.7 KB（558772 bytes），未上传；Playwright 截图因
  本机缺 Chromium 未运行。报表页原生三视口、字体放大及 iOS/Android 真机仍为 `NOT_RUN`，不能把
  本次近似预览当作发布验收，本轮未部署。

- 2026-09-06 — `SPEC-20260906-PKDS-03 / DREV-20260906-PKDS-03`：视觉语言换为 PKDS-2.0「纸 · 芽」
  （暖白纸面 + 松绿 + 嫩芽色，衬线标题，大扩散淡阴影），重做 TabBar（中央「记录」凸起键）、
  今日页安排环（只表达必做/有余力的构成，不表达完成率）、Todo 卡片内嵌反馈面板（每个选项直接
  写明它如何改动复习安排）、草稿区「AI 草稿 · 待确认」印章、报表首段文案改为「接下来的复习压力」。
  修复：日程页/报表页 `.chev.left` 被错误覆盖导致左箭头显示为上箭头；`.pk-sheet` 未预留原生
  TabBar 高度导致半屏末条被遮；`app.json` 与 `wx.showModal`、`switch` 等原生控件仍残留 PKDS-1.0 色值。
  与 `BUG-013` 合并时的取舍：保留上游按活动语义派生的 16 个图标与按知识点分组的多科目动线，
  本轮的通用 `ico-ball` 与确认页单一科目路径作废；印章与滑杆配色改到共享模板
  `pages/submission/draft.*`，确认页与待确认页同时生效。
  新增本地设计走查工具 `tools/preview/`（WXML→HTML 近似渲染 + 320/390/430 截图 + 横向溢出扫描）。
  自动化证据（与 `BUG-013` 合并后复跑）：前端 91 passed、ESLint 通过、
  `validate_miniprogram.py pages=13 source_bytes=580105`、图标生成器幂等、
  后端 186 passed / 2 skipped、ruff check + format（185 files）、mypy（55 files）、
  `ARCHITECTURE_VALID checked=2`、三视口预览 15 组页面 45 个视口无横向溢出。
  真机/开发者工具原生几何仍为 `NOT_RUN`，未部署。
  设计稿与实现走查（外部只读参考，非验收依据）：
  <https://0e91e62cff85.aime-app.bytedance.net>（可点击原型）与
  <https://0e91e62cff85.aime-app.bytedance.net/impl.html>（15 页 × 320/390/430 源码渲染截图，
  取自合并后的源码）。

- 2026-09-06 — `BUG-013 / BUG-SPEC-20260906-16 / DREV-20260906-PKDS-02`：六项家长动线修复。
  (1) 多科目草稿按服务端确定性归类分组展示，可整组或按知识点改科目，新增科目需家长显式同意，
  不再出现「数学、语文」这类合成科目；(2) 待确认记录在 `pages/record-detail/` 就地编辑确认，
  新增共享草稿模块 `pages/submission/draft.*`，确认页与详情页不再各写一套；(3) 课外活动图标
  按活动语义派生，生成器新增 swim/pingpong/basketball/badminton/soccer/tennis/chess/piano/music/
  dance/martial/brush/palette/robot/code/star 共 16 个图标并删除通用 `ico-ball`，自建活动用星形默认；
  (4) 报表四指标改 2×2 独立卡片并加 `gap`，支持跳转记录页或页内定位，0 值只提示不跳空页；
  (5) 今日默认折叠复习与学习、展开日程；(6) 云环境照片预览改用服务端签发的 HTTPS 地址，
  远端地址不再 unlink，预览签发限额从 30/min 提到 120/min，解决「照片暂时无法读取」。
  自动化证据：前端 78 passed、ESLint 通过、图标生成器两次产物 md5 一致（幂等）、
  `validate_miniprogram.py pages=12 source_bytes=533311`、后端 171 passed / 2 skipped、
  ruff check + format（172 files）、mypy（55 files）、`ARCHITECTURE_VALID checked=2`。
  320×568 / 430×932 原生几何、字体放大、键盘态、真机弱网与真实云端图片预览仍为 `NOT_RUN`，未部署。

- 2026-09-06 — `SPEC-20260906-PKDS-01 / DREV-20260906-PKDS-01`：全部 12 个页面与 2 个组件按
  PKDS-1.0 重做；新增 `apps/miniprogram/styles/{tokens,atoms,icons}.wxss` 与 `utils/ui.js`；
  新增只读记录详情页 `pages/record-detail/`，确认页只保留可编辑草稿；服务端新增
  `review_items.source_submission_id`、`submission_media.sort_order`、
  `knowledge_items.confidence/evidence_json`、`subjects.is_custom` 并在 todos/dashboard/report/
  history/subjects 返回，使 Todo 出现原因、照片顺序、识别把握程度和自定义科目在界面上可解释。
  自动化证据：后端 131 passed / 2 skipped，ruff、mypy、architecture check 通过，前端 59 passed，
  ESLint 通过，`validate_miniprogram.py` pages=12，图标生成器幂等。
  320×568 / 430×932 原生几何、字体放大、键盘态与真机弱网仍为 `NOT_RUN`，因此本轮不能描述为
  完成全矩阵可见验收，也未部署。已知与设计稿的偏差（为满足既有测试断言而保留的文案与网格模板、
  报表周期摘要未实现等）逐条记录在 Spec 的 §16 Deviations。

- 2026-09-05 — `DREV-20260905-UX-04`：六个主要页面已按批准 HTML 在原生小程序中落地，并完成 390×844 同尺寸截图对照。自定义 Tab 使用本地图标并在直接进入页面时恢复高亮；七日日历同屏，整页禁止横向滚动；100 天报表仅图表区按 30/30/30/10 分屏。当前账号数据与原型例数据的差异不视为布局问题；320/430、字体放大、键盘和真机仍是发布门禁。

- 2026-09-05 — BUG-010 截图回归：目录按钮、星期居中、日历七天/FAB、报表单页提示及滚动范围条已本地修复。390视觉与320部分复查；[证据与未完成项](BUG-010-20260905-layout-followup.md)。该条是 UX-04 获批落地前的阶段记录，现已由上一条更新。

- 2026-09-05 — `SPEC-HISTORY-20260905-01 / DREV-20260905-HISTORY-01`：实现历史/材料回看，
  未增加页面路由；继承既有 FEAT-001 waiver，批准快照位于 `snapshots/UI-001/DREV-20260905-HISTORY-01/APPROVAL.md`。
  58 项前端测试与预览编译通过；CUA 因 Mac 锁屏无法执行本次三视口、字体放大和键盘验收，不能引用 BUG-010 的截图代替。

- 2026-08-31 — `DREV-20260830-03 / SPEC-20260831-08`: native conversion of the accepted HTML,
  five Tab IA, unified schedule, contextual reports, multi-photo batch and backend-configured profiles.
- 2026-08-30 — `BUG-002`: removed parent-editable API URL and ambiguous child create/save copy.
- 2026-09-03 — `CLOUD-SPEC-20260903-03`: switched the non-visible network/media infrastructure to
  callContainer and private cloud direct upload without changing the approved visual design.
- 2026-09-05 — `WX-API-BASELINE-20260905-01 / BUG-SPEC-20260905-02`: audited the used `wx.*` APIs and
  proposed minimum-version, capability, permission, error and upload-recovery hardening; the user rejected this proposal on 2026-11-05. See [closure](../../../../specs/rejected/BUG-004-WECHAT-MINIPROGRAM-API-COMPATIBILITY.md).
- 2026-09-05 — `BUG-SPEC-20260905-05 / DREV-20260905-P2-01`: P2 上传恢复、待处理分页、证据提示；
  当前可执行页面逻辑已验证，真实设备/视口验收待家庭绑定测试环境。
- 2026-09-05 — `BUG-SPEC-20260905-07 / DREV-20260905-AI-01`: 人工兜底、关联已有知识与重复材料
  提示；本轮开发者工具未运行且CUA选择超时，320/390/430真机渲染仍NOT_RUN，详见BUG-009验证。
