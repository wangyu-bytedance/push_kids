---
id: ISS-20261212-TEXTBOOK-BATCH-EDITION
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
regression_case: docs/quality/regressions/REG-20261212-TEXTBOOK-BATCH-EDITION.md
closure_evidence: specs/evidence/EVD-20261212-LEARNING-3456-01.md
observation_evidence: "N/A: 本地行为复现，未发布"
prevention_control: tests/unit/test_textbook_chapter.py
closure_reason: "反例和相邻行为在本地通过。独立复评、设备验证和交付分别记录"
---

# TK-BATCH-01 · 单科上传未使用本批教材覆盖

原生记录页的本批版本或册次仅含 edition，服务端只认含科目的覆盖。单科输入结果仍取旧版或旧册。

经复核只有一门课程时应用覆盖，识别独立的册次值。混合科目须明确归属，避免把一个值套到所有科目。以模拟 MCP 出站实参为断言。

[首轮记录](../../../specs/evidence/learning-3456-20261212/REVIEW-01.md) · [回归条件](../regressions/REG-20261212-TEXTBOOK-BATCH-EDITION.md) · [验证证据](../../../specs/evidence/EVD-20261212-LEARNING-3456-01.md)。
