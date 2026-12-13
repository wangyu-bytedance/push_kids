# 正文授权独立设计复评 R3/3

2026-12-13，REQUEST_CHANGES。独立只读评审 content_visibility_review，主会话整理，按 REVIEW-20261028-01 核对基线 25412ff2605562e52ea65b0aff6e299669c12f8b 加 [V 第三版](EDU-00/learning-content-read-01-r3/CONTENT-READ-01-R3.md)。清单 de7cbc8c 4/4，输入首尾 95/96，只有 EDU-10 Spec 漂移。

[V-R2-01](REVIEW-EDU-CONTENT-READ-DESIGN-R2.md)已在设计中解决。逐支持边核目标原正文、单成员已采纳编辑复验与来源页首屏 7 次、续页 8 次查询的计算可行。未作实库性能验证。

**V-R3-01 MAJOR**。教育字词表分支要求验证教材、单元或主题。内部仅传正式发生、知识 ID 和正文 ID。若同一知识成员被错挂另一教材或单元，三项值不变。save_results.py 202–252 的写入依据还包括 MaterialBook、引文和单元或主题。ordered_collections.py 259 的分组包含完整书快照。直接调用 material_analysis/books.py 的 read_book 会增加第九次查询，并拒绝停用科目。

保留教育字词表分支关闭。已将下一步前提交 00，考虑传递精确列表和成员的分组依据，在原题来源读取中联原书快照并复核。补同知识换册、换组和停用历史正例。预算已用完，不自动开启第四轮。当前未实施、未发请求，不能解除[正文读取风险](../../../docs/quality/issues/ISS-20261213-EDUCATION-CONTENT-VISIBILITY.md)。
