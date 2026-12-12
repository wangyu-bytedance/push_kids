---
id: ISS-20261212-MCP-HTTP-LOGS
type: issue
created: "2026-12-12"
updated: "2026-12-12"
status: resolved
source: ai-review
owner: FEAT-001
severity: MAJOR
disposition: confirmed
observed_revision: specs/evidence/mcp-20261212/snapshot-01.sha256
source_evidence: specs/evidence/REVIEW-20261212-MCP-01.md
regression_case: docs/quality/regressions/REG-20261212-MCP-HTTP-LOGS.md
closure_evidence: specs/evidence/EVD-20261212-MCP-IMPLEMENTATION-01.md
observation_evidence: "N/A: 首次发布前以合成响应在本地发现，此版本未部署"
prevention_control: tests/contract/test_mcp_client.py
closure_reason: "本地已修复，独立复评与发布状态见 EVD"
---

# MCP-R3-001 上游 HTTP 响应元数据进入日志

## 影响与复现

FEAT-001 可选查证在首轮实现中以 httpx 高层客户端请求，开启 INFO 后，404 的可控状态短语在错误分类之前写入日志。换用直接传输后，另以模拟 TCP 的 403 复现 httpcore DEBUG 会输出原始状态短语与会话头。两者均违反 [Spec §7](../../../specs/active/FEAT-001-MCP-CURRICULUM.md#7-授权隐私与威胁分析)。仅用自拟标记，未涉及真实身份或会话数据。

## 原因与修复

原有连接异常和正文测试只检查应用错误边界，遗漏依赖库自身的日志。首轮独立审查复现 INFO 问题。按获批 SPEC-20261212-MCP-01 直接使用有界传输并关闭响应，避免 Cookie 容器、重定向解析和状态短语日志。通过单次请求 trace 回调删除诊断副本中的返回值与异常，保留实际连接参数和静态分类。其他 HTTP 客户端和全局日志级别不变。

## 防复发与复核

[REG 与命令](../regressions/REG-20261212-MCP-HTTP-LOGS.md)覆盖 INFO 和 DEBUG，变更 httpx/httpcore 时须复跑。[验证记录](../../../specs/evidence/EVD-20261212-MCP-IMPLEMENTATION-01.md)绑定初次失败、修复和范围。处理者为 FEAT-001 维护者。此处只记录未发布实现的缺陷，不推断生产影响。
