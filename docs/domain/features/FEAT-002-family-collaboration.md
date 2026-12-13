# FEAT-002 — 家庭协作与孩子授权

2026-12-12 · `FEAT-002-20261212-3456-01` · [本地后端证据](../../../specs/evidence/EVD-20261212-LEARNING-3456-01.md)，未交付。

授权规则要求同一家庭的管理者和编辑者共用同一提交的最新编辑副本，按提交、来源和草稿版本控制写入。只读成员不得读取编辑副本或发起确认。跨家庭不可见。模型执行前检查上传人授权，授权失效时按任务租约复核并取消。原错题回执的确认权限按服务端当前角色判定。

2026-12-13 · `FEAT-002-EDU-LOCAL-01` · Education 新协议默认关闭，未交付。[学习聚合和草稿](../../../specs/evidence/education-20261212/EDU-04/EVD-07.md)已在合成家庭中验证成员降权后拒绝编辑副本，保留正式历史。另一个[直接读取正文的入口](../../../specs/evidence/education-20261212/EDU-02/EVD-02-CONTENT-READ-09.md)仍可凭已知内容 ID 取得未确认或被替换的版本，隔离用例中四次均未拦截。此缺口阻断启用。正文可见性须逐次依据当前角色及实际可读关系判定，同一正文已有正式记录引用时仍应保留合法读取。跟踪见[问题记录](../../quality/issues/ISS-20261213-EDUCATION-CONTENT-VISIBILITY.md)。

随 0.1.19 开发上传的呈现修订 `FEAT-STATE-20261107-THEMES-03` 覆盖创建、加入与审批页头，授权和家庭范围继续按本 Feature 定义执行。[当前 UI](../../design/frontend/ui/UI-010-family-access.md)

- 2026-10-24本地年级确认增量：沿用bound家庭及manager/editor权限，每孩子学年确认全家共享，viewer无可操作候选。App前台/后台会话与bootstrap接线在身份变化时失效旧窗口和迟到响应，人工确认/归档清理缓存并失效旧在途候选，恢复后安全刷新。家庭关系、成员角色和邀请流程不变；[FEAT-013](FEAT-013-annual-grade-promotion.md)拥有业务规则，[本轮证据](../../quality/evidence/ANNUAL-GRADE-IMPLEMENTATION-20261024.md)记录真API双家长权限/隔离、前端竞态自动化及独立评审PASS；真机双账号未验收；对应实现现已随037/0.1.16交付，未体验/审核/正式发布。

- Feature ID: `FEAT-002`
- Release gate policy: `SPEC-20261011-RISK-BASED-RELEASE-GATES-01` 已批准；身份、账号绑定、家庭成员/角色/邀请、租户权限或图片归属发生变化时，双账号隔离与 owner 验收仍是当次发布阻断项。其他发布不重复执行，但不能把未执行记为 `PASS`；本 Feature 未完成的角色生命周期验收状态不变。
- Status: `APPROVED_SCOPE_DELIVERED / VERIFICATION_PENDING / MULTI_FAMILY_CANCELLED`
- Current-state revision: `FEAT-STATE-20261124-FAMILY-WRITE-AUTH-01`（048 交付，双家庭验收待补）
- Owner: 产品负责人（用户）
- Last verified: 2026-11-24（本地写权限和自移除回归。[验证证据](../../../specs/evidence/EVD-20261124-CORE-REVIEW-IMPLEMENTATION.md)）
- Authoritative implementation: `apps/api/src/push_kids/families/`, family persistence models,
  `apps/miniprogram/pages/family-*`
- Applied Specs: `specs/completed/FEAT-002-USER-FAMILY-BINDING.md` revision `SPEC-20260905-12`;
  `specs/completed/BUG-014-NEW-USER-FAMILY-ENTRY.md` revision `BUG-SPEC-20260906-18`;
  `specs/completed/BUG-015-SIX-DIGIT-FAMILY-INVITE-CODE.md` revision `BUG-SPEC-20260913-19`

> 本文只说明当前事实与已批准边界。家庭创建、邀请、申请、审批和成员角色已经在工作区实现并
> 完成本地SQLite/MySQL验证，当前已随037/0.1.16交付；已批准Spec开发完成，完整角色/设备验收待补。
> 多家庭访问与切换提案已于2026-11-05由用户明确取消，见[取消归档](../../../specs/rejected/FEAT-002-MULTI-FAMILY-CHILD-TENANT-ISOLATION.md)。当前仍为每个微信账号一个 active family，家庭内支持多孩子，服务端家庭/孩子隔离继续有效；该取消范围不再作为待发布能力。其他既有验收缺项与独立归属需求保持各自状态。

## Purpose and scope

目标能力是让一个家庭中的父亲、母亲和长辈共同关注同一孩子，通过创建者分享、申请人提交、
孩子 manager 审批建立关系，并让学习、活动和日程显示真实操作者与监督者。

## Current user/system behavior

本地视觉增量 `FEAT-VISUAL-20261021-HERO-ARC-01`：家庭邀请卡随共享样式删除细弧线，权限与邀请行为不变。
[Spec01](../../../specs/completed/BUG-030-HERO-BACKGROUND-ARC.md) / DREV-20261021-HERO-ARC-REMOVAL-01已批准；
验收范围见[质量证据](../../quality/evidence/HERO-ARC-REMOVAL-20261021.md)，对应样式已随0.1.16开发上传，完整验收仍待补。

- 2026-10-18本地集成，增量revision `FEAT-STATE-20261018-FOOTPRINTS-SCOPE-01`：FEAT-012所有API沿用可信成员/家庭边界，viewer仅可读，AI同意按family/member存储，上传票据绑定原上传者。新增公开scope锁/后台eligibility合同供足迹worker调用，不改角色定义；本地验证见[足迹证据](../../quality/evidence/CHILD-FOOTPRINTS-IMPLEMENTATION-20261018.md)，真实双账号/私有云媒体验收待补，未发布。

- 新 actor 通过 `/api/v1/me` 得到 `unbound`，可原子创建家庭与 manager membership；首个孩子档案
  可以同批创建，也可以留空之后再建（FEAT-005）。或凭短时邀请提交待审批申请。
- 普通小程序启动先进入 `family-onboarding` 启动门并只依据 `/me.state` 分流：`unbound` 显示创建家庭/
  申请加入，`pending` 显示等待确认，`bound` 进入今日，查询失败停留在可重试错误态。邀请分享仍直达
  `family-join`；已绑定但零孩子的家庭仍进入业务区空态，不会被误判为未绑定。
- 云环境拒绝客户端家庭标识，并从可信微信 actor 解析 active membership；本地家庭流程可用
  `X-Debug-Actor`，旧的 `X-Family-ID` 仅保留给非家庭流程兼容测试。
- 修复后的已绑定写请求先锁住 active 家庭，再核验同一 actor 绑定和成员的当前角色。成员降级或移除先提交时，请求按变更后的权限处理；active viewer 可继续修改本人的通知设置。
- active member 角色为 manager/editor/viewer；被移除成员保留历史记录，但 active 唯一投影被释放，
  因而可以再次加入原家庭或创建新家庭。
- 创建家庭、邀请、申请、审批和拒绝具有服务端幂等语义；小程序在失败重试时复用同一幂等键。
- manager 创建邀请时同时获得可见的六位纯数字“家庭邀请码”和微信分享路径；申请人可以手输六位码，
  也可以继续通过原有长 token 分享路径完成最小预览与申请。六位码查询按可信 actor 执行更严格限流。
- `/api/v1/me` 与邀请预览的 `child_names` 只列在用学习档案，已归档档案不会出现在受邀家人面前（FEAT-005）。
- 邀请是单次批准凭据：首个批准将邀请置为 exhausted，并使同邀请的其他 pending 申请失效；撤销邀请也同步释放 pending actor。
- 成员管理接口拒绝自移除并返回 409，即使家庭还有其他管理员；客户端本人详情不提供移除或角色修改。有效邀请列表不返回 token
  或邀请码。申请提交后另行生成六位纯数字“申请核验码”，只供申请双方核对，不作为加入凭证。
- 当前学习/活动记录没有可信的上传人、监督人、确认人和编辑版本归属。
- FEAT-001云身份链路的既有双actor、owner/metaid与公网拒绝证据保留原范围；FEAT-002相关迁移已随后续版本交付。
  完整角色生命周期与共享多实例限流验收尚未完成，公开发布仍被阻断。

## Current behavior matrix

| Capability | Current status | Evidence |
|---|---|---|
| create child in local workspace | available in FEAT-001 | children API + Mini Program settings |
| controlled cloud actor binding | implemented locally | `platform/context.py` + active membership；037已交付，完整业务验收待补 |
| verified collaboration identity/roles | implemented locally | family models/service + role integration tests |
| family member list | implemented locally | members API + Mini Program page |
| six-digit code/share/apply/approve | implemented locally | dual-credential invite/request APIs + Mini Program pages |
| manager/editor/viewer enforcement | implemented locally | server boundary role checks |
| actor/supervisor attribution | not implemented | current persistence schema |
| child profile archive/restore audit | implemented locally | `FamilyAuditEvent` `child.archived`/`child.restored`（FEAT-005，云身份路径） |

## Current state machine

Implemented locally as invite `active → exhausted/expired/revoked`, request
`pending → approved/rejected/cancelled/expired`, and member `active → removed`. Removed memberships retain history;
only the nullable active actor projection is unique.

## Current contracts

`SPEC-20260905-12` defines the collaboration API/UI contract delivered with 037/0.1.16. The current authorization
and self-removal repairs in [the 2026-11-24 Spec](../../../specs/completed/BUG-20261124-CORE-REVIEW-REMEDIATION.md) are deployed to backend 048.

## Data and permissions

The local target schema contains families, members, invites, join requests and audit events. A nullable unique
`active_actor_binding_id` enforces one active family without preventing removed actors from rejoining. Active
six-digit invite codes use a nullable unique HMAC digest plus a deterministic nonce; neither invite codes nor share
tokens are stored in plaintext. The collaboration migrations were delivered in earlier releases. The authorization
and self-removal repairs use the existing schema.

## Architecture mapping

- Current runtime adapters: FastAPI + MySQL/private cloud media for cloud staging, SQLite/local media for dev/test;
  one in-process Worker instance.
- Implemented module: `families` plus a narrow evolution of the existing cloud actor context. The first release keeps
  one active family per actor and family-wide roles; multi-family access is cancelled by the product owner on
  2026-11-05, while per-child grants remain explicitly deferred.
- Cloud deployment uses `ARCH-TARGET-20260903-06`, which superseded the original single-host SQLite production target.

## Frontend UI current-state mapping

- Existing `UI-001` contains only the FEAT-001 parent application.
- `UI-009` family/member and `UI-010` share/application/approval pages are implemented under the approved scoped
  `FIGMA-WAIVER-20260905-01`; three-viewport visual and real DevTools acceptance remain pending.
- `UI-010` 也是普通启动的家庭状态门；`BUG-SPEC-20260906-18` 仅修正入口编排和错误状态，不改变
  已批准 WXML/WXSS，并使用 `FIGMA-WAIVER-BUG014-20260906-01`。

## Current quality and operations

- SQLite integration, frontend idempotency, clean MySQL migration, concurrent approval, and removed-member rejoin
  tests pass locally. The broader MySQL worker suite currently has an unrelated analyzing-state timeout under review.
- Invite preview has trusted-actor in-process rate limiting and 429 tests. The base real-AppID two-actor
  actor/owner/metaid/public-ingress staging gate passed on 2026-09-06; remaining FEAT-002 evidence includes the
  collaboration lifecycle, shared multi-instance limiting, and three-viewport UI.
- BUG-014 启动生命周期回归（10 passed）、完整前端测试（107 passed）、Mini Program lint/validator、
  架构检查及家庭 onboarding integration tests（6 passed）已在本地通过；WeChat DevTools/真机普通启动与
  邀请启动 smoke 尚未执行。
- BUG-015 的六位家庭邀请码创建、幂等重放、手输预览/申请、旧分享 token 兼容、数字申请核验码、
  单次批准、摘要释放、输入边界和独立限流已通过 SQLite 集成测试；小程序入口与术语回归已通过 Node。
  新迁移从空 SQLite 升级至 `20260913_0014` 成功；真实 MySQL 5.7、原生三视口和双账号仍待发布前验证。
- Public production remains blocked by `ARC-011`.

## Limitations

- 成员微信头像/昵称不是当前关键范围；产品负责人于 2026-09-11 将其降为低优先级后续任务。当前成员页
  继续使用关系称谓和首字头像，不增加资料采集、数据库字段或头像对象存储。
- Base two-account gateway trust and media-owner evidence passed staging on 2026-09-06; FEAT-002 collaboration
  lifecycle evidence is still pending.
- Cloud delivery of the 2026-11-24 authorization repair and its real two-account write verification are pending.
- Invite-preview in-process limiting is implemented for controlled staging; shared multi-instance limiting is still required before public production.
- Session/account lifecycle and public-production privacy evidence remain incomplete.

## Source index

- Applied Spec: `specs/completed/FEAT-002-USER-FAMILY-BINDING.md`
- Cancelled extension: [多家庭访问与隔离](../../../specs/rejected/FEAT-002-MULTI-FAMILY-CHILD-TENANT-ISOLATION.md)；关联 ADR-003 为 REJECTED，未采用。
- Current architecture: `docs/architecture/ARCHITECTURE.md`
- Deployment runbook: `docs/DEPLOYMENT.md`
- Existing feature: `docs/domain/features/FEAT-001-push-kids-mvp.md`

## Change References

- 2026-11-05 — 用户“这个spec可以关闭了，不需要这个功能。”取消`SPEC-20260911-MULTI-FAMILY-06`整体提案，移入`specs/rejected/`；多家庭切换及附带退出/建档/数据库加固不再列为该任务待交付项。当前家庭协作、多孩子、角色与服务端隔离保持既有实现；无生产代码、数据或发布变化。

- 2026-09-13 — `BUG-SPEC-20260913-19 / DREV-20260913-FAMILY-INVITE-CODE-01`（BUG-015）：
  manager 创建邀请后可显示/复制六位家庭邀请码，申请人可手输该码预览并提交；微信分享长 token 保持兼容。
  申请产生后的六位数字统一命名为“申请核验码”。服务端只保存 active code HMAC 摘要，批准、撤销、
  到期时释放摘要，并对手输码使用每可信 actor 15 分钟 5 次的独立限流。实现与候选三视口设计证据已完成；
  云迁移/部署、原生三视口和双账号验收尚未执行。

- 2026-09-11 — 产品负责人确认成员微信头像/昵称不是关键 feature，降为低优先级后续任务；
  `SPEC-20260911-MULTI-FAMILY-06` 将该能力移出当前多家庭实现与发布门禁，现有关系称谓和首字头像保持不变。

- 2026-09-06 — 用户确认真实双账号 actor/owner 隔离、metaid 解码和公网拒绝 staging 测试通过。
  FEAT-002 的协作迁移、完整角色生命周期、共享限流和隐私/删除政策仍是独立未完成项。

- 2026-08-30 — Baseline created as `PLANNED`; no implementation or runtime verification exists yet.
- 2026-08-31 — Planned target revised by `SPEC-20260831-06` from unapproved CloudBase/MySQL to single-host SQLite + standard WeChat login; implementation remains absent.
- 2026-09-03 — FEAT-001 adopted WeChat Cloud Hosting actor binding and MySQL/cloud storage infrastructure;
  FEAT-002 collaboration behavior remains unimplemented and its old runtime target is superseded.
- 2026-09-05 — `SPEC-20260905-11` proposed the cloud-native replacement: gateway actor identity, managed MySQL,
  create/join/approve onboarding, one active family per actor, family-wide roles, and a controlled-test Figma waiver;
  exact approval and implementation remain pending.
- 2026-09-05 — The product owner approved revision 11. During implementation, gateway access-log analysis found
  that a backend URL containing an invite token could not be safely redacted by application code. Revision 12 moves
  backend token transport to JSON bodies without changing the approved user journey; implementation/deployment paused for approval.
- 2026-09-05 — Revision 12 was approved and implemented locally. Follow-up fixes replaced lifetime actor uniqueness
  with active-only membership uniqueness and made Mini Program retries reuse stable idempotency keys; cloud rollout
  remains blocked on rate limiting and the controlled MySQL migration window.
- 2026-09-05 — BUG-010 revision 10 added self-removal protection, single-use invite lifecycle, request-code verification,
  active invite management, cascading pending-request cleanup and the member-detail interaction locally. Cloud rollout and native visual evidence remain pending.
- 2026-09-06 — `SPEC-20260906-MULTI-CHILD-01`（FEAT-005）：创建家庭的 `child` 变为可选；`/me` 与邀请预览
  只列在用学习档案；归档/恢复孩子档案仅 manager 可执行，并在云身份路径写入 `FamilyAuditEvent`。
  角色仍是家庭级，按孩子授权仍是非目标。
- 2026-09-06 — `BUG-SPEC-20260906-18`（BUG-014）：普通启动改由既有 `family-onboarding` 先解析
  `/me` 状态，邀请入口保持直达；错误不再落入 unbound 选择态，bound 且零孩子仍进入今日。Node 生命周期
  回归、完整前端测试、lint、validator、架构检查和家庭 onboarding integration tests 在本地通过；原生
  DevTools/真机 smoke 待补。
