---
id: REG-20261213-IDENTIFY-CALIBRATION
type: regression
created: "2026-12-13"
updated: "2026-12-13"
status: active
kind: behavior
owner: FEAT-001
issue: docs/quality/issues/ISS-20261213-IDENTIFY-CALIBRATION.md
bad_revision: specs/evidence/identify-id-first-02/snapshot-02.sha256
fixed_revision: specs/evidence/identify-calibration-03/snapshot-01.sha256
test_path: tests/integration/test_question_first.py
command: "uv run pytest tests/integration/test_question_first.py tests/unit/test_learning_page.py tests/unit/test_learning_photo_encoding.py -q"
red_evidence: specs/evidence/identify-calibration-03/EVD.md
green_evidence: specs/evidence/identify-calibration-03/EVD.md
reviewer_fixture: "N/A: behavior only"
reviewer_evidence: "N/A: behavior only"
quarantine_reason: N/A
quarantine_until: N/A
retirement_reason: N/A
---

# 识别、压缩和存疑证据回放

带相同整数前后缀的简单加减填空，即使模型认可也应保留证据、降低置信度、待家长核对。普通单等式和不含空位的连等不能误报。非当前或未就绪设置不作为教材提示。编码测试检查真实请求副本、原件不变、损坏、尺寸、方向与队列取消。模型语义单独用已授权学习材料逐项复核，勿提交原图。
