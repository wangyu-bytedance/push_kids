# FEAT-001 / FEAT-014 — 在现有云托管服务备题

- Status: DONE
- Risk: R3（生产运行边界与资源计量）
- Spec revision: REVIEW-RUNNER-SAME-SERVICE-SPEC-01
- Architecture revision: ARCH-20261116-SAME-SERVICE-REVIEW-01
- Created / last updated: 2026-11-16（Asia/Shanghai）
- Spec owner / implementation: 主会话；评审与验收按 [REVIEW.md](../../REVIEW.md) 分别记录
- Delivery: `flask-ik19-043` 零流量灰度 `normal`，配合已经设为体验版的 0.1.21。
- Acceptance: `PARTIAL`。真实云备题、目标版本业务探活及全量切流待完成。042 仍承载 100% 正式流量，题库开关关闭。
- User confirmation: 产品负责人于 2026-11-16 在本会话回复「落地这个方案」，批准上一条消息列出的 `REVIEW-RUNNER-SAME-SERVICE-SPEC-01` 与 `ARCH-20261116-SAME-SERVICE-REVIEW-01`。保留已约定的同服务、费用与缩容恢复边界。
- Feature baselines: [FEAT-001 `FEAT-STATE-20261115-KNOWLEDGE-EXAM-QUESTIONS-01`](../../docs/domain/features/FEAT-001-push-kids-mvp.md)、[FEAT-014 `FEAT-014-CURRENT-20261116-05`](../../docs/domain/features/FEAT-014-daily-review-worksheet.md)
- Architecture decision: [同服务备题 ADR](../../docs/architecture/decisions/ADR-20261116-SAME-SERVICE-REVIEW-PREPARATION.md)

## 现状与目标

微信云托管控制面只读核对显示，生产只有 `flask-ik19`，042 版本承载 100% 流量，公网关闭，实例范围 0～5，每个实例 0.25 vCPU、0.5 GiB。既有分析 worker 已启用。环境未配置可用的外部定时触发器。042 的题库总开关 `PUSH_KIDS_REVIEW_MATERIALS_ENABLED` 关闭，启动逻辑即使开启也只在本地启动备题 worker。生产 Schema 为 `20261115_0030`，已有 1,158 道历史建议题。独立备题服务的本地预检包留作历史证据，云端未创建该服务。[发布记录](../../docs/deploy/releases/20261116-client-0.1.21-upload.md)

复用现有 `flask-ik19` 的分析 worker 生命周期，自动处理照片和手动录入已经持久化的备题任务。实例仍可按原配置缩到 0。云托管缩容可能中断在途任务，因此本方案依赖持久化和恢复，并接受空闲期间延后。缩到 0 期间任务留在数据库，由下次正常流量唤醒实例后恢复。有运行实例时，备题应能在保存或上传响应返回并离开页面后继续，发布前用实际云运行验证。备题使用的运行资源和模型调用仍按现有用量计费。[腾讯云托管服务开发说明](https://cloud.tencent.com/document/product/1243/53551) · [微信云托管计费](https://docs.cloudbase.net/run/faq/fee)

此前[已交付 Spec](../completed/FEAT-001-FEAT-014-KNOWLEDGE-EXAM-QUESTIONS.md)规定的知识点、要点、考点、建议题、今日抽样与家长确认继续适用。本次只调整未来备题任务的执行边界。前端可见设计和前端工程影响均为 `N/A`，沿用 0.1.21 的已批准设计。数据库 Schema、历史回填、API 字段、小程序审核和正式发布均在本次范围外。

## 调用与架构边界

```mermaid
flowchart LR
  Client[现有小程序] --> API[flask-ik19 FastAPI]
  subgraph Service[现有微信云托管服务]
    API --> Save[学习录入与分析按现有规则入队]
    Boot[bootstrap] --> Analysis[AnalysisWorker]
    Analysis --> Step[每实例至多一个备题步骤]
    Step --> Material[ReviewMaterialWorker.process_one]
  end
  Save --> Queue[(现有 MySQL 任务与题库)]
  Material --> Queue
  Material --> Ark[现有 Ark Provider]
  API --> Read[已有知识与题单读取接口]
  Read --> Queue
```

- `bootstrap.app` 负责装配。云托管中，只有题库开关和现有 `run_worker` 同时开启时，才把 `ReviewMaterialWorker.process_one` 接入已有 `AnalysisWorker` 生命周期。保留本地现有入口。现有单次备题脚本继续可供受控维护。
- `AnalysisWorker` 优先领取图片分析。分析队列暂空时，允许启动一个异步备题步骤。每实例同时最多一个步骤，五个运行实例合计最多五个。已有步骤让分析循环继续正常工作；备题异常单独计数和退避，分析就绪状态仍由分析任务决定。空闲队列探测初始间隔至少 5 秒；每次仅领一个工作单元。分析持续繁忙时，可推迟低优先级备题。
- `ReviewMaterialWorker` 继续拥有单步领取、租约和回写。每步整理考点或为一个考点出题。复用现有 90 秒租约、最多三次尝试及租户、任务版本、租约令牌校验。调用 Ark 时释放数据库事务。关机停止领取，未完成的租约由下一个实例回收。取消跨实例重复有效写回，外部模型调用在重试时仍可能重复计费。
- 依赖沿 `bootstrap → agent_processing → knowledge/platform`。只为本功能接入一个可选处理入口；扩展点为 `closed`。API 新入口、通用 Worker 框架、独立循环、外部触发和常驻资源均不在本次范围。

## 主序列

```mermaid
sequenceDiagram
  participant P as 家长
  participant S as 现有云托管服务
  participant D as MySQL
  participant A as Ark
  P->>S: 上传照片或手动保存
  S->>D: 按现有流程保存学习任务
  S-->>P: 返回接收或保存结果
  Note over S,D: 手动保存或照片分析产出后，备题任务持久化
  S->>D: 分析轮询空闲时领取一项备题步骤
  S->>A: 整理考点或生成某个考点的题
  A-->>S: 结构化结果
  S->>D: 重验租户、版本和租约后回写
  P->>S: 0.1.21 查看建议题或今日抽样
  S-->>P: 返回当前已就绪题目
```

## 状态机

```mermaid
stateDiagram-v2
  [*] --> queued: 原有生产者入队
  queued --> running: 取得有效租约
  running --> queued: 已完成一步或出现可重试错误
  running --> running: 停机后租约过期且重试未耗尽，新实例领取
  running --> ready: 已完成且有可用题
  running --> needs_confirmation: 证据或可用题不足
  running --> failed: 不可重试或已达尝试上限
  queued --> cancelled: 家庭、草稿或知识点失效
  running --> cancelled: 回收时确认归属已失效
```

缩到 0 时继续保留任务原状态。领取后被终止的任务在租约到期且有实例运行时重试。旧实例晚到的写入须通过原有令牌与版本检查。

## 取舍与验收

| 方案 | 影响 |
| --- | --- |
| 沿用当前服务、现有实例范围和持久任务 | 符合用户的费用要求。空闲停机期间处理延后。分析与备题共享 CPU、内存、数据库连接和模型配额，需要实测。 |
| 当前服务保留一个常驻实例 | 可以改善空闲期备题时延，会增加运行时长。超出本次费用约束。 |
| 独立执行器 | 单独隔离和调度，新增服务成本。用户已取消。 |
| 打开题目才生成 | 会改动已批准的自动准备流程，对旧客户端也缺少触发。 |

| 验收 | 所需证据 |
| --- | --- |
| 开关关闭时无备题领取，开关开启时照片和手动录入都会自动备题 | 定向 worker 集成测试、同样例开关对照。保存后停止客户端访问，验证任务在运行实例上继续。验证影像分析仍优先。 |
| 重启后恢复、同一步无重复有效写入 | 隔离 MySQL 5.7 并发领取、过期租约、迟到结果、版本重编辑和家庭隔离。Docker 容器终止后用相同数据库重启复跑。 |
| 失败隔离与资源有界 | 模型超时、429、数据库异常和终止场景。验证每实例最多一步、空队列轮询间隔、重试退避和分析探活；对比相同负载下 API 时延、内存、队列等待、Ark 次数及错误。 |
| 旧版兼容与体验版可读 | 复用 0.1.18～0.1.20 冻结客户端及 0.1.21 套件，在候选后端开启和关闭时回放旧版读取、手动录入、照片确认、复习反馈，以及新版要点、考点、建议题和今日题单。正式旧版本号以微信状态核实为准。 |
| 真实云托管按预期执行 | 由同一服务的候选版本走受控云验证，使用专用验证家庭和合成内容。测量响应返回后仍能处理、无请求停机后唤醒恢复，核对资源与入口配置。记录队列最老年龄、完成/失败/回收数量、Ark 调用和错误、API 探活及响应时延；排查现网积压影响，再按发布手册切流。 |

042 的隔离环境旧版兼容仅为变更前基线。本次候选以新的证据为准，仓库常规后端发布门禁及 R3 独立评审适用。

## 实施、发布与回滚

1. 获批后在 `apps/api/src/push_kids/bootstrap/app.py` 装配现有 worker，在 `apps/api/src/push_kids/agent_processing/worker.py` 管理备题步骤的启动、退避和退出。只有回收或观测所需时才修改 `review_material_worker.py`。复用现有 worker readiness、题库集成及 MySQL 测试，补响应后运行和共享生命周期的针对性回归。
2. 审查冻结候选与 042 的差异，并在实际实例规格下完成验证。验证通过后同步更新运行约束的专用条款、后端发布门禁、Architecture、两个 Feature 的当前状态和证据，保持原独立服务预检为历史记录。UI 文档与 Behavior Catalog 核对现有业务合同；若事实一致则记录无需修改。
3. 沿用后端发布手册在 `flask-ik19` 内创建候选版本，保留 042 作为回滚版本。锁定 Schema 0030、私有入口及原扩缩容配置。候选验证后按适用人工门禁切流。无需重新上传 0.1.21。
4. 出现持续资源、时延、模型或数据异常时，将流量切回 042，并停止启用题库的候选实例继续领取。保留既有题库与队列、待处理版本和租约。恢复后继续消费；不回退数据库迁移。记录实际云交付、体验版和旧版验证的独立结果，按规则迁移 Spec。

## 审批及记录

**REVIEW-RUNNER-SAME-SERVICE-SPEC-01** 与 **ARCH-20261116-SAME-SERVICE-REVIEW-01** 获批，包含实例缩到 0 时延到下次唤醒的行为。立项核对时生产仍由 042 承载，题库开关关闭。

本地实现和独立 R3 复评通过。备题收到 Ark 429 后暂停该实例的备题领取。停机信号即取消在途备题，等待已开始的数据库事务结束。隔离 MySQL 竞争领取与迟到写回、同规格容器重启、冻结客户端回放通过。真实云启用独立验收。[验证记录](../evidence/EVD-20261116-SAME-SERVICE-REVIEW-RUNNER.md)

后端版本 043 于 2026-11-16 在同一服务达到 `normal`，0% 正式流量。镜像上传解压路径与冻结包 200/200 一致。043 与 042 的运行环境和资源配置一致，题库开关仍关闭。按 GOV-002 归档开发 `DONE`，恢复条件为管理员配置启用的零流量测试候选并限定专用验证范围，随后验证微信链路、实际缩零恢复和资源，再进入切流门禁。[灰度回执](../evidence/same-service-review-20261116/gray-release-verified.json)
