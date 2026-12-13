---
id: "ISS-20261213-EDUCATION-LEARNING-HOST"
type: issue
created: "2026-12-13"
updated: "2026-12-13"
status: open
source: ai-review
owner: EDU-07 / EDU-00 / EDU-01 / EDU-04 / EDU-10
severity: BLOCKER
disposition: unresolved
observed_revision: "25412ff2 + EDU-07 HOST-03"
source_evidence: "specs/evidence/education-20261212/REVIEW-EDU-07-IMPLEMENTATION-R1.md"
regression_case: "docs/quality/regressions/REG-20261212-EDUCATION-CORE-BOUNDARIES.md (draft)"
closure_evidence: "PENDING"
observation_evidence: "Node 实际页面控制器，合成预览路径及响应"
prevention_control: "PENDING: 编辑生命周期组合、签发选择与逐项核对、分动作能力、上海日"
closure_reason: "PENDING"
---

# 学习确认页状态与预览回收

[HOST-04 复评](../../../specs/evidence/education-20261212/REVIEW-EDU-07-IMPLEMENTATION-R2.md)确认预览清理、考点和时区原反例已修。冲突修改串卡、余量失效循环、取消键丢失、已见收据前缀被替换、历史读取和分动作权限仍须验证。

[独立 R1](../../../specs/evidence/education-20261212/REVIEW-EDU-07-IMPLEMENTATION-R1.md)确认单独覆盖编辑隐藏、题图回收不足以证明组合路径安全。退出编辑留下 writing，后续隐藏时异常中断清理。另有冲突恢复、补录请求和回执、考点、历史来源、动作权限及上海日缺口。合成实证仅覆盖当前本地页面。修复后需逐项复验，保留新旧入口、版本和角色隔离。真实设备、期满回收与交付未验。
