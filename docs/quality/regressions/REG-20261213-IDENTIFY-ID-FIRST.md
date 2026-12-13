---
id: REG-20261213-IDENTIFY-ID-FIRST
type: regression
created: "2026-12-13"
updated: "2026-12-13"
status: active
kind: behavior
owner: FEAT-001
issue: docs/quality/issues/ISS-20261213-IDENTIFY-ID-FIRST.md
bad_revision: specs/evidence/identify-id-first-02/snapshot-01.sha256
fixed_revision: specs/evidence/identify-id-first-02/snapshot-02.sha256
test_path: tests/integration/test_identify_id_first.py
command: "uv run pytest tests/integration/test_identify_id_first.py tests/unit/test_math_identity.py tests/unit/test_learning_groups.py -q"
red_evidence: specs/evidence/identify-id-first-02/EVD.md
green_evidence: specs/evidence/identify-id-first-02/REVIEW.md
reviewer_fixture: "N/A: behavior only"
reviewer_evidence: "N/A: behavior only"
quarantine_reason: N/A
quarantine_until: N/A
retirement_reason: N/A
---

# 具体目标与题号的独立性

对同一整数比较题切换题号 1、21、1-2 及带页码位置时，规范身份保持不变，历史查询为零。超出数值范围、否定来源、缺条件题面及歧义不得直接建立身份。不同目标即使共用课标也须分开。回退确认到同一知识时保留双方证据。调序不改变归属，家长改名需重新核对。页头命令只验证本地行为，不证明实卷耗时。
