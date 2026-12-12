---
id: REG-20261212-TEXTBOOK-BATCH-EDITION
type: regression
created: "2026-12-12"
updated: "2026-12-12"
status: active
kind: behavior
owner: FEAT-001
issue: docs/quality/issues/ISS-20261212-TEXTBOOK-BATCH-EDITION.md
bad_revision: specs/evidence/learning-3456-20261212/review-snapshot-01.json
fixed_revision: specs/evidence/learning-3456-20261212/review-snapshot-02.json
test_path: tests/unit/test_textbook_chapter.py
command: "uv run pytest -q --tb=short tests/integration/test_edit_drafts.py tests/integration/test_textbook_chapter_worker.py tests/integration/test_textbook_definitions.py tests/unit/test_textbook_chapter.py"
red_evidence: specs/evidence/learning-3456-20261212/REVIEW-01.md
green_evidence: specs/evidence/EVD-20261212-LEARNING-3456-01.md
reviewer_fixture: "N/A: behavior only"
reviewer_evidence: "N/A: behavior only"
quarantine_reason: N/A
quarantine_until: N/A
retirement_reason: N/A
---

# TK-BATCH-01 · 单科上传未使用本批教材覆盖

原生记录页的本批版本或册次仅含 edition，服务端只认含科目的覆盖。单科输入结果仍取旧版或旧册。

经复核只有一门课程时应用覆盖，识别独立的册次值。混合科目须明确归属，避免把一个值套到所有科目。以模拟 MCP 出站实参为断言。

使用隔离 SQLite 和模拟响应，按页头命令回放。历史清单为文件摘要，不能单独重建旧工作树。
