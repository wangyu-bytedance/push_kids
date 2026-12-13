---
id: REG-20261213-IDENTIFY-TARGETS
type: regression
created: "2026-12-13"
updated: "2026-12-13"
status: active
kind: behavior
owner: FEAT-001
issue: docs/quality/issues/ISS-20261213-IDENTIFY-TARGETS.md
bad_revision: specs/evidence/identify-targets-04/snapshot-01.sha256
fixed_revision: specs/evidence/identify-targets-04/snapshot-03.sha256
test_path: tests/integration/test_question_first.py
command: "uv run pytest tests/unit/test_learning_groups.py tests/integration/test_question_first.py -q"
red_evidence: specs/evidence/identify-targets-04/EVD.md
green_evidence: specs/evidence/identify-targets-04/EVD.md
reviewer_fixture: "N/A: behavior only"
reviewer_evidence: "N/A: behavior only"
quarantine_reason: N/A
quarantine_until: N/A
retirement_reason: N/A
---

# 学习照片局部目标纠正

伪造首轮错误的汉字拼写、诗名和英语句型。复核应能仅纠正点名题目，修正后的名称和原题依据进入第二次复核，未点名笔顺题保持不变。置信度低的异作也不得与另一作品归一。

两题初读成不同篇名或句型，首审指出误读并要求合并时，允许修正名称和证据后进入二审。两份题目依据及未点名项都须保留。新增反例检查修正后的原题证据仍有不同篇名时拒绝合并。
