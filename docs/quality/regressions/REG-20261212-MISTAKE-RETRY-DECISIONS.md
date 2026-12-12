---
id: REG-20261212-MISTAKE-RETRY-DECISIONS
type: regression
created: "2026-12-12"
updated: "2026-12-12"
status: active
kind: behavior
owner: FEAT-017
issue: docs/quality/issues/ISS-20261212-MISTAKE-RETRY-DECISIONS.md
bad_revision: specs/evidence/ai-mistake-check-20261212/review-snapshot-01.json
fixed_revision: specs/evidence/ai-mistake-check-20261212/review-snapshot-02.json
test_path: tests/integration/test_mistake_assisted.py
command: "uv run --no-sync pytest -q --tb=short tests/integration/test_assisted_worker.py tests/integration/test_mistake_{assisted,cloud,migration,notebook}.py tests/unit/test_{assisted_mistake_check,mistake_policy}.py"
red_evidence: specs/evidence/ai-mistake-check-20261212/terminalred.log
green_evidence: specs/evidence/ai-mistake-check-20261212/target4.log
reviewer_fixture: "N/A: behavior only"
reviewer_evidence: "N/A: behavior only"
quarantine_reason: N/A
quarantine_until: N/A
retirement_reason: N/A
---

# AI-R3-01 · 重试最终失败曾锁住家长核对和纠正

用真实 Worker 将含待核和已收题的重试置为最终失败。验证处理中拒绝操作，失败后回执和详情允许处理，家长可按次撤回、确认待核题，旧决定不能覆盖新版本。
