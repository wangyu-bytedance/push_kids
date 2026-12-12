---
id: ISS-20261212-MISTAKE-HISTORY-BASIS
type: issue
created: "2026-12-12"
updated: "2026-12-12"
status: resolved
source: ai-review
owner: FEAT-017
severity: MINOR
disposition: confirmed
observed_revision: specs/evidence/ai-mistake-check-20261212/review-snapshot-01.json
source_evidence: specs/evidence/ai-mistake-check-20261212/REVIEW-01.md
regression_case: docs/quality/regressions/REG-20261212-MISTAKE-HISTORY-BASIS.md
closure_evidence: specs/evidence/EVD-20261212-AI-MISTAKE-AND-NAV-01.md
observation_evidence: "N/A: 本地合成场景，未发布"
prevention_control: tests/frontend/ai-mistake-check.test.js
closure_reason: "首轮复现后做行为回归，修复在本地通过，独立复评和交付见执行记录"
---

# AI-R3-02 · 历次作答列表曾将 AI 判错误标为家长指定

单次详情标签正确，历史列表仍按原来的两类来源显示。旧历史夹具只打开单次详情。按判题 Spec01 的 AI05 在列表和详情复用同一来源映射，另加真实列表面板的原生截图与节点。

复现及恢复见[回放合同](../regressions/REG-20261212-MISTAKE-HISTORY-BASIS.md)和[执行记录](../../../specs/evidence/EVD-20261212-AI-MISTAKE-AND-NAV-01.md)。
