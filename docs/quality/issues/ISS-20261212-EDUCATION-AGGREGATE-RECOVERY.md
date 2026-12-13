---
id: "ISS-20261212-EDUCATION-AGGREGATE-RECOVERY"
type: issue
created: "2026-12-12"
updated: "2026-12-12"
status: open
source: ai-review
owner: EDU-04 / EDU-02 / EDU-10
severity: MAJOR
disposition: unresolved
observed_revision: "25412ff2 + EDU-04 snapshot-04"
source_evidence: "specs/evidence/education-20261212/REVIEW-EDU-04-IMPLEMENTATION-R1.md"
regression_case: "docs/quality/regressions/REG-20261212-EDUCATION-CORE-BOUNDARIES.md (draft)"
closure_evidence: "PENDING"
observation_evidence: "隔离合成SQLite及两物理连接，无生产访问"
prevention_control: "PENDING: 真实私有身份复用、原根取消、归档既有工作证明和分页一致性回归"
closure_reason: "PENDING"
---

# Education 聚合复用与恢复

[独立R1](../../../specs/evidence/education-20261212/REVIEW-EDU-04-IMPLEMENTATION-R1.md)确认 EDU04-R1-02..05：真实第二批私有等价知识没有可复用菜单；取消中断批次后原操作根不可继续或取消；归档前普通学习草稿及其历史被active守卫挡住；SQLite并发拆分时返回旧摘要配新行。共享全目标缺片BLOCKER另见材料完整性issue，不重复计根因。

原snapshot-04的19项字节已保全。作者已开始修复，局部9项以及后续全目标15项通过属于候选证据，未完成独立复评，不能关闭。根取消只允许同主体已知操作行受限读取，另一父母冲突整体回滚，不因本issue扩权。归档例外仅原批准普通学习；02/04/10新具名证明协议仍待具体批准，禁止客户端布尔或任意submission旁路。分页修复须实际双连接复现，不能依赖普通session测试自证事务已开启。

恢复条件：固定04及01/02/03/10全依赖，逐项真Red/Green和回放零重复正式写，独立复评；双库/原生/真实评测/交付按适用范围保留实际结果。Spec保持active，未云交付，未发生真实资料外发或生产清理。
