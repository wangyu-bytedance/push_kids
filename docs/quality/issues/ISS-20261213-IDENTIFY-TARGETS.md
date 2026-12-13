---
id: ISS-20261213-IDENTIFY-TARGETS
type: issue
created: "2026-12-13"
updated: "2026-12-13"
status: resolved
source: ai-review
owner: FEAT-001
severity: MAJOR
disposition: confirmed
observed_revision: specs/evidence/identify-targets-04/snapshot-01.sha256
source_evidence: specs/evidence/identify-targets-04/REVIEW.md
regression_case: docs/quality/regressions/REG-20261213-IDENTIFY-TARGETS.md
closure_evidence: specs/evidence/identify-targets-04/EVD.md
observation_evidence: "本地合成回放，未发布"
prevention_control: tests/integration/test_question_first.py
closure_reason: "纠正范围内的错误候选名可由二次复核纠正，其他目标和题目依据仍受保护"
---

# 误分类的候选阻塞复核纠正

TARGETS-R1-01。旧校验把初读名称视作复核时的硬约束，误把拼音认读标成汉字拼写后，正确改名也会被拒绝。仅在服务端划定的纠正范围内允许二次复核重新判断标题。保留题目覆盖、证据归属、科目和身份校验。低置信度题目不强制归并，仍须核对明确的不同作品。

二轮复评确认单项已能纠正，多题误读仍可能因原候选冲突阻止合并。补丁改用受影响项的修正依据和二次原图复核，不再用旧目标拒绝纠正。如修正后的同一古诗词项仍引用不同篇名则不予合并。
