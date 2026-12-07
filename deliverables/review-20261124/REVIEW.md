# Push Kids 代码与文档深度审查

审查日期：2026-11-24。模式：只读，人工调用链分析与已完成的本地检查。**结论：需要修复；不能据当前检查结果给出全仓通过或发布通过结论。**

已记录 **5 项问题：2 项 P1、3 项 P2**。另有 1 项已执行的质量门禁失败。并发问题有明确源码路径及触发时序，但本轮没有完成真实 MySQL 并发复现。没有确认 P0，不代表所有未覆盖路径都不存在 P0。

## 1. 优先处理清单

| ID | 级别 | 问题 | 主要位置 |
|---|---|---|---|
| CORE-001 | P1 | 等待家庭锁后的写请求仍使用撤权前的成员权限 | `platform/context.py:116–135` |
| CORE-002 | P1 | 过期通知回收可能把已发送状态覆盖成待发送 | `notifications/service.py:511–530` |
| CORE-003 | P2 | 有两名管理员时可自移除，与当前文档及测试名称冲突 | `families/service.py:446–483` |
| CORE-004 | P2 | 孩子更新接口允许 `null` 进入非空字段，触发 500 | `children/service.py:223–230` |
| DOC-001 | P2 | README 以旧 local-only 题单说明概括当前功能，遗漏新题库及同服务备题路径 | `README.md` 的“已实现”“本地启动” |

路径省略的后端前缀为 `apps/api/src/push_kids/`。严重度与“是否由未提交变更新增”分开：CORE-002/003/004 所在文件在初始工作区没有修改，属于存量问题。CORE-001 位于修改文件，但不能仅据文件状态断言此缺陷由本次改动引入。DOC-001 属于当前入口文档同步欠账。

## 2. 已确认的代码问题

### CORE-001 · P1 · 锁前权限快照在撤权后仍被使用

**证据。** `_member_context` 先普通查询有效 `WeChatActorBinding` 和 `FamilyMember`，随后才获取家庭行的 `FOR UPDATE` 锁。锁返回后仅检查原对象是否非空，并从原 `member.role` 构造 `RequestContext`。

```python
member = db.scalar(select(FamilyMember).where(...))
...
family_statement = family_statement.with_for_update()
family = db.scalar(family_statement)
...
role = cast(str, member.role)
```

**触发时序。**

1. 管理员事务 A 已持有家庭锁，降级或移除成员 B，但尚未提交。
2. B 的写请求普通查询仍读到旧成员及角色，然后阻塞于家庭锁。
3. A 提交后，B 获得家庭锁；其 ORM 对象仍是先前加载的有效成员及可写角色。
4. B 继续调用如孩子更新等只接收 `family_id` 的业务方法，在撤权提交后产生写入。

`FamilyService.update_member/remove_member` 的角色变化、解绑和提交路径见 `families/service.py:405–483`；孩子更新入口及写入见 `children/router.py`、`children/service.py:208–230`。题单/资料写入额外调用了 `require_current_family_editor`，这属于局部保护，不能证明所有通用写接口安全。

**建议。** 在一致的家庭锁序下，使用当前读重新验证绑定、归属、成员状态及角色；同时处理 ORM 缓存，避免只重复发出查询却继续消费旧属性。

**修复验收。** 两个真实 MySQL 5.7 事务分别覆盖“editor 降为 viewer”和“成员移除”，强制旧写请求在家庭锁处等待；撤权提交后该请求须拒绝且不产生业务行或审计副作用。正常授权写入仍应成功。

置信度：9/10。验证方式：静态调用链及事务交错；不是本轮已执行的并发复现。

### CORE-002 · P1 · 通知租约回收缺少当前状态条件

**证据。** `reclaim_expired` 普通查询 `sending` 且租约过期的行，随后直接修改 ORM 属性并提交。查询没有 `FOR UPDATE`，写入也没有比较原租约或 attempt 的条件。

```python
select(NotificationDelivery).where(
    NotificationDelivery.state == DeliveryState.sending.value,
    NotificationDelivery.lease_until < current,
)
...
row.state = DeliveryState.pending.value
db.commit()
```

发送流程会锁定 delivery，在外部发送成功后提交 `sent`。回收者可以在发送事务持锁期间读到旧 `sending`，其 UPDATE 等待发送事务提交后再执行，把最新 `sent` 覆盖成 `pending`；达到重试上限时则可能覆盖成 `failed`。这会破坏发送记录，在仍有授权额度时造成重复发送及额外消耗。

该窗口不是只能由无限挂起制造：领取批量为 50、整批租约为 120 秒，而每条发送超时为 5 秒，队尾的等待时间可能超过租约。相关代码见 `notifications/service.py:61–62,472–530,658–815`、`notifications/providers.py:110–139`。`NotificationDelivery` 未配置 ORM 乐观版本列。

现有 `test_abandoned_lease_is_reclaimed_instead_of_lost` 只串行设置过期状态后回收，未覆盖“回收读完、发送者先提交、回收者随后覆盖”的交错。

**建议。** 以当前状态和租约所有权做原子回收；发送回写携带 attempt/token。缩小领取批量或续租，保证排队等待时间也被覆盖。

**修复验收。** 双实例受控交错下，回收不能覆盖 `sent`，迟到发送者不能覆盖新持有者结果；队尾等待超过原租约时仍无重复投递。

置信度：9/10。验证方式：静态锁与写入路径；未调用真实微信发送接口。

### CORE-003 · P2 · 自移除保护仅在“最后一名管理员”时生效

**触发。** 家庭中有两名有效管理员，管理员调用 `DELETE /api/v1/families/current/members/{自己的 member_id}`。

`remove_member` 只验证调用者为 manager，以及目标是否为最后一名 manager。`requires_last_manager_protection` 仅在管理员数量不大于 1 时阻止删除；有两名管理员时会继续将自身状态设为 `removed`，并解除绑定。相邻 `update_member` 有自身目标检查，删除路径没有。

当前文档 `docs/domain/features/FEAT-002-family-collaboration.md:50` 明确写着“成员管理接口无条件拒绝自移除”。`tests/integration/test_family_onboarding.py:298` 的测试名称声称验证此合同，但实际只创建一名管理员，409 来自最后管理员保护，未验证无条件拒绝。

**建议。** 按现行合同显式检查目标是否为当前成员；补充两名管理员的自移除拒绝，以及移除其他成员的正例。若产品要支持退出家庭，应先明确该业务变更，不能只把文档改成现状来掩盖偏差。

置信度：10/10。静态分支闭环；未执行新增用例。

### CORE-004 · P2 · PATCH 中显式 `null` 引发数据库约束错误

**触发。** 有效编辑者更新活动孩子，提交 `{"name": null}` 或 `{"daily_budget_minutes": null}`。

`ChildUpdate` 把两个字段声明为可空；`model_dump(exclude_unset=True)` 保留显式 `null`。服务对 `name is None` 仅跳过名称检查，后续 `setattr` 仍赋值。`Child.name` 和 `daily_budget_minutes` 均为 `nullable=False`，因此 autoflush/commit 失败。应用已注册的 `AppError`/`ValueError` 处理器不能将此 `IntegrityError` 转换为正常的输入拒绝。

数据库回滚避免永久破坏；问题是通过请求 schema 的输入导致服务器错误，而非明确的 422。

**建议。** 区分缺省与显式 `null`，对不可清空字段拒绝 `null`；不要连带改变 `grade` 本来允许清空的语义。

**修复验收。** 两个字段显式 `null` 返回 422；省略字段保留原值；请求失败不改变记录。

证据：`children/schemas.py:20–25`、`children/service.py:212–230`、`persistence/models.py:337–341`、`bootstrap/app.py:321–334`。置信度：10/10，静态请求到持久层闭环。

## 3. 文档过期与冲突

### DOC-001 · P2 · README 落后于新题库交付和执行路径

README 将题单写为“已在本地实现”，本地启动只介绍 `PUSH_KIDS_REVIEW_WORKSHEETS_ENABLED`，并笼统声明“微信云托管尚无题单执行器，当前版本不能在云端开启题单”。

现行 `FEAT-014-CURRENT-20261116-06` 已明确：

- 新题库走 `PUSH_KIDS_REVIEW_MATERIALS_ENABLED`；
- 042 新题库后端已交付，但正式流量上的开关仍关闭；
- 043 为同服务备题的零流量灰度；
- 原 local-only 现场拟题是回退路径，后续另行清理；
- 云运行验证与正式启用尚未完成。

`bootstrap/app.py:85–98` 已将 `ReviewMaterialWorker.process_one` 接入云环境的 `AnalysisWorker`；2026-11-16 ADR 解释了生命周期与缩零恢复。

**需要修正的是 README 的范围和导航。** 旧开关仍被配置层禁止在云端开启，这一旧路径约束本身没有错；不能把文档同步解释为“生产可以立即打开开关”。

| 文档/合同 | 结论 | 处理方向 |
|---|---|---|
| README 的题单实现及启动说明 | stale / ambiguous | 区分新题库、旧回退路径及真实部署阶段 |
| FEAT-002 §自移除 | conflicting with code | 与 CORE-003 一并修复，并改进测试覆盖 |
| FEAT-014 当前状态、同服务备题 ADR、Spec 状态索引 | inspected claims aligned | 都区分代码交付、开关关闭、零流量与云验证；未从本地材料断言真实云当前状态 |
| 旧的 0.1.18–0.1.20 发布记录 | 历史记录 | 不因为更旧就判为过期；当前入口应清楚指向新版本 |
| 设计、真机、正式发布证据 | not verified in this pass | 静态检查通过不能替代原生、双账号、真实设备或云验证 |

尚未完整核验全仓 Markdown 的所有链接、命令、Spec 生命周期以及全部生成证据资产。未把这部分写成“无问题”。

## 4. 质量门禁及测试有效性

**Q-001：全仓 Ruff 检查实际失败。** `docs/design/frontend/prototypes/DREV-20261115-COMPETITION-LEARNING-01/render.py` 有 18 个 E501 和第 96 行一个 B023，格式检查也要求调整此文件。不是生产业务缺陷，但 `tools/release/backend.py` 的正式发布检查直接运行 `ruff check .` 和 `ruff format --check .`，故该快照无法通过这两项自动发布检查。

| 检查 | 实际结果 | 本次解释 |
|---|---|---|
| 前端 `npm test` | 424 passed / 0 failed | 不包含微信真机验收 |
| mypy | 183 个源文件检查成功 | 未注解函数体有默认未检查提示 |
| ESLint | 通过 | 静态规则 |
| 架构、设计证据、小程序结构、六主题检查 | 通过 | 不等于业务全链路通过 |
| Ruff 检查 / 格式 | 19 个诊断 / 1 文件需格式化 | 已复核原始日志 |
| 后端 unit/integration/contract | 无有效完整结论 | 输出错误汇总时因磁盘写满崩溃，退出码 1；不能区分先前各失败是否由代码导致 |
| MySQL 5.7 并发、迁移实测 | 未执行完成 | 本地 Docker socket 不可用 |
| 新增问题复现 / 修复验证 | 未执行 | 后续工作区执行权限受限，只继续静态分析 |

测试盲点应与修复一起处理：自移除测试的名称强于实际覆盖，租约恢复测试只覆盖串行崩溃恢复；不能用现有通过数排除这些缺陷。

## 5. 已查到的有效防护

以下为具体路径的静态观察，不是整模块验收：

- 新知识备题写回检查家庭/孩子/提交范围、知识是否仍有效、material revision、lease token 与截止时间，拒绝迟到结果。
- 新资料编辑以 revision 拒绝过期输入，变更后删除受影响题目，重置任务。
- 题单和题目页检查家庭、孩子、成员/角色、请求序号；题单页在上海跨日后失效。
- 题库浏览有分页上限，当日最多六题；历史轮换读取有知识点范围及 90 天/八次限制。
- 照片派生写入前重新检查 state/job_state/attempt；家长编辑有版本保护；模型发送前复核同意与成员状态。
- 发布前端冻结源码并复核 hash、版本基线，上传结果不确定时保留待核对收据；后端有同 Schema 门禁和包 manifest 检查。
- 学习确认入口按家庭、孩子、任务、提交的顺序锁定并刷新对象，正式确认状态及复习资料绑定在最终一次提交前完成；本次只检查入口与提交收尾，没有穷尽中间全部学科分支。

排除的一个疑点：后端测试在活动仓库运行，最初可能怀疑“测试代码与冻结包不一致”。继续读取 `tools/release/backend.py:40–48` 后确认 `verify_package` 同时比较冻结目录和当前 `ROOT` 的文件哈希，且在检查后和正式确认前再次调用，因此不把这一疑点列为缺陷。

## 6. 审查覆盖与限制

基准 commit：`760adeed5169c0ff53a8f145544c9de56499b497`。

初始快照包含已跟踪及未跟踪文件，清单 digest 为 `df0f3d56b646e87ef88b5ac036fd59fcd21e2c1fa8450a3dabd8f9aa34dbc3c0`。清单共 12,250 个文件，包含大量图片及历史证据；**不是人工逐行已审数量**。

交付前对报告引用的 43 份源码/文档重新计算 SHA-256，均与初始快照一致；详见 `evidence/source-manifest.json`。该数量表示引用证据文件数，部分仅核对相关函数，不能解释为 43 份文件的所有代码均已审查。

重点检查了请求鉴权、家庭/孩子、数据删除、照片 worker、通知投递、新题库与题单读写、相关小程序页面、发布入口和当前文档之间的关系。部分文件只阅读了直接相关函数。完整学习确认、全部规划分支、全部旧页面、真实 AI 内容质量以及所有历史迁移没有逐一穷尽。

两轮并行任务均被环境中断，独立跨组复核未成功完成；最终结论来自主审实际读取的源码及日志，未将子任务的“已启动”算作已审。磁盘写满后的后端测试不能沿用为基线通过。后续可用空间观察约为 6.9 GiB，不是当前磁盘持续健康保证。

本次不改业务代码、不改既有规范、不执行生产查询或部署。只新增审查交付文件。报告建议不代表问题已经修复或产品决策已经获批。

## 7. 建议的修复顺序

1. 先修复通用写入鉴权的锁与刷新顺序，以及通知租约回收的原子性；用 MySQL 5.7 实际双事务复现验证。
2. 补齐两名管理员自移除、PATCH 显式 `null` 的拒绝用例，修复对应实现。
3. 同步 README，修正原型脚本的 Ruff 门禁失败。
4. 在可执行环境恢复后重跑被中断的后端套件，并只对修复影响范围做新一轮独立审查；原生/云验收仍独立记录。

中间证据目录：`/tmp/push_kids_review_20261123/`。已确认问题以本报告和结构化清单为准；`REVIEW-INCOMPLETE.md` 是较早的中断检查点。
