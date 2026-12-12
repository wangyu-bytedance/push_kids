# Push Kids 发布手册

2026-12-12 · [DEPLOY-3456-0035](../../specs/evidence/EVD-20261212-LEARNING-3456-01.md)。以下 0032 和 0033 为先行版本。包含本次增量的服务须在备份、停写、兼容性和发布批准完成后依次迁移 0034（家长编辑副本）与 0035（家庭、学习记录、知识项复合索引），核对单 head、外键级联、唯一约束和查询计划，再启用兼容的 API 与 worker。先交付读写及版本保护，再开放相应客户端。不得由缺少版本保护的旧服务提交已有编辑的草稿。

`PUSH_KIDS_TEXTBOOK_CHAPTER_ENABLED` 与 `PUSH_KIDS_AI_KNOWLEDGE_SUPPLEMENT_ENABLED` 默认关闭。章节检索需已有 MCP 配置。开放前核对原自动录入权限、公开出站、来源使用条件、内容、独立评审与两端验收。回退先停新入口与新写、分别关闭两开关。保留授权读取、版本保护和已确认的学习与复习。0035 仅撤索引，0034 在草稿非空时拒绝降级。没有执行云端迁移、部署或上传。

2026-12-12 · `DEPLOY-20261212-MISTAKES-02` · 本地验证中，未上传。第 3 项 [0033 增量](../../specs/evidence/EVD-20261212-MISTAKE-NOTEBOOK-01.md)仅本地验证。包含本次错题代码的版本须在下述 0032 后执行 20261212_0033，核实旧行 intake_kind 为 learning、八张新表与单 head 后再启用兼容的 API 和 worker。禁止旧消费者领取错题任务。回退保留兼容读取和已保存事实，关闭新入口和新增任务，非空数据拒绝降级。未授权云操作。

[判题和 6B](../../specs/evidence/EVD-20261212-AI-MISTAKE-AND-NAV-01.md)仅本地。沿用 0033。先交付兼容 API 和 Worker，核对第 2、3、5 项及旧日程链接后再上传含 6B 的版本。PUSH_KIDS_MISTAKE_ASSISTED_ENABLED 在 API 和 Worker 进程默认关闭，须在匹配版本的独立评审、真实模型内容验收、权限、删除、并发和设备验证完成并获得发布授权后再启用。旧端仅使用旧模式。停用时停止新请求，取消未完成的核对任务，保留新端收据读取和家长纠正能力。不能把新来源回退显示为老师标记。

2026-12-12 · `DEPLOY-INTAKE-0032` · [第 1、2、4 项](../../specs/evidence/EVD-20261212-INTAKE-01.md)仅本地实现。未来发布按下文审批与备份流程停用旧写入方，包括旧 API、worker 和积压任务消费者。备好兼容新身份的应用和 worker，停写窗口内执行 `20261212_0032`。先核对旧行的 `legacy:<id>` 回填及非空，再由规范唯一键替换名称唯一键。校验旧记录数、进度、外键、触发器和两个检索索引，按待发布版本检查后续迁移及其独立批准。只恢复使用兼容写入路径的进程。`PUSH_KIDS_AUTOMATIC_INTAKE_ENABLED` 默认关闭，启用前须完成对应内容、权限、兼容与发布验收。回退保持兼容代码，关闭自动保存并保留新增事实，禁止恢复按名称写入的旧进程。未执行云端迁移、部署、上传、体验、送审或正式发布。

[今日追加Spec02](../../specs/completed/OPS-20261208-ADD-THREE-REVIEWS-TODAY.md) / ARCH02已生产交付：保留3complete、追加3pending，总6项/30分钟。Schema/触发器、干跑回滚、正式apply/新连接verified、already_applied及READ ONLY原服务3卡/14题通过；全量1492PASS、MySQL15PASS、独立第二轮APPROVE。无Schema/API/运行配置/后端部署/小程序上传，原平台阶段保持；HTTP/原生/真机未验。[交付记录](releases/20261208-add-three-today.md) · [EVD](../../specs/evidence/EVD-20261208-ADD-THREE-TODAY.md)。

历史[Spec01](../../specs/rejected/OPS-20261207-ADD-THREE-REVIEWS-TODAY.md)限定12月7日，只有本地实现及干跑回滚、零提交，日期过期由新批准Spec02替代，现CANCELLED/rejected。其当时3complete/15分钟采样及质量缺项保留，不代表当前计划；禁止复用旧封套。[历史证据](../../specs/evidence/EVD-20261207-ADD-THREE-TODAY.md)

自动化发布按 [AGENTS.md](../../AGENTS.md#release-workflow) 优先使用官方 API 或 SDK 提交、查状态并获取回执。接口不可用或权限不覆盖时使用官方 CLI，规定的人工操作进入控制台。发布校验、授权和取证按下文执行。

2026-12-07用户改为保留旧前端/旧接口：[Spec02](../../specs/completed/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS.md)撤回未发布的两材料GET及UI增量，原[候选](releases/20261207-reuse-review-details.md)已取消，不继续该候选的部署/0.1.24上传。客户端209文件匹配0.1.23上传清单；生产原查询服务只读核验124摘要/354考点/648题，无数据写入。本轮没有新的运行时交付增量，旧048发布单及历史超时记录保持，不作为此次核验的发布门禁或成功交付。[核验记录](releases/20261207-existing-review-paths.md)。实际体验/审核/正式版状态不由本次推进。

2026-12-07 19:08（上海时间）完成[逐条明细数据库独立复验](releases/20261207-catalog-review-details.md)：现存124材料（语文52/数学18/英语54）已为354考点/648题，118ready/6needs_confirmation。正式apply后新session、幂等already_applied及独立只读SQL完整后像一致，旧身份和日期/进度/反馈/计划等保护摘要一致。A01/B50不恢复。数据库内容切片已交付且归档DONE；后续未发布API/UI已按用户要求撤回，Spec02保留旧前端/旧接口并完成兼容核验。本轮无新runtime或客户端发布，Schema0031及微信开发/体验/审核/正式阶段未由本次改变。内容原资料缺口PARTIAL，HTTP/真机仍未验收。

16:21的[从今天开始](releases/20261207-review-start-today.md)和14:30的[清旧重建02](releases/20261207-clean-rebuild-learning-catalog.md)保留历史执行事实。当时126项/52语文19数学55英语、今日3项/15分钟/题单3题是当时采样，当前数量以上方复读为准；既有首检起点12月7日、30分钟预算和旧媒体删除事实保持。本次不重新采样微信页面，历史截图/真机和实际备份隔离恢复缺项不改标。[后端048](releases/20261207-core-and-catalog-backend.md)

2026-11-30 11:13（上海时间），[后端 045 灰度](releases/20261130-knowledge-generation-backend.md)达到 `normal`，覆盖知识生成及数学复习修订 KG-MATH-01/02。045 流量 0%，044 承载 100% 流量，复习题库开启。MySQL Schema 为 `20261115_0030`。045 定向业务检查和线上成功率待验。

2026-11-30 10:43（北京时间）[小程序 0.1.22 开发版已上传](releases/20261130-client-0.1.22-upload.md)，覆盖学习截图上传前裁剪。两档六主题共 120 组原生验证通过，候选直连 044 的七项只读检查均返回 200。体验版待管理员设置。

2026-11-30 11:02（北京时间）[小程序 0.1.23 开发版已上传](releases/20261130-client-0.1.23-upload.md)，覆盖裁剪按钮文字对齐。按用户批准，此次原生验收仅复测 390×844 原始风格的精确调整场景。体验版待设置。

2026-11-16 产品负责人确认 [0.1.21 已设为微信体验版](releases/20261116-client-0.1.21-upload.md)。生产后端 042 承载 100% 流量，MySQL Schema 为 `20261115_0030`。真实 AppID 七项读取通过，题库开关关闭。历史清单已回填并核对 45 批，共 264 个知识点。旧版 0.1.18～0.1.20 的既有页面逻辑通过双开关联调；微信审核与正式发布状态待核验。[版本并存验证](../../specs/evidence/client-0.1.21-upload/overlap-compatibility.json) · [发布和回填核验](../../specs/evidence/EVD-20261115-KNOWLEDGE-RELEASE-PREFLIGHT.md)

2026-11-08 [前端 0.1.20 开发版上传](releases/20261108-client-0.1.20-upload.md)覆盖 [DESIGN-005](../../specs/completed/DESIGN-005-CHILD-SWITCH-HEADER.md) 的标题行与背景增量。六主题三档共 270 组原生布局通过，真机和完整验收待补。

此前 [0.1.19](releases/20261108-client-0.1.19-upload.md) 覆盖 DESIGN-002、003 和 004。日常使用[前端上传入口](FRONTEND-RELEASE.md#3-预览与上传)和[后端灰度入口](BACKEND-RELEASE.md#1-发布原则)。

2026-11-06 [前次全栈交付](releases/20261106-fullstack-040-client-0.1.18.md)：040 normal/100%、Schema0027，客户端0.1.18官方上传1,200,417字节并bump；尚未设体验版、提审或正式发布。生产迁移/current/check/strict17触发器、投影对账、实际040CRUD/schema及微信七路GET全200。93组原生状态节点/PNG保持；320/390确认框CUA视觉和取消已补，430原证据保持。工作日两处实际HTTP保存/回填、摘要及来源跳转经原生AX观察PASS；合成SQLite及私有三文件配置例外独立记录，设备/可访问性仍NOT_RUN。获批fixed40 v2单轮40/40、三科各15/15；原37/40 FAIL和家长内容PENDING保持，线上生成成功率未测。11份对应Spec开发DONE归档，旧10/13候选OPS仍BLOCKED。备份保留列表受浏览器站点安全策略拦截，数量/清理NOT_RUN，需管理员核对。

本目录是 Push Kids 后续发布的执行入口。详细架构和平台约束仍以
[`docs/operations/WECHAT-CLOUD-HOSTING.md`](../operations/WECHAT-CLOUD-HOSTING.md) 为准；这里仅保留
每次发布都需要执行的顺序、门禁、人工操作和直达入口。

前端原生取证采用[当前视口矩阵](../design/frontend/FRONTEND-DESIGN.md#9-视口与适配)。真机设备选择与相册、相机、隐私授权及后台恢复门禁见[前端发布指引](FRONTEND-RELEASE.md#4-体验版人工门禁)。

当前System One是[Spec06辅助验收](../../specs/completed/BUG-036-SYSTEM-ONE-ACCEPTANCE.md)，已由040交付，默认开启；保留同一Pro生成后只加人工核对意见，所有草稿仍需家长确认。旧Spec05生成实验已退役；当前上线/内容/成功率分别记录，不把测试40/40当作线上结果。

## 固定发布模式

1. 先冻结发布范围，记录 Git commit、未提交差异、目标环境和发布版本；后端生成最小白名单发布目录
   和 SHA-256 manifest，禁止直接从活动仓库根目录上传。
2. 先执行自动检查；任何必需检查失败都停止发布，不得以“先上线再修复”替代。
3. 有数据库变更时，先完成兼容性审查和 Alembic migration，再发布兼容的新后端。只有未满足
   `BACKEND-RELEASE.md` §4.2 的纯增量兼容条件时，本次迁移前新增备份才是阻断门禁。
4. 后端先灰度并完成健康检查和业务 smoke；公网入口保持关闭。
5. 后端稳定后再上传小程序前端，先体验版真机验收，再提交微信审核。
6. 微信审核通过后由管理员人工发布正式版。
7. 保留上一不可变后端版本；按[数据库备份保留](#数据库备份保留)清理备份并记录结果。

## 数据库备份保留

每次发布后，完整列出数据库备份，按创建时间从新到旧保留最新3份；超过3份时，从最旧的开始
删除，直到剩3份。不足或等于3份时不删除。清理后重新核对数量，在发布记录中写明实际保留和
删除的备份及数量。

本规则由用户于2026-11-05确认，取代原成本审计草案中的保护集与观察窗口保留提案；
独立成本需求已[取消归档](../../specs/rejected/OPS-20261010-CLOUD-COST-RETENTION.md)。

## 发布状态记录的分类

2026-10-26开发归档口径：有匹配范围/源码的云端交付证据即可认定需求开发完成并将Spec置`DONE`归档；后端正常部署和小程序开发版成功上传分别作为对应端的交付阶段。验收缺项继续按实际结果独立记录，体验版/审核/正式发布仍保持原阶段，不因DONE自动推进。仅本地新增、preview、dry-run或失败版本不能据旧包归档；后续发布继续执行本手册门禁。依据为[用户批准的治理Spec](../../specs/completed/GOV-002-CLOUD-DELIVERY-DEVELOPMENT-COMPLETION.md)。

本目录记录每次发布实际到达的阶段和下一阶段需要复核的事项，不是代码问题或缺陷清单：

- “灰度不可变版本已创建、未全量切流”是后端发布范围事实；灰度发布本来就可以在该阶段结束。
- `NOT_RUN` 表示某项不在当次已执行证据内，供后续体验、提审或正式发布时复核；它本身不等于
  测试失败、代码缺陷或当前工作阻塞。
- `NOT_APPLICABLE` 表示按变更清单和 `SPEC-20261011-RISK-BASED-RELEASE-GATES-01` 判定门禁不触发；
  报告须写清不触发的范围与证据，不得把它记作测试 `PASS`。影响不明时按触发处理。
- “开发版本已上传、未设置体验版、未提交审核、未发布正式版”是微信平台版本状态，不应登记为
  issue 或 blocker。
- 只有当某次任务明确要求到达更后的发布阶段，或该阶段的必需检查实际失败时，才按相应发布门禁
  停止推进；这不改变历史发布记录的成功范围。

具体流程：

- [前端发布](FRONTEND-RELEASE.md)
- [后端与数据库发布](BACKEND-RELEASE.md)

工作日、归档和页脚增量已由[040/0.1.18](releases/20261106-fullstack-040-client-0.1.18.md)匹配交付并开发 DONE，原内容和设备验收缺项独立保留。039 不兼容 0027，恢复须用兼容 0027 的新代码、前向修复或受控备份恢复。

## 人工操作输出约定

自动化执行到必须由管理员完成的页面操作、扫码、验证码、隐私/法律声明、密钥配置或最终发布时，
立即停止在该门禁之前，并按下面格式直接输出：

```text
【需要人工操作】<操作标题>
原因：<为什么不能或不应自动完成>
操作入口：<可点击 URL>
导航路径：<控制台菜单路径>
需要填写/选择：
- <字段和值或判断标准>
完成标志：<页面上应出现的状态>
完成后回复：已完成 <操作标题>
```

约束：

- 不要求用户把密码、OpenID、数据库连接串、Ark Key、HMAC Key 或 COS 凭证发到聊天中。
- 表单涉及服务类目、隐私声明、备案、资质、发布范围等真实对外陈述时，只给建议和核对要求，
  由账号管理员确认并提交。
- “已上传”“体验版”“审核通过”“已发布”是不同状态，发布报告必须明确写出实际到达的状态。
- 不能操作某个受保护站点时，给出直达入口、菜单路径、字段建议和完成标志，不尝试绕过平台保护。

## 固定环境

| 项目 | 当前值 |
|---|---|
| 小程序 AppID | `wx5d2e0014690bf285` |
| 小程序源码 | `apps/miniprogram` |
| 云托管环境 | `prod-d2g14rwoycac6b45d` |
| 云托管服务 | `flask-ik19` |
| 容器端口 | `8000` |
| 云托管入口 | 实际保留 `MINIAPP + OA`；`PUBLIC`关闭，未扩大入口 |
| 数据库 | 微信云托管 MySQL / `push_kids` |

固定入口：

- [微信公众平台](https://mp.weixin.qq.com/)
- [微信云托管控制台](https://cloud.weixin.qq.com/)
- [微信开发者工具下载](https://developers.weixin.qq.com/miniprogram/dev/devtools/download.html)
- [微信云托管部署文档](https://developers.weixin.qq.com/miniprogram/dev/wxcloudservice/wxcloudrun/src/guide/service/online.html)
- [火山方舟控制台](https://console.volcengine.com/ark)
