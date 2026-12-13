---
id: ISS-20261213-QUESTION-FIRST
type: issue
created: "2026-12-13"
updated: "2026-12-13"
status: resolved
source: ai-review
owner: FEAT-001
severity: MAJOR
disposition: confirmed
observed_revision: specs/evidence/question-first-01/snapshot-01.sha256
source_evidence: specs/evidence/question-first-01/REVIEW.md
regression_case: docs/quality/regressions/REG-20261213-QUESTION-FIRST.md
closure_evidence: specs/evidence/question-first-01/REVIEW.md
observation_evidence: "仅本地，未上线观察"
prevention_control: tests/integration/test_question_first.py
closure_reason: "两轮独立评审，首轮四项均已定向复验"
---

# 照片提取后保留独立目标和有效证据

第一轮只按短名和题型归组可能混合考点，课标泛化文字可能被接受为具体技能的依据，跨页服务错误会让完整页一起失败。QF-R1-01 至 03 在题组签名、候选接受条件、局部失败分类处修复。QF-R1-04 为行为表中照片例外的说明遗漏，已同步架构正文。详见[复验记录](../../../specs/evidence/question-first-01/REVIEW.md)。上线与长期观察未完成。
