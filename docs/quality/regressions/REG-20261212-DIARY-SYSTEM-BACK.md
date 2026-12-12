---
id: REG-20261212-DIARY-SYSTEM-BACK
type: regression
created: "2026-12-12"
updated: "2026-12-12"
status: active
kind: behavior
owner: FEAT-012
issue: docs/quality/issues/ISS-20261212-DIARY-SYSTEM-BACK.md
bad_revision: specs/evidence/navigation-20261212/review-snapshot-01.json
fixed_revision: specs/evidence/navigation-20261212/review-snapshot-02.json
test_path: tests/frontend/navigation-simplification.test.js
command: "node --test tests/frontend/navigation-simplification.test.js tests/frontend/footprints.test.js"
red_evidence: specs/evidence/EVD-20261212-NAVIGATION-01.md
green_evidence: specs/evidence/EVD-20261212-NAVIGATION-01.md
reviewer_fixture: "N/A: behavior only"
reviewer_evidence: "N/A: behavior only"
quarantine_reason: N/A
quarantine_until: N/A
retirement_reason: N/A
---

# 独立旅行页先处理面板再返回设置

关联[首轮 MAJOR](../issues/ISS-20261212-DIARY-SYSTEM-BACK.md)。在隔离的合成小程序中，从设置进入足迹并打开核对面板。仅点击关闭按钮无法检出路由直接退出。首轮 `wx.navigateBack` 使栈深从 2 降为 1，加入最后两项控制器测试后原 12 项通过、新 2 项失败。快照 01 保存文件哈希，不包含新增的两项测试或可执行旧包。

运行页头命令并按[测试策略](../TEST-STRATEGY.md)在两档逻辑尺寸执行 `--header-actions`，用开发者工具模拟确认答案。普通面板关闭后仍在足迹页，连续忙时返回均保留原面板。编辑和待上传分别取消后状态不丢，确认放弃后清理本机状态，旧档案迟到确认无效。没有待处理面板时才回设置。开发者工具不使用真实相册或线上 API。见[版本化证据](../../../specs/evidence/EVD-20261212-NAVIGATION-01.md)。
