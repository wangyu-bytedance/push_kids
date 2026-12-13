# V · R3 设计前提复核

2026-12-13 · DRAFT · V-R2-01 · 仅正文读。保全 [R2](../learning-content-read-01-r2/DRAFT-CONTENT-READ-01-R2-FINAL.sha256) 和原 [R1](../learning-history-actions-01/DRAFT-LEARNING-HISTORY-ACTIONS-01.sha256)。按开发协议 §8，归类为 Spec 缺陷。以下为现场代码核读，没有执行新 HTTP 或越权实验。

共同前提是“已找到有权读的正式发生及其某条支持，就能信任这条边填的正文键”。实际两个外键分别只证同 S 下存在，不能证明二者成对。R1 选首行，R2 改为精确定位，但来源页发给客户端的 E 和 C、再读时取到的 E 和 C 都来自同一行。即使只错一列也能复现同一错误判断。

| 状态与主体 | 权威路径与写者 | 否证或限制 |
|---|---|---|
| 原始目标 | 03 knowledge/education_targets.py:166–235 stage_target 校验后在一个事务写目标、严格提案、支持。02 knowledge/ordered_collections.py:92–134 以全新 C 存不可变版本及各片 | EducationTarget.content_id 与 proposal.content_id 可交叉验证。TargetProposal.revision 是输入版，EducationTarget.proposal_revision 是提案版，均非正文版。正文版要按原 C 核 ContentRevision 与实际片，不能猜 1 |
| 当前编辑 | 04 learning/edit_drafts.py:272–337 仅单成员覆盖。每次从上次正文版加一生成新 C，未改 03 原目标。education_service.py:1405–1429,1495–1555 更新摘要和单一 patch，排除再恢复可保留旧 patch | patch 含原正文字段值与编辑目标信息，不存新 C，需 accepted summary 指定 C 并与 consumed patch 的编辑内容逐项相符。patch.expected_draft_revision 可能早于最后一次可逆操作前的版本 |
| 正式采纳 | 04 education_service.py:1767–1797,2015–2027 用唯一成员重放 edit 后同事务转 accepted 和 consumed。save_results.py:352–377 逐成员将当时 member.target.content_id 写入各支持 | _detail:528–576 只投首成员，不能拿它替代其余成员。commit payload_digest 仅含段、actor、语义键，不承诺每条 C。list_occurrence 写者只取已核教材词条，编辑不产生教材列表授权 |
| 只读 | viewer / editor / manager 均只能凭当前可见关系。04 occurrence_sources:1203–1340 先核发生，再查 03 和 01。03 read_occurrence_support:675–731 当前七元组无 C 或提案版 | 同 S 废弃编辑 Cx 替换 E.content_id，成员、支持、题序、提案都未变，旧检查无法检测。现有 03 单测 test_education_textbook_resolution.py:777–815 限一条 SQL、禁止取整份 proposal/resolution，原函数保持 |

**责任重分配**。先由 03 给出与每个支持独立对应的已核原目标事实，02 证正文身份及版，04 以真实采纳状态决定原稿或唯一编辑。E.content_id 仅是最后需比对的值。01 核原题，10 负责请求快照。无能力证明的行不能签发键或正文。仅凭摘要、只比哈希、给首成员放行、全表补查和新增写锁均不解决上述问题。

**可证伪试验**。保持同一 S、家庭成员、发生、知识、输入、支持与全部 FK 有效，仅将第二成员的 C 改成第一成员 C、同孩另一份同版同字稿或未采纳编辑 C。再交换两个成员 C。四类必须在签发页和定向/裸读同时拒。回滚错挂后两份原文各按自己的边通过。单成员二次编辑并排除恢复后采纳，仅最后采纳 C 通过正式见证。分别篡改 accepted summary、consumed patch、版次、末片，验证拒绝。没有持久逐操作独立签名，若多表连同权威原件被一致改写，旧数据不能证明曾经的写入历史。已知原件丢失或冲突时拒绝，禁止凭“长得一样”补造旧绑定。
