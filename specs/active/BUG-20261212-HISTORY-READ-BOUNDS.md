# BUG-20261212-HISTORY-READ-BOUNDS — 多科历史详情的查询次数与返回边界

- Status: APPROVED
- Spec revision: HISTORY-READ-BOUNDS-01
- Severity: P2。多科提交会增加历史详情和复习历史的数据库往返次数，线上延迟影响尚未测量。
- Risk: R2。持久化查询、家庭隔离、历史兼容及性能。不迁移表，不更改外部合同。
- Owner / Feature merge owner: learning 历史读取维护者。Implementer: 本会话。Reviewer / Verifier: 独立 reviewer 和数据库验证者。
- First observed / Related incident: 2026-12-12 本地 SQLite，P2-07。[交接计划](REVIEW-20261212-POST-INTEGRATION.md)记录起始版本与评审条件。
- User confirmation: APPROVED。项目用户于 2026-12-12 在本会话清单后回复“按照你列的spec 按照顺序落地”，批准 HISTORY-READ-BOUNDS-01。执行状态为 WAITING_FOR_HANDOFF。综合评审后如已消除问题，凭证据取消本任务。若与媒体清理共享文件，等其交接并重测基线。
- Feature baseline: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md) FEAT-ENG-20261211-UNUSED-CODE-01 / FEAT-STATE-20261207-REUSE-DETAILS-02，[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md) FEAT-014-CURRENT-20261207-REUSE-DETAILS-02。对应 [BHV-010/011/019/020/047](../../docs/domain/BEHAVIOR-CATALOG.md) 和 [ARC-004/014/015](../../docs/architecture/ARCHITECTURE-CONSTRAINTS.md)。以交接版本刷新基线。

## Frontend Design Impact and Repository-native Approval

- Frontend impact: no。前端页面、操作、DTO、顺序、计数和分页不变。Frontend engineering impact: no。仅后端读取与测试。
- UI、FDB、FEC、设计稿、哈希、视口、批准和 UI 合并均 N/A，原因是无前端变更。需用历史详情和复习历史的现有消费者验证兼容性。出现展示字段、分页语义或交互变化时退出本范围重新立项。

## 1. 现象与影响

家长打开一次多学科上传时，旧实现按每条学习记录分别取知识点。历史复习入口也会取同一详情。上轮测得在同一设置下由 1 科的 5 条 SELECT 增至 6 科的 10 条。数字只代表材料功能关闭时的本地详情测量，未测算生产耗时、频率或首次引入版本。未发现需要修复的历史数据。无需用户调整录入习惯。

## 2. 重放方法

1. 在隔离 SQLite 和真实 MySQL 5.7 测试库分别建两户、每户两孩。准备 0、1、3、6 科提交，以及交接后实际合法上限。固定每科知识数、关联状态和功能开关，只改变科目数。增加同名不同 ID、同知识多次出现、已替代知识、无知识记录、带材料和无材料夹具。
2. 准备事务结束后使用新的 Session 和一致的缓存条件。对 `/children/{child_id}/history/{submission_id}` 及其 `/reviews` 首、续页分别记录请求期 SELECT 数、行数、响应字节、峰值内存、耗时与执行计划。分开计服务层和含鉴权的路由层，排除建数、监听器和 EXPLAIN 自身。
3. 对比返回的记录分组、知识序列、来源、摘要、材料、替代关系、复习游标和所有者。验证同户其他孩子、其他家庭、无权成员、无效提交和已取消条目遵守原有访问结果。

实际旧值见 §1。预期同一功能组合、相同数据分支下，非空记录从 1 到最大值时，知识投影至多一条批量查询，两个入口各自的总查询数保持常数。无记录可跳过该查询。不得借缓存、取消材料或丢结果来满足指标。旧值不作为最终版本的绝对预算。

## 3. 分诊和调用链

~~~text
reporting/router.py → ReportingService.history_detail → LearningHistory.detail
                    → ReportingService.history_reviews → LearningHistory.detail
                                                       → PlanningService.history_for_knowledge
LearningHistory.detail → 授权的提交 → 记录与科目 → 各记录知识 → 来源及可选复习材料
~~~

旧 `apps/api/src/push_kids/learning/history.py` 的 detail 在遍历记录时执行知识查询，`reporting/service.py` 两个入口共用这条路径。列表示例只覆盖分页，不能证明嵌套列表工作量有界。身份合并、替代关系和错题关联可能改变交接后的加载路径，须在最终代码上核对 SQL 归因，再选择是否修复。

## 4. 根因与不确定性

旧机制每增加一条记录就增加一次查询。确认请求当时最多 6 个分组，单组知识索引上限 20，仅能约束相应写入入口，不能证明导入、历史兼容和后续新模式均符合该上限。必须分别核对记录、知识发生、材料和备注的读写边界。若现有合法历史没有可证明上限，先提兼容分页或领域上限修订，不能直接 LIMIT 后丢失记录，也不能声称一次 IN 查询已解决无界读取。

## 5. 修复合同

- 仅在 learning 的原有详情组装路径批取已授权记录的知识。以服务端确定的家庭、孩子、提交和记录集合限制查询，保留关联表和知识的归属过滤，不信任客户端给出的记录 ID。
- 先按原记录顺序创建分组，再按记录键装配。保持旧 `created_at, id` 记录顺序和组内 `name, id` 语义，同值按最终合同稳定排序。空组仍在，重复发生不得因集合化、DISTINCT 或 ORM 去重而改变。顶层展开结果与各组一致。
- 复用材料与替代绑定合同，不改变旧确认、知识身份、错题统计、反馈和历史材料可见性。不改 planning、MCP、前端或历史数据，不复制独立的 reporting 查询权威。
- 先锁定每个分支的领域上限、最坏响应字节和查询预算。固定夹具返回的 JSON 语义与基线一致，字节数不增长。相同环境下最大合法夹具时延和峰值内存不得超过批准预算。若原合同缺预算，修订时写入实测数值、设备及容差再批准，不以其他接口的预算代替。

## 6. 方案与取舍

~~~mermaid
sequenceDiagram
  participant R as ReportingService
  participant H as LearningHistory
  participant D as 数据库
  R->>H: 详情或复习历史前置读取
  H->>D: 校验提交并读取有界记录
  alt 现有故障路径
    loop 每条学习记录
      H->>D: 单条读取知识
    end
  else 提议的非空路径
    H->>D: 带家庭和孩子范围批量读取记录键及知识
    D-->>H: 有序关联行
    H->>H: 按原记录顺序投影并保留空组
  end
  H-->>R: 兼容原响应与复习查询输入
~~~

~~~mermaid
flowchart LR
  Route[reporting 路由] --> RS[ReportingService]
  RS --> LH[learning 历史查询]
  RS --> PS[planning 复习查询]
  LH --> SQL[租户范围内的记录与发生数据]
  LH --> KM[已有材料读取合同]
~~~

**状态机**为只读请求生命周期，无业务状态转移。未校验 → 已授权 → 有界投影 → 返回。越权、无效或无法证明边界时不得旁路读取。查询异常按原接口失败，不返回半份详情，不写数据库或补建知识。

| 方案 | 取舍 |
|---|---|
| 推荐按已授权记录键批取 | 保持原投影与分组，减少往返。需证明键集合上限和重复发生语义 |
| 单次大连接同时带媒体、材料和复习 | 多个一对多关系相乘，放大返回行和内存，不采用 |
| 缓存整份详情或另开复习专用拼装 | 增加权限失效与重复语义维护成本。当前不引入 |

| 预计路径 | 动作与理由 |
|---|---|
| `apps/api/src/push_kids/learning/history.py` | 修改 detail 中的逐记录查询与装配，删除被替代的循环查询。不新建通用仓储层 |
| `tests/integration/test_learning_history.py` | 补充双入口结果一致性、权限、分组、材料和分页用例 |
| `tests/performance/test_read_paths.py` | 扩展 SQL 次数、规模、预算与执行计划验证。真实 MySQL 用同样断言在独立测试库跑 |
| `reporting/service.py`、`planning/`、持久化模型 | 默认仅核对。若依赖变化、索引迁移或字段变化不可避免，先修订范围及回滚设计 |

## 7. 回归验证

| 测试点 | 通过条件 | 命令或环境 | 当前 |
|---|---|---|---|
| H1 正确性 | 固定快照逐字段对比，覆盖空组、同名异项、重复发生、失效替代、材料开关、原图顺序、读后零写入 | `uv run pytest tests/integration/test_learning_history.py tests/integration/test_history_search.py -q` | NOT_RUN |
| H2 权限与分页 | 交叉家庭、孩子和提交越权均无泄露，反馈多页无新增遗漏或重复，非法游标按原合同拒绝 | `uv run pytest tests/integration/test_bounded_read_apis.py tests/integration/test_learning_history.py -q` | NOT_RUN |
| H3 查询与规模 | 1、3、6 及新上限分支，两个入口分别 O(1)。对比一万条与身份 Spec K09 的五万条历史规模，无关数据不放大结果。记录全页字节、峰值、耗时和计数 | `uv run pytest tests/performance/test_read_paths.py -q`，先证明新增用例确实被收集 | NOT_RUN |
| H4 方言及计划 | SQLite EXPLAIN QUERY PLAN 和真实 MySQL 5.7 EXPLAIN 明确命中范围索引，无窗口函数或 CTE 依赖。验证真实连接版本和实际运行用例数，跳过不算通过 | 经隔离的 PUSH_KIDS_TEST_MYSQL_URL 和仓库双库测试夹具执行 H1–H3 的受影响查询。无环境时保持发布阻断 | NOT_RUN |
| H5 工程 | 全量后端正确性及静态验证，兼容前端历史消费者 | `uv run pytest tests/unit tests/integration tests/contract -q`、`uv run ruff check .`、`uv run ruff format --check .`、`uv run mypy apps/api/src`、`uv run python tools/check_architecture.py`、`node --test tests/frontend/learning-history.test.js` | NOT_RUN |

上游未交接。H3 先在原版暴露随组数增长的计数，H1/H2 保留兼容基线。保留最终快照、测试版本、命令、数据库版本、硬件、采样方法和脱敏计划。仅观测路由模板、时延、大小和计数，禁止真实 ID、查询文本或游标进入日志。

## 8. 评审、发布与回退

按[评审规则](../../REVIEW.md)核对所有变更文件与旧路径，独立 reviewer 确认界限和计划。按[测试策略](../../docs/quality/TEST-STRATEGY.md)和[发布流程](../../docs/deploy/README.md)单独验证后端。无新开关或迁移。越权、缺行、顺序漂移、无界扫描或超预算时停止发布，回到上个已验证后端版本。不写数据，故无反向修复脚本。

## 9. 闭合

验证后合并 FEAT-001 读取边界和证据，核对 FEAT-014、行为目录、架构、测试策略、前端当前状态及发布记录。若外部行为不变则不虚构 UI 更新。交付证据覆盖实现后移入 completed，验收缺项另列。若已由上游修复，记录基线对比并取消本任务。
