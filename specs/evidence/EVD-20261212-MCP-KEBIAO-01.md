---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: recorded
owner: FEAT-001
---

# kebiao MCP 独立实网验证

- Evidence ID: EVD-20261212-MCP-KEBIAO-01
- Requirement / acceptance: [FEAT-001 课标检索](../active/FEAT-001-MCP-CURRICULUM.md) · TP-00，仅验证外部服务。
- spec_revision: SPEC-20261212-MCP-01
- subject_revision: kebiao 1.2.0，MCP 2025-11-25，文末独立探针。工程参照 `b5f8ef8e`，未加载应用配置、数据库或模型。
- 方法/命令: 在仓库根目录执行下方完整命令。Python 3.12.11，httpx 0.28.1。复测开始于 2026-12-12 09:56:16 +08:00。
- result: passed（协议与公开查询）。内容适用性 PARTIAL，业务运行时 NOT_RUN。

## 实际结果

首次直连握手和工具发现成功。先按项目词表查三科，再加两组英语对照，最后用原配置一次连续复测五组。各轮均未带认证、儿童材料或业务标识。未重试失败请求。下表记录最后一轮，退出码 0。

| 检查 | 观察 |
| --- | --- |
| 初始化、就绪通知、工具发现 | HTTP 200、202 空响应、200。协商到 2025-11-25，声明 tools，未返回会话 ID。单页 10 个工具，含唯一的 `search_standards`。本次有内容的响应均为 JSON。 |
| 五年级数学「分数」 | 2 条。首项 `MA-S3-NA-01.3` 涉及分数表示与大小。第二项 `MA-S3-SP-01.2` 讲百分数，简单子串匹配也会命中。 |
| 一年级语文「汉语拼音 声调」 | 2 条。`CN-S1-LW-02.1` 仅笼统涉及拼音，`CN-S1-TG-01.3` 明确涉及声调。 |
| 三年级英语「字母表 alphabet」 | 0 条，正常空数组。保留原词表结果。 |
| 三年级英语「字母」 | 2 条。`EN-S1-LC-01.7`、`EN-S1-LK-01.1`。更宽泛的查询只帮助召回，不能独立证明具体学习范围。 |
| 五年级英语「一般现在时」 | 1 条。`EN-S2-LK-03.2` 的命中要点涉及过去时和将来时。应用应拒绝该引用。 |

5 次 `tools/call` 均 HTTP 200、`isError=false`，每次上限 2。共返回 7 条，学科与要点链接形状通过断言。输出布尔值只表示首个词是否出现在要点中。内容差异通过独立查看公开要点核对。无原始响应、会话、模型输入输出落盘。服务排序、数量与内容可能变化。

数据来源为 [kebiao 课标](https://www.kebiao.org)，其整理的数据标注 [CC BY-NC 4.0](https://www.kebiao.org/open-data)，课标原文另列。以上只保留编码、计数及核对结论。

## 复测命令

这段探针限定本次实测的无会话 JSON 响应。服务若改用 SSE、会话或分页会触发断言，须重新核对协议及服务契约。

```bash
.venv/bin/python -B - <<'PY'
import datetime, httpx, json
print(datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat())
config = json.loads('{"mcpServers":{"kebiao":{"type":"streamableHttp","url":"https://www.kebiao.org/mcp"}}}')
s = config["mcpServers"]["kebiao"]
assert s == {"type": "streamableHttp", "url": "https://www.kebiao.org/mcp"}
version = "2025-11-25"
headers = {"Accept": "application/json, text/event-stream", "Accept-Encoding": "identity"}

def post(method, params, number=None):
    msg = {"jsonrpc": "2.0", "method": method}
    if number is not None:
        msg["id"] = number
    if params is not None:
        msg["params"] = params
    with client.stream("POST", s["url"], json=msg, headers=headers) as response:
        print(method, response.status_code, bool(response.headers.get("mcp-session-id")))
        assert "mcp-session-id" not in response.headers
        assert response.headers.get("content-encoding", "identity") == "identity"
        if number is None:
            assert response.status_code == 202 and not next(response.iter_bytes(), b"")
            return
        assert response.status_code == 200
        assert response.headers["content-type"].split(";")[0] == "application/json"
        body = bytearray()
        for part in response.iter_bytes(8192):
            assert len(body) + len(part) <= 262144
            body.extend(part)
        data = json.loads(body)
        assert data["jsonrpc"] == "2.0" and data["id"] == number and "error" not in data
        return data["result"]

cases = [("数学", "五年级", "分数"), ("语文", "一年级", "汉语拼音 声调"),
         ("英语", "三年级", "字母表 alphabet"), ("英语", "三年级", "字母"),
         ("英语", "五年级", "一般现在时")]
with httpx.Client(timeout=10, trust_env=False, follow_redirects=False) as client:
    init = post("initialize", {"protocolVersion": version, "capabilities": {},
                "clientInfo": {"name": "public-curriculum-check", "version": "1.0"}}, 1)
    assert init["protocolVersion"] == version and "tools" in init["capabilities"]
    assert init["serverInfo"]["name"] == "kebiao"
    print(version, init["serverInfo"]["version"])
    headers["MCP-Protocol-Version"] = version
    post("notifications/initialized", None)
    menu = post("tools/list", {}, 2)
    assert not menu.get("nextCursor") and 1 <= len(menu["tools"]) <= 32
    schemas = [t["inputSchema"] for t in menu["tools"] if t["name"] == "search_standards"]
    assert len(schemas) == 1 and schemas[0]["required"] == ["query"]
    assert set(schemas[0]["properties"]) == {"query", "subject", "stage", "limit"}
    print("tools", len(menu["tools"]))
    for n, (subject, grade, query) in enumerate(cases, 3):
        args = dict(subject=subject, stage=grade, query=query, limit=2)
        out = post("tools/call", {"name": "search_standards", "arguments": args}, n)
        assert out["isError"] is False and out["structuredContent"]["query"] == query
        rows = out["structuredContent"]["results"]
        assert isinstance(rows, list) and len(rows) <= 2
        points = []
        for row in rows:
            p = row["matched_point"]
            assert row["subject"] == subject and p["text"].strip()
            assert p["code"].startswith(row["code"] + ".")
            assert p["url"] == "https://www.kebiao.org/standards/" + row["code"] + "#" + p["code"]
            points.append((p["code"], query.split()[0] in p["text"]))
        print(n, len(rows), points)
PY
```

## 验证边界

Coding slice / Red / Green / Refactor 均 N/A。本次为设计前的独立服务验证。应用配置解析、出站隔离、时限、异常、引用过滤、Ark 摘要、确认及回滚均未执行，待批准后按 TP-01 至 TP-08 由 FEAT-001 维护者另行留证。网络可达性只覆盖当前本机。
