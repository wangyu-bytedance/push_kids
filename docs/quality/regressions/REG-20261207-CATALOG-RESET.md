---
id: REG-20261207-CATALOG-RESET
kind: behavior
status: draft
issue: ISS-20261207-CATALOG-RESET-CONCURRENCY
owner: 项目维护者
---

# 限定目录清理失败与并发回放

隔离环境运行，不在生产构造故障。

```bash
uv run pytest tests/integration/test_catalog_reset_safety.py -q
uv run pytest tests/integration/test_catalog_reset_mysql.py -q
```

- CR-001：冻结后移动时钟跨日，旧apply拒绝；reconfirm保持旧ID/内容/媒体/双基线和冻结，更新未来T0后可重建；pending/verified拒绝重新清理。
- CR-003：postcommit verify回调运行真实ReviewMaterialWorker._claim，冻结时无可领取新任务；verified后126份queued可领取；外部失败保持hold并可恢复。
- CR-004：同一回调运行真实CoverageWorker.process_one/discover，允许单调内部扫描进度，固定126的coverage任务均cancelled/parent_catalog_fixed且provider未调用；其他家庭事实与既有job受保护。
- scope：nullable FK行必须留在保护摘要，跨孩子反向引用拒绝；其他活动/相册/照片逐字段保持。
- MySQL：0031外键及全触发器、实际FOR UPDATE等待、旧API/迟到worker写回拒绝、SQL失败留冻、复验恢复只验证。

bad revision为不可变snapshot01/02清单及独立Reviewer实际复现，fixed revision见[EVD](../../../specs/evidence/EVD-20261207-CLEAN-REBUILD.md)最终快照。未保存完整可独立运行的坏版本源码夹具，故本REG暂记draft，不冒称完整审查器评测或CI接入；现有行为测试本地Green独立成立。
