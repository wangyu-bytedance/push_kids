# EXISTING-LEARNING-SPEC-01 · 归档前普通学习的受限收尾

Status: DRAFT · 2026-12-12 · R3 · 单独待审

本稿将 [BHV-025 的档案归档行为](../../../../../docs/domain/BEHAVIOR-CATALOG.md)与[合同 §7](../../../../education/EDU-CONTRACTS-01.md)具体化。产品规则已有批准，新增的是 02/04/10 之间的内部证明和固定核验协议。待批准项为本文、ADR-EXISTING-LEARNING-01、PORT-EXISTING-LEARNING-01 与 §9 具名接线。批准人、日期和消息待填。独立于全目标终结、取材、计数和 AI 参考提案。不修改现行 [03](../FROZEN-03.md)、HTTP、存储或任何生产实现。

## 1. 已核证据与约束

2026-12-12，HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b`。原路径与 SHA-256 见[清单](baseline-archive-01.sha256)。`rg -n 'store_content\(|append_occurrence\(' apps/api/src/push_kids` 及逐段阅读 exit 0。初次核验清单 16/16。只读结果如下。

- Child 只有 active、deleting，没有权威 archived_at。不能用 occurred_at、照片时间、创建日期或前端自报证明归档前已存在。ChildrenService.lock_existing_data_scope 允许在删除冻结之外继续已有工作，单独调用不能证明是哪批材料。既有新输入入口必须在同一孩子锁下要求 active，归档与上传冻结也须按此串行。凡无法证明材料在允许新增时已经冻结，均不得从占位记录推断已有工作。
- 01 material_analysis.service.batch_snapshot(lock=True)、source_owners(lock=True) 先经 access.lock_batch/active_input 复核家庭、成员、孩子、作业、原提交与活动输入。归档仍拒错题，清理冻结优先。04 学习 _snapshot 还核 intake_kind 与批次，get_authorization 另核自动授权。已有 04 authorize(existing_learning=True) 只是其服务内前置检查，不能作为传给其他域的凭据。原只读历史按既有资源归属查，不需签发任何写证明。
- 04 learning/edit_drafts.edited_member → 02 store_content，learning/save_results._record_textbook_groups → 02 append_occurrence。两者在 _child(lock=True) 无条件要求 active，可能挡住真实旧草稿。_check_binding 已核知识、发生、记录、科目和定义，缺少归档原提交相等这一条件。当前未发现 10 新版 worker 对 store_content 的全量接线，不能把该分支当已获验证。此前未冻结的上传占位、归档后新建、新图追加、错题、补录、撤销、取材和一般编辑均不在本例外内。

## 2. ADR-EXISTING-LEARNING-01

建议在原已持锁用例中签发仅本次调用可消费的本地证明。复用原普通学习服务的授权、原材料服务的锁内核查和现有发生绑定。由 10 注入 04 的固定验证函数。02 只知道一个窄内部协议，不查询材料、目标、学习私表，不反向导入 learning。不新增凭据存储、长期令牌或模拟归档时间。

| 方案 | 取舍 |
|---|---|
| 建议的同事务证明 | 消费点可核用途、内容、实际范围及当前事务，已有父锁与活动输入校验可复用。代价是多一个内部协作协议及装配检查。 |
| 直接去掉 active、传布尔或仅凭 batch_id | 无法区分当前申请与错题、补录、上传占位或同孩子其他版本。拒绝。 |
| 02 自行重查 01/04 私表或复制鉴权逻辑 | 会引入反向依赖和两份权限事实。拒绝。 |
| 所有归档操作继续拒绝 | 不能满足原 BHV-025 普通学习收尾，保留为未接线前的拒绝保护，不能计为验收成功。 |

## 3. PORT-EXISTING-LEARNING-01

两个 02 现有函数仅追加关键字参数 `existing_work: ExistingLearningWrite | None = None`。ExistingLearningWrite 是 knowledge/ordered_collections.py 的内部只读协议，只暴露 `batch_id: str` 与 `purpose: Literal["stage_content","edit_content","append_occurrence"]` 两个只读属性供核对，不是用户 DTO。实际实例由 04 的私有类型持有。10 在现有 session_factory.info 合并键 `education_existing_learning_write`，仅绑定 learning.education_service.verify_existing_learning_write。固定签名如下，调用成功无返回，失败抛原授权/冲突错误。禁止将 verifier 作为单次请求输入。

```text
verify_existing_learning_write(
  db: Session, proof: ExistingLearningWrite, scope: KnowledgeScope, *,
  purpose: Literal["stage_content","edit_content","append_occurrence"],
  binding_digest: str
) -> None
```

1. 04 只在已通过原用例守卫之后构造私有证明。用途由业务调用点限定，不由客户端传入。用例的 ActorScope、已锁 batch_id、input_id、revision、proposal_revision、cancel_revision、科目与目标、具体动作和预期的绑定摘要，连同当前 Session、根事务与嵌套事务的对象身份、一次性消费状态组成证明。只在持锁服务内传递，不写入请求/响应、日志、长期 session.info、缓存或表。具体类型的私有签发标志由 04 固定核验，不接受 dict、同字段伪对象、复制或序列化还原。此为进程内受控协作边界，不主张可防任意恶意进程内代码。
2. 复用 01 和 04 现有锁序，家庭及成员 → 孩子 → 作业/提交 → 活动输入 → 科目与具体目标。进入归档例外前必须锁内证明这是原授权且已冻结的 learning 输入，调用者仍可写、未清理、原材料和版本一致。证明仅在原操作的同一短事务内、校验成功后立即产生并消费。外部调用期间不持有证明。保存点回滚、换事务、跨连接、换主体、授权失效、过期、取消、改版或重放均拒绝，原业务重试重新取锁并核验，收据重放不再签发新写证明。
3. 02 与签发方共用一套固定参数的纯绑定计算，位置在 ordered_collections.py，不接受开放字典。H 为原协议排序键、紧凑 UTF-8 JSON 的 SHA-256，Id 精确比较。存内容绑定 `H(["content",scope,content,source_ids,revision,points,unknown_fields,unasked_fields])`。按现有模型 JSON 规范展开，来源去重前先拒重复，集合按 ID 排序，业务有序列表保序。追加分组绑定 `H(["append",scope,book,unit,theme,knowledge_id,occurrence_id,content_id])`。任何变更须重新核权，不能拿一个科目的原稿去写其他内容。proof 还需限定被核输入、目标与用途，摘要本身不授权。
4. store_content 无 proof 时走原 active 路径。有 proof 时仅允许由 04 确认的 stage_content 或 edit_content。02 从协议的只读 `purpose` 判定这两种调用，再由固定 verifier 校对私有凭据及真实用途，不接受第三种。append_occurrence 有 proof 只允许 append_occurrence。两者先验证会话、受信类型、未消费、当前事务活跃、范围、动作和实际摘要，原子标记已消费。然后在已持有父锁下重核孩子精确 ID、同户、未 deleting 以及原有效学习科目。归档只豁免此处 active 条件。缺注入、proof 无效、旧 schema 不满足或失去锁即拒绝，不降级。remove_occurrence、其他写入和历史只读不接此参数。
5. 04 使用私有签发上下文，在本次调用内将唯一签发实例与其当前事务及只读绑定关联，消费时以对象身份核对，不以同字段相等代替。作用域在 finally 失效。一次只允许一个特定调用，不建立跨请求全局映射。

### 三种用途的权威来源

- edit_content 仅在 04 真实已存在的普通学习提案编辑中，核当前锁内提交、输入、草稿、目标、提案和内容版、原题来源及同科。来源取原目标，由 01 source_owners 核验，不允许新增来源。证明绑定实际被编辑内容和版本。原手工确认不改变为自动授权。
- append_occurrence 仅在正式确认事务已验证选择、生成本次 record/knowledge/occurrence、校验教材和主题以及原内容后签发。自动确认仍须按每片原有授权与完整性守卫，手动确认保留原合法子集。02 在原 _check_binding 已有的 LearningRecord 关联上再检查 submission_id 与证明 batch_id 精确相等，并保留同孩子同科目和版本身份守卫。禁止给无关历史发生补挂主题。
- stage_content 仅限已上传冻结输入的原分析或原图重试。10 已持 01 验证的活动租约、attempt、输入版、媒体摘要及待发布目标，原 actor 和来源已核。固定 04 入口须在同事务通过现有 01 权威服务核验该活租约与当次输出，不能信任任意 job_id 或“已验证”标记。**当前缺可证完整的宿主链时此分支关闭**。若须新增 01 公开签发入口或阶段字段，另核签名和范围，不通过本案开放。不得影响已可单独验收的编辑和确认两项。

## 4. 依赖、时序与状态

```mermaid
flowchart LR
  B[10 装配] --> V[04 固定核验函数]
  L[04 已有学习用例] --> M[01 已有公开材料服务]
  L --> K[02 内容及分组写入]
  K --> P[02 窄证明协议]
  V -.满足.-> P
```

```mermaid
sequenceDiagram
  participant A as 已有普通学习用例
  participant M as 01 材料
  participant K as 02 内容
  participant V as 04 核验函数
  A->>M: 原授权锁内复核输入与来源
  M-->>A: 已核版本与原材料
  A->>K: 已绑定的单次证明及真实参数
  K->>V: 验事务、用途、主体与实际摘要并消费
  K->>K: 未删除、科目、发生及原提交再核
  K-->>A: 仅 flush，由外层提交或回滚
```

```mermaid
stateDiagram-v2
  [*] --> Locked: 原学习事务与权限成立
  Locked --> Issued: 锁内原始依据完整
  Issued --> Consumed: 首次精确匹配
  Issued --> Expired: 退出作用域或变更
  Consumed --> [*]: 同事务提交或回滚
  Expired --> [*]: 禁止重放
```

## 9. owner 与验收

- 02 仅 knowledge/ordered_collections.py、tests/integration/test_ordered_knowledge_collections.py。04 仅 learning/education_service.py、edit_drafts.py、save_results.py、tests/integration/test_education_confirmation.py。10 仅 bootstrap/app.py、已批既有分析宿主 bootstrap/analysis_completion.py 与 tests/integration/test_education_end_to_end.py。01 公共服务按现有能力使用，不新授权任何表访问或新 API。主会话核对并合并共享文档。
- ARC-01 正向验证真实归档前已有的普通学习手工草稿、内容修订、教材确认分组、当前已授权自动确认及历史读取。归档前上传并已冻结的原分析/重试需独立宿主证明。沿用 tests/integration/test_multi_child_profiles.py 的归档既有工作测试。
- ARC-02 否定新上传占位、新材料、错题、补录、撤销、一般知识写、失效科目、viewer、跨户跨孩子、删除冻结、同孩子另一提交、另一目标、另一批次复用。断言零新增记录/内容/排期。
- ARC-03 测伪字典、同形对象、旧签发、换用途、换一个来源、换字段、被撤授权、已消费、换 Session、事务重启、保存点回滚、缺 verifier、旧 schema、清理与归档竞态。原操作重放无重复正式发生和排期。
- ARC-04 SQLite 与 MySQL 5.7 均核原锁序、授权与数据回滚、无逆向 import。证明检查仅为本地常数开销，批量来源沿现有上限验证，禁止按单项追加查询或逐题外呼。权限回退只关闭本例外，不得扩大为所有归档写或抹掉已有记录。
- 全部运行时 TP、真实资料、独立实施 Review 与发布均 NOT_RUN。未改现行政策或批准状态，未签发任何真实凭据。
