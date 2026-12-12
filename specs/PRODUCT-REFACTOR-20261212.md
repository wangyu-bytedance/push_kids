# 2026-12-12 产品重构：Spec 导航与实施顺序

- Document revision: PRODUCT-REFACTOR-PLAN-01
- Status: 第 5、6 项 VERIFYING，按用户指示先实施 6A，接着实施第 5 项及 6B。第 1、2、3、4 项 VERIFYING。
- Owner: 主会话；产品决策 owner 为用户。
- 授权来源：先按用户要求编写六份 Spec，覆盖交互、详细识别流程、保存及防重。随后用户于 2026-12-12 指示“先执行6”，批准第 6 项 NAV-SIMPLIFICATION-SPEC-01 和内含路由方案。用户随后批准 DREV-20261212-NAVIGATION-01 与菜单条款，指定先实施 6A。
- 用户另批准 TODAY-SCHEDULES-SPEC-01、架构和 [DREV-20261212-TODAY-SCHEDULES-01](../docs/design/frontend/snapshots/UI-001/DREV-20261212-TODAY-SCHEDULES-01/APPROVAL.md)。6A、6B 和[第 5 项](evidence/EVD-20261212-TODAY-SCHEDULES-01.md)已本地实施。数据库、真实数据和云端均不改变。

## 1. 六个功能与顺序

| 顺序 | 具体 Spec / revision | 用户结果 | 前置 |
|---|---|---|---|
| 1 | [知识身份、教材匹配与去重](active/FEAT-001-CANONICAL-KNOWLEDGE-INTAKE.md) / CANONICAL-KNOWLEDGE-SPEC-01 | 同一学习目标复用同一知识点，实际学习范围独立保存 | 消费另一会话交付的 MCP 公共合同；其版本和覆盖能力须核对 |
| 2 | [统一上传与自动保存](active/FEAT-001-AUTOMATIC-INTAKE-SAVE.md) / AUTO-INTAKE-SPEC-01 | 正常结果无需再次逐条确认，异常可处理，保存不重复 | 1 的规范身份、材料账本、提交事务 |
| 3 | [错题集与错题上传](active/FEAT-017-MISTAKE-NOTEBOOK.md) / MISTAKE-NOTEBOOK-SPEC-01 | 保存真实错题，关联知识点/考点并可纠正 | 1；复用 2 的任务和保存基础，不复用学习事实写入语义 |
| 4 | [复习展示知识点与考点](active/FEAT-001-FEAT-014-FOCUSED-REVIEW.md) / FOCUSED-REVIEW-SPEC-01 | 看清今天复习什么及具体考什么 | 1；错题入口依赖 3 |
| 5 | [日程并入今日](active/FEAT-001-TODAY-SCHEDULES.md) / TODAY-SCHEDULES-SPEC-01 | 从今日查看和管理日期安排 | 今日持有日程面板，旧链接由兼容页转入 |
| 6 | [主导航与低频入口收敛](active/FEAT-001-NAVIGATION-SIMPLIFICATION.md) / NAV-SIMPLIFICATION-SPEC-01 | 6A 先移旅行入口，6B 错题集替换日程 Tab | 6A 可独立做，6B 需 3、5 可用，2 的上传类型稳定 |

这是依赖顺序，不授权一次性开发或发布六项。每项以自身 revision 和相应 Design Revision 为批准对象；R2/R3 实现后按 REVIEW.md 独立评审。第一版使用代表性材料验证按需教材查询和知识点粒度，无需预录全册知识点。任何线上内容清理或历史进度批量合并不在本计划授权内。

## 2. 用户意图与本轮决策状态

已明确：弱化旅游、日程并今日、生成后直接保存、错题菜单替代日程、MCP + Skill 约束知识点、复习展示知识点/考点、报表仍展示知识点；四类特殊对象为汉字、单词、英语句式、数学题型。

第 6 项的旅行入口位置已随 Spec 批准。第 1、2、4 项按各自的批准记录执行，相关架构范围见[已批准部分](../docs/architecture/decisions/ADR-20261212-LEARNING-IDENTITY-AND-INTAKE.md)。用户另指示“再执行3”，批准错题集 Spec 及其架构。第 5 项在本地实施。

| 决策 | 推荐语义 | 权威 Spec |
|---|---|---|
| 自动保存授权 | 每次上传由清楚标注的“识别并保存”触发；保存意图绑定本批输入，普通成功自动提交，歧义待处理；保留手动路径 | 2 |
| 保留草稿 | 保存家长已修改的摘要、科目和知识点，重进可继续编辑。暂存不视为确认，不生成学习和复习 | [决策 ⑥](active/FEAT-001-KEEP-EDITED-DRAFT.md)，第 2 项后续增量，已接入草稿 API，页面待批 |
| 错题判定 | 保留家长指定及老师批改。新增[独立核对](active/FEAT-017-AI-MISTAKE-CHECK.md)，无批改且未指定时确定错误直接收录，存在疑问交家长。默认关闭 | 3 及后续增量 |
| 错题与报表 | 选定 [3B](active/FEAT-017-MISTAKE-REVIEW.md)。上传结果页可逐题确认已学习，默认不勾选，详情入口保留。单独收录不记学习或反馈。确认后纳入正常学习、排期和报表 | 3 及后续增量 |
| 错题状态 | 仅「录入、待复习」。从未加入或已无后续安排显示录入。完成一次但还有下次，仍为待复习。归类与处理提示独立 | [3B](active/FEAT-017-MISTAKE-REVIEW.md)，已实现服务端筛选和回执，页面待批 |
| 教材匹配 | 按孩子、学科保存教材版本，结合正式年级、册次和本次任务调用 MCP。首版无预录目录规模门槛 | [决策 ④](active/FEAT-001-TEXTBOOK-MCP-KNOWLEDGE.md)，涉及 1、2 |
| 特殊粒度 | 用 MCP 要点和可独立复习的目标校准粒度。按单字、词条义项、句框、数量关系或方法识别。换例题复用，独立目标分开 | 1 和[教材增量](active/FEAT-001-TEXTBOOK-MCP-KNOWLEDGE.md) |
| 教材缺项或服务不可用 | 允许 AI 按材料生成。首次新增需家长确认，可编辑再保存，以后同一知识点直接复用。普通整批授权不替代这次确认。本地历史读取失败须先恢复查重 | [决策 ⑤](active/FEAT-001-TEXTBOOK-MCP-KNOWLEDGE.md)，涉及 1、2 |
| 历史数据 | 惰性关联；多个旧身份或进度冲突时待核，不删旧数据、不归零 | 1 |
| 旅游入口 | 从上传主选择移除，放“设置 → 更多记录 → 旅行日记”，保留原功能和历史 | 6，Spec 与视觉已批准 |

批准范围按各项 Spec 的用户指示记录。界面设计稿需独立批准。

## 3. 页面和职责

~~~text
主导航：今日 | 错题集 | 记录 | 报表 | 设置
今日：复习（知识点→考点）/ 日期安排 / 每日任务 / 今日学习
记录：学习内容 / 错题，两种模式共用选图与处理状态
错题集：筛选列表 → 错题详情 → 编辑/来源/关联考点
错题 3B 目标：上传结果或详情 → 家长确认已学习 → 正常学习与复习
报表：原指标、原知识点统计、原历史及编辑计划
设置：教材配置；更多记录 → 旅行日记；原设置能力
~~~

上述为交互结构提案；正式文字、布局、弹层与视觉须由各 Spec 的 DREV 承接。六主题从 registry 派生，同一业务控制器；390×844 和 430×932 覆盖实际受影响状态。正文流程图和文字线框不是已批准设计快照，也不代替原生截图/节点证据。

## 4. 与在途工作隔离

- [MCP Spec](active/FEAT-001-MCP-CURRICULUM.md)、对应 ADR/EVD/代码及测试由另一会话负责。本轮不编辑、不启动它的探针/任务，不承诺其完成日期。接入时以交付 revision/契约/真实覆盖核验为准。
- 现有 MCP 的通用课标说明只作参考。后续[决策 ④、⑤](active/FEAT-001-TEXTBOOK-MCP-KNOWLEDGE.md)提出章节检索与 AI 补充，已做[独立公开样例核对](evidence/EVD-20261212-TEXTBOOK-MCP-KNOWLEDGE-01.md)。原 MCP 工具准入保持不变，新增章节检索须按修订获得批准。
- [旧知识点归并 Spec](active/FEAT-001-REVIEW-BY-KNOWLEDGE.md)仍保留原待批记录。本轮以获批的 Spec 1 为准，旧草案的重叠范围由其取代，两套归并规则不同时运行。
- [数学方法身份草案](active/BUG-20261130-EVIDENCED-MATH-METHOD-IDENTITY.md)的回归案例纳入 Spec 1；其待批模型判定路径不默认继承。
- 已批准教材/题单设计不授权本轮自动保存、菜单或知识粒度变化；保留旧批准与历史证据，不重写冻结快照。

## 5. 文件及事实层同步计划

本轮新增六份 active Spec、本导航和[架构提案](../docs/architecture/decisions/ADR-20261212-LEARNING-IDENTITY-AND-INTAKE.md)，最小增补 specs/README.md、specs/STATUS.md。[FEAT-017](../docs/domain/features/FEAT-017-mistake-notebook.md) 已在本地接入。

实施后分别合并 FEAT-001、FEAT-005、FEAT-006、FEAT-007、FEAT-010、FEAT-012、FEAT-014、FEAT-016 的实际受影响段落，并新增 FEAT-017 current-state；核对 Behavior Catalog、Architecture、UI-001/UI-017/UI-018 及[新增 UI-019](../docs/design/frontend/ui/UI-019-mistake-notebook.md)、发布与测试证据。相关路径和每项责任见各 Spec。报表统计、家庭隔离、occurred_at/created_at、历史回填、确定性排期保持。

## 6. 当前证据与停止点

编写阶段的[文档核对](evidence/EVD-20261212-PRODUCT-REFACTOR-SPECS-01.md)保留为历史。第 6 项已形成[交互稿](../docs/design/frontend/prototypes/DREV-20261212-NAVIGATION-01/index.html)、[设计说明](../docs/design/frontend/prototypes/DREV-20261212-NAVIGATION-01/FRONTEND-SPEC.md)和[验证记录](evidence/EVD-20261212-NAVIGATION-01.md)。DREV-20261212-NAVIGATION-01 已批准。原生验证见执行记录。真机和上传尚未执行。

原六份均在 specs/active/，六项原修订均已批准。[后续三项](evidence/EVD-20261212-LEARNING-3456-01.md)的 Spec 与架构已批准，按教材匹配与 AI 补充、错题 3B、保留草稿顺序接入本地后端。三份设计均待独立批准。[第 3 项设计稿](../docs/design/frontend/prototypes/DREV-20261212-MISTAKE-NOTEBOOK-01/index.html)已批准。没有对应云端交付。6A、6B、5 和 [3](evidence/EVD-20261212-MISTAKE-NOTEBOOK-01.md) 已本地实现。日程由今日承接。错题核对增量与 6B 分别获批，[按实际范围验收](evidence/EVD-20261212-AI-MISTAKE-AND-NAV-01.md)。
