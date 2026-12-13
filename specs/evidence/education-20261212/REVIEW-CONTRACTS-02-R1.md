# EDU-CONTRACTS-02 独立设计核对 · R1

- Date: 2026-12-12；Risk: R3；Result: **REQUEST_CHANGES**。
- Reviewer: 新上下文 `education_contract_review`，实际派发模型 `gpt-6.3-astra` / `high`，只读，无实现文件改动。
- Recorder: 主会话；本文件转存 Reviewer 回传事实，不是主会话独立重跑结论。
- Scope: EDU-00-SPEC-02 / EDU-CONTRACTS-02 / ADR-EDU-00-02、EDU-10-SPEC-03 候选及 ADR-EDU-10-01、07 获批交互与既有消费调用链。
- 本轮是实现前的契约设计核对，**不能替代实现后的独立 R3 Review**。

## 版本与检查

基线 `25412ff2605562e52ea65b0aff6e299669c12f8b`。Reviewer 核对 `EDU-00/FROZEN-02.sha256` 摘要 `639eff852b2aa727dbcbf8b1026acdb12b5cec0258aba84223bd8039ad6eaed7`，6/6 文件相符。冻结 OpenAPI 摘要 `db495a26709333e99f0b5da56a8b35805f81b4874ef58bf018364bf36d2f2b0f`，样例摘要 `1e35ccf75af0b8d829c177cf2c817763662134736e43f439686eed43074da6e0`。批准状态文字变化与冻结原文分别核对。

Reviewer 实测 OpenAPI 45 路径、47 操作、118 结构及 27 正例/18 反例符合结构期望，仓库架构检查输出 `ARCHITECTURE_VALID policies=5 modules=265`。另对选择、取消形状和旧观察投影作只读探针。原读取 24 个主要文件[有序清单](REVIEW-CONTRACTS-02-R1-SNAPSHOT.sha256)摘要为 `82974f2622b37f024588c55080e41c2e1f691d25bef6fa2cba65617d4f624ccd`，由原工具输出恢复，未以当前变化后的工作树重建旧快照；对应命令见下。

## Findings

### EDU-C01 · MAJOR · 迟到取消缺少草稿保护

- 位置：`EDU-00/EDU-CONTRACTS-02.openapi.json` 的批次取消 DTO；公共合同 §取消；旧 `learning/service.py:1260`，回归 `tests/integration/test_edit_drafts.py:224`。
- 触发：同一 input revision 下另一家长暂存新编辑或部分确认后再编辑，旧取消首次迟到。
- 差异：只检查输入 `expected_revision` 不能识别活动编辑集合变化；草稿/提案版本字段结构上不接受。旧取消命令已有草稿版本冲突保护。
- 建议：00 制备覆盖提案/活动草稿集合的取消版本或快照 DTO；04 锁内检查，07 使用服务端版本；验证迟到首次取消、原取消重放和另一家长新编辑。
- Disposition: **pending**；00 核证，受影响取消切片暂停，其他已批操作继续。需要具体新合同修订，不能静默改 FROZEN-02。

### EDU-C02 · MAJOR · 不能表达超过 100 项的精确排除选择

- 位置：OpenAPI `Select`；公共合同选择语义；07 获批原始风格设计的 124 项选择/排除演示。
- 触发：124 项全选后排除 1 项，要求固定 123 项并按 100+23 确认。
- 差异：当前只允许 all、整章或最多 100 显式 ID，123 显式 ID 和 all 带排除均拒绝；直接 all 会多录，分两次重选失去原余量保护。
- 建议：00/06 制备有界排除或可分页调整的服务端选择快照，确认前冻结精确集合和摘要；07 保持已批交互，验首/中/尾及跨页排除。
- Disposition: **pending**；只暂停依赖精确选择的切片，不改变已批 DREV。

### EDU-C03 · MAJOR · 自动保存收据不能按批发现

- 位置：OpenAPI `Batch`/聚合/草稿及收据 GET；旧 `learning/intake.py:415`、`records/intake.js`。
- 触发：后台自动保存、分片部分成功或换设备后重开，客户端没有独立自动确认的 operation_id。
- 差异：唯一收据读取要求先知道操作键，批次响应没有可发现的操作引用。开始/结束上传键分别属于其他命令，不能复用为自动提交键。
- 建议：00 定义按批次有界收据索引或可续取的操作引用；04/10 保留批次关联、授权与逐项结果，验证超过 100 项自动保存、部分成功及原键丢失后重开。
- Disposition: **pending**；00 核证并形成最小具体修订。

### EDU-C04 · MAJOR · 新规范身份未覆盖旧观察/规划/清理路径

- 位置：`knowledge/observed_queries.py:162`、`planning/service.py:425`/`:889`、`knowledge/canonical_cleanup.py:53`。
- 触发：已批 cn2: 新规范身份经过现有复习卡观察投影或独占私有定义清理。
- 差异：旧路径只识别 cn:。Reviewer 对真实 decorate_cards 内存探针观察到 cn2: 返回 canonical_identity 和 observed_point_count 为 null，考点预览/游标为空；清理旧前缀同样不能识别新占用。
- 建议：04/10 明确受影响读取、规划适配和清理 owner，以同一受核版本识别入口兼容旧身份；验正常复习和双孩子共享定义保护，不改确定性排期政策。
- Disposition: **pending**；先由 owner 核证必要落点，不能通过复制规划策略或扩大删除权限解决。

## 逐面结论与缺项

- 0 BLOCKER、4 MAJOR；仅暂停上述依赖切片，其他获批实施继续。
- 相关契约与证据为必要材料，未建议删除项；未确认新增模块级循环。未发现其他已确认的跨题证据、错题隐式写学习或补录默认排期冲突。
- 长诗结构探针的 52/80 行分别约 49,600/76,144 字节；正文已有 48 KiB 存储、64 KiB 传输保护。实现必须证明明确拆分/拒绝并保留原稿，本轮不将结构接受直接判作已发生写入缺陷。
- 事务、并发、MySQL、真实模型/MCP、预算、原生、迁移与发布尚未作实现验收；没有付费模型调用或生产访问。
- 下一轮只复核本 4 项修订与受影响调用链，按根 REVIEW.md 的默认三轮上限收敛；不以修订文字或测试结构通过自动关闭 finding。

## 首轮可复现探针

结构探针环境为 Reviewer 已存在的缓存解释器，`openapi-spec-validator==0.7.2`、`jsonschema==4.25.1`；重放前须校验冻结 OpenAPI 摘要。以下是首轮关键命令的无敏感数据子集，不代表主会话已再次执行：

```python
import json
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker
from openapi_spec_validator import validate

root = Path("specs/evidence/education-20261212/EDU-00")
doc = json.loads((root / "EDU-CONTRACTS-02.openapi.json").read_bytes())
cases = json.loads((root / "examples-02.json").read_bytes())
validate(doc)
def valid(name, value):
    schema = {"components": doc["components"], "$ref": "#/components/schemas/" + name}
    return Draft202012Validator(schema, format_checker=FormatChecker()).is_valid(value)
for outcome in ("pass", "fail"):
    assert all(valid(case["schema"], case["data"]) == (outcome == "pass")
               for case in cases[outcome])
for scope in ({"mode": "all"},
              {"mode": "all", "excluded_candidate_ids": ["c002"]},
              {"mode": "items", "candidate_ids": [f"c{i:03d}" for i in range(123)]}):
    print(valid("Select", {"expected_revision": 1, "snapshot": "f" * 64, "scope": scope}))
for value in ({"expected_revision": 1},
              {"expected_revision": 1, "expected_draft_revision": 1},
              {"expected_revision": 1, "expected_proposal_revision": 1}):
    print(valid("Version", value))
```

首轮两组输出均为 `True / False / False`。原函数投影探针命令为 `python3 -B` 执行以下脚本；从原 AST 提取函数，仅走未知前缀提前返回分支，不连接数据库：

```python
import ast
from pathlib import Path
tree = ast.parse(Path("apps/api/src/push_kids/knowledge/observed_queries.py").read_text())
node = next(item for item in tree.body
            if isinstance(item, ast.FunctionDef) and item.name == "decorate_cards")
namespace = {}
exec("from __future__ import annotations\n" + ast.unparse(node), namespace)
cards = [{"knowledge_id": "k"}]
namespace["decorate_cards"](None, "f", "c", cards, {"k": ("cn2:" + "f" * 64, 3)})
print(cards)
```

首轮输出的 `canonical_identity`、`observed_point_count` 为 null，预览为空。源代码修复后此局部脚本可能需要完整依赖环境，届时应按新版本真实服务回归，不强求旧探针保持提前退出。更多首轮源码/命令在 Reviewer 回传记录中保留，禁止将本历史报告提升为后续 diff 的通过证据。
