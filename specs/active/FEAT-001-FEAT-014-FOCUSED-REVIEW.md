# FEAT-001 / FEAT-014 — 复习展示知识点与实际考点

- Status: VERIFYING
- Risk: R2（跨knowledge/planning/题单读合同与UI交互；不改变排期算法）。
- Spec revision: FOCUSED-REVIEW-SPEC-01
- Architecture revision: FOCUSED-REVIEW-ARCH-01，沿 [LEARNING-IDENTITY-ARCH-01](../../docs/architecture/decisions/ADR-20261212-LEARNING-IDENTITY-AND-INTAKE.md) 的规范考点。
- Created / Last updated: 2026-12-12；Owner / Implementer / merge owner: 主会话；Reviewer: 独立reviewer；Verifier: 工程验证者/家长。
- User confirmation / Additional R2 approval: APPROVED。用户于 2026-12-12 指示“落地另外一个session中的1，2，4”，对应 FOCUSED-REVIEW-SPEC-01 及 FOCUSED-REVIEW-ARCH-01。不含第 3 项错题集、未批视觉稿或发布。
- Features / baselines: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md) FEAT-STATE-20261207-REUSE-DETAILS-02 / FEAT-ENG-20261211-UNUSED-CODE-01；[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md) FEAT-014-CURRENT-20261207-REUSE-DETAILS-02。
- Dependencies: [Spec1知识/考点](FEAT-001-CANONICAL-KNOWLEDGE-INTAKE.md)；关联错题入口依赖Spec3（`FEAT-017-MISTAKE-NOTEBOOK.md`）；Target release待验证，本轮不发布。

## Frontend Design Impact and Repository-native Approval

- Frontend impact / engineering: yes / yes。今日复习区域、todo-card及知识题目页的主次关系；UI-001。
- FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03；现有todo-card要点/考点和题目入口为基线，旧DREV不授权新布局。
- Design Revision: [DREV-20261212-FOCUSED-REVIEW-01](../../docs/design/frontend/snapshots/UI-001/DREV-20261212-FOCUSED-REVIEW-01/APPROVAL.md)；[源稿](../../docs/design/frontend/prototypes/DREV-20261212-FOCUSED-REVIEW-01/index.html)。
- Source / SHA-256 / exports: [设计证据](../evidence/EVD-20261212-INTAKE-DESIGNS-01.md)。用户于 2026-12-12 明确“批准这三份设计，按稿实施”。保留既有底栏，未授权错题业务。
- State/form/a11y/i18n/视觉层级、列表与响应、混合客户端、媒体隐私、反馈观测；FEC-PERF-READ-001～004、1,500,000-byte包预算/原主题预算；无工程例外、无外部设计依赖。
- Approved Spec/DREV APPROVED / APPROVED；merge owner主会话；UI、原生、真机与工程验证见本次验证索引。

## 0. 目标、事实与范围

家长进入今日复习，首先看清“需要复习的知识点”和“本次要覆盖的具体考点”。现有题单、建议题、原图回看可作为次级辅助，不能让题目生成状态遮住应复习知识。

事实：今日已有复习卡、反馈、原材料回看、题单入口；现有题单与独立考点材料是不同合同。当前没有独立复习主Tab，本需求的“复习页”首版指今日复习区域及其展开内容，不另加第六个Tab。

本修订已批准交互：保留“练习题”次级入口，移除复习区域顶部占主位置的独立题单大卡；知识点反馈继续存在。若用户要求完全取消题目功能，须另修订范围，不在本方案中删题库/Worker。

非目标：改变复习日期、分钟预算、抽样政策、掌握度、反馈枚举、报表布局/指标；不把全课标所有考点当孩子已学。

## 1. 交互与页面线框

~~~text
今日 → 复习
数学 · 数的分与合
本次考点：
  • 已知总数和一部分，求另一部分（已学范围：10以内）
  • 看图写分合关系
[完成] [部分完成/其他反馈]
[查看原材料]   [练习题]   [相关错题 2]
~~~

1. 按当前日稳定计划呈现知识卡，显示真实知识名称与本次考点，实际排序沿既有计划，不因反馈重新按模型排序。不同汉字可同视觉组，但各自ID和反馈归属清楚；批量反馈仅用原有批量合同，不把未勾选项算完成。
2. 首屏每知识点至多3个考点摘要，显示“共N个 / 查看全部”。展开首批20/max50，替换式窗口最多100行，返回折叠保留当前可见信息但不缓存所有页；不在客户端全量求总数。
3. 显示范围取已保存直接证据支持的ObservedPoint集合；当日选题覆盖考点单独说明“本次练习覆盖”，不能用抽到的一题暗示全部考点已练。没有确定的考点只显示“考点待补充”，保留知识点与反馈，不调用AI临时补造。
4. “练习题”打开现有题目页面，题干/答案/解析分开展开；备题失败或为空只在入口说明，可重试既有准备合同，不阻止复习/反馈。今日题单仍可在次级“今日练习题”链接访问，固定当日抽样和最多六题规则保持。
5. “相关错题”有真实计数时打开按当前孩子/知识定义过滤的错题集；无关联时不显示假入口计数。查看错题不创建反馈；父母可原路返回同卡位置。
6. “查看原材料”沿原scope短时预览；媒体失效可重试，不把原图URL存长期偏好。来源多时有界列表，卡片不塞全部图片/正文。
7. 完成/部分完成/巩固/另择日等原有反馈继续按原菜单与语义；保存中禁重复点击，失败保留卡片与原key；成功才更新完成状态、提示及计数。名称/考点不是可点击的“自动完成”区域。
8. 无到期展示真实“今天没有安排复习”；全部完成展示完成态；请求失败不能显示无到期。跨上海零点失效当日计划/题单与本地草稿，重新读取；切孩子、筛选或家庭失效旧请求。
9. viewer可以看知识/考点/题目/原材料/错题，无反馈和重试写入口；归档按各既有读/题单合同，不扩大题单允许范围。

## 2. 状态与调用关系

~~~mermaid
stateDiagram-v2
  [*] --> Loading
  Loading --> Error: 读取失败
  Error --> Loading: 重试
  Loading --> Empty: 当前日无安排
  Loading --> Ready: 有计划
  Ready --> Expanded: 查看全部考点
  Expanded --> Ready: 收起
  Ready --> SavingFeedback: 原反馈命令
  SavingFeedback --> Ready: 失败保留
  SavingFeedback --> Completed: 有效完成回执
  Completed --> Ready: 同计划其他待复习项
  Ready --> Loading: 换孩子或跨日
~~~

~~~mermaid
sequenceDiagram
  participant U as 家长
  participant UI as 今日卡片
  participant P as planning
  participant K as knowledge
  U->>UI: 打开复习
  UI->>P: 当前稳定计划
  P->>K: 批量读取已确认知识和实际考点摘要
  K-->>UI: 有界标题/考点/来源统计
  U->>UI: 展开/查看题或错题
  UI->>K: 指定知识的有界明细
  U->>P: 原反馈命令与幂等key
  P-->>UI: 真实回执
~~~

~~~mermaid
flowchart LR
  UI[今日/todo-card/题目页] --> P[planning稳定计划与反馈]
  P --> K[knowledge规范及ObservedPoint读取]
  UI --> Q[现有knowledge建议题查询]
  UI --> M[mistakes按规范概念的窄查询]
  UI --> W[现有review_worksheets次级入口]
~~~

planning只消费knowledge的只读DTO，不导入mistakes；错题数量通过API层一次批量组合，避免每卡一个请求/查询。knowledge不反向读planning私表，复习上下文由planning合同提供。上图UI→M为边界请求，不在todo-card内直接存远端状态。

## 3. 数据、API和预算

不新增第二份排期/反馈表。扩展现有Todo/材料摘要DTO：canonical_identity、observed_points_preview（最多3）、observed_point_count、point_cursor、material_status，字段缺失兼容旧客户端。错题数由scope限定聚合读。已学考点和建议题的考点不可同名就强合，需Spec1受控映射。

拟 GET /api/v1/children/{child_id}/knowledge/{knowledge_id}/observed-points：20/max50 cursor、稳定point_code/id顺序、exact_total、source_count。cursor绑定family/child/knowledge/revision，变化冲突重读；缺/空/null语义：null为未知或旧字段缺失，[]为真实零结果，不把未知渲染为0。

所有读不触发模型/保存/反馈/备题。当前题单原有读取会固定当日题选择的既有合同保留，仅“查看知识/考点”不新增此副作用。新增JSON≤256KiB/响应，考点摘要≤300字符；列表页O(1)数据库查询，摘要一次批量、来源/全部考点分页；5万知识关联与1万复习规模下核对tenant-leading EXPLAIN/响应大小。反馈沿原幂等/版本；跨家庭404，viewer写403，cursor/计划revision冲突409。

## 4. 文件、取舍和替代

| 路径 | 动作 |
|---|---|
| apps/miniprogram/pages/today/index.js/index.wxml/index.wxss | 修改复习主体与次级入口；删除被替代的独立题单大卡呈现，不删除题单业务 |
| apps/miniprogram/components/todo-card/index.js/index.wxml/index.wxss、pages/knowledge-questions/ | 修改考点展开、长文本/主题/反馈宿主交互 |
| apps/api/src/push_kids/knowledge/review_queries.py、review_router.py、review_material_contracts.py | 修改有界实际考点读；不在router拼数据库 |
| apps/api/src/push_kids/planning/、reporting/service.py | 仅DTO与摘要组合需要的窄改动；报表统计和算法保持 |
| tests/frontend/focused-review.test.js、tests/integration/test_focused_review.py | 拟新增真实显示/有界读/无副作用/混合版本测试 |
| tests/frontend/review-worksheet.test.js、tests/unit/test_planning_source_evidence.py、tests/integration/test_review_materials.py | 复验原题单/来源与材料 |

优先改现有卡片而非新复习页面，减少导航和重复状态；完全删除题单会损失已有能力且非必要；把所有考点铺开会突破首屏预算。open：仅已有考点数据；closed：排期/反馈/题单抽样；deferred：自动按错题难度调计划、掌握推断。无新增长期技术扩展点，独立ADR N/A（原因：沿Spec1新身份，未新增部署/事务owner）。

## 5. 验收与required test points

| TP / AC | 必须结果 | 验证 |
|---|---|---|
| R01 | 首屏直接展示知识与真实考点；换数字不出现第二进度；未学规则不显示成已学 | 新integration + frontend |
| R02 | 无考点/备题失败仍能复习反馈；展开读不调用AI、不写学习/反馈/重排 | uv run pytest tests/integration/test_focused_review.py -q |
| R03 | 反馈幂等、失败恢复、完成后排序稳定；跨日与切孩子丢弃旧响应 | npm test + planning集成 |
| R04 | 题单固定抽样、答案展开和原图scope保持；相关错题只读 | 原题单/media/错题集回归 |
| R05 | 考点分页、exact count、O(1)查询和规模/响应budget | SQLite+真实MySQL5.7 EXPLAIN |
| R06 | 六主题两档、长考点/弹层/实际宿主/深色对比、原生节点及截图 | DevTools + 真机/读屏单列 |
| R07 | 旧DTO缺字段降级明确；report指标、分钟预算、日期/反馈完全不变 | contract/report/planning回归 |
| R08 | 包预算、架构DAG和文档一致、R2独立评审 | 既有validators/固定快照review |

各验收点的实际覆盖、未测条件和复核结果见[本次验证索引](../evidence/EVD-20261212-INTAKE-01.md)。[固定版本 05](../evidence/design-intake-20261212/implementation-05.json) 已通过[独立复评](../evidence/design-intake-20261212/REVIEW-04.md)，四项发现均已修复。

## 6. 交付、回退与文档闭合

Spec1实际考点可用→兼容读→DREV批准后原卡片改版→原生/数据/反馈回归→R2 review→后端与客户端分别交付。回退恢复旧卡片呈现，保留新增考点数据和原接口，不重置当日计划/已选题/反馈；没有Schema降级需求。

已同步 FEAT-001/014、BHV-005/006/008/021/033、UI-001、架构和测试及发布记录。题单入口调整为次级操作，保留题单功能和原报表统计。当前 VERIFYING / active，DREV 已批准。后端和小程序对应版本交付后再按规则归档，未验内容单列。

## 7. 修订记录

2026-12-12：FOCUSED-REVIEW-SPEC-01初稿，用户批准实施，视觉已于同日另获明确批准。
