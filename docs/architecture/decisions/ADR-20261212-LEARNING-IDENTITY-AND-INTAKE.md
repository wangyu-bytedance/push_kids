# ADR — 规范知识身份与学习/错题输入提交

- Status: APPROVED（第 1、2、3、4 项）
- Date: 2026-12-12
- Architecture revision: LEARNING-IDENTITY-ARCH-01
- Decision owner: 产品负责人/主会话；R3独立评审在实施后按REVIEW.md执行。
- Approval: 用户于 2026-12-12 指示“落地另外一个session中的1，2，4”，批准本修订的规范知识、学习输入和复习读取部分。用户同日明确指示“再执行3”，批准第 3 项 MISTAKE-NOTEBOOK-SPEC-01 及本修订的错题领域与写入范围。
- Specs: [规范知识](../../../specs/active/FEAT-001-CANONICAL-KNOWLEDGE-INTAKE.md)、[自动保存](../../../specs/active/FEAT-001-AUTOMATIC-INTAKE-SAVE.md)、[错题集](../../../specs/active/FEAT-017-MISTAKE-NOTEBOOK.md)。

## 背景

当前知识身份受normalized_name/category影响，教学目标换表述、对象分组或具体数字时容易分裂。同一KnowledgeItem已有唯一ReviewItem，因此问题应在正式身份之前解决，不能靠复习页隐藏重复。

新需求将普通成功结果自动保存，新增真实错题输入；正式已学事实、错题事实、模型候选、资料出处和复习反馈必须保持可区分。MCP传输由另一会话维护，其通用课标结果不自动成为教材知识目录。

## 推荐决策

1. knowledge拥有版本化规范定义、受控别名/教材映射、考点定义和孩子实际涉及范围。身份来自已登记结构，不来自模型标题、语义相似分数或外部大课标ID。
2. learning继续拥有正式学习提交/事务。新增保存意图让自动成功可以调用同一权威；保留mode/actor/input revision/commit receipt，不伪称家长逐项审阅。
3. mistakes独立拥有真实题目、作答发生、错题来源和整理状态；保存不直接写LearningRecord/ReviewItem/Feedback。家长另行确认学习时才经learning命令。
4. 原有media、planning、children、agent_processing、data_management各自保持owner；所有跨域写通过在调用方事务中工作的公开合同，不直接写别人的表。
5. 数据库唯一键＋版本守护＋同事务收据形成正确性边界，模型回放和UI禁重复只是辅助。

## 编排与模块依赖

现有learning/service.py已经import agent_processing的contracts/checkpoints等。**不能再让agent_processing/worker.py直接import LearningService或mistakes服务**，否则会造成模块反向依赖风险；延迟import也不是解决办法。

在agent_processing内拟增加窄的AnalysisCompletionSink Protocol（completion_contracts.py），只定义完成消息/调用结果，worker消费注入实例。bootstrap/analysis_completion.py显式适配learning/mistakes命令，bootstrap装配时注入；无全局服务定位器。sink只负责分流，不能另写提交政策或开第二个事务。

~~~mermaid
flowchart TD
  B[bootstrap显式装配/完成适配器] --> W[agent_processing Worker与完成Protocol]
  B --> L[learning提交命令]
  B --> M[mistakes提交命令]
  L --> A[agent_processing公开DTO及任务完成合同]
  M --> A
  L --> K[knowledge身份/实际范围]
  M --> K
  L --> C[children资格/教材快照]
  L --> P[planning服务]
  L --> Media[media公开合同]
  M --> Media
  D[data_management删除编排] --> L
  D --> M
~~~

图为拟新增的Python import方向；worker对sink的运行时调用不新增worker→learning import。knowledge不反向import learning/mistakes/planning业务服务。必要共享DTO留在其业务owner的公开契约，不建common。

完成适配在原worker准备最终写回之前调用。learning/mistakes事务按原Family→Child→Job→Submission顺序重核，再调用agent_processing的公开事务参与合同校验并终结当前attempt；receipt、正式事实和Job终结同事务提交。公开合同不自行commit。原worker不在成功回调后再做一份独立业务写回；失败回到原lease/attempt守护流程。实现前以真实调用图验证既有锁序/跨模块边，不能把本图当已经通过check_architecture。

## 身份及保存不变量

- 每family/child/subject/identity_key唯一KnowledgeItem；已有ReviewItem.knowledge_item_id唯一约束保留。
- 已学范围、每次发生和来源分离。相同目标不同日期允许新发生，重复输入/任务重试不能增计数。
- 公共概念无孩子数据，私有概念scope非空且受家庭隔离；私有结构化签名有唯一约束。
- 输入revision/保存意图绑定同一批材料；旧attempt、取消、删除冻结及权限变化拒绝迟到保存。
- LLM/MCP不在数据库事务/锁内；不持久化原始模型包或把孩子内容发给公开课标服务。
- 错题归类可先关联定义，不创建孩子已学身份；加入学习使用明确幂等命令和收据。
- 阶段/片段允许部分正式提交，已存与未决精确区分；旧确认客户端不能重复提交已存片段。

## 兼容与迁移

Schema先增量、旧行legacy身份回填后加非空唯一约束；规范写入口接管后才受控移除旧名称唯一限制。多个旧进度/别名冲突只待核，本ADR不授权清理历史、归零或批量合并反馈。

保留原API默认manual_confirm，新auto命令必须显式选择。错题输入从原学习历史/待确认统计排除，防止“已学”统计被污染。回退使用兼容Schema的代码关闭新入口/意图，不能删除新事实或恢复旧名称写入者。

## 备选、代价和重审条件

| 备选 | 收益 | 未采用理由 |
|---|---|---|
| 模型决定规范名，再做文本相似去重 | 初期工作少 | 无法证明同名同义/异名等价，误合与重复并存 |
| 直接拿课标ID/教材课次作知识ID | 来源简单 | 粒度过粗，跨版本重复或混入未学范围 |
| 另做自动保存服务 | 不碰旧确认路径 | 双写权威、锁序/原子性分叉 |
| 错题复用ReviewQuestion | 少一组表 | 建议题和真实作答事实混淆，删除/隐私语义不同 |
| worker直接调用learning import | 分流直观 | 现有相反依赖使模块有环风险 |

代价：需要受控目录/映射维护、数据迁移、原确认用例提取和旧客户端适配。目录覆盖不足必须承认待核/人工补充，不能用模型猜测填充达标率。未来跨家庭共享或自动批改需重新评估安全/产品契约。

## 扩展政策、验证及状态

open：已审核规范目录/考点数据与现有provider/media适配合同，必须有稳定ID/版本、隔离、来源/资源校验、安全日志、删除规则及contract tests。完成sink仅closed的learning/mistake两个显式分流，不是通用插件平台。closed：租户身份、正式写入owner、排期和反馈、自动等价合并。deferred：公共发布私有概念、自动整卷评分、语义模糊自动并题。

执行各Spec的身份正反例、并发/崩溃/迁移、MySQL5.7、隐私/删除、混合客户端、内容与UI验收；固定任务快照做R3独立评审。本 ADR 学习部分已在本地实现，当前架构与[验证索引](../../../specs/evidence/EVD-20261212-INTAKE-01.md)已区分本地与云端。[错题命令与独立学习](../../../specs/evidence/EVD-20261212-MISTAKE-NOTEBOOK-01.md)已在本地接入，未云交付。
