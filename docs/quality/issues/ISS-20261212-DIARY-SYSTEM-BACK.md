---
id: ISS-20261212-DIARY-SYSTEM-BACK
type: issue
created: "2026-12-12"
updated: "2026-12-12"
status: resolved
source: ai-review
owner: FEAT-012
severity: MAJOR
disposition: confirmed
observed_revision: specs/evidence/navigation-20261212/review-snapshot-01.json
source_evidence: specs/evidence/navigation-20261212/REVIEW.md
regression_case: docs/quality/regressions/REG-20261212-DIARY-SYSTEM-BACK.md
closure_evidence: specs/evidence/EVD-20261212-NAVIGATION-01.md
observation_evidence: "N/A: 发布前发现，尚无真机和线上观察"
prevention_control: tests/frontend/navigation-simplification.test.js
closure_reason: "同一退出保护覆盖关闭按钮与原生返回，本地验证，独立复评和交付另记"
---

# NAV-6A-R1-01 · 旅行面板被系统返回直接卸载

首轮独立评审发现，6A 把旅行移到独立页后，原宿主的退出检查不再覆盖系统返回。早期往返用例只从无弹层页面返回，关闭按钮测试没有触发导航栈退出。在开发者工具的离线副本打开核对面板，调用 `wx.navigateBack` 直接退到设置，页面栈只剩一层。编辑或上传中断时可能丢失本机修改及选图状态。未用真实照片，未产生线上损失。

按[已批准范围 N04](../../../specs/active/FEAT-001-NAVIGATION-SIMPLIFICATION.md)在独立足迹页用 `page-container` 接收返回，复用关闭按钮的确认与忙时保护。取消后继续接收返回，避免重复确认，过期上下文不能关掉另一档案的面板。保留已上传草稿。控制与验证见[回归记录](../regressions/REG-20261212-DIARY-SYSTEM-BACK.md)和[本地证据](../../../specs/evidence/EVD-20261212-NAVIGATION-01.md)。
