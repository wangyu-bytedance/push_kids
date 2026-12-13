---
id: "ISS-20261213-EDUCATION-RELEASE-RECEIPT"
type: issue
created: "2026-12-13"
updated: "2026-12-13"
status: open
source: ai-review
owner: 小程序发布工具维护者
severity: MAJOR
disposition: unresolved
observed_revision: "25412ff2"
source_evidence: "specs/evidence/education-20261212/REVIEW-EDU-PACKAGE-DESIGN-R1.md"
regression_case: "docs/quality/regressions/REG-20261212-EDUCATION-CORE-BOUNDARIES.md (draft)"
closure_evidence: "PENDING"
observation_evidence: "离线替身调用 recover、baseline，不写真实账本"
prevention_control: "PENDING: 校验恢复回执与当前登记的包大小"
closure_reason: "PENDING"
---

# 小程序版本恢复与历史包大小

[FEC-SRC-R1-01](../../../specs/evidence/education-20261212/REVIEW-EDU-PACKAGE-DESIGN-R1.md) 在发布前置核查中发现。frontend.py 的 recover 在同版早退或推进前未校验回执的 bytes。现代 baseline 校验候选文件清单时未核 upload_bytes。测试替身提供超限、布尔、字符串或空值，原路径仍可接受。未发现实际发布数据损坏的证据。

在恢复或据历史账本放行前，必须解决这项独立风险。保留异常现场，不自动重传或改写版本。补有效整数边界、缺值、同版本同摘要但大小不同、恢复后重读、历史基准及官方原始回执。源码预算和发布回执各自独立；[台历与 WebP 候选](../../../specs/evidence/education-20261212/package-04/EDU-PACKAGE-SPEC-04.md)均不更改该路径。
