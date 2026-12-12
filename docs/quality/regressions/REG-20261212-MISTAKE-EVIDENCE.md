---
id: REG-20261212-MISTAKE-EVIDENCE
type: regression
created: "2026-12-12"
updated: "2026-12-12"
status: active
kind: behavior
owner: FEAT-017
issue: docs/quality/issues/ISS-20261212-MISTAKE-EVIDENCE.md
bad_revision: specs/evidence/mistake-notebook-20261212/review-snapshot-01.json
fixed_revision: specs/evidence/mistake-notebook-20261212/review-snapshot-03.json
test_path: tests/integration/test_mistake_notebook.py
command: "uv run --no-sync pytest -q tests/integration/test_mistake_notebook.py -k 'marked_sheet or existing_learning or photo_learning'"
red_evidence: specs/evidence/mistake-notebook-20261212/REVIEW-01.md
green_evidence: specs/evidence/EVD-20261212-MISTAKE-NOTEBOOK-01.md
reviewer_fixture: "N/A: behavior only"
reviewer_evidence: "N/A: behavior only"
quarantine_reason: N/A
quarantine_until: N/A
retirement_reason: N/A
---

# 回放真实错题归类链的证据来源

运行页头命令。SQLite 与合成材料经过真实 API、错题任务、归类及存储。单图必须保留 image 和页号 1，跨页题必须保留 1 和 2 两个来源。手工更新原题摘录后，依据变为 parent_text 且页号为空。修改前的实际失败见[首轮报告](../../../specs/evidence/mistake-notebook-20261212/REVIEW-01.md)。将所有题统一记为图片或文字都会违反这组断言。

[二次复现](../../../specs/evidence/mistake-notebook-20261212/REVIEW-02.md)基于快照 02。正式学习无媒体，来源应为本次家长确认文字，不能保留错题图片页号或原题的私有信息。以同一请求和新请求重复确认后，仍为一条学习和一份排期。删错题后媒体清空，正式依据的 ID、键、文字及考点不变。MySQL 5.7 隔离迁移库复用同一断言，策略测试另外验证汉字、单词、句式和数学范围可重放。
