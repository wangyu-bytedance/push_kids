---
id: ISS-20261212-MISTAKE-PARTIAL-DELETE
type: issue
created: "2026-12-12"
updated: "2026-12-12"
status: resolved
source: test
owner: FEAT-017
severity: MAJOR
disposition: confirmed
observed_revision: specs/evidence/ai-mistake-check-20261212/delred.log
source_evidence: specs/evidence/ai-mistake-check-20261212/delred.log
regression_case: docs/quality/regressions/REG-20261212-MISTAKE-PARTIAL-DELETE.md
closure_evidence: specs/evidence/EVD-20261212-AI-MISTAKE-AND-NAV-01.md
observation_evidence: "N/A: 发布前合成材料"
prevention_control: tests/integration/test_mistake_assisted.py
closure_reason: "复验未决项目、排除项目和专用页释放，保留原路由和删除合同"
---

# 删除单题曾清空同批其他待核题

旧清理路径把没有正式作答的项目一起清空。两页输入删除第一页唯一错题后，第二页的待核数从 1 变成 0。修复将删除标识限定到本题，同时重排其余引用的页码、保留未决项和可补选来源。详见[回放合同](../regressions/REG-20261212-MISTAKE-PARTIAL-DELETE.md)。
