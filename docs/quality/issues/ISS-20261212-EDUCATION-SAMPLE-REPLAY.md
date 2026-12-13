---
id: "ISS-20261212-EDUCATION-SAMPLE-REPLAY"
type: issue
created: "2026-12-12"
updated: "2026-12-12"
status: open
source: ai-review
owner: EDU-02 / EDU-10
severity: MAJOR
disposition: unresolved
observed_revision: "25412ff2 + EDU-02 IMPLEMENTATION-02"
source_evidence: "specs/evidence/education-20261212/REVIEW-EDU-02-IMPLEMENTATION-R1.md"
regression_case: "docs/quality/regressions/REG-20261212-EDUCATION-CORE-BOUNDARIES.md (draft)"
closure_evidence: "PENDING"
observation_evidence: "隔离合成有序集服务；无生产取材入口"
prevention_control: "PENDING: 原成员/原内容关联与当前展示分离回归"
closure_reason: "PENDING"
---

# Education 有序集取材历史复用

EDU02-R1-05：原选中成员/内容仍有授权关联，新增同知识的合法发生却改变当前最小发生投影，使previous重放409。按原关联核验，不能用当前展示内容替代历史凭据。02保留修前快照，测试前后ID、原/新来源撤去、伪造/跨域、≤20项查询预算；10后续真实入口另验。

原已批03只有纯有界helper，没有持久请求命令/已批UI入口；sampleReviewList具体增量仍DRAFT，不借旧题单表扩写。修复helper不代表跨请求持久复用已交付。新候选自验后待独立R2，issue保持open，Specactive。
