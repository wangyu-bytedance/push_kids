---
id: ISS-20261213-IDENTIFY-CALIBRATION
type: issue
created: "2026-12-13"
updated: "2026-12-13"
status: open
source: user
owner: FEAT-001
severity: MAJOR
disposition: confirmed
observed_revision: specs/evidence/identify-id-first-02/snapshot-02.sha256
source_evidence: specs/evidence/identify-calibration-03/EVD.md
regression_case: docs/quality/regressions/REG-20261213-IDENTIFY-CALIBRATION.md
closure_evidence: NEEDS_VERIFICATION
observation_evidence: "本地六图，无线上验收"
prevention_control: tests/integration/test_question_first.py
closure_reason: "疑似前缀转写仍需家长校准"
---

# 学习照片校准和填空算式核对

逐题分组和最终复习粒度混淆，模型把不等式极值、英文配图和示例段落拆开。原有模型复核还会接受混入划去前缀的转写。此前测试只有合成题组，未覆盖此类笔迹。修订三科示例及复核规则，疑似重复结果进入不完整草稿。保留可见证据，不据此删除等号或推导答案。待家长核对新图，扩展不同光线、小字、真实连等式和未标注题面回放，不能从六图证明通用准确率。时限另跟踪 [上一问题](ISS-20261213-IDENTIFY-ID-FIRST.md)。
