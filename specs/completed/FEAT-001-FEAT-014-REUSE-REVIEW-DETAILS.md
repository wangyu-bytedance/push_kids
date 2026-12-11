# FEAT-001 / FEAT-014 — 保留旧前端，复用原材料与题目接口

- Status: DONE
- Spec revision: REUSE-DETAILS-SPEC-02
- Architecture revision: REUSE-DETAILS-ARCH-02（恢复原有读取边界，无新增接口）
- Risk: R2（撤回跨端增量，核对现有云端数据兼容性）；Owner：主会话；独立只读评审。
- Created / updated: 2026-12-07
- Approval: 产品负责人（用户），本聊天先要求“我现在不想修改前端。 我记得在之前的版本 也可以看到详情和题目”，在明确“保留现有前端和接口、补齐内容；新增接口和前端改动不发布；报表新增按钮暂不做”后回复“按照这个方案修改”。该明确范围作为本修订批准，撤回代码前记录；不授权其他 API、数据或 UI 行为。
- Supersedes: [Spec01 撤回存档](../rejected/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS-SPEC01.md)，此前批准与本地实现/评审历史保留，未发布不能记为开发交付。
- Feature baselines: FEAT-STATE-20261207-REUSE-DETAILS-01 / FEAT-014-CURRENT-20261207-REUSE-DETAILS-01；合并至 [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md)、[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md)、Behavior、Architecture、UI、测试与发布文档。
- Frontend impact / engineering impact: 本轮无新增显示/交互；撤回 Spec01 未上传的 12 文件增量。最终源码逐文件匹配 0.1.23 上传清单，六主题/FEC 不变；不申请新设计或上传。DREV02 保留历史，不作为当前实现。

## 1. 当前事实与目标

0.1.23 的上传清单包含原 review-material 卡片和 knowledge-questions 页面：卡片显示 rules.text、考点名称；题目页按原接口读取题干、答案、解析并支持分页/折叠。原考点编辑表单已有 rule/example。只读卡片不会展示 exam_points.rule/example 两个独立字段；本修订不声称改变这一限制。

生产内容已经由 [数据库 Spec](../completed/FEAT-001-FEAT-014-CATALOG-REVIEW-DETAILS.md)交付：124 材料、354 考点、648 题，6 项缺原资料。材料按 knowledge_id 关联，多数没有 submission_id；不能伪造学习提交或家长确认来制造旧记录入口。报表原列表没有逐条题目按钮，本修订明确暂缓此项。

目标：撤回没有发布的前端展示与两个新材料 GET，保留旧页面、旧接口、已补数据和所有已有日期/进度/反馈。用旧读取路径重新核验内容关联，避免重复回填、重复发布。不是新增一套“仅后端详情”协议。

## 2. 修改及保留清单

- 将 Spec01 的 12 个前端文件、review_router.py 和其修改的既有前端测试恢复至 HEAD / 0.1.23 对应基线。只处理已核实的本任务差异。
- 从运行源码/测试中撤出 Spec01 新增的 review_details.py、三个 Python 专题测试和 reuse-review-details.test.js；完整代码与补丁保存仓库外，记录 SHA-256，可恢复。
- 保留旧材料、题目、编辑、重试 API；保留前项已交付内容维护服务/工具、数据与回执，不执行任何数据写入或生产发布。
- 更新当前事实文档，Spec01 迁入 rejected 并记录用户取消；其冻结设计/历史证据不改写为通过或当前事实。

## 3. 调用、顺序、状态与架构

```mermaid
flowchart LR
  T[今日已有卡片] --> S[原摘要 rules / exam_points]
  H[原学习记录详情] --> M[原提交材料读取 / 历史摘要]
  T --> P[原 knowledge-questions 页面]
  H --> P
  P --> Q[原 knowledge 或 material 题目 GET]
  Q --> K[knowledge 原 scope / 分页 / 题库]
```

```mermaid
sequenceDiagram
  actor U as 家长
  participant P as 旧页面
  participant K as 旧接口
  participant D as 已补题库
  U->>P: 使用已有查看题目入口
  P->>K: 原 GET /knowledge/{id}/review-materials/questions
  K->>D: family + child + knowledge 有界查询
  D-->>P: 题干、答案、解析及原游标
  U->>P: 展开答案 / 加载更多
```

状态机沿原页面 Loading → Readable/Empty/Error、答案折叠/展开、scope 变化清空；N/A 新状态机：没有新运行时状态。架构图即上方调用图，保持原 owner / 依赖方向和权限；扩展 closed，报表新入口与完整独立正文分页 deferred。无 Schema、迁移、学习状态转换或新抽象。

| 方案 | 取舍 |
| --- | --- |
| 选定：旧前端、旧接口、既有内容 | 不需要上传/后端增量；维持旧 UI 展示字段及可达入口限制 |
| Spec01 新正文 GET + 前端接入 | 可逐条看完整 rule/example；用户现在取消，代码撤出 |
| 将正文塞入标题/摘要，或伪造 submission 关联 | 改变旧字段语义或学习事实，不采用 |

## 4. 验证与交付口径

| TP | 必需证据 |
| --- | --- |
| O-01 基线 | 最终所有 209 个客户端文件逐 SHA-256 匹配 0.1.23 上传清单，无本轮前端 diff；router 恢复、两新 GET 和专项运行源码不存在 |
| O-02 真实数据只读 | 对目标生产资料使用显式 READ ONLY 事务；旧知识题目查询逐页比对全部有效题干/答案/解析及考点关联；旧摘要非空；保留六缺资料、无数据写入 |
| O-03 回归 | npm test、npm run lint:miniapp；原 review_materials 与回填集成定向回归；architecture、miniapp 校验及 diff check；无新增行为，不制造 Red，使用 Baseline/恢复后回归 |
| O-04 闭环 | 固定路径/哈希快照独立评审，当前文档无 Spec01 已实施正文；相对链接有效，历史结果保持 |
| O-05 发布 | 不调用上传/部署/流量工具；不把既有开发版称为当前体验/正式版；云端 HTTP / 真机未执行就记 NOT_RUN。此修订无待交付运行时增量，既有上传源码与原数据交付证据分别引用 |

恢复与回退：仓库外补丁及新增文件保留，可在将来明确重新批准后恢复；不自动恢复已取消方案。只读核验失败不修数据或改协议，先记录具体差异，再在本修订范围内确定恢复条件，超范围回 Spec。

## 5. 结果

开发完成（2026-12-07）：14个既有文件恢复、5个未跟踪新增文件撤出并归档；全部209客户端文件与0.1.23已上传清单精确相同，3个材料/题目读取文件与048已交付源码精确相同。原数据切片已生产交付，本轮原查询服务只读核验124非空摘要/354考点/648题，所有题目字段和考点关联匹配。最终不存在旧包未覆盖的新运行时增量，因此无须重新上传/部署；不追认已取消的Spec01交付。

O-01/02/03 PASS：npm435、定向Python44、ESLint、Ruff/format/mypy router、DAG203/5政策、mini20页、设计政策、六主题净增长0。O-04独立R2首轮APPROVE_WITH_MINOR，RD02-001修正后第2轮APPROVE，0未解决问题；见[评审报告](../evidence/REVIEW-20261207-OLD-REVIEW-PATHS.md)。O-05本轮零上传、零部署、零流量/生产数据写入；旧048发布单未由本轮结单，微信开发/体验/审核/正式阶段保持真实状态。

验收PARTIAL：六缺原资料及家长内容验收仍保留；HTTP/原生真机/读屏/大字NOT_RUN。旧只读卡片仍仅显示要点和考点名称，没有报表新按钮或独立完整rule/example区。恢复/自动化完成不等于全部旧条目当前可从报表点击。

Feature001/014、Behavior、Architecture、UI、测试、发布和Spec索引正文已同步，Spec01 CANCELLED/rejected。本Spec DONE/completed仅对应此次撤回/保留范围；[版本核验EVD](../evidence/EVD-20261207-OLD-REVIEW-PATHS.md)和两个版本快照记录事实与剩余验收。
