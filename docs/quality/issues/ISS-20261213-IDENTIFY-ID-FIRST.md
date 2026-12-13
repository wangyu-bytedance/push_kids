---
id: ISS-20261213-IDENTIFY-ID-FIRST
type: issue
created: "2026-12-13"
updated: "2026-12-13"
status: open
source: test
owner: FEAT-001
severity: MAJOR
disposition: confirmed
observed_revision: specs/evidence/identify-id-first-02/snapshot-01.sha256
source_evidence: specs/evidence/identify-id-first-02/EVD.md
regression_case: docs/quality/regressions/REG-20261213-IDENTIFY-ID-FIRST.md
closure_evidence: NEEDS_VERIFICATION
observation_evidence: "仅本地 Seed Pro 测试，未部署"
prevention_control: tests/integration/test_identify_id_first.py
closure_reason: "实卷默认时限验收未通过"
---

# 照片知识身份与实卷时限

授权数学试卷多次在历史检索之前遇到提取或归并超时。程序在 45 秒读图和 30 秒归并、复核上限下无法稳定出稿。临时放宽到 90 秒只能用于定位原因。真实任务存在复核和纠正，不能从跳过历史检索推断端到端性能。继续记录为开放问题。后续应在现有阶段预算下用授权资料重复验证，分离供应商等待、视觉转录和二次复核的耗时，记录成功及失败，避免以单次成功关闭。任何调整生产预算的措施须另核对总租约和写回裕量。

独立审查 IDF-R1-01 发现题号被当成运算数或运算符，IDF-R1-02 发现部分草稿说明冲突。两项已修正，证据见[评审记录](../../../specs/evidence/identify-id-first-02/REVIEW.md)。这些修复不覆盖上述超时问题。
