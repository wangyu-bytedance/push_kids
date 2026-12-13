# EDU-07 · UI05 交接、局部注册与只读接线 01

2026-12-12 · [EDU-07-SPEC-02](../../../../active/EDU-07-LEARNING-MINIPROGRAM-UI.md) · SHARED-UI-01 · EDU-CONTRACTS-03 · R2 · 本地 PARTIAL，收尾时静态总字节通过

## 范围与版本

- [UI05 正式交接](../../../UI05-EDUCATION-HANDOFF-20261212.md) fbfa32f1，[59 路径原始清单](../../../ui-interaction-05-code-paths.json) d1a8c57d。首次只读 Python 遍历 files 逐个 SHA-256 等值断言，[59/59 一致](ui05.sha256)，exit 0。再次核对 `shasum -a 256 -c specs/evidence/education-20261212/EDU-07/host-01/ui05.sha256` 时，[57/59，exit 1](ui05-after.log)，bootstrap/app.py 和 utils/api.js 已在交接后演进，未回拷。07 本轮修改的两份页面 JSON 不属于 59 项，另取[变更前快照](before.sha256)。
- 基线 25412ff2605562e52ea65b0aff6e299669c12f8b 加本地工作树。前轮[80 项快照](prior/SHA256SUMS) a67ceb30 的 Spec、定向测试、intake.education.js、组件交接分别保留在同目录 spec.txt、tests.txt、intake.education.txt、components.txt。其他文件按原路径复核。本轮[回归快照](inherited.sha256)、[首版守卫快照](green-guards.sha256)以及[总清单](../SHA256SUMS)包含新增未跟踪文件与实际版本。未改 Git index。
- [给 08 / 10 的最小接线说明](HANDOFF.md)。records/index.json 422b192c 和 submission/confirm.json af753ba7 局部注册 knowledge-content 与 question-source，保留原控件。无需 app.json 新页。两页尚未启用新学习界面。08 负责错题子文件，07 未接管 detail 或 learn 弹层。
- [intake.education.js](../../../../../apps/miniprogram/pages/submission/intake.education.js) 73754c9f 接入 10 的 utils/api.js，先后验证 5babc11c 和 e0536826。`openLearning(childId, batchId, current)` 仅在调用时 GET 03 能力及对应批次，返回批次、原版本取消参数生成方法和按需 page / receipt 读取。路径限制、游标转义、学习类型、作用域代次、末页、根引用、逐项返回和失权保护见[测试](../../../../../tests/frontend/education-learning.test.js) 126ffa73。终态和耗尽的取消版本仍可查看历史，禁止新取消。只读适配未从 UI05 现行提交入口调用。没有给旧请求补发新版命令、注册新路由或开启上传、执行、自动提交。
- 双能力和 edu.2 外层由 10 传输处理，学习视图核对自身所用字段。宿主最终还须提供经确认且不复用的 current 代次，检查完整业务响应、真实角色和快照，避免将原始 DTO 直接放入 setData。取消方法只给冻结参数，后续写入需要明确家长操作和幂等键。本次未验证完整 DTO 解码、服务端实链和权限事务。

## 同版定向证据

命令 `node --test --test-concurrency=1 tests/frontend/education-learning.test.js`，同名 .sha256 固定各次版本。仅本机合成 wx.request 替身，未发送任何请求。初次只读枚举 OpenAPI 结构时探针查询不存在的 ConfirmItem 触发 TypeError，随后按实际 Choice 和具名操作核对。该探针不计行为 Red。

| 证据 | 退出及结果 |
| --- | --- |
| [baseline](baseline.tap) | 0，28/28，旧组件和 03 逻辑。 |
| [red-local](red-local.tap)、[green-local](green-local.tap) | 1，两个宿主无组件声明。注册后 0，30/30。仅解析配置并挂合成观察器，未原生编译。 |
| [red-read](red-read.tap)、[green-read](green-read.tap) | 1，缺少按批只读接线。使用真实 10 传输模块后 0，32/32，含陈旧、禁用、错批、拒绝、游标和旧端隔离。 |
| [red-guards](red-guards.tap)、[green-guards](green-guards.tap) | 1，终态仍可构造取消且空页可继续。收紧后 0，34/34。 |
| [inherited](inherited.tap) | `node --test --test-concurrency=1 tests/frontend/automatic-intake.test.js tests/frontend/ai-mistake-check.test.js` 退出 0，31/31。当前本地旧入口的当天、跨日原键、409 automatic_intake_disabled 与普通冲突分流、未知结果、同页详情、互斥 sheet、Tab 隔离和原作答恢复。未重复使用 UI05 先前的原生、后端或 Review 结果。 |

`./node_modules/.bin/eslint apps/miniprogram/pages/submission/intake.education.js tests/frontend/education-learning.test.js` 和 `git diff --check -- apps/miniprogram/pages/{records/index,submission/confirm}.json` 分别退出 0。Node v22.22.0。会话配置 gpt-6.3-astra / high，未派子代理，速度、token 及可比收益 NOT_MEASURED。

## 资源与后续

随后主会话和 10 要求核实原控制器与投影的替换关系。详见[退出清单和最终复验](BYTES-01.md)。已删无消费者的方法和展示字段，复用既有单点/整组编辑与宿主保护逻辑。下列超限记录属于本轮前段，收尾静态检查已通过，剩余 947 B。

[仅本机逐文件 stat](sizes.json) 记录时点 239 个文件共 1,526,663 B，超过 1,500,000 B 上限 26,663 B。相对上轮合并快照，07 两份局部 JSON 共增加 258 B，读取和守卫增量 1,575 B，合计 1,833 B。其余 10,505 B 为并行路径。保留现有旧入口、兼容草稿和在用实现，未压代码、删无关资产或放宽阈值。10 协调功能替换与全包复测。

07-TP-01 到 04、06 PARTIAL。07-TP-05 包体由超限转为本地静态通过，原生与性能仍缺。受当前系统负载和协调排期限制，全量 npm/pytest、mypy、原生工具、打包、设备、六主题、两档原生、读屏、服务端实链、07-TP-07 和真实模型评测均 NOT_RUN。本轮未更改已批设计和导出，未调用模型、真实媒体或生产。不把静态声明、Node VM 或合成请求当作原生证据。

已核对 FEAT-001/014/016/017、Behavior Catalog、Architecture、UI-001/019、测试和发布现状。新增局部注册和按需只读传输没有改变既有家长入口、草稿、数据、排期或发布状态。未发现与当前行为正文冲突。已更新 07 Spec 和本域交接，10 待完整装配按实际差异合并共享当前事实。之后由主会话固定快照派独立 Review。未交付，Spec 保持 APPROVED / active。
