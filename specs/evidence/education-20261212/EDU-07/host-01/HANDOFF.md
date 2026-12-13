# EDU-07 → 08 / 10 · UI05 正式交接与最小装配

**07 再交接**　[旧实现退出、净字节和定向回归](BYTES-01.md)。本轮旧实现 −2,399 B，接线 +1,833 B，净 −566 B。233 路径静态快照 c9f43028 共 1,499,053 B，余 947 B。records/index.js 52b072f9，index.json 422b192c，submission/confirm.json af753ba7。api.js e0536826 下定向回归 96/96 与新能力 34/34。组件已注册，尚未启用新学习提交或呈现。[接线证据](EVD-07-HOST-01.md)。

2026-12-12 · EDU-07-SPEC-02 · [UI05 正式交接](../../../UI05-EDUCATION-HANDOFF-20261212.md)。[59 项交接摘要](ui05.sha256)在只读核对时全匹配。[07 变更前摘要](before.sha256)包括两页配置、控制器、定向测试和 api.js。UI05 先前原生和 Review 仅属 UI05。前轮因 UI05 持有宿主而暂停的条件已解除，当前原生和重测试依然由 10 统一排期。

- 10 已确认 `api.education(childId, path, options = {})`。相对 /capabilities、/batches/{batch_id}、/batches/{batch_id}/receipts?revision=…&limit=50[&cursor=…]、/receipts/{operation_id} 等，以 method / data / idempotencyKey 传写入参数。10 负责双能力、edu.2 解析及 code/statusCode。后续图片复用 appendSubmissionMedia / 现有受控路径，未就绪的能力不开。具体命令、校验和作用域见[03 接口](../contract-03/EVD-07-03.md)。
- 07 不新增页面，不请求 app.json 注册。局部组件名 knowledge-content、question-source，对应 /components/knowledge-content/index 和 /components/question-source/index。records/index.json 供 08 的本批错题弹层消费，submission/confirm.json 供 07 学习核对消费。仍由 07 和 08 按[组件交接](../COMPONENTS-01.md)的 frame + bind:intent 处理各自事件。独立错题页归 08。07 不接管 mistake-detail.wxml。
- records 继续保留本批详情和确认学习互斥、背景屏蔽、Tab 隔离、同页返回、当前孩子和未提交草稿。普通录入保留点击时冻结今天和原键重试，只有 409 automatic_intake_disabled 的零接受证据解除 sent。不得把未知结果作为零接受。旧入口、旧草稿和手动填写仍可用。
- 未占用原生、未运行全量或包构建。10 统筹总包，07 不改计数、不压缩或清理无关代码。
