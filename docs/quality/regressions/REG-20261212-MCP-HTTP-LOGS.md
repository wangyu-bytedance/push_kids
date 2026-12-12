---
id: REG-20261212-MCP-HTTP-LOGS
type: regression
created: "2026-12-12"
updated: "2026-12-12"
status: active
kind: behavior
owner: FEAT-001
issue: docs/quality/issues/ISS-20261212-MCP-HTTP-LOGS.md
bad_revision: specs/evidence/mcp-20261212/snapshot-01.sha256
fixed_revision: specs/evidence/mcp-20261212/snapshot-02.sha256
test_path: tests/contract/test_mcp_client.py
command: "uv run pytest tests/contract/test_mcp_client.py -q -k 'http_status_text or debug_logging or connection_failure'"
red_evidence: specs/evidence/EVD-20261212-MCP-IMPLEMENTATION-01.md
green_evidence: specs/evidence/EVD-20261212-MCP-IMPLEMENTATION-01.md
reviewer_fixture: "N/A: behavior only"
reviewer_evidence: "N/A: behavior only"
quarantine_reason: N/A
quarantine_until: N/A
retirement_reason: N/A
---

# FEAT-001 的 MCP 传输日志回归

[MAJOR 问题](../issues/ISS-20261212-MCP-HTTP-LOGS.md)源于依赖库在应用分类之外写出上游内容。用 pytest 日志捕获和本地模拟传输分别生成 404 自定义状态、403 状态及会话头、连接错误。模拟 DNS 和 TCP，不需要凭据和网络。检查敏感标记未出现、固定原因仍在，并保留原有会话与正常查证路径。不得关闭全局日志规避断言。

| 阶段 | 方法和预期 | 结果 |
| --- | --- | --- |
| Red | 快照 01 的实现加 `-k http_status_text`，再对仅移除高层客户端的中间态用 `-k debug_logging` | 分别 1 failed，INFO 出现自拟短语，DEBUG 同时出现短语与会话标记。首次测试增量和中间态未另存完整源码 |
| Green | 快照 02 实现，运行页头命令及同文件其他相邻契约 | 两个级别均无标记，静态拒绝原因仍在。详见[实施 EVD](../../../specs/evidence/EVD-20261212-MCP-IMPLEMENTATION-01.md) |

仅为行为重放，审查器评测不适用。未隔离、未退役。
