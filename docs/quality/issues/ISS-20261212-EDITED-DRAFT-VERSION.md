---
id: ISS-20261212-EDITED-DRAFT-VERSION
type: issue
created: "2026-12-12"
updated: "2026-12-12"
status: resolved
source: ai-review
owner: FEAT-001
severity: MAJOR
disposition: confirmed
observed_revision: specs/evidence/learning-3456-20261212/review-snapshot-01.json
source_evidence: specs/evidence/learning-3456-20261212/REVIEW-01.md
regression_case: docs/quality/regressions/REG-20261212-EDITED-DRAFT-VERSION.md
closure_evidence: specs/evidence/EVD-20261212-LEARNING-3456-01.md
observation_evidence: "N/A: 本地行为复现，未发布"
prevention_control: tests/integration/test_edit_drafts.py
closure_reason: "反例和相邻行为在本地通过。独立复评、设备验证和交付分别记录"
---

# KD-R3-01 · 部分确认后复用旧草稿版本

只暂存 A，确认 A 后 B 仍待处理。原实现删除空副本，B 再次暂存得到与 A 相同的版本，迟到的取消会清除 B。

在同一活动提交上持续递增版本。处理最后一项已暂存编辑或人工接管时清空失效字段，未结束的提交仍保留版本。验证旧取消返回 409，B、已保存数量和未决数保持不变。

[首轮记录](../../../specs/evidence/learning-3456-20261212/REVIEW-01.md) · [回归条件](../regressions/REG-20261212-EDITED-DRAFT-VERSION.md) · [验证证据](../../../specs/evidence/EVD-20261212-LEARNING-3456-01.md)。
