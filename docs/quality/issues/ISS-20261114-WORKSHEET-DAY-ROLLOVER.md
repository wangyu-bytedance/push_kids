---
id: ISS-20261114-WORKSHEET-DAY-ROLLOVER
type: issue
created: "2026-11-14"
updated: "2026-11-14"
status: resolved
source: ai-review
owner: review-worksheet Mini Program maintainer
severity: MAJOR
disposition: confirmed
observed_revision: "FEAT-014-SPEC-01 / independent round 3 manifest"
source_evidence: "specs/evidence/review-worksheet-20261114/REVIEW-ROUND-3.md"
regression_case: "docs/quality/regressions/REG-20261114-DAILY-REVIEW-WORKSHEET.md"
closure_evidence: "specs/evidence/EVD-20261114-FEAT014-IMPLEMENTATION-01.md"
observation_evidence: "N/A: default off and no client upload; simulator and controlled clock only"
prevention_control: "tests/frontend/review-worksheet.test.js"
closure_reason: "Local Red/Green verified; real device and accessibility remain pending"
---

# 打开题单过上海零点应撤回昨日题

把真实页面停在成功态。上海 23:59:59 时可以展开并复制来源；跨零点后，服务器拒绝昨天的日期，但成功页面不再轮询、路由日期与页面绑定值永远一致。旧题和草稿留在前台，甚至还能展开另一题或复制。故障在三轮评审的模拟时钟下确认。

同一批准的过期状态由一次本地截止时间触发，并在任何操作和响应前再次核验；页面退出清理定时器，不增加网络请求。回放覆盖无操作跨日、定时器延迟后的操作、跨日迟到响应和进入昨日页面；时区对照为洛杉矶与东京。原生用缩短定时器等待触发真实清理，和对时区及实际上海零点的 VM 验证分开。见[定向复核范围](../../../specs/evidence/review-worksheet-20261114/SUPPLEMENTAL-REPLAY-SCOPE.md)。
