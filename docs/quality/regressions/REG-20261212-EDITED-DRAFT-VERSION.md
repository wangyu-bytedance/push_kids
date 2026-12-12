---
id: REG-20261212-EDITED-DRAFT-VERSION
type: regression
created: "2026-12-12"
updated: "2026-12-12"
status: active
kind: behavior
owner: FEAT-001
issue: docs/quality/issues/ISS-20261212-EDITED-DRAFT-VERSION.md
bad_revision: specs/evidence/learning-3456-20261212/review-snapshot-01.json
fixed_revision: specs/evidence/learning-3456-20261212/review-snapshot-02.json
test_path: tests/integration/test_edit_drafts.py
command: "uv run pytest -q --tb=short tests/integration/test_edit_drafts.py tests/integration/test_textbook_chapter_worker.py tests/integration/test_textbook_definitions.py tests/unit/test_textbook_chapter.py"
red_evidence: specs/evidence/learning-3456-20261212/REVIEW-01.md
green_evidence: specs/evidence/EVD-20261212-LEARNING-3456-01.md
reviewer_fixture: "N/A: behavior only"
reviewer_evidence: "N/A: behavior only"
quarantine_reason: N/A
quarantine_until: N/A
retirement_reason: N/A
---

# KD-R3-01 · 部分确认后复用旧草稿版本

只暂存 A，确认 A 后 B 仍待处理。原实现删除空副本，B 再次暂存得到与 A 相同的版本，迟到的取消会清除 B。

在同一活动提交上持续递增版本。处理最后一项已暂存编辑或人工接管时清空失效字段，未结束的提交仍保留版本。验证旧取消返回 409，B、已保存数量和未决数保持不变。

使用隔离 SQLite 和模拟响应，按页头命令回放。历史清单为文件摘要，不能单独重建旧工作树。
