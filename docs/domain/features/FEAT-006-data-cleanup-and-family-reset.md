# FEAT-006 — 家庭资料清理与重新开始

2026-12-12 · `FEAT-006-20261212-EDU-01` · [隔离联调](../../../specs/evidence/education-20261212/EDU-10/INTEGRATION-04.md)，仅本地。0036/0037 的 Education 输入、学习、错题、补录、知识及操作登记纳入原整档或整户删除事务。原申请和冻结范围保持有效，先清关系再清被引用对象。隔离双库已验证通知清理故障回滚、重试及其他档案保留。0035 不调用新表清理。下述单题媒体回收适用于原链路，Education 撤一次作答时保留仍由题源引用的页面。本轮未操作真实资料。

2026-12-12 · `FEAT-006-20261212-3456-01` · [本地后端证据](../../../specs/evidence/EVD-20261212-LEARNING-3456-01.md)，未交付。

0034 的草稿副本与保留请求随父提交外键级联清理。正式确认、取消、人工接管在原事务中处理副本与幂等记录，部分确认保留其余有效项。已验证单孩子删除不影响同家庭另一孩子、家庭删除无草稿或重试键残留。撤销错题关联不删除独立确认的学习。

2026-12-12 · `FEAT-006-20261212-MISTAKES-02` · 本地验证中，未上传。删除孩子或家庭时先清理[错题](FEAT-017-mistake-notebook.md)收据、作答、来源、知识关联和输入，再清理学习容器。单题删除只回收不再共用的原图，保留单独确认的学习。目录重建脚本遇到受保护错题输入停止。隔离测试通过，未操作真实数据。判题沿用同一输入生命周期。删除清除对应的题干、作答和判题依据，保留防复活标识。纠正与删除分开，家长纠正后可从回执补选。

2026-12-12 · `FEAT-006-STATE-20261212-INTAKE-01` · 本地 0032 增量将教材偏好、学习意图、分段决策、保存收据及考点证据纳入关联清理。删除流程先锁家庭和档案，在移除学习与进度前按归属清理家庭私有定义。其他孩子仍引用或尚有未终结意图时保守保留，整户删除清理该户私有目录，公共定义保留。未对真实数据执行清理。[删除回归](../../../specs/evidence/EVD-20261212-INTAKE-SCHEMA-01.md)

2026-12-07限定学习清理已生产执行：清除目标孩子旧学习、复习、提交、原始资料及精确学习媒体路径，重建126项；不删除孩子档案。保护摘要逐字段一致，其他家庭/孩子、成员、科目、活动、每日任务、旅行和成长相册保持。203条旧媒体路径经官方HEAD和精确前缀复列全部不存在（执行前188存在、15已不存在）。此维护不替代下述整个孩子/家庭删除worker的独立验收；遵循用户已备份且无需新备份的指令，实际隔离恢复仍NOT_RUN。[Spec02](../../../specs/completed/OPS-20261207-CLEAN-REBUILD-LEARNING-CATALOG.md) · [证据](../../../specs/evidence/EVD-20261207-CLEAN-REBUILD.md)

2026-11-16 随后端 042 交付的复习资料增量由知识、学习提交和档案外键级联清理要点、考点、建议题及相关题单选题。档案外键同时清理该档案的历史整理恢复日志。生产实际家庭清理路径待验。[获批 Spec](../../../specs/completed/FEAT-001-FEAT-014-KNOWLEDGE-EXAM-QUESTIONS.md)

随 0.1.19 开发上传的呈现修订 `FEAT-STATE-20261107-THEMES-03` 覆盖删除配置列表与内页确认的页头，危险确认、范围和冻结规则继续按本 Feature 定义执行。[当前 UI](../../design/frontend/ui/UI-016-data-cleanup.md)

2026-10-26开发归档：已交付037后端/0.1.16客户端所覆盖的需求按用户批准规则标记开发DONE，验收缺项独立保留；后续BUG-035和旅行导入精简尚未交付，继续active。当前归档和待验入口见[Spec状态清单](../../../specs/STATUS.md)，依据为[治理Spec](../../../specs/completed/GOV-002-CLOUD-DELIVERY-DEVELOPMENT-COMPLETION.md)。本轮不改产品合同、测试结论、设计或发布阶段。

2026-10-24运行证据revision LATEST-037-01：用户批准0022→0025维护窗口并确认备份/隔离恢复路径，代理未独立恢复；迁移完成，无降级/清库/合成业务写入，停用覆盖队列保留。获批CRUD readiness修复后037 normal/100%；实际CRUD默认结构检查及发布账号严格trigger检查分别PASS，不授予应用TRIGGER/admin，修复不重复DDL。真实删除/恢复与设备验收未执行，本轮读取smoke不关闭这些门禁。[本轮记录](../../deploy/releases/20261024-latest-backend-test-deployment.md)。

- 2026-10-20本地兼容：单条知识删除仍仅删除所选知识及既有规划关联，覆盖关系不会联动删除或恢复其他词条。承接FK删除时SET NULL，旧项保留永久superseded；覆盖后台任务随所属Knowledge级联清理。全局发现游标仅内部遍历控制元数据，无学习内容。见[原实施证据](../../quality/evidence/AUTO-SUPERSEDED-REVIEW-20261020.md)；该实现已由037交付，真实删除验收仍待补。


- Feature ID: `FEAT-006`
- Release gate policy: `SPEC-20261011-RISK-BASED-RELEASE-GATES-01` 已批准；只有经真实 MySQL 5.7 和旧/新版合同验证的纯增量、无既有数据改写迁移可免本次新增备份。数据回填、改写、删除、收缩或证据不足仍须备份；这不改变已发生的删除验收或既有备份保留事实。
- Status: `DEVELOPMENT_DONE / DEPLOYED / CLOUD_ACCEPTANCE_PENDING`
- Current-state revision: `FEAT-006-20261212-EDU-01`（本地），`FEAT-STATE-20261207-DATA-CLEANUP-CATALOG-02`（已交付）
- Owner: 产品负责人（用户）
- Last verified: 2026-12-07（限定学习清理/媒体及重建已验；整个孩子/家庭删除worker的独立验收仍待完成）
- Authoritative implementation: `apps/api/src/push_kids/data_management/`、各 domain 的 `purge_data` 合同、Alembic `20260906_0007_durable_data_deletion` + `20260907_0009_notification_deletion_scope`、`apps/miniprogram/pages/data-cleanup/`
- Applied change Specs: `SPEC-20260906-DATA-CLEANUP-01` + `BUG-SPEC-20260907-22`
- UI current state: `UI-010-family-access`、`UI-015-child-profile`、`UI-016-data-cleanup`

> 永久删除及无家庭重启流程已经实现并通过本地测试，通知数据集成修复已通过独立复核；生产 MySQL
> 最早于0009/015/0.1.4完成整个孩子/家庭删除范围交付，后续037/Schema0025、客户端0.1.16为历史阶段。当前048/Schema0031，限定学习清理及学习媒体删除已验证；整个孩子/家庭删除worker与成长相册媒体清理、真机证据仍未完成，不能将本Feature整体标为生产验收通过。

## Purpose and scope

家庭管理员可以永久删除一个孩子的全部资料，或在自己是唯一有效成员时删除整个家庭；清理失败可观察、可重试，不会把部分清理报告为成功。归档仍是可恢复的日常路径，永久删除是独立且不可恢复的数据权利路径。删除家庭后 actor 回到“创建家庭 / 申请加入家庭”的无家庭入口。

## Current behavior

- 2026-10-18本地owned-data增量revision `FEAT-STATE-20261018-FOOTPRINTS-PURGE-01`：删除编排先调用FootprintMediaCleanup按100条窗口清私有原件/展示图/缩略图及云预分配路径，再在既有事务调用FootprintsService.purge_data。孩子删除清照片/到访/批次/scope，保留家庭偏好和其他孩子；家庭删除连成员AI偏好一并清理。与worker共享家庭/孩子冻结合同，迟到任务不复活确认/删除状态。[足迹证据](../../quality/evidence/CHILD-FOOTPRINTS-IMPLEMENTATION-20261018.md)覆盖SQLite真实编排及兄弟档案保留；真实云对象/MySQL删除待验；对应实现已包含在后续037中。

- 本地新增daily_tasks owned-data清理合同：同一事务先清除任务完成事实，再清除任务配置，随后删除孩子。
  家庭清理覆盖所有孩子；孩子清理保留同家庭其他孩子任务。通过真实删除worker的SQLite测试，对应实现已包含在后续037中；
  关联 `specs/completed/FEAT-010-DAILY-TASKS.md` 和 `docs/quality/evidence/DAILY-TASKS-20261012.md`。
- 设置页以中性入口“删除配置”承载两条危险操作；最终确认明确显示影响并要求输入当前孩子称呼或家庭名。
- `POST /data-management/deletions/children/{child_id}` 与 `/family` 仅允许 verified active manager；家庭删除还要求只剩本人一名 active member。`Idempotency-Key` 支持安全重放，状态与 retry 通过 deletion-request API 查询。
- 请求接受时先把目标置为 deleting；新的孩子学习/科目/活动/日程等写入被拒绝，删除 worker 通过数据库租约执行媒体清理和跨领域数据库 purge。失败按有界策略重排，耗尽后为可人工重试的 `failed`。
- 数据库阶段在一个事务中调用各领域 owner 的 `purge_data`，随后删除 child，或删除 family member/family 并解绑 actor；任一 SQL 错误整体回滚，不能得到假的 `succeeded`。
- 通知域纳入 owned-data inventory：child-bearing delivery 使用 `notification_delivery_children` 表达完整归属。child 删除移除所有引用它的 delivery（多孩子摘要整条移除），保留家庭级偏好、授权与 receiver；family 删除清空 delivery/link/preference/subscription/destination。旧的无 scope 日程/复习 delivery 按隐私优先清理。
- 删除冻结与通知 planner/outbox/dispatch 使用数据库锁串行化；删除请求被接受后不会再为目标入队或调用发送渠道。
- 成功请求只保留 30 天最小墓碑，不保留原始目标 ID、确认名称、OpenID、通知正文或媒体路径；过期后可清理。
- child 删除成功后共享 child context 选择首个仍 active 的档案，或进入无档案空态；family 删除成功后清空本地选择并回到无家庭二选一入口。无家庭时深链到 child-edit 不会先发 `/children` 请求。

## State and contracts

```text
target: active | archived --accept--> deleting --worker succeeds--> physically absent

deletion request:
queued --lease--> running --success--> succeeded --30d--> pruned
                    | failure/restart
                    +--> queued(retry) --> failed --manual retry--> queued
```

- 同一 actor + idempotency key + 同一目标返回原请求；不同目标冲突。
- deleting 目标不允许新的业务写入；worker/retry 必须幂等。
- 媒体先清理、数据库后清理；若数据库阶段失败，已删除媒体不会复活，但请求不会报告成功，重试继续收敛。
- 删除后的业务数据不可恢复；代码回滚不得丢弃已经接受且尚未终态的请求。

## Data, permissions and architecture

- `data_management` 只拥有删除请求状态机、冻结与编排；learning/planning/activities/travel/media/children/families/notifications 各自拥有清理语义，避免 orchestration 直接写其他领域表。
- [FEAT-014 本地增量](FEAT-014-daily-review-worksheet.md) 在 Planning 删除前调用题单 owner 的家庭/档案清理接口，保留同家庭兄弟档案数据；生成任务回写重新验证删除冻结和有效计划。云端未启用。
- 所有查询和清理同时以 `family_id` 限定；客户端传入 ID、页面可见性或确认文本都不承担授权。
- notification delivery 的 child link 是 ownership 元数据，不从展示 payload 或孩子姓名反向解析。
- 原有删除链已验证到 `20260913_0014`；当前单一 Alembic head 以迁移目录和
  `Database.expected_cloud_revision` 为准。BUG-028 本地新增 `20261006_0015_analysis_stages`，
  `learning.purge_data` 调用 agent_processing checkpoint owner 清除目标家庭/孩子临时DTO，之后才删除
  job/submission；阶段保存与最终写回验证删除冻结。该实现已包含在后续037中，真实云端删除验收仍待补。
- 删除 Worker 在当前单实例 MySQL 5.7 拓扑中以有界、排序的普通 `FOR UPDATE` 事务领取一个请求；
  不使用 MySQL 8 才支持的 `SKIP LOCKED`。领取后的租约、重试、终态、审计与跨领域 purge 合同不变。

## Frontend UI mapping

- `UI-010`: 无家庭首屏仅有“创建家庭 / 申请加入家庭”；创建家庭不要求同时建孩子。
- `UI-016`: 删除配置 overview、孩子/家庭影响确认、处理中、失败/重试与完成状态。
- `UI-015`: 删除完成后通过共享 child context 清除 stale selection。
- Design revision: `DREV-20260906-DATA-01`；当前按 `GOV-SPEC-LOCAL-DESIGN-EVIDENCE-20260913-01` 使用仓库原生设计证据，公开发布前仍需完成设计验收与原生矩阵证据。

## Verification evidence（2026-09-07，本地）

- 通知删除专项：`PYTHONPATH=. uv run pytest tests/integration/test_data_deletion.py tests/integration/test_notification_channel.py tests/integration/test_notification_channel_lifecycle.py tests/integration/test_notification_migration.py -q` → 24 passed，包含 claim 后 purge 先提交的 child/family 确定性交错。
- 完整后端：264 passed, 2 skipped；完整前端：124 passed；ruff、format、mypy（79 files）、architecture、Mini Program lint/validator 均 PASS。
- fresh SQLite `upgrade head/current` PASS（`20260907_0009`）；生产 MySQL `upgrade/current/check` PASS，
  当前为 `20260907_0009 (head)` 且无待生成操作。
- 云托管灰度版本 `flask-ik19-015` 为 `normal`；小程序 `0.1.4` 已预览并上传。真实云端删除任务与
  两账号隔离验收仍待体验版执行。

## Known gaps

1. 生产 migration 已完成；恢复备份与 downgrade 未实操验证。
2. 真实云托管 worker、对象存储删除与两账号身份回归待体验验收。
3. `UI-016` 的仓库原生设计源文件/导出/审批清单验收、320/390/430 原生节点几何和 iOS/Android 真机证据仍是公开发布门禁。
4. 若微信发送事务先取得锁并完成远端调用，删除请求会等待其提交后才被接受；外部已接受消息不可撤回。

## Source index

- Design governance revision: `DOC-SPEC-20261013-02-01`；[门禁同步记录](../../../specs/completed/DOC-002-MARKDOWN-STATE-RECONCILIATION.md)，仅修订设计证据政策，不改变实现/发布状态。

- Applied Specs: `specs/completed/FEAT-006-DATA-CLEANUP-AND-FAMILY-RESET.md`、`specs/completed/BUG-016-NOTIFICATION-DELETION-INTEGRATION.md`
- Decisions: `docs/decisions/ADR-002-DURABLE-DATA-DELETION.md`
- Architecture/behavior: `docs/architecture/ARCHITECTURE.md`、`docs/domain/BEHAVIOR-CATALOG.md`
- Tests: `tests/integration/test_data_deletion.py`、`tests/integration/test_notification_channel.py`、`tests/integration/test_notification_migration.py`、`tests/frontend/data-cleanup.test.js`

## Change References

- 2026-09-19 — `BUG-024 / BUG-SPEC-20260919-MYSQL57-WORKER-01 /
  ARCH-20260919-MYSQL57-WORKER-01`：删除请求领取改为 MySQL 5.7 兼容的普通事务行锁；无 Schema 或
  删除语义变化。隔离 5.7 专项 4 passed，冻结容器 live/ready、非 root 与 SIGTERM 通过；云端发布状态
  见 release 021。
- 2026-09-06 — `SPEC-20260906-DATA-CLEANUP-01` / PR #6：实现 durable child/family deletion、无家庭重启流程与删除配置 UI。
- 2026-09-07 — `BUG-016 / BUG-SPEC-20260907-22 / d38065a / flask-ik19-015 / 小程序 0.1.4`：补齐通知 owned-data inventory、delivery-child ownership、legacy 隐私清理，以及删除冻结后的入队/发送并发边界；生产 migration 和开发版本发布完成，真实链路待体验验收。
