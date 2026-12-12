---
id: REG-20261212-MISTAKE-PARTIAL-DELETE
type: regression
created: "2026-12-12"
updated: "2026-12-12"
status: active
kind: behavior
owner: FEAT-017
issue: docs/quality/issues/ISS-20261212-MISTAKE-PARTIAL-DELETE.md
bad_revision: specs/evidence/ai-mistake-check-20261212/delred.log
fixed_revision: specs/evidence/ai-mistake-check-20261212/review-snapshot-01.json
test_path: tests/integration/test_mistake_assisted.py
command: "uv run --no-sync pytest -q tests/integration/test_mistake_assisted.py -k delete_only_target"
red_evidence: specs/evidence/ai-mistake-check-20261212/delred.log
green_evidence: specs/evidence/ai-mistake-check-20261212/target3.log
reviewer_fixture: "N/A: behavior only"
reviewer_evidence: "N/A: behavior only"
quarantine_reason: N/A
quarantine_until: N/A
retirement_reason: N/A
---

# 单题删除不吞掉其他待核项

两页分别放已收录和未决、排除题。删除第一题，核对其正文和专用页已释放，第二页仍可收录和补选。操作要走应用和真实数据库，按原输入版本及作答标识验证。
