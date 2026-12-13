---
id: "ISS-20261213-UI-SOURCE-BUDGET"
type: issue
created: "2026-12-13"
updated: "2026-12-13"
status: open
source: acceptance
owner: 项目集成维护者
severity: MAJOR
disposition: deferred
observed_revision: "8c2ff993 + UI06/SETTINGS-EMPTY-01未提交快照"
source_evidence: "specs/evidence/EVD-20261213-UI06-SETTINGS-EMPTY.md"
regression_case: "tools/validate_miniprogram.py"
closure_evidence: "PENDING"
prevention_control: "固定源码上限1500000 B，发布前复验最终合并包"
closure_reason: "PENDING"
---

# 当前共享小程序源码超过既定预算

UI06/设置空态实施前基线1,542,966 B已超1,500,000 B。该局部任务净增1,807 B，测试快照1,544,773 B；随后记录页并行增量的最后观测1,555,981 B。两个观测均由`validate_miniprogram.py`退出1确认，不能把局部测试或原生通过作为资源门禁通过。

本任务不提高上限、不删其他域实现、不上传。合并版本需由集成维护者在已批准范围内收敛包体，保留六主题/业务行为后重新执行源码预算及对应受影响验证。复验条件为固定最终版本与文件SHA、源码不超过1500000 B，发布包大小按既定发布合同独立核对。[当前实施证据](../../../specs/evidence/EVD-20261213-UI06-SETTINGS-EMPTY.md)及[机器闭包](../../../specs/evidence/ui06-settings-empty-closure.json)固定本任务四个生产文件；后续共享树观测不代替最终结论。

本项为源码预算失败，区别于[历史发布回执风险](ISS-20261213-EDUCATION-RELEASE-RECEIPT.md)，不得通过修改账本或自动重传规避。下一次拟上传前复查；未云交付，保持OPEN。
