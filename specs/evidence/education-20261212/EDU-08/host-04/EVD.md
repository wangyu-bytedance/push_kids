# EVD-EDU-08-HOST-04 · 错题集与本批已收录作答接线

2026-12-12 · [EDU-08-SPEC-02](../../../../active/EDU-08-MISTAKE-MINIPROGRAM-UI.md) · R2 · PARTIAL · 仅本地合成页面回归和静态检查。Education 服务开关默认关闭。没有把 UI05 原生、后端或独立评审记入本轮。

## 交接与版本

- spec_revision 为 EDU-08-SPEC-02、EDU-MP-ARCH-01、EDU-CONTRACTS-02 和获批 03 增量，SHARED-UI-01、DREV-20261212-EDU-MISTAKES-01、FDB-20261107-05、FEC-20261107-AGENT-DEVICE-MATRIX-03。审批依据见[前轮](../EVD-CANCEL-03.md)。设计源与导出不变。
- [UI05 正式交接](../../../UI05-EDUCATION-HANDOFF-20261212.md)与[清单](../../../ui-interaction-05-code-paths.json)在接线前逐项 SHA 复核 59/59。主会话确认同责任子文件 `records/mistake-detail.wxml` 由 UI05 从错题模板拆出，原 SHA-256 `778f6ccd37412eae296cc86c5251f0a7739d3cdd9a1c3bd586a8acc4a099712c`，08 以此为起点。旧页内卡片不作基准。07 持有主宿主和共享组件，10 持有全局传输及注册。
- subject_revision 为 [final.sha256](final.sha256) `105654259d49275f731f21c2ccdcc97ba7a9679dc406c6aaaeb008a9566445a7`，9 项源码与 1 项测试，[依赖快照](dependencies.sha256) 10 项。分支 codex/feat-001-kebiao-mcp，HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b`。本轮相对[交接前工作树](before.sha256)，不能用全仓 Git diff 归因。含未跟踪的错题 JS、共享事实模板、UI05 子模板、测试、Spec 和证据，完整索引见 [SHA256SUMS](../SHA256SUMS)。[上轮索引](prior/SHA256SUMS) 47 项核对一致，变化项存 prior/*.txt，其中 detail.observation.js 和 index.groups.js 按本轮差异还原后与上轮 SHA 逐字核同。
- Node v22.22.0、uv Python 3.12.11，macOS。会话注册 gpt-6.3-astra / high，无子代理，速度未另设，token 及收益 NOT_MEASURED。未操作共享 Git index。

## 可观察行为与接线

- 复用 10 的 `api.education(childId, path, {method,data,idempotencyKey})`，业务路径以 / 起。GET /capabilities 的 mistake 为真后启用新读。关闭或发现接口不存在时保留旧读，拒绝授权不转旧查询。已发出的新写不换协议重发。
- TP-03 列表按科目、已核知识点或未匹配、复习状态、发生日期 [from,to) 查询 /mistakes，上海日期结束日包含整日。知识分组以服务器 ID 和组内计数为准，时间模式按服务端顺序展示每行上海日期，接口无日期聚合时未自算当天总数。每次 20 行、窗口 100 行。下一页失败保留已有行，返回时重核快照，一致才保留当前窗口。未做每日分组计数与 DREV 全量视觉联验。
- TP-01/02 已收录详情使用同一 readSaved。旧 /mistakes/{id} 或其指定 attempt 保留题干、照片和历史字段。新 /mistakes/{id}/attempts/{attempt} 提供观察。按角色读取 fields/{role}，核对题、作答、作用域和角色，首错只取同题材料原过程。与原 UI05 详情弹层、独立详情、指定历史作答共用 detail.facts.wxml，空值与原答、批注、订正和参考分开。本批调用 /eligibility，科目、版本及知识点集合匹配才显示另行确认学习，确认默认关闭。详情、学习弹层互斥，背景和 Tab 隔离，关闭恢复本批。原当天录入、学习草稿保护与 409 automatic_intake_disabled 专属处理未接管。
- TP-04/05 独立详情订正、清标及撤回发送到指定作答 /actions。家长确认后传原版本、confirmed 和操作键，核对返回操作键、作答、版本、撤回与订正结果。回执异常不报成功，同一命令重试沿用操作键。订正保持独立的复习状态。只读、切人、旧请求、历史兼容、模糊项和补图均有定向反例。真实数据库并发、副作用、重放和学习状态由 05/10 联验。
- 10 尚未开放新批上传及识别。本批录入继续原路径，不根据 writable 推断新写可用。receipt、decision、cancelForView 只在独立夹具验证，未将旧批强转为新批。尚需新批逐题归科/回执/决定/取消、资格失效恢复及 07 ContentView / SourceRef 在真实授权题源下的组件联验。知识内容组件不能代替 FieldValue，旧照片 ID 不能充当新版题源。无新全局页面或导航注册。

## 命令与结果

以下从仓库根运行。测试仅合成数据，接口替身为 harness 的 utils/api 层，未据此声称真实网络通过。TAP 仅去除本地仓库前缀和行尾空白。

| 命令 | 实际结果 |
| --- | --- |
| `node --test --test-concurrency=1 tests/frontend/{mistake-notebook,ai-mistake-check,education-mistakes}.test.js` | [交接基线](baseline.tap) 39/39 退出 0。[列表与详情](first.tap) 42/42、[弹层](green-sheet.tap) 45/45、[动作合并](merge-actions.tap) 45/45、[共用读](merge-read.tap) 45/45、[返回窗口](green-return.tap) 48/48、[照片合并](merge-photo.tap) 48/48 均退出 0。补充测试首跑 [48 通过 3 取消](regression.tap) 退出 1，异步测试未等到第二次选图事件，修正夹具等待实际回调后[最终 51/51](regression-fixed.tap) 退出 0，0 跳过或取消。 |
| `node --test --test-concurrency=1 tests/frontend/education-mistakes.test.js` | [Red](red.tap) 18/21，[弹层 Red](red-sheet.tap) 23/24，[窗口和权限 Red](red-return.tap) 25/27，各退出 1。分别暴露服务端总数/作答入口未接、同页缺少角色和旧窗口丢失/只读写入口。以上最后一轮 51 项含本域 30 项。 |
| `./node_modules/.bin/eslint apps/miniprogram/pages/{mistakes/{index,index.groups,detail,detail.observation},records/mistakes}.js tests/frontend/education-mistakes.test.js`，`git diff --check -- apps/miniprogram/pages/{mistakes,records/mistakes.js,records/mistake-detail.wxml}` | 各退出 0。Git diff 仅覆盖已跟踪路径。 |
| `uv run python tools/validate_design_evidence.py --manifest docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/APPROVAL.md` 和 `uv run python tools/validate_design_evidence.py --check-current-policy` | 各退出 0。 |
| `node tools/check_themes.js --output=specs/evidence/education-20261212/EDU-08/host-04/themes.json`，`uv run python tools/validate_miniprogram.py` | 各退出 0。[六主题静态](themes.json)资源 141,499 B，[22 页源码](size.log) 1,499,053 B，余 947 B。当前共享树读数仅绑定检查时刻，10 仍需复核集成版。 |

## 去重与事实合并

[首版字节](first.bytes)与[合并后](final.bytes)同 9 文件从 64,109 B 降至 61,457 B，省 2,652 B。detail.js 减 1,366 B，records/mistakes.js 减 1,873 B，detail.observation.js 增 435 B，detail.wxml 增 51 B，index.js 增 52 B，index.groups.js 增 49 B。相对 UI05 + 08 前轮独立模块净增 8,313 B。未改资源、计数口径或压缩源码。

原 correctAttempt 与 markAttempt 的独立校验/确认/回执控制合并。showAttempt 复用 history 的并发保护。两个宿主都改用 readSaved 后删除重复读取。mCorrect 与 mDecide 合用决定处理，mSupplement 与 mChoose 合用裁剪、失效清理和新批重置。回调入口保留给现有绑定。旧列表、旧写、历史回看和手填仍有消费者，未整删。07/10 的并行变化独立计量。

[UI-019](../../../../../docs/design/frontend/ui/UI-019-mistake-notebook.md) 基线仍写列表/详情仅整理标记。协调方应限定为开关关闭或旧记录，补入上述已启用的合成页面事实，不能追认独立 3B 新设计。FEAT-017 与 BHV-048 的默认关闭、未交付与独立复习边界保持，需补录本次本地客户端范围。FEAT-001/016、UI-001、Architecture、部署手册及早前交接已核，无新增接口、迁移、权限或发布事实。仅改本域 Spec 和 EVD，当前事实正文按分工交协调方合并。

整仓回归、真实 HTTP/DB 联调、实际媒体/模型、66 图及三轮评测、TP-06/07 原生节点及截图、六主题原生、真机读屏、独立实现 Review 与交付均 NOT_RUN。10 对原生和重测试单独排期，主会话负责 R2 新上下文评审。未使用 UI05 的 708 组原生证据。Spec 仍 active / APPROVED，未提交或发布。
