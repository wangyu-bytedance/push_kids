---
id: ISS-20261207-CATALOG-RESET-CONCURRENCY
type: issue
created: "2026-12-07"
updated: "2026-12-07"
status: resolved
source: ai-review
owner: 项目维护者
severity: MAJOR
disposition: confirmed
observed_revision: RESET-20261207-REVIEW-01/02
source_evidence: specs/evidence/catalog-reset-20261207/snapshot02.json
regression_case: docs/quality/regressions/REG-20261207-CATALOG-RESET.md
closure_evidence: specs/evidence/EVD-20261207-CLEAN-REBUILD.md
closure_reason: 本地定向复现与修复已验证，独立复评及生产观察另记
---

# 限定清理的冻结、外部验证与后台任务竞态

本问题在生产删除前的02维护实现中发现并修复，不把它写成现网已发生数据丢失。最终R3复评APPROVE后生产执行verified；批准范围见[Spec02](../../../specs/completed/OPS-20261207-CLEAN-REBUILD-LEARNING-CATALOG.md)。

| Review ID | 已确认原因与修复 |
|---|---|
| CR-RESET-001 | freeze后超过2h/跨日，旧apply拒绝且prepare拒绝frozen，缺恢复入口。reconfirm限定旧sealed范围/双基线/租约/媒体，更新确认时间与未来T0，保存新清单且不解冻；已提交只能原批次复验。 |
| CR-RESET-002 | 索引仍写待批准，与用户明确执行02冲突；同步APPROVED及真实执行阶段。 |
| CR-RESET-003 | pending_verify期间048材料worker会取消frozen孩子的queued材料。先将available_at无限hold，verified/unfreeze同事务严格激活126份，正常重跑不再激活。 |
| CR-RESET-004 | 048 coverage discover会推进全局游标并为新知识创建任务；冻结取消任务且保护摘要永久漂移。旧/新限定知识由coverage job owner稳定终态标记，原/frozen双基线严格比较，全局单调发现游标明确为runtime内部元数据。 |

预审另修复nullable FK补集漏审、跨孩子FK闭包误作为删除授权、活动通知关联保护遗漏、提交后过早解冻、仅依赖材料行作为幂等marker。真实MySQL与完整历史fixture揭示冻结触发queue/early-slot派生变化，限定处理目标投影，不忽略权威学习事实与其他孩子投影。

修复使用既有Schema及048合同；不修改普通学习确认、AI覆盖策略、公开API或用户界面。新增receipt不含旧内容。测试与版本证据见[EVD](../../../specs/evidence/EVD-20261207-CLEAN-REBUILD.md)，生产结果在该证据追加，不提前记为线上closed。
