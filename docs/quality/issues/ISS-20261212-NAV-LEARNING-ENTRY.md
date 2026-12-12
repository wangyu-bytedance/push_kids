---
id: ISS-20261212-NAV-LEARNING-ENTRY
type: issue
created: "2026-12-12"
updated: "2026-12-12"
status: resolved
source: ai-review
owner: FEAT-001
severity: MAJOR
disposition: confirmed
observed_revision: specs/evidence/ai-mistake-check-20261212/review-snapshot-01.json
source_evidence: specs/evidence/ai-mistake-check-20261212/REVIEW-01.md
regression_case: docs/quality/regressions/REG-20261212-NAV-LEARNING-ENTRY.md
closure_evidence: specs/evidence/EVD-20261212-AI-MISTAKE-AND-NAV-01.md
observation_evidence: "N/A: 本地合成场景，未发布"
prevention_control: tests/frontend/navigation-6b.test.js
closure_reason: "首轮复现后做行为回归，修复在本地通过，独立复评和交付见执行记录"
---

# NAV-R1 · 今日和报表发起学习时仍停在错题表单

之前只测默认学习模式。切至错题后从今日或报表发起学习，旧消费器清除了新建意图，未重设表单。按导航 6B 的 N04、N08 修正记录页的意图消费。切换前确认草稿，保留两侧输入并拒绝过期确认。

复现及恢复见[回放合同](../regressions/REG-20261212-NAV-LEARNING-ENTRY.md)和[执行记录](../../../specs/evidence/EVD-20261212-AI-MISTAKE-AND-NAV-01.md)。
