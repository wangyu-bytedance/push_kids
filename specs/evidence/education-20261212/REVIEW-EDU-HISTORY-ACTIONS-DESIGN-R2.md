# 学习历史及动作权限独立设计复核 R2/3

2026-12-13，独立只读评审 history_actions_review，主会话整理。按 REVIEW-20261028-01 对基线 25412ff2605562e52ea65b0aff6e299669c12f8b 及[修订清单](EDU-00/learning-history-actions-01-r2/DRAFT-HISTORY-ACTIONS-01-R2.sha256) 886bbeeb 复核。四项清单全部相符，评审时输入 89/96，EDU-10 Spec、三份 Feature、BHV、UI-001 和数据库工厂已有变化。实施前须重新绑定。

## 设计结论

[第一轮](REVIEW-EDU-HISTORY-ACTIONS-DESIGN-R1.md)三项 MAJOR 已在设计层解决。无新增 BLOCKER 或 MAJOR。两项设计可独立呈审，仍为 DRAFT。

- HA-R1-01。[历史读取 H](EDU-00/learning-history-actions-01-r2/LEARNING-HISTORY-01-R2.md)仅给已采纳的文字引文或图像位置。移除整页媒体、下载、签名和正文入口。整页额外隐私暴露和撤权时点仍需另审。
- HA-R1-02。[逐项操作 A](EDU-00/learning-history-actions-01-r2/EDUCATION-ACTIONS-01-R2.md)按指定聚合判断占用，整批取消核全部相关未决行。超过有界读取范围关闭对应动作，写入仍需锁内复核。
- HA-R1-03。两个错题宿主各自核手填追加、按次操作与另行学习权限，覆盖直接事件处理和异步确认返回。整题权限另审。

## HA-R2-01 · MINOR

A §2 第 4 项和 A03 的并发前提需要更正。[confirm_learning](../../../apps/api/src/push_kids/learning/education_service.py#L1931) 实际在登记 pending 后、提交之前调用 bump_cancel。采用以下验收口径：同一批次快照下，X 被占用而 Y 可编辑。并发抢占须断言取消版本递增、重新读取，并在弹窗返回后复核原视图。保全送审原件，后续批准时明确此更正。

只做设计和代码静态核对。未运行双库竞态、原生或真实外联。正文可见性 V、归档协作、混合题及新增可见界面的 DREV/FEC 均独立处理。模型用量不可见，收益 NOT_MEASURED。
