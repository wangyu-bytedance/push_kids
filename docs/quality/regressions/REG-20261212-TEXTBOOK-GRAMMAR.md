---
id: REG-20261212-TEXTBOOK-GRAMMAR
type: regression
created: "2026-12-12"
updated: "2026-12-12"
status: active
kind: behavior
owner: FEAT-001
issue: docs/quality/issues/ISS-20261212-TEXTBOOK-GRAMMAR.md
bad_revision: specs/evidence/learning-3456-20261212/review-snapshot-01.json
fixed_revision: specs/evidence/learning-3456-20261212/review-snapshot-02.json
test_path: tests/integration/test_textbook_chapter_worker.py
command: "uv run pytest -q --tb=short tests/integration/test_edit_drafts.py tests/integration/test_textbook_chapter_worker.py tests/integration/test_textbook_definitions.py tests/unit/test_textbook_chapter.py"
red_evidence: specs/evidence/learning-3456-20261212/REVIEW-01.md
green_evidence: specs/evidence/EVD-20261212-LEARNING-3456-01.md
reviewer_fixture: "N/A: behavior only"
reviewer_evidence: "N/A: behavior only"
quarantine_reason: N/A
quarantine_until: N/A
retirement_reason: N/A
---

# TK-R1-01 · 复数练习误归水果词义

英语分类写作「英语词汇」时，虽然证据和教学目标为复数，旧目录先按 apple 匹配水果义，跳过首次核对。

解析与补充共同识别名称、分类、材料和目标，语法任务不按词义归档。对照拼写和真正的水果义项。首次语法建议待确认，改名确认后复用一份正常复习进度。

使用隔离 SQLite 和模拟响应，按页头命令回放。历史清单为文件摘要，不能单独重建旧工作树。
