---
id: ISS-20261212-TEXTBOOK-GRAMMAR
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
regression_case: docs/quality/regressions/REG-20261212-TEXTBOOK-GRAMMAR.md
closure_evidence: specs/evidence/EVD-20261212-LEARNING-3456-01.md
observation_evidence: "N/A: 本地行为复现，未发布"
prevention_control: tests/integration/test_textbook_chapter_worker.py
closure_reason: "反例和相邻行为在本地通过。独立复评、设备验证和交付分别记录"
---

# TK-R1-01 · 复数练习误归水果词义

英语分类写作「英语词汇」时，虽然证据和教学目标为复数，旧目录先按 apple 匹配水果义，跳过首次核对。

解析与补充共同识别名称、分类、材料和目标，语法任务不按词义归档。对照拼写和真正的水果义项。首次语法建议待确认，改名确认后复用一份正常复习进度。

[首轮记录](../../../specs/evidence/learning-3456-20261212/REVIEW-01.md) · [回归条件](../regressions/REG-20261212-TEXTBOOK-GRAMMAR.md) · [验证证据](../../../specs/evidence/EVD-20261212-LEARNING-3456-01.md)。
