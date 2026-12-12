---
id: REG-20261212-NAV-LEARNING-ENTRY
type: regression
created: "2026-12-12"
updated: "2026-12-12"
status: active
kind: behavior
owner: FEAT-001
issue: docs/quality/issues/ISS-20261212-NAV-LEARNING-ENTRY.md
bad_revision: specs/evidence/ai-mistake-check-20261212/review-snapshot-01.json
fixed_revision: specs/evidence/ai-mistake-check-20261212/review-snapshot-02.json
test_path: tests/frontend/navigation-6b.test.js
command: "node --test tests/frontend/navigation-6b.test.js tests/frontend/ai-mistake-check.test.js"
red_evidence: specs/evidence/ai-mistake-check-20261212/nav-return-red.log
green_evidence: specs/evidence/ai-mistake-check-20261212/webfinal.log
reviewer_fixture: "N/A: behavior only"
reviewer_evidence: "N/A: behavior only"
quarantine_reason: N/A
quarantine_until: N/A
retirement_reason: N/A
---

# NAV-R1 · 今日和报表发起学习时仍停在错题表单

在错题模式下消费新学习意图。核对确认和取消、未提交草稿、收据、忙态、角色切换、迟到结果及直接重选 Tab。开发者工具另走错题集添加和今日新建的往返。
