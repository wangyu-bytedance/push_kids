# Specs Directory

2026-12-13 [按知识目标去重并保留考点](active/FEAT-001-IDENTIFY-TARGETS.md) · IDENTIFY-TARGETS-04 · VERIFYING，未发布。

2026-12-13 [学习照片三科校准](active/FEAT-001-IDENTIFY-CALIBRATION.md) · IDENTIFY-CALIBRATION-03 · VERIFYING

2026-12-13 [知识点 ID 优先与历史回退](active/FEAT-001-IDENTIFY-ID-FIRST.md) · IDENTIFY-ID-FIRST-02 · VERIFYING

2026-12-13 [学习照片按题识别和知识点归并](active/FEAT-001-QUESTION-FIRST-IDENTIFY.md) · QUESTION-FIRST-01 · VERIFYING

2026-12-13 [今日提示与日程操作顺序](active/UI-20261212-FUTURE-REVIEW-NOTICE.md) · `UI-INTERACTION-SPEC-06` / [设计06](../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-06/FRONTEND-SPEC.md) APPROVED / LOCAL_IMPLEMENTED / DELIVERY_PENDING。日程原组件已改为添加在前、箭头最右，当前无未来日期条；96组原生、12组handler桥接与21项定向通过。[当前证据](evidence/EVD-20261213-UI06-SETTINGS-EMPTY.md)。预算FAIL、真机/云交付NOT_RUN，留active。

2026-12-13 [设置空态布局](active/UI-20261213-SETTINGS-EMPTY.md) · `SETTINGS-EMPTY-SPEC-01` / [具体设计01](../docs/design/frontend/prototypes/DREV-20261213-SETTINGS-EMPTY-01/FRONTEND-SPEC.md) APPROVED / LOCAL_IMPLEMENTED / DELIVERY_PENDING。紧凑建档卡、单主按钮、左对齐设置列表，保留归档/权限/更多记录；715项全前端通过，原生及预算明细见同份当前证据。无上传/部署，留active。

Education 迁移的[首轮交接](evidence/education-20261212/EDU-10/HANDOFF.md)和[审阅包](evidence/education-20261212/EDU-10/REVIEW-PACKAGE-01.md)保留当时状态。五项方案及合同 03 对应接线已批。双库 HTTP 通过了部分合成用例，评审发现的误收和不完整自动保存仍阻断启用，见[集成记录](evidence/education-20261212/EDU-10/INTEGRATION-04.md)。

2026-12-12 [Education 迁移总方案](EDUCATION-MINIPROGRAM-20261212.md) · [11 个并行会话](education/EDU-SESSION-REGISTRY-01.json) · [研发授权和落点](education/EDU-SESSION-EXECUTION-20261212.md)。EDU-MP-PLAN-02 / ARCH-01，00/10-SPEC-03、01…08-SPEC-02 主范围获批，09-SPEC-01 仅延期。合同 02 与 [03 增量](evidence/education-20261212/EDU-00/FROZEN-03.sha256)已冻结，07/08 两份原始风格设计与共享提案已批准。[UI05 已交接](evidence/UI05-EDUCATION-HANDOFF-20261212.md)，客户端沿用现有宿主，分域接线和联验进行中。[设计核对 R1](evidence/education-20261212/REVIEW-CONTRACTS-02-R1.md) 仍待闭环。66 图人工金标、实际评测、原生及独立实现评审尚未完成。未云交付，均留 active。

2026-12-12 [UI 交互优化合并 Spec](active/UI-20261212-INTERACTION-SIMPLIFICATION.md) · `UI-INTERACTION-SPEC-05` / `UI-INTERACTION-ARCH-02` · APPROVED / LOCAL_VERIFIED / DELIVERY_PENDING（R2）。Spec05与DREV05已批准，今日/记录/逐科教材本地实现；560前端、1954后端/194SKIP、六主题双视口708组原生呈现PASS。独立第三轮APPROVE，四个稳定发现均fixed、0未解决问题。未上传或部署，Spec留active等待匹配交付。[本轮证据](evidence/EVD-20261212-UI-INTERACTION-05.md)。

2026-12-12 决策 ⑥ 已明确。[保留草稿](active/FEAT-001-KEEP-EDITED-DRAFT.md)须包含家长修改，重新打开可继续编辑，保留不产生学习或复习。[两入口回放](evidence/EVD-20261212-KEEP-EDITED-DRAFT-01.md)已复现当前修改丢失。Spec01 为 IMPLEMENTING，[架构方案](../docs/architecture/decisions/ADR-20261212-KEEP-EDITED-DRAFT.md)已批准，服务端已接入，两个入口待设计批准。

2026-12-12 决策 ④、⑤ 已明确。按孩子的教材版本和年级经 MCP 匹配，无需预录全册。未命中或外部服务不可用时允许 AI 按可复习的粒度补充。首次新增由家长编辑确认，之后直接复用。[联合修订](active/FEAT-001-TEXTBOOK-MCP-KNOWLEDGE.md) IMPLEMENTING · [架构提案](../docs/architecture/decisions/ADR-20261212-TEXTBOOK-MCP-KNOWLEDGE.md) · [公开样例](evidence/EVD-20261212-TEXTBOOK-MCP-KNOWLEDGE-01.md)。服务端已接入默认关闭的章节检索和首次补充确认，见[执行证据](evidence/EVD-20261212-LEARNING-3456-01.md)。界面待设计批准。

2026-12-12 决策清单更新。用户选定 1A 后明确[竞赛入口](active/FEAT-015-COMPETITION-LEARNING.md)本轮暂缓，保留设置 Tab，今日二级入口留作未来方案。用户选定 2A 并明确允许无错标、无指定时由 AI 判题，确定错误直接入集，存疑交家长。[错题判题增量](active/FEAT-017-AI-MISTAKE-CHECK.md)及[架构](../docs/architecture/decisions/ADR-20261212-AI-MISTAKE-CHECK.md)及设计已批准，[本地验证中](evidence/EVD-20261212-AI-MISTAKE-AND-NAV-01.md)。以下六项的错题集原版仍按已有批准范围验证。

2026-12-12 用户选择 [3B · 错题录入与待复习](active/FEAT-017-MISTAKE-REVIEW.md)。结果页可确认加入正常学习和复习，默认不勾选。只有「录入、待复习」两个状态，完成一次后有下次安排仍为待复习。新增修订 IMPLEMENTING，后端已实现两态查询和精确作答回执，界面待设计批准。

2026-12-12 [产品重构的六份 Spec](PRODUCT-REFACTOR-20261212.md) 中，用户已批准第 6 项[导航收敛](active/FEAT-001-NAVIGATION-SIMPLIFICATION.md)、[DREV-20261212-NAVIGATION-01](../docs/design/frontend/prototypes/DREV-20261212-NAVIGATION-01/index.html) 和菜单条款，先实施 6A。旅行日记已在本地移入设置，6B 已在本地切换第二项，日程由今日承接。[6A 执行记录](evidence/EVD-20261212-NAVIGATION-01.md) · [初稿检查](evidence/EVD-20261212-PRODUCT-REFACTOR-SPECS-01.md)。第 1、2、4 项已经另行批准，第 5 项及其设计已批准，[日程面板本地验证中](evidence/EVD-20261212-TODAY-SCHEDULES-01.md)。第 3 项 Spec 已批准，[设计稿](../docs/design/frontend/prototypes/DREV-20261212-MISTAKE-NOTEBOOK-01/index.html)已获批准，[错题集本地验证中](evidence/EVD-20261212-MISTAKE-NOTEBOOK-01.md)。其余五项分别为[知识识别与去重](active/FEAT-001-CANONICAL-KNOWLEDGE-INTAKE.md)、[自动保存](active/FEAT-001-AUTOMATIC-INTAKE-SAVE.md)、[错题集](active/FEAT-017-MISTAKE-NOTEBOOK.md)、[复习知识点与考点](active/FEAT-001-FEAT-014-FOCUSED-REVIEW.md)、[日程并入今日](active/FEAT-001-TODAY-SCHEDULES.md)。[规范身份与提交 ADR](../docs/architecture/decisions/ADR-20261212-LEARNING-IDENTITY-AND-INTAKE.md) 第 1、2、3、4 项均已获批。

[FEAT-001 学习分析通过 MCP 查询课程标准](active/FEAT-001-MCP-CURRICULUM.md) · `SPEC-20261212-MCP-01` / [架构决策](../docs/architecture/decisions/ADR-20261212-MCP-CURRICULUM.md) 已批准，VERIFYING。[kebiao 实网探针](evidence/EVD-20261212-MCP-KEBIAO-01.md)与[本地接入和实网验证](evidence/EVD-20261212-MCP-IMPLEMENTATION-01.md)已完成，默认关闭，未交付云端。

[今日补入三条Spec02](completed/OPS-20261208-ADD-THREE-REVIEWS-TODAY.md) / ARCH02已生产交付，DONE/completed：保留原3complete、追加3pending，总6项/30分钟；新连接、幂等及READ ONLY原服务3卡/14题核验通过。最终全量1492PASS、MySQL15PASS、独立复评APPROVE；无前端/后端部署或Schema/API增量，HTTP/真机待验。[EVD](evidence/EVD-20261208-ADD-THREE-TODAY.md)。[Spec01](rejected/OPS-20261207-ADD-THREE-REVIEWS-TODAY.md)过期零提交，由用户批准新范围取代，CANCELLED/rejected，历史保留。

[保留旧前端、复用原接口](completed/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS.md) REUSE-DETAILS-SPEC-02 / ARCH-02 已获用户“按照这个方案修改”批准，撤回[Spec01](rejected/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS-SPEC01.md)未发布的前端与两个新 GET，旧方案CANCELLED/rejected。Spec02已按最终无新增运行时增量范围DONE/completed。已入库内容保留，客户端209文件匹配0.1.23上传清单，原服务生产只读核验124摘要/354考点/648题；不新增报表入口、不修改只读卡片字段。没有本轮上传/部署或数据写入；HTTP/真机未验。[核验EVD](evidence/EVD-20261207-OLD-REVIEW-PATHS.md)

[逐项复习明细](completed/FEAT-001-FEAT-014-CATALOG-REVIEW-DETAILS.md) `CATALOG-DETAILS-SPEC-01 / ARCH-01`及`DREV-20261207-REVIEW-DETAILS-01`已获用户“好的 把内容补充到数据库”批准。数据库切片已生产提交并独立SQL逐字段复读：124项/354考点/648题，118ready/6needs_confirmation，六项指定原资料缺口保留待核；旧考点/题目身份和日期/进度等保护摘要一致，干跑回滚及幂等通过，固定snapshot03独立复评APPROVE。A01/B50不恢复。后续Spec01的未发布API/UI已按用户要求取消，当前Spec02保留旧前端/旧接口；本数据库Spec按GOV-002归档DONE/completed，内容验收PARTIAL保持，不将数据交付当作新两端完成。[实施证据](evidence/EVD-20261207-CATALOG-DETAILS-DATABASE.md) · [调查证据](evidence/EVD-20261207-CATALOG-DETAILS-DISCOVERY.md)

[126项复习从今天开始](completed/OPS-20261207-REVIEW-PLAN-START-TODAY.md) `SPEC-20261207-REVIEW-START-TODAY-01`已DONE/completed。用户批准后，独立复评APPROVE，16:21生产整体提前一天，12月7日至2027年1月23日分批首检；真实微信今日3项/15分钟、题单3题、独立复验及幂等通过，保持30分钟预算。截图/真机NOT_RUN，完整题库内容PARTIAL。[证据](evidence/EVD-20261207-REVIEW-START-TODAY.md)

[旺仔旧学习清理与126项重建](completed/OPS-20261207-CLEAN-REBUILD-LEARNING-CATALOG.md) `SPEC-20261207-CLEAN-REBUILD-02`已DONE/completed。2026-12-07用户明确“执行02”；R3复评APPROVE，生产已清旧学习/复习/提交及旧学习媒体，仅保留语文52/数学19/英语55，进度归零。当时12月8日起分批首检，已由上述今日启动维护提前一天；30分钟预算保持。真实微信报表与126项分页核验通过。完整题库/缺图材料PARTIAL，真机/隔离恢复NOT_RUN。[历史执行证据](evidence/EVD-20261207-CLEAN-REBUILD.md)

[三科知识目录刷新与历史复习关联](completed/OPS-20261206-THREE-SUBJECT-CATALOG-REFRESH.md)为DONE，原验收PARTIAL。12:50历史阶段写入126目标、259关系并保留8待核项与原历史；此数据保留决定已由后续清旧重建02取代，不代表当前库存。[历史执行证据](evidence/EVD-20261207-THREE-SUBJECT-CATALOG-APPLY.md)

[原拼音五类专项草案](rejected/OPS-20261206-PINYIN-FIVE-GROUP-REGROUP.md)未获本修订批准，也未独立实施，已被上述获批三科目录方案覆盖并移至rejected。五类的实际名称、来源及交付以已完成三科Spec为准，不追认旧草案。

[数学按方法与直接证据确认](active/BUG-20261130-EVIDENCED-MATH-METHOD-IDENTITY.md)记录 staged-20 仍会复现的描述式标题和待批准的后续修订 KG-MATH-03。

[照片知识生成失败与数学分合重复复习](completed/BUG-20261130-KNOWLEDGE-GENERATION-AND-MATH-REVIEW.md) `KG-MATH-01` 随后端 045 零流量交付，开发 DONE。照片生成成功率验收下限为 99%，真实线上指标待验。

[复杂照片的逐目标纠正方案](completed/BUG-20261130-COMPLEX-PHOTO-GENERATION.md) `KG-MATH-02` 随后端 045 零流量交付，开发 DONE，验收 PARTIAL。[发布记录](../docs/deploy/releases/20261130-knowledge-generation-backend.md)

[FEAT-016 学习截图上传前裁剪](completed/FEAT-016-LEARNING-PHOTO-CROP.md)的 Spec01 已随 0.1.22 开发版交付，状态为 DONE。两档六主题原生模拟器及 044 新增与补传的上传和回看已通过。体验版和真机验收待完成。[实施与云联调证据](evidence/EVD-20261130-LEARNING-PHOTO-CROP-01.md)

[裁剪按钮文字对齐修正](completed/BUG-20261130-CROP-BUTTON-ALIGNMENT.md)随 0.1.23 开发版交付，状态为 DONE。批准的单机型单场景复测通过，体验版待设置。[上传记录](../docs/deploy/releases/20261130-client-0.1.23-upload.md)

[2026-11-24 评审修复](completed/BUG-20261124-CORE-REVIEW-REMEDIATION.md) 已随 048 交付，开发 DONE。双家庭授权、通知租约、成员自移除和档案 PATCH 的真实微信验收待补。[联合发布记录](../docs/deploy/releases/20261207-core-and-catalog-backend.md)

[GOV-008 按验收总成本选择 Codex 模型](completed/GOV-008-CODEX-COST-BASED-MODEL-ROUTING.md)已在本地生效，记录当前分流、升档条件和教材案例复算。[本机验证](evidence/EVD-20261114-GOV008-CODEX-COST-ROUTING.md) · [GOV-007 原三阶段方案](completed/GOV-007-CODEX-STAGE-MODELS.md)

[FEAT-001 教材校准的知识点总结与拓展](active/FEAT-001-TEXTBOOK-GROUNDED-KNOWLEDGE.md)的 Spec01、Architecture01 和 DREV01 已获批准并本地实施，当前为 VERIFYING。[验证证据](evidence/EVD-20261114-TEXTBOOK-KNOWLEDGE-01.md) · [六主题交互原型](../docs/design/frontend/prototypes/DREV-20261114-TEXTBOOK-KNOWLEDGE-01/index.html)

[FEAT-014 今日复习题单](active/FEAT-014-DAILY-REVIEW-WORKSHEET.md)的 Spec01、Architecture01 和 DREV01 已获批准，本地实施和验收记录见[当前证据](evidence/EVD-20261114-FEAT014-IMPLEMENTATION-01.md)。按当日固定复习计划生成最多六题；已实测本地 Ark 出题、引用和关闭搜索。云端未交付。

[知识考点、建议题与今日抽样](completed/FEAT-001-FEAT-014-KNOWLEDGE-EXAM-QUESTIONS.md)增加要点、考点、提前备题与历史恢复批次，已随 042 和 0.1.21 开发版交付，开发 `DONE`。题库开关开启后，今日从已确认题库抽取最多六题。[发布记录](../docs/deploy/releases/20261116-client-0.1.21-upload.md)

2026-11-06 [前次全栈交付](../docs/deploy/releases/20261106-fullstack-040-client-0.1.18.md)：040 normal/100%、Schema0027，客户端0.1.18官方上传1,200,417字节并bump；尚未设体验版、提审或正式发布。生产迁移0027、040真实微信读取和原生工作日主路径通过；获批v2固定40完整单轮40/40，原37/40及其他历史内容FAIL保持，家长内容PENDING。

2026-11-08 [前端 0.1.19](../docs/deploy/releases/20261108-client-0.1.19-upload.md)开发上传覆盖 [DESIGN-002 Spec08](completed/DESIGN-002-GLOBAL-UI-CONSISTENCY.md)、[DESIGN-003 Spec01](completed/DESIGN-003-THEME-VISUAL-REFINEMENT.md) 和 [DESIGN-004 Spec01](completed/DESIGN-004-HEADER-BLEND.md)。三份已按 GOV-002 归档 DONE，完整验收为 PARTIAL。两档共 216 组页头原生验证及 370 项前端回归通过，真机与用户 Review 待验。[验证证据](evidence/client-release-20261108/README.md)

[孩子切换标题右侧 DESIGN-005 Spec01](completed/DESIGN-005-CHILD-SWITCH-HEADER.md)及 DREV-20261108-CHILD-SWITCH-01 已随 [0.1.20](../docs/deploy/releases/20261108-client-0.1.20-upload.md) 开发上传，开发 DONE，验收 PARTIAL。[前后端发布脚本 CLOUD-002 Spec02](active/CLOUD-002-DETERMINISTIC-RELEASE-AUTOMATION.md)的前端入口已实传，后端确认和轮询已用于 045，完整执行入口与独立复评待验，保持 VERIFYING。

[完整当前状态和归档清单](STATUS.md)。以下按原时点保留历史，不作为当前开发状态；历史链接只做归档路径修正，不追改结果或版本。

## 历史交付与验收记录（2026-10-26口径调整前）

本节保留各执行时点的发布和验收记录；其中VERIFYING/不能DONE/保留active是原完成口径，当前开发状态及归档路径以STATUS和各Spec新增完成结论为准。验收缺项仍保持原实际结果，不因开发DONE改为通过。

2026-10-25旅行导入精简：[Spec01 / Architecture01](completed/FEAT-012-TRAVEL-IMPORT-SIMPLIFICATION.md)及[DREV02](../docs/design/frontend/prototypes/DREV-20261025-TRAVEL-IMPORT-02/FRONTEND-SPEC.md)获明确批准并本地实施，`active/VERIFYING`。截图整层删除，导入直接系统相册；取消零写、AI仅已有设置、同批上传失败重试。349前端、最终15组原生及430实际取消/选3张/部分失败/重试通过，设置两值为方法级证据。[当前证据](../docs/quality/evidence/travel-import-simplification-20261025/README.md)区分设计/原生/设备，未上传部署。设备/可访问性/家长验收开放，不能迁DONE；旧DREV01冻结，仅导入区域添加Superseded by。

2026-10-25旅行日记全链路：[BUG-035 Spec01 / Architecture01](completed/BUG-035-TRAVEL-DIARY-END-TO-END.md)及[DREV01](../docs/design/frontend/prototypes/DREV-20261025-TRAVEL-DIARY-E2E-01/FRONTEND-SPEC.md)获明确批准，已本地实施选图恢复、核对保选、补日期/续接、有界精确回看及设置保存中返回缩略图恢复。前端347/专项41、后端全量781/46条件skip（最终hint前）、最终专项21/3skip/真实MySQL5.7与SQLite5项、最终源原生42组通过；三张真实字节在隔离API通过。完整真实云客户端已保存六六3草稿，城市“大连”、日期未知、0正式；上传重试/409保留续接/预览已验，AI两失败/一空候选，质量未通过。真实日期/正式确认、新focus云端、设备/可访问性及家长验收仍缺。保持`active/VERIFYING`，本轮未上传代码包或部署，不迁DONE；[当前证据](../docs/quality/evidence/travel-diary-e2e-20261025/README.md)及[本地交付](../docs/deploy/releases/20261025-travel-diary-e2e-local.md)区分此前037/0.1.16。

2026-10-25交付：[客户端0.1.16已开发上传](../docs/deploy/releases/20261025-latest-client-upload.md)，冻结来源0576ac3（发布期间外部提交，包含已批准BUG-034），未体验/审核/正式发布。用户已确认旅行照片双账号门禁；其余产品/设备/内容缺口保持。相关产品Spec继续active/VERIFYING，不进行DONE迁移。

旅行按钮与倒序时间线：[BUG-034 Spec01 / Architecture01](completed/BUG-034-FOOTPRINTS-CONTROLS-TIMELINE.md)及[DREV01](../docs/design/frontend/prototypes/DREV-20261024-FOOTPRINTS-TIMELINE-01/FRONTEND-SPEC.md)获批并本地实施，active/VERIFYING；学习同款胶囊、日期DESC/cursor保持、照片显示HH:mm/未知。335项前端/静态、320/390/430原生54组及390实际点击通过；2026-10-25补齐430，设备/用户验收开放。见[本轮证据](../docs/quality/evidence/footprints-timeline-20261024/README.md)，未上传/部署。

最新后端恢复部署：[BUG-SPEC-20261024-CRUD-SCHEMA-READINESS-01](completed/BUG-CRUD-SCHEMA-READINESS.md)与Architecture01已获明确批准，VERIFYING。已区分CRUD运行检查和发布账号严格trigger检查，未给应用扩权；后端780项、实库权限6项及相关26项、冻结02/容器、生产两类账号只读门禁通过。生产0025不重复DDL，036失败证据保留；037已normal/100%、真实微信20项GET全200，完整本地客户端供用户测试，OPS与修复Spec留VERIFYING等待业务反馈。详情以[发布记录](../docs/deploy/releases/20261024-latest-backend-test-deployment.md)为准。

2026-10-24最新后端部署：[OPS Spec01](completed/OPS-20261024-LATEST-BACKEND-TEST-DEPLOYMENT.md)已批准，用户确认本次备份/恢复路径；冻结26714b9。[测试隔离Spec01](completed/BUG-MYSQL-SUPERSESSION-MIGRATION-ISOLATION.md)经具体批准修复并完成：MySQL永久替代13项、年级4项、SQLite迁移4项通过，生产保护未改。部署实际阶段以[本轮记录](../docs/deploy/releases/20261024-latest-backend-test-deployment.md)为准。

学习建议标题约束：[`SPEC-20261024-SUGGESTION-TITLE-LIMIT-01`](completed/FEAT-004-SUGGESTION-TITLE-LIMIT.md)，`VERIFYING`。用户明确批准Spec01/Architecture01与[DREV04](../docs/design/frontend/prototypes/DREV-20261024-TODAY-LEARNING-04/FRONTEND-SPEC.md)，已本地实现新生成/重新编辑trim后1–20码点、单行合同与字段计数/错误；旧120字读取/审批/实际记录/删除兼容。后端780通过/40个MySQL环境相关跳过、前端332通过、三视口39态原生及独立复核通过，[当前证据](../docs/quality/evidence/SUGGESTION-TITLE-IMPLEMENTATION-20261024.md)列明真机/实际键盘/读屏/系统大字体缺口。未满足DONE门禁，留active，未上传部署。

足迹界面减法及工程UI文案要求：[`SPEC-20261024-FOOTPRINTS-MINIMAL-UI-01`](completed/FEAT-012-FOOTPRINTS-MINIMAL-UI.md)，`VERIFYING`。用户明确批准Spec01 / [DREV01](../docs/design/frontend/prototypes/DREV-20261024-FOOTPRINTS-MINIMAL-01/FRONTEND-SPEC.md)并合并UI规范；本地删除重复标题/设置长文，次要入口进原生菜单，设置按内容收高，保留原权限/授权/确认。工程文案规则已进入设计/FEC正文；BUG-032 CR-001在原已批准范围修复并补回归。最终331项前端、三尺寸27态原生和430实际菜单操作通过，[本轮证据](../docs/quality/evidence/footprints-minimal-20261024/README.md)记录设备/独立复核边界，未上传部署。

今日学习空区与风格统一：[`SPEC-20261024-TODAY-CARD-VISIBILITY-01`](completed/FEAT-004-TODAY-CARD-VISIBILITY.md)，`VERIFYING`。Spec01/[DREV03](../docs/design/frontend/prototypes/DREV-20261024-TODAY-LEARNING-03/FRONTEND-SPEC.md)已获用户明确批准并在原组件实现：空区隐藏，具体内容沿用今日页字阶、卡片与胶囊按钮，保留必要进度/恢复。前端327项、320/390/430三视口81组原生通过；设备/可访问性和独立复核未齐。[实现证据](../docs/quality/evidence/TODAY-CARD-IMPLEMENTATION-20261024.md)；DREV02弹层与主Spec04领域合同不变，未发布。

年级弹窗精简：[`SPEC-20261024-GRADE-DIALOG-SIMPLIFICATION-01`](completed/FEAT-013-GRADE-DIALOG-SIMPLIFICATION.md)，`VERIFYING`。用户“继续”批准Spec01＋[DREV02](../docs/design/frontend/prototypes/DREV-20261024-ANNUAL-GRADE-PROMOTION-02/FRONTEND-SPEC.md)，已在原组件收敛为孩子名标题、年级选择和并排操作，恢复提示按需显示。33张设计导出冻结，最终327项前端/53项定向、三尺寸51组原生及实际选级/重试/稍后通过；[实施证据](../docs/quality/evidence/GRADE-DIALOG-SIMPLIFICATION-IMPLEMENTATION-20261024.md)保留原生/设备边界，主年级Spec02继续VERIFYING，未上传部署。

档案归档区精简：[`BUG-SPEC-20261024-CHILD-ARCHIVE-UI-01`](completed/BUG-033-CHILD-ARCHIVE-UI.md)，用户2026-11-05“批准”对应Spec01+[DREV01](../docs/design/frontend/prototypes/DREV-20261024-CHILD-ARCHIVE-01/FRONTEND-SPEC.md)，现`VERIFYING`。已本地实现左对齐归档/恢复整行与短说明，完整影响收敛到原确认框；21张批准HTML导出冻结，42定向/349前端和21组原生几何通过。原首轮截图RPC超时保持；OPS后续三视口21组状态PNG已补，确认框/设备及完整Review缺项独立，未上传，不改年级原验收状态；[EVD](evidence/EVD-20261105-BUG033-IMPLEMENTATION.md)。

学习建议弹层批注修订：[`SPEC-20261024-SUGGESTION-SHEET-REFINEMENT-01`](completed/FEAT-004-SUGGESTION-SHEET-REFINEMENT.md)，`VERIFYING`。Spec01/[DREV02](../docs/design/frontend/prototypes/DREV-20261024-TODAY-LEARNING-02/FRONTEND-SPEC.md)获用户「批准，按此实现」，已在原组件精简标题与操作层级、完善等待反馈和长标题滚动。[实现证据](../docs/quality/evidence/SUGGESTION-SHEET-IMPLEMENTATION-20261024.md)：311项前端、专项9项、三视口45组原生几何通过；真机/可访问性与独立复核待补，保留active，主Spec04仍VERIFYING，未上传部署。

## Purpose

Spec 是单次变更的权威意图与验收来源。它描述“为什么改、要变成什么、不允许改变什么、如何证明正确”，不替代当前架构和领域事实文档。

Feature 长期当前状态位于 `docs/domain/features/`。了解 Feature 最终状态时先读
Feature 文档；Spec 只用于追溯某一次变化的原因、设计、批准和证据。

FEAT-001 早期实现的历史变更记录为
`completed/FEAT-001-PUSH-KIDS-FINAL-SPEC.md`；当前事实以 Feature/UI 文档为准。HTML 评审阶段记录为
`completed/DESIGN-001-HTML-REDESIGN.md`，原型文件保留在
`docs/design/frontend/prototypes/DREV-20260830-03/index.html`，不参与运行。

## Layout

记录页照片/顶部选择与学习入口修复：[`BUG-SPEC-20261024-RECORD-ENTRY-05`](completed/BUG-032-RECORD-ENTRY-CONTEXT.md)，用户2026-10-24「可以」批准Spec05+[DREV01](../docs/design/frontend/prototypes/DREV-20261024-RECORD-ENTRY-01/FRONTEND-SPEC.md)，已本地实现，`VERIFYING`。纸色孩子chip、顶部类型菜单、全部时间有界续看与内容下方48px普通导入按钮；真实今日/报表入口及跨代竞态回归通过。当前原生/设备/review状态见[本轮证据](../docs/quality/evidence/record-entry-20261024/README.md)，不复用历史截图；未上传或部署，剩余验收完成后才DONE迁移。

学年升年级建议与家长共享确认：[`SPEC-20261024-ANNUAL-GRADE-PROMOTION-02`](completed/FEAT-013-ANNUAL-GRADE-PROMOTION.md)，`VERIFYING`。用户“好的 按照这个方案落地”批准Spec02/Architecture02/[DREV01](../docs/design/frontend/prototypes/DREV-20261024-ANNUAL-GRADE-PROMOTION-01/FRONTEND-SPEC.md)，已本地实现建议、孩子学年共享确认、独立串行弹窗、显式人工定级及0025增量迁移。[本轮证据](../docs/quality/evidence/ANNUAL-GRADE-IMPLEMENTATION-20261024.md)：自动化与隔离MySQL5.7通过；三视口呈现/原生picker/档案控件已采集，独立评审PASS；修复后原生端到端、真实iOS/Android、可访问性及双家长旧端待验收，未部署或上传。

两日无新增的单项学习建议：[`SPEC-20261024-INCREMENTAL-LEARNING-PATH-04`](completed/FEAT-004-INCREMENTAL-LEARNING-PATH.md)，`VERIFYING`。用户「批准，按此实现」已批准04/Architecture03/DREV01，本地实现可靠自然日计时、共享提示、单项审批待学和实际确认恢复，默认关闭、未部署；真实MySQL5.7、完整原生/真机、独立评审及内容/主体条件仍待验收。[当前证据](../docs/quality/evidence/TODAY-LEARNING-IMPLEMENTATION-20261024.md)。

空白日少量提前复习：[`SPEC-20261024-EMPTY-DAY-EARLY-REVIEW-04`](completed/FEAT-001-EMPTY-DAY-EARLY-REVIEW.md)，`VERIFYING`。04/Architecture02/DREV01已明确批准并本地实现；尊重10分钟/孩子预算、3日/80%/2日条件、人工日期和首次不提前。仅初始空计划按库存代次重判，处理后不补排，旧计划保守固定。迁移0023、槽投影及反馈门禁已本地验证，未部署；剩余门禁见同一证据，未满足DONE。

完整代码测试部署：[`OPS-SPEC-20261023-FULLSTACK-TEST-DEPLOYMENT-04`](completed/OPS-20261023-FULLSTACK-TEST-DEPLOYMENT.md)，`VERIFYING`。用户指定同库直接升级顺序已执行：10:55生产0019→0022/current/check与表/触发器/队列核验通过，035 normal；用户完成100%接管并删除034，03:01官方核验旧实例0、coverage=false。真实微信18项GET均200，完整本地客户端已打开并实际进入旅行日记。全量前定向验收未执行，不冒充通过；真实照片/写入/隔离等仍待用户验收。[未实施Spec03](rejected/OPS-20261024-SPEC03-MAINTENANCE-PROPOSAL.md)撤回归档。见[发布记录](../docs/deploy/releases/20261023-fullstack-test-deployment.md)。

足迹MySQL5.7预览性能：[`BUG-SPEC-20261023-FOOTPRINT-PREVIEW-MYSQL57-01`](completed/BUG-031-FOOTPRINT-PREVIEW-MYSQL57.md)，`DONE`。用户明确批准后只将IN/UNION改为派生表JOIN；真实冻结包31项及两种50k预算/实际索引计划通过，2026-10-24补齐镜像源匹配、非root/health/SIGTERM与文档闭合后归档；不等于产品或部署完成。见[证据](../docs/quality/evidence/FOOTPRINT-PREVIEW-MYSQL57-20261023.md)。

背景细弧线清理：[`BUG-SPEC-20261021-HERO-ARC-01`](completed/BUG-030-HERO-BACKGROUND-ARC.md)，`VERIFYING`。用户在Spec01/DREV01确认请求后要求“一起修复掉”，按既有全局方案删除共享 `.pk-hero::after`，七个页面、11处引用统一生效；265项前端回归及静态检查通过，27组当前渲染与批准设计一致。[本轮证据](../docs/quality/evidence/HERO-ARC-REMOVAL-20261021.md)记录原生与真机验收边界；未上传/发布，门禁未全齐，保留active。

AI自动替代复习词条：[`SPEC-20261020-AUTO-SUPERSEDED-REVIEW-02`](completed/FEAT-001-AUTO-SUPERSEDED-REVIEW-STATE.md)，`VERIFYING`。Spec02/Architecture02及具体DREV01均获用户批准；前后端已本地实现，自动化及真实MySQL5.7专项通过，完整原生/真机验收待补。见[证据](../docs/quality/evidence/AUTO-SUPERSEDED-REVIEW-20261020.md)。未部署，未达到完成门禁，保留active。

记录标题切换：[`SPEC-20261023-RECORD-TYPE-SWITCHER-01`](completed/FEAT-012-RECORD-TYPE-SWITCHER.md)，`VERIFYING`。用户选中标题方案后于2026-10-23要求完成代码，批准本Spec/Architecture01与DREV01。本地实现学习记录/旅行日记切换、学习表单保留和旅行领域组件复用；自动化及最终29态×3共87份合成原生证据见[实现记录](../docs/quality/evidence/RECORD-TYPES-IMPLEMENTATION-20261023.md)，真机等未闭环，未上传部署。

足迹文案精简：[`SPEC-20261018-FOOTPRINTS-UI-COPY-01`](completed/FEAT-012-FOOTPRINTS-UI-COPY.md)，`VERIFYING`。2026-10-23用户批准Spec01与[DREV02](../docs/design/frontend/prototypes/DREV-20261018-CHILD-PHOTO-FOOTPRINTS-02/FRONTEND-SPEC.md)，文案清单已应用本地生产路径，当前验证见上述实现记录。完整状态/真机与设计差异验收待补，主功能Spec04仍VERIFYING。

孩子照片足迹：[`SPEC-20261017-CHILD-PHOTO-FOOTPRINTS-04`](completed/FEAT-012-CHILD-PHOTO-FOOTPRINTS.md)，`VERIFYING`。2026-10-18用户“落地编写代码”批准实施Spec04/Architecture03；本地前后端、五表迁移与自动化已实现，见[Feature](../docs/domain/features/FEAT-012-child-photo-footprints.md)及[实现证据](../docs/quality/evidence/CHILD-FOOTPRINTS-IMPLEMENTATION-20261018.md)。后续29态×3合成原生及BUG-031真实MySQL5.7.44冻结回归已通过；DREV01冻结，完整原生/真机、设计差异、全球底图及真实AI/素材验收未完成，保留active，未部署/上传。

提醒授权自动补充：[`SPEC-20261017-NOTIFICATION-AUTO-RENEWAL-01`](completed/FEAT-011-NOTIFICATION-AUTO-RENEWAL.md)，`VERIFYING`。
用户“按照这个方案落地”批准Spec/架构/DREV；已本地实现成员计数、逐类冷却、事件去重与前端交互。
自动化及真实MySQL5.7已验证，真机/完整原生验收与独立评审待补；未提交或发布。状态入口为[FEAT-011](../docs/domain/features/FEAT-011-notification-auto-renewal.md)。

一条临时日程真实通知验收：[`OPS-SPEC-20261017-NOTIFICATION-SINGLE-EVENT-SMOKE-05`](completed/OPS-20261017-NOTIFICATION-SINGLE-EVENT-SMOKE.md)，`DONE`。用户明确批准家庭范围；仅1次创建0F58，原调度使当前账号18:49:19 CST sent/ok、日程额度1→0/expired，测试日程停用204、匹配0，031及配置不变。用户随后明确确认微信已收到，不代验其他成员/类型。

通知单接口权限修复：[`OPS-SPEC-20261017-NOTIFICATION-OPENAPI-PERMISSION-FIX-04`](completed/OPS-20261017-NOTIFICATION-OPENAPI-PERMISSION-FIX.md)，`DONE`；管理员添加唯一`/cgi-bin/message/subscribe/send`路径，截图及官方配置不变量通过；031 normal/100%、PUBLIC关闭。配置Spec不代验真实发送，后续-05独立获批并取得当前账号单条sent/ok。

通知502细化诊断：[`OPS-SPEC-20261017-NOTIFICATION-HTTP-DIAGNOSIS-03`](completed/OPS-20261017-NOTIFICATION-502-DETAIL-DIAGNOSIS.md)，`DONE`；专项63、完整后端581/19 skipped、前端244及容器门禁通过；033 HTTP502无有效数字码、HTTPS URLError，版本及任务已清理。必要权限由-04补齐，-05单条原链路sent/ok完成运行验证；旧30次内部码不可回溯，不能完全归因所有历史失败。

通知诊断灰度部署范围修订：[`OPS-SPEC-20261017-NOTIFICATION-HTTP-DIAGNOSIS-02`](completed/OPS-20261017-NOTIFICATION-GRAY-DEBUG-DEPLOYMENT.md)，`DONE`；032实测HTTP502后版本及任务已清理，031保持100%；必要权限缺口由-04修复，-05补齐单条运行证据后闭环。

通知HTTP失败原因隔离诊断：[`OPS-SPEC-20261017-NOTIFICATION-HTTP-DIAGNOSIS-01`](completed/OPS-20261017-NOTIFICATION-HTTP-DIAGNOSIS.md)，`DONE`；云内502及清理、必要权限缺口证据、-04修复及-05单条成功验证均已闭环；不宣称旧30次精确状态或所有原因已恢复，见[证据](../docs/quality/evidence/NOTIFICATION-HTTP-DIAGNOSIS-20261017.md)。

复习完成后科目跳序修复：[`BUG-SPEC-20261016-REVIEW-SUBJECT-ORDER-01`](completed/BUG-029-REVIEW-SUBJECT-ORDER.md)，`VERIFYING`；后端518项、前端244项、补充MySQL18项和冻结镜像门禁通过；灰度031 normal/0%流量，定向smoke与全量人工门禁待完成，见[发布记录](../docs/deploy/releases/20261016-review-subject-order-backend.md)。

历史设计脚本lint清理：[`SPEC-20261016-RELEASE-LINT-01`](completed/CHORE-20261016-RELEASE-LINT.md)，用户明确批准，`DONE`；5个脚本等价整理，新旧168个输出哈希相同，批准快照未变，全仓Ruff通过。

今日按钮与编辑计划分页统一：[`SPEC-20261014-ACTION-PAGER-CONSISTENCY-02`](completed/FEAT-010-TODAY-ACTION-STYLE.md)，本地实现，VERIFYING；两项功能提交前联合核对见[`验证记录`](../docs/quality/evidence/TWO-FEATURE-PRECOMMIT-20261015.md)。

学科管理与移出入口统一：[`SPEC-20261014-SUBJECT-MANAGEMENT-01`](completed/FEAT-001-SUBJECT-MANAGEMENT-CONSISTENCY.md)，本地实现，VERIFYING；当前事实见FEAT-001、UI-001及`docs/quality/evidence/SUBJECT-MANAGEMENT-20261015.md`，未上传或发布。

```text
specs/
├── _templates/
├── active/
├── completed/
├── evidence/
└── rejected/
```

- `_templates/`：只存模板，不在模板内记录真实任务。
- `active/`：已批准或正在实现/验证的任务。
- `completed/`：开发已完成的任务；对应实现已云端交付即可认定开发DONE，未完成验收独立保留。
- `evidence/`：新EVD的版本绑定与执行索引；模板为[EVIDENCE-TEMPLATE](evidence/EVIDENCE-TEMPLATE.md)，历史 `docs/quality/evidence/` 保持原位置，不因规范合并追认结果。
- `rejected/`：明确否决或取消且保留理由有价值的任务。

目录可在首次使用时创建。

## Template selection

| Situation | Template |
|---|---|
| R1 局部、可逆变更 | `SPEC-LITE.md` |
| 新增或改变用户/系统行为 | `FEATURE-SPEC.md` |
| 修复错误行为或数据问题 | `BUGFIX-SPEC.md` |
| 保持行为、改变结构 | `REFACTOR-SPEC.md` |
| 初始化或迁移 AI Native 目录与边界 | `AI-NATIVE-MIGRATION-SPEC.md` |
| 中断或切换实现者 | `HANDOFF.md` |
| 独立代码/变更评审 | `REVIEW-REPORT.md` |
| 周/月/季度治理巡检 | `MAINTENANCE-REPORT.md` |

如果一个任务同时包含重构和行为变化：

1. 优先拆成两个 Spec；
2. 不能拆时使用 Feature/Bugfix Spec；
3. 把“行为变化”和“结构整理”的验收分别写清；
4. 不要用“重构”掩盖未批准的行为变化。

## Mandatory requirement workflow

任何改变行为、API、数据、架构、测试或文档事实的请求都必须：

1. 解析受影响的 Feature ID 和 `docs/domain/features/` 当前状态文档；若现有
   Feature 没有文档，先建立有证据的 Baseline。
2. 在实现前澄清用户意图，并处理与 Feature 当前行为或架构约束的冲突。
3. 从 `_templates/` 创建匹配的 Spec，并记录 Feature baseline revision、
   受影响章节和完成后的合并计划。
4. 取得用户对具体 Spec revision 的明确确认。
5. 只实现已确认的范围。
6. 执行覆盖所有 required test points 的测试，并记录已执行、失败和跳过的检查。
7. 关闭任务前，把验证后的最终事实合并回每个受影响 Feature 文档，替换过期
   正文，并追加 Spec、ADR、Release/Commit 和 Evidence 引用。
8. 对用户可见前端变更，先确认 `FRONTEND-DESIGN.md` 中 style、interaction、
   resolution baseline 已批准，再生成/更新仓库内可编辑 SVG 或自包含 HTML 原型，记录 UI-ID、
   Design Revision、源文件与视口/状态导出的 SHA-256 manifest；用户确认具体 Spec + Design revision 后才能编码。
9. 前端关闭时把最终事实语义合并到 UI current-state，并添加设计源文件、snapshot、
   commit 和验证引用。


每份任务 Spec 必须在相关时包含以下设计视图；不适用时写 `N/A` 和理由，不得静默省略：

- link/call graph；
- sequence diagram；
- state machine；
- architecture diagram；
- trade-offs 与 rejected alternatives；
- 预期修改、新增、移动和删除的文件；
- 与验收标准对应的 required test points。

仅仅创建了 Spec 或由 Agent 生成了 Spec，不代表它已经获得批准。

当任务是项目初始化，或改变模块边界、共性抽象、依赖方向、扩展点时，
Spec 还必须包含：

- 按目的/领域进行的模块划分和 Owner；
- 文件/组件职责及拆分理由，避免 God file；
- 共性代码抽取或暂不抽取的理由、Owner 和 Contract；
- 模块/Package 依赖 DAG 及循环依赖检测；
- 架构选择理由、备选方案、Trade-offs 和重审条件；
- open/closed/deferred 扩展轴；
- 每个 open 扩展点的兼容、隔离、资源、安全、观测和测试要求；
- 用户或架构 Owner 对 Architecture revision 的确认。

## Frontend design gate

All task templates include a `Frontend Design Impact and Repository-native Approval`
section. `Frontend impact: yes` requires:

- approved project frontend baseline revision;
- approved project frontend engineering constraint revision;
- affected frontend quality dimensions and rule/budget IDs;
- verification plan, retained evidence, and approved deviations;

- affected UI-ID(s) and UI current-state document(s);
- repository-local editable SVG or self-contained HTML design source and SHA-256;
- proposed and approved Design Revision;
- required state/viewport exports;
- explicit approval of Task Spec revision + Design Revision;
- immutable approval snapshot manifest;
- UI current-state merge owner and verification plan.

`Frontend impact: no` requires a reason. A frontend implementation-only change may have `Frontend impact: no` while
still affecting engineering quality; it must cite the FEC revision and select
quality dimensions when component/state/form, accessibility, browser,
performance, security/privacy, data-viz, observability, or similar facts change. A pure internal refactor or restoration
to a still-valid approved design may reuse that Design Revision. Required viewport/state
exports must match the immutable SHA-256 approval manifest. Native Mini Program
geometry and three-viewport/device evidence remain required under the FEC and test policy.
External design tools, node URLs and tool-availability waivers are not required.

## Naming

Recommended:

```text
specs/active/<YYYY-MM-DD>-<task-id>-<short-slug>/SPEC.md
specs/active/<YYYY-MM-DD>-<task-id>-<short-slug>/HANDOFF.md
specs/active/<YYYY-MM-DD>-<task-id>-<short-slug>/REVIEW.md
```

Example:

```text
specs/active/2026-08-17-AUTH-142-resource-authorization/SPEC.md
```

稳定 ID 应来自现有 issue/task 系统；没有时使用仓库内唯一短 ID。

## Lifecycle rules

1. `DRAFT`：设计中；凡受 Mandatory requirement workflow 约束的变更均不允许实现。
2. `READY_FOR_REVIEW`：完整但未批准。
3. `APPROVED`：批准人和日期已记录。
4. `IMPLEMENTING`：仅实现批准范围。
5. `VERIFYING`：未完成对应交付的实现处于验证阶段；已云端交付的开发不再仅因后续验收待补保留此开发状态。
6. `DONE`：开发完成，移到 `completed/`。按2026-10-26用户规则，核对匹配范围/源码的后端正常部署或小程序开发版本成功上传即满足；两端分别核对，旧包不能关闭后续本地增量。验收结果与发布阶段独立保留，原必需检查/人工发布门禁继续执行。
7. `BLOCKED`：记录阻碍、Owner 和恢复条件。
8. `CANCELLED/REJECTED`：记录原因；有长期价值时移到 `rejected/`。

## Change control

- 上游产品/架构决定改变时，更新同一份 Spec 并记录 revision。
- 实现中发现新事实时，不静默扩展范围。
- 验收标准在实现前确定；实现者不能为适配代码而自行弱化。
- Feature 文档在任务开始时提供当前基线，在任务关闭时吸收最终状态；不要把
  多份历史 Spec 当作当前状态的替代品。
- Feature 正文是可重写的 current-state snapshot；Change References 保存历史。
- 仅过程性对话不写入 Spec；只保留影响恢复、决策或验收的内容。
- 完成后保留最终行为、关键决策和证据；删除过期 Handoff 临时信息。

## Minimal approval record

所有受 Mandatory requirement workflow 约束的变更必须包含：

```text
Approved scope:
Approved by:
Approval date:
Spec revision:
Known accepted risks:
```

聊天中的“可以”“继续”只有能明确映射到某一 Spec revision 时才算批准。
