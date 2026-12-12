---
id: REG-20261212-MISTAKE-HISTORY-BASIS
type: regression
created: "2026-12-12"
updated: "2026-12-12"
status: active
kind: behavior
owner: FEAT-017
issue: docs/quality/issues/ISS-20261212-MISTAKE-HISTORY-BASIS.md
bad_revision: specs/evidence/ai-mistake-check-20261212/review-snapshot-01.json
fixed_revision: specs/evidence/ai-mistake-check-20261212/review-snapshot-02.json
test_path: tests/frontend/ai-mistake-check.test.js
command: "node --test tests/frontend/navigation-6b.test.js tests/frontend/ai-mistake-check.test.js"
red_evidence: specs/evidence/ai-mistake-check-20261212/historyred.log
green_evidence: specs/evidence/ai-mistake-check-20261212/webfinal.log
reviewer_fixture: "N/A: behavior only"
reviewer_evidence: "N/A: behavior only"
quarantine_reason: N/A
quarantine_until: N/A
retirement_reason: N/A
---

# AI-R3-02 · 历次作答列表曾将 AI 判错误标为家长指定

混排老师、家长指定、家长确认与 AI 来源，断言列表数据和 WXML 绑定。两档六主题复核 historyList 与 history，区分列表及单次详情。
