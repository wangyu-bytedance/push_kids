---
id: REG-20261213-QUESTION-FIRST
type: regression
created: "2026-12-13"
updated: "2026-12-13"
status: active
kind: behavior
owner: FEAT-001
issue: docs/quality/issues/ISS-20261213-QUESTION-FIRST.md
bad_revision: specs/evidence/question-first-01/snapshot-01.sha256
fixed_revision: specs/evidence/question-first-01/snapshot-02.sha256
test_path: tests/integration/test_question_first.py
command: "uv run pytest tests/unit/test_learning_groups.py tests/unit/test_curriculum_public_concepts.py tests/integration/test_question_first.py -q"
red_evidence: specs/evidence/question-first-01/REVIEW.md
green_evidence: specs/evidence/question-first-01/EVD.md
reviewer_fixture: "N/A: behavior only"
reviewer_evidence: "N/A: behavior only"
quarantine_reason: N/A
quarantine_until: N/A
retirement_reason: N/A
---

# 逐题协议的拒绝与保留边界

按页头命令运行本地合成样本，无需外部凭证。相同短名、相同题型但考点不同的题不得共享代表题。普通声调辨读不能证明特定标调或变调。跨页补全遇到服务端失败或网络错误，独立题目仍能进入标有不完整提示的可编辑草稿，禁止自动保存。鉴权等整体失败仍须中止。真实内容核对另见 EVD。
