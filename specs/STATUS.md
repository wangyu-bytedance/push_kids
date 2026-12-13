# Spec 开发状态与独立验收清单 — 2026-12-12

2026-12-13 [学习照片知识目标归并](active/FEAT-001-IDENTIFY-TARGETS.md) · IDENTIFY-TARGETS-04 / IDENTIFY-ARCH-04 · VERIFYING，识别分支验证，家长验收与云交付待完成。

2026-12-13 [学习照片三科校准](active/FEAT-001-IDENTIFY-CALIBRATION.md) · IDENTIFY-CALIBRATION-03 / IDENTIFY-ARCH-03 · VERIFYING

2026-12-13 [知识点 ID 优先与历史回退](active/FEAT-001-IDENTIFY-ID-FIRST.md) · IDENTIFY-ID-FIRST-02 / IDENTIFY-ARCH-02 · VERIFYING

2026-12-13 [学习照片按题识别和知识点归并](active/FEAT-001-QUESTION-FIRST-IDENTIFY.md) · QUESTION-FIRST-01 / IDENTIFY-ARCH-01 · VERIFYING

Education 迁移的[首轮交接](evidence/education-20261212/EDU-10/HANDOFF.md)和[审阅包](evidence/education-20261212/EDU-10/REVIEW-PACKAGE-01.md)保留当时状态。五项方案及合同 03 对应接线已批。双库 HTTP 通过了部分合成用例，评审发现的误收和不完整自动保存仍阻断启用，见[集成记录](evidence/education-20261212/EDU-10/INTEGRATION-04.md)。

2026-12-12 [Education 迁移总方案](EDUCATION-MINIPROGRAM-20261212.md) · [11 个并行会话](education/EDU-SESSION-REGISTRY-01.json) · [研发授权和落点](education/EDU-SESSION-EXECUTION-20261212.md)。EDU-MP-PLAN-02 / ARCH-01，00/10-SPEC-03、01…08-SPEC-02 主范围获批，09-SPEC-01 仅延期。合同 02 与 [03 增量](evidence/education-20261212/EDU-00/FROZEN-03.sha256)已冻结，07/08 两份原始风格设计与共享提案已批准。[UI05 已交接](evidence/UI05-EDUCATION-HANDOFF-20261212.md)，客户端沿用现有宿主，分域接线和联验进行中。[设计核对 R1](evidence/education-20261212/REVIEW-CONTRACTS-02-R1.md) 仍待闭环。66 图人工金标、实际评测、原生及独立实现评审尚未完成。未云交付，均留 active。

[产品重构计划](PRODUCT-REFACTOR-20261212.md)的第 6 项已批准 Spec、架构和 DREV，用户指定先实施 6A。第 5 项也已获批并[在本地接入日程](evidence/EVD-20261212-TODAY-SCHEDULES-01.md)，6B 已基于第 2、3、5 项本地实现。未上传。第 1、2、4 项已另行批准，第 3 项已获批并在本地实现。[6A 执行记录](evidence/EVD-20261212-NAVIGATION-01.md) · [初稿检查](evidence/EVD-20261212-PRODUCT-REFACTOR-SPECS-01.md)。

| 新增Spec | revision | 状态 |
|---|---|---|
| [今日提示与日程操作顺序](active/UI-20261212-FUTURE-REVIEW-NOTICE.md) | UI-INTERACTION-SPEC-06 | APPROVED / LOCAL_IMPLEMENTED / DELIVERY_PENDING；96组原生+12组handler桥接PASS，预算FAIL、真机/云交付NOT_RUN |
| [设置空态布局](active/UI-20261213-SETTINGS-EMPTY.md) | SETTINGS-EMPTY-SPEC-01 | APPROVED / LOCAL_IMPLEMENTED / DELIVERY_PENDING；全前端715PASS；原生及资源结果见[当前证据](evidence/EVD-20261213-UI06-SETTINGS-EMPTY.md)，未云交付 |
| [今日、记录与科目设置交互优化（合并）](active/UI-20261212-INTERACTION-SIMPLIFICATION.md) | UI-INTERACTION-SPEC-05 / ARCH-02 | APPROVED / LOCAL_VERIFIED / DELIVERY_PENDING · 560前端、1954后端/194SKIP、708组原生PASS；独立第三轮APPROVE、四个稳定发现均fixed。无云交付，留active |
| [保留家长编辑的草稿](active/FEAT-001-KEEP-EDITED-DRAFT.md) | KEEP-EDITED-DRAFT-SPEC-01 | IMPLEMENTING · 服务端可读写编辑副本，确认页和历史详情待设计批准后接入 |
| [按教材按需匹配与 AI 补充](active/FEAT-001-TEXTBOOK-MCP-KNOWLEDGE.md) | TEXTBOOK-MCP-KNOWLEDGE-SPEC-01 | IMPLEMENTING · [后端联调](evidence/EVD-20261212-LEARNING-3456-01.md)，两个新开关默认关闭，待设计批准 |
| [规范知识身份与去重](active/FEAT-001-CANONICAL-KNOWLEDGE-INTAKE.md) | CANONICAL-KNOWLEDGE-SPEC-01 | VERIFYING · [本地联调](evidence/EVD-20261212-INTAKE-01.md) |
| [统一上传与自动保存](active/FEAT-001-AUTOMATIC-INTAKE-SAVE.md) | AUTO-INTAKE-SPEC-01 | VERIFYING · [本地联调](evidence/EVD-20261212-INTAKE-01.md) |
| [错题集](active/FEAT-017-MISTAKE-NOTEBOOK.md) | MISTAKE-NOTEBOOK-SPEC-01 | VERIFYING · [本地联调](evidence/EVD-20261212-MISTAKE-NOTEBOOK-01.md) |
| [错题录入与待复习（3B）](active/FEAT-017-MISTAKE-REVIEW.md) | MISTAKE-REVIEW-SPEC-01 | IMPLEMENTING · 两态与作答回执已接入后端，结果页和筛选待设计批准 |
| [错题独立核对](active/FEAT-017-AI-MISTAKE-CHECK.md) | AI-MISTAKE-CHECK-SPEC-01 | VERIFYING · [判题与 6B](evidence/EVD-20261212-AI-MISTAKE-AND-NAV-01.md)，默认关闭 |
| [复习知识点与考点](active/FEAT-001-FEAT-014-FOCUSED-REVIEW.md) | FOCUSED-REVIEW-SPEC-01 | VERIFYING · [本地联调](evidence/EVD-20261212-INTAKE-01.md) |
| [日程并今日](active/FEAT-001-TODAY-SCHEDULES.md) | TODAY-SCHEDULES-SPEC-01 | VERIFYING · 两宿主本地接入，未上传 |
| [导航与旅游入口](active/FEAT-001-NAVIGATION-SIMPLIFICATION.md) | NAV-SIMPLIFICATION-SPEC-01 | VERIFYING · 6A、6B 均已本地实现 |

[FEAT-001 通过 MCP 查询课程标准](active/FEAT-001-MCP-CURRICULUM.md) `SPEC-20261212-MCP-01` / `ARCH-20261212-MCP-01` 为 VERIFYING。用户已确认非商用。[独立实网验证](evidence/EVD-20261212-MCP-KEBIAO-01.md)与[应用实测](evidence/EVD-20261212-MCP-IMPLEMENTATION-01.md)见证据，未交付云端。

[前后端确定无调用代码清理](active/REFACTOR-20261211-UNUSED-CODE-CLEANUP.md) `CLEANUP-20261211-01` / `CLEANUP-ARCH-01` 已于2026-12-11获用户“确认”批准，状态 VERIFYING。生产净减265行、旧测试净减37行，产品能力保持；前端435PASS及静态通过。原配置两轮1FAIL/1484PASS/146SKIP保留，受控基线/当前复现通知调度与内存SQLite竞争；隔离默认通知配置后全量1485PASS/146SKIP/exit0，夹具ISS保持OPEN。独立首轮0增量缺陷、验证INCOMPLETE；2026-12-12诊断增量复评APPROVE / scoped PASS，证据缺口解除，非夹具修复或原环境全绿。[证据](evidence/EVD-20261211-UNUSED-CODE-CLEANUP.md)。本地清理已验证，无本轮部署/上传，不属于开发 DONE。

[今日补入三条Spec02](completed/OPS-20261208-ADD-THREE-REVIEWS-TODAY.md) DONE/completed：已生产提交，原3complete+新3pending，总30分钟；新连接verified、幂等already_applied及原服务READ ONLY 3卡/14题通过。最终全量1492PASS/146SKIP、真实MySQL15PASS、独立第二轮APPROVE。HTTP/原生/真机/家长review、备份恢复NOT_RUN，历史404根因PARTIAL，验收缺项独立保留。[交付EVD](evidence/EVD-20261208-ADD-THREE-TODAY.md)。旧Spec01过期零提交CANCELLED/rejected，不追认开发DONE。

[旧前端/旧接口复用](completed/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS.md) Spec02 / Architecture02 按用户最新批准撤回未发布增量，DONE/completed；最终源码精确覆盖于既有交付，无需重新发布。[Spec01](rejected/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS-SPEC01.md)已CANCELLED/rejected，历史测试/发布失败保持，不当作当前发布候选。客户端209文件匹配旧上传清单，原服务生产只读核验124摘要/354考点/648题；无本轮写入、上传或部署。当前核验/归档状态见[本轮证据](evidence/EVD-20261207-OLD-REVIEW-PATHS.md)，真机/HTTP未验。

[逐项明细数据库切片](completed/FEAT-001-FEAT-014-CATALOG-REVIEW-DETAILS.md)已DONE/completed：124材料/354考点/648题、118ready/6needs_confirmation，独立SQL后像与旧身份/日期/进度保护一致。六项指定资料缺口使内容验收PARTIAL；未发布UI/API已按用户要求撤回，旧前端/旧接口核验由上述Spec02记录。首检当前由[12月7日启动维护](completed/OPS-20261207-REVIEW-PLAN-START-TODAY.md)分批释放，下方126条和12月8日起为旧清理时点的历史状态。[数据库证据](evidence/EVD-20261207-CATALOG-DETAILS-DATABASE.md)

[旺仔旧学习清理与126项重建](completed/OPS-20261207-CLEAN-REBUILD-LEARNING-CATALOG.md)修订02为DONE/completed，R3复评APPROVE；生产清旧存量verified并解冻。仅语文52/数学19/英语55，零进度，12月8日起30分钟预算/7周分批首检。真实微信100天报表52/55/19、库存126/已替代0、历史3通过；完整题库与缺图内容PARTIAL，真机/隔离恢复NOT_RUN。[证据](evidence/EVD-20261207-CLEAN-REBUILD.md)

[三科目录刷新](completed/OPS-20261206-THREE-SUBJECT-CATALOG-REFRESH.md)为DONE，原验收PARTIAL。12:50历史阶段保留120学习/449反馈及8待核项，建立259历史关系；该保留决定已由清旧重建02取代。048/100%保持，历史执行与缺项见[原证据](evidence/EVD-20261207-THREE-SUBJECT-CATALOG-APPLY.md)。

[KG-MATH-03](active/BUG-20261130-EVIDENCED-MATH-METHOD-IDENTITY.md) 为 READY_FOR_REVIEW。staged-20 固定 40 最终 40/40，但明确的同批两数字描述标题仍能产生重复进度，拟将身份判断移到学科方法与本次直接证据。

[照片知识生成失败与数学分合重复复习](completed/BUG-20261130-KNOWLEDGE-GENERATION-AND-MATH-REVIEW.md) `KG-MATH-01` 已随 045 零流量灰度交付，开发 DONE。11月30日核验时044正常承载100%流量、题库开启；当前为048，见页首。修复前近 30 天为 36/38，取消 3 笔另计。045 的线上 99% 目标待验。

[复杂照片的逐目标纠正方案](completed/BUG-20261130-COMPLEX-PHOTO-GENERATION.md) `KG-MATH-02` 已随 045 零流量灰度交付，开发 DONE，验收 PARTIAL。staged-20 的复杂正例为 6/6，定向微信验证待执行。[发布记录](../docs/deploy/releases/20261130-knowledge-generation-backend.md)

[FEAT-016 学习截图上传前裁剪](completed/FEAT-016-LEARNING-PHOTO-CROP.md)随 0.1.22 开发版交付，开发 `DONE`。两档六主题 120 组原生模拟器及云端 044 的新增和补传已通过。体验版待管理员设置，设备和可访问性待验。[实施与云联调证据](evidence/EVD-20261130-LEARNING-PHOTO-CROP-01.md)

[裁剪按钮文字对齐修正](completed/BUG-20261130-CROP-BUTTON-ALIGNMENT.md)随 0.1.23 开发版交付，开发 `DONE`，验收 `PARTIAL`。用户批准的 390×844 原始风格精确调整场景通过，其他原生矩阵及真机未运行。[0.1.23 发布记录](../docs/deploy/releases/20261130-client-0.1.23-upload.md)

[2026-11-24 评审修复](completed/BUG-20261124-CORE-REVIEW-REMEDIATION.md) 已随 048 交付，开发 DONE。验收 PARTIAL，双家庭、真实通知和管理员切换回执待核。[联合发布记录](../docs/deploy/releases/20261207-core-and-catalog-backend.md)

前端交付 [0.1.21](../docs/deploy/releases/20261116-client-0.1.21-upload.md)已完成微信开发上传，产品负责人已确认设为体验版。11 月 16 日的生产核验为 042 和 Schema 0030。该次完整验收为 PARTIAL，微信审核与正式发布状态待核验。

[复用现有服务备题](completed/FEAT-001-FEAT-014-IN-SERVICE-REVIEW-RUNNER.md)已随 043 零流量灰度实现云交付，开发 `DONE`。11 月 16 日验收时，042 承载正式流量且题库关闭。11 月 30 日的开关及流量核验见本页首条，备题恢复和真机验收沿用各自证据。

2026-11-16 [FEAT-001/014 知识考点、建议题与今日抽样](completed/FEAT-001-FEAT-014-KNOWLEDGE-EXAM-QUESTIONS.md)由 042 后端和 0.1.21 开发版匹配交付，开发 `DONE / completed`。两视口本地联调、六主题 180 组原生检查和真实微信既有七项读取通过。本次上传依用户指令移除真实双账号和图片所有者验收门禁。生产题库仍关闭，长期云备题任务和真机待验。原历史清单 45 批、264 个知识点已回填，256 个完整备题，合计落库 1,158 道建议题。第 36 批和新增补充批各 6 个知识点待批准。[本地实施证据](evidence/EVD-20261115-KNOWLEDGE-EXAM-QUESTIONS-01.md) · [发布记录](evidence/EVD-20261115-KNOWLEDGE-RELEASE-PREFLIGHT.md)

[GOV-004](completed/GOV-004-AGENT-DEVICE-CHECK-MATRIX.md) 已完成本地治理交付，`DONE/completed`。Agent 日常检查采用 iPhone 14 系列代表的 390×844、430×932 两档；在途主题任务的产品验收和云交付状态独立记录。

2026-11-14 [GOV-008](completed/GOV-008-CODEX-COST-BASED-MODEL-ROUTING.md) 已完成本地治理交付，`DONE/completed`。默认 Sol 6.1 High、Standard；小修直接做，按需派发 Luna High，R2/R3 仍独立评审。排除 Sol 6.0 和 Astra。派发已本机实测，实际成本降幅 `NOT_MEASURED`。[验证证据](evidence/EVD-20261114-GOV008-CODEX-COST-ROUTING.md)

2026-11-14 [GOV-007](completed/GOV-007-CODEX-STAGE-MODELS.md) 为三阶段固定选型的历史交付，`DONE/completed`。保留当时派发验证与教材固定用量复算，现行配置见 GOV-008。

2026-11-14 [GOV-005](completed/GOV-005-CODEX-MODEL-HANDOFF.md) 已完成本地治理交付，`DONE/completed`。原 R1 样例验证了当时的 Luna High 实现和 Sol 6.1 High 独立评审。现行档位见 GOV-008。[原验证与评审证据](evidence/EVD-20261114-GOV005-CODEX-HANDOFF.md)

2026-11-14 [GOV-006](completed/GOV-006-CODEX-DELEGATION-TRIAGE.md) 已完成本地治理交付，`DONE/completed`。主代理按风险和总开销选择是否委派。简单 R1 样例在同一聊天完成实现和验收，未启动子代理。

前次全栈交付：[040 / 0.1.18](../docs/deploy/releases/20261106-fullstack-040-client-0.1.18.md)，后端normal/100%、生产0027，客户端官方上传1,200,417字节并bump。适用自动化、v2质量、原生主路径及生产只读smoke通过；完整验收PARTIAL。家长内容PENDING、线上生成成功率NOT_MEASURED、设备/可访问性NOT_RUN，体验/提审/正式发布未推进，备份保留数量因站点策略待人工核对。

按用户批准的[GOV-002](completed/GOV-002-CLOUD-DELIVERY-DEVELOPMENT-COMPLETION.md)，云交付匹配实现即开发DONE；不追认缺失批准或把验收缺项改PASS。040与0.1.18覆盖下列11份，均已DONE并迁completed：

| Spec | 匹配交付 / 独立验收 |
|---|---|
| [BUG-036-KNOWLEDGE-GENERATION-FINAL-PROPOSAL](completed/BUG-036-KNOWLEDGE-GENERATION-FINAL-PROPOSAL.md) | 040/0027或0.1.18覆盖对应范围；原失败/设备/内容缺项见Spec交付节与新EVD |
| [BUG-036-CHECKPOINT-RETRY-STRATEGY](completed/BUG-036-CHECKPOINT-RETRY-STRATEGY.md) | 040/0027或0.1.18覆盖对应范围；原失败/设备/内容缺项见Spec交付节与新EVD |
| [BUG-036-SOURCE-GROUNDED-CONTENT-REPAIR](completed/BUG-036-SOURCE-GROUNDED-CONTENT-REPAIR.md) | 040/0027或0.1.18覆盖对应范围；原失败/设备/内容缺项见Spec交付节与新EVD |
| [BUG-036-FIXED40-SUCCESS-REPAIR](completed/BUG-036-FIXED40-SUCCESS-REPAIR.md) | 040/0027或0.1.18覆盖对应范围；原失败/设备/内容缺项见Spec交付节与新EVD |
| [BUG-036-SYSTEM-ONE-ACCEPTANCE](completed/BUG-036-SYSTEM-ONE-ACCEPTANCE.md) | 040/0027或0.1.18覆盖对应范围；原失败/设备/内容缺项见Spec交付节与新EVD |
| [BUG-036-FIXED40-MATERIAL-ALIGNMENT](completed/BUG-036-FIXED40-MATERIAL-ALIGNMENT.md) | 040/0027或0.1.18覆盖对应范围；原失败/设备/内容缺项见Spec交付节与新EVD |
| [FEAT-001-CHINA-WORKDAY-SCHEDULES](completed/FEAT-001-CHINA-WORKDAY-SCHEDULES.md) | 040/0027或0.1.18覆盖对应范围；原失败/设备/内容缺项见Spec交付节与新EVD |
| [FEAT-001-WORKDAY-COPY-CLEANUP](completed/FEAT-001-WORKDAY-COPY-CLEANUP.md) | 040/0027或0.1.18覆盖对应范围；原失败/设备/内容缺项见Spec交付节与新EVD |
| [BUG-033-CHILD-ARCHIVE-UI](completed/BUG-033-CHILD-ARCHIVE-UI.md) | 040/0027或0.1.18覆盖对应范围；原失败/设备/内容缺项见Spec交付节与新EVD |
| [BUG-037-REPORT-FOOTER-TIPS](completed/BUG-037-REPORT-FOOTER-TIPS.md) | 040/0027或0.1.18覆盖对应范围；原失败/设备/内容缺项见Spec交付节与新EVD |
| [OPS-20261105-FULLSTACK-UPDATE](completed/OPS-20261105-FULLSTACK-UPDATE.md) | 040/0027或0.1.18覆盖对应范围；原失败/设备/内容缺项见Spec交付节与新EVD |

| 分类 | 数量 | 当前含义 |
|---|---:|---|
| completed完成记录 | 141 | 包含045交付的KG-MATH-01/02、048交付的CORE修复、生产0031三科刷新及清旧重建02 |
| completed阶段设计 | 1 | DESIGN-001保留STAGE_COMPLETE |
| active DRAFT | 0 | 暂无 |
| active READY_FOR_REVIEW | 4 | [竞赛学习 Spec03](active/FEAT-015-COMPETITION-LEARNING.md)入口暂缓。DOC-003、按知识点归并、KG-MATH-03待批准实施 |
| active IMPLEMENTING | 3 | [教材匹配](active/FEAT-001-TEXTBOOK-MCP-KNOWLEDGE.md)、[错题 3B](active/FEAT-017-MISTAKE-REVIEW.md)、[保留编辑](active/FEAT-001-KEEP-EDITED-DRAFT.md)已获实施和架构批准。后端本地实现并通过独立评审，小程序待各 DREV-01 批准。 |
| active APPROVED | 4 | 另行批准的集成复核与三个问题 |
| active VERIFYING | 12 | 产品重构第 1、2、3、4 项本地联调，第 5 项日程并入今日、6A 旅行入口本地实施，6B 切换与错题判题本地验证中。 MCP 课标检索待交付。CLOUD-002 完整执行入口与独立复评待验。[教材校准](active/FEAT-001-TEXTBOOK-GROUNDED-KNOWLEDGE.md)、[今日复习题单](active/FEAT-014-DAILY-REVIEW-WORKSHEET.md)和[无调用代码清理](active/REFACTOR-20261211-UNUSED-CODE-CLEANUP.md)待匹配交付 |
| active BLOCKED | 1 | 旧10/13候选缓存OPS，34/40 FAIL、未部署，未作取消处置 |
| rejected | 22 | 归档原因见各文件，包含被获批三科方案替代且未独立实施的拼音草案 |

按三个目录直接包含的 Markdown 文件统计，本次核对合计188份，completed142 / active24 / rejected22；根目录产品计划、ADR和evidence不计入。其他会话在途状态以其Spec及owner更新为准。旧[缓存OPS](active/OPS-20261101-BUG036-CACHE02-DEPLOYMENT.md)固定于154个文件的10/13候选，保持BLOCKED。DOC-003继续待具体批准。

2026-11-14 [今日复习题单 FEAT-014 Spec01](active/FEAT-014-DAILY-REVIEW-WORKSHEET.md) 已获批准并本地实现。方舟搜索不可用或关闭时继续尝试 AI 出题，取得可核验引用时显示题目参考。[本地实施证据](evidence/EVD-20261114-FEAT014-IMPLEMENTATION-01.md)单列本地、设备和云端；目前云托管不能启用题单。

[DESIGN-005 Spec01](completed/DESIGN-005-CHILD-SWITCH-HEADER.md)和 DREV-20261108-CHILD-SWITCH-01 随 0.1.20 开发上传，开发 DONE，验收 PARTIAL。孩子切换统一在标题行右侧，原始风格日程与报表插画改作页头背景。[原生证据](evidence/design005-20261108/README.md)

随 0.1.19 交付的 [DESIGN-002 Spec08](completed/DESIGN-002-GLOBAL-UI-CONSISTENCY.md)、[DESIGN-003 Spec01](completed/DESIGN-003-THEME-VISUAL-REFINEMENT.md) 和 [DESIGN-004 Spec01](completed/DESIGN-004-HEADER-BLEND.md) 均为 DONE / completed。370 项前端回归、两档 216 组页头及六主题记录菜单、风格切换通过。430×932 另有 30 组照片入口和异常状态通过。完整矩阵、真机、辅助功能及独立 Review 待验。[本轮证据](evidence/client-release-20261108/README.md)

本轮固定40 v2是获批材料Spec07后唯一完整40/40，各科15/15、零empty/pending/formal；原37/40 FAIL、历史34/40和43/45等保持原版本。实际生产七路GET200只证明读取，不是AI生成、正式确认或线上成功率。归档不推进体验版/审核/正式发布。

## 历史开发归档与独立验收记录

下列2026-10-26等原时点结论保持历史范围。当前数量、版本与后续交付以上文和各Spec交付节为准，不把旧时点“未部署/仍active”读成当前开发状态。

## 3. 本次开发DONE归档与待验项（41份）

下列待验项从原Spec/证据保留，独立于开发DONE管理；本轮没有补跑这些验收，也没有将缺项改为PASS。Owner和恢复条件沿用各Spec；需要产品/设备/真实内容时由相应验收者执行。

| 已归档Spec | 独立保留的验收/证据归并事项 | 原依据 |
|---|---|---|
| [BUG-028 — 分阶段材料分析、受控并发与失败恢复](completed/BUG-028-STAGED-ANALYSIS-RELIABILITY.md) | 完整历史消融、人工语义/费用验收及旧实验消费者退出；合成112次不代验 | [原证据](../docs/quality/evidence/BUG-028-STAGED-ANALYSIS.md) |
| [BUG-029 — 完成复习条目后科目分组跳序](completed/BUG-029-REVIEW-SUBJECT-ORDER.md) | 定向业务反馈保序、共存/指标验收未留完整证据；后续031全量记录不代验 | [原证据](../docs/quality/evidence/REVIEW-SUBJECT-ORDER-20261016.md) |
| [BUG-030 — 删除背景中类似头发丝的细弧线 (Spec Lite)](completed/BUG-030-HERO-BACKGROUND-ARC.md) | 完整原生/长内容/大字体、iOS/Android及用户视觉验收 | [原证据](../docs/quality/evidence/HERO-ARC-REMOVAL-20261021.md) |
| [BUG-032 — 记录页照片入口、顶部选择与学习入口回归](completed/BUG-032-RECORD-ENTRY-CONTEXT.md) | 系统picker真实选择/取消、OS操作、独立评审及真机/可访问性 | [原证据](../docs/quality/evidence/record-entry-20261024/README.md) |
| [BUG-034 — 旅行按钮一致性与倒序时间线](completed/BUG-034-FOOTPRINTS-CONTROLS-TIMELINE.md) | 设备/读屏/大字体与家长真实数据验收；三视口54组已补齐 | [原证据](../docs/quality/evidence/footprints-timeline-20261024/README.md) |
| [BUG — CRUD账号Schema readiness与触发器元数据权限隔离](completed/BUG-CRUD-SCHEMA-READINESS.md) | 用户业务写入/设备反馈；037接管和20项读取已通过 | [原证据](../docs/quality/evidence/latest-backend-release-20261024/README.md) |
| [CLOUD-001 — 微信云托管、MySQL 与私有云存储迁移](completed/CLOUD-001-WECHAT-CLOUDBASE-STAGE1.md) | 独立R3评审、TP-005..010剩余真实staging项及隐私/删除门禁 | 见归档Spec原验收记录 |
| [FEAT-001 — 设置页课外活动按星期排序 (Spec Lite)](completed/FEAT-001-ACTIVITY-WEEKDAY-ORDER.md) | TP-004三视口原生证据；开发上传不代验 | [原证据](../docs/quality/evidence/ACTIVITY-WEEKDAY-ORDER-20261010.md) |
| [FEAT-001 — Ark 会话上下文复用开关](completed/FEAT-001-ARK-CONTEXT-REUSE-FLAG.md) | 用户要求的真实Ark配对延迟A/B及相应结论 | 见归档Spec原验收记录 |
| [FEAT-001 — AI 自动替代复习词条](completed/FEAT-001-AUTO-SUPERSEDED-REVIEW-STATE.md) | 三视口原生/真机、独立评审及最终事实核对；MySQL专项已有证据 | [原证据](../docs/quality/evidence/AUTO-SUPERSEDED-REVIEW-20261020.md) |
| [FEAT-001 — 卡片背景与插画全面接入](completed/FEAT-001-CARD-BACKGROUNDS-COMPLETE.md) | 完整原生状态矩阵、iOS/Android及用户视觉验收 | [原证据](../docs/quality/evidence/CARD-BACKGROUNDS-20261013.md) |
| [FEAT-001 — 空白日少量提前复习](completed/FEAT-001-EMPTY-DAY-EARLY-REVIEW.md) | 后续实库证据与各TP归并；完整原生/设备、独立评审及策略适用验收，开关仍关闭 | [原证据](../docs/quality/evidence/TODAY-LEARNING-IMPLEMENTATION-20261024.md) |
| [FEAT-001 — 每日复习科目覆盖与等待优先](completed/FEAT-001-FAIR-DAILY-REVIEW.md) | 原生三视口/真机、真实业务及全量AC/TP验收；首轮性能阻塞已由修订02关闭 | [原证据](../docs/quality/evidence/FAIR-REVIEW-PROJECTION-20261007.md) |
| [FEAT-001 — 公平复习索引投影与迁移兼容补充方案](completed/FEAT-001-FAIR-REVIEW-PERFORMANCE-AMENDMENT.md) | 性能/兼容本地证据已通过；父Spec原生与真实业务验收仍未闭合 | [原证据](../docs/quality/evidence/FAIR-REVIEW-PROJECTION-20261007.md) |
| [FEAT-001 — 精确原图与单知识点删除](completed/FEAT-001-PRECISE-SOURCE-AND-KNOWLEDGE-DELETION.md) | 原生/真机、独立审查及删除与反馈/确认的额外并行压力验证 | [原证据](../docs/quality/evidence/SOURCE-DELETE-20261006.md) |
| [FEAT-001 — 记录与日程纸艺插画](completed/FEAT-001-RECORD-CALENDAR-ILLUSTRATIONS.md) | 完整原生节点/截图、真机解码/交互及视觉验收 | [原证据](../docs/quality/evidence/RECORD-CALENDAR-ILLUSTRATIONS-20261013.md) |
| [FEAT-001 — 报表内历史记录与编辑计划折叠区](completed/FEAT-001-REPORT-DISCLOSURES.md) | TP-005 iOS/Android真机；0.1.13开发上传不代验 | [原证据](../docs/quality/evidence/REPORT-DISCLOSURES-20261011.md) |
| [FEAT-001 — 报表展开区视觉与交互修订（Spec Lite）](completed/FEAT-001-REPORT-PANELS-REFINEMENT.md) | 完整原生截图、字体放大/loading视觉及双平台真机 | [原证据](../docs/quality/evidence/REPORT-PANELS-20261013.md) |
| [FEAT-001 — 报表复习条目预览与手动调整](completed/FEAT-001-REVIEW-INVENTORY-AND-RESCHEDULING.md) | DREV03完整视觉导出/冻结manifest、原生三视口及真机 | [原证据](../docs/quality/evidence/REVIEW-MANAGEMENT-20261006.md) |
| [FEAT-001 — 复习条目按科目卡片展示（Spec Lite）](completed/FEAT-001-REVIEW-INVENTORY-GROUPED-CARDS.md) | 新版设计导出/完整manifest及真机；后续界面已另批重设计，未据此自动取消 | 见归档Spec原验收记录 |
| [FEAT-001 — 复习条目清单式改版（Spec Lite）](completed/FEAT-001-REVIEW-INVENTORY-REDESIGN.md) | 风险状态导出及iOS/Android真机；后续重设计不自动关闭前序验收 | [原证据](../docs/quality/evidence/review-inventory-redesign-20261010/) |
| [FEAT-001 / FEAT-010 — 设置列表与每日任务统一（Spec Lite）](completed/FEAT-001-SETTINGS-CONSISTENCY.md) | 320/390原生、完整截图和双平台真机；430八态已有证据 | [原证据](../docs/quality/evidence/SETTINGS-CONSISTENCY-20261013.md) |
| [FEAT-001 — 学科管理与删除入口统一（Spec Lite）](completed/FEAT-001-SUBJECT-MANAGEMENT-CONSISTENCY.md) | 原生确认框/完整视觉截图、iOS/Android及读屏 | [原证据](../docs/quality/evidence/SUBJECT-MANAGEMENT-20261015.md) |
| [FEAT-001 — Item 生成、每日复习与自适应复习策略统一设计](completed/FEAT-001-UNIFIED-ITEM-REVIEW-STRATEGY.md) | 受控Ark/实库分项证据、原生设备矩阵与独立评审；不能用后来全量测试整体代验 | 见归档Spec原验收记录 |
| [FEAT-001 — 家长语音输入学习内容](completed/FEAT-001-VOICE-INPUT.md) | 隐私声明生效/麦克风授权、目标插件条款、完整原生音频/设备及独立评审 | 见归档Spec原验收记录 |
| [FEAT-004 — 连续两日无新增知识时的单项增量学习建议](completed/FEAT-004-INCREMENTAL-LEARNING-PATH.md) | 后续实库证据与各TP归并；真实内容/主体适用条件、完整设备与独立评审，默认关闭 | [原证据](../docs/quality/evidence/TODAY-LEARNING-IMPLEMENTATION-20261024.md) |
| [FEAT-004 — 学习建议弹层精简与按钮层级（Spec Lite）](completed/FEAT-004-SUGGESTION-SHEET-REFINEMENT.md) | 真实设备/键盘/读屏/大字体及实现后独立只读复核 | [原证据](../docs/quality/evidence/SUGGESTION-SHEET-IMPLEMENTATION-20261024.md) |
| [FEAT-004 — 学习建议标题约束](completed/FEAT-004-SUGGESTION-TITLE-LIMIT.md) | TP-007真实iOS/Android、键盘、大字体及读屏；独立复核已通过 | [原证据](../docs/quality/evidence/SUGGESTION-TITLE-IMPLEMENTATION-20261024.md) |
| [FEAT-004 — 今日学习空区隐藏与样式统一（Spec Lite）](completed/FEAT-004-TODAY-CARD-VISIBILITY.md) | 真实设备/可访问性及独立复核；三视口81组已通过 | [原证据](../docs/quality/evidence/TODAY-CARD-IMPLEMENTATION-20261024.md) |
| [FEAT-009 — 每周不同日期使用不同时间](completed/FEAT-009-WEEKDAY-SPECIFIC-TIMES.md) | 具体DREV本地源/快照/批准、实库分项证据、原生/真机及独立评审；自记IMPLEMENTING | 见归档Spec原验收记录 |
| [FEAT-010 — 每日任务与今日区块自动折叠](completed/FEAT-010-DAILY-TASKS.md) | 完整原生/设备、生产写路径/多账号及所需独立审查证据 | [原证据](../docs/quality/evidence/DAILY-TASKS-20261012.md) |
| [FEAT-010 / FEAT-001 — 今日按钮与编辑计划分页统一（Spec Lite）](completed/FEAT-010-TODAY-ACTION-STYLE.md) | 320/390、报表内嵌、完整截图及iOS/Android；430部分状态已采集 | [原证据](../docs/quality/evidence/ACTION-PAGER-CONSISTENCY-20261015.md) |
| [FEAT-011 — 提醒授权自动补充](completed/FEAT-011-NOTIFICATION-AUTO-RENEWAL.md) | 真实授权/完整原生与真机矩阵、独立评审；旧单条通知收件不代验 | [原证据](../docs/quality/evidence/NOTIFICATION-AUTO-RENEWAL-IMPLEMENTATION-20261017.md) |
| [FEAT-012 — 孩子照片足迹](completed/FEAT-012-CHILD-PHOTO-FOOTPRINTS.md) | 完整原生/真机、设计差异、全球底图及真实AI/素材质量；MySQL专项不再全记未运行 | [原证据](../docs/quality/evidence/CHILD-FOOTPRINTS-IMPLEMENTATION-20261018.md) |
| [FEAT-012 — 足迹界面减法与 UI 文案要求](completed/FEAT-012-FOOTPRINTS-MINIMAL-UI.md) | 设备/可访问性、独立复核及家长验收；原生27组及430部分实际操作通过 | [原证据](../docs/quality/evidence/footprints-minimal-20261024/README.md) |
| [FEAT-012 — 足迹界面文案精简（Spec Lite）](completed/FEAT-012-FOOTPRINTS-UI-COPY.md) | 完整状态/真机、设计差异及主功能剩余验收；同后续入口Spec共用实施证据 | [原证据](../docs/quality/evidence/RECORD-TYPES-IMPLEMENTATION-20261023.md) |
| [FEAT-012 — 记录类型标题切换](completed/FEAT-012-RECORD-TYPE-SWITCHER.md) | 字体放大/键盘/读屏及双平台完整包真机；87组隔离原生不代验全球底图/素材 | [原证据](../docs/quality/evidence/RECORD-TYPES-IMPLEMENTATION-20261023.md) |
| [FEAT-013 — 学年升年级建议与家长共享确认](completed/FEAT-013-ANNUAL-GRADE-PROMOTION.md) | 修复后原生全链路、真实双平台/前后台、可访问性及双家长旧端 | [原证据](../docs/quality/evidence/ANNUAL-GRADE-IMPLEMENTATION-20261024.md) |
| [FEAT-013 — 年级确认弹窗精简（Spec Lite）](completed/FEAT-013-GRADE-DIALOG-SIMPLIFICATION.md) | 真实设备/大字体/读屏/焦点及全业务原生端到端 | [原证据](../docs/quality/evidence/GRADE-DIALOG-SIMPLIFICATION-IMPLEMENTATION-20261024.md) |
| [OPS-20261023 — 当前完整代码的服务端部署与客户端本地测试](completed/OPS-20261023-FULLSTACK-TEST-DEPLOYMENT.md) | R09真实写入/照片/隔离及产品验收；迁移/035接管已留证据 | [原证据](../docs/deploy/releases/20261023-fullstack-test-deployment.md) |
| [OPS-20261024 — 最新服务端部署与完整客户端本地测试](completed/OPS-20261024-LATEST-BACKEND-TEST-DEPLOYMENT.md) | R09用户真实业务/设备/内容反馈；037接管后读取已通过 | [原证据](../docs/deploy/releases/20261024-latest-backend-test-deployment.md) |

每份归档Spec头部记录DONE、实际交付依据、治理revision及原开发状态；原批准范围和执行证据保留在历史记录中。FEAT-009此前IMPLEMENTING但其逐日时段代码已进入交付包，本次按实际交付归档，既有设计/批准缺项继续保留。

2026-11-01旅行新增归档的独立验收缺项：BUG-035真实日期/完整正式确认、AI地点质量、媒体生命周期、
完整设备/可访问性与末尾独立评审，导入精简的iPhone/Android/EXIF保留率和完整家长验收，入口精简的
真实键盘/读屏/大字与体验全矩阵。照片回看/前后分页和双家庭非owner上传门禁由用户本轮确认PASS；
原NOT_RUN/PARTIAL/FAIL保持，开发DONE不等同平台体验或正式发布。

## 4. 活动任务与历史验收

| Spec | 开发状态 | 保留原因及下一步 |
|---|---|---|
| [FEAT-001 — MCP 课标检索](active/FEAT-001-MCP-CURRICULUM.md) | VERIFYING | 已本地实现并实测。默认关闭，真实流量启用前复核署名、原文使用及隐私。 |
| [KG-MATH-03 — 按方法和直接证据确认分合身份](active/BUG-20261130-EVIDENCED-MATH-METHOD-IDENTITY.md) | READY_FOR_REVIEW | 同批描述式标题可能产生第二份进度，新修订待批准。 |
| [OPS — BUG-036缓存10/13后端灰度交付](active/OPS-20261101-BUG036-CACHE02-DEPLOYMENT.md) | BLOCKED | 已批准并完成工具维护及其他门禁；冻结10/13固定40case34/40、各科低于90%FAIL，停止GRAY创建；实际039/100%，无匹配云交付 |
| [OPS — 当前前后端检查与全栈更新](completed/OPS-20261105-FULLSTACK-UPDATE.md) | BLOCKED | 已批准两项测试维护，988/48/359及静态PASS；另获批材料v2完整40/40通过，原37/40保留。93组原生状态节点/PNG已补，320/390目视归档/完整动作/设备与生产门禁未齐，无新云交付 |
| [BUG-036 — 固定40材料与证据规则对齐](completed/BUG-036-FIXED40-MATERIAL-ALIGNMENT.md) | VERIFYING | 已具体批准，仅新增v2一处词汇补充；原评分完整单轮40/40、各科15/15、零empty/pending/formal；原40/FAIL不变，内容review PENDING，无匹配云交付 |
| [BUG-033 — 档案归档区层级与文案精简（Spec Lite）](completed/BUG-033-CHILD-ARCHIVE-UI.md) | VERIFYING | 获批本地实施；42定向/349前端及原21组几何保持，OPS已补三视口21组节点/PNG、390确认框AX/取消。确认框视觉/完整设备及独立全范围Review待补；未匹配云交付 |
| [BUG-036 — 修复知识点提案中断与质量规则冲突](completed/BUG-036-KNOWLEDGE-GENERATION-FINAL-PROPOSAL.md) | VERIFYING | 批准范围本地09/13实现、832pass/46skip；同30为26输出/12内容PASS/10完整PASS，原PASS回退，内容FAIL；标签/全表审计PARTIAL，零测试写入，清理独立留证；未云交付/未DONE |
| [BUG-036 — 阶段缓存与明确重试策略补充](completed/BUG-036-CHECKPOINT-RETRY-STRATEGY.md) | VERIFYING | 已批准并本地10/13实施；116专项/857完整PASS、52条件skip、隔离MySQL8PASS；全库Ruff范围外FAIL与内容反证保留；未部署/未云交付，保持active |
| [BUG-036 — 全部失败素材原始证据核验与纠正](completed/BUG-036-SOURCE-GROUNDED-CONTENT-REPAIR.md) | VERIFYING | Spec03/Architecture03/Prompt05已批准，本地12/15、166专项/896全量PASS、52条件skip；两finding修复/第二轮0新问题；原30严格9PASS＋1正确拒绝、补充0/3、边界7/10，内容FAIL/原六回退3；资源/审计PARTIAL，无匹配云交付 |
| [BUG-036 — 固定40条生成成功率与缺上下文阻断修复](completed/BUG-036-FIXED40-SUCCESS-REPAIR.md) | VERIFYING | 2026-11-05获批并本地13/16实现；固定40自动39/40达标，逐条内容仍有缺陷；真实18条及用户质量review见本轮EVD，无云交付，旧FAIL/发布阻塞保留 |
| [BUG-037 — 编辑计划页脚与删除提示对齐](completed/BUG-037-REPORT-FOOTER-TIPS.md) | VERIFYING | Spec01/DREV01已实施；349项/原16组方法等PASS，齐套03三视口双宿主144组PNG/节点/解码/SHA PASS；桌面已解锁，真机待扫码；独立preview1192127成功，未upload/未云交付 |
| [CLOUD-002 — 前后端确定性发布自动化](active/CLOUD-002-DETERMINISTIC-RELEASE-AUTOMATION.md) | VERIFYING | 前端入口实传 0.1.20，后端确认与轮询用于 045，完整执行入口、定向 smoke 和独立 Review 待验 |
| [DOC-003 — 以当前代码校正工程文档（Spec Lite）](active/DOC-003-CURRENT-CODE-DOCUMENTATION.md) | READY_FOR_REVIEW | 本轮复核确认README建档说明、出行逐日时段与缺少现状文档仍需修正；保留必要任务，原全范围实施及TP尚未执行，具体修订待批准 |
| [FEAT-001 / FEAT-003 — 中国工作日日程](completed/FEAT-001-CHINA-WORKDAY-SCHEDULES.md) | VERIFYING | Spec02/Architecture02/DREV02获批并本地实施；专项16PASS/全前端359PASS、三视口48组原生节点PASS；完整截图/设备/Review、隔离MySQL及旧索引漂移未闭合，未部署/上传 |
| [FEAT-001 — 工作日备注减法与通用文案约束](completed/FEAT-001-WORKDAY-COPY-CLEANUP.md) | VERIFYING | 三视口24组节点及PNG已由OPS续验补齐并观察；设备/其他动作仍缺，未上传，自动获取仅研究 |
| [BUG-036 — System One辅助验收与家长确认](completed/BUG-036-SYSTEM-ONE-ACCEPTANCE.md) | VERIFYING | Spec06/Architecture06具体获批、本地实现；原Pro＋Lite辅助验收，真实同期成功率和质量分列；未云交付，家长内容PENDING |

本节历史条目与当前活动任务按各自 Spec 记录批准、测试和交付。备份仍执行[最新3份规则](../docs/deploy/README.md#数据库备份保留)，本次实际备份数量待管理员核对。

## 5. completed 归档索引

历史状态命名保留原文；本次新增DONE只代表开发完成，验收和发布限制见各Spec。

| Spec | 记录状态 |
|---|---|
| [KG-MATH-01 — 照片知识生成与数学分合进度复用](completed/BUG-20261130-KNOWLEDGE-GENERATION-AND-MATH-REVIEW.md) | DONE；045 零流量交付，实际生成成功率待验 |
| [KG-MATH-02 — 复杂照片逐目标纠正](completed/BUG-20261130-COMPLEX-PHOTO-GENERATION.md) | DONE；045 零流量交付，真实微信与内容验收待完成 |
| [BUG-035 — 旅行日记真实照片全链路与交互恢复](completed/BUG-035-TRAVEL-DIARY-END-TO-END.md) | DONE；039后端＋0.1.17客户端交付，设备/内容验收缺项独立 |
| [FEAT-012 — 旅行日记导入精简](completed/FEAT-012-TRAVEL-IMPORT-SIMPLIFICATION.md) | DONE；0.1.17开发上传，EXIF/设备/完整家长验收缺项保留 |
| [FEAT-012 — 旅行日记入口精简](completed/FEAT-012-TRAVEL-ENTRY-CLEANUP.md) | DONE；0.1.17开发上传，原生42组/用户账号门禁通过，真机/可访问性未验 |
| [OPS — 发布阶段缓存测试维护](completed/OPS-20261031-RELEASE-STAGE-CACHE-TEST-MAINTENANCE.md) | DONE；批准范围全部TP完成、无运行时变更；039发布验收缺项独立保留 |
| [AI-NATIVE-001 — Push Kids Agent Native 工程治理基线](completed/AI-NATIVE-001-REPOSITORY-BOOTSTRAP.md) | DONE |
| [BUG-002 — 设置页配置入口与学习档案文案修正（Spec Lite）](completed/BUG-002-SETTINGS-CONFIG-AND-COPY.md) | DONE |
| [BUG-003 — 云托管非 root 容器端口修正](completed/BUG-003-CLOUD-NONROOT-PORT.md) | DONE（历史限定见原文） |
| [BUG-005 — Worker 异常恢复与健康检查](completed/BUG-005-WORKER-FAULT-TOLERANCE.md) | DONE（历史限定见原文） |
| [BUG-006 — activity 不进入学习复习链路](completed/BUG-006-ACTIVITY-WITHOUT-REVIEW.md) | DONE（历史限定见原文） |
| [BUG-007 — CR-010 至 CR-015](completed/BUG-007-P2-REVIEW-FIXES.md) | DONE（历史限定见原文） |
| [BUG-008 — AI 不可用提示与人工录入兜底](completed/BUG-008-MANUAL-LEARNING-FALLBACK.md) | DONE（历史限定见原文） |
| [BUG-009 — AI 上下文、核心内容与重复分析保护](completed/BUG-009-AI-ANALYSIS-CONTEXT-AND-DEDUP.md) | DONE（历史限定见原文） |
| [BUG-010 — 家庭学习手册交互设计提案 V4](completed/BUG-010-INTERACTION-DESIGN-V4-DRAFT.md) | DONE（历史限定见原文） |
| [BUG-010 — 原生小程序视口适配与家长端关键交互修复](completed/BUG-010-NATIVE-LAYOUT-AND-PARENT-FLOWS.md) | DONE（历史限定见原文） |
| [BUG-011 — 云端分析卡死阶段诊断](completed/BUG-011-CLOUD-ANALYSIS-STALL-DIAGNOSTICS.md) | DONE（历史限定见原文） |
| [BUG-012 — Ark API Key 未被云运行时强制校验](completed/BUG-012-ARK-RUNTIME-SECRET.md) | DONE（历史限定见原文） |
| [BUG-013 — 多科目归类、待确认就地确认与四项家长动线修复](completed/BUG-013-MULTI-SUBJECT-AND-PARENT-FLOW.md) | DONE（历史限定见原文） |
| [BUG-014 — 归档档案的写入边界：拦新增、放收尾](completed/BUG-014-ARCHIVED-CHILD-WRITE-BOUNDARY.md) | DONE（历史限定见原文） |
| [BUG-014 — 无家庭用户启动时先进入家庭配置](completed/BUG-014-NEW-USER-FAMILY-ENTRY.md) | DONE（历史限定见原文） |
| [BUG-015 — 报表概览指标去跳转并增加区间趋势微图](completed/BUG-015-REPORT-METRIC-TRENDS.md) | DONE（历史限定见原文） |
| [BUG-015 — 六位家庭邀请码在申请前不可获得](completed/BUG-015-SIX-DIGIT-FAMILY-INVITE-CODE.md) | DONE |
| [BUG-016 — 通知数据接入永久删除流程](completed/BUG-016-NOTIFICATION-DELETION-INTEGRATION.md) | DONE（历史限定见原文） |
| [BUG-017 — AI 学习总结夹带无关排除项、复习记录接口返回 500](completed/BUG-017-AI-SUMMARY-AND-REVIEW-HISTORY.md) | DONE（历史限定见原文） |
| [BUG-018 — 历史、报表与看板读取必须有界](completed/BUG-018-BOUNDED-READ-API-PERFORMANCE.md) | DONE（历史限定见原文） |
| [BUG-019 — MySQL 5.7 read-path compatibility](completed/BUG-019-MYSQL57-READ-COMPATIBILITY.md) | DONE（历史限定见原文） |
| [BUG-020 — 过期复习匹配导致草稿无法确认](completed/BUG-020-STALE-REVIEW-CONFIRMATION.md) | DONE |
| [BUG-021 — 今日页复习计划不可见且内容截断](completed/BUG-021-TODAY-REVIEW-PLAN-VISIBILITY.md) | DONE |
| [BUG-022 — 图片分析 Agent 逐轮观测、容量与分类重试](completed/BUG-022-ANALYSIS-AGENT-OBSERVABILITY-AND-RETRY.md) | DONE |
| [BUG-023 — 今日复习项缺少可执行的原始材料上下文](completed/BUG-023-TODAY-REVIEW-SOURCE-MATERIAL.md) | DONE |
| [BUG-024 — MySQL 5.7 worker claim compatibility blocks release](completed/BUG-024-MYSQL57-WORKER-CLAIM-COMPATIBILITY.md) | DONE |
| [BUG-025 — 纯复习草稿确认丢失科目](completed/BUG-025-REVIEW-ONLY-CONFIRM-SUBJECT.md) | DONE |
| [BUG-026 — 分析最终校验回路与重试队列公平性](completed/BUG-026-ANALYSIS-VALIDATION-RETRY-FAIRNESS.md) | DONE |
| [BUG-027 — 空分析提案伪成功与基础科目识别缺口](completed/BUG-027-EMPTY-ANALYSIS-PROPOSAL-QUALITY.md) | DONE |
| [BUG-028 — 分阶段材料分析、受控并发与失败恢复](completed/BUG-028-STAGED-ANALYSIS-RELIABILITY.md) | DONE（云端交付） |
| [BUG-029 — 完成复习条目后科目分组跳序](completed/BUG-029-REVIEW-SUBJECT-ORDER.md) | DONE（云端交付） |
| [BUG-030 — 删除背景中类似头发丝的细弧线 (Spec Lite)](completed/BUG-030-HERO-BACKGROUND-ARC.md) | DONE（云端交付） |
| [BUG-031 — MySQL5.7足迹缩略图查询反复执行UNION](completed/BUG-031-FOOTPRINT-PREVIEW-MYSQL57.md) | DONE |
| [BUG-032 — 记录页照片入口、顶部选择与学习入口回归](completed/BUG-032-RECORD-ENTRY-CONTEXT.md) | DONE（云端交付） |
| [BUG-034 — 旅行按钮一致性与倒序时间线](completed/BUG-034-FOOTPRINTS-CONTROLS-TIMELINE.md) | DONE（云端交付） |
| [BUG-20261013 — 每日任务发布的双版本 Schema 兼容](completed/BUG-20261013-DAILY-TASK-RELEASE-COMPATIBILITY.md) | DONE |
| [BUG — CRUD账号Schema readiness与触发器元数据权限隔离](completed/BUG-CRUD-SCHEMA-READINESS.md) | DONE（云端交付） |
| [BUG — MySQL永久替代历史迁移测试隔离](completed/BUG-MYSQL-SUPERSESSION-MIGRATION-ISOLATION.md) | DONE |
| [CHORE — 清理阻断后端发布的历史设计脚本 lint](completed/CHORE-20261016-RELEASE-LINT.md) | DONE |
| [CLOUD-001 — 微信云托管、MySQL 与私有云存储迁移](completed/CLOUD-001-WECHAT-CLOUDBASE-STAGE1.md) | DONE（云端交付） |
| [DESIGN-001 — 家长端关键交互 HTML 重设计评审稿（Spec Lite）](completed/DESIGN-001-HTML-REDESIGN.md) | STAGE_COMPLETE（设计阶段） |
| [DOC-002 — 全工程 Markdown 状态与冲突修订（Spec Lite）](completed/DOC-002-MARKDOWN-STATE-RECONCILIATION.md) | DONE |
| [FEAT-001 — 设置页课外活动按星期排序 (Spec Lite)](completed/FEAT-001-ACTIVITY-WEEKDAY-ORDER.md) | DONE（云端交付） |
| [FEAT-001 — Ark 会话上下文复用开关](completed/FEAT-001-ARK-CONTEXT-REUSE-FLAG.md) | DONE（云端交付） |
| [FEAT-001 — AI 自动替代复习词条](completed/FEAT-001-AUTO-SUPERSEDED-REVIEW-STATE.md) | DONE（云端交付） |
| [FEAT-001 — 卡片背景与插画全面接入](completed/FEAT-001-CARD-BACKGROUNDS-COMPLETE.md) | DONE（云端交付） |
| [FEAT-001 — 空白日少量提前复习](completed/FEAT-001-EMPTY-DAY-EARLY-REVIEW.md) | DONE（云端交付） |
| [FEAT-001 — 每日复习科目覆盖与等待优先](completed/FEAT-001-FAIR-DAILY-REVIEW.md) | DONE（云端交付） |
| [FEAT-001 — 公平复习索引投影与迁移兼容补充方案](completed/FEAT-001-FAIR-REVIEW-PERFORMANCE-AMENDMENT.md) | DONE（云端交付） |
| [FEAT-001 — 历史学习与上传材料回看](completed/FEAT-001-HISTORY-AND-SOURCE-REVIEW.md) | DONE（历史限定见原文） |
| [FEAT-001 — 精确原图与单知识点删除](completed/FEAT-001-PRECISE-SOURCE-AND-KNOWLEDGE-DELETION.md) | DONE（云端交付） |
| [FEAT-001 — 家庭学习持续跟进系统最终产品 Spec](completed/FEAT-001-PUSH-KIDS-FINAL-SPEC.md) | DONE_WITH_EXTERNAL_RELEASE_GATES |
| [FEAT-001 — 家庭学习持续跟进系统 MVP](completed/FEAT-001-PUSH-KIDS-MVP.md) | COMPLETED（历史记录） |
| [FEAT-001 — 记录与日程纸艺插画](completed/FEAT-001-RECORD-CALENDAR-ILLUSTRATIONS.md) | DONE（云端交付） |
| [FEAT-001 — 报表内历史记录与编辑计划折叠区](completed/FEAT-001-REPORT-DISCLOSURES.md) | DONE（云端交付） |
| [FEAT-001 — 报表展开区视觉与交互修订（Spec Lite）](completed/FEAT-001-REPORT-PANELS-REFINEMENT.md) | DONE（云端交付） |
| [FEAT-001 — 报表复习条目预览与手动调整](completed/FEAT-001-REVIEW-INVENTORY-AND-RESCHEDULING.md) | DONE（云端交付） |
| [FEAT-001 — 复习条目按科目卡片展示（Spec Lite）](completed/FEAT-001-REVIEW-INVENTORY-GROUPED-CARDS.md) | DONE（云端交付） |
| [FEAT-001 — 复习条目清单式改版（Spec Lite）](completed/FEAT-001-REVIEW-INVENTORY-REDESIGN.md) | DONE（云端交付） |
| [FEAT-001 / FEAT-010 — 设置列表与每日任务统一（Spec Lite）](completed/FEAT-001-SETTINGS-CONSISTENCY.md) | DONE（云端交付） |
| [FEAT-001 — 学科管理与删除入口统一（Spec Lite）](completed/FEAT-001-SUBJECT-MANAGEMENT-CONSISTENCY.md) | DONE（云端交付） |
| [FEAT-001 — Item 生成、每日复习与自适应复习策略统一设计](completed/FEAT-001-UNIFIED-ITEM-REVIEW-STRATEGY.md) | DONE（云端交付） |
| [FEAT-001 — 家长语音输入学习内容](completed/FEAT-001-VOICE-INPUT.md) | DONE（云端交付） |
| [FEAT-002 — 微信云托管家庭创建、加入与成员审批](completed/FEAT-002-USER-FAMILY-BINDING.md) | DONE（历史限定见原文） |
| [FEAT-003 — 通知消息通道（Notification message channel）](completed/FEAT-003-NOTIFICATION-CHANNEL.md) | DONE（历史限定见原文） |
| [FEAT-004 — 连续两日无新增知识时的单项增量学习建议](completed/FEAT-004-INCREMENTAL-LEARNING-PATH.md) | DONE（云端交付） |
| [FEAT-004 — 学习建议弹层精简与按钮层级（Spec Lite）](completed/FEAT-004-SUGGESTION-SHEET-REFINEMENT.md) | DONE（云端交付） |
| [FEAT-004 — 学习建议标题约束](completed/FEAT-004-SUGGESTION-TITLE-LIMIT.md) | DONE（云端交付） |
| [FEAT-004 — 今日学习空区隐藏与样式统一（Spec Lite）](completed/FEAT-004-TODAY-CARD-VISIBILITY.md) | DONE（云端交付） |
| [FEAT-005 — 一家庭多孩子档案管理与切换](completed/FEAT-005-MULTI-CHILD-PROFILE-MANAGEMENT.md) | DONE（历史限定见原文） |
| [FEAT-005 — 学前班级细分](completed/FEAT-005-PRESCHOOL-CLASS-GRANULARITY.md) | DONE（历史限定见原文） |
| [FEAT-006 — 家庭资料清理与重新开始](completed/FEAT-006-DATA-CLEANUP-AND-FAMILY-RESET.md) | DONE（历史限定见原文） |
| [FEAT-007 — 出行安排与日程冲突提示](completed/FEAT-007-TRAVEL-ARRANGEMENTS.md) | DONE（历史限定见原文） |
| [FEAT-009 — 每周不同日期使用不同时间](completed/FEAT-009-WEEKDAY-SPECIFIC-TIMES.md) | DONE（云端交付） |
| [FEAT-010 — 每日任务与今日区块自动折叠](completed/FEAT-010-DAILY-TASKS.md) | DONE（云端交付） |
| [FEAT-010 / FEAT-001 — 今日按钮与编辑计划分页统一（Spec Lite）](completed/FEAT-010-TODAY-ACTION-STYLE.md) | DONE（云端交付） |
| [FEAT-011 — 提醒授权自动补充](completed/FEAT-011-NOTIFICATION-AUTO-RENEWAL.md) | DONE（云端交付） |
| [FEAT-012 — 孩子照片足迹](completed/FEAT-012-CHILD-PHOTO-FOOTPRINTS.md) | DONE（云端交付） |
| [FEAT-012 — 足迹界面减法与 UI 文案要求](completed/FEAT-012-FOOTPRINTS-MINIMAL-UI.md) | DONE（云端交付） |
| [FEAT-012 — 足迹界面文案精简（Spec Lite）](completed/FEAT-012-FOOTPRINTS-UI-COPY.md) | DONE（云端交付） |
| [FEAT-012 — 记录类型标题切换](completed/FEAT-012-RECORD-TYPE-SWITCHER.md) | DONE（云端交付） |
| [FEAT-013 — 学年升年级建议与家长共享确认](completed/FEAT-013-ANNUAL-GRADE-PROMOTION.md) | DONE（云端交付） |
| [FEAT-013 — 年级确认弹窗精简（Spec Lite）](completed/FEAT-013-GRADE-DIALOG-SIMPLIFICATION.md) | DONE（云端交付） |
| [GOV-001 — 移除 Figma 依赖，采用仓库原生前端设计证据](completed/GOV-001-REPOSITORY-NATIVE-FRONTEND-DESIGN-EVIDENCE.md) | DONE |
| [GOV-002 — 云端交付作为需求开发完成依据](completed/GOV-002-CLOUD-DELIVERY-DEVELOPMENT-COMPLETION.md) | DONE |
| [GOV-003 — 增量合并TDD、编码与Review规范](completed/GOV-003-TDD-CODING-REVIEW-INCREMENTAL-MERGE.md) | DONE；纯治理交付，真实任务效果NOT_RUN |
| [OPS-20261011 — 按变更影响判定双账号与数据库备份门禁](completed/OPS-20261011-RISK-BASED-RELEASE-GATES.md) | DONE |
| [OPS-20261017 — 微信接口502的有界错误分类与协议对照](completed/OPS-20261017-NOTIFICATION-502-DETAIL-DIAGNOSIS.md) | DONE |
| [OPS-20261017 — 通知诊断包经现有灰度发布链路部署](completed/OPS-20261017-NOTIFICATION-GRAY-DEBUG-DEPLOYMENT.md) | DONE |
| [OPS-20261017 — 通知 HTTP 拒绝原因的隔离诊断](completed/OPS-20261017-NOTIFICATION-HTTP-DIAGNOSIS.md) | DONE |
| [OPS-20261017 — 补齐订阅消息接口的微信令牌权限](completed/OPS-20261017-NOTIFICATION-OPENAPI-PERMISSION-FIX.md) | DONE |
| [OPS-20261017 — 用一条临时日程验证真实通知投递](completed/OPS-20261017-NOTIFICATION-SINGLE-EVENT-SMOKE.md) | DONE |
| [OPS-20261023 — 当前完整代码的服务端部署与客户端本地测试](completed/OPS-20261023-FULLSTACK-TEST-DEPLOYMENT.md) | DONE（云端交付） |
| [OPS-20261024 — 最新服务端部署与完整客户端本地测试](completed/OPS-20261024-LATEST-BACKEND-TEST-DEPLOYMENT.md) | DONE（云端交付） |
| [SPEC-20260906-PKDS-01 — PKDS-1.0 设计系统落地与字段级功能补齐](completed/SPEC-20260906-PKDS-01-DESIGN-SYSTEM-ROLLOUT.md) | DONE（历史限定见原文） |
| [SPEC-20260906-PKDS-03 — PKDS-2.0「纸 · 芽」视觉与交互落地](completed/SPEC-20260906-PKDS-03-PAPER-SPROUT-UI.md) | DONE（历史限定见原文） |
| [SPEC-20260907-PKDS-04 — 品牌页头与冗余提示清理](completed/SPEC-20260907-PKDS-04-BRAND-HEADER-COPY-CLEANUP.md) | DONE（历史限定见原文） |
| [SPEC-20260911-PRIMARY-NAV-BRAND — 一级页品牌移入导航栏 (Spec Lite)](completed/SPEC-20260911-PRIMARY-NAV-BRAND.md) | DONE（历史限定见原文） |
| [FEAT-001 — 记录入口简化（Spec Lite）](completed/SPEC-20260911-RECORD-ENTRY-SIMPLIFICATION.md) | DONE（历史限定见原文） |
| [FEAT-001 — 记录页照片来源统一追加（Spec Lite）](completed/SPEC-20260911-RECORD-PHOTO-ADD-SOURCE.md) | DONE（历史限定见原文） |
| [FEAT-001 — 设置页学习档案入口收敛（Spec Lite）](completed/SPEC-20260911-SETTINGS-PROFILE-MANAGER.md) | DONE（历史限定见原文） |
| [FEAT-001 — 设置页学习档案面板视觉降噪（Spec Lite）](completed/SPEC-20260911-SETTINGS-PROFILE-MANAGER-POLISH.md) | DONE（历史限定见原文） |
| [FEAT-001 — 今日页删除重复的课外活动空态日程入口（Spec Lite）](completed/SPEC-20260911-TODAY-ACTIVITY-EMPTY-CTA.md) | DONE（历史限定见原文） |

## 6. rejected索引（19份）

| Spec | 记录状态 |
|---|---|
| [BUG-036 — System One判定、近期历史匹配与生成质量闭环](rejected/BUG-036-SYSTEM-ONE-GENERATION.md) | CANCELLED，被用户批准的Spec06替代，未交付实验路由已清退，原FAIL保持 |
| [BUG-004 — 微信小程序平台 API 兼容与失败恢复](rejected/BUG-004-WECHAT-MINIPROGRAM-API-COMPATIBILITY.md) | REJECTED，2026-11-05用户明确拒绝 |
| [BUG-010 交互稿 — DREV-20260905-UX-02](rejected/BUG-010-INTERACTION-DESIGN.md) | REJECTED |
| [BUG-010 视觉与布局修订 — DREV-20260905-UX-03](rejected/BUG-010-INTERACTION-DESIGN-V3-DRAFT.md) | REJECTED |
| [DOC-001 — 图片与知识生命周期文档沉淀 (Spec Lite)](rejected/DOC-001-DATA-LIFECYCLE-DOCUMENTATION.md) | CANCELLED，2026-11-05必要性复核后取消新增重复文档，保留现有权威正文 |
| [FEAT-001 — 确定性自适应复习策略 V2](rejected/FEAT-001-ADAPTIVE-REVIEW-POLICY-V2.md) | CANCELLED |
| [FEAT-001 — 聚合复习单元与每日稳定随机抽样](rejected/FEAT-001-BOUNDED-REVIEW-LOAD.md) | CANCELLED |
| [FEAT-001 — 聚合学习条目、全量当日复习上下文与确认后分流](rejected/FEAT-001-FULL-DUE-REVIEW-CONTEXT.md) | CANCELLED |
| [FEAT-001 — 设置页在学科目风格统一 (Spec Lite)](rejected/FEAT-001-SETTINGS-SUBJECT-LIST.md) | REJECTED |
| [FEAT-001 — AI 学习内容结构化确认](rejected/FEAT-001-STRUCTURED-AI-CONFIRMATION.md) | CANCELLED |
| [FEAT-001 — AI 按科目识别当日新增与复习条目](rejected/FEAT-001-SUBJECT-GROUPED-INCREMENTAL-AI.md) | CANCELLED |
| [FEAT-002 — 多家庭访问与家庭/孩子全链路隔离](rejected/FEAT-002-MULTI-FAMILY-CHILD-TENANT-ISOLATION.md) | CANCELLED，2026-11-05用户明确不需要该功能，未实施 |
| [FEAT-003 — 复习余量与课程提醒](rejected/FEAT-003-REVIEW-AND-CLASS-REMINDERS.md) | REJECTED |
| [FEAT-004 — 基于学习要求与历史节奏的每日学习建议](rejected/FEAT-004-DAILY-LEARNING-SUGGESTIONS.md) | REJECTED |
| [FEAT-008 — 当日无学习记录提醒](rejected/FEAT-008-DAILY-LEARNING-GAP-REMINDER.md) | REJECTED，2026-11-05用户明确拒绝，关联架构/设计提案关闭 |
| [FEAT-010 — 设置每日任务视觉统一（Spec Lite）](rejected/FEAT-010-SETTINGS-TASK-VISUAL.md) | REJECTED |
| [OPS-20261010 — 云资源成本审计与发布后备份保留（Spec Lite）](rejected/OPS-20261010-CLOUD-COST-RETENTION.md) | CANCELLED，2026-11-05用户取消独立实现，保留最新3份备份的规则并入发布工作流 |
| [OPS-20261023 — 当前完整代码的服务端部署与客户端本地测试](rejected/OPS-20261024-SPEC03-MAINTENANCE-PROPOSAL.md) | REJECTED |
| [VERIFY-001 — FEAT-001 完整端到端验证](rejected/VERIFY-001-FULL-E2E.md) | REJECTED |

## 7. 文档同步与维护边界

- 已将用户规则写入AGENTS、Spec README、开发协议及发布/测试说明；Feature/UI当前开发状态与可变索引/引用同步归档路径。
- 41份旧active文件已经迁移；冻结设计源/APPROVAL、发布原始JSON/日志、历史SHA库存不重写。它们保留批准或发布时的旧路径，可按文件同名在第3/5节进入当前completed文件。
- 原有BUG-015邀请码、已取消STRUCTURED-AI、已否决SETTINGS-SUBJECT-LIST/SETTINGS-TASK-VISUAL的冻结/历史路径同样保留，以completed/rejected真实目录为准。
- 当前正文已交付开发改为DONE、验收待补；BUG-035及旅行两精简于2026-11-01随039/0.1.17归档，原设备/内容缺项保持。旧执行结论明确历史阶段，冻结设计旧路径按同名completed索引解析。
- 代码/API/数据/架构边界、设计内容、测试矩阵和后续发布必需门禁均未改变；后续需求修订、实际缺陷修复或新发布按原授权和工作流执行。

## 8. 2026-10-26归档检查（历史证据）

| 检查 | 结果 |
|---|---|
| TP-001 云端源码/范围匹配 | PASS：168份客户端＋152份后端源码/依赖逐项SHA一致；两后续本地增量排除 |
| TP-002 Spec状态/目录/索引与可变链接 | PASS：41份DONE迁移；126份全部索引，目录102/11/13；可变文档1680处Markdown链接无缺失文件，旧迁移路径引用已修复；冻结历史链接按第7节保留 |
| TP-003 生产/测试/工具及冻结设计保护 | PASS：任务开始时2496份保护文件SHA逐项一致，原有工作区代码/测试/工具/冻结设计增量未改动 |
| TP-004 文档冲突/空白/架构及设计政策 | PASS：已交付范围的当前开发/发布正文完成冲突核对；41份原批准范围和验收正文仅调整标题层级/历史状态标签/引用，内容保留；check_architecture.py为ARCHITECTURE_VALID（4 policies/150 modules），validate_design_evidence.py --check-current-policy为DESIGN_EVIDENCE_VALID，git diff --check通过 |
| 产品后端/前端测试、原生/真机、实库、Ark、云端查询或发布 | NOT_RUN：本次仅文档和生命周期更新，引用历史结果并保留未验事实 |

本轮只按用户已明确批准的口径进行文档更新；没有提交Git、上传代码、切流或操作生产数据。

## 9. 2026-10-28治理合并

用户“批准Spec01，按方案合并”后，GOV-003增量更新AGENTS、开发/编码/维护协议、
架构约束、测试策略、Review模板，并补根REVIEW、ISS/REG模板和版本化EVD入口。
前端审查章节和1959份设计资产保持；历史任务Spec、产品代码/测试及发布阶段不改。
本任务纯治理交付按已批准Spec01归档DONE，不能作为产品云交付或质量收益证据。
实际命令、逐文件/文档核对、校验缺口及未执行项见
[EVD-20261028-GOV-003](evidence/EVD-20261028-GOV-003-BASELINE.md)。
