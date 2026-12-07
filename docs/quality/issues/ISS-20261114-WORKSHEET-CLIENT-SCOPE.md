---
id: ISS-20261114-WORKSHEET-CLIENT-SCOPE
type: issue
created: "2026-11-14"
updated: "2026-11-14"
status: resolved
source: ai-review
owner: today and review-worksheet Mini Program maintainers
severity: MAJOR
disposition: confirmed
observed_revision: "FEAT-014-SPEC-01 / independent round 1 and 2 SHA manifests"
source_evidence: "specs/evidence/review-worksheet-20261114/REVIEW-ROUND-1.md"
regression_case: "docs/quality/regressions/REG-20261114-DAILY-REVIEW-WORKSHEET.md"
closure_evidence: "specs/evidence/EVD-20261114-FEAT014-IMPLEMENTATION-01.md"
observation_evidence: "N/A: native simulator and synthetic family context before client upload"
prevention_control: "tests/frontend/review-worksheet.test.js"
closure_reason: "Locally resolved on both simulator viewports; physical and accessibility tests pending"
---

# 题单权限撤回、预约恢复及原生导航证据

R1-03：失去家庭成员/孩子/计划范围或收到权限/过期响应后，先前显示的题体、答案、出处及编辑仍可用。局部 `stopPolling` 无法撤回这些数据；页面现在统一清空及屏蔽迟到响应和操作。合法上下文的短暂 503 仍保留本次编辑。R1-04：自动 POST 未送达时，本地 latch 阻止所有后续预约；显式刷新或返回时首先读状态，仍 `idle` 才可恢复一次，已排队则复用。

[第二轮](../../../specs/evidence/review-worksheet-20261114/REVIEW-ROUND-2.md)重新打开 R1-03：401、410 仍留旧内容，已在前台而没有后续交互的页面没收到身份刷新后的实际变化。现有 App 写入当前家庭、角色或孩子后沿可见页发通知；详情立即重验上下文。权限/过期响应共同清除旧数据，未修改同范围临时故障草稿策略。

R1-08：过早采集时正文节点会通过、PNG 却缺原生标题/返回。在独立新页面的正控可以看到两者；没有证据归因为某个深色主题。显式声明本页原生导航，collector 从真实今日路由重开并等待，使用原生胶囊位置验证 actual PNG。两视口、六主题详情标题与返回 180/180，权限撤回 12/12。见[原生与回归证据](../../../specs/evidence/EVD-20261114-FEAT014-IMPLEMENTATION-01.md)；真机操作与可访问性未代验。
