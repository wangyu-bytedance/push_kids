# BUG-20261212-LOCAL-MEDIA-CANCELLATION — 取消提交后的本地原图清理

- Status: APPROVED
- Spec revision: LOCAL-MEDIA-CANCELLATION-01
- Architecture revision: [LOCAL-MEDIA-CANCELLATION-ARCH-01](../../docs/architecture/decisions/ADR-20261212-LOCAL-MEDIA-CANCELLATION.md)，APPROVED。
- Severity: P2，旧本地存储路径有取消后图片残留的风险。未证明云端存在相同缺陷。
- Risk: R3，涉及儿童材料、不可逆删除和并发引用。
- Owner / Feature merge owner: learning 负责取消，media 负责存储安全。Implementer: 本会话。Reviewer / Verifier: 新上下文 critical_reviewer、独立工程验证者、产品与数据责任人。
- First observed / Related incident: 2026-12-12 本地 SQLite 和模拟存储，P2-08。起始版本及先后条件见[交接计划](REVIEW-20261212-POST-INTEGRATION.md)。
- User confirmation / R3 approval: APPROVED。项目用户于 2026-12-12 在本会话清单后回复“按照你列的spec 按照顺序落地”，批准 LOCAL-MEDIA-CANCELLATION-01 和 LOCAL-MEDIA-CANCELLATION-ARCH-01。执行状态为 WAITING_FOR_HANDOFF。复核 1 的账本、2 的保存意图和 3 的来源引用后，仅处理可复现且符合原方案的缺口。不授权真实数据操作、历史清扫或发布。
- Feature baseline: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md) FEAT-ENG-20261211-UNUSED-CODE-01，[FEAT-006](../../docs/domain/features/FEAT-006-data-cleanup-and-family-reset.md) FEAT-STATE-20261207-DATA-CLEANUP-CATALOG-02，[FEAT-016](../../docs/domain/features/FEAT-016-learning-photo-crop.md) FEAT-STATE-20261130-LEARNING-PHOTO-CROP-03。FEAT-017 按[错题提案](FEAT-017-MISTAKE-NOTEBOOK.md)最终获批的来源合同核对，当前不假设已实现。对应 [BHV-002/011/013/015/020/029](../../docs/domain/BEHAVIOR-CATALOG.md)。

## Frontend Design Impact and Repository-native Approval

- Frontend impact: no。保持原取消操作、响应与预览权限。Frontend engineering impact: no。实现边界限于后端与测试。
- UI、FDB、FEC、设计稿、视口、哈希和 UI 合并均 N/A，原因是无客户端改动。若最终产品承诺“立即物理删除”或要展示清理进度，先由产品明确合同，新增可见变化须另过设计批准。

## 1. 现象与影响

家长取消尚未确认的提交后，原提交的图片预览不可用，但仅存于本地的文件可能没有经过删除。上轮合成样本见一条 SubmissionMedia 引用，模拟存储 delete 调用零次，预览已返回 410。此证据能说明分支遗漏，不能证明真实磁盘上的保留时间、受影响用户数或线上对象状态。首个好坏版本与线上频率未知。禁止以人工清目录作为规避手段。

## 2. 重放与判定

1. 在一次性临时目录和隔离库内，用服务端本地存储、虚构家庭及孩子、合法编辑者和合成测试图。走真实的上传、取消及预览调用链。记录取消前单个受管对象的存在性、版本、引用数和预览状态，禁止使用现有用户目录。
2. 取消后检查访问撤销、任务终态、清理意图、最终文件存在性和重进结果。再取消一次并重启执行器，核对无重复副作用。单有 410、行数变为零或 delete 返回均不足以证明效果。
3. 以另一个仍合法的学习或错题来源共享同一对象作对照。再以同内容、不同家庭或不同版本的独立对象作隔离对照。云端合同仅用 fake 验证原行为，真实环境单独按批准范围验收。

**预期**为取消立即撤销该提交预览，保留其他合法来源。仅在该受管对象最后一条有效引用释放且可证明安全时，按批准期限完成清理。失败可追踪、可恢复，不能因任务迟到恢复引用或复活提交。

## 3. 分诊与调用边界

~~~text
learning/router → LearningService.cancel → 取消提交与分析任务 → 撤销本次访问
本地上传 → SubmissionMedia → 存储合同 → 受管本地文件
云端认领 → MediaObject → 既有云端清理路径
取消时释放本次引用 → 最终材料权威确认资格 → 精确对象清理与终态
~~~

上轮定位为 `learning/service.py` 的本地写入和 cancel 分支、`agent_processing/worker.py` 的过期媒体清理与 `media/store.py`。旧取消路径只枚举 MediaObject，旧后台清理限定云端存储。整户删除的库存能力不能直接充当单次取消的删除授权。待交接后检查最终引用链及旧版兼容路径，先排除已有独立清理机制。

## 4. 失效机制和待证假设

旧本地附件未进入云端对象枚举，预览又依据提交状态独立拒绝，导致只检查接口的测试可能通过。用真实临时文件和实际启动的清理执行器验证。如果最终版本已有可靠的本地释放流程，验证正常、共享、失败和重启后关闭本项。若缺失的是共享引用正确性，应回到该引用合同的原 owner，禁止额外维护第二套计数。

## 5. 修复合同

- 本次仅考虑修复生效后合法取消的本地学习提交。已确认、其他孩子、其他家庭、仍有效的错题或学习来源、旅行照片、非受管文件均受保护。历史遗留扫描、云端清理改造、整户删除、自动保存语义与新公共 API 均不在授权范围。
- 事务失败不能产生文件删除。取消与保存并发只有一个合法结果。迟到的分析、上传、裁剪、重试和任务完成事件不能绕过取消状态。部分保存只处理明确可取消的未提交范围，已落地事实继续受保护。
- 按对象身份和不可变版本实现引用释放、独占清理与幂等确认。有效引用存在时仅释放本次关联。无法确定存储类型、访问权、引用、版本或路径归属时保留文件，进入可追踪的失败处理，禁止猜测。
- 重试必须有上限和终态，进程中断后不能丢失清理责任。拟沿用最终账本的认领、超时和退避参数，实施前据最终合同绑定具体值、完成时限及告警阈值。若无相应能力，先补持久化与恢复设计，不得以一次尽力调用交付。

## 6. 方案与预期文件

推荐在现有取消事务中释放引用并登记必要意图，由受管存储执行器在提交后处理。相较事务内删文件，能在提交失败时保护有效对象。相较提交后仅调用一次，能覆盖崩溃和失败恢复。代价是每个引用入口均须遵守同一对象版本规则。失败威胁、替代方案、存储部署和恢复条件详见[ADR](../../docs/architecture/decisions/ADR-20261212-LOCAL-MEDIA-CANCELLATION.md)。

~~~mermaid
sequenceDiagram
  actor P as 家长
  participant L as learning
  participant M as 材料引用合同
  participant E as 本地执行器
  participant S as 本地存储
  P->>L: 取消尚未确认的提交
  L->>M: 同事务释放本次引用并登记必要意图
  alt 取消失去竞争或校验失败
    L-->>P: 原拒绝结果且无文件副作用
  else 合法取消提交成功
    L-->>P: 本次访问失效
    E->>M: 认领并复核对象版本
    alt 尚有合法引用
      M-->>E: 保留共享对象
    else 排他清理资格成立
      E->>S: 仅删除已核实对象
      S-->>E: 成功或可分类失败
      E->>M: 按版本登记终态或有限重试
    end
  end
~~~

~~~mermaid
stateDiagram-v2
  [*] --> Referenced
  Referenced --> Referenced: 仍有其他有效引用
  Referenced --> Queued: 最后引用释放并提交意图
  Queued --> Running: 排他认领
  Queued --> Cancelled: 已由有权流程接管且有凭据
  Running --> Queued: 暂时错误或租约到期且未超限
  Running --> Failed: 归属不明或重试耗尽
  Running --> Succeeded: 精确版本已删除或证实已不存在
  Failed --> Queued: 经授权复核后重新调度
~~~

该图描述清理任务，取消提交和清理成功是两个事实。实现沿用最终合同的状态名。禁止删除后把原清理版本重新绑定为有效材料。

~~~mermaid
flowchart LR
  A[学习取消] --> R[材料归属与引用合同]
  B[错题与其他使用方] --> R
  R --> T[可恢复的清理意图]
  W[组合层装配的执行器] --> T
  W --> R
  W --> L[已登记的本地存储]
  C[云端既有清理] --> O[云端对象]
~~~

| 预计路径 | 动作与边界 |
|---|---|
| `apps/api/src/push_kids/learning/service.py` | 仅调整合法取消与既有材料权威的事务衔接。保留原资格、锁顺序和外部响应 |
| `apps/api/src/push_kids/media/cleanup.py`、`media/store.py` | 按最终合同局部补本地对象校验和精确释放，不复用整户删除权限，不改 COS 行为 |
| 最终账本和执行器、`bootstrap/` | 仅复用交接后已有的可靠任务登记和装配。新增表、迁移、任务类型或跨域依赖均需再次修订，不能预先指定并行会话的实现 |
| `tests/integration/test_learning_flow.py`、拟新增 `tests/integration/test_local_media_cancellation.py` | 覆盖 API 到临时真实文件的端到端效果、并发、故障与恢复。先查重，已有同类夹具时就地扩展 |

## 7. 回归验证

| 测试点 | 场景与通过条件 | 命令或环境 | 当前 |
|---|---|---|---|
| M1 本地 E2E | 合成图上传、取消、预览、执行器处理、重启、重复取消。访问失效，最后引用释放后精确文件消失，相邻文件不变 | `uv run pytest tests/integration/test_learning_flow.py tests/integration/test_local_media_cancellation.py -q`，新增文件在确认残留后创建 | NOT_RUN |
| M2 授权与共享 | 跨户、跨孩、只读、已确认、共享错题、同内容不同对象、路径无法证明。禁止误删或泄露，目标不明时失败可见 | M1 新增套件，使用两个临时存储根和两户夹具 | NOT_RUN |
| M3 事务与并发 | 取消与确认、引用新增、迟到分析、重复执行、租约失效、整户删除相遇。每个合法结果只产生一次副作用 | 屏障控制并发，SQLite 和隔离真实 MySQL 5.7 分别验证。兼容回归 `uv run pytest tests/integration/test_worker_resilience.py tests/integration/test_data_deletion.py -q` | NOT_RUN |
| M4 中断与恢复 | 提交前、提交后、删除后回写前分别中断，临时不可用、权限失败、超限。重启后可恢复或有明确失败，旧任务不能误删新对象 | M1 套件使用真实临时文件和故障注入，检查租约、终态与脱敏观测 | NOT_RUN |
| M5 相邻合同与工程 | 云端 fake、旧提交、手工路径、已保存事实及原始资料可见性不变，依赖图无环，无秘密、图像、对象路径或原始响应进入日志 | `uv run pytest tests/unit tests/integration tests/contract -q`、`uv run ruff check .`、`uv run ruff format --check .`、`uv run mypy apps/api/src`、`uv run python tools/check_architecture.py` | NOT_RUN |

产品尚未全部交接。实施前须先指定最终测试位置和故障点，保留原版失败或诚实 Baseline、修复后 E2E、恢复演练和独立评审，记录环境、版本、计数和散列。仅使用受控合成数据。真实账号或真实存储检查按[测试策略](../../docs/quality/TEST-STRATEGY.md)单独确认，不能用 fake 冒充。

## 8. 评审、发布与回退

- R3 由 critical_reviewer 对固定快照独立检查。确认同一引用权威、所有写方版本守护、旧版兼容、最小权限、失败终态和恢复责任。若最终合同不能满足已批 ADR 的限定条件，先修订并取得新增范围的人工批准。
- 先验证所有引用写方与存储实例兼容，再用隔离样本验证登记和执行，最后按[发布流程](../../docs/deploy/README.md)限定适用环境。观察积压、最老任务年龄、失败类别、重试耗尽和误删迹象。不得在真实儿童文件上试运行。
- 怀疑误删或范围异常立即停止物理执行，保留清理意图和已撤销访问。代码回退无法复原已删文件，按 ADR 的隔离恢复条件处理。没有受批备份或恢复条件时记录不可恢复风险。禁止为了回滚重新开放已取消的预览。

## 9. 闭合

实施后由责任人同步 FEAT-001、FEAT-006 和最终来源合同，核对 FEAT-016、FEAT-017、行为目录、架构、测试、UI 与运维发布记录，登记 Change Reference。上游已解决时取消本任务并注明 ADR 无需实施。仅本地验证不算云交付，依适用规则记录开发和验收状态，不将本地清理结论扩展为云端已验收。
