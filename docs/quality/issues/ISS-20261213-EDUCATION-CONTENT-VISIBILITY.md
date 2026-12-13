---
id: "ISS-20261213-EDUCATION-CONTENT-VISIBILITY"
type: issue
created: "2026-12-13"
updated: "2026-12-13"
status: open
source: ai-review
owner: EDU-00 / EDU-02 / EDU-03 / EDU-04 / EDU-07 / EDU-10
severity: BLOCKER
disposition: unresolved
observed_revision: "25412ff2 + EDU-02 08 and EDU-04 06/07"
source_evidence: "specs/evidence/education-20261212/EDU-02/EVD-02-CONTENT-READ-09.md"
regression_case: "docs/quality/regressions/REG-20261212-EDUCATION-CORE-BOUNDARIES.md (draft)"
closure_evidence: "PENDING"
observation_evidence: "本地 SQLite 和合成成员 HTTP 请求"
prevention_control: "PENDING: 逐片核当前成员与内容可读关系"
closure_reason: "PENDING"
---

# 成员降权后仍可读未确认的编辑内容

[第三轮设计复核](../../../specs/evidence/education-20261212/REVIEW-EDU-CONTENT-READ-DESIGN-R3.md)已核对逐来源正文归属方案。教育字词表仍缺原教材和分组依据，暂不允许按候选放行。实现、实库验证与独立实现审查均未完成。

[家庭协作规则](../../domain/features/FEAT-002-family-collaboration.md)限制只读成员读取编辑副本。[正文分片复现](../../../specs/evidence/education-20261212/EDU-02/EVD-02-CONTENT-READ-09.md)显示成员降权后持旧 ID、覆盖前后两个 ID 以及仅确认新版后再取旧 ID，四例均返回 200 和编辑正文。资源同户同孩子不能证明此副本可见。证据来自隔离测试，未确认线上泄露。

[04 的局部修复](../../../specs/evidence/education-20261212/EDU-04/EVD-07.md)覆盖预览、草稿、详情和子页，13 项定向通过。独立正文请求仍受阻。需在同一读取快照核当前角色及真实可读关系，覆盖降权、替换、丢弃、归档、删除、换孩子、续页及失效游标。保留编辑成员读取最新共享稿、合法原稿与正式历史，特别是[同一正文同时有正式与未决引用](../../../specs/evidence/education-20261212/EDU-02/CONTENT-READ-SHARED-09.md)。不能通过隐藏 ID、猜版本或只看第一条失效引用裁决。客户端换角色时清理显示、编辑缓存与迟到回调。待具名设计、实施、独立验证和交付。
